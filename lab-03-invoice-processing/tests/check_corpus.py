#!/usr/bin/env python3
"""Validate the Lab 03 synthetic invoice corpus and ground-truth schema."""

import argparse
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path
import re
import sys

MONEY_RE = re.compile(r"^\d+\.\d{2}$")
RATE_RE = re.compile(r"^\d+\.\d+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ALLOWED_FAILURE_TYPES = {
    "wrong_total",
    "date_out_of_range",
    "unknown_vendor",
    "tax_mismatch",
}
TOP_KEYS = {
    "schema_version",
    "packet",
    "corpus_dir",
    "vendor_registry",
    "date_range",
    "failure_types",
    "golden_subset",
    "invoices",
}
GOLDEN_KEYS = {"file", "sha256"}
INVOICE_KEYS = {
    "invoice_id",
    "file",
    "file_sha256",
    "vendor_id",
    "vendor_name",
    "invoice_date",
    "currency",
    "line_items",
    "subtotal",
    "tax_rate",
    "tax",
    "total",
    "expected_validation",
    "expected_failures",
}
LINE_ITEM_KEYS = {"line_no", "description", "quantity", "unit_price", "amount"}


def is_pos_int(val) -> bool:
    return isinstance(val, int) and not isinstance(val, bool) and val > 0


INT_RE = re.compile(r"^[1-9][0-9]*$")


def contained_path(root: Path, rel) -> Path | None:
    """Resolve a relative path from ground truth; None if it is not a string or leaves root."""
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute():
        return None
    p = (root / rel).resolve()
    root = root.resolve()
    if p != root and root not in p.parents:
        return None
    return p


def is_money(val) -> bool:
    return isinstance(val, str) and bool(MONEY_RE.match(val))


def parse_iso_date(val) -> date | None:
    if not isinstance(val, str) or not DATE_RE.match(val):
        return None
    try:
        return date.fromisoformat(val)
    except ValueError:
        return None


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def input_error(detail: str) -> tuple[list[str], int]:
    print(f"FAIL - input_error {detail}")
    return [detail], 2


def parse_invoice_text(text: str) -> tuple[dict | None, str | None]:
    lines = text.splitlines()
    if len(lines) < 10 or lines[0] != "INVOICE":
        return None, "missing INVOICE header or too few lines"

    prefixes = [
        ("invoice_id", "Invoice ID: "),
        ("vendor_id", "Vendor ID: "),
        ("vendor_name", "Vendor: "),
        ("invoice_date", "Invoice Date: "),
        ("currency", "Currency: "),
    ]
    parsed = {}
    for idx, (key, prefix) in enumerate(prefixes, start=1):
        if not lines[idx].startswith(prefix):
            return None, f"line {idx + 1} expected prefix {prefix!r}"
        parsed[key] = lines[idx][len(prefix):]

    if lines[6] != "Line Items:":
        return None, "line 7 expected 'Line Items:'"

    items = []
    i = 7
    while i < len(lines) and not lines[i].startswith("Subtotal: "):
        parts = lines[i].split(" | ")
        if len(parts) != 5:
            return None, f"line {i + 1} malformed line item"
        if not INT_RE.match(parts[0]) or not INT_RE.match(parts[2]):
            return None, f"line {i + 1} line_no or quantity is not a canonical positive integer"
        line_no = int(parts[0])
        qty = int(parts[2])
        items.append(
            {
                "line_no": line_no,
                "description": parts[1],
                "quantity": qty,
                "unit_price": parts[3],
                "amount": parts[4],
            }
        )
        i += 1
    parsed["line_items"] = items

    if i + 2 >= len(lines) or len(lines) != i + 3:
        return None, "expected exactly Subtotal, Tax, and Total trailer lines"
    for offset, (key, prefix) in enumerate(
        [("subtotal", "Subtotal: "), ("tax", "Tax: "), ("total", "Total: ")]
    ):
        line = lines[i + offset]
        if not line.startswith(prefix):
            return None, f"line {i + offset + 1} expected prefix {prefix!r}"
        parsed[key] = line[len(prefix):]

    return parsed, None


def run_checks(root: Path) -> tuple[list[str], int]:
    problems: list[str] = []

    def fail(inv_id: str, rule: str, detail: str) -> None:
        problems.append(f"FAIL {inv_id} {rule} {detail}")

    gt_path = root / "tests" / "ground-truth.json"
    try:
        gt = load_json(gt_path)
    except (OSError, ValueError) as exc:
        return input_error(f"cannot read {gt_path}: {exc}")

    if not isinstance(gt, dict):
        fail("-", "schema", "ground-truth root must be an object")
        for line in problems:
            print(line)
        print(f"Summary: invoices=0 problems={len(problems)}")
        return problems, 1

    extra_top = sorted(set(gt.keys()) - TOP_KEYS)
    missing_top = sorted(TOP_KEYS - set(gt.keys()))
    if extra_top:
        fail("-", "schema", f"unknown top-level keys: {extra_top}")
    if missing_top:
        fail("-", "schema", f"missing top-level keys: {missing_top}")
    if extra_top or missing_top:
        for line in problems:
            print(line)
        print(f"Summary: invoices=0 problems={len(problems)}")
        return problems, 1

    if gt["schema_version"] != "1":
        fail("-", "schema", f"unsupported schema_version: {gt['schema_version']!r}")
    if not isinstance(gt["packet"], str) or not gt["packet"]:
        fail("-", "schema", "packet must be non-empty string")
    ft = gt["failure_types"]
    if (not isinstance(ft, list) or not all(isinstance(f, str) for f in ft)
            or sorted(ft) != sorted(ALLOWED_FAILURE_TYPES)):
        fail("-", "schema", f"failure_types must list each of {sorted(ALLOWED_FAILURE_TYPES)} exactly once")

    registry_path = contained_path(root, gt["vendor_registry"])
    range_path = contained_path(root, gt["date_range"])
    corpus_dir = contained_path(root, gt["corpus_dir"])
    for key, val in (("vendor_registry", registry_path), ("date_range", range_path), ("corpus_dir", corpus_dir)):
        if val is None:
            fail("-", "schema", f"{key} must be a relative path inside the lab folder: {gt[key]!r}")
    if registry_path is None or range_path is None or corpus_dir is None:
        for line in problems:
            print(line)
        print(f"Summary: invoices=0 problems={len(problems)}")
        return problems, 1
    try:
        registry = load_json(registry_path)
        date_range = load_json(range_path)
    except (OSError, ValueError) as exc:
        return input_error(f"cannot read registry/date_range: {exc}")

    vendors: dict[str, dict] = {}
    if (not isinstance(registry, dict) or set(registry.keys()) != {"schema_version", "vendors"}
            or registry.get("schema_version") != "1" or not isinstance(registry.get("vendors"), list)
            or not registry.get("vendors")):
        fail("-", "schema", "vendor-registry.json must have schema_version '1' and a non-empty 'vendors' list")
    else:
        for v in registry["vendors"]:
            if not isinstance(v, dict) or set(v.keys()) != {"vendor_id", "name", "tax_rate"}:
                fail("-", "schema", "invalid vendor entry in registry")
                continue
            if not all(isinstance(v[k], str) and v[k] for k in ("vendor_id", "name")):
                fail("-", "schema", "vendor_id and name must be non-empty strings")
                continue
            if not RATE_RE.match(v["tax_rate"]) if isinstance(v["tax_rate"], str) else True:
                fail("-", "schema", f"invalid tax_rate for {v['vendor_id']}")
                continue
            if v["vendor_id"] in vendors:
                fail("-", "schema", f"duplicate vendor_id in registry: {v['vendor_id']}")
                continue
            vendors[v["vendor_id"]] = v

    range_start = parse_iso_date(date_range.get("start")) if isinstance(date_range, dict) else None
    range_end = parse_iso_date(date_range.get("end")) if isinstance(date_range, dict) else None
    range_inclusive = True
    if (not isinstance(date_range, dict)
            or set(date_range.keys()) != {"schema_version", "start", "end", "inclusive"}
            or date_range.get("schema_version") != "1"):
        fail("-", "schema", "date-range.json must have exactly schema_version '1', start, end, inclusive")
    elif not isinstance(date_range["inclusive"], bool):
        fail("-", "schema", f"inclusive must be a boolean: {date_range['inclusive']!r}")
    else:
        range_inclusive = date_range["inclusive"]
    if range_start is None or range_end is None:
        fail("-", "schema", "invalid start/end dates in date-range.json")
    elif range_start > range_end:
        fail("-", "schema", "date-range start is after end")

    invoices = gt["invoices"]
    if not isinstance(invoices, list):
        fail("-", "schema", "invoices must be a list")
        for line in problems:
            print(line)
        print(f"Summary: invoices=0 problems={len(problems)}")
        return problems, 1

    if not corpus_dir.is_dir():
        return input_error(f"corpus_dir not found: {corpus_dir}")

    seen_ids: set[str] = set()
    listed_files: set[Path] = set()

    for idx, rec in enumerate(invoices):
        label = rec.get("invoice_id", f"index:{idx}") if isinstance(rec, dict) else f"index:{idx}"
        if not isinstance(rec, dict):
            fail(label, "schema", "invoice record must be an object")
            continue

        extra = sorted(set(rec.keys()) - INVOICE_KEYS)
        missing = sorted(INVOICE_KEYS - set(rec.keys()))
        if extra:
            fail(label, "schema", f"unknown invoice keys: {extra}")
        if missing:
            fail(label, "schema", f"missing invoice keys: {missing}")
        if extra or missing:
            continue

        inv_id = rec["invoice_id"]
        if not isinstance(inv_id, str) or not inv_id:
            fail(label, "schema", "invoice_id must be non-empty string")
            continue
        if inv_id in seen_ids:
            fail(inv_id, "schema", "duplicate invoice_id")
        seen_ids.add(inv_id)

        schema_ok = True
        for str_key in ("file", "file_sha256", "vendor_id", "vendor_name", "currency"):
            if not isinstance(rec[str_key], str) or not rec[str_key]:
                fail(inv_id, "schema", f"{str_key} must be non-empty string")
                schema_ok = False

        inv_date = parse_iso_date(rec["invoice_date"])
        if inv_date is None:
            fail(inv_id, "schema", f"invalid invoice_date: {rec['invoice_date']!r}")
            schema_ok = False

        for money_key in ("subtotal", "tax", "total"):
            if not is_money(rec[money_key]):
                fail(inv_id, "schema", f"{money_key} must match ^\\d+\\.\\d{{2}}$: {rec[money_key]!r}")
                schema_ok = False

        tax_rate_val = rec["tax_rate"]
        if tax_rate_val is not None and (not isinstance(tax_rate_val, str) or not RATE_RE.match(tax_rate_val)):
            fail(inv_id, "schema", f"tax_rate must be null or decimal string: {tax_rate_val!r}")
            schema_ok = False

        items = rec["line_items"]
        if not isinstance(items, list) or not items:
            fail(inv_id, "schema", "line_items must be non-empty list")
            schema_ok = False
        else:
            for item_idx, item in enumerate(items, start=1):
                if not isinstance(item, dict):
                    fail(inv_id, "schema", f"line item {item_idx} must be an object")
                    schema_ok = False
                    continue
                if set(item.keys()) != LINE_ITEM_KEYS:
                    fail(inv_id, "schema", f"line item {item_idx} keys mismatch: {sorted(item.keys())}")
                    schema_ok = False
                    continue
                if not is_pos_int(item["line_no"]) or item["line_no"] != item_idx:
                    fail(inv_id, "schema", f"line item {item_idx} invalid line_no: {item['line_no']!r}")
                    schema_ok = False
                if not isinstance(item["description"], str) or not item["description"] or "|" in item["description"]:
                    fail(inv_id, "schema", f"line item {item_idx} invalid description")
                    schema_ok = False
                if not is_pos_int(item["quantity"]):
                    fail(inv_id, "schema", f"line item {item_idx} quantity must be positive int")
                    schema_ok = False
                if not is_money(item["unit_price"]) or not is_money(item["amount"]):
                    fail(inv_id, "schema", f"line item {item_idx} unit_price/amount must be money strings")
                    schema_ok = False

        exp_val = rec["expected_validation"]
        exp_fail = rec["expected_failures"]
        if exp_val not in ("pass", "fail"):
            fail(inv_id, "schema", f"invalid expected_validation: {exp_val!r}")
            schema_ok = False
        if (not isinstance(exp_fail, list) or not all(isinstance(f, str) for f in exp_fail)
                or any(f not in ALLOWED_FAILURE_TYPES for f in exp_fail)):
            fail(inv_id, "schema", f"invalid expected_failures: {exp_fail!r}")
            schema_ok = False
        else:
            if exp_fail != sorted(set(exp_fail)):
                fail(inv_id, "schema", f"expected_failures must be sorted and unique: {exp_fail}")
            if exp_val == "pass" and exp_fail:
                fail(inv_id, "schema", "expected_validation is pass but expected_failures is non-empty")
            if exp_val == "fail" and not exp_fail:
                fail(inv_id, "schema", "expected_validation is fail but expected_failures is empty")

        if not schema_ok:
            continue

        inv_path = contained_path(root, rec["file"])
        if inv_path is None or inv_path.parent != corpus_dir:
            fail(inv_id, "schema", f"file must be a relative path directly inside corpus_dir: {rec['file']!r}")
            continue
        listed_files.add(inv_path)
        if not inv_path.is_file():
            fail(inv_id, "file_missing", f"invoice file not found: {rec['file']}")
            continue

        raw_bytes = inv_path.read_bytes()
        actual_sha = sha256_bytes(raw_bytes)
        if actual_sha != rec["file_sha256"]:
            fail(inv_id, "sha256", f"file_sha256 mismatch: expected {rec['file_sha256']}, got {actual_sha}")

        try:
            inv_text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            fail(inv_id, "parse", f"invoice file is not valid UTF-8: {exc}")
            continue
        parsed, parse_err = parse_invoice_text(inv_text)
        if parse_err:
            fail(inv_id, "parse", parse_err)
        else:
            for field in ("invoice_id", "vendor_id", "vendor_name", "invoice_date", "currency", "subtotal", "tax", "total"):
                if parsed[field] != rec[field]:
                    fail(inv_id, "text_mismatch", f"{field}: text={parsed[field]!r} gt={rec[field]!r}")
            if parsed["line_items"] != rec["line_items"]:
                fail(inv_id, "text_mismatch", "line_items differ between text and ground truth")

        # Validation rules on ground-truth values
        subtotal_d = Decimal(rec["subtotal"])
        tax_d = Decimal(rec["tax"])
        total_d = Decimal(rec["total"])
        line_sum = Decimal("0.00")
        arith_err = False
        for item in rec["line_items"]:
            expected_amt = (Decimal(item["unit_price"]) * item["quantity"]).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            actual_amt = Decimal(item["amount"])
            if actual_amt != expected_amt:
                fail(inv_id, "arithmetic", f"line {item['line_no']} amount {actual_amt} != {expected_amt}")
                arith_err = True
            line_sum += actual_amt
        if subtotal_d != line_sum:
            fail(inv_id, "arithmetic", f"subtotal {subtotal_d} != sum of amounts {line_sum}")
            arith_err = True

        computed_failures: list[str] = []
        if total_d != subtotal_d + tax_d:
            computed_failures.append("wrong_total")

        if range_start is not None and range_end is not None:
            in_range = (
                range_start <= inv_date <= range_end
                if range_inclusive
                else range_start < inv_date < range_end
            )
            if not in_range:
                computed_failures.append("date_out_of_range")

        vendor = vendors.get(rec["vendor_id"])
        if vendor is None or vendor["name"] != rec["vendor_name"]:
            computed_failures.append("unknown_vendor")
            if rec["tax_rate"] is not None:
                fail(inv_id, "schema", "tax_rate must be null for unknown vendor")
        else:
            try:
                reg_rate = Decimal(vendor["tax_rate"])
            except InvalidOperation:
                reg_rate = None
            if reg_rate is not None:
                if rec["tax_rate"] != vendor["tax_rate"]:
                    fail(inv_id, "schema", f"tax_rate {rec['tax_rate']!r} != registry {vendor['tax_rate']!r}")
                expected_tax = (subtotal_d * reg_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                if tax_d != expected_tax:
                    computed_failures.append("tax_mismatch")

        computed_failures.sort()
        if not arith_err and computed_failures != exp_fail:
            fail(inv_id, "validation_mismatch", f"computed={computed_failures} expected={exp_fail}")

    # Coverage: each failure-case type must label at least one invoice (brief acceptance 3)
    labeled: dict[str, list[str]] = {t: [] for t in sorted(ALLOWED_FAILURE_TYPES)}
    for rec in invoices:
        if isinstance(rec, dict) and isinstance(rec.get("expected_failures"), list):
            for f in rec["expected_failures"]:
                if isinstance(f, str) and f in labeled and isinstance(rec.get("invoice_id"), str):
                    labeled[f].append(rec["invoice_id"])
    for t, ids in labeled.items():
        if not ids:
            fail("-", "coverage", f"failure type {t} has no invoice")

    # Check corpus directory matches ground-truth file list bidirectionally
    disk_files = {p.resolve() for p in corpus_dir.iterdir() if p.is_file()}
    for extra_file in sorted(disk_files - listed_files):
        fail("-", "unlisted_file", f"file on disk not in ground truth: {extra_file.name}")

    # Golden subset checks
    golden_meta = gt["golden_subset"]
    if not isinstance(golden_meta, dict) or set(golden_meta.keys()) != GOLDEN_KEYS:
        fail("-", "golden_subset", "golden_subset must contain exactly 'file' and 'sha256'")
    else:
        g_path = contained_path(root, golden_meta["file"])
        g_sha_path = root / "tests" / "golden-subset.sha256"
        if golden_meta["file"] != "tests/golden-subset.json" or g_path is None:
            fail("-", "golden_subset", f"golden_subset.file must be 'tests/golden-subset.json': {golden_meta['file']!r}")
        elif not g_path.is_file():
            fail("-", "golden_subset", f"missing {golden_meta['file']}")
        else:
            g_bytes = g_path.read_bytes()
            g_sha = sha256_bytes(g_bytes)
            if g_sha != golden_meta["sha256"]:
                fail("-", "golden_subset", f"sha256 mismatch vs ground truth: {g_sha} != {golden_meta['sha256']}")
            if not g_sha_path.is_file():
                fail("-", "golden_subset", "missing tests/golden-subset.sha256")
            else:
                try:
                    sha_line = g_sha_path.read_text(encoding="utf-8").strip()
                except (OSError, UnicodeDecodeError) as exc:
                    sha_line = f"<unreadable: {exc}>"
                expected_line = f"{g_sha}  {g_path.name}"
                if sha_line != expected_line:
                    fail("-", "golden_subset", f"golden-subset.sha256 mismatch: {sha_line!r}")
            try:
                g_data = json.loads(g_bytes.decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as exc:
                g_data = None
                fail("-", "golden_subset", f"invalid JSON: {exc}")
            if g_data is not None and (not isinstance(g_data, dict)
                                       or set(g_data.keys()) != {"schema_version", "locked", "invoice_ids"}
                                       or g_data.get("schema_version") != "1"):
                fail("-", "golden_subset", "golden subset must be an object with schema_version '1', locked, invoice_ids")
            elif g_data is not None:
                if g_data.get("locked") is not True:
                    fail("-", "golden_subset", "locked must be true")
                g_ids = g_data.get("invoice_ids")
                if (not isinstance(g_ids, list) or not g_ids
                        or not all(isinstance(x, str) for x in g_ids) or g_ids != sorted(set(g_ids))):
                    fail("-", "golden_subset", "invoice_ids must be a non-empty sorted unique list of strings")
                else:
                    for gid in g_ids:
                        if gid not in seen_ids:
                            fail(gid, "golden_subset", "golden invoice_id missing from ground truth")

    for line in problems:
        print(line)
    print(f"Summary: invoices={len(invoices)} problems={len(problems)}")
    return problems, (0 if not problems else 1)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Lab 03 invoice corpus and ground truth.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Path to lab-03-invoice-processing folder.",
    )
    args = parser.parse_args()
    _, code = run_checks(args.root.resolve())
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # fail closed: never report success after an unexpected error
        print(f"FAIL - input_error unexpected {type(exc).__name__}: {exc}")
        sys.exit(2)
