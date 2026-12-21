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
    "invoice_id",
    "vendor_id",
    "vendor_name",
    "invoice_date",
    "currency",
    "line_items",
    "subtotal",
    "tax",
    "total",
)
KNOWN_LAYOUTS = ("LAY-1", "LAY-2", "LAY-3", "LAY-4", "LAY-5", "LAY-6")
NETWORK_MODULES = frozenset({"socket", "urllib", "http", "requests"})


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _check_unknown_behavior(adapt_fn, unk_texts: list[tuple[str, str]], registry, date_range) -> None:
    for fid, text in unk_texts:
        lid, rec = adapt_fn(text)
        if lid != "unknown":
            raise AssertionError(f"{fid}: expected layout 'unknown', got {lid!r}")
        reasons = [m.get("reason") for m in rec.get("missing", []) if isinstance(m, dict)]
        if "unknown layout" not in reasons:
            raise AssertionError(f"{fid}: missing reason 'unknown layout' not found in {reasons}")
        findings = validator.validate_record(rec, registry, date_range)
        routed = router.route_record(rec, findings)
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

    def test_every_fixture_has_gt_entry_and_counts(self) -> None:
        txt_stems = sorted(p.stem for p in LAYOUTS_DIR.glob("*.txt"))
        gt_by_id = {e["fixture_id"]: e for e in self.gt["fixtures"]}
        self.assertEqual(txt_stems, sorted(gt_by_id))

        for layout in KNOWN_LAYOUTS:
            entries = [e for e in self.gt["fixtures"] if e["layout"] == layout]
            self.assertGreaterEqual(len(entries), 3, layout)
            self.assertLessEqual(len(entries), 4, layout)
            failures = [e for e in entries if e["labeled_failure"] is not None]
            self.assertEqual(len(failures), 1, f"{layout} should have exactly 1 labeled failure")

        unk_entries = [e for e in self.gt["fixtures"] if e["layout"] == "UNK"]
        self.assertGreaterEqual(len(unk_entries), 2)
        lay5_texts = [(LAYOUTS_DIR / f"{e['fixture_id']}.txt").read_text(encoding="utf-8") for e in self.gt["fixtures"] if e["layout"] == "LAY-5"]
        self.assertTrue(any("$0," in t for t in lay5_texts), "expected a LAY-5 fixture with leading-zero comma")


class TestLayoutAdapter(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(LAYOUT_GT_PATH.read_text(encoding="utf-8"))
        self.registry = validator.load_registry(REGISTRY_PATH)
        self.date_range = validator.load_date_range(DATE_RANGE_PATH)

    def test_detect_and_extract_all_fixtures(self) -> None:
        for entry in self.gt["fixtures"]:
            fid = entry["fixture_id"]
            text = fake_ocr.fake_ocr(LAB_ROOT / entry["file"])
            lid, rec = layout_adapter.adapt(text)
            expected_lid = "unknown" if entry["layout"] == "UNK" else entry["layout"]
            self.assertEqual(lid, expected_lid, fid)
            findings = validator.validate_record(rec, self.registry, self.date_range)
            routed = router.route_record(rec, findings)
            self.assertEqual(routed["route"], entry["expected_route"], fid)
            if entry["layout"] == "UNK":
                reasons = [m.get("reason") for m in rec.get("missing", []) if isinstance(m, dict)]
                self.assertIn("unknown layout", reasons, fid)
            else:
                for field in RECORD_FIELDS:
                    self.assertEqual(rec[field], entry["record"][field], f"{fid}.{field}")

    def test_non_string_input_never_raises(self) -> None:
        for bad in (None, 123, b"bytes", ["list"], {}):
            lid, rec = layout_adapter.adapt(bad)
            self.assertEqual(lid, "unknown")
            reasons = [m.get("reason") for m in rec.get("missing", []) if isinstance(m, dict)]
            self.assertIn("unknown layout", reasons)

    def test_wp1_corpus_detected_as_wp1_and_matches_extractor(self) -> None:
        for idx in range(1, 33):
            path = CORPUS_DIR / f"INV-{idx:03d}.txt"
            text = fake_ocr.fake_ocr(path)
            lid, adapted = layout_adapter.adapt(text)
            baseline = extractor.extract(text, None)
            self.assertEqual(lid, "WP-1", path.name)
            self.assertEqual(adapted, baseline, path.name)


class TestRunnerCompareAndBoundaries(unittest.TestCase):
    def test_runner_and_compare_subprocesses_and_determinism(self) -> None:
        earlier = {
            p.name: _sha256(p)
            for p in OUTPUTS_DIR.iterdir()
            if p.is_file() and p.name != "layouts-result.json"
        }
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "run1.json"
            out2 = Path(tmp) / "run2.json"
            cmp_out = Path(tmp) / "cmp.json"
            r1 = subprocess.run(
                [sys.executable, str(TESTS_DIR / "run_layouts.py"), "--out", str(out1)],
                capture_output=True, text=True, check=False,
            )
            r2 = subprocess.run(
                [sys.executable, str(TESTS_DIR / "run_layouts.py"), "--out", str(out2)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertEqual(out1.read_bytes(), out2.read_bytes())

            c = subprocess.run(
                [sys.executable, str(TESTS_DIR / "compare_layouts.py"), "--result", str(out1), "--out", str(cmp_out)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(c.returncode, 0, c.stderr)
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

        for path in (
            SRC_DIR / "layout_adapter.py",
            TESTS_DIR / "run_layouts.py",
            TESTS_DIR / "compare_layouts.py",
            TESTS_DIR / "test_layouts.py",
        ):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], NETWORK_MODULES, path.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module.split(".")[0], NETWORK_MODULES, path.name)

    def test_can_fail_manifest_and_strict_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            tmp_layouts = tmp_root / "fixtures" / "layouts"
            shutil.copytree(LAYOUTS_DIR, tmp_layouts)
            res_path = tmp_root / "result.json"
            subprocess.run(
                [sys.executable, str(TESTS_DIR / "run_layouts.py"), "--fixtures-dir", str(tmp_layouts), "--out", str(res_path)],
                check=True,
            )

            # (a) Tamper one byte in a fixture -> manifest check fails
            f_path = tmp_layouts / "LAY-1-INV-001.txt"
            orig = f_path.read_bytes()
            f_path.write_bytes(orig.replace(b"USD", b"CAD", 1))
            rc_a = subprocess.run(
                [
                    sys.executable, str(TESTS_DIR / "compare_layouts.py"),
                    "--result", str(res_path),
                    "--layout-ground-truth", str(tmp_layouts / "ground-truth.json"),
                    "--manifest", str(tmp_layouts / "manifest.json"),
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(rc_a.returncode, 1)
            self.assertIn("MANIFEST ERROR", rc_a.stdout)
            f_path.write_bytes(orig)

            # (b) Change expected value in a temp copy of GT + update manifest -> strict compare fails
            gt_path = tmp_layouts / "ground-truth.json"
            gt = json.loads(gt_path.read_text(encoding="utf-8"))
            gt["fixtures"] = [e for e in gt["fixtures"] if e["layout"] != "UNK"]
            gt_path.write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")
            mf_path = tmp_layouts / "manifest.json"
            mf = json.loads(mf_path.read_text(encoding="utf-8"))
            mf["files"]["fixtures/layouts/ground-truth.json"] = _sha256(gt_path)
            mf_path.write_text(json.dumps(mf, indent=2) + "\n", encoding="utf-8")

            ok = subprocess.run(
                [
                    sys.executable, str(TESTS_DIR / "compare_layouts.py"),
                    "--result", str(res_path),
                    "--layout-ground-truth", str(gt_path),
                    "--manifest", str(mf_path),
                    "--strict-exit",
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)

            gt["fixtures"][0]["record"]["total"] = "999.99"
            gt_path.write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")
            mf["files"]["fixtures/layouts/ground-truth.json"] = _sha256(gt_path)
            mf_path.write_text(json.dumps(mf, indent=2) + "\n", encoding="utf-8")
            bad = subprocess.run(
                [
                    sys.executable, str(TESTS_DIR / "compare_layouts.py"),
                    "--result", str(res_path),
                    "--layout-ground-truth", str(gt_path),
                    "--manifest", str(mf_path),
                    "--strict-exit",
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(bad.returncode, 1)
            self.assertIn("MISMATCH", bad.stdout)

    def test_can_fail_unknown_treated_as_known(self) -> None:
        registry = validator.load_registry(REGISTRY_PATH)
        date_range = validator.load_date_range(DATE_RANGE_PATH)
        unk_texts = [
            (p.stem, fake_ocr.fake_ocr(p))
            for p in sorted(LAYOUTS_DIR.glob("UNK-*.txt"))
        ]
        _check_unknown_behavior(layout_adapter.adapt, unk_texts, registry, date_range)

        def buggy_adapt(text):
            return ("LAY-1", extractor.extract(text, None))

        with self.assertRaises(AssertionError):
            _check_unknown_behavior(buggy_adapt, unk_texts, registry, date_range)


if __name__ == "__main__":
    unittest.main()
