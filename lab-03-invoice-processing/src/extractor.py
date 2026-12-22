#!/usr/bin/env python3
"""Label-based invoice extractor for Lab 03 WP-2.

Parses the fixed WP-1 plain-text invoice layout into one structured record per
invoice. Records printed values as printed without recomputing, correcting, or
validating them. Does not read any external reference files.
"""

from datetime import date
import re

MONEY_RE = re.compile(r"[0-9]+\.[0-9]{2}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
INT_RE = re.compile(r"[1-9][0-9]*")

HEADER_TRAILER_LABELS = {
    "invoice_id": "Invoice ID:",
    "vendor_id": "Vendor ID:",
    "vendor_name": "Vendor:",
    "invoice_date": "Invoice Date:",
    "currency": "Currency:",
    "subtotal": "Subtotal:",
    "tax": "Tax:",
    "total": "Total:",
}

LINE_ITEMS_LABEL = "Line Items:"
LINE_ITEM_FIELDS = ("line_no", "description", "quantity", "unit_price", "amount")
ALL_LABEL_PREFIXES = tuple(HEADER_TRAILER_LABELS.values()) + (LINE_ITEMS_LABEL,)


def _is_valid_date(value: str) -> bool:
    if not DATE_RE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def empty_record(invoice_id: str | None, reason: str) -> dict:
    missing = []
    if invoice_id is None:
        missing.append({"field": "invoice_id", "reason": reason})
    for field in (
        "vendor_id",
        "vendor_name",
        "invoice_date",
        "currency",
        "line_items",
        "subtotal",
        "tax",
        "total",
    ):
        missing.append({"field": field, "reason": reason})
    return {
        "invoice_id": invoice_id,
        "vendor_id": None,
        "vendor_name": None,
        "invoice_date": None,
        "currency": None,
        "line_items": None,
        "subtotal": None,
        "tax": None,
        "total": None,
        "missing": missing,
    }


def _find_labeled_values(lines: list[str]) -> dict[str, str]:
    found: dict[str, str] = {}
    for line in lines:
        for field, prefix in HEADER_TRAILER_LABELS.items():
            if field not in found and line.startswith(prefix):
                found[field] = line[len(prefix):].strip()
                break
    return found


def _extract_line_items(
    lines: list[str], missing: list[dict[str, str]]
) -> list[dict] | None:
    start_idx = None
    for idx, line in enumerate(lines):
        if line.strip() == LINE_ITEMS_LABEL:
            start_idx = idx + 1
            break

    if start_idx is None:
        missing.append({"field": "line_items", "reason": "label 'Line Items:' not found"})
        return None

    raw_rows: list[str] = []
    stop_idx = None
    for idx in range(start_idx, len(lines)):
        line = lines[idx]
        stripped = line.strip()
        if not stripped:
            continue
        if any(line.startswith(prefix) for prefix in ALL_LABEL_PREFIXES):
            stop_idx = idx
            break
        raw_rows.append(line)

    if stop_idx is not None:
        subtotal_idx = None
        for idx in range(stop_idx, len(lines)):
            if lines[idx].strip().startswith("Subtotal:"):
                subtotal_idx = idx
                break
        if subtotal_idx is not None:
            for line in lines[subtotal_idx + 1 :]:
                stripped = line.strip()
                if not stripped:
                    continue
                if any(
                    line.startswith(prefix) or stripped.startswith(prefix)
                    for prefix in ALL_LABEL_PREFIXES
                ):
                    continue
                if " | " in line:
                    raw_rows.append(line)
                else:
                    parts = [
                        part.strip()
                        for part in re.split(r"\s{2,}", stripped)
                        if part.strip()
                    ]
                    if len(parts) == 5 and INT_RE.fullmatch(parts[0]):
                        raw_rows.append(" | ".join(parts))

    if not raw_rows:
        missing.append(
            {"field": "line_items", "reason": "no line items found after 'Line Items:'"}
        )
        return None

    items: list[dict] = []
    for pos, row in enumerate(raw_rows, start=1):
        parts = [part.strip() for part in row.split(" | ")]
        if len(parts) != 5:
            reason = f"malformed line item: expected 5 ' | '-separated fields, got {len(parts)}"
            for field in LINE_ITEM_FIELDS:
                missing.append({"field": f"line_items[{pos}].{field}", "reason": reason})
            items.append(
                {
                    "line_no": None,
                    "description": None,
                    "quantity": None,
                    "unit_price": None,
                    "amount": None,
                }
            )
            continue

        raw_line_no, raw_desc, raw_qty, raw_unit_price, raw_amount = parts

        if INT_RE.fullmatch(raw_line_no):
            line_no: int | None = int(raw_line_no)
        else:
            line_no = None
            missing.append(
                {
                    "field": f"line_items[{pos}].line_no",
                    "reason": f"malformed positive integer: {raw_line_no!r}",
                }
            )

        if raw_desc:
            description: str | None = raw_desc
        else:
            description = None
            missing.append(
                {"field": f"line_items[{pos}].description", "reason": "empty description"}
            )

        if INT_RE.fullmatch(raw_qty):
            quantity: int | None = int(raw_qty)
        else:
            quantity = None
            missing.append(
                {
                    "field": f"line_items[{pos}].quantity",
                    "reason": f"malformed positive integer: {raw_qty!r}",
                }
            )

        if MONEY_RE.fullmatch(raw_unit_price):
            unit_price: str | None = raw_unit_price
        else:
            unit_price = None
            missing.append(
                {
                    "field": f"line_items[{pos}].unit_price",
                    "reason": f"malformed money value: {raw_unit_price!r}",
                }
            )

        if MONEY_RE.fullmatch(raw_amount):
            amount: str | None = raw_amount
        else:
            amount = None
            missing.append(
                {
                    "field": f"line_items[{pos}].amount",
                    "reason": f"malformed money value: {raw_amount!r}",
                }
            )

        items.append(
            {
                "line_no": line_no,
                "description": description,
                "quantity": quantity,
                "unit_price": unit_price,
                "amount": amount,
            }
        )

    return items


def extract(text: str, invoice_id: str | None) -> dict:
    """Extract one invoice record from plain text. Never raises on any input."""
    fallback_id = invoice_id if isinstance(invoice_id, str) and invoice_id.strip() else None
    if not isinstance(text, str):
        return empty_record(fallback_id, "input text is not a string")

    try:
        lines = text.splitlines()
        labeled = _find_labeled_values(lines)
        missing: list[dict[str, str]] = []

        printed_id = labeled.get("invoice_id", "")
        if printed_id:
            resolved_id: str | None = printed_id
        elif fallback_id is not None:
            resolved_id = fallback_id
        else:
            resolved_id = None
            missing.append(
                {"field": "invoice_id", "reason": "label 'Invoice ID:' not found and no fallback id"}
            )

        def read_text_field(field: str) -> str | None:
            prefix = HEADER_TRAILER_LABELS[field]
            if field not in labeled:
                missing.append({"field": field, "reason": f"label {prefix!r} not found"})
                return None
            val = labeled[field]
            if not val:
                missing.append({"field": field, "reason": f"empty value for {prefix!r}"})
                return None
            return val

        def read_date_field(field: str) -> str | None:
            prefix = HEADER_TRAILER_LABELS[field]
            if field not in labeled:
                missing.append({"field": field, "reason": f"label {prefix!r} not found"})
                return None
            val = labeled[field]
            if not _is_valid_date(val):
                missing.append({"field": field, "reason": f"malformed date value: {val!r}"})
                return None
            return val

        def read_money_field(field: str) -> str | None:
            prefix = HEADER_TRAILER_LABELS[field]
            if field not in labeled:
                missing.append({"field": field, "reason": f"label {prefix!r} not found"})
                return None
            val = labeled[field]
            if not MONEY_RE.fullmatch(val):
                missing.append({"field": field, "reason": f"malformed money value: {val!r}"})
                return None
            return val

        vendor_id = read_text_field("vendor_id")
        vendor_name = read_text_field("vendor_name")
        invoice_date = read_date_field("invoice_date")
        currency = read_text_field("currency")
        line_items = _extract_line_items(lines, missing)
        subtotal = read_money_field("subtotal")
        tax = read_money_field("tax")
        total = read_money_field("total")

        return {
            "invoice_id": resolved_id,
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "invoice_date": invoice_date,
            "currency": currency,
            "line_items": line_items,
            "subtotal": subtotal,
            "tax": tax,
            "total": total,
            "missing": missing,
        }
    except Exception as exc:  # pragma: no cover - defensive guard
        return empty_record(fallback_id, f"unexpected extraction error: {exc}")
