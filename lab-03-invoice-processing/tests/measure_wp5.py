#!/usr/bin/env python3
"""Measure Lab 03 WP-4 outputs/wp4-result.json against ground truth (WP-5).

Comparison script: reads tests/ground-truth.json and never modifies pipeline
outputs. Sets no bar, floor, threshold, or routing threshold. Deterministic
JSON output (indent 2, trailing newline). Exits 0 when written, 2 on input
errors (writing no output file).
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

DEFAULT_LAB_ROOT = Path(__file__).resolve().parent.parent
EXPECTED_PACKET = "L0205-W4-L03-WP4"
EXPECTED_SCOPE = "A"
WP5_PACKET = "L0205-W5-L03-WP5"
Z_95 = 1.959963984540054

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
SIGNAL_SKIP_RECORD_KEYS = frozenset(
    COMPARE_FIELDS + ("missing", "line_no", "quantity", "unit_price", "amount")
)
ROUTES = ("pass", "fail", "human-review")
EXPECTED_VALIDATIONS = ("pass", "fail")
FAILURE_TYPES = (
    "wrong_total",
    "date_out_of_range",
    "unknown_vendor",
    "tax_mismatch",
)
LIMITS = [
    "fake_ocr path: the fake OCR returns the invoice text as written, so per-field accuracy measures the extractor on clean text, not OCR errors",
    "one fixed invoice layout (FU-L03-W2-2)",
    "Scope B is not built",
    "no bar and no routing threshold are set",
]


class InputError(Exception):
    pass


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"invalid JSON constant {token!r}")


def _load_json_with_hash(path: Path) -> tuple[object, str]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    try:
        text = raw.decode("utf-8")
        obj = json.loads(text, parse_constant=_reject_json_constant)
    except (UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"cannot parse {path}: {exc}") from exc
    return obj, _sha256_bytes(raw)


def _display_path(path: Path, lab_root: Path) -> str:
    try:
        return path.resolve().relative_to(lab_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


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
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_deep_equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_deep_equal(x, y) for x, y in zip(a, b))
    return a == b


def wilson_95(k: int, n: int) -> list[float] | None:
    """Return 95% Wilson score interval [low, high] rounded to 6 decimals, or None for n=0."""
    if isinstance(k, bool) or isinstance(n, bool) or not isinstance(k, int) or not isinstance(n, int):
        raise ValueError("k and n must be integers")
    if n < 0 or k < 0 or k > n:
        raise ValueError(f"invalid counts k={k}, n={n}")
    if n == 0:
        return None
    p = k / n
    z2 = Z_95 * Z_95
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = Z_95 * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    low = round(max(0.0, center - half), 6)
    high = round(min(1.0, center + half), 6)
    return [low, high]


def _proportion(k: int, n: int) -> float | str:
    if n == 0:
        return "undefined"
    return round(k / n, 6)


def _is_marked_for_review(gt_rec: dict) -> bool:
    exp_route = gt_rec.get("expected_route")
    if isinstance(exp_route, str) and exp_route == "human-review":
        return True
    review = gt_rec.get("review")
    if review is True:
        return True
    if isinstance(review, str) and review.strip().lower() not in ("", "no", "false", "none"):
        return True
    return False


def _detect_threshold_signals(records: list[dict], routed: list[dict]) -> dict:
    names: set[str] = set()
    for group_name, items in (("records", records), ("routed", routed)):
        for item in items:
            for key, value in item.items():
                if group_name == "records" and key in SIGNAL_SKIP_RECORD_KEYS:
                    continue
                if not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value):
                    names.add(f"{group_name}.{key}")
    if not names:
        return {"status": "no per-invoice routing signal on this path"}
    return {"signals": sorted(names), "routing_threshold": None}


def measure(
    result: object,
    gt: object,
    result_path: str,
    result_sha256: str,
    gt_path: str,
    gt_sha256: str,
) -> dict:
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
    records = result.get("records")
    routed = result.get("routed")
    if not isinstance(records, list) or not isinstance(routed, list):
        raise InputError("result file must contain 'records' and 'routed' lists")
    if not isinstance(gt, dict) or not isinstance(gt.get("invoices"), list):
        raise InputError("ground-truth file must contain an 'invoices' list")

    rec_by_id = _index(records, "invoice_id", "result records")
    routed_by_id = _index(routed, "invoice_id", "result routed")
    gt_by_id = _index(gt["invoices"], "invoice_id", "ground-truth invoices")

    rec_ids = set(rec_by_id)
    routed_ids = set(routed_by_id)
    gt_ids = set(gt_by_id)
    if rec_ids != gt_ids or routed_ids != gt_ids:
        raise InputError(
            "invoice id sets differ "
            f"(missing_in_records={sorted(gt_ids - rec_ids)}, "
            f"extra_in_records={sorted(rec_ids - gt_ids)}, "
            f"missing_in_routed={sorted(gt_ids - routed_ids)}, "
            f"extra_in_routed={sorted(routed_ids - gt_ids)})"
        )

    rows: list[dict] = []
    field_counts = {field: 0 for field in COMPARE_FIELDS}
    all_fields_count = 0
    route_counts = {route: 0 for route in ROUTES}
    confusion = {
        route: {exp: 0 for exp in EXPECTED_VALIDATIONS}
        for route in ROUTES
    }
    wrong_route_invoices: list[dict] = []
    failure_list_mismatch_invoices: list[dict] = []

    hr_num = 0
    hr_den = 0
    review_marked_ids: list[str] = []
    recall_num = 0

    ft_counts = {
        ft: {
            "found": 0,
            "expected": 0,
            "found_and_expected": 0,
            "found_not_expected": 0,
            "expected_not_found": 0,
        }
        for ft in FAILURE_TYPES
    }

    for inv_id in sorted(gt_ids):
        gt_rec = gt_by_id[inv_id]
        got_rec = rec_by_id[inv_id]
        got_routed = routed_by_id[inv_id]

        exp_val = gt_rec.get("expected_validation")
        exp_failures = _str_list(gt_rec.get("expected_failures", []))
        if exp_val not in EXPECTED_VALIDATIONS or exp_failures is None:
            raise InputError(f"ground-truth invoice {inv_id} has bad expected labels")

        route = got_routed.get("route")
        if route not in ROUTES:
            raise InputError(f"unknown route {route!r} for invoice {inv_id}")
        failures = _str_list(got_routed.get("failures"))
        if failures is None:
            raise InputError(f"bad failures list for invoice {inv_id}")

        for field in COMPARE_FIELDS:
            if field not in gt_rec:
                raise InputError(f"ground-truth invoice {inv_id} missing required field {field!r}")

        field_matches = {}
        all_ok = True
        for field in COMPARE_FIELDS:
            ok = _deep_equal(got_rec.get(field), gt_rec.get(field))
            field_matches[field] = ok
            if ok:
                field_counts[field] += 1
            else:
                all_ok = False
        if all_ok:
            all_fields_count += 1

        route_counts[route] += 1
        confusion[route][exp_val] += 1
        route_correct = route == exp_val
        fl_match = sorted(failures) == sorted(exp_failures)

        detail = {
            "invoice_id": inv_id,
            "route": route,
            "expected_validation": exp_val,
            "expected_failures": exp_failures,
            "failures": failures,
        }
        if not route_correct:
            wrong_route_invoices.append(detail)
        if not fl_match:
            failure_list_mismatch_invoices.append(detail)

        if route == "human-review":
            hr_den += 1
            if exp_val != "pass":
                hr_num += 1

        if _is_marked_for_review(gt_rec):
            review_marked_ids.append(inv_id)
            if route == "human-review":
                recall_num += 1

        found_set = set(failures)
        exp_set = set(exp_failures)
        for ft in FAILURE_TYPES:
            in_found = ft in found_set
            in_exp = ft in exp_set
            if in_found:
                ft_counts[ft]["found"] += 1
            if in_exp:
                ft_counts[ft]["expected"] += 1
            if in_found and in_exp:
                ft_counts[ft]["found_and_expected"] += 1
            elif in_found and not in_exp:
                ft_counts[ft]["found_not_expected"] += 1
            elif in_exp and not in_found:
                ft_counts[ft]["expected_not_found"] += 1

        rows.append(
            {
                "invoice_id": inv_id,
                "field_matches": field_matches,
                "all_fields_match": all_ok,
                "route": route,
                "expected_validation": exp_val,
                "expected_failures": exp_failures,
                "failures": failures,
                "route_correct": route_correct,
                "failure_list_match": fl_match,
            }
        )

    n = len(rows)
    per_field_accuracy = {
        field: {
            "matches": field_counts[field],
            "n": n,
            "proportion": _proportion(field_counts[field], n),
            "wilson_95": wilson_95(field_counts[field], n),
        }
        for field in COMPARE_FIELDS
    }
    routing_split = {
        route: {
            "count": route_counts[route],
            "n": n,
            "proportion": _proportion(route_counts[route], n),
            "wilson_95": wilson_95(route_counts[route], n),
        }
        for route in ROUTES
    }
    recall_den = len(review_marked_ids)

    return {
        "schema_version": "1",
        "packet": WP5_PACKET,
        "adapter": adapter,
        "source_result": {"path": result_path, "sha256": result_sha256},
        "ground_truth": {"path": gt_path, "sha256": gt_sha256},
        "bar": None,
        "routing_threshold": None,
        "rows": rows,
        "per_field_accuracy": per_field_accuracy,
        "all_fields_match": {
            "matches": all_fields_count,
            "n": n,
            "proportion": _proportion(all_fields_count, n),
            "wilson_95": wilson_95(all_fields_count, n),
        },
        "routing_split": routing_split,
        "confusion_table": confusion,
        "wrong_route_invoices": wrong_route_invoices,
        "failure_list_mismatch_invoices": failure_list_mismatch_invoices,
        "human_queue_precision": {
            "numerator": hr_num,
            "denominator": hr_den,
            "n": hr_den,
            "value": _proportion(hr_num, hr_den),
            "wilson_95": wilson_95(hr_num, hr_den),
        },
        "human_queue_recall": {
            "numerator": recall_num,
            "denominator": recall_den,
            "n": recall_den,
            "value": _proportion(recall_num, recall_den),
            "wilson_95": wilson_95(recall_num, recall_den),
        },
        "failure_type_counts": ft_counts,
        "comparison": "no comparison",
        "threshold_signals": _detect_threshold_signals(records, routed),
        "limits": list(LIMITS),
    }


def _print_summary(record: dict) -> None:
    n = record["all_fields_match"]["n"]
    print(f"wp5 measurement: adapter={record['adapter']} invoices={n}")
    for field in COMPARE_FIELDS:
        item = record["per_field_accuracy"][field]
        print(f"field {field}: {item['matches']}/{item['n']}")
    print(f"all_fields_match: {record['all_fields_match']['matches']}/{n}")
    split = record["routing_split"]
    print(
        f"routing_split: pass={split['pass']['count']} "
        f"fail={split['fail']['count']} "
        f"human-review={split['human-review']['count']}"
    )
    print(f"wrong_route_invoices: {len(record['wrong_route_invoices'])}")
    print(f"failure_list_mismatch_invoices: {len(record['failure_list_mismatch_invoices'])}")
    hqp = record["human_queue_precision"]
    hqr = record["human_queue_recall"]
    print(f"human_queue_precision: value={hqp['value']} n={hqp['n']}")
    print(f"human_queue_recall: value={hqr['value']} n={hqr['n']}")


def run(lab_root: Path, result_path: Path, gt_path: Path, out_path: Path) -> int:
    try:
        result_obj, result_sha = _load_json_with_hash(result_path)
        gt_obj, gt_sha = _load_json_with_hash(gt_path)
        record = measure(
            result=result_obj,
            gt=gt_obj,
            result_path=_display_path(result_path, lab_root),
            result_sha256=result_sha,
            gt_path=_display_path(gt_path, lab_root),
            gt_sha256=gt_sha,
        )
    except InputError as exc:
        print(f"error: {exc}")
        return 2

    try:
        payload = json.dumps(record, indent=2, allow_nan=False) + "\n"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(payload, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"error: cannot write {out_path}: {exc}")
        return 2
    _print_summary(record)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab-root", type=Path, default=DEFAULT_LAB_ROOT)
    parser.add_argument("--result", type=Path, default=None)
    parser.add_argument("--ground-truth", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    lab_root = args.lab_root
    result_path = args.result if args.result is not None else lab_root / "outputs" / "wp4-result.json"
    gt_path = args.ground_truth if args.ground_truth is not None else lab_root / "tests" / "ground-truth.json"
    out_path = args.out if args.out is not None else lab_root / "outputs" / "wp5-measurement.json"
    return run(lab_root, result_path, gt_path, out_path)


if __name__ == "__main__":
    raise SystemExit(main())
