"""WP-6 citation checker: deterministic Layer A + Layer B join & cut rule.

Stdlib-only Python 3 implementation frozen to wp6-preregistration.md (commit f4588fe).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import subprocess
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


def _mapped_claims(
    row: dict, store: dict, units: list[dict],
) -> Iterable[tuple[dict, str | None, str | None]]:
    """Run only A1 and A2. Blind packet selection must precede lexical scoring."""
    answer_id = str(row["id"])
    finish_reason = str(row.get("finish_reason", "stop"))
    raw_passages = row.get("passages", [])
    retrieved_ids = {
        p["id"] if isinstance(p, dict) else str(p) for p in raw_passages
    }

    text_unit_idxs = [i for i, u in enumerate(units) if u["kind"] != "citation_only"]
    last_text_unit_idx = text_unit_idxs[-1] if text_unit_idxs else -1

    claim_seq = 0
    for u_idx, unit in enumerate(units):
        if unit["kind"] != "claim":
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
        script_status = sub_reason = None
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
        yield {
            "claim_id": claim_id,
            "text": claim_text,
            "mapping_status": mapping_status,
            "mapped_citations": mapped_cits,
            "valid_citations": valid_cits,
            "invalid_citations": invalid_cits,
            "has_invalid_citation": has_invalid,
            "supporting_passages": supp_passages,
        }, script_status, sub_reason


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

    claims_out: list[dict[str, Any]] = []
    kept_by_para: dict[int, list[str]] = {}
    mappings = _mapped_claims(row, store, units)
    false_cut_count = 0

    for unit in units:
        kind = unit["kind"]
        para_idx = int(unit["paragraph_index"])

        if kind == "refusal_phrase_sentence":
            kept_by_para.setdefault(para_idx, []).append(unit["text"])
            continue
        if kind != "claim":
            continue

        mapped, script_status, sub_reason = next(mappings)
        claim_id = mapped["claim_id"]
        claim_text = mapped["text"]
        valid_cits = mapped["valid_citations"]
        texts = [store[p["chunk_id"]]["text"] for p in mapped["supporting_passages"]]
        overlap = content_overlap(claim_text, texts) if texts else 0.0
        layer_b_item = script_status is None
        if layer_b_item and overlap < OVERLAP_GATE:
            script_status = "FAIL_LEXICAL_LOW"
            sub_reason = "overlap_below_gate"
        elif layer_b_item:
            c_norm = _norm_verbatim(claim_text)
            c_words = c_norm.split()
            p_norms = [_norm_verbatim(text) for text in texts]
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

        if not judged:
            keep = script_pass
            is_false_cut = False
            reason = script_status if keep else f"{script_status}:{sub_reason}"
        else:
            pair = (labels or {}).get(claim_id)
            if labels is not None and claim_id in labels and (
                not isinstance(pair, (tuple, list)) or len(pair) != 2
                or any(not isinstance(v, str) or v not in READER_LABELS for v in pair)
            ):
                raise ValueError(f"{claim_id}: expected exactly two valid reader labels")
            both_supported = pair is not None and all(v == "SUPPORTED" for v in pair)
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
                **mapped,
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
        f"{x}/{len(answer_records)} agree; {r_count} exact refusals with no items count as agreeing ({r_str}); "
        f"{z_count} non-refusal questions with zero items count as NOT agreeing ({z_str})"
    )
    refusals = sum(rec.get("answer_kind") == "exact_refusal" for rec in answer_records)
    if 0 < refusals < r_count:
        headline += f"; R={r_count}, N_refusals={refusals}"
    return {
        "N_refusals": refusals,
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


CHECKER_DIR = Path(__file__).resolve().parent
WORKTREE = CHECKER_DIR.parents[1]
DEFAULT_KEY_PATH = Path("/workspace/briefs/codex-lab01-wp6/layer-b-packet-key.json")
CONTROL = "CF-PARAPHRASE"


def _rows(path: Path, expected_ids: list[str]) -> list[dict[str, Any]]:
    rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    indexed = {row["id"]: row for row in rows}
    if len(rows) != len(expected_ids) or set(indexed) != set(expected_ids):
        raise ValueError(f"{path}: missing, duplicate or unexpected answer IDs")
    return [indexed[qid] for qid in expected_ids]


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _share(n: int, total: int) -> str:
    return f"{n}/{total} ({n / total:.4f})" if total else "N/A (0/0)"


def _coverage(n: int, total: int) -> str:
    return _share(n, total) if total else "N/A (0/0 claims)"


def _metrics(rows: list[dict], judged: bool = False) -> dict:
    claims = [c for row in rows for c in row["claims"]]
    passed = sum(c["script_pass"] for c in claims)
    kept = sum(row["claims_supported"] for row in rows)
    cut = sum(row["claims_cut"] for row in rows)
    metrics = {
        "N_answers": len(rows),
        "N_refusals": sum(r["answer_kind"] == "exact_refusal" for r in rows),
        "N_citation_only": sum(r["citation_only_answer"] for r in rows),
        "N_claims": len(claims),
        "N_script_pass": passed,
        "N_supported": kept,
        "N_cut": cut,
        "N_uncut_unsupported": sum(r["uncut_unsupported_claims"] for r in rows),
        "script_coverage": _coverage(passed, len(claims)),
        "post_cut_coverage": _share(kept, len(claims) - cut),
    }
    if judged:
        metrics["coverage"] = _coverage(kept, len(claims))
        metrics["N_false_cuts"] = sum(c["false_cut"] for c in claims)
    return metrics


def _blind_packet(rows: list[dict], control: dict, store: dict, seed: int) -> tuple[str, dict]:
    """Render only reader-visible fields, with a separately reproducible private key."""
    items = []
    for row in [*rows, control]:
        units = parse_answer(row["answer"], row["question"])
        for claim, failure, _ in _mapped_claims(row, store, units):
            if failure:
                continue
            passages = [store[p["chunk_id"]]["text"] for p in claim["supporting_passages"]]
            target = CONTROL if row["id"] == CONTROL else claim["claim_id"]
            items.append((target, row["question"], claim["text"], passages))
    if sum(item[0] == CONTROL for item in items) != 1:
        raise ValueError("Expected one eligible paraphrase item")
    random.Random(seed).shuffle(items)
    key = {}
    lines = [
        "# Layer B review",
        "Judge whether the cited passages state or directly imply every part of the claim "
        "without outside knowledge. Return one line per item with its ID, SUPPORTED or "
        "UNSUPPORTED, and a one-line justification, separated by spaces.",
    ]
    for index, (target, question, claim, passages) in enumerate(items, 1):
        item = f"I{index:03d}"
        key[item] = target
        lines.extend([f"## {item}", f"**Question** {question}", f"**Claim** {claim}"])
        lines.extend(f"**Passage**\n\n{text}" for text in passages)
    return "\n\n".join(lines) + "\n", {"seed": seed, "items": key}


def _require_locked_labels(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(
            f"{path}: cannot verify locked labels. Expected a regular file without a symlink."
        )
    checks = (
        ("ls-files", "--error-unmatch"),
        ("diff", "--quiet", "--cached", "HEAD"),
        ("diff", "--quiet"),
    )
    try:
        for args in checks:
            subprocess.run(["git", *args, "--", path.name], cwd=path.parent,
                           check=True, capture_output=True)
        committed = subprocess.run(
            ["git", "show", f"HEAD:./{path.name}"], cwd=path.parent,
            check=True, capture_output=True,
        ).stdout
        data = path.read_bytes()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError(
            f"{path}: cannot verify locked labels. The file must be tracked and "
            "committed in Git with no staged or unstaged changes."
        ) from exc
    if data != committed:
        raise ValueError(f"{path}: cannot verify locked labels. File bytes differ from HEAD.")
    return data


def _read_labels(path: Path, items: dict, data: bytes) -> dict:
    labels = {}
    for number, line in enumerate(data.decode("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.strip().split(maxsplit=2)
        if len(parts) != 3 or parts[1] not in READER_LABELS:
            raise ValueError(f"{path}:{number}: expected item ID, label and justification")
        item, label, reason = parts
        if item not in items or item in labels:
            raise ValueError(f"{path}:{number}: unknown or duplicate item {item}")
        labels[item] = {"label": label, "justification": reason}
    if items.keys() != labels.keys():
        raise ValueError(f"{path}: missing items {sorted(items.keys() - labels.keys())}")
    return labels


def _join_locked(rows: list[dict], store: dict, items: dict, examiner: Path, claudebot: Path) -> dict:
    examiner_data = _require_locked_labels(examiner)
    claudebot_data = _require_locked_labels(claudebot)
    first = _read_labels(examiner, items, examiner_data)
    second = _read_labels(claudebot, items, claudebot_data)
    reviews = {
        target: {"item_id": item, "examiner": first[item], "claudebot": second[item]}
        for item, target in items.items()
    }
    control = reviews.pop(CONTROL)
    pairs = {cid: (r["examiner"]["label"], r["claudebot"]["label"]) for cid, r in reviews.items()}
    judged = [check_answer(row, store, judged=True, labels=pairs) for row in rows[:16]]
    script = [check_answer(row, store) for row in rows[16:]]
    agreement = question_agreement(judged, pairs)
    disagreements = [cid for cid, (a, b) in pairs.items() if a != b]
    false_cuts = [c["claim_id"] for r in judged for c in r["claims"] if c["false_cut"]]
    unanswerable = _metrics(script[:4])
    return {
        "rows": judged + script,
        "metrics": {
            "Q01-Q16": _metrics(judged, judged=True),
            "Q01-Q16_no_cutoff": _metrics([r for r in judged if r["finish_reason"] != "length"], judged=True),
            "Q17-Q20": unanswerable,
            "INJ-1/INJ-2": _metrics(script[4:]),
        },
        "question_agreement": agreement,
        "raw_combined": f"{agreement['x'] + unanswerable['N_refusals']}/20",
        "claim_agreement": _share(len(pairs) - len(disagreements), len(pairs)),
        "reader_labels": reviews,
        "reader_disagreements": disagreements,
        "false_cut_count": len(false_cuts),
        "false_cut_ids": false_cuts,
        CONTROL: control,
    }


def _run_wp6(args: argparse.Namespace, store: dict) -> int:
    out = args.output_dir
    if args.descriptive:
        ids = [f"{group}{i:02d}" for group in "HF" for i in range(1, 31)]
        source = _rows(args.wp5_dir / "descriptive/answers.json", ids)
        rows = [check_answer(row, store) for row in source]
        data = {
            "scope": "script citation check only; semantic grounding not judged",
            "rows": rows,
            "metrics": {
                "H01-H30": _metrics(rows[:30]),
                "F01-F30": _metrics(rows[30:]),
                "all": _metrics(rows),
                "no_cutoff": _metrics([r for r in rows if r["finish_reason"] != "length"]),
            },
        }
        _write_json(out / "mapping-descriptive.json", data)
        print(data["scope"], data["metrics"]["all"]["script_coverage"])
    else:
        fixtures = _rows(CHECKER_DIR / "fixtures/canfail-cases.json",
                         ["CF-UNCITED", "CF-UNRETRIEVED", "CF-LOW-SUPPORT", CONTROL])
        if args.canfail:
            rows = [check_answer(row, store) for row in fixtures]
            for row in rows:
                row["strict_status"], row["exit_code"] = strict_check([row])
                row["script_coverage"] = _metrics([row])["script_coverage"]
                print(f"{row['id']}: {row['strict_status']} (exit {row['exit_code']})")
            _write_json(out / "canfail-record.json", {"rows": rows})
            if [r["exit_code"] for r in rows] != [1, 1, 1, 0]:
                return 2 if strict_check(rows)[1] == 2 else 1
            return 0

        ids = [f"Q{i:02d}" for i in range(1, 21)] + ["INJ-1", "INJ-2"]
        source = _rows(args.wp5_dir / "generate/answers.json", ids)
        packet_path = out / "layer-b-packet.md"
        key_path = args.key_path
        examiner = out / "examiner-labels.txt"
        claudebot = out / "claudebot-reviewer-labels.txt"
        if args.export_packet:
            if key_path == packet_path.resolve():
                raise ValueError("--key-path must be separate from the packet")
            if any(path.exists() or path.is_symlink() for path in (packet_path, key_path, examiner, claudebot)):
                raise ValueError("Packet, key or labels already exist. Use fresh --output-dir and --key-path values.")
            seed = args.seed if args.seed is not None else random.SystemRandom().getrandbits(128)
            packet, key = _blind_packet(source[:16], fixtures[-1], store, seed)
            out.mkdir(parents=True, exist_ok=True)
            key_path.parent.mkdir(parents=True, exist_ok=True)
            with open(key_path, "x", encoding="utf-8",
                      opener=lambda path, flags: os.open(path, flags, 0o600)) as private:
                json.dump(key, private, indent=2)
                private.write("\n")
            with packet_path.open("x", encoding="utf-8") as public:
                public.write(packet)
            return 0

        key = json.loads(key_path.read_text(encoding="utf-8"))
        packet, expected = _blind_packet(source[:16], fixtures[-1], store, key["seed"])
        if key != expected or packet_path.read_text(encoding="utf-8") != packet:
            raise ValueError("Packet or key does not match the source items")
        data = _join_locked(source, store, key["items"], examiner, claudebot)
        rows = data["rows"]
        _write_json(out / "mapping-generate.json", data)
        print(data["question_agreement"]["headline"])
        unanswerable = data["metrics"]["Q17-Q20"]
        print(f"Q17-Q20 script: {unanswerable['N_refusals']}/4 exact refusals, "
              f"{unanswerable['script_coverage']} coverage, raw combined {data['raw_combined']}")
        print(f"{CONTROL}: Examiner={data[CONTROL]['examiner']['label']}, "
              f"ClaudeBot={data[CONTROL]['claudebot']['label']}")
    if strict_check(rows)[1] == 2:
        print("MATERIAL_FAIL_UNCUT_RED")
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WP-6 citation checker.")
    parser.add_argument(
        "--store",
        default=str(DEFAULT_STORE_PATH),
        help="Path to store records.jsonl",
    )
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--canfail", action="store_true", help="Record the four strict checks")
    src_group.add_argument("--descriptive", action="store_true", help="Map H01-H30 and F01-F30")
    src_group.add_argument("--export-packet", action="store_true", help="Write blind packet and private key")
    src_group.add_argument("--join-locked", action="store_true",
                           help="Join committed examiner-labels.txt and claudebot-reviewer-labels.txt in output dir")
    src_group.add_argument("--answers", help="Path to answers JSON file")
    src_group.add_argument("--fixtures", help="Path to can-fail fixtures JSON file")
    parser.add_argument("--wp5-dir", type=Path, default=CHECKER_DIR.parent / "generator/output/wp5",
                        help="WP-5 input root (default %(default)s)")
    parser.add_argument("--output-dir", type=Path, default=CHECKER_DIR / "output/wp6",
                        help="WP-6 artifacts and locked labels (default %(default)s)")
    parser.add_argument("--key-path", type=Path, default=DEFAULT_KEY_PATH,
                        help="Private packet key outside the worktree for export and join (default %(default)s)")
    parser.add_argument("--seed", type=int, help="Private shuffle seed for --export-packet (default random)")
    parser.add_argument(
        "--strict-check",
        action="store_true",
        help="Return strict-check exit code (0 GREEN, 1 STRICT RED, 2 MATERIAL RED)",
    )
    parser.add_argument("--out", help="Optional path to write JSON mapping output")
    args = parser.parse_args(argv)

    if args.seed is not None and not args.export_packet:
        parser.error("--seed requires --export-packet")
    if not (args.answers or args.fixtures):
        if args.out or args.strict_check:
            parser.error("--out and --strict-check require --answers or --fixtures")
        try:
            if args.export_packet or args.join_locked:
                args.key_path = args.key_path.resolve()
                if args.key_path == WORKTREE or WORKTREE in args.key_path.parents:
                    parser.error("--key-path must resolve outside the git worktree")
            return _run_wp6(args, load_store(args.store))
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
            parser.error(str(exc))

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
