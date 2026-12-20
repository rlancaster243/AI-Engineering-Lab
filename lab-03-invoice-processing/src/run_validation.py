#!/usr/bin/env python3
"""Run Lab 03 WP-3 validation and routing on extracted records and failure cases."""

import argparse
import json
from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent
DEFAULT_LAB_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from router import route_record
from validator import load_date_range, load_registry, validate_record

SCHEMA_VERSION = "1"
PACKET = "L0205-W3-L03-WP3"


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def run_validation(lab_root: Path, out_path: Path) -> int:
    extracted_path = lab_root / "outputs" / "extracted.json"
    cases_path = lab_root / "cases" / "wp3-failure-cases.json"
    registry_path = lab_root / "corpus" / "vendor-registry.json"
    date_range_path = lab_root / "corpus" / "date-range.json"

    try:
        extracted = _load_json(extracted_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read extracted file {extracted_path}: {exc}", file=sys.stderr)
        return 1

    try:
        cases_data = _load_json(cases_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read cases file {cases_path}: {exc}", file=sys.stderr)
        return 1

    try:
        registry = load_registry(registry_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read vendor registry {registry_path}: {exc}", file=sys.stderr)
        return 1

    try:
        date_range = load_date_range(date_range_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read date range {date_range_path}: {exc}", file=sys.stderr)
        return 1

    if not isinstance(extracted, dict) or not isinstance(extracted.get("records"), list):
        print(f"error: {extracted_path} must contain a 'records' list", file=sys.stderr)
        return 1
    if not isinstance(cases_data, dict) or not isinstance(cases_data.get("cases"), list):
        print(f"error: {cases_path} must contain a 'cases' list", file=sys.stderr)
        return 1

    routed_invoices: list[dict] = []
    counts = {"pass": 0, "fail": 0, "human-review": 0}
    for record in extracted["records"]:
        findings = validate_record(record, registry, date_range)
        routed = route_record(record, findings)
        routed_invoices.append(routed)
        counts[routed["route"]] = counts.get(routed["route"], 0) + 1

    routed_cases: list[dict] = []
    for case in cases_data["cases"]:
        if not isinstance(case, dict):
            case_id = None
            record = case
        else:
            case_id = case.get("case_id")
            record = case.get("record")
        findings = validate_record(record, registry, date_range)
        routed = route_record(record, findings)
        routed_case = {"case_id": case_id}
        routed_case.update(routed)
        routed_cases.append(routed_case)

    payload = {
        "schema_version": SCHEMA_VERSION,
        "packet": PACKET,
        "invoices": routed_invoices,
        "cases": routed_cases,
    }

    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"error: cannot write output file {out_path}: {exc}", file=sys.stderr)
        return 1

    print(
        f"validation: invoices={len(routed_invoices)} "
        f"pass={counts['pass']} fail={counts['fail']} "
        f"human-review={counts['human-review']} cases={len(routed_cases)}"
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
        help="Output JSON file path (default: <lab-root>/outputs/routed.json).",
    )
    args = parser.parse_args(argv)
    lab_root = args.lab_root
    out_path = args.out if args.out is not None else lab_root / "outputs" / "routed.json"
    return run_validation(lab_root, out_path)


if __name__ == "__main__":
    raise SystemExit(main())
