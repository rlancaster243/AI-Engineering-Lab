"""Unit tests for Lab 02 Scope B speech pipeline (offline, mocked transport)."""
import base64
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import wave

SRC_DIR = Path(__file__).resolve().parents[1]
LAB_DIR = SRC_DIR.parent
TESTS_DIR = LAB_DIR / "tests"
for _p in (str(SRC_DIR), str(TESTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import adapter_interfaces as ai  # noqa: E402
from adapters import AdapterError  # noqa: E402
import compare_scope_b_speech as cmp_mod  # noqa: E402
from gemini_speech_adapters import GeminiSTT, GeminiTTS  # noqa: E402
import gemini_speech_client as gsc  # noqa: E402
import harness  # noqa: E402
import run_scope_b_speech as runner  # noqa: E402
import tools  # noqa: E402

FAKE_KEY = "synthetic-test-secret-0123456789"
STT_MODELS = ("gemini-3.5-flash", "gemini-transcribe-1")
TTS_MODELS = ("gemini-3.1-flash-tts-preview", "gemini-3.8-flash-lite-tts")


def _jbytes(obj) -> bytes:
    return json.dumps(obj).encode("utf-8")


def _make_wav(pcm: bytes = b"\x00\x00" * 240) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm)
    return buf.getvalue()


def _stt_resp(text: str, shape: str = "text", model_ver: str = "m1", thought: bool = False):
    parts = []
    if thought:
        parts.append({"thought": True, "text": "internal reasoning"})
    if shape == "audioTranscription":
        parts.append({"audioTranscription": {"text": text}})
    else:
        parts.append({"text": text})
    return {
        "candidates": [{"content": {"parts": parts}}],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 50},
        "modelVersion": model_ver,
    }


def _tts_resp(raw_audio: bytes | None, model_ver: str = "tts-m1"):
    part = {"inlineData": {"data": base64.b64encode(raw_audio).decode("ascii")}} if raw_audio else {"text": ""}
    return {
        "candidates": [{"content": {"parts": [part]}}],
        "usageMetadata": {"promptTokenCount": 40, "candidatesTokenCount": 80},
        "modelVersion": model_ver,
    }


def _ledger_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


class TestScopeBSpeech(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.ledger = self.tmp / "ledger.jsonl"

    def tearDown(self):
        self._tmp.cleanup()

    def _client(self, transport, cap_usd=10.0, est=0.02):
        return gsc.GeminiSpeechClient(
            self.ledger, cap_usd=cap_usd, next_call_estimate_usd=est,
            transport=transport, sleep_fn=lambda _: None,
        )

    def test_stt_both_response_shapes(self):
        t1, s1 = gsc.extract_stt_text(_stt_resp("Hello clinic.", shape="audioTranscription"))
        self.assertEqual((t1, s1), ("Hello clinic.", "audioTranscription"))
        t2, s2 = gsc.extract_stt_text(_stt_resp("thought\nBook Tuesday.", shape="text", thought=True))
        self.assertEqual((t2, s2), ("Book Tuesday.", "text"))

    def test_tts_writes_riff_wav_raw_and_prewrapped(self):
        pcm = b"\x01\x00" * 120
        wav_pre = _make_wav(pcm)
        out_dir = self.tmp / "wavs"
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            for idx, payload in enumerate((pcm, wav_pre), 1):
                c = self._client(lambda u, h, b, t, p=payload: (200, _jbytes(_tts_resp(p))))
                tts = GeminiTTS(out_dir, c, TTS_MODELS, start_turn=idx)
                res = tts.speak("Hello", "en")
                raw = Path(res["path"]).read_bytes()
                self.assertEqual(raw[:4], b"RIFF")
                with wave.open(io.BytesIO(raw), "rb") as wf:
                    self.assertEqual((wf.getnchannels(), wf.getsampwidth(), wf.getframerate()), (1, 2, 24000))
                if payload is wav_pre:
                    self.assertEqual(raw, wav_pre)

    def test_missing_api_key_exits_2_zero_calls(self):
        calls = []
        run_dir = self.tmp / "run"
        env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
        with mock.patch.dict(os.environ, env, clear=True):
            rc = runner.main(
                ["--run-dir", str(run_dir)],
                client_factory=lambda **kw: calls.append(kw),
            )
        self.assertEqual(rc, 2)
        self.assertEqual(calls, [])
        self.assertFalse(run_dir.exists())

    def test_unknown_models_exit_2_zero_calls(self):
        calls = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            for flag in ("--stt-model", "--tts-model"):
                with self.subTest(flag=flag):
                    rc = runner.main(
                        ["--run-dir", str(self.tmp / "run"), flag, "no-such-model"],
                        client_factory=lambda **kw: calls.append(kw),
                    )
                    self.assertEqual(rc, 2)
        self.assertEqual(calls, [])

    def test_tts_min_interval_validation_and_resume_model_recovery(self):
        calls = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            for bad in ("-1", "-0.01", "nan", "inf"):
                with self.subTest(val=bad):
                    rc = runner.main(
                        ["--run-dir", str(self.tmp / "run"), "--tts-min-interval-s", bad],
                        client_factory=lambda **kw: calls.append(kw),
                    )
                    self.assertEqual(rc, 2)
        self.assertEqual(calls, [])

        rows = [
            {"direction": "caller_tts", "case_id": "c1", "turn": 1, "model": TTS_MODELS[0], "ok": False},
            {"direction": "caller_tts", "case_id": "c1", "turn": 1, "model": TTS_MODELS[1], "ok": True},
            {"direction": "receptionist_tts", "case_id": "c2", "turn": 3, "model": TTS_MODELS[0], "ok": True},
        ]
        self.ledger.write_text(
            "\n".join([json.dumps(r) for r in rows] + ["{malformed-line"]) + "\n",
            encoding="utf-8",
        )
        resumed = runner._load_resumed_models(self.ledger)
        self.assertEqual(
            resumed,
            {
                ("caller_tts", "c1", 1): TTS_MODELS[1],
                ("receptionist_tts", "c2", 3): TTS_MODELS[0],
            },
        )

        run_dir = self.tmp / "resume-run"
        rel_hit = "caller-audio/wp1/c1/01.wav"
        rel_miss = "caller-audio/wp1/c9/02.wav"
        for rel in (rel_hit, rel_miss):
            p = run_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(_make_wav())

        class _NoCallClient:
            def synthesize_wav(self, *args, **kwargs):
                raise AssertionError("synthesize_wav should not be called on resume")

        e_hit = runner._synth_turn(
            _NoCallClient(), TTS_MODELS, "hi", "Kore", "caller_tts",
            run_dir, rel_hit, "wp1", "c1", 1, resume=True, resumed_models=resumed,
        )
        e_miss = runner._synth_turn(
            _NoCallClient(), TTS_MODELS, "hi", "Kore", "caller_tts",
            run_dir, rel_miss, "wp1", "c9", 2, resume=True, resumed_models=resumed,
        )
        self.assertEqual(e_hit["model"], TTS_MODELS[1])
        self.assertEqual(e_miss["model"], "resumed")

    def test_429_exhausts_model_and_all_exhausted_records_row(self):
        seen = []

        def transport(url, headers, body, timeout):
            seen.append(url)
            if STT_MODELS[0] in url:
                return 429, b"quota exceeded"
            return 200, _jbytes(_stt_resp("ok"))

        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c = self._client(transport)
            self.assertEqual(c.transcribe_wav(_make_wav(), STT_MODELS)["model"], STT_MODELS[1])
            self.assertEqual(c.transcribe_wav(_make_wav(), STT_MODELS)["model"], STT_MODELS[1])
        self.assertEqual(sum(STT_MODELS[0] in u for u in seen), 1)
        self.assertIn(STT_MODELS[0], c.exhausted_models)

        self.ledger.unlink()
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c2 = self._client(lambda u, h, b, t: (429, b"quota"))
            with self.assertRaises(gsc.AllModelsExhaustedError):
                c2.transcribe_wav(_make_wav(), STT_MODELS)
        self.assertTrue(any(r["event"] == "all_models_exhausted" for r in _ledger_rows(self.ledger)))

    def test_404_empty_audio_and_503_retries(self):
        # 404 moves immediately to next model
        seen = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c = self._client(lambda u, h, b, t: (seen.append(u), (404, b"missing"))[1]
                             if STT_MODELS[0] in u else (200, _jbytes(_stt_resp("hi"))))
            self.assertEqual(c.transcribe_wav(_make_wav(), STT_MODELS)["model"], STT_MODELS[1])
        self.assertEqual(len(seen), 1)

        # TTS empty audio moves to next model
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c2 = self._client(lambda u, h, b, t: (200, _jbytes(_tts_resp(None)))
                              if TTS_MODELS[0] in u else (200, _jbytes(_tts_resp(b"\x00\x00" * 10))))
            self.assertEqual(c2.synthesize_wav("hi", TTS_MODELS)["model"], TTS_MODELS[1])

        # HTTP 503 retries 2 times (3 tries total) then moves to next model
        tries = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            def tr503(u, h, b, t):
                tries.append(u)
                if STT_MODELS[0] in u:
                    return 503, b"unavailable"
                return 200, _jbytes(_stt_resp("recovered"))
            c3 = self._client(tr503)
            self.assertEqual(c3.transcribe_wav(_make_wav(), STT_MODELS)["model"], STT_MODELS[1])
        self.assertEqual(sum(STT_MODELS[0] in u for u in tries), 3)

    def test_spend_cap_enforcement(self):
        calls = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c = self._client(lambda u, h, b, t: calls.append(u) or (200, _jbytes(_stt_resp("ok"))),
                             cap_usd=0.01, est=0.02)
            with self.assertRaises(gsc.SpendCapReachedError):
                c.transcribe_wav(_make_wav(), STT_MODELS)
        self.assertEqual(calls, [])
        self.assertEqual(_ledger_rows(self.ledger)[-1]["event"], "cap_stop")

        self.ledger.write_text(json.dumps({"estimated_usd": 0.09}) + "\n", "utf-8")
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c2 = self._client(lambda u, h, b, t: calls.append(u) or (200, _jbytes(_stt_resp("ok"))),
                              cap_usd=0.10, est=0.02)
            with self.assertRaises(gsc.SpendCapReachedError):
                c2.transcribe_wav(_make_wav(), STT_MODELS)
        self.assertEqual(calls, [])
        self.assertEqual(_ledger_rows(self.ledger)[-1]["event"], "cap_stop")

    def test_damaged_ledger_cases_refuse_zero_calls(self):
        cases = [
            ("dup_key", b'{"estimated_usd":0.01,"estimated_usd":0.02}\n', False, False),
            ("invalid_utf8", b"\xff\xfe\x00bad", True, False),
            ("non_jsonl", b"just some plain notes\n", True, False),
            ("malformed_line", b'{"estimated_usd":0.01}\n{bad\n', False, False),
            ("truncated_no_nl", b'{"estimated_usd":0.01}\n{"estimated_usd":', False, True),
            ("non_dict_after_dict", b'{"estimated_usd":0.01}\n[1,2]\n', False, False),
            ("missing_usd", b'{"event":"call"}\n', False, False),
            ("non_numeric_usd", b'{"estimated_usd":"abc"}\n', False, False),
            ("bool_usd", b'{"estimated_usd":true}\n', False, False),
            ("negative_usd", b'{"estimated_usd":-0.01}\n', False, False),
            ("nan_usd", b'{"estimated_usd":NaN}\n', False, False),
            ("inf_usd", b'{"estimated_usd":Infinity}\n', False, False),
            ("overflow_usd", b'{"estimated_usd":1e309}\n', False, False),
        ]
        for name, raw, unchanged, check_nl in cases:
            with self.subTest(case=name):
                p = self.tmp / f"{name}.jsonl"
                p.write_bytes(raw)
                calls = []
                with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
                    c = gsc.GeminiSpeechClient(p, transport=lambda u, h, b, t: calls.append(u))
                    with self.assertRaises(gsc.LedgerCorruptedError):
                        c.transcribe_wav(_make_wav(), STT_MODELS)
                self.assertEqual(calls, [])
                if unchanged:
                    self.assertEqual(p.read_bytes(), raw)
                if check_nl:
                    tail = p.read_bytes()[len(raw):]
                    self.assertTrue(tail.startswith(b"\n{"))
                    self.assertEqual(json.loads(tail.decode("utf-8").strip())["event"], "ledger_damaged")

    def test_f2_redaction_everywhere(self):
        dyn_pattern = "AI" + "za" + "SyntheticPattern012345"
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            c = self._client(lambda u, h, b, t: (404, f"bad key {FAKE_KEY} {dyn_pattern}".encode())
                             if STT_MODELS[0] in u else
                             (200, _jbytes(_stt_resp(f"said {FAKE_KEY}", model_ver=f"ver-{FAKE_KEY}"))))
            res = c.transcribe_wav(_make_wav(), STT_MODELS)
            scrubbed_dyn = gsc.scrub(f"leak {dyn_pattern} here")
            err = gsc.SpeechClientError(f"boom {FAKE_KEY} {dyn_pattern}")
        ledger_text = self.ledger.read_text("utf-8")
        for field in (res["text"], res["response_model"], ledger_text):
            self.assertNotIn(FAKE_KEY, field)
            self.assertIn("[REDACTED]", field)
        self.assertNotIn(dyn_pattern, ledger_text)
        self.assertNotIn(dyn_pattern, scrubbed_dyn)
        self.assertIn("[REDACTED]", scrubbed_dyn)
        self.assertNotIn(FAKE_KEY, str(err))
        self.assertNotIn(dyn_pattern, str(err))
        self.assertIn("[REDACTED]", str(err))

    def test_contract_checks_and_no_script_fallback(self):
        wav = self.tmp / "t.wav"
        wav.write_bytes(_make_wav())
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            ok_c = self._client(lambda u, h, b, t: (200, _jbytes(_stt_resp("hello"))))
            bad_c = self._client(lambda u, h, b, t: (429, b"limit"))
            turns = [{"kind": "caller", "turn": 1, "wav_path": str(wav), "text": "SCRIPT_TEXT"}]
            self.assertEqual(ai.check_stt_contract(
                lambda: GeminiSTT(turns, ok_c, STT_MODELS),
                lambda: GeminiSTT(turns, bad_c, STT_MODELS),
            ), [])
            with self.assertRaises(AdapterError):
                GeminiSTT(turns, bad_c, STT_MODELS).listen()
            tts_ok = self._client(lambda u, h, b, t: (200, _jbytes(_tts_resp(_make_wav()))))
            self.assertEqual(ai.check_tts_contract(
                lambda: GeminiTTS(self.tmp / "out", tts_ok, TTS_MODELS),
                lambda: GeminiTTS(self.tmp / "out", bad_c, TTS_MODELS),
            ), [])

    def test_fatal_stt_error_prevents_retries_and_aborts_run(self):
        wav = self.tmp / "t.wav"
        wav.write_bytes(_make_wav())
        turns = [
            {"kind": "caller", "turn": 1, "wav_path": str(wav), "text": "t1"},
            {"kind": "caller", "turn": 2, "wav_path": str(wav), "text": "t2"},
        ]

        for exc_cls, msg in (
            (gsc.SpendCapReachedError, "spend cap reached"),
            (gsc.AllModelsExhaustedError, "all models exhausted"),
        ):
            with self.subTest(exc=exc_cls.__name__):
                stt_calls = []

                class _FakeClient:
                    def synthesize_wav(self, text, models, voice="Kore", case_id="", turn=0, direction="caller_tts"):
                        return {"wav_bytes": _make_wav(), "model": models[0]}

                    def transcribe_wav(self, wav_bytes, models, case_id="", turn=0, direction="stt"):
                        stt_calls.append((case_id, turn))
                        raise exc_cls(msg)

                stt = GeminiSTT(turns, _FakeClient(), STT_MODELS, case_id="c1")
                with self.assertRaises(AdapterError):
                    stt.listen()
                self.assertIsInstance(stt.fatal_error, exc_cls)
                self.assertEqual(len(stt_calls), 1)
                with self.assertRaises(AdapterError):
                    stt.listen()
                self.assertEqual(len(stt_calls), 1)

                stt_calls.clear()
                run_dir = self.tmp / f"run-{exc_cls.__name__}"
                stderr_buf = io.StringIO()
                with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
                    with mock.patch("sys.stderr", stderr_buf):
                        rc = runner.main(
                            ["--run-dir", str(run_dir)],
                            client_factory=lambda **kw: _FakeClient(),
                        )
                self.assertEqual(rc, 1)
                self.assertEqual(len(stt_calls), 1)
                self.assertIn(msg, stderr_buf.getvalue())
                self.assertFalse((run_dir / "run-output.json").exists())

    def test_worktree_guard(self):
        wt_root = runner._find_worktree_root()
        calls = []
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": FAKE_KEY}):
            rc1 = runner.main(["--run-dir", str(wt_root / "tmp-run")],
                              client_factory=lambda **kw: calls.append(kw))
            rc2 = runner.main(["--run-dir", str(self.tmp / "ext-run"), "--ledger", str(wt_root / "l.jsonl")],
                              client_factory=lambda **kw: calls.append(kw))
        self.assertEqual((rc1, rc2, calls), (2, 2, []))

    def test_compare_run_wilson_bar_none_and_mismatch(self):
        run_dir = self.tmp / "cmp"
        run_dir.mkdir()
        replay_logs, turns = {"wp1": {}, "wp3": {}}, []
        for sname, cfile, pfile in (
            ("wp1", "caller-test-set.json", "patients.json"),
            ("wp3", "wp3-failure-cases.json", "patients-wp3.json"),
        ):
            ts = json.loads((LAB_DIR / "tests" / cfile).read_text("utf-8"))
            reg = tools.load_registry(str(SRC_DIR / pfile))
            for case in ts["cases"]:
                replay_logs[sname][case["case_id"]] = harness.run_case(case, ts, reg)
                for item in case["dialogue"]:
                    if item.get("speaker") == "caller":
                        turns.append({"set": sname, "case_id": case["case_id"], "turn": item["turn"],
                                      "script_text": item["text"], "transcript": item["text"]})
        turns[0]["transcript"] = "completely wrong planted transcript"
        (run_dir / "run-output.json").write_text(json.dumps({"replay_logs": replay_logs, "turns": turns}), "utf-8")
        rep = cmp_mod.compare_run(run_dir, LAB_DIR)
        self.assertIsNone(rep["measurement_bar"])
        self.assertIsInstance(rep["sets"]["all_35"]["scope_b_wilson_95"], list)
        self.assertEqual(len(rep["transcripts"]["exact_wilson_95"]), 2)
        self.assertEqual(rep["transcripts"]["exact_match"], len(turns) - 1)
        self.assertEqual(rep["transcripts"]["normalized_match"], len(turns) - 1)

    def test_static_separation_no_expected_outcome(self):
        for fname in ("speech_models.py", "gemini_speech_client.py", "gemini_speech_adapters.py", "run_scope_b_speech.py"):
            with self.subTest(file=fname):
                self.assertNotIn("expected_outcome", (SRC_DIR / fname).read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
