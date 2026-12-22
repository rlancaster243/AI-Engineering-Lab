#!/usr/bin/env python3
"""Unit tests for Lab 03 L03-MINORS-CLEANUP."""

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
TESTS_DIR = LAB_ROOT / "tests"
LAYOUTS_DIR = LAB_ROOT / "fixtures" / "layouts"
CORPUS_DIR = LAB_ROOT / "corpus" / "invoices"
LAYOUTS_RESULT_PATH = LAB_ROOT / "outputs" / "layouts-result.json"
EXTRACTED_PATH = LAB_ROOT / "outputs" / "extracted.json"
REGISTRY_PATH = LAB_ROOT / "corpus" / "vendor-registry.json"
DATE_RANGE_PATH = LAB_ROOT / "corpus" / "date-range.json"

for _p in (str(SRC_DIR), str(TESTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import compare_lay7_images  # noqa: E402
import extractor  # noqa: E402
import fake_ocr  # noqa: E402
import gemini_client  # noqa: E402
import layout_adapter  # noqa: E402
import render_lay7_images  # noqa: E402
import router  # noqa: E402
import run_scope_b_ocr  # noqa: E402
import validator  # noqa: E402

LAY3_NOTES = (
    "Thank you for your business",
    "Approved by: J. Doe",
    "Notes: paid",
    "PO 12345",
    "Bank: 1234 5678",
    "Ref  1  2  3  4",
    "Discount   0.00",
    "---",
    "=====",
)


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _copy_minimal_lab(dst: Path) -> None:
    shutil.copytree(LAB_ROOT / "corpus", dst / "corpus")
    (dst / "fixtures").mkdir(parents=True, exist_ok=True)
    shutil.copy2(LAB_ROOT / "fixtures" / "manifest.json", dst / "fixtures" / "manifest.json")
    shutil.copy2(
        LAB_ROOT / "fixtures" / "lay7-manifest.json",
        dst / "fixtures" / "lay7-manifest.json",
    )
    (dst / "tests").mkdir(parents=True, exist_ok=True)
    shutil.copy2(LAB_ROOT / "tests" / "ground-truth.json", dst / "tests" / "ground-truth.json")


def _insert_after(text: str, prefix: str, new_lines: list[str]) -> str:
    lines = text.splitlines()
    idx = max(i for i, ln in enumerate(lines) if ln.strip().startswith(prefix))
    return "\n".join(lines[: idx + 1] + new_lines + lines[idx + 1 :]) + "\n"


def _insert_before(text: str, prefix: str, new_lines: list[str]) -> str:
    lines = text.splitlines()
    idx = next(i for i, ln in enumerate(lines) if ln.strip().startswith(prefix))
    return "\n".join(lines[:idx] + new_lines + lines[idx:]) + "\n"


def _build_intact_lay7_run(lab_dir: Path, run_dir: Path, ledger_path: Path) -> None:
    manifest = json.loads((lab_dir / "fixtures" / "lay7-manifest.json").read_text(encoding="utf-8"))
    ocr_dir = run_dir / "ocr"
    ocr_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for entry in manifest["images"]:
        img_id = entry["image_id"]
        inv_id = entry["invoice_id"]
        text = (lab_dir / "corpus" / "invoices" / f"{inv_id}.txt").read_text(encoding="utf-8")
        encoded = text.encode("utf-8")
        ocr_path = ocr_dir / f"{img_id}.txt"
        ocr_path.write_bytes(encoded)
        rec = extractor.extract(text, img_id)
        registry = validator.load_registry(lab_dir / "corpus" / "vendor-registry.json")
        date_range = validator.load_date_range(lab_dir / "corpus" / "date-range.json")
        findings = validator.validate_record(rec, registry, date_range)
        routed = router.route_record(rec, findings)
        items.append(
            {
                "image_id": img_id,
                "invoice_id": inv_id,
                "variant": entry["variant"],
                "image_file": entry["image_file"],
                "image_sha256": entry["image_sha256"],
                "ocr_text_file": str(ocr_path),
                "ocr_text_sha256": _sha256_bytes(encoded),
                "ocr_status": "ok",
                "extracted": rec,
                "validation": findings,
                "route": routed,
                "client_result": {},
            }
        )
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    ledger_path.write_text("", encoding="utf-8")
    payload = {
        "image_set": "lay7",
        "model": gemini_client.MODEL,
        "seed": manifest["seed"],
        "manifest_sha256": _sha256_bytes(
            (lab_dir / "fixtures" / "lay7-manifest.json").read_bytes()
        ),
        "ledger_path": str(ledger_path),
        "stopped": None,
        "summary": {},
        "items": items,
    }
    (run_dir / "lay7-result.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )


def _mock_transport(url, body_bytes, headers):
    raise AssertionError("transport should not be called")


class TestMinorsCleanup(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = validator.load_registry(REGISTRY_PATH)
        self.date_range = validator.load_date_range(DATE_RANGE_PATH)

    def _route(self, rec: dict) -> str:
        findings = validator.validate_record(rec, self.registry, self.date_range)
        return router.route_record(rec, findings)["route"]

    # F1-A
    def test_f1a_duplicate_json_key_in_ledger_rejected(self) -> None:
        bad_lines = [
            '{"estimated_usd": 0.01, "estimated_usd": 999.0, "ok": true}\n',
            '{"ok": true, "ok": false, "estimated_usd": 0.01}\n',
            '{"ok": true, "estimated_usd": 0.01, "meta": {"a": 1, "a": 2}}\n',
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for idx, line in enumerate(bad_lines):
                ledger = tmp_path / f"bad-{idx}.jsonl"
                ledger.write_text(line, encoding="utf-8")
                calls = []

                def spy_transport(url, body_bytes, headers, _calls=calls):
                    _calls.append((url, body_bytes, headers))
                    raise AssertionError("transport should not be called")

                client = gemini_client.GeminiClient(
                    ledger_path=ledger, cap_usd=1.0, transport=spy_transport
                )
                with self.assertRaises(gemini_client.LedgerCorruptedError):
                    client.spent()
                with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}):
                    res = client.generate("hello", invoice_id="INV-001")
                self.assertFalse(res["ok"])
                self.assertTrue(res["ledger_damaged"])
                self.assertEqual(len(calls), 0)

            good = tmp_path / "valid.jsonl"
            good.write_text(
                '{"ok": true, "estimated_usd": 0.01}\n'
                '{"ok": true, "estimated_usd": 0.025, "meta": {"a": 1, "b": 2}}\n',
                encoding="utf-8",
            )
            good_client = gemini_client.GeminiClient(
                ledger_path=good, cap_usd=1.0, transport=_mock_transport
            )
            self.assertAlmostEqual(good_client.spent(), 0.035)

    # CB-1
    def test_cb1_non_jsonl_file_not_appended_control_damaged_jsonl_appended(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            refuse_cases = [
                ("notes.txt", b"not a ledger file\nsecond line\n"),
                ("blob.png", b"\x89PNG\r\n\x1a\n\x00\x00\xff"),
                ("x.jsonl", b"\xff\xfe\x00invalid-utf8"),
                ("y.jsonl", b"plain text inside jsonl suffix\n"),
                ("z.jsonl", b"[1, 2, 3]\n"),
            ]
            for name, raw in refuse_cases:
                target = tmp_path / name
                target.write_bytes(raw)
                calls = []

                def spy_transport(url, body_bytes, headers, _calls=calls):
                    _calls.append((url, body_bytes, headers))
                    raise AssertionError("transport should not be called")

                with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}):
                    client = gemini_client.GeminiClient(
                        ledger_path=target, cap_usd=1.0, transport=spy_transport
                    )
                    res = client.generate("hello", invoice_id="INV-001")
                self.assertFalse(res["ok"], name)
                self.assertTrue(res["ledger_damaged"], name)
                self.assertEqual(len(calls), 0, name)
                self.assertEqual(target.read_bytes(), raw, name)

            append_cases = [
                ("damaged.jsonl", '{"ok": true, "estimated_usd": 0.01}\n{bad json\n'),
                ("damaged.log", '{"ok": true, "estimated_usd": 0.01}\n{bad json\n'),
                ("malformed.jsonl", "{bad json\n"),
                ("truncated.jsonl", '{"ok": true, "estimated_usd": 0.'),
            ]
            for name, content in append_cases:
                target = tmp_path / name
                target.write_text(content, encoding="utf-8")
                before_lines = target.read_text(encoding="utf-8").splitlines()
                calls = []

                def spy_transport(url, body_bytes, headers, _calls=calls):
                    _calls.append((url, body_bytes, headers))
                    raise AssertionError("transport should not be called")

                with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}):
                    client = gemini_client.GeminiClient(
                        ledger_path=target, cap_usd=1.0, transport=spy_transport
                    )
                    res = client.generate("hello", invoice_id="INV-001")
                self.assertFalse(res["ok"], name)
                self.assertTrue(res["ledger_damaged"], name)
                self.assertEqual(len(calls), 0, name)
                after_lines = target.read_text(encoding="utf-8").splitlines()
                self.assertEqual(len(after_lines), len(before_lines) + 1, name)
                self.assertEqual(json.loads(after_lines[-1])["event"], "ledger_damaged", name)

    # R-A
    def test_ra_lay7_refuses_fixture_dirs_and_allows_controls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab_dir = Path(tmp) / "lab"
            _copy_minimal_lab(lab_dir)
            outside_dir = Path(tmp) / "outside"
            calls = []

            def spy_transport(*args, **kwargs):
                calls.append(1)
                raise AssertionError("must not call transport")

            forbidden = [
                lab_dir / "fixtures" / "images",
                lab_dir / "fixtures" / "images" / "lay7",
                lab_dir / "fixtures" / "images" / "scope-b",
                lab_dir / "fixtures" / "images" / "lay7" / "sub",
            ]
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}):
                for bad_dir in forbidden:
                    rc = run_scope_b_ocr.run(
                        lab_root=lab_dir,
                        out_dir=bad_dir,
                        ledger=outside_dir / "ledger.jsonl",
                        transport=spy_transport,
                        image_set="lay7",
                    )
                    self.assertEqual(rc, 2, str(bad_dir))
                    self.assertEqual(len(calls), 0)
                    self.assertFalse((bad_dir / "lay7-result.json").exists())

            # Controls: allowed LAY-7 out dirs pass guard and run without R-A refusal
            for allowed_name in ("lay7-run", "lay7-safe", "lay7-extra"):
                allowed_dir = lab_dir / "fixtures" / "images" / allowed_name
                self.assertIsNone(
                    run_scope_b_ocr._validate_lay7_out_dir(allowed_dir, lab_dir),
                    allowed_name,
                )
                err_buf = io.StringIO()
                with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}):
                    with mock.patch.object(
                        run_scope_b_ocr, "_run_lay7", return_value=0
                    ) as mock_run_lay7:
                        with contextlib.redirect_stderr(err_buf):
                            rc_ok = run_scope_b_ocr.run(
                                lab_root=lab_dir,
                                out_dir=allowed_dir,
                                ledger=outside_dir / f"{allowed_name}-ledger.jsonl",
                                transport=spy_transport,
                                image_set="lay7",
                            )
                self.assertEqual(rc_ok, 0, allowed_name)
                mock_run_lay7.assert_called_once()
                self.assertNotIn("refusing --out-dir", err_buf.getvalue(), allowed_name)

            self.assertIsNone(
                run_scope_b_ocr._validate_lay7_out_dir(
                    lab_dir / "fixtures" / "images" / "lay7-test", lab_dir
                )
            )
            self.assertIsNone(run_scope_b_ocr._validate_lay7_out_dir(outside_dir, lab_dir))
            # Clean mode still runs past R-A validation (reaches patched manifest loader)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-key"}):
                with mock.patch.object(
                    run_scope_b_ocr, "_load_manifest", return_value=(None, "stop-here")
                ) as mock_load_manifest:
                    rc_clean = run_scope_b_ocr.run(
                        lab_root=lab_dir,
                        out_dir=lab_dir / "fixtures" / "images" / "scope-b",
                        ledger=outside_dir / "clean-ledger.jsonl",
                        transport=spy_transport,
                        image_set="clean",
                    )
            self.assertEqual(rc_clean, 2)
            mock_load_manifest.assert_called_once()
            self.assertEqual(len(calls), 0)

    # G-A
    def test_ga_symlink_refused_and_full_manifest_schema_checked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab_dir = Path(tmp) / "lab"
            _copy_minimal_lab(lab_dir)
            target_dir = Path(tmp) / "target"
            target_dir.mkdir()
            lay7_dir = lab_dir / "fixtures" / "images" / "lay7"
            lay7_dir.parent.mkdir(parents=True, exist_ok=True)
            lay7_dir.symlink_to(target_dir)

            self.assertNotEqual(render_lay7_images.write_lay7_fixtures(lab_dir), 0)
            self.assertEqual(list(target_dir.iterdir()), [])
            self.assertNotEqual(render_lay7_images.check_disk_lay7_fixtures(lab_dir), 0)

        with tempfile.TemporaryDirectory() as tmp:
            lab_dir = Path(tmp) / "lab"
            _copy_minimal_lab(lab_dir)
            manifest_path = lab_dir / "fixtures" / "lay7-manifest.json"
            orig_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

            # Render once to a cache dir so schema checks run quickly without changing logic.
            cache_dir = Path(tmp) / "cache_pngs"
            cached_manifest, cached_sha = render_lay7_images.render_all(lab_dir, cache_dir)

            def cached_render(lr, out_dir, seed=render_lay7_images.DEFAULT_SEED):
                out_p = Path(out_dir)
                out_p.mkdir(parents=True, exist_ok=True)
                for src_f in cache_dir.iterdir():
                    shutil.copy2(src_f, out_p / src_f.name)
                return json.loads(json.dumps(cached_manifest)), dict(cached_sha)

            with mock.patch.object(render_lay7_images, "render_all", side_effect=cached_render):
                # Intact manifest control exits 0 on --check
                self.assertEqual(render_lay7_images.check_lay7_fixtures(lab_dir), 0)

                # Tamper top-level field
                bad_top = json.loads(json.dumps(orig_manifest))
                bad_top["packet"] = "WRONG"
                manifest_path.write_text(json.dumps(bad_top) + "\n", encoding="utf-8")
                self.assertNotEqual(render_lay7_images.check_lay7_fixtures(lab_dir), 0)

                # Tamper entry field (params)
                bad_entry = json.loads(json.dumps(orig_manifest))
                bad_entry["images"][0]["params"] = {"bad": 1}
                manifest_path.write_text(json.dumps(bad_entry) + "\n", encoding="utf-8")
                self.assertNotEqual(render_lay7_images.check_lay7_fixtures(lab_dir), 0)

                # Duplicate file_name refused by --check
                dup_fname = json.loads(json.dumps(orig_manifest))
                dup_fname["images"][1]["file_name"] = dup_fname["images"][0]["file_name"]
                manifest_path.write_text(json.dumps(dup_fname) + "\n", encoding="utf-8")
                self.assertNotEqual(render_lay7_images.check_lay7_fixtures(lab_dir), 0)

                # --check-disk also catches schema mismatch when PNGs exist
                manifest_path.write_text(json.dumps(orig_manifest) + "\n", encoding="utf-8")
                self.assertEqual(render_lay7_images.write_lay7_fixtures(lab_dir), 0)
                self.assertEqual(render_lay7_images.check_disk_lay7_fixtures(lab_dir), 0)
                bad_disk = json.loads(json.dumps(orig_manifest))
                bad_disk["render_tool"] = "tampered"
                manifest_path.write_text(json.dumps(bad_disk) + "\n", encoding="utf-8")
                self.assertNotEqual(render_lay7_images.check_disk_lay7_fixtures(lab_dir), 0)

    # K-A
    def test_ka_ocr_sha_and_reextract_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab_dir = Path(tmp) / "lab"
            _copy_minimal_lab(lab_dir)
            run_dir = Path(tmp) / "run"
            ledger = run_dir / "ledger.jsonl"
            _build_intact_lay7_run(lab_dir, run_dir, ledger)

            # Control: intact run succeeds and includes integrity fields
            out = compare_lay7_images.compare(lab_dir, run_dir, ledger)
            self.assertEqual(out["ocr_text_sha256_verified"], 96)
            self.assertEqual(out["reextract_verified"], 96)

            result_path = run_dir / "lay7-result.json"
            orig_result = json.loads(result_path.read_text(encoding="utf-8"))
            first_item = orig_result["items"][0]
            ocr_file = Path(first_item["ocr_text_file"])
            orig_ocr_bytes = ocr_file.read_bytes()

            # Tampered OCR text sha256 -> InputError (exit 2)
            ocr_file.write_bytes(orig_ocr_bytes + b"tamper\n")
            with self.assertRaises(compare_lay7_images.InputError):
                compare_lay7_images.compare(lab_dir, run_dir, ledger)

            # Missing OCR text file for ok item -> InputError (exit 2)
            ocr_file.unlink()
            with self.assertRaises(compare_lay7_images.InputError):
                compare_lay7_images.compare(lab_dir, run_dir, ledger)
            ocr_file.write_bytes(orig_ocr_bytes)

            # Tampered extracted record (with matching OCR sha) -> InputError (exit 2)
            bad_res = json.loads(json.dumps(orig_result))
            bad_res["items"][0]["extracted"]["total"] = "99999.99"
            result_path.write_text(json.dumps(bad_res, indent=2) + "\n", encoding="utf-8")
            with self.assertRaises(compare_lay7_images.InputError):
                compare_lay7_images.compare(lab_dir, run_dir, ledger)

    # LAY-5
    def test_lay5_dollar_row_after_subtotal_routes_fail_and_duplicate_label_control(self) -> None:
        base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-5-INV-005.txt")
        _, base_rec = layout_adapter.adapt(base_text)
        base_count = len(base_rec["line_items"])

        tampered = _insert_after(base_text, "Subtotal:", ["4 | Extra item | 1 | $30.00 | $30.00"])
        lid, rec = layout_adapter.adapt(tampered)
        self.assertEqual(lid, "LAY-5")
        self.assertEqual(len(rec["line_items"]), base_count + 1)
        self.assertEqual(self._route(rec), "fail")

        dup_text = _insert_after(base_text, "Subtotal:", ["Currency: XXX"])
        lid_dup, rec_dup = layout_adapter.adapt(dup_text)
        self.assertEqual(lid_dup, "LAY-5")
        self.assertEqual(len(rec_dup["line_items"]), base_count)
        self.assertEqual(self._route(rec_dup), "human-review")

    # O2a / O2b / O2c
    def test_o2_lay3_malformed_post_subtotal_rows_and_controls(self) -> None:
        base_text = fake_ocr.fake_ocr(LAYOUTS_DIR / "LAY-3-INV-003.txt")
        _, base_rec = layout_adapter.adapt(base_text)
        base_count = len(base_rec["line_items"])

        cases = [
            ("O2a", "4   Extra short row"),
            ("O2b", "X   Bad item   1   30.00   30.00"),
            ("O2c", "4 Widget 10.00 10.00"),
            ("O2c-zero", "4 Widget 1 0.00 0.00"),
            ("O2c-mixed", "4 Widget 1  10.00 10.00"),
        ]
        for label, row in cases:
            tampered = _insert_after(base_text, "Subtotal:", [row])
            lid, rec = layout_adapter.adapt(tampered)
            self.assertEqual(lid, "LAY-3", label)
            self.assertEqual(len(rec["line_items"]), base_count + 1, label)
            self.assertNotEqual(self._route(rec), "pass", label)

        # Control: valid 5-col pos-int row keeps base result
        valid_row = "4   Extra item                     1        30.00    30.00"
        _, rec_valid = layout_adapter.adapt(_insert_after(base_text, "Subtotal:", [valid_row]))
        self.assertEqual(len(rec_valid["line_items"]), base_count + 1)
        self.assertEqual(self._route(rec_valid), "fail")

        # Controls: notes keep base result
        for note in LAY3_NOTES:
            lid_n, rec_n = layout_adapter.adapt(_insert_after(base_text, "Subtotal:", [note]))
            self.assertEqual(lid_n, "LAY-3", note)
            self.assertEqual(len(rec_n["line_items"]), base_count, note)
            self.assertEqual(self._route(rec_n), "pass", note)

        # Control: F3 LAY-3 keeps 3 items and human-review
        f3_text = _insert_before(base_text, "Subtotal:", ["Currency: XXX", valid_row])
        lid_f3, rec_f3 = layout_adapter.adapt(f3_text)
        self.assertEqual(lid_f3, "LAY-3")
        self.assertEqual(len(rec_f3["line_items"]), 3)
        self.assertEqual(self._route(rec_f3), "human-review")

    # N1-FU-09
    def test_n1_fu_09_pipe_without_spaces_after_subtotal(self) -> None:
        base_text = fake_ocr.fake_ocr(CORPUS_DIR / "INV-001.txt")
        base_rec = extractor.extract(base_text, "INV-001")
        base_count = len(base_rec["line_items"])

        tampered = _insert_after(base_text, "Subtotal:", ["3|Extra item|1|30.00|30.00"])
        rec = extractor.extract(tampered, "INV-001")
        self.assertEqual(len(rec["line_items"]), base_count + 1)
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
            any("malformed line item" in m["reason"] for m in rec["missing"])
        )
        self.assertNotEqual(self._route(rec), "pass")

        # Same compact pipe row on LAY-1-INV-001 and LAY-3-INV-003 via layout_adapter
        compact_row = "3|Extra item|1|30.00|30.00"
        for fname in ("LAY-1-INV-001.txt", "LAY-3-INV-003.txt"):
            ltext = fake_ocr.fake_ocr(LAYOUTS_DIR / fname)
            _, lbase = layout_adapter.adapt(ltext)
            _, lafter = layout_adapter.adapt(_insert_after(ltext, "Subtotal:", [compact_row]))
            self.assertNotEqual(self._route(lafter), "pass", fname)
            # Control: same row before Subtotal: keeps its base result
            _, lbefore = layout_adapter.adapt(_insert_before(ltext, "Subtotal:", [compact_row]))
            self.assertEqual(len(lbefore["line_items"]), len(lbase["line_items"]) + 1, fname)
            self.assertNotEqual(self._route(lbefore), "pass", fname)
            self.assertEqual(lbefore["line_items"][-1], lafter["line_items"][-1], fname)

        # Control: trailing note without pipe unchanged
        note_rec = extractor.extract(
            _insert_after(base_text, "Total:", ["Thank you for your business"]),
            "INV-001",
        )
        self.assertEqual(len(note_rec["line_items"]), base_count)
        self.assertEqual(self._route(note_rec), "pass")

    # Non-regression
    def test_non_regression_26_layouts_and_32_wp1(self) -> None:
        layouts_result = json.loads(LAYOUTS_RESULT_PATH.read_text(encoding="utf-8"))
        rows_by_id = {row["fixture_id"]: row for row in layouts_result["fixtures"]}
        layout_files = sorted(LAYOUTS_DIR.glob("*.txt"))
        self.assertEqual(len(layout_files), 26)
        for path in layout_files:
            row = rows_by_id[path.stem]
            lid, rec = layout_adapter.adapt(fake_ocr.fake_ocr(path))
            self.assertEqual(lid, row["layout"], path.stem)
            self.assertEqual(rec, row["record"], path.stem)
            self.assertEqual(self._route(rec), row["route"], path.stem)

        extracted_data = json.loads(EXTRACTED_PATH.read_text(encoding="utf-8"))
        recs_by_id = {row["invoice_id"]: row for row in extracted_data["records"]}
        corpus_files = sorted(CORPUS_DIR.glob("*.txt"))
        self.assertEqual(len(corpus_files), 32)
        for path in corpus_files:
            rec = extractor.extract(fake_ocr.fake_ocr(path), path.stem)
            self.assertEqual(rec, recs_by_id[path.stem], path.stem)


if __name__ == "__main__":
    unittest.main()
