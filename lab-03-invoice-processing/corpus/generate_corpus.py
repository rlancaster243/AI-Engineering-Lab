#!/usr/bin/env python3
"""Deterministically generate the Lab 03 synthetic invoice corpus and ground truth."""

from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = LAB_ROOT / "corpus"
INVOICES_DIR = CORPUS_DIR / "invoices"
TESTS_DIR = LAB_ROOT / "tests"

VENDORS = [
    {"vendor_id": "V-001", "name": "Alderbrook Paperworks Ltd.", "tax_rate": "0.0000"},
    {"vendor_id": "V-002", "name": "Bramblewood Office Fixtures", "tax_rate": "0.0500"},
    {"vendor_id": "V-003", "name": "Copperridge Logistics Co.", "tax_rate": "0.0625"},
    {"vendor_id": "V-004", "name": "Duskhollow Print & Bind", "tax_rate": "0.0700"},
    {"vendor_id": "V-005", "name": "Emberpine Facility Services", "tax_rate": "0.0825"},
    {"vendor_id": "V-006", "name": "Fernvale Industrial Supply", "tax_rate": "0.0875"},
    {"vendor_id": "V-007", "name": "Glimmerstone Packaging LLC", "tax_rate": "0.0950"},
    {"vendor_id": "V-008", "name": "Hawthorn Cloud Utilities", "tax_rate": "0.0750"},
]

DATE_RANGE = {
    "schema_version": "1",
    "start": "2026-01-01",
    "end": "2026-12-31",
    "inclusive": True,
}

FAILURE_TYPES = [
    "wrong_total",
    "date_out_of_range",
    "unknown_vendor",
    "tax_mismatch",
]

GOLDEN_IDS = [
    "INV-001",
    "INV-005",
    "INV-010",
    "INV-015",
    "INV-019",
    "INV-024",
    "INV-025",
    "INV-028",
]

CATALOG = [
    ("Recycled copy paper case", "34.50"),
    ("Archival storage box", "12.75"),
    ("Blue gel pens box of 12", "9.40"),
    ("Heavy-duty packing tape roll", "4.25"),
    ("Ergonomic wrist rest", "18.90"),
    ("Corrugated shipping carton", "2.60"),
    ("Thermal label roll", "15.00"),
    ("Desktop cable organizer", "22.30"),
    ("Binders 2-inch pack", "16.45"),
    ("Whiteboard marker set", "11.20"),
    ("Pallet wrap stretch film", "29.80"),
    ("Filtered water dispenser cartridge", "41.15"),
    ("Anti-fatigue floor mat", "56.00"),
    ("Drafting notepad pack", "8.75"),
    ("Label printer cleaning kit", "14.60"),
    ("Steel shelving bracket", "7.95"),
]

# Fixed specs for 32 invoices: (inv_num, vendor_id, date, item_specs, defect)
# item_specs: list of (catalog_idx, qty)
# defect: None or tuple describing the single intentional defect.
SPECS = [
    (1, "V-001", "2026-01-05", [(0, 2), (2, 3)], None),
    (2, "V-002", "2026-01-19", [(1, 4)], None),
    (3, "V-003", "2026-02-02", [(3, 10), (5, 25), (10, 1)], None),
    (4, "V-004", "2026-02-14", [(8, 2), (9, 3)], None),
    (5, "V-005", "2026-03-03", [(11, 1), (12, 2), (4, 1)], None),
    (6, "V-006", "2026-03-18", [(15, 6), (6, 2)], None),
    (7, "V-007", "2026-04-01", [(5, 40), (3, 5), (10, 2), (14, 1)], None),
    (8, "V-008", "2026-04-22", [(7, 3), (4, 2)], None),
    (9, "V-001", "2026-05-06", [(13, 5), (0, 1), (2, 2)], None),
    (10, "V-002", "2026-05-19", [(1, 8), (8, 3), (9, 1)], None),
    (11, "V-003", "2026-06-04", [(5, 15)], None),
    (12, "V-004", "2026-06-23", [(0, 4), (13, 6), (8, 2), (2, 1), (9, 2)], None),
    (13, "V-005", "2026-07-08", [(12, 1), (11, 2)], None),
    (14, "V-006", "2026-07-27", [(15, 12), (3, 4), (10, 1)], None),
    (15, "V-007", "2026-08-11", [(6, 5), (14, 2), (5, 30)], None),
    (16, "V-008", "2026-08-29", [(7, 4), (4, 4), (2, 5), (13, 3)], None),
    (17, "V-001", "2026-09-09", [(0, 3)], None),
    (18, "V-002", "2026-09-21", [(1, 6), (7, 1), (9, 2)], None),
    (19, "V-003", "2026-10-05", [(3, 8), (5, 20), (10, 3), (6, 1)], None),
    (20, "V-004", "2026-10-18", [(8, 5), (13, 4)], None),
    (21, "V-005", "2026-11-02", [(11, 3), (12, 1), (14, 2), (4, 2), (7, 1), (2, 2)], None),
    (22, "V-006", "2026-11-16", [(15, 8), (10, 2)], None),
    (23, "V-007", "2026-12-03", [(5, 50), (3, 6), (6, 2)], None),
    (24, "V-008", "2026-12-28", [(4, 3), (7, 2), (0, 2)], None),
    # 8 failure cases (2 of each type)
    (25, "V-003", "2026-03-11", [(5, 10), (3, 4)], ("wrong_total", Decimal("1.00"))),
    (26, "V-005", "2026-07-15", [(11, 2), (4, 1)], ("wrong_total", Decimal("-0.05"))),
    (27, "V-002", "2025-12-15", [(1, 3), (8, 1)], ("date_out_of_range",)),
    (28, "V-006", "2027-01-20", [(15, 4), (10, 1)], ("date_out_of_range",)),
    (29, "V-901", "2026-04-14", [(0, 2), (9, 2)], ("unknown_vendor", "Quillstone Freight Partners", Decimal("1.50"))),
    (30, "V-902", "2026-09-25", [(7, 2), (13, 3)], ("unknown_vendor", "Northwick Sealant Group", Decimal("0.00"))),
    (31, "V-004", "2026-06-12", [(8, 4), (0, 1)], ("tax_mismatch", Decimal("0.50"))),
    (32, "V-007", "2026-10-29", [(6, 3), (5, 12)], ("tax_mismatch", Decimal("-0.25"))),
]


def fmt_money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def render_invoice_text(rec: dict) -> str:
    lines = [
        "INVOICE",
        f"Invoice ID: {rec['invoice_id']}",
        f"Vendor ID: {rec['vendor_id']}",
        f"Vendor: {rec['vendor_name']}",
        f"Invoice Date: {rec['invoice_date']}",
        f"Currency: {rec['currency']}",
        "Line Items:",
    ]
    for item in rec["line_items"]:
        lines.append(
            f"{item['line_no']} | {item['description']} | {item['quantity']} | {item['unit_price']} | {item['amount']}"
        )
    lines.extend(
        [
            f"Subtotal: {rec['subtotal']}",
            f"Tax: {rec['tax']}",
            f"Total: {rec['total']}",
        ]
    )
    return "\n".join(lines) + "\n"


def write_json(path: Path, data: dict) -> bytes:
    content = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    path.write_bytes(content)
    return content


def main() -> None:
    INVOICES_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)

    vendor_map = {v["vendor_id"]: v for v in VENDORS}

    write_json(
        CORPUS_DIR / "vendor-registry.json",
        {"schema_version": "1", "vendors": VENDORS},
    )
    write_json(CORPUS_DIR / "date-range.json", DATE_RANGE)

    golden_bytes = write_json(
        TESTS_DIR / "golden-subset.json",
        {"schema_version": "1", "locked": True, "invoice_ids": sorted(GOLDEN_IDS)},
    )
    golden_sha = sha256_bytes(golden_bytes)
    (TESTS_DIR / "golden-subset.sha256").write_text(
        f"{golden_sha}  golden-subset.json\n", encoding="utf-8"
    )

    invoice_records = []
    for num, vendor_id, inv_date, item_specs, defect in SPECS:
        invoice_id = f"INV-{num:03d}"
        line_items = []
        subtotal = Decimal("0.00")
        for idx, (cat_idx, qty) in enumerate(item_specs, start=1):
            desc, unit_price_str = CATALOG[cat_idx]
            unit_price = Decimal(unit_price_str)
            amount = (unit_price * qty).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            subtotal += amount
            line_items.append(
                {
                    "line_no": idx,
                    "description": desc,
                    "quantity": qty,
                    "unit_price": fmt_money(unit_price),
                    "amount": fmt_money(amount),
                }
            )

        expected_failures = []
        if defect and defect[0] == "unknown_vendor":
            vendor_name = defect[1]
            tax_rate_str = None
            tax = defect[2].quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total = subtotal + tax
            expected_failures.append("unknown_vendor")
        else:
            vendor = vendor_map[vendor_id]
            vendor_name = vendor["name"]
            tax_rate_str = vendor["tax_rate"]
            tax_rate = Decimal(tax_rate_str)
            tax = (subtotal * tax_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            total = subtotal + tax

            if defect:
                kind = defect[0]
                if kind == "wrong_total":
                    total = total + defect[1]
                    expected_failures.append("wrong_total")
                elif kind == "date_out_of_range":
                    expected_failures.append("date_out_of_range")
                elif kind == "tax_mismatch":
                    tax = tax + defect[1]
                    total = subtotal + tax
                    expected_failures.append("tax_mismatch")

        rel_file = f"corpus/invoices/{invoice_id}.txt"
        rec = {
            "invoice_id": invoice_id,
            "file": rel_file,
            "file_sha256": "",
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "invoice_date": inv_date,
            "currency": "USD",
            "line_items": line_items,
            "subtotal": fmt_money(subtotal),
            "tax_rate": tax_rate_str,
            "tax": fmt_money(tax),
            "total": fmt_money(total),
            "expected_validation": "fail" if expected_failures else "pass",
            "expected_failures": sorted(expected_failures),
        }

        text_bytes = render_invoice_text(rec).encode("utf-8")
        (LAB_ROOT / rel_file).write_bytes(text_bytes)
        rec["file_sha256"] = sha256_bytes(text_bytes)
        invoice_records.append(rec)

    ground_truth = {
        "schema_version": "1",
        "packet": "L0205-W1-L03-WP1",
        "corpus_dir": "corpus/invoices",
        "vendor_registry": "corpus/vendor-registry.json",
        "date_range": "corpus/date-range.json",
        "failure_types": FAILURE_TYPES,
        "golden_subset": {
            "file": "tests/golden-subset.json",
            "sha256": golden_sha,
        },
        "invoices": invoice_records,
    }
    write_json(TESTS_DIR / "ground-truth.json", ground_truth)
    print(f"Generated {len(invoice_records)} invoices and ground truth in {LAB_ROOT}")


if __name__ == "__main__":
    main()
