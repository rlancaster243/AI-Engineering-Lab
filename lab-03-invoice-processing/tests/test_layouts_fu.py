#!/usr/bin/env python3
"""Unit tests for Lab 03 layout adapter follow-up (L03-LAYOUTS-FU)."""

import json
from pathlib import Path
import sys
import unittest

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
LAYOUTS_DIR = LAB_ROOT / "fixtures" / "layouts"
RESULT_PATH = LAB_ROOT / "outputs" / "layouts-result.json"
REGISTRY_PATH = LAB_ROOT / "corpus" / "vendor-registry.json"
DATE_RANGE_PATH = LAB_ROOT / "corpus" / "date-range.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import fake_ocr  # noqa: E402
import layout_adapter  # noqa: E402
import router  # noqa: E402
import validator  # noqa: E402

EXTRA_ITEM_LINE = "4   Extra item                     1        30.00    30.00"
EXTRA_ITEM_LINE_2 = "5   Extra item two                 1        20.00    20.00"


class TestLayoutsFollowUp(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = validator.load_registry(REGISTRY_PATH)
        self.date_range = validator.load_date_range(DATE_RANGE_PATH)

    def _route(self, rec: dict) -> str:
        findings = validator.validate_record(rec, self.registry, self.date_range)
        return router.route_record(rec, findings)["route"]

    def _insert_before_subtotal(self, text: str, new_lines: list[str]) -> str:
        lines = text.splitlines()
        idx = next(i for i, ln in enumerate(lines) if ln.strip().startswith("Subtotal:"))
        return "\n".join(lines[:idx] + new_lines + lines[idx:]) + "\n"

    def _insert_after(self, text: str, prefix: str, new_lines: list[str]) -> str:
        lines = text.splitlines()
        idx = next(i for i, ln in enumerate(lines) if ln.strip().startswith(prefix))
        return "\n".join(lines[: idx + 1] + new_lines + lines[idx + 1 :]) + "\n"

    def test_f2_duplicate_conflicting_labels_lay3_and_lay5(self) -> None:
        cases = (
            ("LAY-3-INV-003.txt", "LAY-3"),
            ("LAY-5-INV-005.txt", "LAY-5"),
        )
        dups = (
            ("Total: 999.99", "total"),
            ("Vendor ID: V-999", "vendor_id"),
        )
        for fname, expected_layout in cases:
            base = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            for dup_line, field in dups:
                tampered = base + dup_line + "\n"
                lid, rec = layout_adapter.adapt(tampered)
                route = self._route(rec)
                self.assertEqual(lid, expected_layout, f"{fname} + {dup_line}")
                self.assertEqual(route, "human-review", f"{fname} + {dup_line}")
                self.assertIn(
                    {"field": field, "reason": "duplicate label"},
                    rec["missing"],
                    f"{fname} + {dup_line}",
                )

    def test_f2_duplicate_same_value_total_lay3_and_lay5(self) -> None:
        for fname, expected_layout in (
            ("LAY-3-INV-003.txt", "LAY-3"),
            ("LAY-5-INV-005.txt", "LAY-5"),
        ):
            base = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            total_line = next(ln for ln in base.splitlines() if ln.strip().startswith("Total:"))
            tampered = base + total_line + "\n"
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, expected_layout, fname)
            self.assertEqual(self._route(rec), "human-review", fname)
            self.assertIn(
                {"field": "total", "reason": "duplicate label"},
                rec["missing"],
                fname,
            )

    def test_f2_lay1_keeps_pass_and_layout(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-1-INV-001.txt")
        for dup_line in ("Total: 999.99", "Vendor ID: V-999"):
            lid, rec = layout_adapter.adapt(base + dup_line + "\n")
            self.assertEqual(lid, "LAY-1", dup_line)
            self.assertEqual(self._route(rec), "pass", dup_line)

    def test_f3_lay3_item_after_inserted_label_line(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        for label_line in ("Currency: XXX", "Vendor: Other Co.", "Invoice ID: INV-999"):
            tampered = self._insert_before_subtotal(base, [label_line, EXTRA_ITEM_LINE])
            lid, rec = layout_adapter.adapt(tampered)
            route = self._route(rec)
            self.assertEqual(lid, "LAY-3", label_line)
            self.assertEqual(route, "human-review", label_line)
            self.assertNotEqual(route, "pass", label_line)
            self.assertIn(
                {"field": "line_items", "reason": "line item after label line"},
                rec["missing"],
                label_line,
            )

    def test_f3_lay3_control_extra_item_only(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        tampered = self._insert_before_subtotal(base, [EXTRA_ITEM_LINE])
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-3")
        self.assertEqual(len(rec["line_items"]), 4)
        self.assertNotEqual(self._route(rec), "pass")

    def test_non_regression_all_26_fixtures_match_committed_result(self) -> None:
        result = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
        rows_by_id = {row["fixture_id"]: row for row in result["fixtures"]}
        txt_files = sorted(LAYOUTS_DIR.glob("*.txt"))
        self.assertEqual(len(txt_files), 26)
        self.assertEqual(len(rows_by_id), 26)
        for path in txt_files:
            fid = path.stem
            row = rows_by_id[fid]
            text = fake_ocr.fake_ocr(path)
            lid, rec = layout_adapter.adapt(text)
            route = self._route(rec)
            self.assertEqual(lid, row["layout"], fid)
            self.assertEqual(rec, row["record"], fid)
            self.assertEqual(route, row["route"], fid)

    def test_lay2_and_lay4_still_flag_duplicate_label(self) -> None:
        for fname, expected_layout in (
            ("LAY-2-INV-002.txt", "LAY-2"),
            ("LAY-4-INV-004.txt", "LAY-4"),
        ):
            base = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            lid, rec = layout_adapter.adapt(base + "Total: 999.99\n")
            self.assertEqual(lid, expected_layout, fname)
            self.assertEqual(self._route(rec), "human-review", fname)
            self.assertIn(
                {"field": "total", "reason": "duplicate label"},
                rec["missing"],
                fname,
            )

    def test_f1_clean_money_leading_zero_group(self) -> None:
        self.assertEqual(layout_adapter._clean_money("$0,018.90"), "18.90")
        self.assertEqual(layout_adapter._clean_money("$0018.90"), "0018.90")

    def test_edge_indented_duplicate_lay3_and_lay5(self) -> None:
        for fname, expected_layout in (
            ("LAY-3-INV-003.txt", "LAY-3"),
            ("LAY-5-INV-005.txt", "LAY-5"),
        ):
            base = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            tampered = base + "  Total: 999.99\n"
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, expected_layout, fname)
            self.assertEqual(self._route(rec), "human-review", fname)
            self.assertIn(
                {"field": "total", "reason": "duplicate label"},
                rec["missing"],
                fname,
            )

    def test_edge_mid_text_duplicate_currency_lay3_and_lay5(self) -> None:
        for fname, expected_layout in (
            ("LAY-3-INV-003.txt", "LAY-3"),
            ("LAY-5-INV-005.txt", "LAY-5"),
        ):
            base = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            tampered = self._insert_after(base, "Currency: USD", ["Currency: XXX"])
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, expected_layout, fname)
            self.assertEqual(self._route(rec), "human-review", fname)

    def test_edge_crlf_f2_append_lay3_and_lay5(self) -> None:
        for fname, expected_layout in (
            ("LAY-3-INV-003.txt", "LAY-3"),
            ("LAY-5-INV-005.txt", "LAY-5"),
        ):
            base = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            tampered = (base + "Total: 999.99\n").replace("\n", "\r\n")
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, expected_layout, fname)
            self.assertEqual(self._route(rec), "human-review", fname)

    def test_edge_f3_crlf_lay3(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        tampered = self._insert_before_subtotal(
            base, ["Currency: XXX", EXTRA_ITEM_LINE]
        ).replace("\n", "\r\n")
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-3")
        self.assertEqual(self._route(rec), "human-review")

    def test_edge_f3_label_with_no_item_after_lay3(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        tampered = self._insert_before_subtotal(base, ["Currency: XXX"])
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-3")
        self.assertNotEqual(self._route(rec), "pass")

    def test_edge_f3_two_extra_items_after_label_lay3(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        tampered = self._insert_before_subtotal(
            base, ["Currency: XXX", EXTRA_ITEM_LINE, EXTRA_ITEM_LINE_2]
        )
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-3")
        self.assertEqual(self._route(rec), "human-review")

    def test_edge_f3_no_subtotal_line_lay3(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        tampered = (
            "\n".join(
                ln for ln in base.splitlines() if not ln.strip().startswith("Subtotal:")
            )
            + "\n"
        )
        lid, rec = layout_adapter.adapt(tampered)
        self.assertNotEqual(self._route(rec), "pass")

    def test_edge_lay6_unchanged(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-6-INV-006.txt")
        lid_diff, rec_diff = layout_adapter.adapt(base + "Total: 999.99\n")
        self.assertEqual(lid_diff, "LAY-6")
        self.assertEqual(self._route(rec_diff), "human-review")

        total_line = next(ln for ln in base.splitlines() if ln.strip().startswith("Total:"))
        lid_same, rec_same = layout_adapter.adapt(base + total_line + "\n")
        self.assertEqual(lid_same, "LAY-6")
        self.assertEqual(self._route(rec_same), "pass")


if __name__ == "__main__":
    unittest.main()
