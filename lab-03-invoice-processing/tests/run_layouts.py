#!/usr/bin/env python3
"""Runner for Lab 03 other invoice layouts (L03-LAYOUTS).

Reads each plain-text fixture through src/fake_ocr.py, adapts it with
src/layout_adapter.py, validates with src/validator.py, and routes with
src/router.py. Writes outputs/layouts-result.json (or --out). Does not read
any ground truth file.
"""

import argparse
import json
from pathlib import Path
import sys

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import fake_ocr  # noqa: E402
import layout_adapter  # noqa: E402
import router  # noqa: E402
import validator  # noqa: E402

DEFAULT_FIXTURES_DIR = LAB_ROOT / "fixtures" / "layouts"
DEFAULT_OUT = LAB_ROOT / "outputs" / "layouts-result.json"
REGISTRY_PATH = LAB_ROOT / "corpus" / "vendor-registry.json"
DATE_RANGE_PATH = LAB_ROOT / "corpus" / "date-range.json"


def run_layouts(fixtures_dir: Path, out_path: Path) -> dict:
    """Process all *.txt fixtures in fixtures_dir and write JSON to out_path."""
    if not fixtures_dir.is_dir():
        raise FileNotFoundError(f"fixtures directory not found: {fixtures_dir}")

    registry = validator.load_registry(REGISTRY_PATH)
    date_range = validator.load_date_range(DATE_RANGE_PATH)

    txt_files = sorted(p for p in fixtures_dir.iterdir() if p.is_file() and p.suffix == ".txt")
    results: list[dict] = []
    for path in txt_files:
        text = fake_ocr.fake_ocr(path)
        layout_id, record = layout_adapter.adapt(text)
        findings = validator.validate_record(record, registry, date_range)
        routed = router.route_record(record, findings)
        results.append(
            {
                "fixture_id": path.stem,
                "layout": layout_id,
                "record": record,
                "route": routed["route"],
                "route_reason": routed["reason"],
                "findings": findings,
            }
        )

    payload = {
        "schema_version": "1",
        "packet": "L03-LAYOUTS",
        "fixtures": results,
        "bar": None,
        "routing_threshold": None,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run layout adapter, validator, and router on fixtures.")
    parser.add_argument("--fixtures-dir", type=Path, default=DEFAULT_FIXTURES_DIR)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    try:
        run_layouts(args.fixtures_dir, args.out)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
