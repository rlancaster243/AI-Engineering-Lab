#!/usr/bin/env python3
"""Unit tests for Lab 03 WP-2 fake OCR, extractor, pipeline, schema check, and comparison."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
TESTS_DIR = LAB_ROOT / "tests"
for _p in (SRC_DIR, TESTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import check_extracted
import compare_extracted
import extractor
import fake_ocr
import run_pipeline

CLEAN_INVOICE = """\
INVOICE
Invoice ID: INV-001
Vendor ID: V-001
Vendor: Alderbrook Paperworks Ltd.
Invoice Date: 2026-01-05
Currency: USD
Line Items:
1 | Recycled copy paper case | 2 | 34.50 | 69.00
2 | Blue gel pens box of 12 | 3 | 9.40 | 28.20
Subtotal: 97.20
Tax: 0.00
Total: 97.20
"""


def _make_valid_payload() -> dict:
    records = []
    for i in range(1, 33):
        inv_id = f"INV-{i:03d}"
        records.append(
            {
                "invoice_id": inv_id,
                "vendor_id": "V-001",
                "vendor_name": "Alderbrook Paperworks Ltd.",
                "invoice_date": "2026-01-05",
                "currency": "USD",
                "line_items": [
                    {
                        "line_no": 1,
                        "description": "Paper",
                        "quantity": 1,
                        "unit_price": "10.00",
                        "amount": "10.00",
                    }
                ],
                "subtotal": "10.00",
                "tax": "0.00",
                "total": "10.00",
                "missing": [],
            }
        )
    return {
        "schema_version": "1",
        "packet": "L0205-W2-L03-WP2",
        "ocr": "fake_ocr",
        "records": records,
    }


def _make_gt_payload(invoices: list[dict]) -> dict:
    return {
        "schema_version": "1",
        "packet": "L0205-W1-L03-WP1",
        "invoices": invoices,
    }


class TestFakeOcr(unittest.TestCase):
    def test_fake_ocr_reads_utf8_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "INV-001.txt"
            p.write_text(CLEAN_INVOICE, encoding="utf-8")
            self.assertEqual(fake_ocr.fake_ocr(p), CLEAN_INVOICE)

    def test_fake_ocr_preserves_non_ascii_utf8(self) -> None:
        content = "INVOICE\nVendor: Café Müller\n"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "INV-002.txt"
            p.write_text(content, encoding="utf-8")
            self.assertEqual(fake_ocr.fake_ocr(p), content)


class TestExtractor(unittest.TestCase):
    def test_extractor_parses_clean_invoice(self) -> None:
        rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        self.assertEqual(rec["invoice_id"], "INV-001")
        self.assertEqual(rec["vendor_id"], "V-001")
        self.assertEqual(rec["vendor_name"], "Alderbrook Paperworks Ltd.")
        self.assertEqual(rec["invoice_date"], "2026-01-05")
        self.assertEqual(rec["currency"], "USD")
        self.assertEqual(
            rec["line_items"],
            [
                {
                    "line_no": 1,
                    "description": "Recycled copy paper case",
                    "quantity": 2,
                    "unit_price": "34.50",
                    "amount": "69.00",
                },
                {
                    "line_no": 2,
                    "description": "Blue gel pens box of 12",
                    "quantity": 3,
                    "unit_price": "9.40",
                    "amount": "28.20",
                },
            ],
        )
        self.assertEqual(rec["subtotal"], "97.20")
        self.assertEqual(rec["tax"], "0.00")
        self.assertEqual(rec["total"], "97.20")
        self.assertEqual(rec["missing"], [])

    def test_extractor_keeps_printed_wrong_total_without_correction(self) -> None:
        text = CLEAN_INVOICE.replace("Total: 97.20", "Total: 199.99")
        rec = extractor.extract(text, "INV-025")
        self.assertEqual(rec["subtotal"], "97.20")
        self.assertEqual(rec["tax"], "0.00")
        self.assertEqual(rec["total"], "199.99")
        self.assertEqual(rec["missing"], [])

    def test_extractor_missing_label_sets_null_and_reason(self) -> None:
        text = CLEAN_INVOICE.replace("Currency: USD\n", "")
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["currency"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["currency"])
        self.assertTrue(rec["missing"][0]["reason"])

    def test_extractor_malformed_money_sets_null_and_reason(self) -> None:
        text = CLEAN_INVOICE.replace("Subtotal: 97.20", "Subtotal: $97.2")
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["subtotal"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["subtotal"])

    def test_extractor_malformed_date_sets_null_and_reason(self) -> None:
        text = CLEAN_INVOICE.replace("Invoice Date: 2026-01-05", "Invoice Date: 01/05/2026")
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["invoice_date"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["invoice_date"])

    def test_extractor_invalid_calendar_date_sets_null_and_reason(self) -> None:
        text = CLEAN_INVOICE.replace("Invoice Date: 2026-01-05", "Invoice Date: 2026-02-30")
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["invoice_date"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["invoice_date"])

    def test_extractor_malformed_line_item_field_sets_null_and_reason(self) -> None:
        text = CLEAN_INVOICE.replace(
            "2 | Blue gel pens box of 12 | 3 | 9.40 | 28.20",
            "2 | Blue gel pens box of 12 | 0 | 9.40 | bad",
        )
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["line_items"][1]["quantity"])
        self.assertIsNone(rec["line_items"][1]["amount"])
        self.assertEqual(
            [m["field"] for m in rec["missing"]],
            ["line_items[2].quantity", "line_items[2].amount"],
        )

    def test_extractor_malformed_line_item_row_sets_all_item_fields_null(self) -> None:
        text = CLEAN_INVOICE.replace(
            "1 | Recycled copy paper case | 2 | 34.50 | 69.00",
            "unreadable line item text",
        )
        rec = extractor.extract(text, "INV-001")
        self.assertEqual(
            rec["line_items"][0],
            {
                "line_no": None,
                "description": None,
                "quantity": None,
                "unit_price": None,
                "amount": None,
            },
        )
        missing_fields = {m["field"] for m in rec["missing"]}
        self.assertEqual(
            missing_fields,
            {
                "line_items[1].line_no",
                "line_items[1].description",
                "line_items[1].quantity",
                "line_items[1].unit_price",
                "line_items[1].amount",
            },
        )

    def test_extractor_missing_line_items_section(self) -> None:
        text = "\n".join(
            [
                "INVOICE",
                "Invoice ID: INV-001",
                "Vendor ID: V-001",
                "Vendor: Acme",
                "Invoice Date: 2026-01-05",
                "Currency: USD",
                "Subtotal: 0.00",
                "Tax: 0.00",
                "Total: 0.00",
            ]
        )
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["line_items"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["line_items"])

    def test_extractor_empty_text_does_not_crash(self) -> None:
        rec = extractor.extract("", "INV-009")
        self.assertEqual(rec["invoice_id"], "INV-009")
        self.assertIsNone(rec["vendor_id"])
        self.assertIsNone(rec["line_items"])
        self.assertIsNone(rec["total"])
        self.assertEqual(len(rec["missing"]), 8)

    def test_extractor_garbage_text_does_not_crash(self) -> None:
        rec = extractor.extract("\x00\x01\xffgarbage\r\n@@@\n", "INV-010")
        self.assertEqual(rec["invoice_id"], "INV-010")
        self.assertIsNone(rec["subtotal"])
        self.assertEqual(len(rec["missing"]), 8)

    def test_extractor_uses_fallback_invoice_id_when_label_absent(self) -> None:
        text = CLEAN_INVOICE.replace("Invoice ID: INV-001\n", "")
        rec = extractor.extract(text, "INV-077")
        self.assertEqual(rec["invoice_id"], "INV-077")
        self.assertEqual(rec["missing"], [])


class TestRunPipeline(unittest.TestCase):
    def test_run_pipeline_writes_32_records_in_temp_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "lab"
            inv_dir = lab / "corpus" / "invoices"
            inv_dir.mkdir(parents=True)
            for i in range(1, 33):
                inv_id = f"INV-{i:03d}"
                text = CLEAN_INVOICE.replace("INV-001", inv_id)
                (inv_dir / f"{inv_id}.txt").write_text(text, encoding="utf-8")
            out_file = lab / "outputs" / "extracted.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = run_pipeline.run_pipeline(lab, out_file)
            self.assertEqual(code, 0)
            self.assertIn("pipeline: invoices=32 records=32 missing_fields=0", buf.getvalue())
            data = json.loads(out_file.read_text(encoding="utf-8"))
            self.assertEqual(data["schema_version"], "1")
            self.assertEqual(data["packet"], "L0205-W2-L03-WP2")
            self.assertEqual(data["ocr"], "fake_ocr")
            self.assertEqual(len(data["records"]), 32)
            self.assertEqual(data["records"][0]["invoice_id"], "INV-001")
            self.assertEqual(data["records"][-1]["invoice_id"], "INV-032")

    def test_run_pipeline_handles_per_invoice_read_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "lab"
            inv_dir = lab / "corpus" / "invoices"
            inv_dir.mkdir(parents=True)
            (inv_dir / "INV-001.txt").write_bytes(b"\xff\xfe\x00\x01")
            out_file = lab / "outputs" / "extracted.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = run_pipeline.run_pipeline(lab, out_file)
            self.assertEqual(code, 0)
            data = json.loads(out_file.read_text(encoding="utf-8"))
            rec = data["records"][0]
            self.assertEqual(rec["invoice_id"], "INV-001")
            self.assertIsNone(rec["vendor_id"])
            self.assertEqual(len(rec["missing"]), 8)

    def test_run_pipeline_exits_nonzero_on_missing_corpus_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "missing_lab"
            out_file = Path(tmp) / "out.json"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = run_pipeline.run_pipeline(lab, out_file)
            self.assertNotEqual(code, 0)


class TestCheckExtracted(unittest.TestCase):
    def test_check_extracted_passes_valid_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "extracted.json"
            p.write_text(json.dumps(_make_valid_payload()), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                problems, code = check_extracted.check_extracted(p)
            self.assertEqual(code, 0)
            self.assertEqual(problems, [])
            self.assertIn("Summary: records=32 problems=0", buf.getvalue())

    def test_check_extracted_fails_when_required_key_removed(self) -> None:
        payload = _make_valid_payload()
        del payload["records"][0]["total"]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "extracted.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                _, code = check_extracted.check_extracted(p)
            self.assertEqual(code, 1)
            self.assertIn("FAIL INV-001 missing record keys", buf.getvalue())

    def test_check_extracted_fails_when_null_field_has_no_missing_entry(self) -> None:
        payload = _make_valid_payload()
        payload["records"][2]["tax"] = None
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "extracted.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                _, code = check_extracted.check_extracted(p)
            self.assertEqual(code, 1)
            self.assertIn("FAIL INV-003 null field 'tax'", buf.getvalue())

    def test_check_extracted_fails_when_missing_entry_names_non_null_field(self) -> None:
        payload = _make_valid_payload()
        payload["records"][0]["missing"].append({"field": "tax", "reason": "bad"})
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "extracted.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                _, code = check_extracted.check_extracted(p)
            self.assertEqual(code, 1)
            self.assertIn("does not correspond to a null field", buf.getvalue())

    def test_check_extracted_fails_on_bad_money_format(self) -> None:
        payload = _make_valid_payload()
        payload["records"][0]["subtotal"] = "10.0"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "extracted.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                _, code = check_extracted.check_extracted(p)
            self.assertEqual(code, 1)
            self.assertIn("subtotal must match", buf.getvalue())

    def test_check_extracted_exits_2_on_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "bad.json"
            p.write_text("{not valid json", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                _, code = check_extracted.check_extracted(p)
            self.assertEqual(code, 2)
            self.assertIn("FAIL - input_error", buf.getvalue())


class TestCompareExtracted(unittest.TestCase):
    def test_compare_extracted_matches_equal_records(self) -> None:
        rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        with tempfile.TemporaryDirectory() as tmp:
            ext_p = Path(tmp) / "ext.json"
            gt_p = Path(tmp) / "gt.json"
            ext_p.write_text(json.dumps({"records": [rec]}), encoding="utf-8")
            gt_p.write_text(json.dumps(_make_gt_payload([rec])), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = compare_extracted.compare_extracted(ext_p, gt_p)
            self.assertEqual(code, 0)
            out = buf.getvalue()
            self.assertIn("records_all_fields_match=1 of 1", out)
            self.assertIn("mismatch_invoice_ids: none", out)

    def test_compare_extracted_counts_mismatch(self) -> None:
        gt_rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        ext_rec = dict(gt_rec)
        ext_rec["total"] = "1.00"
        ext_rec["vendor_name"] = None
        with tempfile.TemporaryDirectory() as tmp:
            ext_p = Path(tmp) / "ext.json"
            gt_p = Path(tmp) / "gt.json"
            ext_p.write_text(json.dumps({"records": [ext_rec]}), encoding="utf-8")
            gt_p.write_text(json.dumps(_make_gt_payload([gt_rec])), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = compare_extracted.compare_extracted(ext_p, gt_p)
            self.assertEqual(code, 0)
            out = buf.getvalue()
            self.assertIn("field total: match=0 mismatch=1 of 1", out)
            self.assertIn("vendor (vendor_id and vendor_name): match=0 mismatch=1 of 1", out)
            self.assertIn("mismatch INV-001 vendor_name", out)
            self.assertIn("mismatch INV-001 total", out)
            self.assertIn("mismatch_invoice_ids: INV-001", out)

    def test_compare_extracted_exits_2_on_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ext_p = Path(tmp) / "ext.json"
            gt_p = Path(tmp) / "gt.json"
            ext_p.write_text("bad json", encoding="utf-8")
            gt_p.write_text(json.dumps(_make_gt_payload([])), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = compare_extracted.compare_extracted(ext_p, gt_p)
            self.assertEqual(code, 2)


class TestGroundTruthIsolation(unittest.TestCase):
    def test_source_files_do_not_mention_ground_truth(self) -> None:
        for name in ("extractor.py", "fake_ocr.py"):
            source = (SRC_DIR / name).read_text(encoding="utf-8")
            self.assertNotIn("ground-truth", source, f"found ground-truth in {name}")
            self.assertNotIn("ground_truth", source, f"found ground_truth in {name}")


def _check_payload(payload) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "extracted.json"
        p.write_text(json.dumps(payload), encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _, code = check_extracted.check_extracted(p)
        return code, buf.getvalue()


def _compare(ext, gt) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as tmp:
        pe = Path(tmp) / "ext.json"
        pg = Path(tmp) / "gt.json"
        pe.write_text(json.dumps(ext), encoding="utf-8")
        pg.write_text(json.dumps(gt), encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = compare_extracted.compare_extracted(pe, pg)
        return code, buf.getvalue()


class TestReviewFixes(unittest.TestCase):
    def test_check_extracted_fails_on_empty_line_items(self) -> None:
        payload = _make_valid_payload()
        payload["records"][0]["line_items"] = []
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("line_items must be a non-empty list or null", out)

    def test_check_extracted_fails_on_unicode_digit_money(self) -> None:
        payload = _make_valid_payload()
        payload["records"][0]["tax"] = "\u0660.\u0660\u0660"
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("tax must match", out)

    def test_extractor_unicode_digit_money_is_missing(self) -> None:
        text = CLEAN_INVOICE.replace("Tax: 0.00", "Tax: \u0660.\u0660\u0660")
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["tax"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["tax"])

    def test_check_extracted_fails_on_whitespace_only_string(self) -> None:
        payload = _make_valid_payload()
        payload["records"][0]["vendor_name"] = "   "
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("vendor_name must be non-empty string or null", out)

    def test_check_extracted_fails_on_wrong_packet_or_ocr(self) -> None:
        payload = _make_valid_payload()
        payload["packet"] = "other"
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("packet must be", out)
        payload = _make_valid_payload()
        payload["ocr"] = "real"
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("ocr must be", out)

    def test_check_extracted_fails_on_wrong_record_count(self) -> None:
        payload = _make_valid_payload()
        payload["records"].pop()
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("expected 32 records, got 31", out)

    def test_check_extracted_null_line_item_field_needs_missing_entry(self) -> None:
        payload = _make_valid_payload()
        payload["records"][1]["line_items"][0]["amount"] = None
        code, out = _check_payload(payload)
        self.assertEqual(code, 1)
        self.assertIn("null field 'line_items[1].amount' has no matching entry", out)
        payload["records"][1]["missing"].append(
            {"field": "line_items[1].amount", "reason": "unreadable"}
        )
        code, out = _check_payload(payload)
        self.assertEqual(code, 0)

    def test_compare_extracted_counts_line_items_mismatch(self) -> None:
        gt_rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        ext_rec = json.loads(json.dumps(gt_rec))
        ext_rec["line_items"][0]["quantity"] = 9
        code, out = _compare({"records": [ext_rec]}, _make_gt_payload([gt_rec]))
        self.assertEqual(code, 0)
        self.assertIn("field line_items: match=0 mismatch=1 of 1", out)
        self.assertIn("mismatch_invoice_ids: INV-001", out)

    def test_compare_extracted_counts_absent_record_as_mismatch(self) -> None:
        gt_rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        code, out = _compare({"records": []}, _make_gt_payload([gt_rec]))
        self.assertEqual(code, 0)
        self.assertIn("records_all_fields_match=0 of 1", out)
        self.assertIn("mismatch_invoice_ids: INV-001", out)

    def test_compare_extracted_reports_extra_extracted_ids(self) -> None:
        gt_rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        extra = dict(gt_rec, invoice_id="INV-099")
        code, out = _compare({"records": [gt_rec, extra]}, _make_gt_payload([gt_rec]))
        self.assertEqual(code, 0)
        self.assertIn("extracted_ids_not_in_ground_truth: count=1 ids=INV-099", out)

    def test_compare_extracted_rejects_duplicate_ids(self) -> None:
        gt_rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        code, _ = _compare({"records": [gt_rec, gt_rec]}, _make_gt_payload([gt_rec]))
        self.assertEqual(code, 2)
        code, _ = _compare({"records": [gt_rec]}, _make_gt_payload([gt_rec, gt_rec]))
        self.assertEqual(code, 2)

    def test_compare_extracted_bool_is_not_int(self) -> None:
        gt_rec = extractor.extract(CLEAN_INVOICE, "INV-001")
        ext_rec = json.loads(json.dumps(gt_rec))
        ext_rec["line_items"][0]["line_no"] = True
        code, out = _compare({"records": [ext_rec]}, _make_gt_payload([gt_rec]))
        self.assertEqual(code, 0)
        self.assertIn("field line_items: match=0 mismatch=1 of 1", out)

    def test_extractor_without_any_invoice_id_records_missing(self) -> None:
        text = CLEAN_INVOICE.replace("Invoice ID: INV-001\n", "")
        rec = extractor.extract(text, None)
        self.assertIsNone(rec["invoice_id"])
        self.assertIn("invoice_id", [m["field"] for m in rec["missing"]])

    def test_run_pipeline_exits_nonzero_when_output_not_writable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "lab"
            inv_dir = lab / "corpus" / "invoices"
            inv_dir.mkdir(parents=True)
            (inv_dir / "INV-001.txt").write_text(CLEAN_INVOICE, encoding="utf-8")
            blocker = Path(tmp) / "blocker"
            blocker.write_text("not a directory", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                code = run_pipeline.run_pipeline(lab, blocker / "out.json")
            self.assertNotEqual(code, 0)

    def test_all_src_files_do_not_read_reference_files(self) -> None:
        # WP-4 (WP3-DEV-1 carried): scan all src files with an allow list.
        src_files = sorted(p for p in SRC_DIR.iterdir() if p.is_file() and p.suffix == ".py")
        self.assertTrue(src_files, f"no .py files found in {SRC_DIR}")
        ref_allow = {"validator.py", "run_validation.py", "run_wp4.py"}
        for path in src_files:
            source = path.read_text(encoding="utf-8")
            for word in ("ground-truth", "ground_truth"):
                self.assertNotIn(word, source, f"found {word} in {path.name}")
            if path.name not in ref_allow:
                for word in ("vendor-registry", "date-range"):
                    self.assertNotIn(word, source, f"found {word} in {path.name}")


class TestSecondReviewFixes(unittest.TestCase):
    def test_extractor_whitespace_fallback_id_is_missing(self) -> None:
        text = CLEAN_INVOICE.replace("Invoice ID: INV-001\n", "")
        rec = extractor.extract(text, "   ")
        self.assertIsNone(rec["invoice_id"])
        self.assertIn("invoice_id", [m["field"] for m in rec["missing"]])

    def test_extractor_unicode_digit_date_is_missing(self) -> None:
        text = CLEAN_INVOICE.replace("Invoice Date: 2026-01-05", "Invoice Date: \u0662\u0660\u0662\u0666-01-05")
        rec = extractor.extract(text, "INV-001")
        self.assertIsNone(rec["invoice_date"])
        self.assertEqual([m["field"] for m in rec["missing"]], ["invoice_date"])


if __name__ == "__main__":
    unittest.main()
