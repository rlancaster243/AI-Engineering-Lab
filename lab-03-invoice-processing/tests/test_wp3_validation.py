#!/usr/bin/env python3
"""Unit tests for Lab 03 WP-3 validator, router, runner, and comparison script."""

import contextlib
import copy
import io
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sys
import tempfile
import unittest

TESTS_DIR = Path(__file__).resolve().parent
LAB_ROOT = TESTS_DIR.parent
SRC_DIR = LAB_ROOT / "src"

for _p in (str(SRC_DIR), str(TESTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import compare_validation
import router
import run_validation
import validator

REGISTRY = {
    "V-001": {"name": "Alderbrook Paperworks Ltd.", "tax_rate": Decimal("0.0000")},
    "V-002": {"name": "Bramblewood Office Fixtures", "tax_rate": Decimal("0.0500")},
    "V-004": {"name": "Duskhollow Print & Bind", "tax_rate": Decimal("0.0700")},
}
DATE_RANGE = (date(2026, 1, 1), date(2026, 12, 31), True)


def _valid_record() -> dict:
    return {
        "invoice_id": "T-001",
        "vendor_id": "V-004",
        "vendor_name": "Duskhollow Print & Bind",
        "invoice_date": "2026-02-14",
        "currency": "USD",
        "line_items": [
            {
                "line_no": 1,
                "description": "Binders",
                "quantity": 2,
                "unit_price": "16.45",
                "amount": "32.90",
            },
            {
                "line_no": 2,
                "description": "Markers",
                "quantity": 3,
                "unit_price": "11.20",
                "amount": "33.60",
            },
        ],
        "subtotal": "66.50",
        "tax": "4.66",
        "total": "71.16",
        "missing": [],
    }


class TestValidator(unittest.TestCase):
    def test_valid_record_passes(self) -> None:
        self.assertEqual(validator.validate_record(_valid_record(), REGISTRY, DATE_RANGE), [])

    def test_v0_missing_field_and_missing_list(self) -> None:
        rec = _valid_record()
        rec["total"] = None
        rec["missing"] = [{"field": "total", "reason": "unreadable"}]
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        self.assertEqual([(f["field"], f["reason"]) for f in findings], [("total", "missing_field")])

        rec2 = _valid_record()
        rec2["missing"] = [{"field": "subtotal", "reason": "flagged"}]
        findings2 = validator.validate_record(rec2, REGISTRY, DATE_RANGE)
        self.assertEqual([(f["field"], f["reason"]) for f in findings2], [("subtotal", "missing_field")])

    def test_v0_unparseable_fields(self) -> None:
        rec = _valid_record()
        rec["invoice_date"] = "2026-13-40"
        rec["total"] = "71.1"
        rec["line_items"][0]["quantity"] = 0
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        pairs = {(f["field"], f["reason"]) for f in findings}
        self.assertIn(("invoice_date", "unparseable_field"), pairs)
        self.assertIn(("total", "unparseable_field"), pairs)
        self.assertIn(("line_items[1].quantity", "unparseable_field"), pairs)

    def test_no_crash_on_bad_inputs(self) -> None:
        for bad in (None, [], "text", 42, True):
            findings = validator.validate_record(bad, REGISTRY, DATE_RANGE)
            self.assertEqual(findings[0]["field"], "record")
            self.assertEqual(findings[0]["reason"], "unparseable_field")

        weird = {
            "invoice_id": ["x"],
            "vendor_id": 123,
            "vendor_name": {},
            "invoice_date": 20260101,
            "line_items": [None, "bad", {"quantity": True, "unit_price": 1.2, "amount": []}],
            "subtotal": None,
            "tax": "abc",
            "total": False,
            "missing": "not-a-list",
        }
        findings = validator.validate_record(weird, REGISTRY, DATE_RANGE)
        self.assertTrue(len(findings) >= 1)

    def test_v1_line_arithmetic(self) -> None:
        rec = _valid_record()
        rec["line_items"][0]["amount"] = "33.90"
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        reasons = [(f["field"], f["reason"]) for f in findings]
        self.assertIn(("line_items[1].amount", "line_arithmetic"), reasons)
        self.assertIn(("subtotal", "line_arithmetic"), reasons)

    def test_v2_wrong_total(self) -> None:
        rec = _valid_record()
        rec["total"] = "72.16"
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        self.assertEqual([(f["field"], f["reason"]) for f in findings], [("total", "wrong_total")])

    def test_v3_date_out_of_range(self) -> None:
        rec = _valid_record()
        rec["invoice_date"] = "2025-12-31"
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        self.assertEqual(
            [(f["field"], f["reason"]) for f in findings],
            [("invoice_date", "date_out_of_range")],
        )

        # Exclusive boundary check
        rec2 = _valid_record()
        rec2["invoice_date"] = "2026-01-01"
        excl = (date(2026, 1, 1), date(2026, 12, 31), False)
        findings2 = validator.validate_record(rec2, REGISTRY, excl)
        self.assertEqual(
            [(f["field"], f["reason"]) for f in findings2],
            [("invoice_date", "date_out_of_range")],
        )

    def test_v4_unknown_vendor_and_name_mismatch_skips_v5(self) -> None:
        rec = _valid_record()
        rec["vendor_id"] = "V-999"
        rec["tax"] = "99.99"
        rec["total"] = "166.49"
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        self.assertEqual(
            [(f["field"], f["reason"]) for f in findings],
            [("vendor_id", "unknown_vendor")],
        )

        rec2 = _valid_record()
        rec2["vendor_name"] = "Wrong Name"
        findings2 = validator.validate_record(rec2, REGISTRY, DATE_RANGE)
        self.assertEqual(
            [(f["field"], f["reason"]) for f in findings2],
            [("vendor_name", "unknown_vendor")],
        )

    def test_v5_tax_mismatch_half_up_rounding(self) -> None:
        rec = _valid_record()
        # 66.50 * 0.0700 = 4.655 -> half up 4.66; set to 4.65 to verify rounding rule
        rec["tax"] = "4.65"
        rec["total"] = "71.15"
        findings = validator.validate_record(rec, REGISTRY, DATE_RANGE)
        self.assertEqual([(f["field"], f["reason"]) for f in findings], [("tax", "tax_mismatch")])


class TestRouter(unittest.TestCase):
    def test_routes_and_ordering(self) -> None:
        rec = _valid_record()
        passed = router.route_record(rec, [])
        self.assertEqual(passed["route"], "pass")
        self.assertEqual(passed["field"], "none")
        self.assertEqual(passed["reason"], "all validation rules passed")
        self.assertEqual(passed["failures"], [])

        failed = router.route_record(
            rec,
            [
                {"field": "tax", "reason": "tax_mismatch", "detail": "bad tax"},
                {"field": "total", "reason": "wrong_total", "detail": "bad total"},
            ],
        )
        self.assertEqual(failed["route"], "fail")
        self.assertEqual(failed["field"], "total")
        self.assertTrue(failed["reason"].startswith("wrong_total:"))
        self.assertEqual(failed["failures"], ["tax_mismatch", "wrong_total"])

        review = router.route_record(
            rec,
            [
                {"field": "invoice_date", "reason": "date_out_of_range", "detail": "old"},
                {"field": "subtotal", "reason": "missing_field", "detail": "absent"},
            ],
        )
        self.assertEqual(review["route"], "human-review")
        self.assertEqual(review["field"], "subtotal")
        self.assertTrue(review["reason"].startswith("missing_field:"))
        self.assertEqual(review["failures"], ["date_out_of_range", "missing_field"])


class TestRunnerAndCompare(unittest.TestCase):
    def test_run_and_compare_in_tempdir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "corpus").mkdir()
            (root / "outputs").mkdir()
            (root / "cases").mkdir()
            (root / "tests").mkdir()

            (root / "corpus" / "vendor-registry.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "vendors": [
                            {
                                "vendor_id": "V-004",
                                "name": "Duskhollow Print & Bind",
                                "tax_rate": "0.0700",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (root / "corpus" / "date-range.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "start": "2026-01-01",
                        "end": "2026-12-31",
                        "inclusive": True,
                    }
                ),
                encoding="utf-8",
            )
            rec_ok = _valid_record()
            rec_ok["invoice_id"] = "INV-001"
            rec_bad = copy.deepcopy(rec_ok)
            rec_bad["invoice_id"] = "INV-002"
            rec_bad["total"] = "99.99"

            (root / "outputs" / "extracted.json").write_text(
                json.dumps({"schema_version": "1", "records": [rec_ok, rec_bad]}),
                encoding="utf-8",
            )
            (root / "cases" / "wp3-failure-cases.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "packet": "L0205-W3-L03-WP3",
                        "cases": [
                            {
                                "case_id": "FC-01",
                                "covers": "wrong_total",
                                "record": rec_bad,
                                "expected_route": "fail",
                                "expected_failures": ["wrong_total"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (root / "tests" / "ground-truth.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1",
                        "failure_types": [
                            "wrong_total",
                            "date_out_of_range",
                            "unknown_vendor",
                            "tax_mismatch",
                        ],
                        "invoices": [
                            {
                                "invoice_id": "INV-001",
                                "expected_validation": "pass",
                                "expected_failures": [],
                            },
                            {
                                "invoice_id": "INV-002",
                                "expected_validation": "fail",
                                "expected_failures": ["wrong_total"],
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(run_validation.main(["--lab-root", str(root)]), 0)
            routed = json.loads((root / "outputs" / "routed.json").read_text(encoding="utf-8"))
            self.assertEqual(len(routed["invoices"]), 2)
            self.assertEqual(len(routed["cases"]), 1)
            for item in routed["invoices"] + routed["cases"]:
                for key in ("invoice_id", "route", "field", "reason", "findings", "failures"):
                    self.assertIn(key, item)

            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(compare_validation.main(["--lab-root", str(root)]), 0)

            # Missing input returns non-zero
            (root / "outputs" / "extracted.json").unlink()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(run_validation.main(["--lab-root", str(root)]), 0)
                self.assertNotEqual(
                    compare_validation.main(
                    [
                        "--routed",
                        str(root / "missing.json"),
                        "--ground-truth",
                        str(root / "tests" / "ground-truth.json"),
                        "--cases",
                            str(root / "cases" / "wp3-failure-cases.json"),
                        ]
                    ),
                    0,
                )


    def test_no_ground_truth_reference_in_wp3_src(self) -> None:
        needle = "ground" + "-truth"
        for name in ("validator.py", "router.py", "run_validation.py"):
            text = (SRC_DIR / name).read_text(encoding="utf-8")
            self.assertNotIn(needle, text, f"{name} must not reference ground truth")


if __name__ == "__main__":
    unittest.main()
