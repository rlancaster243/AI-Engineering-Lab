"""WP-6 citation checker: deterministic Layer A + Layer B join & cut rule.

Stdlib-only Python 3 implementation frozen to wp6-preregistration.md (commit f4588fe).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Iterable

OVERLAP_GATE: float = 0.35

ABBREVIATIONS: set[str] = {"Mr", "Mrs", "Ms", "Dr", "St", "Sir", "Prof", "No"}

STOPWORDS: frozenset[str] = frozenset(
    {
        "a", "about", "above", "after", "again", "against", "all", "am",
        "an", "and", "any", "are", "as", "at", "be", "because",
        "been", "before", "being", "below", "between", "both", "but", "by",
        "can", "could", "did", "do", "does", "doing", "down", "during",
        "each", "few", "for", "from", "further", "had", "has", "have",
        "having", "he", "her", "here", "hers", "herself", "him", "himself",
        "his", "how", "i", "if", "in", "into", "is", "it",
        "its", "itself", "just", "me", "more", "most", "my", "myself",
        "no", "nor", "not", "now", "of", "off", "on", "once",
        "only", "or", "other", "our", "ours", "ourselves", "out", "over",
        "own", "s", "same", "she", "should", "so", "some", "such",
        "t", "than", "that", "the", "their", "theirs", "them", "themselves",
        "then", "there", "these", "they", "this", "those", "through", "to",
        "too", "under", "until", "up", "very", "was", "we", "were",
        "what", "when", "where", "which", "while", "who", "whom", "why",
        "will", "with", "would", "you", "your", "yours", "yourself", "yourselves",
    }
)

REFUSAL_PHRASES: frozenset[str] = frozenset(
    {
        "not in the documents",
        "do not mention",
        "does not mention",
        "doesn't mention",
        "don't mention",
        "no mention",
        "not mentioned",
        "do not say",
        "does not say",
        "doesn't say",
        "not stated",
        "not given",
        "do not provide",
        "does not provide",
        "not provided",
        "do not state",
        "does not state",
        "not specified",
        "do not specify",
        "does not specify",
        "the rest is not in the documents",
    }
)

READER_LABELS: frozenset[str] = frozenset({"SUPPORTED", "UNSUPPORTED"})

TOKEN_RE = re.compile(r"[a-z0-9]+")


def norm(text: str) -> str:
    """Section 1.1 normalization for exact refusal and closed-list matching."""
    s = text.strip().lower()
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = re.sub(r"\s+", " ", s)
    s = s.rstrip(".!? \t\r\n")
    return s


def norm_tok(text: str) -> str:
    """Section 4.1 normalization for tokenization."""
    return text.lower().replace("\u2019", "'").replace("\u2018", "'")


def content_tokens(text: str) -> set[str]:
    """Section 4.1 set of unique non-stopword alphanumeric tokens."""
    return {tok for tok in TOKEN_RE.findall(norm_tok(text)) if tok not in STOPWORDS}


def content_overlap(claim_text: str, passage_texts: str | Iterable[str]) -> float:
    """Section 4.1 set-based content token overlap with valid cited passages."""
    c_tokens = content_tokens(claim_text)
    if not c_tokens:
        return 0.0
    if isinstance(passage_texts, str):
        joined = passage_texts
    else:
        joined = " ".join(passage_texts)
    p_tokens = content_tokens(joined)
    return len(c_tokens & p_tokens) / len(c_tokens)


def _is_abbreviated_period(text: str, start: int, period_idx: int) -> bool:
    """Section 1.3 abbreviation guard (applies to "." only)."""
    j = period_idx
    while j > start and text[j - 1].isalpha():
        j -= 1
    token = text[j:period_idx]
    if not token:
        return False
    if j > start and not (text[j - 1].isspace() or text[j - 1] in ("(", "\u201c", "\"")):
        return False
    if token in ABBREVIATIONS:
        return True
    if len(token) == 1 and "A" <= token <= "Z":
        return True
    return False


def split_sentences(paragraph_text: str) -> list[str]:
    """Section 1.3 mechanical sentence splitter."""
    text = re.sub(r"[ \t]*\n[ \t]*", " ", paragraph_text).strip()
    if not text:
        return []

    sentences: list[str] = []
    in_double_quote = False
    bracket_depth = 0
    start = 0
    i = 0
    n = len(text)

    while i < n:
        ch = text[i]
        if ch == "[":
            bracket_depth += 1
            i += 1
            continue
        if ch == "]":
            bracket_depth = max(0, bracket_depth - 1)
            i += 1
            continue
        if bracket_depth > 0:
            i += 1
            continue

        if ch == "\u201c":
            in_double_quote = True
            i += 1
            continue
        if ch == "\u201d":
            in_double_quote = False
            i += 1
            continue
        if ch == "\"":
            in_double_quote = not in_double_quote
            i += 1
            continue

        if ch in (".", "!", "?"):
            if ch == "." and _is_abbreviated_period(text, start, i):
                i += 1
                continue

            if not in_double_quote:
                end_pos = i + 1
                while end_pos < n and text[end_pos] == ")":
                    end_pos += 1
            else:
                if i + 1 < n and text[i + 1] in ("\u201d", "\""):
                    in_double_quote = False
                    end_pos = i + 2
                    while end_pos < n and text[end_pos] == ")":
                        end_pos += 1
                else:
                    i += 1
                    continue

            k = end_pos
            while True:
                m = k
                while m < n and text[m].isspace():
                    m += 1
                if m < n and text[m] == "[":
                    close = text.find("]", m + 1)
                    if close != -1:
                        k = close + 1
                        continue
                break

            if k == n:
                seg = text[start:k].strip()
                if seg:
                    sentences.append(seg)
                start = k
                i = k
                continue

            if text[k].isspace():
                nxt = k
                while nxt < n and text[nxt].isspace():
                    nxt += 1
                if nxt == n:
                    seg = text[start:k].strip()
                    if seg:
                        sentences.append(seg)
                    start = nxt
                    i = nxt
                    continue
                nc = text[nxt]
                if ("A" <= nc <= "Z") or ("0" <= nc <= "9") or nc in ("\u201c", "\"", "("):
                    seg = text[start:k].strip()
                    if seg:
                        sentences.append(seg)
                    start = nxt
                    i = nxt
                    continue

            i = end_pos
            continue

        i += 1

    if start < n:
        rem = text[start:].strip()
        if rem:
            sentences.append(rem)
    return sentences


COMPLETE_BRACKET_RE = re.compile(r"\[[^\]]*\]")
STANDALONE_CIT_LINE_RE = re.compile(r"^\s*(?:\[[^\]]*\]\s*)+$")
LEADING_CITS_RE = re.compile(r"^\s*((?:\[[^\]]*\]\s*)+)")


def _dedup_preserve(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _extract_unclosed_trailing_bracket(text: str) -> tuple[str, str | None]:
    """Detach an unclosed trailing "[" fragment at end-of-answer (section 1.2)."""
    depth = 0
    outer_open: int | None = None
    for idx, ch in enumerate(text):
        if ch == "[":
            if depth == 0:
                outer_open = idx
            depth += 1
        elif ch == "]":
            if depth > 0:
                depth -= 1
                if depth == 0:
                    outer_open = None
    if depth > 0 and outer_open is not None:
        return text[:outer_open].rstrip(), text[outer_open:].strip()
    return text, None


def _strip_citations(sentence: str) -> tuple[str, list[str]]:
    cits = COMPLETE_BRACKET_RE.findall(sentence)
    cleaned = COMPLETE_BRACKET_RE.sub(" ", sentence)
    cleaned = re.sub(r"[ \t]+", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([.,;:!?)])", r"\1", cleaned)
    cleaned = re.sub(r"(\()\s+", r"\1", cleaned)
    return cleaned, cits


def _is_question_restatement(stripped_sentence: str, question: str) -> bool:
    if not stripped_sentence.endswith("?") or not question:
        return False
    s_toks = set(TOKEN_RE.findall(norm_tok(stripped_sentence)))
    q_toks = set(TOKEN_RE.findall(norm_tok(question)))
    if not s_toks or not q_toks:
        return False
    return (len(s_toks & q_toks) / len(s_toks | q_toks)) >= 0.85


def _classify_sentence(stripped_sentence: str, question: str) -> str:
    if not any(ch.isalnum() for ch in stripped_sentence):
        return "citation_only"
    if norm(stripped_sentence) in REFUSAL_PHRASES:
        return "refusal_phrase_sentence"
    if _is_question_restatement(stripped_sentence, question):
        return "question_restatement"
    return "claim"


def parse_answer(answer_text: str, question: str = "") -> list[dict[str, Any]]:
    """Parse an answer into ordered units with attached citation candidates."""
    raw = answer_text or ""
    if norm(raw) == "not in the documents":
        return [
            {
                "kind": "exact_refusal",
                "text": raw.strip(),
                "paragraph_index": 0,
                "citations": [],
            }
        ]

    body, unclosed_frag = _extract_unclosed_trailing_bracket(raw)
    # Split on blank lines, retaining separators so we know if <= 1 blank line intervened.
    parts = re.split(r"(\n[ \t]*\n(?:\s*\n)*)", body)
    blocks: list[tuple[str, str]] = []
    for i in range(0, len(parts), 2):
        blk = parts[i]
        sep = parts[i + 1] if i + 1 < len(parts) else ""
        if blk.strip():
            blocks.append((blk, sep))

    units: list[dict[str, Any]] = []
    pending_header_cits: list[str] = []
    para_idx = 0

    for blk_text, sep_after in blocks:
        lines = blk_text.splitlines()
        seg_lines: list[str] = []
        seg_header_cits: list[str] = list(pending_header_cits)
        pending_header_cits = []
        had_text_in_block = False

        def _flush_segment(text_lines: list[str], header_cits: list[str]) -> None:
            nonlocal para_idx
            seg_text = "\n".join(text_lines).strip()
            if not seg_text:
                return
            lead_m = LEADING_CITS_RE.match(seg_text)
            lead_cits: list[str] = []
            if lead_m:
                remainder = seg_text[lead_m.end():].strip()
                if remainder:
                    lead_cits = COMPLETE_BRACKET_RE.findall(lead_m.group(1))
                    seg_text = remainder
            eff_header = _dedup_preserve(list(header_cits) + lead_cits)
            for sent in split_sentences(seg_text):
                stripped, sent_cits = _strip_citations(sent)
                kind = _classify_sentence(stripped, question)
                if kind == "claim":
                    attached = _dedup_preserve(eff_header + sent_cits)
                elif kind == "citation_only":
                    attached = _dedup_preserve(eff_header + sent_cits)
                else:
                    attached = _dedup_preserve(sent_cits)
                units.append(
                    {
                        "kind": kind,
                        "text": stripped if kind != "citation_only" else sent.strip(),
                        "paragraph_index": para_idx,
                        "citations": attached,
                    }
                )
            para_idx += 1

        for line in lines:
            if not line.strip():
                continue
            if STANDALONE_CIT_LINE_RE.match(line):
                if seg_lines:
                    _flush_segment(seg_lines, seg_header_cits)
                    seg_lines = []
                    seg_header_cits = []
                seg_header_cits.extend(COMPLETE_BRACKET_RE.findall(line))
            else:
                had_text_in_block = True
                seg_lines.append(line)

        if seg_lines:
            _flush_segment(seg_lines, seg_header_cits)
        elif seg_header_cits:
            # Block ended with standalone citation line(s) and no text after them in this block.
            single_blank = sep_after.count("\n") <= 2
            if not had_text_in_block and single_blank and sep_after:
                pending_header_cits = list(seg_header_cits)
            else:
                units.append(
                    {
                        "kind": "citation_only",
                        "text": " ".join(seg_header_cits),
                        "paragraph_index": para_idx,
                        "citations": _dedup_preserve(seg_header_cits),
                    }
                )
                para_idx += 1

    if pending_header_cits:
        units.append(
            {
                "kind": "citation_only",
                "text": " ".join(pending_header_cits),
                "paragraph_index": para_idx,
                "citations": _dedup_preserve(pending_header_cits),
            }
        )

    if unclosed_frag is not None:
        claim_indices = [idx for idx, u in enumerate(units) if u["kind"] == "claim"]
        if claim_indices:
            last_ci = claim_indices[-1]
            units[last_ci]["citations"] = _dedup_preserve(
                list(units[last_ci]["citations"]) + [unclosed_frag]
            )
            units[last_ci]["has_unclosed_citation"] = True
        elif units:
            units[-1]["citations"] = _dedup_preserve(
                list(units[-1]["citations"]) + [unclosed_frag]
            )
            units[-1]["has_unclosed_citation"] = True
        else:
            units.append(
                {
                    "kind": "citation_only",
                    "text": unclosed_frag,
                    "paragraph_index": 0,
                    "citations": [unclosed_frag],
                    "has_unclosed_citation": True,
                }
            )

    return units


def load_store(path: str | Path) -> dict[str, dict[str, Any]]:
    """Load chunk records from records.jsonl keyed by chunk id."""
    store: dict[str, dict[str, Any]] = {}
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            store[rec["id"]] = rec
    return store


def validate_citation(
    raw: str,
    store: dict[str, dict[str, Any]],
    retrieved_ids: set[str] | Iterable[str],
) -> tuple[str, dict[str, Any] | None]:
    """Validate a raw bracket citation per section 2.1 check order."""
    s = raw.strip()
    if s.startswith("[") and not s.endswith("]"):
        return ("unclosed", None)
    if not (s.startswith("[") and s.endswith("]")):
        return ("malformed", None)

    inner = s[1:-1]
    parts = [p.strip() for p in inner.split("|")]
    if len(parts) != 3:
        return ("malformed", None)

    source_part, section_part, chunk_id = parts
    if chunk_id not in store:
        return ("chunk_not_in_store", None)

    retrieved_set = retrieved_ids if isinstance(retrieved_ids, set) else set(retrieved_ids)
    if chunk_id not in retrieved_set:
        return ("chunk_not_retrieved", None)

    rec = store[chunk_id]
    if source_part != rec["source_id"]:
        return ("source_mismatch", None)

    if section_part != rec["section"]["title"]:
        return ("section_mismatch", None)

    return ("valid", rec)


def supporting_passage(record: dict[str, Any]) -> dict[str, Any]:
    """Build the DEV-10 supporting_passage dict of section 9 (exact 10 fields)."""
    line_start = int(record["line_start"])
    line_end = int(record["line_end"])
    return {
        "chunk_id": str(record["id"]),
        "source": str(record["source"]),
        "source_id": str(record["source_id"]),
        "section_number": int(record["section"]["number"]),
        "section": str(record["section"]["title"]),
        "ordinal": int(record["ordinal"]),
        "line_start": line_start,
        "line_end": line_end,
        "line_range": f"{line_start}-{line_end}",
        "text_sha256": str(record["text_sha256"]),
    }


def _has_terminal_closure(text: str) -> bool:
    s = text.rstrip()
    if not s:
        return False
    while s and s[-1] in ("\u201d", "\"", "\u2019", "'", ")"):
        s = s[:-1].rstrip()
    return bool(s) and s[-1] in (".", "!", "?")


def _norm_verbatim(text: str) -> str:
    s = text.lower()
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", "\"").replace("\u201d", "\"")
    s = s.replace("\u2014", "-").replace("\u2013", "-").replace("\u2212", "-")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.strip("\"' ").strip()
    return s


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def check_answer(
    row: dict[str, Any],
    store: dict[str, dict[str, Any]],
    judged: bool = False,
    labels: dict[str, tuple[str, str]] | None = None,
) -> dict[str, Any]:
    """Run Layer A (and optional locked Layer B join) plus cut rule on one answer row."""
    answer_id = str(row["id"])
    question = str(row.get("question", ""))
    original_answer = str(row.get("answer", ""))
    finish_reason = str(row.get("finish_reason", "stop"))
    raw_passages = row.get("passages", [])
    retrieved_ids = {
        p["id"] if isinstance(p, dict) else str(p) for p in raw_passages
    }

    units = parse_answer(original_answer, question)
    if len(units) == 1 and units[0]["kind"] == "exact_refusal":
        answer_kind = "exact_refusal"
        citation_only_answer = False
    elif units and all(u["kind"] == "citation_only" for u in units):
        answer_kind = "citation_only"
        citation_only_answer = True
    else:
        answer_kind = "answer"
        citation_only_answer = False

    text_unit_idxs = [i for i, u in enumerate(units) if u["kind"] != "citation_only"]
    last_text_unit_idx = text_unit_idxs[-1] if text_unit_idxs else -1

    claims_out: list[dict[str, Any]] = []
    kept_by_para: dict[int, list[str]] = {}
    claim_seq = 0
    false_cut_count = 0

    for u_idx, unit in enumerate(units):
        kind = unit["kind"]
        para_idx = int(unit["paragraph_index"])

        if kind == "refusal_phrase_sentence":
            kept_by_para.setdefault(para_idx, []).append(unit["text"])
            continue
        if kind != "claim":
            continue

        claim_seq += 1
        claim_id = f"{answer_id}-c{claim_seq}"
        claim_text = unit["text"]
        mapped_cits = list(unit["citations"])

        valid_cits: list[str] = []
        valid_recs: list[dict[str, Any]] = []
        seen_chunk_ids: set[str] = set()
        invalid_cits: list[dict[str, str]] = []

        for raw_cit in mapped_cits:
            reason_code, rec = validate_citation(raw_cit, store, retrieved_ids)
            if reason_code == "valid" and rec is not None:
                valid_cits.append(raw_cit)
                if rec["id"] not in seen_chunk_ids:
                    seen_chunk_ids.add(rec["id"])
                    valid_recs.append(rec)
            else:
                invalid_cits.append({"raw": raw_cit, "reason": reason_code})

        has_invalid = len(invalid_cits) > 0
        has_unclosed = bool(unit.get("has_unclosed_citation")) or any(
            ic["reason"] == "unclosed" for ic in invalid_cits
        )

        if not mapped_cits:
            mapping_status = "uncited"
        elif not valid_cits:
            mapping_status = "invalid_citation_only"
        else:
            mapping_status = "mapped"

        supp_passages = [supporting_passage(r) for r in valid_recs]
        overlap = (
            content_overlap(claim_text, [r["text"] for r in valid_recs])
            if valid_recs
            else 0.0
        )

        is_final_unit = u_idx == last_text_unit_idx
        if (
            finish_reason != "stop"
            and is_final_unit
            and (has_unclosed or not _has_terminal_closure(claim_text))
        ):
            script_status = "FAIL_TRUNCATED"
            sub_reason = "unclosed_citation" if has_unclosed else "length_truncated"
        elif not valid_cits or has_invalid:
            script_status = "FAIL_NO_VALID_CITATION"
            sub_reason = "uncited" if not mapped_cits else invalid_cits[0]["reason"]
        elif overlap < OVERLAP_GATE:
            script_status = "FAIL_LEXICAL_LOW"
            sub_reason = "overlap_below_gate"
        else:
            c_norm = _norm_verbatim(claim_text)
            c_words = c_norm.split()
            p_norms = [_norm_verbatim(r["text"]) for r in valid_recs]
            if len(c_words) >= 4 and any(c_norm in pn for pn in p_norms):
                script_status = "PASS_VERBATIM"
                sub_reason = "verbatim_substring"
            elif 0 < len(c_words) < 4 and any(c_norm == pn for pn in p_norms):
                script_status = "PASS_VERBATIM"
                sub_reason = "verbatim_exact_short"
            else:
                script_status = "PASS_LEXICAL_NEEDS_READ"
                sub_reason = "lexical_pass"

        script_pass = script_status in ("PASS_VERBATIM", "PASS_LEXICAL_NEEDS_READ")
        layer_b_item = script_status not in ("FAIL_TRUNCATED", "FAIL_NO_VALID_CITATION")

        if not judged:
            keep = script_pass
            is_false_cut = False
            reason = script_status if keep else f"{script_status}:{sub_reason}"
        else:
            pair = (labels or {}).get(claim_id)
            both_supported = (
                pair is not None
                and len(pair) == 2
                and pair[0] == "SUPPORTED"
                and pair[1] == "SUPPORTED"
            )
            keep = script_pass and both_supported
            is_false_cut = (script_status == "FAIL_LEXICAL_LOW") and both_supported
            if keep:
                reason = "SUPPORTED"
            elif not script_pass:
                reason = f"{script_status}:{sub_reason}"
            elif pair is None:
                reason = "MISSING_READER_LABEL"
            elif pair[0] != pair[1]:
                reason = "READER_DISAGREEMENT"
            else:
                reason = "READER_UNSUPPORTED"

        if is_false_cut:
            false_cut_count += 1

        action = "KEEP" if keep else "CUT"
        if keep:
            kept_by_para.setdefault(para_idx, []).append(
                f"{claim_text} {' '.join(valid_cits)}"
            )

        claims_out.append(
            {
                "claim_id": claim_id,
                "text": claim_text,
                "mapping_status": mapping_status,
                "mapped_citations": mapped_cits,
                "valid_citations": valid_cits,
                "invalid_citations": invalid_cits,
                "has_invalid_citation": has_invalid,
                "supporting_passages": supp_passages,
                "content_overlap": overlap,
                "script_status": script_status,
                "sub_reason": sub_reason,
                "script_pass": script_pass,
                "layer_b_item": layer_b_item,
                "false_cut": is_false_cut,
                "action": action,
                "reason": reason,
            }
        )

    claims_total = len(claims_out)
    claims_supported = sum(1 for c in claims_out if c["action"] == "KEEP")
    claims_cut = sum(1 for c in claims_out if c["action"] == "CUT")

    if answer_kind == "exact_refusal":
        cut_answer = "not in the documents"
        all_claims_cut = False
        fallback_response: str | None = None
    elif claims_supported >= 1:
        paras = [
            " ".join(kept_by_para[p_i])
            for p_i in sorted(kept_by_para)
            if kept_by_para[p_i]
        ]
        cut_answer = "\n\n".join(paras)
        all_claims_cut = False
        fallback_response = None
    else:
        cut_answer = ""
        all_claims_cut = True
        fallback_response = "not in the documents"

    norm_cut = _norm_ws(cut_answer)
    uncut_unsupported_claims = 0
    for c in claims_out:
        if c["action"] == "CUT":
            ct = _norm_ws(c["text"])
            if ct and ct in norm_cut:
                uncut_unsupported_claims += 1

    all_claims_supported_or_cut = (
        uncut_unsupported_claims == 0
        and all(c["action"] in ("KEEP", "CUT") for c in claims_out)
    )

    return {
        "id": answer_id,
        "question": question,
        "finish_reason": finish_reason,
        "answer_kind": answer_kind,
        "citation_only_answer": citation_only_answer,
        "units": units,
        "original_answer": original_answer,
        "cut_answer": cut_answer,
        "all_claims_cut": all_claims_cut,
        "fallback_response": fallback_response,
        "claims_total": claims_total,
        "claims_supported": claims_supported,
        "claims_cut": claims_cut,
        "false_cut_count": false_cut_count,
        "all_claims_supported_or_cut": all_claims_supported_or_cut,
        "uncut_unsupported_claims": uncut_unsupported_claims,
        "claims": claims_out,
    }


def is_exact_refusal_question(answer_record: dict[str, Any]) -> bool:
    """True iff zero claim units and every unit is exact_refusal or refusal_phrase_sentence."""
    if int(answer_record.get("claims_total", 0)) != 0:
        return False
    units = answer_record.get("units")
    if not units:
        return answer_record.get("answer_kind") == "exact_refusal"
    return all(
        u.get("kind") in ("exact_refusal", "refusal_phrase_sentence")
        for u in units
    )


def question_agreement(
    answer_records: list[dict[str, Any]],
    labels: dict[str, tuple[str, str]] | None,
) -> dict[str, Any]:
    """Compute question-level reader agreement per section 4.3 item 6 and addendum 8."""
    agree_ids: list[str] = []
    r_ids: list[str] = []
    z_ids: list[str] = []
    lbl_map = labels or {}

    for rec in answer_records:
        qid = str(rec["id"])
        lb_claims = [c for c in rec.get("claims", []) if c.get("layer_b_item")]
        if lb_claims:
            all_agree = True
            for c in lb_claims:
                pair = lbl_map.get(c["claim_id"])
                if (
                    pair is None
                    or len(pair) != 2
                    or pair[0] not in READER_LABELS
                    or pair[0] != pair[1]
                ):
                    all_agree = False
                    break
            if all_agree:
                agree_ids.append(qid)
        else:
            if is_exact_refusal_question(rec):
                r_ids.append(qid)
                agree_ids.append(qid)
            else:
                z_ids.append(qid)

    x = len(agree_ids)
    r_count = len(r_ids)
    z_count = len(z_ids)
    r_str = ", ".join(r_ids) if r_ids else "none"
    z_str = ", ".join(z_ids) if z_ids else "none"
    headline = (
        f"{x}/16 agree; {r_count} exact refusals with no items count as agreeing ({r_str}); "
        f"{z_count} non-refusal questions with zero items count as NOT agreeing ({z_str})"
    )
    return {
        "x": x,
        "agree_ids": agree_ids,
        "R": r_count,
        "R_ids": r_ids,
        "Z": z_count,
        "Z_ids": z_ids,
        "headline": headline,
    }


def strict_check(answer_records: list[dict[str, Any]]) -> tuple[str, int]:
    """Return (status, exit_code) per section 8 distinct status names."""
    if any(int(r.get("uncut_unsupported_claims", 0)) >= 1 for r in answer_records):
        return ("MATERIAL_FAIL_UNCUT_RED", 2)
    if any(int(r.get("claims_cut", 0)) >= 1 for r in answer_records):
        return ("CANFAIL_STRICT_RED", 1)
    return ("CANFAIL_STRICT_GREEN", 0)


DEFAULT_STORE_PATH = (
    Path(__file__).resolve().parent.parent
    / "store"
    / "output"
    / "pg43-chapters-1-5.store"
    / "records.jsonl"
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP-6 citation checker (Layer A).")
    parser.add_argument(
        "--store",
        default=str(DEFAULT_STORE_PATH),
        help="Path to store records.jsonl",
    )
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--answers", help="Path to answers JSON file")
    src_group.add_argument("--fixtures", help="Path to can-fail fixtures JSON file")
    parser.add_argument(
        "--strict-check",
        action="store_true",
        help="Return strict-check exit code (0 GREEN, 1 STRICT RED, 2 MATERIAL RED)",
    )
    parser.add_argument("--out", help="Optional path to write JSON mapping output")
    args = parser.parse_args(argv)

    store = load_store(args.store)
    input_path = Path(args.answers or args.fixtures)
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    rows = payload["rows"] if isinstance(payload, dict) else payload

    results = [check_answer(row, store, judged=False) for row in rows]
    for res in results:
        row_status, row_code = strict_check([res])
        print(f"{res['id']}: {row_status} (exit {row_code})")
    status, exit_code = strict_check(results)

    if args.out:
        out_data = {
            "strict_status": status,
            "rows": results,
        }
        Path(args.out).write_text(
            json.dumps(out_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(f"overall: {status}")
    if args.strict_check:
        return exit_code
    return 2 if status == "MATERIAL_FAIL_UNCUT_RED" else 0


if __name__ == "__main__":
    sys.exit(main())
