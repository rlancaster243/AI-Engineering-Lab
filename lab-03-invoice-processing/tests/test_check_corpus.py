#!/usr/bin/env python3
"""Unit tests for check_corpus.py using temporary copies of the lab folder."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LAB_ROOT = Path(__file__).resolve().parent.parent
CHECK_SCRIPT = LAB_ROOT / "tests" / "check_corpus.py"


class TestCheckCorpus(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.copy_root = Path(self._tmp.name) / "lab-03-invoice-processing"
        shutil.copytree(LAB_ROOT, self.copy_root)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def run_check(self) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(CHECK_SCRIPT), "--root", str(self.copy_root)],
            capture_output=True,
            text=True,
            check=False,
        )

    def _load_gt(self) -> dict:
        gt_path = self.copy_root / "tests" / "ground-truth.json"
        return json.loads(gt_path.read_text(encoding="utf-8"))

    def _save_gt(self, data: dict) -> None:
        gt_path = self.copy_root / "tests" / "ground-truth.json"
        gt_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    def test_clean_copy_exits_zero(self) -> None:
        res = self.run_check()
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("problems=0", res.stdout)

    def test_changed_total_in_ground_truth_fails(self) -> None:
        gt = self._load_gt()
        gt["invoices"][0]["total"] = "999.99"
        self._save_gt(gt)
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("INV-001", res.stdout)

    def test_changed_invoice_text_total_fails(self) -> None:
        inv_path = self.copy_root / "corpus" / "invoices" / "INV-001.txt"
        lines = inv_path.read_text(encoding="utf-8").splitlines()
        lines[-1] = "Total: 999.99"
        inv_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("INV-001", res.stdout)

    def test_changed_golden_subset_fails(self) -> None:
        golden_path = self.copy_root / "tests" / "golden-subset.json"
        data = json.loads(golden_path.read_text(encoding="utf-8"))
        data["locked"] = False
        golden_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("golden_subset", res.stdout)

    def test_removed_invoice_file_fails(self) -> None:
        inv_path = self.copy_root / "corpus" / "invoices" / "INV-002.txt"
        inv_path.unlink()
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("INV-002", res.stdout)

    def test_schema_error_money_as_number_fails(self) -> None:
        gt = self._load_gt()
        gt["invoices"][0]["subtotal"] = 123.45
        self._save_gt(gt)
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("schema", res.stdout)

    def test_missing_failure_type_fails(self) -> None:
        gt = self._load_gt()
        for rec in gt["invoices"]:
            if rec["expected_failures"] == ["tax_mismatch"]:
                rec["expected_failures"] = ["wrong_total"]
        self._save_gt(gt)
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("coverage", res.stdout)

    def test_golden_subset_hash_file_changed_fails(self) -> None:
        sha_path = self.copy_root / "tests" / "golden-subset.sha256"
        sha_path.write_text("0" * 64 + "  golden-subset.json\n", encoding="utf-8")
        res = self.run_check()
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("golden_subset", res.stdout)

    def _rewrite_invoice(self, inv_id: str, old: str, new: str) -> None:
        """Change one text line and keep the ground-truth record and file_sha256 consistent,
        so only the validation rule itself can catch the change."""
        import hashlib
        gt = self._load_gt()
        rec = [r for r in gt["invoices"] if r["invoice_id"] == inv_id][0]
        path = self.copy_root / rec["file"]
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1)
        path.write_text(text.replace(old, new), encoding="utf-8")
        rec["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        key, _, value = new.partition(": ")
        field = {"Invoice Date": "invoice_date", "Vendor ID": "vendor_id", "Vendor": "vendor_name",
                 "Tax": "tax", "Total": "total", "Subtotal": "subtotal"}[key]
        rec[field] = value
        self._save_gt(gt)

    def _expect_rule(self, inv_id: str, rule: str) -> None:
        res = self.run_check()
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn(f"FAIL {inv_id} validation_mismatch", res.stdout)
        self.assertIn(rule, res.stdout)

    def test_date_out_of_range_rule_fails(self) -> None:
        gt = self._load_gt()
        old = [r for r in gt["invoices"] if r["invoice_id"] == "INV-001"][0]["invoice_date"]
        self._rewrite_invoice("INV-001", f"Invoice Date: {old}", "Invoice Date: 2025-06-01")
        self._expect_rule("INV-001", "date_out_of_range")

    def test_unknown_vendor_rule_fails(self) -> None:
        self._rewrite_invoice("INV-002", "Vendor ID: V-002", "Vendor ID: V-777")
        self._expect_rule("INV-002", "unknown_vendor")

    def test_tax_mismatch_rule_fails(self) -> None:
        gt = self._load_gt()
        rec = [r for r in gt["invoices"] if r["invoice_id"] == "INV-004"][0]
        from decimal import Decimal
        new_tax = str(Decimal(rec["tax"]) + Decimal("1.00"))
        new_total = str(Decimal(rec["total"]) + Decimal("1.00"))
        self._rewrite_invoice("INV-004", f"Tax: {rec['tax']}", f"Tax: {new_tax}")
        self._rewrite_invoice("INV-004", f"Total: {rec['total']}", f"Total: {new_total}")
        self._expect_rule("INV-004", "tax_mismatch")

    def test_subtotal_arithmetic_fails(self) -> None:
        gt = self._load_gt()
        rec = [r for r in gt["invoices"] if r["invoice_id"] == "INV-005"][0]
        from decimal import Decimal
        new_sub = str(Decimal(rec["subtotal"]) + Decimal("1.00"))
        self._rewrite_invoice("INV-005", f"Subtotal: {rec['subtotal']}", f"Subtotal: {new_sub}")
        res = self.run_check()
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn("FAIL INV-005 arithmetic", res.stdout)

    def test_empty_golden_subset_fails(self) -> None:
        import hashlib
        gp = self.copy_root / "tests" / "golden-subset.json"
        gp.write_text(json.dumps({"schema_version": "1", "locked": True, "invoice_ids": []}, indent=2) + "\n",
                      encoding="utf-8")
        h = hashlib.sha256(gp.read_bytes()).hexdigest()
        (self.copy_root / "tests" / "golden-subset.sha256").write_text(h + "  golden-subset.json\n", encoding="utf-8")
        gt = self._load_gt()
        gt["golden_subset"]["sha256"] = h
        self._save_gt(gt)
        res = self.run_check()
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn("non-empty", res.stdout)

    def _assert_clean_fail(self, res) -> None:
        self.assertNotEqual(res.returncode, 0)
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("FAIL", res.stdout)

    def test_malformed_corpus_dir_type_fails_cleanly(self) -> None:
        gt = self._load_gt()
        gt["corpus_dir"] = 123
        self._save_gt(gt)
        self._assert_clean_fail(self.run_check())

    def test_golden_subset_non_object_fails_cleanly(self) -> None:
        (self.copy_root / "tests" / "golden-subset.json").write_text("[]\n", encoding="utf-8")
        self._assert_clean_fail(self.run_check())

    def test_invalid_utf8_invoice_fails_cleanly(self) -> None:
        (self.copy_root / "corpus" / "invoices" / "INV-001.txt").write_bytes(b"\xff\xfe")
        self._assert_clean_fail(self.run_check())

    def test_unhashable_failure_types_fails_cleanly(self) -> None:
        gt = self._load_gt()
        gt["failure_types"] = [{"a": 1}]
        self._save_gt(gt)
        self._assert_clean_fail(self.run_check())

    def test_path_escape_fails(self) -> None:
        gt = self._load_gt()
        gt["invoices"][0]["file"] = "../outside.txt"
        self._save_gt(gt)
        res = self.run_check()
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn("inside corpus_dir", res.stdout)

    def test_non_canonical_quantity_in_text_fails(self) -> None:
        import hashlib
        gt = self._load_gt()
        rec = gt["invoices"][0]
        path = self.copy_root / rec["file"]
        lines = path.read_text(encoding="utf-8").splitlines()
        parts = lines[7].split(" | ")
        parts[2] = "0" + parts[2]
        lines[7] = " | ".join(parts)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        rec["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        self._save_gt(gt)
        res = self.run_check()
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn("canonical", res.stdout)

    def test_early_schema_failures_print_fail_lines(self) -> None:
        gt_path = self.copy_root / "tests" / "ground-truth.json"
        gt_path.write_text("[]\n", encoding="utf-8")
        res = self.run_check()
        self.assertEqual(res.returncode, 1)
        self.assertIn("FAIL - schema ground-truth root must be an object", res.stdout)
        gt = {"schema_version": "1"}
        gt_path.write_text(json.dumps(gt) + "\n", encoding="utf-8")
        res = self.run_check()
        self.assertEqual(res.returncode, 1)
        self.assertIn("missing top-level keys", res.stdout)


if __name__ == "__main__":
    unittest.main()
