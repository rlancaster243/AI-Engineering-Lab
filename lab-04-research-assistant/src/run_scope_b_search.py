"""Live Scope B Gemini Google Search probe runner with snapshots and spend ledger."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from compare_wp2 import default_fixture
from gemini_search_client import (
    DEFAULT_CAP_USD,
    DEFAULT_NEXT_CALL_ESTIMATE_USD,
    DEFAULT_REQUEST_CAP,
    MODEL,
    PROMPT,
    GeminiSearchClient,
    check_no_symlinks,
    default_transport,
    key_is_set,
    parse_grounded_response,
    scrub_obj,
    validate_safe_path,
)
from gemini_web_search_adapter import GeminiWebSearchAdapter
from wp2_loop import read_questions

DEFAULT_LEDGER_PATH = Path("/workspace/runs/lab04-scope-b-search/spend-ledger.jsonl")
_STOP_REASONS = frozenset({"spend_cap", "request_cap", "ledger_damaged", "missing_key", "model_mismatch"})


def _default_lab_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_file(path: Path) -> str | None:
    if not path.exists() or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as rf:
        for chunk in iter(lambda: rf.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_probe_questions(lab_root: Path | str | None = None) -> list[dict[str, str]]:
    """Load the 22 probe questions (18 L04-Q + 4 WP3-W), projecting only id and text."""
    root = Path(lab_root) if lab_root is not None else _default_lab_root()
    questions = [{"id": qid, "text": qtext} for qid, qtext in read_questions(default_fixture(root))]
    w_data = json.loads((root / "tests" / "wp3-cases.json").read_bytes().decode("utf-8"))
    wp3_web = [{"id": c["id"], "text": c["text"]} for c in w_data["cases"] if str(c["id"]).startswith("WP3-W")]
    return questions + wp3_web


def run_live(
    out_dir: Path | str,
    ledger_path: Path | str,
    lab_root: Path | str | None = None,
    cap_usd: float = DEFAULT_CAP_USD,
    request_cap: int = DEFAULT_REQUEST_CAP,
    next_call_estimate_usd: float = DEFAULT_NEXT_CALL_ESTIMATE_USD,
    chmod_444: bool = True,
    transport: Callable[..., tuple[int, dict[str, Any]]] | None = None,
) -> int:
    """Execute the 22 live grounded search probes and write immutable snapshots + parsed records."""
    if transport is None and not key_is_set():
        return 2
    try:
        safe_out = validate_safe_path(out_dir)
        safe_ledger = validate_safe_path(ledger_path)
        snap_dir = safe_out / "snapshots"
        if os.path.islink(snap_dir):
            return 2
        check_no_symlinks(snap_dir)
    except ValueError:
        return 2

    last_raw: dict[str, Any] = {"data": None}
    base_transport = transport if transport is not None else default_transport

    def _capturing_transport(url: str, body: dict[str, Any], api_key: str, timeout_s: int) -> tuple[int, dict[str, Any]]:
        status, raw = base_transport(url, body, api_key, timeout_s)
        last_raw["data"] = scrub_obj(raw if isinstance(raw, dict) else {"raw": str(raw)})
        return status, raw

    try:
        client = GeminiSearchClient(
            safe_ledger,
            cap_usd=cap_usd,
            request_cap=request_cap,
            next_call_estimate_usd=next_call_estimate_usd,
            transport=_capturing_transport,
        )
    except ValueError:
        return 2
    adapter = GeminiWebSearchAdapter(client)

    questions = load_probe_questions(lab_root)
    snapshots: list[tuple[str, dict[str, Any]]] = []
    records: list[dict[str, Any]] = []

    for q in questions:
        qid, qtext = q["id"], q["text"]
        last_raw["data"] = None
        res = adapter.search(qid, qtext, try_num=1)
        if res.get("stopped_reason") in _STOP_REASONS:
            return 2
        raw_resp = last_raw["data"] if isinstance(last_raw["data"], dict) else {}
        snapshots.append((qid, scrub_obj(raw_resp)))
        records.append(parse_grounded_response(raw_resp, qid, qtext))

    check_no_symlinks(safe_out)
    check_no_symlinks(snap_dir)
    snap_dir.mkdir(parents=True, exist_ok=True)

    manifest_lines: list[str] = []
    written_files: list[Path] = []
    for qid, raw_resp in sorted(snapshots, key=lambda item: item[0]):
        snap_path = snap_dir / f"{qid}.json"
        payload = (json.dumps(raw_resp, indent=2, sort_keys=True) + "\n").encode("utf-8")
        snap_path.write_bytes(payload)
        written_files.append(snap_path)
        manifest_lines.append(f"{_sha256_bytes(payload)}  {qid}.json\n")

    manifest_bytes = "".join(manifest_lines).encode("utf-8")
    manifest_path = snap_dir / "MANIFEST.sha256"
    manifest_path.write_bytes(manifest_bytes)
    written_files.append(manifest_path)

    if chmod_444:
        for path in written_files:
            os.chmod(path, 0o444)

    records.sort(key=lambda r: r["id"])
    doc = {
        "schema_version": "lab04-scope-b-search-records-v1",
        "model": MODEL,
        "prompt": PROMPT,
        "run_date_ct": datetime.now().astimezone().isoformat(timespec="seconds"),
        "question_count": len(records),
        "request_cap": request_cap,
        "spend_cap_usd": cap_usd,
        "ledger_path": str(safe_ledger),
        "ledger_sha256": _sha256_file(safe_ledger),
        "snapshot_manifest_sha256": _sha256_bytes(manifest_bytes),
        "records": records,
    }
    parsed_path = safe_out / "parsed-records.json"
    parsed_path.write_bytes((json.dumps(doc, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return 0


def main(argv: list[str] | None = None) -> int:
    lab_root = _default_lab_root()
    parser = argparse.ArgumentParser(description="Run live Lab 04 Scope B Gemini search probes.")
    parser.add_argument("--out-dir", default=str(lab_root / "docs" / "engineering" / "returns" / "evidence-scope-b-search"))
    parser.add_argument("--ledger", default=str(DEFAULT_LEDGER_PATH))
    parser.add_argument("--lab-root", default=str(lab_root))
    parser.add_argument("--cap-usd", type=float, default=DEFAULT_CAP_USD)
    parser.add_argument("--request-cap", type=int, default=DEFAULT_REQUEST_CAP)
    parser.add_argument("--next-call-estimate-usd", type=float, default=DEFAULT_NEXT_CALL_ESTIMATE_USD)
    parser.add_argument("--no-chmod-444", action="store_true")
    args = parser.parse_args(argv)
    return run_live(
        out_dir=args.out_dir,
        ledger_path=args.ledger,
        lab_root=args.lab_root,
        cap_usd=args.cap_usd,
        request_cap=args.request_cap,
        next_call_estimate_usd=args.next_call_estimate_usd,
        chmod_444=not args.no_chmod_444,
    )


if __name__ == "__main__":
    raise SystemExit(main())
