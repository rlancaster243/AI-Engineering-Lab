#!/usr/bin/env python3
"""Rule-based invoice validator for Lab 03 WP-3.

Validates extracted invoice records against V0-V5 using decimal.Decimal for
money. Uses only the vendor registry and date range reference files. Does not
use any confidence value or numeric threshold.
"""

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re

MONEY_RE = re.compile(r"[0-9]{1,15}\.[0-9]{2}")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
RATE_RE = re.compile(r"[0-9]{1,3}\.[0-9]{1,10}")
CENT = Decimal("0.01")


def _mul_round_cents(a: Decimal, b: Decimal) -> Decimal:
    # Multiply and round half up to cents inside a wide local precision, so a
    # large but bounded product is never rounded early and never raises.
    with localcontext() as ctx:
        ctx.prec = 60
        return (a * b).quantize(CENT, rounding=ROUND_HALF_UP)


def _is_nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


MAX_QUANTITY = 10**12


def _is_pos_int(value) -> bool:
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 1 <= value <= MAX_QUANTITY
    )


def _parse_date(value) -> date | None:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _parse_money(value) -> Decimal | None:
    if not isinstance(value, str) or not MONEY_RE.fullmatch(value):
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def _finding(field: str, reason: str, detail: str) -> dict[str, str]:
    return {"field": field, "reason": reason, "detail": detail}


def load_registry(path: Path | str) -> dict[str, dict]:
    """Load corpus/vendor-registry.json -> {vendor_id: {'name': str, 'tax_rate': Decimal}}."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("vendors"), list):
        raise ValueError(f"invalid vendor registry format in {path}")
    registry: dict[str, dict] = {}
    for entry in data["vendors"]:
        if not isinstance(entry, dict):
            raise ValueError(f"invalid vendor entry in {path}")
        vendor_id = entry.get("vendor_id")
        name = entry.get("name")
        tax_rate_raw = entry.get("tax_rate")
        if not _is_nonempty_str(vendor_id) or not _is_nonempty_str(name):
            raise ValueError(f"invalid vendor id/name in {path}")
        if vendor_id in registry:
            raise ValueError(f"duplicate vendor_id {vendor_id} in {path}")
        if not isinstance(tax_rate_raw, str) or not RATE_RE.fullmatch(tax_rate_raw):
            raise ValueError(f"invalid tax_rate for {vendor_id} in {path}")
        try:
            tax_rate = Decimal(tax_rate_raw)
        except InvalidOperation as exc:
            raise ValueError(f"unparseable tax_rate for {vendor_id} in {path}") from exc
        if tax_rate.is_nan() or tax_rate.is_infinite():
            raise ValueError(f"non-finite tax_rate for {vendor_id} in {path}")
        registry[vendor_id] = {"name": name, "tax_rate": tax_rate}
    return registry


def load_date_range(path: Path | str) -> tuple[date, date, bool]:
    """Load corpus/date-range.json -> (start_date, end_date, inclusive)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"invalid date range format in {path}")
    start = _parse_date(data.get("start"))
    end = _parse_date(data.get("end"))
    inclusive = data.get("inclusive")
    if start is None or end is None or not isinstance(inclusive, bool):
        raise ValueError(f"invalid start/end/inclusive in {path}")
    if start > end:
        raise ValueError(f"date range start {start} is after end {end}")
    return start, end, inclusive


def _extract_missing_fields(record: dict) -> dict[str, str]:
    raw = record.get("missing")
    result: dict[str, str] = {}
    if not isinstance(raw, list):
        return result
    for entry in raw:
        if isinstance(entry, dict):
            field = entry.get("field")
            detail = entry.get("reason")
            if _is_nonempty_str(field) and field not in result:
                result[field] = detail if _is_nonempty_str(detail) else "listed in missing"
        elif _is_nonempty_str(entry) and entry not in result:
            result[entry] = "listed in missing"
    return result


def check_total(subtotal: Decimal, tax: Decimal, total: Decimal) -> list[dict[str, str]]:
    """V2 total rule: exact Decimal equality total == subtotal + tax."""
    expected = subtotal + tax
    if total != expected:
        return [
            _finding(
                "total",
                "wrong_total",
                f"total {total:.2f} != subtotal {subtotal:.2f} + tax {tax:.2f}",
            )
        ]
    return []


def validate_record(
    record,
    registry: dict[str, dict],
    date_range: tuple[date, date, bool],
) -> list[dict[str, str]]:
    """Validate one extracted invoice record under rules V0-V5.

    Returns a list of finding dicts with keys: field, reason, detail.
    Never raises on malformed record values.
    """
    if not isinstance(record, dict):
        return [_finding("record", "unparseable_field", "record must be an object")]

    findings: list[dict[str, str]] = []
    missing_map = _extract_missing_fields(record)
    seen_v0: set[str] = set()

    def add_v0(field: str, reason: str, detail: str) -> None:
        if field not in seen_v0:
            seen_v0.add(field)
            findings.append(_finding(field, reason, detail))

    def check_str_field(field: str) -> str | None:
        if field in missing_map:
            add_v0(field, "missing_field", f"{field} is missing ({missing_map[field]})")
            return None
        if field not in record or record[field] is None:
            add_v0(field, "missing_field", f"{field} is absent or null")
            return None
        val = record[field]
        if not _is_nonempty_str(val):
            add_v0(field, "unparseable_field", f"{field} must be a non-empty string")
            return None
        return val

    def check_date_field(field: str) -> date | None:
        if field in missing_map:
            add_v0(field, "missing_field", f"{field} is missing ({missing_map[field]})")
            return None
        if field not in record or record[field] is None:
            add_v0(field, "missing_field", f"{field} is absent or null")
            return None
        val = record[field]
        parsed = _parse_date(val)
        if parsed is None:
            add_v0(
                field,
                "unparseable_field",
                f"{field} is not a valid YYYY-MM-DD date: {val!r}",
            )
            return None
        return parsed

    def check_money_field(field: str) -> Decimal | None:
        if field in missing_map:
            add_v0(field, "missing_field", f"{field} is missing ({missing_map[field]})")
            return None
        if field not in record or record[field] is None:
            add_v0(field, "missing_field", f"{field} is absent or null")
            return None
        val = record[field]
        parsed = _parse_money(val)
        if parsed is None:
            add_v0(
                field,
                "unparseable_field",
                f"{field} is not a 2-decimal money string: {val!r}",
            )
            return None
        return parsed

    # V0: field presence and format checks
    vendor_id = check_str_field("vendor_id")
    vendor_name = check_str_field("vendor_name")
    invoice_date = check_date_field("invoice_date")

    parsed_lines: list[tuple[int, int | None, Decimal | None, Decimal | None]] | None = None
    if "line_items" in missing_map:
        add_v0("line_items", "missing_field", f"line_items is missing ({missing_map['line_items']})")
    elif "line_items" not in record or record["line_items"] is None:
        add_v0("line_items", "missing_field", "line_items is absent or null")
    elif not isinstance(record["line_items"], list) or len(record["line_items"]) == 0:
        add_v0("line_items", "unparseable_field", "line_items must be a non-empty list of objects")
    else:
        parsed_lines = []
        for pos, item in enumerate(record["line_items"], start=1):
            prefix = f"line_items[{pos}]"
            if not isinstance(item, dict):
                add_v0(prefix, "unparseable_field", f"{prefix} must be an object")
                parsed_lines.append((pos, None, None, None))
                continue

            q_field = f"{prefix}.quantity"
            if q_field in missing_map:
                add_v0(q_field, "missing_field", f"{q_field} is missing ({missing_map[q_field]})")
                qty = None
            elif "quantity" not in item or item["quantity"] is None:
                add_v0(q_field, "missing_field", f"{q_field} is absent or null")
                qty = None
            elif not _is_pos_int(item["quantity"]):
                add_v0(
                    q_field,
                    "unparseable_field",
                    f"{q_field} must be an integer from 1 to {MAX_QUANTITY}: {item['quantity']!r}",
                )
                qty = None
            else:
                qty = item["quantity"]

            u_field = f"{prefix}.unit_price"
            if u_field in missing_map:
                add_v0(u_field, "missing_field", f"{u_field} is missing ({missing_map[u_field]})")
                unit_price = None
            elif "unit_price" not in item or item["unit_price"] is None:
                add_v0(u_field, "missing_field", f"{u_field} is absent or null")
                unit_price = None
            else:
                unit_price = _parse_money(item["unit_price"])
                if unit_price is None:
                    add_v0(
                        u_field,
                        "unparseable_field",
                        f"{u_field} is not a 2-decimal money string: {item['unit_price']!r}",
                    )

            a_field = f"{prefix}.amount"
            if a_field in missing_map:
                add_v0(a_field, "missing_field", f"{a_field} is missing ({missing_map[a_field]})")
                amount = None
            elif "amount" not in item or item["amount"] is None:
                add_v0(a_field, "missing_field", f"{a_field} is absent or null")
                amount = None
            else:
                amount = _parse_money(item["amount"])
                if amount is None:
                    add_v0(
                        a_field,
                        "unparseable_field",
                        f"{a_field} is not a 2-decimal money string: {item['amount']!r}",
                    )

            parsed_lines.append((pos, qty, unit_price, amount))

    subtotal = check_money_field("subtotal")
    tax = check_money_field("tax")
    total = check_money_field("total")

    # Any extra entry in record["missing"] counts as a missing field.
    for extra_field, extra_detail in sorted(missing_map.items()):
        if extra_field not in seen_v0:
            add_v0(extra_field, "missing_field", f"{extra_field} is missing ({extra_detail})")

    # V1: line arithmetic
    if parsed_lines is not None:
        all_amounts_valid = True
        line_sum = Decimal("0.00")
        for pos, qty, unit_price, amount in parsed_lines:
            if qty is not None and unit_price is not None and amount is not None:
                expected_amount = _mul_round_cents(Decimal(qty), unit_price)
                if amount != expected_amount:
                    findings.append(
                        _finding(
                            f"line_items[{pos}].amount",
                            "line_arithmetic",
                            f"line_items[{pos}].amount {amount:.2f} != {qty} * {unit_price:.2f} ({expected_amount:.2f})",
                        )
                    )
            if amount is None:
                all_amounts_valid = False
            else:
                line_sum += amount
        if all_amounts_valid and subtotal is not None and subtotal != line_sum:
            findings.append(
                _finding(
                    "subtotal",
                    "line_arithmetic",
                    f"subtotal {subtotal:.2f} != sum of line amounts {line_sum:.2f}",
                )
            )

    # V2: total rule
    if subtotal is not None and tax is not None and total is not None:
        findings.extend(check_total(subtotal, tax, total))

    # V3: date rule
    if invoice_date is not None:
        start, end, inclusive = date_range
        in_range = (start <= invoice_date <= end) if inclusive else (start < invoice_date < end)
        if not in_range:
            bound = "inclusive" if inclusive else "exclusive"
            findings.append(
                _finding(
                    "invoice_date",
                    "date_out_of_range",
                    f"invoice_date {invoice_date.isoformat()} outside {start.isoformat()}..{end.isoformat()} ({bound})",
                )
            )

    # V4: vendor rule
    known_vendor = None
    if vendor_id is not None:
        known_vendor = registry.get(vendor_id)
        if known_vendor is None:
            findings.append(
                _finding(
                    "vendor_id",
                    "unknown_vendor",
                    f"vendor_id {vendor_id!r} not in vendor registry",
                )
            )
        elif vendor_name is not None and vendor_name != known_vendor["name"]:
            # The name does not match, so the vendor is unknown and V5 does not run,
            # as in the WP-1 checker.
            findings.append(
                _finding(
                    "vendor_name",
                    "unknown_vendor",
                    f"vendor_name {vendor_name!r} != registry name {known_vendor['name']!r} for {vendor_id}",
                )
            )
            known_vendor = None

    # V5: tax rule
    if known_vendor is not None and subtotal is not None and tax is not None:
        tax_rate = known_vendor["tax_rate"]
        expected_tax = _mul_round_cents(subtotal, tax_rate)
        if tax != expected_tax:
            findings.append(
                _finding(
                    "tax",
                    "tax_mismatch",
                    f"tax {tax:.2f} != subtotal {subtotal:.2f} * rate {tax_rate} ({expected_tax:.2f})",
                )
            )

    return findings
