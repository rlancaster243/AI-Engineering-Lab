#!/usr/bin/env python3
"""Rule-based invoice router for Lab 03 WP-3.

Routes a record using only the validator findings under rules R1-R3. Uses no
confidence value and no numeric threshold.
"""

HUMAN_REVIEW_REASONS = frozenset({"missing_field", "unparseable_field"})

RULE_ORDER = {
    "missing_field": 0,
    "unparseable_field": 0,
    "line_arithmetic": 1,
    "wrong_total": 2,
    "date_out_of_range": 3,
    "unknown_vendor": 4,
    "tax_mismatch": 5,
}


def _finding_sort_key(finding: dict) -> tuple[int, str, str]:
    reason = str(finding.get("reason", ""))
    field = str(finding.get("field", ""))
    detail = str(finding.get("detail", ""))
    return (RULE_ORDER.get(reason, 99), field, detail)


def route_record(record, findings: list[dict[str, str]]) -> dict:
    """Route one record from its validator findings under rules R1-R3."""
    invoice_id = record.get("invoice_id") if isinstance(record, dict) else None
    findings_list = list(findings) if findings else []
    failures = sorted({str(f.get("reason", "")) for f in findings_list})

    if not findings_list:
        return {
            "invoice_id": invoice_id,
            "route": "pass",
            "field": "none",
            "reason": "all validation rules passed",
            "findings": [],
            "failures": [],
        }

    ordered = sorted(findings_list, key=_finding_sort_key)
    first = ordered[0]
    first_field = str(first.get("field", "unknown"))
    first_reason = str(first.get("reason", "unknown"))
    first_detail = str(first.get("detail", ""))
    reason_text = f"{first_reason}: {first_detail}" if first_detail else first_reason

    if any(reason in HUMAN_REVIEW_REASONS for reason in failures):
        route = "human-review"
    else:
        route = "fail"

    return {
        "invoice_id": invoice_id,
        "route": route,
        "field": first_field,
        "reason": reason_text,
        "findings": findings_list,
        "failures": failures,
    }
