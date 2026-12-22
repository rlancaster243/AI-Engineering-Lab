#!/usr/bin/env python3
"""Offline unit tests for Lab 03 Scope B Packet 1 (L03-SCOPE-B-OCR)."""

import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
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

import compare_scope_b_ocr
import gemini_client
import gemini_ocr_adapter
import ocr_adapter
import ocr_contract
import render_fixtures
import run_scope_b_ocr

FAKE_KEY = "fake-test-key-not-real"
REQUIRED_LEDGER_FIELDS = (
    "ts",
    "event",
    "model",
    "response_model",
    "invoice_id",
    "try",
    "ok",
    "error",
    "http_status",
    "input_tokens",
    "cached_tokens",
    "output_tokens",
    "estimated_usd",
    "latency_s",
)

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


def _canned_response(
    text: str,
    model_version: str = "gemini-helium",
    prompt_tokens: int = 100,
    cached_tokens: int = 20,
    cand_tokens: int = 50,
    thought_tokens: int = 10,
    include_thought_part: bool = False,
) -> dict:
    parts = []
    if include_thought_part:
        parts.append({"text": "internal reasoning", "thought": True})
    parts.append({"text": text})
    return {
        "modelVersion": model_version,
        "candidates": [{"content": {"parts": parts}}],
        "usageMetadata": {
            "promptTokenCount": prompt_tokens,
            "cachedContentTokenCount": cached_tokens,
            "candidatesTokenCount": cand_tokens,
            "thoughtsTokenCount": thought_tokens,
        },
    }


def _png_factory(tmp_dir: Path) -> Path:
    png_bytes, _, _ = render_fixtures.render_text_to_png(SAMPLE_TEXT)
    p = tmp_dir / "INV-001.png"
    p.write_bytes(png_bytes)
    return p


def _copy_lab_with_images(dst: Path) -> Path:
    shutil.copytree(LAB_ROOT / "corpus", dst / "corpus")
    shutil.copytree(LAB_ROOT / "tests", dst / "tests")
    (dst / "fixtures").mkdir(parents=True, exist_ok=True)
    shutil.copy2(LAB_ROOT / "fixtures" / "manifest.json", dst / "fixtures" / "manifest.json")
    with contextlib.redirect_stdout(io.StringIO()):
        render_fixtures.render_all(dst, dst / "fixtures" / "images")
    return dst


class TestGeminiOcrAdapter(unittest.TestCase):
    def test_valid_image_ok_and_fence_strip_and_thought_skip(self) -> None:
        calls = []

        def transport(url, body_bytes, headers):
            calls.append((url, body_bytes, headers))
            self.assertNotIn(FAKE_KEY, url)
            self.assertEqual(headers.get("x-goog-api-key"), FAKE_KEY)
            fenced = "```text\r\n" + SAMPLE_TEXT.replace("\n", "\r\n") + "```\r\n"
            return 200, _canned_response(fenced, include_thought_part=True)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            ledger = tmp_dir / "ledger.jsonl"
            client = gemini_client.GeminiClient(ledger_path=ledger, transport=transport)
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = adapter(img)

            self.assertEqual(res["adapter"], "gemini_ocr")
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["kind"], "text")
            self.assertEqual(res["text"], SAMPLE_TEXT.strip())
            self.assertIsNone(res["reason"])
            self.assertIsNone(res["record"])
            self.assertEqual(len(calls), 1)

            lines = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(lines), 1)
            entry = lines[0]
            for key in REQUIRED_LEDGER_FIELDS:
                self.assertIn(key, entry)
            self.assertEqual(entry["event"], "call")
            self.assertEqual(entry["invoice_id"], "INV-001")
            self.assertEqual(entry["model"], "gemini-4-helium")
            self.assertEqual(entry["response_model"], "gemini-helium")
            self.assertEqual(entry["try"], 1)
            self.assertTrue(entry["ok"])
            self.assertEqual(entry["http_status"], 200)
            self.assertEqual(entry["input_tokens"], 100)
            self.assertEqual(entry["cached_tokens"], 20)
            self.assertEqual(entry["output_tokens"], 60)
            expected_usd = (80 / 1e6) * 1.50 + (20 / 1e6) * 0.075 + (60 / 1e6) * 7.50
            self.assertAlmostEqual(entry["estimated_usd"], expected_usd, places=8)

    def test_missing_directory_and_unreadable_bytes_zero_calls(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response("never")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            client = gemini_client.GeminiClient(tmp_dir / "ledger.jsonl", transport=transport)
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                r_missing = adapter(tmp_dir / "missing.png")
                d = tmp_dir / "adir"
                d.mkdir()
                r_dir = adapter(d)
                bad = tmp_dir / "bad.png"
                bad.write_bytes(b"not a png file")
                r_bad = adapter(bad)

        self.assertEqual(r_missing["status"], "error")
        self.assertEqual(r_dir["status"], "error")
        self.assertEqual(r_bad["status"], "error")
        self.assertIn("unreadable image bytes", r_bad["reason"])
        self.assertEqual(calls, 0)

    def test_empty_model_text_gives_error(self) -> None:
        def transport(_url, _body_bytes, _headers):
            return 200, _canned_response("   \n  ")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            client = gemini_client.GeminiClient(tmp_dir / "ledger.jsonl", transport=transport)
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = adapter(img)
        self.assertEqual(res["status"], "error")
        self.assertIn("empty", res["reason"])

    def test_contract_checks_image_mode(self) -> None:
        def transport(_url, _body_bytes, _headers):
            return 200, _canned_response(SAMPLE_TEXT)

        with tempfile.TemporaryDirectory() as tmp:
            client = gemini_client.GeminiClient(Path(tmp) / "ledger.jsonl", transport=transport)
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                passed = ocr_contract.contract_checks(
                    adapter,
                    "gemini_ocr",
                    _png_factory,
                    input_kind="image",
                )
        self.assertIn("valid_invoice", passed)
        self.assertIn("determinism", passed)
        self.assertIn("missing_file", passed)
        self.assertIn("directory", passed)
        self.assertIn("unreadable_bytes", passed)

    def test_not_registered_in_adapters(self) -> None:
        self.assertNotIn("gemini_ocr", ocr_adapter.ADAPTERS)


class TestGeminiClientRetriesCapAndScrub(unittest.TestCase):
    def test_http_400_no_retry_and_http_500_retries_twice(self) -> None:
        counts = {"400": 0, "500": 0, "net": 0}

        def t400(_url, _body_bytes, _headers):
            counts["400"] += 1
            return 400, {"error": {"message": "bad request"}}

        def t500(_url, _body_bytes, _headers):
            counts["500"] += 1
            return 500, {"error": {"message": "server error"}}

        def tnet(_url, _body_bytes, _headers):
            counts["net"] += 1
            raise TimeoutError("timed out")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            body = gemini_client.build_ocr_body(img.read_bytes())
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                c400 = gemini_client.GeminiClient(tmp_dir / "l400.jsonl", transport=t400)
                r400 = c400.generate(body, "INV-001")
                self.assertFalse(r400["ok"])
                self.assertEqual(r400["tries"], 1)
                self.assertEqual(counts["400"], 1)

                c500 = gemini_client.GeminiClient(tmp_dir / "l500.jsonl", transport=t500)
                r500 = c500.generate(body, "INV-001")
                self.assertFalse(r500["ok"])
                self.assertEqual(r500["tries"], 3)
                self.assertEqual(counts["500"], 3)
                s500 = gemini_client.ledger_summary(tmp_dir / "l500.jsonl")
                self.assertEqual(s500["calls"], 3)
                self.assertEqual(s500["errors"], 3)

                cnet = gemini_client.GeminiClient(tmp_dir / "lnet.jsonl", transport=tnet)
                rnet = cnet.generate(body, "INV-001")
                self.assertFalse(rnet["ok"])
                self.assertEqual(rnet["tries"], 3)
                self.assertEqual(counts["net"], 3)

    def test_cap_stops_with_zero_calls_and_ledger_entry(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response(SAMPLE_TEXT)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            ledger = tmp_dir / "ledger.jsonl"
            img = _png_factory(tmp_dir)
            client = gemini_client.GeminiClient(
                ledger_path=ledger,
                cap_usd=0.01,
                next_call_estimate_usd=0.05,
                transport=transport,
            )
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = adapter(img)

            self.assertEqual(calls, 0)
            self.assertEqual(res["status"], "error")
            self.assertTrue(adapter.last_client_result["cap_stopped"])
            summary = gemini_client.ledger_summary(ledger)
            self.assertEqual(summary["calls"], 0)
            self.assertEqual(summary["cap_stops"], 1)

    def test_model_mismatch_gives_error_and_no_retry(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 200, _canned_response(SAMPLE_TEXT, model_version="gemini-other")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            client = gemini_client.GeminiClient(tmp_dir / "ledger.jsonl", transport=transport)
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = adapter(img)

            self.assertEqual(calls, 1)
            self.assertEqual(res["status"], "error")
            self.assertTrue(adapter.last_client_result["model_mismatch"])
            self.assertIn("model mismatch", res["reason"])

    def test_key_scrubbing_in_error_body_and_exception(self) -> None:
        def t_err_body(_url, _body_bytes, _headers):
            return 400, {"error": {"message": f"bad key {FAKE_KEY} rejected"}}

        def t_exc(_url, _body_bytes, _headers):
            raise OSError(f"connection failed using {FAKE_KEY}")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            body = gemini_client.build_ocr_body(img.read_bytes())
            l1 = tmp_dir / "l1.jsonl"
            l2 = tmp_dir / "l2.jsonl"
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                r1 = gemini_client.GeminiClient(l1, transport=t_err_body).generate(body, "INV-001")
                r2 = gemini_client.GeminiClient(l2, transport=t_exc).generate(body, "INV-001", max_retries=0)

            self.assertNotIn(FAKE_KEY, r1["error"])
            self.assertIn("[REDACTED]", r1["error"])
            self.assertNotIn(FAKE_KEY, l1.read_text(encoding="utf-8"))
            self.assertNotIn(FAKE_KEY, r2["error"])
            self.assertIn("[REDACTED]", r2["error"])
            self.assertNotIn(FAKE_KEY, l2.read_text(encoding="utf-8"))


class TestRunScopeBAndCompare(unittest.TestCase):
    def test_missing_key_exits_2_and_writes_nothing_direct_and_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "should_not_exist"
            err = io.StringIO()
            with mock.patch.dict(os.environ, {}, clear=True):
                with contextlib.redirect_stderr(err):
                    code = run_scope_b_ocr.run(LAB_ROOT, out_dir=out_dir)
            self.assertEqual(code, 2)
            self.assertIn("GEMINI_API_KEY is not set", err.getvalue())
            self.assertFalse(out_dir.exists())

            env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SRC_DIR / "run_scope_b_ocr.py"),
                    "--lab-root",
                    str(LAB_ROOT),
                    "--out-dir",
                    str(out_dir),
                ],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("GEMINI_API_KEY is not set", proc.stderr)
            self.assertFalse(out_dir.exists())

    def test_refuses_outputs_dir_and_bad_model(self) -> None:
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = run_scope_b_ocr.run(LAB_ROOT, out_dir=LAB_ROOT / "outputs")
            self.assertEqual(code, 2)
            self.assertIn("refusing --out-dir", err.getvalue())

            err2 = io.StringIO()
            with contextlib.redirect_stderr(err2):
                code2 = run_scope_b_ocr.run(
                    LAB_ROOT,
                    out_dir=LAB_ROOT / "fixtures" / "images" / "scope-b-tmp",
                    ledger=LAB_ROOT / "outputs" / "bad-ledger.jsonl",
                )
            self.assertEqual(code2, 2)
            self.assertIn("refusing --ledger", err2.getvalue())

            err3 = io.StringIO()
            with contextlib.redirect_stderr(err3):
                code3 = run_scope_b_ocr.run(LAB_ROOT, model="other-model")
            self.assertEqual(code3, 2)

    def test_runner_key_scrub_and_model_mismatch_stop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab_with_images(Path(tmp) / "lab")
            out_dir = lab / "fixtures" / "images" / "scope-b"

            def leak_transport(_url, _body_bytes, _headers):
                return 400, {"error": {"message": f"bad secret {FAKE_KEY}"}}

            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
                    code = run_scope_b_ocr.run(lab, out_dir=out_dir, transport=leak_transport)

            self.assertEqual(code, 0)
            self.assertNotIn(FAKE_KEY, out_buf.getvalue())
            self.assertNotIn(FAKE_KEY, err_buf.getvalue())
            self.assertNotIn(FAKE_KEY, (out_dir / "ledger.jsonl").read_text(encoding="utf-8"))
            self.assertNotIn(FAKE_KEY, (out_dir / "scope-b-result.json").read_text(encoding="utf-8"))

            out_dir2 = lab / "fixtures" / "images" / "scope-b-mm"

            def mm_transport(_url, _body_bytes, _headers):
                return 200, _canned_response(SAMPLE_TEXT, model_version="gemini-wrong")

            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code2 = run_scope_b_ocr.run(lab, out_dir=out_dir2, transport=mm_transport)

            self.assertEqual(code2, 3)
            data2 = json.loads((out_dir2 / "scope-b-result.json").read_text(encoding="utf-8"))
            self.assertEqual(len(data2["records"]), 1)
            self.assertEqual(data2["stopped"]["reason"], "model_mismatch")

    def test_audit_hook_no_ground_truth_or_socket_and_compare_works(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab_with_images(Path(tmp) / "lab")
            out_dir = lab / "fixtures" / "images" / "scope-b"
            corpus_by_id = {
                p.stem: p.read_text(encoding="utf-8")
                for p in (lab / "corpus" / "invoices").glob("INV-*.txt")
            }

            import base64

            def transport(_url, body_bytes, _headers):
                req = json.loads(body_bytes.decode("utf-8"))
                b64 = req["contents"][0]["parts"][1]["inlineData"]["data"]
                raw = base64.b64decode(b64)
                # Identify invoice by matching rendered PNG bytes.
                for inv_id, text in corpus_by_id.items():
                    img_path = lab / "fixtures" / "images" / f"{inv_id}.png"
                    if img_path.read_bytes() == raw:
                        return 200, _canned_response(text)
                return 404, {"error": {"message": "unknown image"}}

            opened_paths: list[str] = []
            socket_events: list[str] = []

            def audit_hook(event: str, args: tuple) -> None:
                if event == "open" and args:
                    opened_paths.append(str(args[0]))
                elif event.startswith("socket."):
                    socket_events.append(event)

            sys.addaudithook(audit_hook)
            # Track only events produced during run() by recording start indices.
            open_start = len(opened_paths)
            sock_start = len(socket_events)

            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_scope_b_ocr.run(lab, out_dir=out_dir, transport=transport)

            run_opens = opened_paths[open_start:]
            run_socks = socket_events[sock_start:]

            self.assertEqual(code, 0)
            self.assertEqual(run_socks, [], f"unexpected socket events: {run_socks}")
            for path_str in run_opens:
                self.assertNotIn("ground-truth", path_str)
                self.assertNotIn("ground_truth", path_str)

            # Now test compare_scope_b_ocr on the generated result.
            meas_path = Path(tmp) / "measurement.json"
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                ccode = compare_scope_b_ocr.main(
                    [
                        "--lab-root",
                        str(lab),
                        "--result",
                        str(out_dir / "scope-b-result.json"),
                        "--ocr-dir",
                        str(out_dir / "ocr"),
                        "--ledger",
                        str(out_dir / "ledger.jsonl"),
                        "--out",
                        str(meas_path),
                    ]
                )
            self.assertEqual(ccode, 0)
            meas = json.loads(meas_path.read_text(encoding="utf-8"))
            self.assertEqual(meas["packet"], "L03-SCOPE-B-OCR")
            self.assertIsNone(meas["bar"])
            self.assertIsNone(meas["routing_threshold"])
            self.assertEqual(meas["counts"]["image_sha256_match"], 32)
            self.assertEqual(meas["counts"]["transcript_exact"], 32)
            self.assertEqual(meas["counts"]["strict_equal"], 32)
            self.assertEqual(meas["counts"]["all_fields_match"], 32)
            self.assertEqual(meas["routing"]["wrong_route_ids"], [])
            self.assertEqual(meas["ledger"]["summary"]["calls"], 32)

    def test_new_src_files_do_not_mention_ground_truth(self) -> None:
        for name in ("gemini_client.py", "gemini_ocr_adapter.py", "run_scope_b_ocr.py"):
            source = (SRC_DIR / name).read_text(encoding="utf-8")
            self.assertNotIn("ground-truth", source, f"found ground-truth in {name}")
            self.assertNotIn("ground_truth", source, f"found ground_truth in {name}")


class TestAdvisorFixes(unittest.TestCase):
    def test_http_429_then_success(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            if calls == 1:
                return 429, {"error": {"message": "rate limited"}}
            return 200, _canned_response(SAMPLE_TEXT)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            ledger = tmp_dir / "ledger.jsonl"
            img = _png_factory(tmp_dir)
            body = gemini_client.build_ocr_body(img.read_bytes())
            client = gemini_client.GeminiClient(ledger_path=ledger, transport=transport)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = client.generate(body, "INV-001")

            self.assertTrue(res["ok"])
            self.assertEqual(res["tries"], 2)
            self.assertEqual(calls, 2)
            lines = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            call_lines = [entry for entry in lines if entry["event"] == "call"]
            self.assertEqual(len(call_lines), 2)

    def test_runner_mid_run_cap_stop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = _copy_lab_with_images(Path(tmp) / "lab")
            out_dir = lab / "fixtures" / "images" / "scope-b-cap"

            def transport(_url, _body_bytes, _headers):
                return 200, _canned_response(
                    SAMPLE_TEXT,
                    prompt_tokens=20000,
                    cached_tokens=0,
                    cand_tokens=20000,
                    thought_tokens=0,
                )

            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_scope_b_ocr.run(
                        lab,
                        out_dir=out_dir,
                        cap_usd=0.2,
                        transport=transport,
                    )

            self.assertEqual(code, 3)
            data = json.loads((out_dir / "scope-b-result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["stopped"]["reason"], "cap_stop")
            self.assertLess(len(data["records"]), 32)

    def test_invalid_cap_values_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            ledger = tmp_dir / "ledger.jsonl"
            for bad_cap in (float("nan"), float("inf"), -1.0):
                with self.subTest(cap=bad_cap):
                    out_dir = tmp_dir / f"out_{bad_cap}"
                    with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                        with contextlib.redirect_stderr(io.StringIO()):
                            code = run_scope_b_ocr.run(
                                LAB_ROOT,
                                out_dir=out_dir,
                                cap_usd=bad_cap,
                            )
                    self.assertEqual(code, 2)
                    self.assertFalse(out_dir.exists())
                    with self.assertRaises(ValueError):
                        gemini_client.GeminiClient(ledger_path=ledger, cap_usd=bad_cap)

    def test_http_402_billing_stops_runner(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            return 402, {"error": {"message": "payment required"}}

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            body = gemini_client.build_ocr_body(img.read_bytes())
            client = gemini_client.GeminiClient(tmp_dir / "ledger.jsonl", transport=transport)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = client.generate(body, "INV-001")

            self.assertFalse(res["ok"])
            self.assertTrue(res["billing_error"])
            self.assertEqual(calls, 1)

            lab = _copy_lab_with_images(tmp_dir / "lab")
            out_dir = lab / "fixtures" / "images" / "scope-b-billing"
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = run_scope_b_ocr.run(lab, out_dir=out_dir, transport=transport)

            self.assertEqual(code, 3)
            data = json.loads((out_dir / "scope-b-result.json").read_text(encoding="utf-8"))
            self.assertEqual(data["stopped"]["reason"], "billing_error")

    def test_http_429_with_billing_word_is_retried(self) -> None:
        calls = 0

        def transport(_url, _body_bytes, _headers):
            nonlocal calls
            calls += 1
            if calls == 1:
                return 429, {
                    "error": {
                        "message": "Resource exhausted. Please check your plan and billing details."
                    }
                }
            return 200, _canned_response(SAMPLE_TEXT)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            ledger = tmp_dir / "ledger.jsonl"
            img = _png_factory(tmp_dir)
            body = gemini_client.build_ocr_body(img.read_bytes())
            client = gemini_client.GeminiClient(ledger_path=ledger, transport=transport)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = client.generate(body, "INV-001")

            self.assertTrue(res["ok"])
            self.assertEqual(res["tries"], 2)
            self.assertFalse(res["billing_error"])
            self.assertEqual(calls, 2)

    def test_code_fence_with_trailing_spaces_is_stripped(self) -> None:
        def transport(_url, _body_bytes, _headers):
            fenced = "```\n" + SAMPLE_TEXT + "```   \n"
            return 200, _canned_response(fenced)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            img = _png_factory(tmp_dir)
            client = gemini_client.GeminiClient(tmp_dir / "ledger.jsonl", transport=transport)
            adapter = gemini_ocr_adapter.make_adapter(client)
            with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}, clear=True):
                res = adapter(img)

            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["text"], SAMPLE_TEXT.strip())


if __name__ == "__main__":
    unittest.main()
