#!/usr/bin/env python3
"""Unit tests for Lab 03 WP-4 Scope A OCR adapter layer."""

import contextlib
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
for _p in (SRC_DIR, TESTS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import compare_wp4
import ocr_adapter
import ocr_contract
import render_fixtures
import run_wp4

SAMPLE_TEXT = (
    "INVOICE\n"
    "Invoice ID: INV-001\n"
    "Vendor ID: V-001\n"
    "Vendor: Alderbrook Paperworks Ltd.\n"
    "Invoice Date: 2026-01-05\n"
    "Currency: USD\n"
    "Line Items:\n"
    "1 | Paper case | 1 | 10.00 | 10.00\n"
    "Subtotal: 10.00\n"
    "Tax: 0.00\n"
    "Total: 10.00\n"
)


def _sample_factory(tmp_dir: Path) -> Path:
    p = tmp_dir / "INV-001.txt"
    p.write_text(SAMPLE_TEXT, encoding="utf-8")
    return p


def _copy_lab(dst: Path) -> Path:
    shutil.copytree(LAB_ROOT / "corpus", dst / "corpus")
    shutil.copytree(LAB_ROOT / "tests", dst / "tests")
    return dst


class TestOcrContract(unittest.TestCase):
    def test_all_registered_adapters_pass_contract(self) -> None:
        self.assertTrue(ocr_adapter.ADAPTERS)
        for name, adapter_fn in sorted(ocr_adapter.ADAPTERS.items()):
            with self.subTest(adapter=name):
                passed = ocr_contract.contract_checks(adapter_fn, name, _sample_factory)
                self.assertIn("valid_invoice", passed)
                self.assertIn("missing_file", passed)
                self.assertIn("directory", passed)
                self.assertIn("invalid_utf8", passed)
                self.assertIn("determinism", passed)

    def test_contract_fails_when_adapter_raises(self) -> None:
        def raising_adapter(_path: Path) -> dict:
            raise RuntimeError("boom")

        with self.assertRaises(AssertionError):
            ocr_contract.contract_checks(raising_adapter, "broken", _sample_factory)

    def test_contract_fails_on_bad_result_shape(self) -> None:
        def bad_shape_adapter(_path: Path) -> dict:
            return {"adapter": "bad", "status": "ok"}

        with self.assertRaises(AssertionError):
            ocr_contract.contract_checks(bad_shape_adapter, "bad", _sample_factory)

    def test_contract_image_mode_runs_unreadable_bytes(self) -> None:
        passed = ocr_contract.contract_checks(
            ocr_adapter.fake_ocr_adapter,
            "fake_ocr",
            _sample_factory,
            input_kind="image",
        )
        self.assertIn("unreadable_bytes", passed)
        self.assertNotIn("invalid_utf8", passed)


class TestSelector(unittest.TestCase):
    def test_selector_default_env_cli_and_unknown(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(ocr_adapter.chosen_adapter_name(None), ocr_adapter.DEFAULT_ADAPTER)
            self.assertIs(ocr_adapter.select_adapter("fake_ocr"), ocr_adapter.fake_ocr_adapter)
            self.assertIsNone(ocr_adapter.select_adapter("no_such_adapter"))
            self.assertIsNone(ocr_adapter.select_adapter(""))

        with mock.patch.dict(os.environ, {ocr_adapter.ENV_ADAPTER_VAR: "env_adapter"}, clear=True):
            self.assertEqual(ocr_adapter.chosen_adapter_name(None), "env_adapter")
            self.assertEqual(ocr_adapter.chosen_adapter_name("cli_adapter"), "cli_adapter")


class TestRenderFixtures(unittest.TestCase):
    def test_render_determinism_and_unknown_glyph(self) -> None:
        png1, w1, h1 = render_fixtures.render_text_to_png("Hello\n\u2603")
        png2, w2, h2 = render_fixtures.render_text_to_png("Hello\n\u2603")
        self.assertEqual(png1, png2)
        self.assertEqual((w1, h1), (w2, h2))
        self.assertTrue(png1.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_check_passes_and_fails_on_tampered_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            with contextlib.redirect_stdout(io.StringIO()):
                code = render_fixtures.write_fixtures(lab)
            self.assertEqual(code, 0)

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = render_fixtures.check_fixtures(lab)
            self.assertEqual(code, 0)
            self.assertIn("fixtures: images=32 match=32 mismatch_ids: none", buf.getvalue())
            self.assertIn("two_renders_identical=yes", buf.getvalue())

            manifest_path = lab / "fixtures" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["images"][0]["image_sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = render_fixtures.check_fixtures(lab)
            self.assertEqual(code, 1)
            self.assertIn("INV-001", buf.getvalue())


class TestRunWp4(unittest.TestCase):
    def test_run_wp4_output_schema_and_determinism(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out1 = lab / "outputs" / "run1.json"
            out2 = lab / "outputs" / "run2.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code1 = run_wp4.run_wp4(lab, adapter_cli="fake_ocr", out_path=out1)
                code2 = run_wp4.run_wp4(lab, adapter_cli="fake_ocr", out_path=out2)
            self.assertEqual(code1, 0)
            self.assertEqual(code2, 0)
            self.assertIn("wp4: adapter=fake_ocr invoices=32", buf.getvalue())
            raw1 = out1.read_bytes()
            raw2 = out2.read_bytes()
            self.assertEqual(raw1, raw2)

            data = json.loads(raw1.decode("utf-8"))
            self.assertEqual(data["schema_version"], "1")
            self.assertEqual(data["packet"], "L0205-W4-L03-WP4")
            self.assertEqual(data["scope"], "A")
            self.assertEqual(data["adapter"], "fake_ocr")
            self.assertEqual(data["adapter_runs"], {"fake_ocr": 32})
            self.assertEqual(data["ocr_errors"], 0)
            self.assertEqual(len(data["records"]), 32)
            self.assertEqual(len(data["routed"]), 32)
            for routed in data["routed"]:
                self.assertIn("route", routed)
                self.assertIn("field", routed)
                self.assertIn("reason", routed)

    def test_run_wp4_unknown_adapter_exits_2_and_writes_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "should_not_exist.json"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = run_wp4.run_wp4(lab, adapter_cli="unknown", out_path=out)
            self.assertEqual(code, 2)
            self.assertFalse(out.exists())

    def test_run_wp4_missing_or_bad_file_gives_ocr_error_human_review(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            (lab / "corpus" / "invoices" / "INV-001.txt").write_bytes(b"\xff\xfe\x00")
            out = lab / "outputs" / "out.json"
            with contextlib.redirect_stdout(io.StringIO()):
                code = run_wp4.run_wp4(lab, adapter_cli="fake_ocr", out_path=out)
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_errors"], 1)
            r0 = data["routed"][0]
            self.assertEqual(r0["invoice_id"], "INV-001")
            self.assertEqual(r0["route"], "human-review")
            self.assertIn("ocr error:", data["records"][0]["missing"][0]["reason"])

    def test_run_wp4_normalizes_record_kind_result(self) -> None:
        rec, is_err = run_wp4._normalize_record({"invoice_id": "INV-001"}, "INV-001")
        self.assertFalse(is_err)
        self.assertEqual(rec["invoice_id"], "INV-001")
        self.assertIsNone(rec["vendor_id"])
        self.assertIsInstance(rec["missing"], list)
        missing_fields = {m["field"] for m in rec["missing"]}
        self.assertIn("vendor_id", missing_fields)
        self.assertIn("total", missing_fields)

    def test_run_wp4_adapter_name_mismatch_counts_as_ocr_error(self) -> None:
        def wrong_name_adapter(path: Path) -> dict:
            return {
                "adapter": "other_adapter",
                "source": str(path),
                "status": "ok",
                "kind": "text",
                "text": SAMPLE_TEXT,
                "record": None,
                "reason": None,
                "confidence": None,
            }

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "mismatch.json"
            with mock.patch.dict(ocr_adapter.ADAPTERS, {"temp_mismatch": wrong_name_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli="temp_mismatch", out_path=out)
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["adapter"], "temp_mismatch")
            self.assertEqual(data["adapter_runs"], {"other_adapter": 32})
            self.assertEqual(data["ocr_errors"], 32)
            self.assertTrue(all(r["route"] == "human-review" for r in data["routed"]))
            self.assertIn(
                "ocr error: adapter name mismatch",
                data["records"][0]["missing"][0]["reason"],
            )

    def test_run_wp4_non_finite_confidence_counts_as_ocr_error(self) -> None:
        def bad_conf_adapter(path: Path) -> dict:
            return {
                "adapter": "temp_bad_conf",
                "source": str(path),
                "status": "ok",
                "kind": "text",
                "text": SAMPLE_TEXT,
                "record": None,
                "reason": None,
                "confidence": float("nan"),
            }

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "badconf.json"
            with mock.patch.dict(ocr_adapter.ADAPTERS, {"temp_bad_conf": bad_conf_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli="temp_bad_conf", out_path=out)
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_errors"], 32)
            self.assertTrue(all(r["route"] == "human-review" for r in data["routed"]))
            self.assertIn(
                "ocr error: invalid confidence",
                data["records"][0]["missing"][0]["reason"],
            )


class TestCompareWp4(unittest.TestCase):
    def test_compare_wp4_counts_and_input_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "wp4-result.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run_wp4.run_wp4(lab, out_path=out), 0)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = compare_wp4.compare_wp4(out, lab / "tests" / "ground-truth.json")
            self.assertEqual(code, 0)
            text = buf.getvalue()
            self.assertIn("wp4 compare: adapter=fake_ocr invoices=32", text)
            self.assertIn("all_fields_match=32 of 32", text)
            self.assertIn("validation_match=32 route_match=32 failure_list_match=32", text)
            self.assertIn("ocr_errors=0", text)

            bad = Path(tmp) / "bad.json"
            bad.write_text("{bad json", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    compare_wp4.compare_wp4(bad, lab / "tests" / "ground-truth.json"),
                    2,
                )

            dup = json.loads(out.read_text(encoding="utf-8"))
            dup["records"].append(dup["records"][0])
            dup_path = Path(tmp) / "dup.json"
            dup_path.write_text(json.dumps(dup), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    compare_wp4.compare_wp4(dup_path, lab / "tests" / "ground-truth.json"),
                    2,
                )

    def test_compare_wp4_exits_2_when_records_and_routed_ids_differ(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "wp4-result.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run_wp4.run_wp4(lab, out_path=out), 0)
            payload = json.loads(out.read_text(encoding="utf-8"))
            payload["routed"].pop()
            mismatch_path = Path(tmp) / "mismatch_ids.json"
            mismatch_path.write_text(json.dumps(payload), encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = compare_wp4.compare_wp4(mismatch_path, lab / "tests" / "ground-truth.json")
            self.assertEqual(code, 2)
            self.assertIn("records and routed ids differ", buf.getvalue())

    def test_compare_wp4_rejects_bad_scope_or_packet(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "wp4-result.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run_wp4.run_wp4(lab, out_path=out), 0)
            base = json.loads(out.read_text(encoding="utf-8"))

            bad_scope = dict(base, scope="B")
            p_scope = Path(tmp) / "bad_scope.json"
            p_scope.write_text(json.dumps(bad_scope), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    compare_wp4.compare_wp4(p_scope, lab / "tests" / "ground-truth.json"),
                    2,
                )

            bad_packet = dict(base, packet="OTHER")
            p_packet = Path(tmp) / "bad_packet.json"
            p_packet.write_text(json.dumps(bad_packet), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    compare_wp4.compare_wp4(p_packet, lab / "tests" / "ground-truth.json"),
                    2,
                )


class TestWp4Isolation(unittest.TestCase):
    def test_wp4_src_files_do_not_mention_ground_truth(self) -> None:
        for name in ("ocr_adapter.py", "render_fixtures.py", "run_wp4.py"):
            source = (SRC_DIR / name).read_text(encoding="utf-8")
            self.assertNotIn("ground-truth", source, f"found ground-truth in {name}")
            self.assertNotIn("ground_truth", source, f"found ground_truth in {name}")



class TestWp4Fixes(unittest.TestCase):
    def test_compare_wp4_human_review_does_not_match_pass_or_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "wp4-result.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run_wp4.run_wp4(lab, out_path=out), 0)
            payload = json.loads(out.read_text(encoding="utf-8"))
            gt_path = lab / "tests" / "ground-truth.json"
            gt = json.loads(gt_path.read_text(encoding="utf-8"))

            pass_id = next(
                inv["invoice_id"] for inv in gt["invoices"] if inv["expected_validation"] == "pass"
            )
            fail_id = next(
                inv["invoice_id"] for inv in gt["invoices"] if inv["expected_validation"] == "fail"
            )
            for item in payload["routed"]:
                if item["invoice_id"] in (pass_id, fail_id):
                    item["route"] = "human-review"

            edited = Path(tmp) / "edited.json"
            edited.write_text(json.dumps(payload), encoding="utf-8")
            res = compare_wp4.compare(payload, gt)
            self.assertEqual(res["validation_match"], 30)
            self.assertEqual(res["route_match"], 30)
            self.assertEqual(res["failure_list_match"], 30)
            self.assertIn(pass_id, res["mismatch_invoice_ids"])
            self.assertIn(fail_id, res["mismatch_invoice_ids"])
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(compare_wp4.compare_wp4(edited, gt_path), 0)

    def test_compare_wp4_quantity_float_does_not_match_int(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "wp4-result.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run_wp4.run_wp4(lab, out_path=out), 0)
            payload = json.loads(out.read_text(encoding="utf-8"))
            gt = json.loads((lab / "tests" / "ground-truth.json").read_text(encoding="utf-8"))

            inv_id = next(
                inv["invoice_id"]
                for inv in gt["invoices"]
                if any(
                    type(li.get("quantity")) is int and li["quantity"] == 2
                    for li in inv.get("line_items", [])
                )
            )
            changed = False
            for rec in payload["records"]:
                if rec["invoice_id"] == inv_id:
                    for li in rec["line_items"]:
                        if type(li.get("quantity")) is int and li["quantity"] == 2:
                            li["quantity"] = 2.0
                            changed = True
                            break
            self.assertTrue(changed)

            res = compare_wp4.compare(payload, gt)
            self.assertEqual(res["field_matches"]["line_items"], 31)
            self.assertEqual(res["all_fields_match"], 31)
            self.assertIn(inv_id, res["mismatch_invoice_ids"])

    def test_run_wp4_ignores_valid_confidence(self) -> None:
        def make_adapter(name: str, conf):
            def _adapter(path: Path) -> dict:
                text = path.read_text(encoding="utf-8")
                return ocr_adapter.ok_text(name, str(path), text, confidence=conf)
            return _adapter

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            outputs = {}
            adapters = {
                "conf_none": make_adapter("conf_none", None),
                "conf_zero": make_adapter("conf_zero", 0.0),
                "conf_one": make_adapter("conf_one", 1.0),
            }
            with mock.patch.dict(ocr_adapter.ADAPTERS, adapters):
                for name in adapters:
                    out = lab / "outputs" / f"{name}.json"
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = run_wp4.run_wp4(lab, adapter_cli=name, out_path=out)
                    self.assertEqual(code, 0)
                    data = json.loads(out.read_text(encoding="utf-8"))
                    self.assertEqual(data["ocr_errors"], 0)
                    outputs[name] = data

            self.assertEqual(outputs["conf_zero"]["routed"], outputs["conf_none"]["routed"])
            self.assertEqual(outputs["conf_one"]["routed"], outputs["conf_none"]["routed"])

    def test_render_check_passes_after_images_dir_removed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(render_fixtures.write_fixtures(lab), 0)
            images_dir = lab / "fixtures" / "images"
            shutil.rmtree(images_dir)
            self.assertFalse(images_dir.exists())

            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = render_fixtures.check_fixtures(lab)
            self.assertEqual(code, 0)
            self.assertIn("match=32", buf.getvalue())

    def test_run_wp4_main_env_unknown_and_cli_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out_bad = lab / "outputs" / "bad.json"
            out_ok = lab / "outputs" / "ok.json"
            with mock.patch.dict(os.environ, {ocr_adapter.ENV_ADAPTER_VAR: "unknown_env"}, clear=True):
                with contextlib.redirect_stderr(io.StringIO()):
                    code_bad = run_wp4.main(["--lab-root", str(lab), "--out", str(out_bad)])
                self.assertEqual(code_bad, 2)
                self.assertFalse(out_bad.exists())

                with contextlib.redirect_stdout(io.StringIO()):
                    code_ok = run_wp4.main(
                        ["--lab-root", str(lab), "--adapter", "fake_ocr", "--out", str(out_ok)]
                    )
                self.assertEqual(code_ok, 0)
                self.assertTrue(out_ok.exists())

    def test_run_wp4_adapter_exception_gives_ocr_error_human_review(self) -> None:
        def raising_adapter(_path: Path) -> dict:
            raise RuntimeError("boom")

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "raised.json"
            with mock.patch.dict(ocr_adapter.ADAPTERS, {"temp_raise": raising_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli="temp_raise", out_path=out)
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_errors"], 32)
            self.assertTrue(all(r["route"] == "human-review" for r in data["routed"]))
            self.assertIn("ocr error:", data["records"][0]["missing"][0]["reason"])
            self.assertIn("RuntimeError", data["records"][0]["missing"][0]["reason"])

    def test_run_wp4_record_kind_adapter(self) -> None:
        import extractor

        def record_adapter(path: Path) -> dict:
            inv_id = path.stem
            base = extractor.extract(path.read_text(encoding="utf-8"), inv_id)
            if inv_id == "INV-002":
                no_id = dict(base)
                no_id.pop("invoice_id", None)
                return ocr_adapter.ok_record("temp_record", str(path), no_id)
            if inv_id == "INV-003":
                bad_set = dict(base, vendor_name={"not-json"})
                return ocr_adapter.ok_record("temp_record", str(path), bad_set)
            if inv_id == "INV-004":
                bad_nan = dict(base, total=float("nan"))
                return ocr_adapter.ok_record("temp_record", str(path), bad_nan)
            return ocr_adapter.ok_record("temp_record", str(path), base)

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out_fake = lab / "outputs" / "fake.json"
            out_rec = lab / "outputs" / "rec.json"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(run_wp4.run_wp4(lab, adapter_cli="fake_ocr", out_path=out_fake), 0)
            with mock.patch.dict(ocr_adapter.ADAPTERS, {"temp_record": record_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli="temp_record", out_path=out_rec)
            self.assertEqual(code, 0)

            fake_data = json.loads(out_fake.read_text(encoding="utf-8"))
            data = json.loads(out_rec.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_errors"], 2)

            rec_by_id = {r["invoice_id"]: r for r in data["records"]}
            rt_by_id = {r["invoice_id"]: r for r in data["routed"]}
            fake_rec_by_id = {r["invoice_id"]: r for r in fake_data["records"]}
            fake_rt_by_id = {r["invoice_id"]: r for r in fake_data["routed"]}

            self.assertEqual(rec_by_id["INV-001"], fake_rec_by_id["INV-001"])
            self.assertEqual(rt_by_id["INV-001"], fake_rt_by_id["INV-001"])
            self.assertEqual(rec_by_id["INV-002"]["invoice_id"], "INV-002")
            self.assertEqual(rt_by_id["INV-002"]["route"], "human-review")
            for bad_id in ("INV-003", "INV-004"):
                self.assertEqual(rt_by_id[bad_id]["route"], "human-review")
                self.assertIn("ocr error:", rec_by_id[bad_id]["missing"][0]["reason"])

            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(
                    compare_wp4.compare_wp4(out_rec, lab / "tests" / "ground-truth.json"),
                    0,
                )

    def test_fake_ocr_adapter_crlf_normalized_and_contract(self) -> None:
        import fake_ocr

        def crlf_factory(tmp_dir: Path) -> Path:
            path = tmp_dir / "INV-CRLF.txt"
            path.write_bytes(SAMPLE_TEXT.replace("\n", "\r\n").encode("utf-8"))
            return path

        with tempfile.TemporaryDirectory() as tmp:
            crlf_path = crlf_factory(Path(tmp))
            res = ocr_adapter.fake_ocr_adapter(crlf_path)
            self.assertEqual(res["status"], "ok")
            self.assertNotIn("\r", res["text"])
            self.assertIn("\n", res["text"])
            self.assertEqual(res["text"], fake_ocr.fake_ocr(crlf_path))

        passed = ocr_contract.contract_checks(
            ocr_adapter.fake_ocr_adapter, "fake_ocr", crlf_factory
        )
        self.assertIn("valid_invoice", passed)

    def test_contract_fails_on_nan_in_result(self) -> None:
        def nan_adapter(path: Path) -> dict:
            return ocr_adapter.ok_record(
                "nan_adapter", str(path), {"invoice_id": "INV-001", "total": float("nan")}
            )

        with self.assertRaises(AssertionError):
            ocr_contract.contract_checks(nan_adapter, "nan_adapter", _sample_factory)



class TestWp4AdvisorPass2(unittest.TestCase):
    def test_record_null_currency_without_missing_routes_human_review(self) -> None:
        import extractor

        drop_currency = True

        def record_adapter(path: Path) -> dict:
            base = extractor.extract(path.read_text(encoding='utf-8'), path.stem)
            if drop_currency:
                base = dict(base, currency=None, missing=[])
            return ocr_adapter.ok_record('null_curr', str(path), base)

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / 'lab')
            out_null = lab / 'outputs' / 'null_curr.json'
            out_ctrl = lab / 'outputs' / 'ctrl_curr.json'
            with mock.patch.dict(ocr_adapter.ADAPTERS, {'null_curr': record_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli='null_curr', out_path=out_null)
                self.assertEqual(code, 0)
                drop_currency = False
                with contextlib.redirect_stdout(io.StringIO()):
                    code_ctrl = run_wp4.run_wp4(lab, adapter_cli='null_curr', out_path=out_ctrl)
                self.assertEqual(code_ctrl, 0)

            data = json.loads(out_null.read_text(encoding='utf-8'))
            rec = next(r for r in data['records'] if r['invoice_id'] == 'INV-001')
            routed = next(r for r in data['routed'] if r['invoice_id'] == 'INV-001')
            self.assertEqual([m['field'] for m in rec['missing']], ['currency'])
            self.assertEqual(routed['route'], 'human-review')
            self.assertEqual(routed['field'], 'currency')
            self.assertEqual(len(routed['findings']), 1)

            ctrl = json.loads(out_ctrl.read_text(encoding='utf-8'))
            ctrl_rec = next(r for r in ctrl['records'] if r['invoice_id'] == 'INV-001')
            ctrl_routed = next(r for r in ctrl['routed'] if r['invoice_id'] == 'INV-001')
            self.assertEqual(ctrl_rec['currency'], 'USD')
            self.assertEqual(ctrl_routed['route'], 'pass')

    def test_ok_with_non_null_reason_counts_as_ocr_error(self) -> None:
        def bad_reason_adapter(path: Path) -> dict:
            return {
                "adapter": "bad_reason",
                "source": str(path),
                "status": "ok",
                "kind": "text",
                "text": SAMPLE_TEXT,
                "record": None,
                "reason": "should be null",
                "confidence": None,
            }

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "bad_reason.json"
            with mock.patch.dict(ocr_adapter.ADAPTERS, {"bad_reason": bad_reason_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli="bad_reason", out_path=out)
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_errors"], 32)
            self.assertTrue(all(r["route"] == "human-review" for r in data["routed"]))
            self.assertIn(
                "ocr error: contract violation",
                data["records"][0]["missing"][0]["reason"],
            )

    def test_ok_text_with_non_null_record_counts_as_ocr_error(self) -> None:
        def bad_text_record_adapter(path: Path) -> dict:
            return {
                "adapter": "bad_text_rec",
                "source": str(path),
                "status": "ok",
                "kind": "text",
                "text": SAMPLE_TEXT,
                "record": {"invoice_id": path.stem},
                "reason": None,
                "confidence": None,
            }

        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab(Path(tmp) / "lab")
            out = lab / "outputs" / "bad_text_rec.json"
            with mock.patch.dict(ocr_adapter.ADAPTERS, {"bad_text_rec": bad_text_record_adapter}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_wp4.run_wp4(lab, adapter_cli="bad_text_rec", out_path=out)
            self.assertEqual(code, 0)
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(data["ocr_errors"], 32)
            self.assertTrue(all(r["route"] == "human-review" for r in data["routed"]))
            self.assertIn(
                "ocr error: contract violation",
                data["records"][0]["missing"][0]["reason"],
            )

    def test_contract_checks_raises_value_error_for_png_input_kind(self) -> None:
        with self.assertRaises(ValueError):
            ocr_contract.contract_checks(
                ocr_adapter.fake_ocr_adapter,
                "fake_ocr",
                _sample_factory,
                input_kind="png",
            )

    def test_contract_checks_image_mode_includes_unreadable_bytes(self) -> None:
        passed = ocr_contract.contract_checks(
            ocr_adapter.fake_ocr_adapter,
            "fake_ocr",
            _sample_factory,
            input_kind="image",
        )
        self.assertIn("unreadable_bytes", passed)


if __name__ == "__main__":
    unittest.main()
