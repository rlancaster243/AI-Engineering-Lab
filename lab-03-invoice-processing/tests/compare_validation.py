#!/usr/bin/env python3
"""Compare Lab 03 WP-3 outputs/routed.json against ground truth and case labels.

Records counts only and sets no bar, threshold, or pass/fail verdict.
"""

import argparse
import json
from pathlib import Path

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def compare_validation(
    routed_path: Path,
    gt_path: Path,
    cases_path: Path,
) -> int:
    try:
        routed = _load_json(routed_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read/parse routed file {routed_path}: {exc}")
        return 2

    try:
        gt = _load_json(gt_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read/parse ground-truth file {gt_path}: {exc}")
        return 2

    try:
        cases_data = _load_json(cases_path)
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        print(f"error: cannot read/parse cases file {cases_path}: {exc}")
        return 2

    if (
        not isinstance(routed, dict)
        or not isinstance(routed.get("invoices"), list)
        or not isinstance(routed.get("cases"), list)
    ):
        print(f"error: {routed_path} must contain 'invoices' and 'cases' lists")
        return 2
    if not isinstance(gt, dict) or not isinstance(gt.get("invoices"), list):
        print(f"error: {gt_path} must contain an 'invoices' list")
        return 2
    if not isinstance(cases_data, dict) or not isinstance(cases_data.get("cases"), list):
        print(f"error: {cases_path} must contain a 'cases' list")
        return 2

    labeled_types = set(
        gt.get(
            "failure_types",
            ["wrong_total", "date_out_of_range", "unknown_vendor", "tax_mismatch"],
        )
    )

    routed_inv_by_id: dict[str, dict] = {}
    for item in routed["invoices"]:
        if isinstance(item, dict) and isinstance(item.get("invoice_id"), str):
            routed_inv_by_id[item["invoice_id"]] = item

    routed_case_by_id: dict[str, dict] = {}
    for item in routed["cases"]:
        if isinstance(item, dict) and isinstance(item.get("case_id"), str):
            routed_case_by_id[item["case_id"]] = item

    inv_total = len(gt["invoices"])
    validation_match = 0
    route_match = 0
    failure_list_match = 0
    mismatch_invoice_ids: list[str] = []

    for gt_rec in gt["invoices"]:
        inv_id = gt_rec.get("invoice_id")
        exp_val = gt_rec.get("expected_validation")
        exp_failures = sorted(gt_rec.get("expected_failures", []))
        got = routed_inv_by_id.get(inv_id)

        if got is None:
            mismatch_invoice_ids.append(str(inv_id))
            continue

        route = got.get("route")
        got_failures = got.get("failures")
        got_labeled_failures = (
            sorted({f for f in got_failures if f in labeled_types})
            if isinstance(got_failures, list)
            else []
        )

        val_ok = route != "human-review" and route == exp_val
        rt_ok = route != "human-review" and route == exp_val
        fl_ok = route != "human-review" and got_labeled_failures == exp_failures

        if val_ok:
            validation_match += 1
        if rt_ok:
            route_match += 1
        if fl_ok:
            failure_list_match += 1
        if not (val_ok and rt_ok and fl_ok):
            mismatch_invoice_ids.append(str(inv_id))

    case_total = len(cases_data["cases"])
    case_match = 0
    mismatch_case_ids: list[str] = []

    for case in cases_data["cases"]:
        case_id = case.get("case_id")
        exp_route = case.get("expected_route")
        exp_failures = sorted(case.get("expected_failures", []))
        got = routed_case_by_id.get(case_id)

        if got is None:
            mismatch_case_ids.append(str(case_id))
            continue

        got_route = got.get("route")
        got_failures = got.get("failures")
        got_failures_sorted = (
            sorted(got_failures) if isinstance(got_failures, list) else []
        )
        if got_route == exp_route and got_failures_sorted == exp_failures:
            case_match += 1
        else:
            mismatch_case_ids.append(str(case_id))

    inv_mm_text = ", ".join(mismatch_invoice_ids) if mismatch_invoice_ids else "none"
    case_mm_text = ", ".join(mismatch_case_ids) if mismatch_case_ids else "none"

    print(
        f"invoices={inv_total} validation_match={validation_match} "
        f"route_match={route_match} failure_list_match={failure_list_match}"
    )
    print(f"mismatch_invoice_ids: {inv_mm_text}")
    print(f"cases={case_total} case_match={case_match}")
    print(f"mismatch_case_ids: {case_mm_text}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lab-root",
        type=Path,
        default=DEFAULT_LAB_ROOT,
        help="Path to the lab-03-invoice-processing directory.",
    )
    parser.add_argument("--routed", type=Path, default=None, help="Path to routed.json.")
    parser.add_argument(
        "--ground-truth",
        type=Path,
        default=None,
        help="Path to ground-truth.json.",
    )
    parser.add_argument(
        "--cases",
        type=Path,
        default=None,
        help="Path to wp3-failure-cases.json.",
    )
    args = parser.parse_args(argv)
    routed_path = args.routed if args.routed is not None else args.lab_root / "outputs" / "routed.json"
    gt_path = args.ground_truth if args.ground_truth is not None else args.lab_root / "tests" / "ground-truth.json"
    cases_path = args.cases if args.cases is not None else args.lab_root / "cases" / "wp3-failure-cases.json"
    return compare_validation(routed_path, gt_path, cases_path)


if __name__ == "__main__":
    raise SystemExit(main())
