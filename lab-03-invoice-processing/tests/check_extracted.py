#!/usr/bin/env python3
"""Structure check for Lab 03 WP-2 outputs/extracted.json.

Checks schema, types, record count/order, format constraints, and consistency
between null fields and the 'missing' list. Does not validate invoice arithmetic
or read ground truth.
"""

import argparse
from datetime import date
import json
from pathlib import Path
import re

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent

TOP_KEYS = {"schema_version", "packet", "ocr", "records"}
RECORD_KEYS = {
    "invoice_id",
    "vendor_id",
    "vendor_name",
    "invoice_date",
    "currency",
    "line_items",
    "subtotal",
    "tax",
    "total",
    "missing",
}
LINE_ITEM_KEYS = {"line_no", "description", "quantity", "unit_price", "amount"}
MISSING_ENTRY_KEYS = {"field", "reason"}
EXPECTED_IDS = [f"INV-{i:03d}" for i in range(1, 33)]

MONEY_RE = re.compile(r"[0-9]+\.[0-9]{2}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _is_pos_int(val) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val > 0


def _is_nonempty_str(val) -> bool:
    return isinstance(val, str) and bool(val.strip())


def _is_valid_date(val) -> bool:
    if not isinstance(val, str) or not DATE_RE.fullmatch(val):
        return False
    try:
        date.fromisoformat(val)
    except ValueError:
        return False
    return True


def _is_money(val) -> bool:
    return isinstance(val, str) and bool(MONEY_RE.fullmatch(val))


def check_extracted(path: Path) -> tuple[list[str], int]:
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"FAIL - input_error cannot read/parse {path}: {exc}")
        return [str(exc)], 2

    problems: list[str] = []

    def fail(inv_id: str, detail: str) -> None:
        problems.append(f"FAIL {inv_id} {detail}")

    if not isinstance(data, dict):
        fail("-", "top-level JSON value must be an object")
        for line in problems:
            print(line)
        print(f"Summary: records=0 problems={len(problems)}")
        return problems, 1

    extra_top = sorted(set(data.keys()) - TOP_KEYS)
    missing_top = sorted(TOP_KEYS - set(data.keys()))
    if extra_top:
        fail("-", f"unknown top-level keys: {extra_top}")
    if missing_top:
        fail("-", f"missing top-level keys: {missing_top}")

    if "schema_version" in data and data["schema_version"] != "1":
        fail("-", f"unsupported schema_version: {data['schema_version']!r}")
    if "packet" in data and data["packet"] != "L0205-W2-L03-WP2":
        fail("-", f"packet must be 'L0205-W2-L03-WP2': {data['packet']!r}")
    if "ocr" in data and data["ocr"] != "fake_ocr":
        fail("-", f"ocr must be 'fake_ocr': {data['ocr']!r}")

    records = data.get("records")
    if not isinstance(records, list):
        fail("-", "records must be a list")
        for line in problems:
            print(line)
        print(f"Summary: records=0 problems={len(problems)}")
        return problems, 1

    if len(records) != len(EXPECTED_IDS):
        fail("-", f"expected {len(EXPECTED_IDS)} records, got {len(records)}")

    seen_ids: set[str] = set()
    actual_ids: list[str | None] = []

    for idx, rec in enumerate(records):
        fallback_label = EXPECTED_IDS[idx] if idx < len(EXPECTED_IDS) else f"index:{idx}"
        if not isinstance(rec, dict):
            fail(fallback_label, "record must be an object")
            actual_ids.append(None)
            continue

        inv_id_raw = rec.get("invoice_id")
        label = inv_id_raw if _is_nonempty_str(inv_id_raw) else fallback_label
        actual_ids.append(inv_id_raw if isinstance(inv_id_raw, str) else None)

        extra_keys = sorted(set(rec.keys()) - RECORD_KEYS)
        missing_keys = sorted(RECORD_KEYS - set(rec.keys()))
        if extra_keys:
            fail(label, f"unknown record keys: {extra_keys}")
        if missing_keys:
            fail(label, f"missing record keys: {missing_keys}")

        if _is_nonempty_str(inv_id_raw):
            if inv_id_raw in seen_ids:
                fail(label, f"duplicate invoice_id: {inv_id_raw}")
            seen_ids.add(inv_id_raw)
        elif inv_id_raw is not None:
            fail(label, f"invoice_id must be non-empty string or null: {inv_id_raw!r}")

        null_fields: set[str] = set()
        if "invoice_id" in rec and rec["invoice_id"] is None:
            null_fields.add("invoice_id")

        for str_key in ("vendor_id", "vendor_name", "currency"):
            if str_key not in rec:
                continue
            val = rec[str_key]
            if val is None:
                null_fields.add(str_key)
            elif not _is_nonempty_str(val):
                fail(label, f"{str_key} must be non-empty string or null: {val!r}")

        if "invoice_date" in rec:
            val = rec["invoice_date"]
            if val is None:
                null_fields.add("invoice_date")
            elif not _is_valid_date(val):
                fail(label, f"invoice_date must be valid YYYY-MM-DD or null: {val!r}")

        for money_key in ("subtotal", "tax", "total"):
            if money_key not in rec:
                continue
            val = rec[money_key]
            if val is None:
                null_fields.add(money_key)
            elif not _is_money(val):
                fail(label, f"{money_key} must match ^[0-9]+\\.[0-9]{{2}}$ or be null: {val!r}")

        if "line_items" in rec:
            items = rec["line_items"]
            if items is None:
                null_fields.add("line_items")
            elif not isinstance(items, list):
                fail(label, "line_items must be a list or null")
            elif not items:
                fail(label, "line_items must be a non-empty list or null")
            else:
                for pos, item in enumerate(items, start=1):
                    if not isinstance(item, dict):
                        fail(label, f"line_items[{pos}] must be an object")
                        continue
                    extra_li = sorted(set(item.keys()) - LINE_ITEM_KEYS)
                    missing_li = sorted(LINE_ITEM_KEYS - set(item.keys()))
                    if extra_li:
                        fail(label, f"line_items[{pos}] unknown keys: {extra_li}")
                    if missing_li:
                        fail(label, f"line_items[{pos}] missing keys: {missing_li}")

                    for int_key in ("line_no", "quantity"):
                        if int_key not in item:
                            continue
                        val = item[int_key]
                        if val is None:
                            null_fields.add(f"line_items[{pos}].{int_key}")
                        elif not _is_pos_int(val):
                            fail(
                                label,
                                f"line_items[{pos}].{int_key} must be positive int or null: {val!r}",
                            )

                    if "description" in item:
                        val = item["description"]
                        if val is None:
                            null_fields.add(f"line_items[{pos}].description")
                        elif not _is_nonempty_str(val):
                            fail(
                                label,
                                f"line_items[{pos}].description must be non-empty string or null: {val!r}",
                            )

                    for m_key in ("unit_price", "amount"):
                        if m_key not in item:
                            continue
                        val = item[m_key]
                        if val is None:
                            null_fields.add(f"line_items[{pos}].{m_key}")
                        elif not _is_money(val):
                            fail(
                                label,
                                f"line_items[{pos}].{m_key} must match ^[0-9]+\\.[0-9]{{2}}$ or be null: {val!r}",
                            )

        missing_list = rec.get("missing")
        reported_missing: set[str] = set()
        if "missing" in rec:
            if not isinstance(missing_list, list):
                fail(label, "missing must be a list")
            else:
                for m_idx, entry in enumerate(missing_list):
                    if not isinstance(entry, dict) or set(entry.keys()) != MISSING_ENTRY_KEYS:
                        fail(
                            label,
                            f"missing[{m_idx}] must be an object with keys ['field', 'reason']",
                        )
                        continue
                    field_name = entry["field"]
                    reason = entry["reason"]
                    if not _is_nonempty_str(field_name) or not _is_nonempty_str(reason):
                        fail(
                            label,
                            f"missing[{m_idx}] field and reason must be non-empty strings",
                        )
                        continue
                    if field_name in reported_missing:
                        fail(label, f"duplicate missing entry for field {field_name!r}")
                    reported_missing.add(field_name)

        for field_name in sorted(null_fields - reported_missing):
            fail(label, f"null field {field_name!r} has no matching entry in missing")
        for field_name in sorted(reported_missing - null_fields):
            fail(label, f"missing entry {field_name!r} does not correspond to a null field")

    if len(records) == len(EXPECTED_IDS) and actual_ids != EXPECTED_IDS:
        for idx, (got, exp) in enumerate(zip(actual_ids, EXPECTED_IDS)):
            if got != exp:
                fail(
                    got if got else f"index:{idx}",
                    f"record order mismatch at position {idx + 1}: expected {exp}, got {got!r}",
                )

    for line in problems:
        print(line)
    print(f"Summary: records={len(records)} problems={len(problems)}")
    return problems, (0 if not problems else 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab-root",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Path to the lab-03-invoice-processing directory.",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Path to extracted JSON file (default: <lab-root>/outputs/extracted.json).",
    )
    args = parser.parse_args(argv)
    target = args.file if args.file is not None else args.lab_root / "outputs" / "extracted.json"
    _, code = check_extracted(target)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
