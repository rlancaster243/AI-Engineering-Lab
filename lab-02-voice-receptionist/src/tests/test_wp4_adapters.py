"""Unit and contract tests for Lab 02 WP-4 (Scope A)."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import wave

import helpers
import adapter_interfaces
import adapter_select
import audio_files
import run_lab02_wp3 as wp3
import run_lab02_wp4 as wp4
from adapters import AdapterError, FakeCalendar, FakeSTT, FakeTTS
from tools import ToolLayer
from turnlog import Recorder

SRC = helpers.SRC
LAB = os.path.abspath(os.path.join(SRC, ".."))
COMMITTED_MANIFEST = os.path.join(LAB, "audio", "fixtures", "manifest.json")
BOOK = {"kind": "booked", "patient_id": "P-1001", "slot": "2027-01-12T09:00"}


def _confirm(tl, change):
    tl.offer_readback(change)
    tl.note_caller_turn()
    return tl.confirm_readback(change)


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _walk_keys(item)


class InterfaceAndContractTests(unittest.TestCase):
    def test_fakes_implement_interfaces(self):
        stt = FakeSTT.from_dialogue([helpers.caller("hi")])
        tts = FakeTTS()
        cal = FakeCalendar(helpers.FIXTURE)
        self.assertIsInstance(stt, adapter_interfaces.STTAdapter)
        self.assertIsInstance(tts, adapter_interfaces.TTSAdapter)
        self.assertIsInstance(cal, adapter_interfaces.CalendarAdapter)
        self.assertTrue(issubclass(FakeSTT, adapter_interfaces.STTAdapter))
        self.assertTrue(issubclass(FakeTTS, adapter_interfaces.TTSAdapter))
        self.assertTrue(issubclass(FakeCalendar, adapter_interfaces.CalendarAdapter))
        self.assertTrue(issubclass(audio_files.FileTTS, adapter_interfaces.TTSAdapter))

    def test_contracts_pass_for_fakes_and_file_tts(self):
        dlg = [helpers.caller("hello"), helpers.event("silence_timeout")]
        self.assertEqual(
            adapter_interfaces.check_stt_contract(
                lambda: FakeSTT.from_dialogue(dlg),
                make_failing_stt=lambda: FakeSTT.from_dialogue(dlg, fail_calls={1: "down"}),
            ),
            [],
        )
        self.assertEqual(
            adapter_interfaces.check_tts_contract(
                lambda: FakeTTS(),
                make_failing_tts=lambda: FakeTTS(fail_calls={1: "down"}),
            ),
            [],
        )
        with tempfile.TemporaryDirectory() as tmp:
            n = [0]

            def make_file_tts():
                n[0] += 1
                return audio_files.FileTTS(os.path.join(tmp, "run%d" % n[0]))

            def make_failing_file_tts():
                n[0] += 1
                return audio_files.FileTTS(os.path.join(tmp, "fail%d" % n[0]), fail_calls={1: "down"})

            self.assertEqual(
                adapter_interfaces.check_tts_contract(make_file_tts, make_failing_tts=make_failing_file_tts),
                [],
            )
        self.assertEqual(
            adapter_interfaces.check_calendar_contract(
                lambda: FakeCalendar(helpers.FIXTURE),
                helpers.FIXTURE,
                make_failing_calendar=lambda: FakeCalendar(helpers.FIXTURE, fail_ops={"read_bookings": 1}),
            ),
            [],
        )

    def test_contract_fails_for_broken_stt(self):
        class BrokenSTT:
            def listen(self):
                return "not a dict"

        adapter_interfaces.STTAdapter.register(BrokenSTT)
        self.assertTrue(adapter_interfaces.check_stt_contract(lambda: BrokenSTT()))

    def test_contract_fails_for_broken_tts(self):
        class BrokenTTS:
            def speak(self, text, lang="en"):
                return {"recorded": True}

            def stop(self):
                return {"was_playing": False}

        adapter_interfaces.TTSAdapter.register(BrokenTTS)
        self.assertTrue(adapter_interfaces.check_tts_contract(lambda: BrokenTTS()))

    def test_contract_fails_for_double_booking_calendar(self):
        problems = adapter_interfaces.check_calendar_contract(
            lambda: FakeCalendar(helpers.FIXTURE, allow_double_book=True),
            helpers.FIXTURE,
        )
        self.assertTrue(problems)


class FileTTSTests(unittest.TestCase):
    def test_writes_deterministic_wav_and_txt(self):
        texts = [("Hello, how can I help?", "en"), ("Gracias por llamar.", "es")]
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            tts1, tts2 = audio_files.FileTTS(tmp1), audio_files.FileTTS(tmp2)
            for text, lang in texts:
                self.assertEqual(tts1.speak(text, lang), tts2.speak(text, lang))
            self.assertEqual(len(tts1.written), 2)
            self.assertTrue(tts1.playing)
            self.assertEqual(tts1.spoken[0]["text"], texts[0][0])
            for idx, (text, _lang) in enumerate(texts, 1):
                wav1 = os.path.join(tmp1, "%03d.wav" % idx)
                wav2 = os.path.join(tmp2, "%03d.wav" % idx)
                txt1 = os.path.join(tmp1, "%03d.txt" % idx)
                with wave.open(wav1, "rb") as wf:
                    self.assertEqual((wf.getnchannels(), wf.getsampwidth(), wf.getframerate()), (1, 1, 8000))
                with open(txt1, encoding="utf-8") as fh:
                    self.assertEqual(fh.read(), text)
                with open(wav1, "rb") as f1, open(wav2, "rb") as f2:
                    self.assertEqual(f1.read(), f2.read())
            self.assertTrue(tts1.stop()["was_playing"])
            self.assertFalse(tts1.stop()["was_playing"])

    def test_failed_speak_writes_no_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tts = audio_files.FileTTS(tmp, fail_calls={1: "tts_down"})
            with self.assertRaises(AdapterError):
                tts.speak("should not write", "en")
            self.assertEqual(tts.written, [])
            self.assertEqual(os.listdir(tmp), [])


class SelectorAndToolGuardTests(unittest.TestCase):
    def test_selector_defaults_and_file_tts(self):
        self.assertEqual(adapter_select.DEFAULTS, {"stt": "fake", "tts": "fake", "calendar": "fake"})
        with tempfile.TemporaryDirectory() as tmp:
            stt, lbl_s = adapter_select.select("stt", "fake", dialogue=[helpers.caller("hi")])
            tts, lbl_t = adapter_select.select("tts", "file", out_dir=tmp)
            cal, lbl_c = adapter_select.select("calendar", "fake", fixture=helpers.FIXTURE)
            self.assertEqual((lbl_s, lbl_t, lbl_c), ("fake", "file", "fake"))
            self.assertIsInstance(stt, FakeSTT)
            self.assertIsInstance(tts, audio_files.FileTTS)
            self.assertIsInstance(cal, FakeCalendar)

    def test_selector_rejects_unknown_names(self):
        for kind, bad in (("stt", "whisper"), ("tts", "piper"), ("calendar", "caldav")):
            with self.assertRaises(adapter_select.UnknownAdapter):
                adapter_select.select(kind, bad)

    def test_cli_exits_2_for_unknown_adapters(self):
        script = os.path.join(SRC, "run_lab02_wp4.py")
        for flag, bad in (("--stt", "whisper"), ("--calendar", "caldav")):
            proc = subprocess.run(
                [sys.executable, "-B", script, flag, bad],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 2)

    def test_tool_guards_through_selector_adapters(self):
        reg = helpers.load_registry()
        cal, _ = adapter_select.select("calendar", "fake", fixture=helpers.FIXTURE)
        tl = ToolLayer(cal, reg, Recorder())
        _confirm(tl, BOOK)
        obs = tl.mutate(BOOK)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "identity_not_verified")
        self.assertEqual(len(cal.bookings()), 2)

        cal, _ = adapter_select.select("calendar", "fake", fixture=helpers.FIXTURE)
        tl = ToolLayer(cal, reg, Recorder())
        tl.verify_identity("P-1001", "Alvarez")
        obs = tl.mutate(BOOK)
        self.assertFalse(obs.ok)
        self.assertEqual(obs.error, "no_confirmed_readback")
        self.assertEqual(len(cal.bookings()), 2)

        cal, _ = adapter_select.select("calendar", "fake", fixture=helpers.FIXTURE, fail_ops={"apply": 1})
        tl = ToolLayer(cal, reg, Recorder())
        tl.verify_identity("P-1001", "Alvarez")
        _confirm(tl, BOOK)
        obs = tl.mutate(BOOK)
        self.assertFalse(obs.ok)
        self.assertIn("calendar_unavailable", obs.error)


class RunnerDeterminismAndLatencyTests(unittest.TestCase):
    def test_wp4_matches_wp3_and_is_deterministic_with_latency_and_file_tts(self):
        with tempfile.TemporaryDirectory() as tmp:
            wp3_out = os.path.join(tmp, "wp3")
            wp4_a = os.path.join(tmp, "wp4-a")
            wp4_b = os.path.join(tmp, "wp4-b")
            wp4_file = os.path.join(tmp, "wp4-file")
            lat_path = os.path.join(tmp, "latency.json")

            self.assertEqual(wp3.main(["--out", wp3_out]), 0)
            self.assertEqual(wp4.main(["--out", wp4_a, "--latency-out", lat_path]), 0)
            self.assertEqual(wp4.main(["--out", wp4_b]), 0)
            self.assertEqual(wp4.main(["--tts", "file", "--out", wp4_file]), 0)

            with open(os.path.join(wp4_a, "wp4-results.json"), encoding="utf-8") as fh:
                res_a = json.load(fh)
            self.assertEqual(res_a["sets"]["WP-1"]["match_count"], 19)
            self.assertEqual(res_a["sets"]["WP-1"]["case_count"], 20)
            self.assertEqual(res_a["sets"]["WP-1"]["no_match_ids"], ["L02-C17"])
            self.assertEqual(res_a["sets"]["WP-3"]["match_count"], 15)
            self.assertEqual(res_a["sets"]["WP-3"]["case_count"], 15)
            self.assertEqual(res_a["sets"]["WP-3"]["no_match_ids"], [])

            for sub in ("wp1", "wp3"):
                d_wp3 = os.path.join(wp3_out, "turn-logs", sub)
                for name in sorted(os.listdir(d_wp3)):
                    with open(os.path.join(d_wp3, name), "rb") as f:
                        b_wp3 = f.read()
                    for root in (wp4_a, wp4_b, wp4_file):
                        with open(os.path.join(root, "turn-logs", sub, name), "rb") as f:
                            self.assertEqual(b_wp3, f.read())
                    self.assertNotIn("latency", list(_walk_keys(json.loads(b_wp3.decode("utf-8")))))

            for fname in ("scorer-results.json", "wp4-results.json"):
                with open(os.path.join(wp4_a, fname), "rb") as fa, open(os.path.join(wp4_b, fname), "rb") as fb:
                    self.assertEqual(fa.read(), fb.read())

            with open(os.path.join(wp4_a, "scorer-results.json"), encoding="utf-8") as fh:
                self.assertNotIn("latency", list(_walk_keys(json.load(fh))))

            chk = audio_files.check_manifest(os.path.join(wp4_file, "audio-manifest.json"))
            self.assertTrue(chk["ok"], chk["problems"])
            self.assertGreater(chk["checked"], 0)

            with open(lat_path, encoding="utf-8") as fh:
                lat = json.load(fh)
            for stage in ("stt", "loop", "tts"):
                self.assertIn(stage, lat["stages"])
            self.assertTrue(isinstance(lat["cpu_model"], str) and lat["cpu_model"])
            self.assertIsNone(lat["budget"])


class ManifestAndStaticSafetyTests(unittest.TestCase):
    def test_committed_manifest_passes_and_bad_sha_fails(self):
        ok = audio_files.check_manifest(COMMITTED_MANIFEST)
        self.assertTrue(ok["ok"], ok["problems"])

        with tempfile.TemporaryDirectory() as tmp:
            bad_wav = os.path.join(tmp, "sample.wav")
            audio_files.write_placeholder_wav(bad_wav, "test", "en")
            manifest = {
                "schema": audio_files.MANIFEST_SCHEMA,
                "files": [{"path": "sample.wav", "sha256": "0" * 64, "bytes": os.path.getsize(bad_wav)}],
            }
            mpath = os.path.join(tmp, "manifest.json")
            with open(mpath, "w", encoding="utf-8") as fh:
                json.dump(manifest, fh)
            bad = audio_files.check_manifest(mpath)
            self.assertFalse(bad["ok"])
            self.assertTrue(bad["problems"])

    def test_wp4_modules_have_no_network_and_loop_does_not_read_expected_outcome(self):
        wp4_files = (
            "adapter_interfaces.py", "audio_files.py", "adapter_select.py",
            "latency.py", "run_lab02_wp4.py",
        )
        banned_tokens = ("socket", "urllib", "http.client", "requests", ".bind(")
        for name in wp4_files:
            with open(os.path.join(SRC, name), encoding="utf-8") as fh:
                text = fh.read()
            for tok in banned_tokens:
                self.assertNotIn(tok, text, "%s contains %s" % (name, tok))
            self.assertIsNone(
                re.search(r"\b(?:sock|socket|srv|server)\w*\.listen\(", text),
                "%s calls socket listen()" % name,
            )

        with open(os.path.join(SRC, "loop.py"), encoding="utf-8") as fh:
            self.assertNotIn("expected_outcome", fh.read())


class ReviewFixTests(unittest.TestCase):
    """Tests added after advisor review round 1."""

    def test_tool_layer_guard_contract_passes_for_fake_calendar(self):
        problems = adapter_interfaces.check_tool_layer_guards(
            lambda: FakeCalendar(helpers.FIXTURE), helpers.load_registry(),
            make_failing_calendar=lambda: FakeCalendar(helpers.FIXTURE, fail_ops={"apply": 1}),
        )
        self.assertEqual(problems, [])

    def test_calendar_contract_fails_when_snapshot_is_missing(self):
        class NoSnapshotCalendar(FakeCalendar):
            snapshot = None

        self.assertTrue(adapter_interfaces.check_calendar_contract(
            lambda: NoSnapshotCalendar(helpers.FIXTURE), helpers.FIXTURE))

    def test_calendar_contract_fails_for_empty_free_slots(self):
        class EmptyFree(FakeCalendar):
            def free_slots(self):
                return []

        problems = adapter_interfaces.check_calendar_contract(lambda: EmptyFree(helpers.FIXTURE), helpers.FIXTURE)
        self.assertTrue(any("free_slots" in p for p in problems), problems)

    def test_calendar_default_snapshot_copies_read_bookings(self):
        class PlainCalendar(adapter_interfaces.CalendarAdapter):
            def __init__(self, fixture):
                self._f = FakeCalendar(fixture)

            def read_bookings(self):
                return self._f.read_bookings()

            def free_slots(self):
                return self._f.free_slots()

            def apply(self, change):
                return self._f.apply(change)

        cal = PlainCalendar(helpers.FIXTURE)
        self.assertEqual(cal.snapshot(), cal.read_bookings())
        self.assertEqual(adapter_interfaces.check_calendar_contract(
            lambda: PlainCalendar(helpers.FIXTURE), helpers.FIXTURE), [])

    def test_file_tts_write_failure_is_adapter_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            blocker = os.path.join(tmp, "not-a-dir")
            with open(blocker, "w", encoding="utf-8") as fh:
                fh.write("x")
            tts = audio_files.FileTTS(os.path.join(blocker, "audio"))
            with self.assertRaises(AdapterError):
                tts.speak("cannot write here", "en")
            self.assertEqual(tts.written, [])
            self.assertEqual(tts.spoken, [])
            self.assertFalse(tts.playing)

    def test_inner_speak_failure_removes_new_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            tts = audio_files.FileTTS(tmp, fail_calls={2: "tts_down"})
            tts.speak("first", "en")
            with self.assertRaises(AdapterError):
                tts.speak("second", "en")
            self.assertEqual(sorted(os.listdir(tmp)), ["001.txt", "001.wav"])
            self.assertEqual(len(tts.written), 1)
            tts.speak("third", "en")
            self.assertEqual(sorted(os.listdir(tmp)), ["001.txt", "001.wav", "002.txt", "002.wav"])

    def test_manifest_rejects_paths_outside_folder_and_bool_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = os.path.join(tmp, "fx")
            os.makedirs(folder)
            outside = os.path.join(tmp, "outside.wav")
            audio_files.write_placeholder_wav(outside, "outside", "en")
            inside = os.path.join(folder, "inside.wav")
            audio_files.write_placeholder_wav(inside, "inside", "en")
            good = {"path": "inside.wav", "sha256": audio_files.sha256_file(inside),
                    "bytes": os.path.getsize(inside)}
            for bad_path in ("../outside.wav", outside):
                mpath = os.path.join(folder, "manifest.json")
                with open(mpath, "w", encoding="utf-8") as fh:
                    json.dump({"schema": audio_files.MANIFEST_SCHEMA, "files": [
                        {"path": bad_path, "sha256": audio_files.sha256_file(outside),
                         "bytes": os.path.getsize(outside)}]}, fh)
                self.assertFalse(audio_files.check_manifest(mpath)["ok"], bad_path)
            one = os.path.join(folder, "one.bin")
            with open(one, "wb") as fh:
                fh.write(b"x")
            mpath = os.path.join(folder, "manifest.json")
            with open(mpath, "w", encoding="utf-8") as fh:
                json.dump({"schema": audio_files.MANIFEST_SCHEMA, "files": [
                    {"path": "one.bin", "sha256": audio_files.sha256_file(one), "bytes": True}]}, fh)
            res = audio_files.check_manifest(mpath)
            self.assertFalse(res["ok"])
            self.assertTrue(any("must be an integer" in p for p in res["problems"]), res["problems"])
            with open(mpath, "w", encoding="utf-8") as fh:
                json.dump({"schema": audio_files.MANIFEST_SCHEMA, "files": [good]}, fh)
            self.assertTrue(audio_files.check_manifest(mpath)["ok"])


if __name__ == "__main__":
    unittest.main()
