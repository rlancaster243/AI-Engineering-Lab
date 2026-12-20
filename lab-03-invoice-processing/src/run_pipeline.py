#!/usr/bin/env python3
"""Run the Lab 03 WP-2 fake-OCR extraction pipeline on the invoice corpus."""

import argparse
import json
from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent
DEFAULT_LAB_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from extractor import empty_record, extract
from fake_ocr import fake_ocr

SCHEMA_VERSION = "1"
PACKET = "L0205-W2-L03-WP2"
OCR_NAME = "fake_ocr"


def run_pipeline(lab_root: Path, out_path: Path) -> int:
    corpus_dir = lab_root / "corpus" / "invoices"
    try:
        entries = sorted(
            p for p in corpus_dir.iterdir() if p.is_file() and p.suffix == ".txt"
        )
    except OSError as exc:
        print(f"error: cannot read corpus directory {corpus_dir}: {exc}", file=sys.stderr)
        return 1

    records: list[dict] = []
    for path in entries:
        inv_id = path.stem
        try:
            text = fake_ocr(path)
        except (OSError, UnicodeDecodeError) as exc:
            records.append(empty_record(inv_id, f"read error: {exc}"))
            continue
        records.append(extract(text, inv_id))

    payload = {
        "schema_version": SCHEMA_VERSION,
        "packet": PACKET,
        "ocr": OCR_NAME,
        "records": records,
    }

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot write output file {out_path}: {exc}", file=sys.stderr)
        return 1

    missing_fields = sum(len(rec.get("missing", [])) for rec in records)
    print(
        f"pipeline: invoices={len(entries)} records={len(records)} "
        f"missing_fields={missing_fields}"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab-root",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Path to the lab-03-invoice-processing directory.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output JSON file path (default: <lab-root>/outputs/extracted.json).",
    )
    args = parser.parse_args(argv)
    lab_root = args.lab_root
    out_path = args.out if args.out is not None else lab_root / "outputs" / "extracted.json"
    return run_pipeline(lab_root, out_path)


if __name__ == "__main__":
    raise SystemExit(main())
