#!/usr/bin/env python3
"""Unit tests for Lab 03 other invoice layouts (L03-LAYOUTS)."""

import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
TESTS_DIR = LAB_ROOT / "tests"
LAYOUTS_DIR = LAB_ROOT / "fixtures" / "layouts"
LAYOUT_GT_PATH = LAYOUTS_DIR / "ground-truth.json"
MANIFEST_PATH = LAYOUTS_DIR / "manifest.json"
CORPUS_DIR = LAB_ROOT / "corpus" / "invoices"
OUTPUTS_DIR = LAB_ROOT / "outputs"
REGISTRY_PATH = LAB_ROOT / "corpus" / "vendor-registry.json"
DATE_RANGE_PATH = LAB_ROOT / "corpus" / "date-range.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import extractor  # noqa: E402
import fake_ocr  # noqa: E402
import layout_adapter  # noqa: E402
import router  # noqa: E402
import validator  # noqa: E402

RECORD_FIELDS = (
    "invoice_id", "vendor_id", "vendor_name", "invoice_date",
    "currency", "line_items", "subtotal", "tax", "total",
)
KNOWN_LAYOUTS = ("LAY-1", "LAY-2", "LAY-3", "LAY-4", "LAY-5", "LAY-6")
NETWORK_MODULES = frozenset({"socket", "urllib", "http", "requests"})


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _check_unknown_behavior(adapt_fn, unk_texts, registry, date_range) -> None:
    for fid, text in unk_texts:
        lid, rec = adapt_fn(text)
        if lid != "unknown":
            raise AssertionError(f"{fid}: expected 'unknown', got {lid!r}")
        reasons = [m.get("reason") for m in rec.get("missing", []) if isinstance(m, dict)]
        if "unknown layout" not in reasons:
            raise AssertionError(f"{fid}: missing 'unknown layout' in {reasons}")
        routed = router.route_record(rec, validator.validate_record(rec, registry, date_range))
        if routed["route"] != "human-review":
            raise AssertionError(f"{fid}: expected 'human-review', got {routed['route']!r}")


class TestLayoutsManifestAndFixtures(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(LAYOUT_GT_PATH.read_text(encoding="utf-8"))
        self.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_manifest_hashes_match(self) -> None:
        files = self.manifest["files"]
        self.assertIn("fixtures/layouts/ground-truth.json", files)
        for rel, expected in sorted(files.items()):
            path = LAB_ROOT / rel
            self.assertTrue(path.is_file(), f"missing file {rel}")
            self.assertEqual(_sha256(path), expected, f"hash mismatch for {rel}")
        disk_txt = {f"fixtures/layouts/{p.name}" for p in LAYOUTS_DIR.glob("*.txt")}
        manifest_txt = {
            rel for rel in files if rel.startswith("fixtures/layouts/") and rel.endswith(".txt")
        }
        self.assertEqual(disk_txt, manifest_txt)
        for entry in self.gt["fixtures"]:
            self.assertIn(entry["file"], files)

    def test_every_fixture_has_gt_entry_and_counts(self) -> None:
        txt_stems = sorted(p.stem for p in LAYOUTS_DIR.glob("*.txt"))
        gt_by_id = {e["fixture_id"]: e for e in self.gt["fixtures"]}
        self.assertEqual(txt_stems, sorted(gt_by_id))
        for layout in KNOWN_LAYOUTS:
            entries = [e for e in self.gt["fixtures"] if e["layout"] == layout]
            self.assertGreaterEqual(len(entries), 3, layout)
            self.assertLessEqual(len(entries), 4, layout)
            failures = [e for e in entries if e["labeled_failure"] is not None]
            self.assertEqual(len(failures), 1, layout)
        self.assertGreaterEqual(len([e for e in self.gt["fixtures"] if e["layout"] == "UNK"]), 2)


class TestLayoutAdapter(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(LAYOUT_GT_PATH.read_text(encoding="utf-8"))
        self.registry = validator.load_registry(REGISTRY_PATH)
        self.date_range = validator.load_date_range(DATE_RANGE_PATH)

    def _route(self, rec: dict) -> str:
        return router.route_record(rec, validator.validate_record(rec, self.registry, self.date_range))["route"]

    def test_detect_and_extract_all_fixtures(self) -> None:
        for entry in self.gt["fixtures"]:
            fid = entry["fixture_id"]
            lid, rec = layout_adapter.adapt(fake_ocr.fake_ocr(LAB_ROOT / entry["file"]))
            self.assertEqual(lid, "unknown" if entry["layout"] == "UNK" else entry["layout"], fid)
            self.assertEqual(self._route(rec), entry["expected_route"], fid)
            if entry["layout"] == "UNK":
                reasons = [m.get("reason") for m in rec.get("missing", []) if isinstance(m, dict)]
                self.assertIn("unknown layout", reasons, fid)
            else:
                for field in RECORD_FIELDS:
                    self.assertEqual(rec[field], entry["record"][field], f"{fid}.{field}")

    def test_lay4_duplicate_line_items_label(self) -> None:
        lines = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-4-INV-010.txt").split("\n")
        idx = lines.index("Line Items:")
        text = "\n".join(lines[: idx + 2] + ["Line Items:"] + lines[idx + 2 :])
        lid, rec = layout_adapter.adapt(text)
        self.assertEqual(lid, "LAY-4")
        self.assertIn({"field": "line_items", "reason": "duplicate label"}, rec["missing"])
        self.assertEqual(self._route(rec), "human-review")

    def test_non_string_input_never_raises(self) -> None:
        for bad in (None, 123, b"bytes", ["list"], {}):
            self.assertEqual(layout_adapter.detect_layout(bad), "unknown")
            lid, rec = layout_adapter.adapt(bad)
            self.assertEqual(lid, "unknown")
            reasons = [m.get("reason") for m in rec.get("missing", []) if isinstance(m, dict)]
            self.assertIn("unknown layout", reasons)

    def test_wp1_corpus_detected_as_wp1_and_matches_extractor(self) -> None:
        for idx in range(1, 33):
            path = CORPUS_DIR / f"INV-{idx:03d}.txt"
            text = fake_ocr.fake_ocr(path)
            lid, adapted = layout_adapter.adapt(text)
            self.assertEqual(lid, "WP-1", path.name)
            self.assertEqual(adapted, extractor.extract(text, None), path.name)

    def test_clean_money_and_malformed_comma(self) -> None:
        self.assertEqual(layout_adapter._clean_money("$0,112.00"), "112.00")
        self.assertEqual(layout_adapter._clean_money("$0,018.90"), "18.90")
        self.assertEqual(layout_adapter._clean_money("$1,234.56"), "1234.56")
        self.assertEqual(layout_adapter._clean_money("$12,345,678.90"), "12345678.90")
        self.assertEqual(layout_adapter._clean_money("$4,1.44"), "$4,1.44")
        self.assertEqual(layout_adapter._clean_money("$0,000,041.15"), "$0,000,041.15")
        self.assertEqual(layout_adapter._clean_money("0,000,041.15"), "0,000,041.15")

        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-5-INV-005.txt")
        for bad_tok in ("$4,1.44", "$0,000,041.15"):
            malformed = base.replace("$41.15", bad_tok, 1)
            lid, rec = layout_adapter.adapt(malformed)
            self.assertEqual(lid, "LAY-5", bad_tok)
            self.assertIsNone(rec["line_items"][0]["unit_price"], bad_tok)
            self.assertEqual(self._route(rec), "human-review", bad_tok)

    def test_lay6_conflicting_repeated_header(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-6-INV-006.txt")
        idx = base.rfind("Vendor: Fernvale Industrial Supply")
        self.assertGreater(idx, 0)
        tampered = base[:idx] + "Vendor: Other Corp" + base[idx + len("Vendor: Fernvale Industrial Supply"):]
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-6")
        self.assertIn({"field": "vendor_name", "reason": "conflicting repeated header"}, rec["missing"])
        self.assertEqual(self._route(rec), "human-review")

    def test_lay6_repeated_trailer_labels(self) -> None:
        base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-6-INV-006.txt")
        total_line = next(ln for ln in base.splitlines() if ln.startswith("Total:"))
        # Same value repeated: keep one line, no conflicting repeated label
        same_dup = base + total_line + "\n"
        lid_s, rec_s = layout_adapter.adapt(same_dup)
        self.assertEqual(lid_s, "LAY-6")
        self.assertNotIn({"field": "total", "reason": "conflicting repeated label"}, rec_s["missing"])
        self.assertEqual(rec_s["total"], total_line[len("Total:"):].strip())

        # Different value repeated: flag conflicting repeated label and route to human-review
        diff_cases = (
            ("Subtotal:", "subtotal", "Subtotal: 999.99\n"),
            ("Tax:", "tax", "Tax: 99.99\n"),
            ("Total:", "total", "Total: 999.99\n"),
        )
        for prefix, field, dup_line in diff_cases:
            self.assertTrue(any(ln.startswith(prefix) for ln in base.splitlines()), prefix)
            lid_d, rec_d = layout_adapter.adapt(base + dup_line)
            self.assertEqual(lid_d, "LAY-6", field)
            self.assertIn({"field": field, "reason": "conflicting repeated label"}, rec_d["missing"], field)
            self.assertEqual(self._route(rec_d), "human-review", field)

    def test_wp1_vendor_forged_items_and_dollar_in_description(self) -> None:
        inv1 = fake_ocr.fake_ocr(CORPUS_DIR / "INV-001.txt")
        orig_vendor = "Vendor: Alderbrook Paperworks Ltd."
        self.assertIn(orig_vendor, inv1)
        forged = inv1.replace(orig_vendor, orig_vendor + "  Items: forged", 1)
        lid, rec = layout_adapter.adapt(forged)
        self.assertEqual(lid, "WP-1")
        self.assertNotEqual(self._route(rec), "pass")

        dollar_desc = inv1.replace(" | ", " ($5.00) | ", 1)
        lid_d, _ = layout_adapter.adapt(dollar_desc)
        self.assertEqual(lid_d, "WP-1")

    def test_duplicate_labels_and_incomplete_skeleton(self) -> None:
        lay4_dup = (
            "INVOICE\nInvoice ID: INV-004  Vendor ID: V-004\n"
            "Vendor: Duskhollow Print & Bind  Vendor: Other\n"
            "Invoice Date: 2026-02-14  Currency: USD\nLine Items:\n"
            "1 | Binders | 2 | 16.45 | 32.90\nSubtotal: 32.90  Tax: 2.30  Total: 35.20\n"
        )
        lid4, rec4 = layout_adapter.adapt(lay4_dup)
        self.assertEqual(lid4, "LAY-4")
        self.assertIn({"field": "vendor_name", "reason": "duplicate label"}, rec4["missing"])
        self.assertEqual(self._route(rec4), "human-review")

        lay2_base = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-2-INV-002.txt")
        lay2_dup = lay2_base + "Supplier: Other Vendor\n"
        lid2, rec2 = layout_adapter.adapt(lay2_dup)
        self.assertEqual(lid2, "LAY-2")
        self.assertIn({"field": "vendor_name", "reason": "duplicate label"}, rec2["missing"])
        self.assertEqual(self._route(rec2), "human-review")

        # Duplicate Items: / Line Items: with empty value both times must be flagged
        for dup_items_label in ("Items:", "Line Items:"):
            tampered_items = lay2_base.replace("Items:\n", f"Items:\n{dup_items_label}\n", 1)
            self.assertNotEqual(tampered_items, lay2_base, dup_items_label)
            lid_i, rec_i = layout_adapter.adapt(tampered_items)
            self.assertEqual(lid_i, "LAY-2", dup_items_label)
            self.assertIn({"field": "line_items", "reason": "duplicate label"}, rec_i["missing"], dup_items_label)
            self.assertEqual(self._route(rec_i), "human-review", dup_items_label)

        # Repeated label with identical value in LAY-2 must also be flagged
        vendor_line = next(ln for ln in lay2_base.splitlines() if ln.startswith(("Vendor:", "Supplier:")))
        lid_eq, rec_eq = layout_adapter.adapt(lay2_base + vendor_line + "\n")
        self.assertEqual(lid_eq, "LAY-2")
        self.assertIn({"field": "vendor_name", "reason": "duplicate label"}, rec_eq["missing"])
        self.assertEqual(self._route(rec_eq), "human-review")

        incomplete = "Invoice No: X-1\nVendor: Foo\n"
        self.assertEqual(layout_adapter.detect_layout(incomplete), "unknown")
        lid_u, rec_u = layout_adapter.adapt(incomplete)
        self.assertEqual(lid_u, "unknown")
        self.assertIn("unknown layout", [m.get("reason") for m in rec_u["missing"]])

    def test_detect_layout_agrees_with_adapt(self) -> None:
        for entry in self.gt["fixtures"]:
            text = fake_ocr.fake_ocr(LAB_ROOT / entry["file"])
            adapt_lid, _ = layout_adapter.adapt(text)
            self.assertEqual(layout_adapter.detect_layout(text), adapt_lid, entry["fixture_id"])

        for idx in range(1, 33):
            path = CORPUS_DIR / f"INV-{idx:03d}.txt"
            text = fake_ocr.fake_ocr(path)
            adapt_lid, _ = layout_adapter.adapt(text)
            self.assertEqual(layout_adapter.detect_layout(text), adapt_lid, path.name)

        unk_path = sorted(LAYOUTS_DIR.glob("UNK-*.txt"))[0]
        unk_with_page = fake_ocr.fake_ocr(unk_path) + "\nPage 1 of 2\n"
        adapt_lid, rec = layout_adapter.adapt(unk_with_page)
        self.assertEqual(adapt_lid, "unknown")
        self.assertEqual(layout_adapter.detect_layout(unk_with_page), "unknown")
        self.assertEqual(self._route(rec), "human-review")


class TestRunnerCompareAndBoundaries(unittest.TestCase):
    def test_runner_and_compare_subprocesses_and_determinism(self) -> None:
        earlier = {
            p.name: _sha256(p)
            for p in OUTPUTS_DIR.iterdir()
            if p.is_file() and p.name != "layouts-result.json"
        }
        with tempfile.TemporaryDirectory() as tmp:
            out1, out2, cmp_out = Path(tmp) / "r1.json", Path(tmp) / "r2.json", Path(tmp) / "c.json"
            r1 = subprocess.run([sys.executable, str(TESTS_DIR / "run_layouts.py"), "--out", str(out1)], capture_output=True, text=True)
            r2 = subprocess.run([sys.executable, str(TESTS_DIR / "run_layouts.py"), "--out", str(out2)], capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertEqual(out1.read_bytes(), out2.read_bytes())
            c = subprocess.run(
                [sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(out1), "--out", str(cmp_out), "--strict-exit"],
                capture_output=True, text=True,
            )
            self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
            self.assertTrue(cmp_out.is_file())
        after = {
            p.name: _sha256(p)
            for p in OUTPUTS_DIR.iterdir()
            if p.is_file() and p.name != "layouts-result.json"
        }
        self.assertEqual(earlier, after)

    def test_no_ground_truth_or_network_imports_in_new_code(self) -> None:
        adapter_src = (SRC_DIR / "layout_adapter.py").read_text(encoding="utf-8")
        for forbidden in ("ground-truth", "ground_truth", "vendor-registry", "date-range"):
            self.assertNotIn(forbidden, adapter_src)
        for path in (SRC_DIR / "layout_adapter.py", TESTS_DIR / "run_layouts.py", TESTS_DIR / "compare_layouts.py", TESTS_DIR / "test_layouts.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], NETWORK_MODULES, path.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], NETWORK_MODULES, path.name)

    def test_can_fail_manifest_and_strict_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_layouts = Path(tmp) / "fixtures" / "layouts"
            shutil.copytree(LAYOUTS_DIR, tmp_layouts)
            res_path = Path(tmp) / "result.json"
            gt_path, mf_path = tmp_layouts / "ground-truth.json", tmp_layouts / "manifest.json"
            subprocess.run([sys.executable, str(TESTS_DIR / "run_layouts.py"), "--fixtures-dir", str(tmp_layouts), "--out", str(res_path)], check=True)

            # (a) Tamper one byte -> manifest error
            f_path = tmp_layouts / "LAY-1-INV-001.txt"
            orig = f_path.read_bytes()
            f_path.write_bytes(orig.replace(b"USD", b"CAD", 1))
            rc_a = subprocess.run([sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(res_path), "--layout-ground-truth", str(gt_path), "--manifest", str(mf_path)], capture_output=True, text=True)
            self.assertEqual(rc_a.returncode, 1)
            self.assertIn("MANIFEST ERROR", rc_a.stdout)
            f_path.write_bytes(orig)

            # (b) Unlisted .txt file -> manifest error
            extra_txt = tmp_layouts / "EXTRA-UNLISTED.txt"
            extra_txt.write_text("unlisted\n", encoding="utf-8")
            rc_u = subprocess.run([sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(res_path), "--layout-ground-truth", str(gt_path), "--manifest", str(mf_path)], capture_output=True, text=True)
            self.assertEqual(rc_u.returncode, 1)
            self.assertIn("unlisted fixture file", rc_u.stdout)
            extra_txt.unlink()

            # (c) Duplicate fixture_id in result -> mismatch with --strict-exit
            res_data = json.loads(res_path.read_text(encoding="utf-8"))
            dup_res_path = Path(tmp) / "dup_result.json"
            dup_data = dict(res_data)
            dup_data["fixtures"] = list(res_data["fixtures"]) + [res_data["fixtures"][0]]
            dup_res_path.write_text(json.dumps(dup_data, indent=2) + "\n", encoding="utf-8")
            rc_dup = subprocess.run(
                [sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(dup_res_path), "--layout-ground-truth", str(gt_path), "--manifest", str(mf_path), "--strict-exit"],
                capture_output=True, text=True,
            )
            self.assertEqual(rc_dup.returncode, 1)
            self.assertIn("MISMATCH", rc_dup.stdout)
            self.assertIn("duplicate", rc_dup.stdout)

            # (d) Unmodified full GT passes --strict-exit; one changed value fails
            ok = subprocess.run([sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(res_path), "--layout-ground-truth", str(gt_path), "--manifest", str(mf_path), "--strict-exit"], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            gt = json.loads(gt_path.read_text(encoding="utf-8"))
            mf = json.loads(mf_path.read_text(encoding="utf-8"))
            gt["fixtures"][0]["record"]["total"] = "999.99"
            gt_path.write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")
            mf["files"]["fixtures/layouts/ground-truth.json"] = _sha256(gt_path)
            mf_path.write_text(json.dumps(mf, indent=2) + "\n", encoding="utf-8")
            bad = subprocess.run([sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(res_path), "--layout-ground-truth", str(gt_path), "--manifest", str(mf_path), "--strict-exit"], capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1)
            self.assertIn("MISMATCH", bad.stdout)

    def test_can_fail_unknown_treated_as_known(self) -> None:
        registry = validator.load_registry(REGISTRY_PATH)
        date_range = validator.load_date_range(DATE_RANGE_PATH)
        unk_texts = [(p.stem, fake_ocr.fake_ocr(p)) for p in sorted(LAYOUTS_DIR.glob("UNK-*.txt"))]
        _check_unknown_behavior(layout_adapter.adapt, unk_texts, registry, date_range)
        with self.assertRaises(AssertionError):
            _check_unknown_behavior(lambda t: ("LAY-1", extractor.extract(t, None)), unk_texts, registry, date_range)


if __name__ == "__main__":
    unittest.main()
