#!/usr/bin/env python3
"""Compare Lab 03 WP-2 extracted records against tests/ground-truth.json.

This is the only WP-2 script that reads ground truth. It records exact-match
counts only and sets no bar, threshold, or pass/fail verdict.
"""

import argparse
import json
from pathlib import Path

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent

COMPARE_FIELDS = (
    "vendor_id",
    "vendor_name",
    "invoice_date",
    "currency",
    "line_items",
    "subtotal",
    "tax",
    "total",
)


def _strict_equal(a, b) -> bool:
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_strict_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return set(a.keys()) == set(b.keys()) and all(
            _strict_equal(a[k], b[k]) for k in a
        )
    return a == b


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def compare_extracted(extracted_path: Path, gt_path: Path) -> int:
    try:
        extracted = _load_json(extracted_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read/parse extracted file {extracted_path}: {exc}")
        return 2

    try:
        gt = _load_json(gt_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read/parse ground-truth file {gt_path}: {exc}")
        return 2

    if not isinstance(extracted, dict) or not isinstance(extracted.get("records"), list):
        print(f"error: extracted file {extracted_path} must contain a 'records' list")
        return 2
    if not isinstance(gt, dict) or not isinstance(gt.get("invoices"), list):
        print(f"error: ground-truth file {gt_path} must contain an 'invoices' list")
        return 2

    ext_by_id: dict[str, dict] = {}
    unidentified = 0
    for rec in extracted["records"]:
        if not isinstance(rec, dict):
            print(f"error: non-object record in {extracted_path}")
            return 2
        inv_id = rec.get("invoice_id")
        if inv_id is None:
            unidentified += 1
            continue
        if not isinstance(inv_id, str) or not inv_id.strip():
            print(f"error: invalid invoice_id {inv_id!r} in {extracted_path}")
            return 2
        if inv_id in ext_by_id:
            print(f"error: duplicate invoice_id {inv_id!r} in {extracted_path}")
            return 2
        ext_by_id[inv_id] = rec

    gt_invoices = gt["invoices"]
    gt_ids: set[str] = set()
    for gt_rec in gt_invoices:
        if not isinstance(gt_rec, dict) or not isinstance(gt_rec.get("invoice_id"), str):
            print(f"error: invalid invoice entry in {gt_path}")
            return 2
        if gt_rec["invoice_id"] in gt_ids:
            print(f"error: duplicate invoice_id {gt_rec['invoice_id']!r} in {gt_path}")
            return 2
        gt_ids.add(gt_rec["invoice_id"])
    total = len(gt_invoices)
    field_matches = {f: 0 for f in COMPARE_FIELDS}
    field_mismatches = {f: 0 for f in COMPARE_FIELDS}
    vendor_match = 0
    vendor_mismatch = 0
    all_fields_match = 0
    mismatch_lines: list[str] = []
    mismatch_ids: list[str] = []

    for gt_rec in gt_invoices:
        if not isinstance(gt_rec, dict) or not isinstance(gt_rec.get("invoice_id"), str):
            print(f"error: invalid invoice entry in {gt_path}")
            return 2
        inv_id = gt_rec["invoice_id"]
        ext_rec = ext_by_id.get(inv_id)
        rec_ok = True
        rec_field_ok: dict[str, bool] = {}

        for field in COMPARE_FIELDS:
            if ext_rec is None or field not in ext_rec:
                matched = False
            else:
                ext_val = ext_rec[field]
                gt_val = gt_rec.get(field)
                matched = ext_val is not None and _strict_equal(ext_val, gt_val)

            rec_field_ok[field] = matched
            if matched:
                field_matches[field] += 1
            else:
                field_mismatches[field] += 1
                rec_ok = False
                mismatch_lines.append(f"mismatch {inv_id} {field}")

        if rec_field_ok["vendor_id"] and rec_field_ok["vendor_name"]:
            vendor_match += 1
        else:
            vendor_mismatch += 1

        if rec_ok:
            all_fields_match += 1
        else:
            mismatch_ids.append(inv_id)

    for field in COMPARE_FIELDS:
        print(
            f"field {field}: match={field_matches[field]} "
            f"mismatch={field_mismatches[field]} of {total}"
        )
    print(
        f"vendor (vendor_id and vendor_name): match={vendor_match} "
        f"mismatch={vendor_mismatch} of {total}"
    )
    print(f"records_all_fields_match={all_fields_match} of {total}")
    for line in mismatch_lines:
        print(line)
    ids_text = ", ".join(mismatch_ids) if mismatch_ids else "none"
    print(f"mismatch_invoice_ids: {ids_text}")
    extra_ids = sorted(set(ext_by_id) - gt_ids)
    extra_text = ", ".join(extra_ids) if extra_ids else "none"
    print(f"extracted_ids_not_in_ground_truth: count={len(extra_ids)} ids={extra_text}")
    print(f"extracted_records_without_invoice_id: count={unidentified}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--extracted",
        type=Path,
        default=DEFAULT_LAB_ROOT / "outputs" / "extracted.json",
        help="Path to extracted JSON file.",
    )
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=DEFAULT_LAB_ROOT / "tests" / "ground-truth.json",
        help="Path to ground-truth JSON file.",
    )
    args = parser.parse_args(argv)
    return compare_extracted(args.extracted, args.ground_truth)


if __name__ == "__main__":
    raise SystemExit(main())
