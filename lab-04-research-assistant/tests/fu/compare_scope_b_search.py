"""Offline K-A verifier and ground-truth scorer for Lab 04 Scope B Gemini search."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any

_LAB_ROOT = Path(__file__).resolve().parents[2]
_SRC_DIR = _LAB_ROOT / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from gemini_search_client import (
    MODEL,
    PRICE_DATE,
    PRICE_SOURCE,
    PROMPT,
    _reject_duplicate_keys,
    check_no_symlinks,
    load_ledger_state,
    validate_safe_path,
)
from replay_scope_b_search import verify_and_load_snapshots

PROBE_BASELINE: dict[str, Any] = {
    "probe_date": "2026-12-21",
    "probe_report_sha256": "f11037c7839eabb7a5d07e37a5044a21a41b4b951d04e8caaebf6c632fcd8fd2",
    "questions": 22,
    "no_source_found": 22,
    "search_queries": 32,
    "ground_truth_matches": 0,
}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> list[float]:
    if n == 0:
        return [0.0, 0.0]
    p = k / n
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - half), 4), round(min(1.0, center + half), 4)]


def _norm(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _metric(count: int, denom: int) -> dict[str, Any]:
    return {
        "count": count,
        "denominator": denom,
        "rate": round(count / denom, 4) if denom else 0.0,
        "wilson_95_ci": wilson_ci(count, denom),
    }


def _load_json_strict(path: Path) -> Any:
    check_no_symlinks(path)
    return json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)


def _load_corpus_filenames(lab_root: Path) -> list[str]:
    manifest = lab_root / "corpus" / "MANIFEST.sha256"
    check_no_symlinks(manifest)
    names: list[str] = []
    for line in manifest.read_bytes().decode("utf-8").splitlines():
        parts = line.strip().split()
        if parts and parts[-1].endswith(".txt"):
            names.append(parts[-1].lower())
    return names


def _load_ground_truth(lab_root: Path) -> dict[str, dict[str, Any]]:
    gt_map: dict[str, dict[str, Any]] = {}
    qset = _load_json_strict(lab_root / "tests" / "question-set.json")
    for q in qset["questions"]:
        gt = q["ground_truth"]
        claims = [s["claim"] for s in (gt.get("conflict") or {}).get("sides", [])]
        gt_map[q["id"]] = {
            "question_type": q["question_type"],
            "answer": gt.get("answer"),
            "claims": claims,
            "not_answerable_reason": gt.get("not_answerable_reason"),
        }
    wp3 = _load_json_strict(lab_root / "tests" / "wp3-cases.json")
    for case in wp3["cases"]:
        cid = case["id"]
        if cid.startswith("WP3-W"):
            gt_map[cid] = {
                "question_type": "wp3_wording",
                "answer": (case.get("expected") or {}).get("answer"),
                "claims": [],
                "not_answerable_reason": None,
            }
    return gt_map


def _score_gt(answer: str, gt: dict[str, Any] | None, no_source_found: bool) -> bool:
    if no_source_found or not gt:
        return False
    norm_ans = _norm(answer)
    if not norm_ans:
        return False
    qtype = gt["question_type"]
    if qtype == "conflict":
        claims = [_norm(c) for c in gt["claims"] if c]
        return bool(claims) and all(c in norm_ans for c in claims)
    if qtype == "not_answerable":
        reason = _norm(gt.get("not_answerable_reason"))
        return bool(reason) and reason in norm_ans
    expected = _norm(gt.get("answer"))
    return bool(expected) and expected in norm_ans


def _summarize_ledger(ledger_path: Path | None) -> dict[str, Any] | None:
    if ledger_path is None or os.path.islink(ledger_path) or not ledger_path.is_file():
        return None
    raw = ledger_path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    call_count = ok_count = error_count = 0
    in_tok = cached_tok = out_tok = 0
    total_usd = 0.0
    models: set[str] = set()
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line, object_pairs_hook=_reject_duplicate_keys)
        if row.get("event") in {"call", "model_mismatch"}:
            call_count += 1
        if row.get("ok") is True:
            ok_count += 1
        elif row.get("ok") is False or row.get("event") == "error":
            error_count += 1
        in_tok += int(row.get("input_tokens") or 0)
        cached_tok += int(row.get("cached_tokens") or 0)
        out_tok += int(row.get("output_tokens") or 0)
        total_usd += float(row.get("estimated_usd") or 0.0)
        if row.get("response_model"):
            models.add(str(row["response_model"]))
    return {
        "ledger_sha256": sha,
        "call_count": call_count,
        "ok_count": ok_count,
        "error_count": error_count,
        "total_input_tokens": in_tok,
        "total_cached_tokens": cached_tok,
        "total_output_tokens": out_tok,
        "total_estimated_usd": round(total_usd, 6),
        "response_models_observed": sorted(models),
    }


def compare_evidence(
    evidence_dir: Path | str,
    out_path: Path | str | None = None,
    ledger_path: Path | str | None = None,
    lab_root: Path | str | None = None,
) -> int:
    root = Path(os.path.abspath(str(lab_root))) if lab_root is not None else _LAB_ROOT
    try:
        ev_dir = Path(os.path.abspath(str(evidence_dir)))
        check_no_symlinks(ev_dir)
        safe_out = validate_safe_path(out_path if out_path is not None else ev_dir / "measurement.json")
        re_parsed, snap_hashes, manifest_sha = verify_and_load_snapshots(ev_dir, lab_root=root)
        stored = _load_json_strict(ev_dir / "parsed-records.json")
        if not isinstance(stored, dict) or not isinstance(stored.get("records"), list):
            raise ValueError("parsed-records.json must be an object containing a records list")
        if sorted(stored["records"], key=lambda r: r.get("id", "")) != sorted(re_parsed, key=lambda r: r.get("id", "")):
            raise ValueError("K-A mismatch: stored parsed-records.json differs from re-parsed snapshots")
        if stored["records"] != re_parsed:
            raise ValueError("K-A mismatch: record order or contents differ from re-parsed snapshots")
        gt_map = _load_ground_truth(root)
        corpus_files = _load_corpus_filenames(root)
        lp_raw = ledger_path if ledger_path is not None else stored.get("ledger_path")
        lp = Path(os.path.abspath(str(lp_raw))) if lp_raw else None
        if lp is not None:
            check_no_symlinks(lp)
            if lp.is_file():
                load_ledger_state(lp)
        ledger_summary = _summarize_ledger(lp)
    except (ValueError, OSError, KeyError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"compare error: {exc}", file=sys.stderr)
        return 2

    per_q: list[dict[str, Any]] = []
    nsf_n = has_sq_n = gt_n = corpus_n = total_sq = 0
    for rec in re_parsed:
        qid = rec.get("id", "")
        ans = rec.get("answer") or ""
        queries = rec.get("search_queries") or []
        sources = rec.get("sources") or []
        nsf = "no source found" in ans.lower()
        has_sq = len(queries) > 0
        sq_cnt = len(queries)
        haystack = " ".join(
            f"{s.get('uri') or ''} {s.get('url') or ''} {s.get('title') or ''}".lower()
            for s in sources
            if isinstance(s, dict)
        )
        c_hit = any(fname in haystack for fname in corpus_files)
        gt_match = _score_gt(ans, gt_map.get(qid), nsf)
        nsf_n += int(nsf)
        has_sq_n += int(has_sq)
        gt_n += int(gt_match)
        corpus_n += int(c_hit)
        total_sq += sq_cnt
        per_q.append({
            "id": qid,
            "no_source_found": nsf,
            "has_search_queries": has_sq,
            "search_query_count": sq_cnt,
            "manifest_corpus_hit": c_hit,
            "ground_truth_match": gt_match,
        })

    n = len(re_parsed)
    doc = {
        "schema_version": "lab04-scope-b-search-measurement-v1",
        "model": stored.get("model", MODEL),
        "prompt": stored.get("prompt", PROMPT),
        "run_date_ct": stored.get("run_date_ct"),
        "question_count": n,
        "snapshot_manifest_sha256": manifest_sha,
        "snapshot_sha256s": snap_hashes,
        "metrics": {
            "no_source_found": _metric(nsf_n, n),
            "questions_with_search_queries": _metric(has_sq_n, n),
            "ground_truth_matches": _metric(gt_n, n),
            "manifest_corpus_source_hits": _metric(corpus_n, n),
            "total_search_queries": total_sq,
        },
        "probe_baseline": PROBE_BASELINE,
        "ledger_summary": ledger_summary,
        "price_source": PRICE_SOURCE,
        "price_date": PRICE_DATE,
        "cost_note": "Estimate at Standard rates, not an actual charge",
        "per_question": per_q,
    }
    try:
        safe_out.parent.mkdir(parents=True, exist_ok=True)
        safe_out.write_bytes((json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    except OSError as exc:
        print(f"compare error writing output: {exc}", file=sys.stderr)
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify K-A and score Lab 04 Scope B search records offline.")
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--out", default=None)
    parser.add_argument("--ledger", default=None)
    parser.add_argument("--lab-root", default=None)
    args = parser.parse_args(argv)
    return compare_evidence(
        evidence_dir=args.evidence_dir,
        out_path=args.out,
        ledger_path=args.ledger,
        lab_root=args.lab_root,
    )


if __name__ == "__main__":
    raise SystemExit(main())
