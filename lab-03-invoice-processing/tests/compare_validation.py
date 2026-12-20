#!/usr/bin/env python3
"""Compare Lab 03 WP-3 outputs/routed.json against ground truth and case labels.

This is the only WP-3 script that reads tests/ground-truth.json. It records
counts only and sets no bar, threshold, or pass/fail verdict. A mismatch is a
recorded result: the script exits 0 when it can compare, and exits 2 on an
input error (unreadable file, bad structure, or a duplicate id).
"""

import argparse
import json
from pathlib import Path

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LABELED_TYPES = ["wrong_total", "date_out_of_range", "unknown_vendor", "tax_mismatch"]


class InputError(Exception):
    pass


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"cannot read/parse {path}: {exc}") from exc


def _index(items, key: str, where: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for pos, item in enumerate(items):
        if not isinstance(item, dict):
            raise InputError(f"{where}[{pos}] must be an object")
        ident = item.get(key)
        if not isinstance(ident, str) or not ident:
            raise InputError(f"{where}[{pos}] has no string {key}")
        if ident in out:
            raise InputError(f"duplicate {key} {ident!r} in {where}")
        out[ident] = item
    return out


def _str_list(value) -> list[str] | None:
    if isinstance(value, list) and all(isinstance(x, str) for x in value):
        return value
    return None


def compare(routed: dict, gt: dict, cases_data: dict) -> dict:
    if not isinstance(routed, dict) or not isinstance(routed.get("invoices"), list) \
            or not isinstance(routed.get("cases"), list):
        raise InputError("routed file must contain 'invoices' and 'cases' lists")
    if not isinstance(gt, dict) or not isinstance(gt.get("invoices"), list):
        raise InputError("ground-truth file must contain an 'invoices' list")
    if not isinstance(cases_data, dict) or not isinstance(cases_data.get("cases"), list):
        raise InputError("cases file must contain a 'cases' list")

    labeled = _str_list(gt.get("failure_types", DEFAULT_LABELED_TYPES))
    if labeled is None:
        raise InputError("ground-truth failure_types must be a list of strings")
    labeled_types = set(labeled)

    routed_inv = _index(routed["invoices"], "invoice_id", "routed invoices")
    routed_cases = _index(routed["cases"], "case_id", "routed cases")
    gt_inv = _index(gt["invoices"], "invoice_id", "ground-truth invoices")
    case_labels = _index(cases_data["cases"], "case_id", "cases")

    validation_match = route_match = failure_list_match = 0
    mismatch_invoice_ids: list[str] = []
    for inv_id, gt_rec in gt_inv.items():
        exp_val = gt_rec.get("expected_validation")
        exp_failures = _str_list(gt_rec.get("expected_failures", []))
        if exp_val not in ("pass", "fail") or exp_failures is None:
            raise InputError(f"ground-truth invoice {inv_id} has bad expected labels")
        got = routed_inv.get(inv_id)
        val_ok = rt_ok = fl_ok = False
        if got is not None:
            route = got.get("route")
            failures = _str_list(got.get("failures"))
            if route in ("pass", "fail") and failures is not None:
                result = "pass" if route == "pass" else "fail"
                val_ok = result == exp_val
                rt_ok = route == exp_val
                fl_ok = sorted({f for f in failures if f in labeled_types}) == sorted(exp_failures)
        validation_match += val_ok
        route_match += rt_ok
        failure_list_match += fl_ok
        if not (val_ok and rt_ok and fl_ok):
            mismatch_invoice_ids.append(inv_id)
    for inv_id in routed_inv:
        if inv_id not in gt_inv:
            mismatch_invoice_ids.append(inv_id)

    case_match = 0
    mismatch_case_ids: list[str] = []
    for case_id, case in case_labels.items():
        exp_route = case.get("expected_route")
        exp_failures = _str_list(case.get("expected_failures", []))
        if exp_route not in ("pass", "fail", "human-review") or exp_failures is None:
            raise InputError(f"case {case_id} has bad expected labels")
        got = routed_cases.get(case_id)
        ok = False
        if got is not None:
            failures = _str_list(got.get("failures"))
            ok = failures is not None and got.get("route") == exp_route \
                and sorted(failures) == sorted(exp_failures)
        case_match += ok
        if not ok:
            mismatch_case_ids.append(case_id)
    for case_id in routed_cases:
        if case_id not in case_labels:
            mismatch_case_ids.append(case_id)

    return {
        "invoices": len(gt_inv),
        "validation_match": validation_match,
        "route_match": route_match,
        "failure_list_match": failure_list_match,
        "mismatch_invoice_ids": mismatch_invoice_ids,
        "cases": len(case_labels),
        "case_match": case_match,
        "mismatch_case_ids": mismatch_case_ids,
    }


def compare_validation(routed_path: Path, gt_path: Path, cases_path: Path) -> int:
    try:
        res = compare(_load_json(routed_path), _load_json(gt_path), _load_json(cases_path))
    except InputError as exc:
        print(f"error: {exc}")
        return 2
    inv_mm = ", ".join(res["mismatch_invoice_ids"]) or "none"
    case_mm = ", ".join(res["mismatch_case_ids"]) or "none"
    print(
        f"invoices={res['invoices']} validation_match={res['validation_match']} "
        f"route_match={res['route_match']} failure_list_match={res['failure_list_match']}"
    )
    print(f"mismatch_invoice_ids: {inv_mm}")
    print(f"cases={res['cases']} case_match={res['case_match']}")
    print(f"mismatch_case_ids: {case_mm}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab-root", type=Path, default=DEFAULT_LAB_ROOT,
                        help="Path to the lab-03-invoice-processing directory.")
    parser.add_argument("--routed", type=Path, default=None, help="Path to routed.json.")
    parser.add_argument("--ground-truth", type=Path, default=None,
                        help="Path to ground-truth.json.")
    parser.add_argument("--cases", type=Path, default=None,
                        help="Path to wp3-failure-cases.json.")
    args = parser.parse_args(argv)
    routed_path = args.routed if args.routed is not None else args.lab_root / "outputs" / "routed.json"
    gt_path = args.ground_truth if args.ground_truth is not None else args.lab_root / "tests" / "ground-truth.json"
    cases_path = args.cases if args.cases is not None else args.lab_root / "cases" / "wp3-failure-cases.json"
    return compare_validation(routed_path, gt_path, cases_path)


if __name__ == "__main__":
    raise SystemExit(main())
