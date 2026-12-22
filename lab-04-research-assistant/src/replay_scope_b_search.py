"""Offline replay and integrity verifier for Lab 04 Scope B Gemini search snapshots."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from gemini_search_client import check_no_symlinks, parse_grounded_response, validate_safe_path
from run_scope_b_search import load_probe_questions

_MANIFEST_RE = re.compile(r"^([0-9a-f]{64})  ([A-Za-z0-9._-]+\.json)$")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verify_and_load_snapshots(
    evidence_dir: Path | str,
    lab_root: Path | str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, str], str]:
    """Verify MANIFEST.sha256 and all snapshot files strictly, then re-parse offline."""
    ev_dir = Path(os.path.abspath(str(evidence_dir)))
    check_no_symlinks(ev_dir)
    snap_dir = ev_dir / "snapshots"
    check_no_symlinks(snap_dir)
    if not snap_dir.is_dir():
        raise ValueError(f"snapshots directory missing: {snap_dir}")

    manifest_path = snap_dir / "MANIFEST.sha256"
    if os.path.islink(manifest_path) or not manifest_path.is_file():
        raise ValueError(f"manifest missing or not a regular file: {manifest_path}")
    manifest_bytes = manifest_path.read_bytes()
    manifest_text = manifest_bytes.decode("utf-8")
    lines = manifest_text.splitlines()
    if not lines:
        raise ValueError("MANIFEST.sha256 is empty")

    expected: dict[str, str] = {}
    for idx, line in enumerate(lines, 1):
        match = _MANIFEST_RE.match(line)
        if not match:
            raise ValueError(f"malformed manifest line {idx}: {line!r}")
        digest, fname = match.groups()
        if fname in expected:
            raise ValueError(f"duplicate manifest entry: {fname}")
        expected[fname] = digest

    actual_files: set[str] = set()
    for entry in os.scandir(snap_dir):
        if entry.name == "MANIFEST.sha256":
            continue
        if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
            raise ValueError(f"non-regular or symlink entry in snapshots/: {entry.name}")
        actual_files.add(entry.name)

    missing = sorted(set(expected) - actual_files)
    if missing:
        raise ValueError(f"missing snapshot files: {missing}")
    extra = sorted(actual_files - set(expected))
    if extra:
        raise ValueError(f"unlisted snapshot files: {extra}")

    qtext_by_id = {q["id"]: q["text"] for q in load_probe_questions(lab_root)}
    records: list[dict[str, Any]] = []
    verified_hashes: dict[str, str] = {}

    for fname in sorted(expected):
        fpath = snap_dir / fname
        raw_bytes = fpath.read_bytes()
        actual_sha = _sha256_bytes(raw_bytes)
        if actual_sha != expected[fname]:
            raise ValueError(f"sha256 mismatch for {fname}: expected {expected[fname]}, got {actual_sha}")
        verified_hashes[fname] = actual_sha
        raw_obj = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(raw_obj, dict):
            raise ValueError(f"snapshot JSON must be an object: {fname}")
        qid = fname[:-5]
        records.append(parse_grounded_response(raw_obj, qid, qtext_by_id.get(qid, "")))

    return records, verified_hashes, _sha256_bytes(manifest_bytes)


def replay(
    evidence_dir: Path | str,
    out_path: Path | str | None = None,
    check_parsed_path: Path | str | None = None,
    lab_root: Path | str | None = None,
) -> int:
    """Run offline snapshot verification and replay; return 0 on match/success, 2 on error."""
    try:
        ev_dir = Path(os.path.abspath(str(evidence_dir)))
        check_no_symlinks(ev_dir)
        safe_out = validate_safe_path(out_path) if out_path is not None else None
        records, verified_hashes, manifest_sha = verify_and_load_snapshots(ev_dir, lab_root=lab_root)
    except (ValueError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"replay error: {exc}", file=sys.stderr)
        return 2

    target_check: Path | None = None
    if check_parsed_path is not None:
        target_check = Path(os.path.abspath(str(check_parsed_path)))
    elif safe_out is None and (ev_dir / "parsed-records.json").exists():
        target_check = ev_dir / "parsed-records.json"

    if target_check is not None:
        try:
            check_no_symlinks(target_check)
            stored = json.loads(target_check.read_bytes().decode("utf-8"))
        except (ValueError, OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"replay error reading parsed records: {exc}", file=sys.stderr)
            return 2
        if not isinstance(stored, dict) or stored.get("records") != records:
            print("replay mismatch: re-parsed records differ from stored parsed-records.json", file=sys.stderr)
            return 2

    if safe_out is not None:
        try:
            safe_out.parent.mkdir(parents=True, exist_ok=True)
            doc = {
                "schema_version": "lab04-scope-b-search-replay-v1",
                "question_count": len(records),
                "snapshot_manifest_sha256": manifest_sha,
                "snapshot_hashes": verified_hashes,
                "records": records,
            }
            safe_out.write_bytes((json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        except OSError as exc:
            print(f"replay error writing output: {exc}", file=sys.stderr)
            return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify and replay Lab 04 Scope B Gemini search snapshots offline.")
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--out", default=None)
    parser.add_argument("--check-parsed", default=None)
    parser.add_argument("--lab-root", default=None)
    args = parser.parse_args(argv)
    return replay(
        evidence_dir=args.evidence_dir,
        out_path=args.out,
        check_parsed_path=args.check_parsed,
        lab_root=args.lab_root,
    )


if __name__ == "__main__":
    raise SystemExit(main())
