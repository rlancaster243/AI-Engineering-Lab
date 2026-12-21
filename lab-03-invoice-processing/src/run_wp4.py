#!/usr/bin/env python3
"""Run Lab 03 WP-4 Scope A OCR adapter, extraction, validation, and routing."""

import argparse
import json
import math
from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent
DEFAULT_LAB_ROOT = SRC_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from extractor import empty_record, extract
from ocr_adapter import RESULT_KEYS, chosen_adapter_name, error_result, select_adapter
from router import route_record
from validator import load_date_range, load_registry, validate_record

SCHEMA_VERSION = "1"
PACKET = "L0205-W4-L03-WP4"
SCOPE = "A"

RECORD_FIELDS = (
    "invoice_id",
    "vendor_id",
    "vendor_name",
    "invoice_date",
    "currency",
    "line_items",
    "subtotal",
    "tax",
    "total",
)


def _is_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _normalize_record(raw: object, fallback_id: str) -> tuple[dict, bool]:
    """Normalize a record-kind adapter payload to the extractor schema.

    Returns (record, is_ocr_error).
    """
    if not isinstance(raw, dict):
        return empty_record(fallback_id, "ocr error: record result is not an object"), True

    raw_missing = raw.get("missing")
    missing: list = []
    named_fields: set[str] = set()
    if isinstance(raw_missing, list):
        for entry in raw_missing:
            missing.append(entry)
            if isinstance(entry, dict) and isinstance(entry.get("field"), str):
                named_fields.add(entry["field"])
            elif isinstance(entry, str):
                named_fields.add(entry)

    record: dict = {}
    for field in RECORD_FIELDS:
        if field == "invoice_id":
            inv_id = raw.get("invoice_id")
            if not isinstance(inv_id, str) or not inv_id.strip():
                record["invoice_id"] = fallback_id
                if "invoice_id" not in named_fields:
                    missing.append(
                        {"field": "invoice_id", "reason": "invoice_id missing from adapter record"}
                    )
                    named_fields.add("invoice_id")
            else:
                record["invoice_id"] = inv_id
        elif field in raw:
            record[field] = raw[field]
            if raw[field] is None and field not in named_fields:
                missing.append(
                    {"field": field, "reason": "null value from adapter record with no missing entry"}
                )
                named_fields.add(field)
        else:
            record[field] = None
            if field not in named_fields:
                missing.append({"field": field, "reason": "missing from adapter record"})
                named_fields.add(field)
    record["missing"] = missing

    try:
        json.dumps(record, allow_nan=False)
    except (TypeError, ValueError):
        return empty_record(fallback_id, "ocr error: record is not valid JSON"), True

    return record, False


def _call_adapter(adapter_fn, adapter_name: str, path: Path) -> dict:
    try:
        result = adapter_fn(path)
    except Exception as exc:
        return error_result(
            adapter_name,
            str(path),
            f"adapter exception ({type(exc).__name__}): {exc}",
        )
    if not isinstance(result, dict):
        return error_result(adapter_name, str(path), "adapter returned non-object result")
    return result


def run_wp4(lab_root: Path, adapter_cli: str | None = None, out_path: Path | None = None) -> int:
    adapter_name = chosen_adapter_name(adapter_cli)
    adapter_fn = select_adapter(adapter_name)
    if adapter_fn is None:
        print(f"error: unknown adapter {adapter_name!r}", file=sys.stderr)
        return 2

    target_out = out_path if out_path is not None else lab_root / "outputs" / "wp4-result.json"
    corpus_dir = lab_root / "corpus"
    invoices_dir = corpus_dir / "invoices"
    registry_path = corpus_dir / "vendor-registry.json"
    date_range_path = corpus_dir / "date-range.json"

    try:
        registry = load_registry(registry_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read vendor registry {registry_path}: {exc}", file=sys.stderr)
        return 2

    try:
        date_range = load_date_range(date_range_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read date range {date_range_path}: {exc}", file=sys.stderr)
        return 2

    try:
        entries = sorted(
            p for p in invoices_dir.iterdir() if p.is_file() and p.suffix == ".txt"
        )
    except OSError as exc:
        print(f"error: cannot read invoices directory {invoices_dir}: {exc}", file=sys.stderr)
        return 2

    records: list[dict] = []
    routed_records: list[dict] = []
    adapter_runs: dict[str, int] = {}
    ocr_errors = 0
    counts = {"pass": 0, "fail": 0, "human-review": 0}

    for path in entries:
        inv_id = path.stem
        result = _call_adapter(adapter_fn, adapter_name, path)
        reported_adapter = result.get("adapter")
        run_name = (
            reported_adapter
            if isinstance(reported_adapter, str) and reported_adapter
            else adapter_name
        )
        adapter_runs[run_name] = adapter_runs.get(run_name, 0) + 1

        status = result.get("status")
        kind = result.get("kind")
        confidence = result.get("confidence")
        missing_keys = [k for k in RESULT_KEYS if k not in result]

        if status != "ok":
            raw_reason = result.get("reason")
            reason = raw_reason.strip() if isinstance(raw_reason, str) and raw_reason.strip() else "unknown adapter error"
            ocr_errors += 1
            rec = empty_record(inv_id, f"ocr error: {reason}")
        elif missing_keys:
            ocr_errors += 1
            rec = empty_record(
                inv_id,
                f"ocr error: contract violation missing required keys: {', '.join(missing_keys)}",
            )
        elif reported_adapter != adapter_name:
            ocr_errors += 1
            rec = empty_record(
                inv_id,
                f"ocr error: adapter name mismatch {reported_adapter!r} != {adapter_name!r}",
            )
        elif confidence is not None and not _is_finite_number(confidence):
            ocr_errors += 1
            rec = empty_record(
                inv_id,
                f"ocr error: invalid confidence {confidence!r}",
            )
        elif result["reason"] is not None:
            ocr_errors += 1
            rec = empty_record(
                inv_id,
                f"ocr error: contract violation ok result has non-null reason {result['reason']!r}",
            )
        elif kind == "text":
            text = result.get("text")
            if result["record"] is not None:
                ocr_errors += 1
                rec = empty_record(
                    inv_id,
                    "ocr error: contract violation ok text result has non-null record",
                )
            elif isinstance(text, str):
                rec = extract(text, inv_id)
            else:
                ocr_errors += 1
                rec = empty_record(inv_id, "ocr error: text result has non-string text")
        elif kind == "record":
            if result["text"] is not None:
                ocr_errors += 1
                rec = empty_record(
                    inv_id,
                    "ocr error: contract violation ok record result has non-null text",
                )
            else:
                rec, is_err = _normalize_record(result.get("record"), inv_id)
                if is_err:
                    ocr_errors += 1
        else:
            ocr_errors += 1
            rec = empty_record(inv_id, f"ocr error: invalid result kind {kind!r}")

        records.append(rec)
        findings = validate_record(rec, registry, date_range)
        routed = route_record(rec, findings)
        routed_records.append(routed)
        route_name = routed["route"]
        counts[route_name] = counts.get(route_name, 0) + 1

    payload = {
        "schema_version": SCHEMA_VERSION,
        "packet": PACKET,
        "scope": SCOPE,
        "adapter": adapter_name,
        "adapter_runs": adapter_runs,
        "ocr_errors": ocr_errors,
        "records": records,
        "routed": routed_records,
    }

    try:
        serialized = json.dumps(payload, indent=2, allow_nan=False) + "\n"
        target_out.parent.mkdir(parents=True, exist_ok=True)
        target_out.write_text(serialized, encoding="utf-8")
    except (OSError, TypeError, ValueError) as exc:
        print(f"error: cannot write output file {target_out}: {exc}", file=sys.stderr)
        return 2

    print(
        f"wp4: adapter={adapter_name} invoices={len(entries)} "
        f"pass={counts['pass']} fail={counts['fail']} "
        f"human-review={counts['human-review']} ocr_errors={ocr_errors}"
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
        "--adapter",
        type=str,
        default=None,
        help="OCR adapter name (overrides LAB03_OCR_ADAPTER; default: fake_ocr).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output JSON file path (default: <lab-root>/outputs/wp4-result.json).",
    )
    args = parser.parse_args(argv)
    return run_wp4(args.lab_root, adapter_cli=args.adapter, out_path=args.out)


if __name__ == "__main__":
    raise SystemExit(main())
