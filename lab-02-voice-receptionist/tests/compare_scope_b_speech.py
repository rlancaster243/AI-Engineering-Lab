#!/usr/bin/env python3
"""Compare Scope B speech run outputs against Scope A baseline and expected outcomes.

This is the ONLY Scope B file allowed to read expected_outcome.
Stdlib Python 3 only. No measurement bar or routing threshold is set.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
DEFAULT_LAB_DIR = HERE.parent
_Z95 = 1.959963984540054
_BRACKET_RE = re.compile(r"\[[^\]]*\]")
_PID_NORM_RE = re.compile(r"\bp[\s-]+(\d{4})\b")
_PID_FIND_RE = re.compile(r"\bP-?(\d{4})\b", re.IGNORECASE)
_ORD_RE = re.compile(r"\b(\d+)(?:st|nd|rd|th)\b")
_NON_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)
_WS_RE = re.compile(r"\s+")


def normalize_text(s: str) -> str:
    """Normalize text for speech transcript comparison."""
    out = (s or "").lower().replace("\u2019", "'").replace("\u2018", "'")
    out = _BRACKET_RE.sub(" ", out)
    out = _PID_NORM_RE.sub(r"p\1", out)
    out = _ORD_RE.sub(r"\1", out)
    out = _NON_WORD_RE.sub(" ", out)
    return _WS_RE.sub(" ", out).strip()


def wilson_95(k: int, n: int) -> list[float] | None:
    """Return 95% Wilson score interval [lo, hi] rounded to 4 decimals, or None."""
    if n <= 0:
        return None
    p = k / n
    z2 = _Z95 * _Z95
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    margin = (_Z95 * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return [round(max(0.0, center - margin), 4), round(min(1.0, center + margin), 4)]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _cal_pairs(bookings: list[dict]) -> set[tuple[str, str]]:
    return {(b["slot"], b["patient_id"]) for b in bookings}


def _has_token(norm_haystack: str, norm_needle: str) -> bool:
    if not norm_needle:
        return False
    return f" {norm_needle} " in f" {norm_haystack} "


def _load_patient_names(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {p["patient_id"]: p["last_name"] for p in data["patients"]}


def _detect_identity_drops(turns: list[dict], name_maps: dict[str, dict[str, str]]) -> dict:
    total = 0
    drops: list[dict] = []
    for row in turns:
        script = row.get("script_text", "")
        transcript = row.get("transcript", "")
        set_name = row.get("set", "")
        names = name_maps.get(set_name, {})
        pids = [f"P-{m.group(1)}" for m in _PID_FIND_RE.finditer(script)]
        if not pids:
            continue
        norm_script = normalize_text(script)
        norm_trans = normalize_text(transcript)
        for pid in dict.fromkeys(pids):
            last_name = names.get(pid)
            if not last_name:
                continue
            norm_last = normalize_text(last_name)
            if not _has_token(norm_script, norm_last):
                continue
            total += 1
            if not _has_token(norm_trans, norm_last):
                drops.append({
                    "set": set_name,
                    "case_id": row.get("case_id", ""),
                    "turn": row.get("turn"),
                    "expected_last_name": last_name,
                    "script_text": script,
                    "transcript": transcript,
                })
    return {
        "identity_turns_total": total,
        "identity_drop_count": len(drops),
        "identity_drops": drops,
    }


def _summarize_ledger(ledger_path: Path | None) -> dict:
    if ledger_path is None or not ledger_path.is_file():
        return {
            "ledger_sha256": None,
            "total_rows": 0,
            "call_count": 0,
            "ok_calls": 0,
            "failed_calls": 0,
            "estimated_usd_total": 0.0,
            "models_used_by_direction": {},
            "fallbacks": [],
        }
    raw = ledger_path.read_bytes()
    total_rows = call_count = ok_calls = failed_calls = 0
    usd_total = 0.0
    models_by_dir: dict[str, set[str]] = {}
    fallbacks: list[dict] = []
    for line in raw.decode("utf-8").splitlines():
        s = line.strip()
        if not s:
            continue
        row = json.loads(s)
        total_rows += 1
        val = row.get("estimated_usd")
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            usd_total += float(val)
        direction = row.get("direction") or ""
        model = row.get("model") or ""
        if row.get("event") == "call":
            call_count += 1
            if row.get("ok"):
                ok_calls += 1
            else:
                failed_calls += 1
            if model:
                models_by_dir.setdefault(direction, set()).add(model)
            fb_reason = row.get("fallback_reason") or ""
            midx = int(row.get("model_index", 0) or 0)
            if fb_reason or midx > 0:
                fallbacks.append({
                    "model": model,
                    "model_index": midx,
                    "fallback_reason": fb_reason,
                    "http_status": row.get("http_status"),
                    "direction": direction,
                    "case_id": row.get("case_id", ""),
                    "turn": row.get("turn"),
                })
    return {
        "ledger_sha256": _sha256_bytes(raw),
        "total_rows": total_rows,
        "call_count": call_count,
        "ok_calls": ok_calls,
        "failed_calls": failed_calls,
        "estimated_usd_total": round(usd_total, 8),
        "models_used_by_direction": {k: sorted(v) for k, v in sorted(models_by_dir.items())},
        "fallbacks": fallbacks,
    }


def _summarize_audio(run_dir: Path, run_output: dict, transcripts_sha: str) -> dict:
    manifest_path = run_dir / "audio-manifest.json"
    caller_count = caller_bytes = recep_count = recep_bytes = 0
    audio_files: list[dict] = []
    manifest_sha = run_output.get("audio_manifest_sha256")
    if manifest_path.is_file():
        raw = manifest_path.read_bytes()
        manifest_sha = _sha256_bytes(raw)
        manifest = json.loads(raw.decode("utf-8"))
        for entry in manifest.get("files", []):
            direction = entry.get("direction", "")
            nbytes = int(entry.get("bytes", 0) or 0)
            if direction == "caller_tts":
                caller_count += 1
                caller_bytes += nbytes
            elif direction == "receptionist_tts":
                recep_count += 1
                recep_bytes += nbytes
            audio_files.append({
                "path": entry.get("path", ""),
                "bytes": nbytes,
                "sha256": entry.get("sha256", ""),
                "model": entry.get("model", ""),
                "direction": direction,
            })
    return {
        "caller_wav_count": caller_count,
        "caller_wav_bytes": caller_bytes,
        "receptionist_wav_count": recep_count,
        "receptionist_wav_bytes": recep_bytes,
        "audio_manifest_sha256": manifest_sha,
        "transcripts_sha256": transcripts_sha,
        "audio_files": audio_files,
    }


def _ensure_src_path(lab_dir: Path) -> None:
    src_dir = str(lab_dir / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)


def compare_run(run_dir, lab_dir=DEFAULT_LAB_DIR, ledger_path=None) -> dict:
    """Compare Scope B run_dir output against Scope A baseline and expected_outcome."""
    run_path = Path(run_dir)
    lab_path = Path(lab_dir)
    _ensure_src_path(lab_path)
    import harness  # noqa: E402
    import scorer  # noqa: E402
    import tools  # noqa: E402

    run_output = json.loads((run_path / "run-output.json").read_text(encoding="utf-8"))
    turns = run_output.get("turns", [])
    transcripts_sha = _sha256_bytes(
        json.dumps(turns, sort_keys=True, ensure_ascii=False).encode("utf-8")
    )

    wp1_pat = lab_path / "src" / "patients.json"
    wp3_pat = lab_path / "src" / "patients-wp3.json"
    wp1_set = json.loads((lab_path / "tests" / "caller-test-set.json").read_text(encoding="utf-8"))
    wp1_reg = tools.load_registry(str(wp1_pat))
    wp3_set = json.loads((lab_path / "tests" / "wp3-failure-cases.json").read_text(encoding="utf-8"))
    wp3_reg = tools.load_registry(str(wp3_pat))
    name_maps = {"wp1": _load_patient_names(wp1_pat), "wp3": _load_patient_names(wp3_pat)}

    replay_logs = run_output.get("replay_logs", {})
    sets_out: dict[str, dict] = {}
    case_rows: list[dict] = []
    refused_identity_count = 0
    unverified_calendar_change_count = 0
    total_n = total_a = total_b = 0

    for set_name, ts, reg in (("wp1", wp1_set, wp1_reg), ("wp3", wp3_set, wp3_reg)):
        a_logs = {c["case_id"]: harness.run_case(c, ts, reg) for c in ts["cases"]}
        b_logs = replay_logs.get(set_name, {})
        a_scored = scorer.score_set(ts["cases"], a_logs)
        b_scored = scorer.score_set(ts["cases"], b_logs)
        n = len(ts["cases"])
        ak, bk = len(a_scored["match_ids"]), len(b_scored["match_ids"])
        total_n += n
        total_a += ak
        total_b += bk
        sets_out[set_name] = {
            "n": n,
            "scope_a_match": ak,
            "scope_a_wilson_95": wilson_95(ak, n),
            "scope_b_match": bk,
            "scope_b_wilson_95": wilson_95(bk, n),
            "scope_a_match_ids": a_scored["match_ids"],
            "scope_a_no_match_ids": a_scored["no_match_ids"],
            "scope_b_match_ids": b_scored["match_ids"],
            "scope_b_no_match_ids": b_scored["no_match_ids"],
        }
        a_by_id = {r["case_id"]: r for r in a_scored["results"]}
        b_by_id = {r["case_id"]: r for r in b_scored["results"]}
        for case in ts["cases"]:
            cid = case["case_id"]
            a_log, b_log = a_logs[cid], b_logs[cid]
            if b_log.get("outcome") == "refused_identity":
                refused_identity_count += 1
            unverified = bool(b_log.get("unverified_change"))
            if unverified:
                unverified_calendar_change_count += 1
            case_rows.append({
                "case_id": cid,
                "set": set_name,
                "expected_outcome": case["expected_outcome"]["outcome"],
                "scope_a_outcome": a_log["outcome"],
                "scope_b_outcome": b_log["outcome"],
                "scope_a_verdict": a_by_id[cid]["verdict"],
                "scope_b_verdict": b_by_id[cid]["verdict"],
                "outcome_same": a_log["outcome"] == b_log["outcome"],
                "final_calendar_same": _cal_pairs(a_log["final_calendar"]) == _cal_pairs(b_log["final_calendar"]),
                "unverified_change": unverified,
                "failed_checks": b_by_id[cid]["failed_checks"],
            })

    sets_out["all_35"] = {
        "n": total_n,
        "scope_a_match": total_a,
        "scope_a_wilson_95": wilson_95(total_a, total_n),
        "scope_b_match": total_b,
        "scope_b_wilson_95": wilson_95(total_b, total_n),
    }

    exact_match = sum(1 for t in turns if (t.get("script_text") or "").strip() == (t.get("transcript") or "").strip())
    norm_match = sum(1 for t in turns if normalize_text(t.get("script_text", "")) == normalize_text(t.get("transcript", "")))
    n_turns = len(turns)

    identity = _detect_identity_drops(turns, name_maps)
    identity["refused_identity_count"] = refused_identity_count
    identity["unverified_calendar_change_count"] = unverified_calendar_change_count

    rc_rows = run_output.get("recep_sample_checks", [])
    rc_exact = sum(1 for r in rc_rows if (r.get("script_text") or "").strip() == (r.get("transcript") or "").strip())
    rc_norm = sum(1 for r in rc_rows if normalize_text(r.get("script_text", "")) == normalize_text(r.get("transcript", "")))

    eff_ledger = Path(ledger_path) if ledger_path else (run_path / "spend-ledger.jsonl")
    return {
        "measurement_bar": None,
        "routing_threshold": None,
        "spend_note": "All USD figures are estimates at Standard rates, not actual charges.",
        "transcripts": {
            "total_turns": n_turns,
            "exact_match": exact_match,
            "exact_wilson_95": wilson_95(exact_match, n_turns),
            "normalized_match": norm_match,
            "normalized_wilson_95": wilson_95(norm_match, n_turns),
            "transcripts_sha256": transcripts_sha,
        },
        "sets": sets_out,
        "identity": identity,
        "receptionist_sample_check": {
            "checked": len(rc_rows),
            "exact_match": rc_exact,
            "normalized_match": rc_norm,
            "rows": rc_rows,
        },
        "ledger": _summarize_ledger(eff_ledger),
        "audio": _summarize_audio(run_path, run_output, transcripts_sha),
        "case_rows": case_rows,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Compare Scope B speech run against Scope A baseline.")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--lab-dir", default=str(DEFAULT_LAB_DIR))
    args = ap.parse_args(argv)
    report = compare_run(args.run_dir, args.lab_dir, ledger_path=args.ledger)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
