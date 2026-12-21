#!/usr/bin/env python3
"""Follow-up L03-2 measurement path calling detect_threshold_signals_wp6."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
LAB_ROOT = TESTS_DIR.parent
DEFAULT_RESULT_PATH = LAB_ROOT / "outputs" / "wp4-result.json"
DEFAULT_OUT_PATH = LAB_ROOT / "outputs" / "fu-signals.json"
PROTECTED_OUT_PATH = (LAB_ROOT / "outputs" / "wp5-measurement.json").resolve()
PACKET_ID = "L0205-W7-L03-FU"
DETECTOR_NAME = "tests/wp6_signals.py:detect_threshold_signals_wp6"

if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from wp6_signals import detect_threshold_signals_wp6  # noqa: E402


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(LAB_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--result", type=Path, default=DEFAULT_RESULT_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH)
    args = parser.parse_args(argv)

    if args.out.resolve() == PROTECTED_OUT_PATH:
        print(f"error: refusing to write protected output {args.out}")
        return 2

    try:
        raw = args.result.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}")
        return 2

    if not isinstance(data, dict):
        print("error: result JSON must be an object")
        return 2

    records = data.get("records")
    routed = data.get("routed")
    if not isinstance(records, list) or not isinstance(routed, list):
        print("error: 'records' and 'routed' must be lists")
        return 2

    sha256_hex = hashlib.sha256(raw).hexdigest()
    result = detect_threshold_signals_wp6(records, routed)

    record = {
        "schema_version": "1",
        "packet": PACKET_ID,
        "detector": DETECTOR_NAME,
        "source_result": {
            "path": _display_path(args.result),
            "sha256": sha256_hex,
        },
        "threshold_signals": result,
        "routing_threshold": None,
    }

    try:
        payload = json.dumps(record, indent=2, allow_nan=False) + "\n"
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"error: cannot write {args.out}: {exc}")
        return 2

    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
