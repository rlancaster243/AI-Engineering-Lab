#!/usr/bin/env python3
"""Unit tests for Lab 03 N1 follow-up (L03-N1-FU)."""

import json
from pathlib import Path
import sys
import unittest

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
LAYOUTS_DIR = LAB_ROOT / "fixtures" / "layouts"
CORPUS_DIR = LAB_ROOT / "corpus" / "invoices"
LAYOUTS_RESULT_PATH = LAB_ROOT / "outputs" / "layouts-result.json"
EXTRACTED_PATH = LAB_ROOT / "outputs" / "extracted.json"
REGISTRY_PATH = LAB_ROOT / "corpus" / "vendor-registry.json"
DATE_RANGE_PATH = LAB_ROOT / "corpus" / "date-range.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import extractor  # noqa: E402
import fake_ocr  # noqa: E402
import layout_adapter  # noqa: E402
import router  # noqa: E402
import validator  # noqa: E402

PASSING_FIXTURES = {
    "LAY-1": "LAY-1-INV-001.txt",
    "LAY-2": "LAY-2-INV-002.txt",
    "LAY-3": "LAY-3-INV-003.txt",
    "LAY-4": "LAY-4-INV-004.txt",
    "LAY-5": "LAY-5-INV-005.txt",
    "LAY-6": "LAY-6-INV-006.txt",
}

EXTRA_ITEMS = {
    "LAY-1": "3 | Extra item | 1 | 30.00 | 30.00",
    "LAY-2": "3 | Extra item | 1 | 30.00 | 30.00",
    "LAY-3": "4   Extra item                     1        30.00    30.00",
    "LAY-4": "3 | Extra item | 1 | 30.00 | 30.00",
    "LAY-5": "4 | Extra item | 1 | $30.00 | $30.00",
    "LAY-6": "3 | Extra item | 1 | 30.00 | 30.00",
}

SECOND_EXTRA_ITEMS = {
    layout_id: row.replace("Extra item", "Second extra")
    for layout_id, row in EXTRA_ITEMS.items()
}

WP1_EXTRA_ITEM = "9 | Extra item | 1 | 30.00 | 30.00"
MALFORMED_ROW = "3 | Broken item | x"
TRAILING_NOTE = "Thank you for your business"


def _subtotal_label(layout_id: str) -> str:
    return "Sub-total:" if layout_id == "LAY-2" else "Subtotal:"


def _total_label(layout_id: str) -> str:
    return "Amount Due:" if layout_id == "LAY-2" else "Total:"


class TestN1FollowUp(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = validator.load_registry(REGISTRY_PATH)
        self.date_range = validator.load_date_range(DATE_RANGE_PATH)

    def _route(self, rec: dict) -> str:
        findings = validator.validate_record(rec, self.registry, self.date_range)
        return router.route_record(rec, findings)["route"]

    def _insert_after_last(self, text: str, prefix: str, new_lines: list[str]) -> str:
        lines = text.splitlines()
        idx = max(i for i, ln in enumerate(lines) if ln.strip().startswith(prefix))
        return "\n".join(lines[: idx + 1] + new_lines + lines[idx + 1 :]) + "\n"

    def _insert_before_subtotal(
        self, text: str, prefix: str, new_lines: list[str]
    ) -> str:
        lines = text.splitlines()
        idx = next(i for i, ln in enumerate(lines) if ln.strip().startswith(prefix))
        return "\n".join(lines[:idx] + new_lines + lines[idx:]) + "\n"

    def test_01_item_after_subtotal_all_six_layouts(self) -> None:
        for layout_id, fname in PASSING_FIXTURES.items():
            base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            base_lid, base_rec = layout_adapter.adapt(base_text)
            self.assertEqual(base_lid, layout_id, fname)
            self.assertEqual(self._route(base_rec), "pass", fname)

            tampered = self._insert_after_last(
                base_text, _subtotal_label(layout_id), [EXTRA_ITEMS[layout_id]]
            )
            lid, rec = layout_adapter.adapt(tampered)
            route = self._route(rec)
            self.assertEqual(lid, layout_id, fname)
            self.assertEqual(
                len(rec["line_items"]), len(base_rec["line_items"]) + 1, fname
            )
            self.assertNotEqual(route, "pass", fname)

    def test_02_item_after_subtotal_wp1_inv_001(self) -> None:
        base_text = fake_ocr.fake_ocr(CORPUS_DIR / "INV-001.txt")
        base_rec = extractor.extract(base_text, "INV-001")
        self.assertEqual(self._route(base_rec), "pass")

        tampered = self._insert_after_last(base_text, "Subtotal:", [WP1_EXTRA_ITEM])
        rec = extractor.extract(tampered, "INV-001")
        self.assertEqual(len(rec["line_items"]), len(base_rec["line_items"]) + 1)
        self.assertNotEqual(self._route(rec), "pass")

    def test_03_item_after_tax_and_total_and_lay4_trailer(self) -> None:
        for layout_id in ("LAY-1", "LAY-2", "LAY-3", "LAY-5", "LAY-6"):
            fname = PASSING_FIXTURES[layout_id]
            base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            _, base_rec = layout_adapter.adapt(base_text)
            for prefix in ("Tax:", _total_label(layout_id)):
                tampered = self._insert_after_last(
                    base_text, prefix, [EXTRA_ITEMS[layout_id]]
                )
                lid, rec = layout_adapter.adapt(tampered)
                self.assertEqual(lid, layout_id, f"{fname} after {prefix}")
                self.assertEqual(
                    len(rec["line_items"]),
                    len(base_rec["line_items"]) + 1,
                    f"{fname} after {prefix}",
                )
                self.assertNotEqual(
                    self._route(rec), "pass", f"{fname} after {prefix}"
                )

        lay4_text = fake_ocr.fake_ocr(LAYOUTS_DIR / PASSING_FIXTURES["LAY-4"])
        _, lay4_base = layout_adapter.adapt(lay4_text)
        tampered_lay4 = self._insert_after_last(
            lay4_text, "Subtotal:", [EXTRA_ITEMS["LAY-4"]]
        )
        lid, rec = layout_adapter.adapt(tampered_lay4)
        self.assertEqual(lid, "LAY-4")
        self.assertEqual(len(rec["line_items"]), len(lay4_base["line_items"]) + 1)
        self.assertNotEqual(self._route(rec), "pass")

    def test_04_crlf_endings_lay1_and_lay3(self) -> None:
        for layout_id in ("LAY-1", "LAY-3"):
            fname = PASSING_FIXTURES[layout_id]
            base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            _, base_rec = layout_adapter.adapt(base_text)
            lf_text = self._insert_after_last(
                base_text, _subtotal_label(layout_id), [EXTRA_ITEMS[layout_id]]
            )
            crlf_text = "\r\n".join(lf_text.splitlines()) + "\r\n"
            lid, rec = layout_adapter.adapt(crlf_text)
            self.assertEqual(lid, layout_id, fname)
            self.assertEqual(
                len(rec["line_items"]), len(base_rec["line_items"]) + 1, fname
            )
            self.assertNotEqual(self._route(rec), "pass", fname)

    def test_05_two_items_after_subtotal(self) -> None:
        for layout_id in ("LAY-1", "LAY-3", "LAY-5"):
            fname = PASSING_FIXTURES[layout_id]
            base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            _, base_rec = layout_adapter.adapt(base_text)
            tampered = self._insert_after_last(
                base_text,
                _subtotal_label(layout_id),
                [EXTRA_ITEMS[layout_id], SECOND_EXTRA_ITEMS[layout_id]],
            )
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, layout_id, fname)
            self.assertEqual(
                len(rec["line_items"]), len(base_rec["line_items"]) + 2, fname
            )
            self.assertNotEqual(self._route(rec), "pass", fname)

    def test_06_malformed_row_after_subtotal(self) -> None:
        lay1_text = fake_ocr.fake_ocr(LAYOUTS_DIR / PASSING_FIXTURES["LAY-1"])
        _, lay1_base = layout_adapter.adapt(lay1_text)
        tampered_lay1 = self._insert_after_last(
            lay1_text, "Subtotal:", [MALFORMED_ROW]
        )
        lid, rec = layout_adapter.adapt(tampered_lay1)
        self.assertEqual(lid, "LAY-1")
        self.assertEqual(len(rec["line_items"]), len(lay1_base["line_items"]) + 1)
        self.assertTrue(rec["missing"])
        self.assertNotEqual(self._route(rec), "pass")

        wp1_text = fake_ocr.fake_ocr(CORPUS_DIR / "INV-001.txt")
        wp1_base = extractor.extract(wp1_text, "INV-001")
        tampered_wp1 = self._insert_after_last(
            wp1_text, "Subtotal:", [MALFORMED_ROW]
        )
        wp1_rec = extractor.extract(tampered_wp1, "INV-001")
        self.assertEqual(len(wp1_rec["line_items"]), len(wp1_base["line_items"]) + 1)
        self.assertTrue(wp1_rec["missing"])
        self.assertNotEqual(self._route(wp1_rec), "pass")

    def test_07_control_item_before_subtotal(self) -> None:
        for layout_id, fname in PASSING_FIXTURES.items():
            base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            _, base_rec = layout_adapter.adapt(base_text)
            tampered = self._insert_before_subtotal(
                base_text, _subtotal_label(layout_id), [EXTRA_ITEMS[layout_id]]
            )
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, layout_id, fname)
            self.assertEqual(
                len(rec["line_items"]), len(base_rec["line_items"]) + 1, fname
            )
            self.assertEqual(self._route(rec), "fail", fname)

    def test_08_trailing_note_after_total(self) -> None:
        for layout_id in ("LAY-1", "LAY-3", "LAY-5", "LAY-6"):
            fname = PASSING_FIXTURES[layout_id]
            base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            _, base_rec = layout_adapter.adapt(base_text)
            tampered = self._insert_after_last(
                base_text, _total_label(layout_id), [TRAILING_NOTE]
            )
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, layout_id, fname)
            self.assertEqual(
                len(rec["line_items"]), len(base_rec["line_items"]), fname
            )
            self.assertEqual(self._route(rec), "pass", fname)

        wp1_text = fake_ocr.fake_ocr(CORPUS_DIR / "INV-001.txt")
        wp1_base = extractor.extract(wp1_text, "INV-001")
        tampered_wp1 = self._insert_after_last(
            wp1_text, "Total:", [TRAILING_NOTE]
        )
        wp1_rec = extractor.extract(tampered_wp1, "INV-001")
        self.assertEqual(len(wp1_rec["line_items"]), len(wp1_base["line_items"]))
        self.assertEqual(self._route(wp1_rec), "pass")

    def test_09_currency_duplicate_after_subtotal_lay3(self) -> None:
        base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / PASSING_FIXTURES["LAY-3"])
        _, base_rec = layout_adapter.adapt(base_text)
        tampered = self._insert_after_last(base_text, "Subtotal:", ["Currency: XXX"])
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-3")
        self.assertEqual(len(rec["line_items"]), len(base_rec["line_items"]))
        self.assertEqual(self._route(rec), "human-review")
        self.assertIn(
            {"field": "currency", "reason": "duplicate label"},
            rec["missing"],
        )

    def test_10_f3_label_then_item_before_subtotal_lay3(self) -> None:
        base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / PASSING_FIXTURES["LAY-3"])
        _, base_rec = layout_adapter.adapt(base_text)
        base_count = len(base_rec["line_items"])
        for label_line in (
            "Currency: XXX",
            "Vendor: Other Co.",
            "Invoice ID: INV-999",
        ):
            tampered = self._insert_before_subtotal(
                base_text, "Subtotal:", [label_line, EXTRA_ITEMS["LAY-3"]]
            )
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, "LAY-3", label_line)
            self.assertEqual(len(rec["line_items"]), base_count, label_line)
            self.assertEqual(self._route(rec), "human-review", label_line)
            self.assertIn(
                {"field": "line_items", "reason": "line item after label line"},
                rec["missing"],
                label_line,
            )

    def test_11_non_regression_layouts_and_wp1(self) -> None:
        layouts_result = json.loads(LAYOUTS_RESULT_PATH.read_text(encoding="utf-8"))
        rows_by_id = {row["fixture_id"]: row for row in layouts_result["fixtures"]}
        layout_files = sorted(LAYOUTS_DIR.glob("*.txt"))
        self.assertEqual(len(layout_files), 26)
        self.assertEqual(len(rows_by_id), 26)
        for path in layout_files:
            fid = path.stem
            row = rows_by_id[fid]
            text = fake_ocr.fake_ocr(path)
            lid, rec = layout_adapter.adapt(text)
            route = self._route(rec)
            self.assertEqual(lid, row["layout"], fid)
            self.assertEqual(rec, row["record"], fid)
            self.assertEqual(route, row["route"], fid)

        extracted_data = json.loads(EXTRACTED_PATH.read_text(encoding="utf-8"))
        recs_by_id = {row["invoice_id"]: row for row in extracted_data["records"]}
        corpus_files = sorted(CORPUS_DIR.glob("*.txt"))
        self.assertEqual(len(corpus_files), 32)
        self.assertEqual(len(recs_by_id), 32)
        for path in corpus_files:
            stem = path.stem
            text = fake_ocr.fake_ocr(path)
            rec = extractor.extract(text, stem)
            self.assertEqual(rec, recs_by_id[stem], stem)

    def test_12_extractor_source_excludes_disallowed_phrase(self) -> None:
        source = (SRC_DIR / "extractor.py").read_text(encoding="utf-8")
        forbidden = "ground" + "-truth"
        self.assertNotIn(forbidden, source)

    def test_13_lay5_item_after_subtotal_routes_human_review(self) -> None:
        base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / PASSING_FIXTURES["LAY-5"])
        _, base_rec = layout_adapter.adapt(base_text)
        base_count = len(base_rec["line_items"])

        tampered = self._insert_after_last(
            base_text, "Subtotal:", [EXTRA_ITEMS["LAY-5"]]
        )
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-5")
        self.assertEqual(len(rec["line_items"]), base_count + 1)
        self.assertEqual(self._route(rec), "human-review")

    def test_14_duplicate_currency_after_subtotal_lay5(self) -> None:
        base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / PASSING_FIXTURES["LAY-5"])
        _, base_rec = layout_adapter.adapt(base_text)
        base_count = len(base_rec["line_items"])

        tampered = base_text.rstrip("\r\n") + "\nCurrency: XXX\n"
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-5")
        self.assertEqual(len(rec["line_items"]), base_count)
        self.assertEqual(self._route(rec), "human-review")
        self.assertIn(
            {"field": "currency", "reason": "duplicate label"},
            rec["missing"],
        )

    def test_15_malformed_row_after_subtotal_recorded_as_malformed_item(self) -> None:
        base_text = fake_ocr.fake_ocr(CORPUS_DIR / "INV-001.txt")
        tampered = self._insert_after_last(
            base_text, "Subtotal:", [MALFORMED_ROW]
        )
        rec = extractor.extract(tampered, "INV-001")
        self.assertEqual(
            rec["line_items"][-1],
            {
                "line_no": None,
                "description": None,
                "quantity": None,
                "unit_price": None,
                "amount": None,
            },
        )
        self.assertTrue(
            any(
                entry.get("field") == "line_items[3].amount"
                and str(entry.get("reason", "")).startswith("malformed line item")
                for entry in rec["missing"]
            ),
            rec["missing"],
        )


if __name__ == "__main__":
    unittest.main()
