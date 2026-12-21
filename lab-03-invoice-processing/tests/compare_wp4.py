#!/usr/bin/env python3
"""Compare Lab 03 WP-4 outputs/wp4-result.json against ground truth.

Only comparison scripts read tests/ground-truth.json. Prints counts only and
sets no bar, pass rate, or routing threshold. Exits 0 when comparison runs,
and 2 on any input error (unreadable file, bad structure, or duplicate id).
"""

import argparse
import json
from pathlib import Path

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_PACKET = "L0205-W4-L03-WP4"
EXPECTED_SCOPE = "A"
COMPARE_FIELDS = (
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


class InputError(Exception):
    pass


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"cannot read/parse {path}: {exc}") from exc


def _index(items: list, key: str, where: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for pos, item in enumerate(items):
        if not isinstance(item, dict):
            raise InputError(f"{where}[{pos}] must be an object")
        ident = item.get(key)
        if not isinstance(ident, str) or not ident:
            raise InputError(f"{where}[{pos}] has no non-empty string {key}")
        if ident in out:
            raise InputError(f"duplicate {key} {ident!r} in {where}")
        out[ident] = item
    return out


def _str_list(value) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return value
    return None


def _deep_equal(a, b) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_deep_equal(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_deep_equal(x, y) for x, y in zip(a, b))
    return a == b


def compare(result: dict, gt: dict) -> dict:
    if not isinstance(result, dict):
        raise InputError("result file must be a JSON object")
    if result.get("packet") != EXPECTED_PACKET:
        raise InputError(f"result file 'packet' must be {EXPECTED_PACKET!r}")
    if result.get("scope") != EXPECTED_SCOPE:
        raise InputError(f"result file 'scope' must be {EXPECTED_SCOPE!r}")
    adapter = result.get("adapter")
    if not isinstance(adapter, str) or not adapter:
        raise InputError("result file must contain non-empty string 'adapter'")
    ocr_errors = result.get("ocr_errors")
    if isinstance(ocr_errors, bool) or not isinstance(ocr_errors, int) or ocr_errors < 0:
        raise InputError("result file must contain non-negative integer 'ocr_errors'")
    if not isinstance(result.get("records"), list) or not isinstance(result.get("routed"), list):
        raise InputError("result file must contain 'records' and 'routed' lists")
    if not isinstance(gt, dict) or not isinstance(gt.get("invoices"), list):
        raise InputError("ground-truth file must contain an 'invoices' list")

    rec_by_id = _index(result["records"], "invoice_id", "result records")
    routed_by_id = _index(result["routed"], "invoice_id", "result routed")
    if set(rec_by_id) != set(routed_by_id):
        only_rec = sorted(set(rec_by_id) - set(routed_by_id))
        only_routed = sorted(set(routed_by_id) - set(rec_by_id))
        raise InputError(
            f"result records and routed ids differ (only_records={only_rec}, only_routed={only_routed})"
        )
    gt_by_id = _index(gt["invoices"], "invoice_id", "ground-truth invoices")

    field_matches = {field: 0 for field in COMPARE_FIELDS}
    all_fields_match = 0
    validation_match = 0
    route_match = 0
    failure_list_match = 0
    mismatch_ids: list[str] = []

    for inv_id, gt_rec in gt_by_id.items():
        exp_val = gt_rec.get("expected_validation")
        exp_failures = _str_list(gt_rec.get("expected_failures", []))
        if exp_val not in ("pass", "fail") or exp_failures is None:
            raise InputError(f"ground-truth invoice {inv_id} has bad expected labels")

        got_rec = rec_by_id.get(inv_id)
        got_routed = routed_by_id.get(inv_id)

        rec_all_ok = True
        for field in COMPARE_FIELDS:
            ok = got_rec is not None and _deep_equal(got_rec.get(field), gt_rec.get(field))
            if ok:
                field_matches[field] += 1
            else:
                rec_all_ok = False
        if rec_all_ok:
            all_fields_match += 1

        val_ok = rt_ok = fl_ok = False
        if got_routed is not None:
            route = got_routed.get("route")
            failures = _str_list(got_routed.get("failures"))
            if isinstance(route, str) and failures is not None:
                val_result = "pass" if route == "pass" else "fail"
                val_ok = val_result == exp_val
                rt_ok = route == exp_val
                fl_ok = sorted(failures) == sorted(exp_failures)
        if val_ok:
            validation_match += 1
        if rt_ok:
            route_match += 1
        if fl_ok:
            failure_list_match += 1

        if not (rec_all_ok and val_ok and rt_ok and fl_ok):
            mismatch_ids.append(inv_id)

    for extra_id in sorted((set(rec_by_id) | set(routed_by_id)) - set(gt_by_id)):
        mismatch_ids.append(extra_id)

    return {
        "adapter": adapter,
        "invoices": len(gt_by_id),
        "field_matches": field_matches,
        "all_fields_match": all_fields_match,
        "validation_match": validation_match,
        "route_match": route_match,
        "failure_list_match": failure_list_match,
        "ocr_errors": ocr_errors,
        "mismatch_invoice_ids": mismatch_ids,
    }


def compare_wp4(result_path: Path, gt_path: Path) -> int:
    try:
        res = compare(_load_json(result_path), _load_json(gt_path))
    except InputError as exc:
        print(f"error: {exc}")
        return 2

    total = res["invoices"]
    print(f"wp4 compare: adapter={res['adapter']} invoices={total}")
    for field in COMPARE_FIELDS:
        print(f"field {field}: match={res['field_matches'][field]} of {total}")
    print(f"all_fields_match={res['all_fields_match']} of {total}")
    print(
        f"validation_match={res['validation_match']} "
        f"route_match={res['route_match']} "
        f"failure_list_match={res['failure_list_match']}"
    )
    print(f"ocr_errors={res['ocr_errors']}")
    mm_text = ", ".join(res["mismatch_invoice_ids"]) or "none"
    print(f"mismatch_invoice_ids: {mm_text}")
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
        "--result",
        type=Path,
        default=None,
        help="Path to wp4-result.json (default: <lab-root>/outputs/wp4-result.json).",
    )
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=None,
        help="Path to ground-truth.json (default: <lab-root>/tests/ground-truth.json).",
    )
    args = parser.parse_args(argv)
    result_path = args.result if args.result is not None else args.lab_root / "outputs" / "wp4-result.json"
    gt_path = args.ground_truth if args.ground_truth is not None else args.lab_root / "tests" / "ground-truth.json"
    return compare_wp4(result_path, gt_path)


if __name__ == "__main__":
    raise SystemExit(main())
