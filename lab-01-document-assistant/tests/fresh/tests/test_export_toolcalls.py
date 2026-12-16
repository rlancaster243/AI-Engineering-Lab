#!/usr/bin/env python3
"""Tests for export_toolcalls.py using synthetic JSONL fixtures in a temp directory."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FRESH_DIR = Path(__file__).resolve().parent.parent
EXPORT = FRESH_DIR / "export_toolcalls.py"
CANARY = "CANARY-TEST-7f3a"
EMPTY_SHA = hashlib.sha256(b"").hexdigest()


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def jsonl_bytes(events):
    return "".join(json.dumps(event) + "\n" for event in events).encode("utf-8")


def session_event(cwd, session_id="session-1234"):
    return {"type": "session", "id": session_id, "cwd": str(cwd)}


def header_event(provider="deepseek-official", model="deepseek-flash", effort="high",
                 tools=("bash", "read", "write")):
    return {
        "type": "request/header",
        "data": {
            "header": {
                "config": {
                    "provider": provider,
                    "model": model,
                    "reasoningEffort": effort,
                },
                "tools": [{"name": name} for name in tools],
            }
        },
    }


def system_event(*texts):
    return {
        "type": "system/message",
        "data": {
            "message": {
                "role": "system",
                "content": [{"type": "text", "text": text} for text in texts],
            }
        },
    }


def user_event(*texts, kind="user"):
    return {
        "type": "user/message",
        "data": {
            "content": [{"type": "text", "text": text} for text in texts],
            "source": {"kind": kind},
        },
    }


def call_event(seq, call_id, name, arguments):
    return {
        "type": "tool/call",
        "seq": seq,
        "data": {
            "turn": 1,
            "step": 1,
            "callId": call_id,
            "name": name,
            "arguments": arguments,
        },
    }


def result_event(seq, call_id, *texts):
    return {
        "type": "tool/result",
        "seq": seq,
        "data": {
            "message": {
                "role": "tool",
                "toolCallId": call_id,
                "content": [{"type": "text", "text": text} for text in texts],
            }
        },
    }


class ExportToolcallsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "lab01-wp4-ho"
        self.root.mkdir()
        self.patterns = self.write_patterns(["retriever", "forbiddenterm", "wp4"])
        self._runs = 0

    def write_patterns(self, patterns, name="patterns.json"):
        path = self.base / name
        path.write_text(json.dumps({"patterns": patterns}), encoding="utf-8")
        return path

    def write_log(self, name, events):
        path = self.base / name
        data = jsonl_bytes(events)
        path.write_bytes(data)
        return path, data

    def run_export(self, log_paths, out_dir=None, patterns=None, canary=CANARY,
                   role=None, root=None):
        self._runs += 1
        sessions_list = self.base / ("sessions-%d.txt" % self._runs)
        sessions_list.write_text(
            "".join(str(path) + "\n" for path in log_paths), encoding="utf-8"
        )
        if out_dir is None:
            out_dir = self.base / ("out-%d" % self._runs)
        out_dir = Path(out_dir)
        cmd = [
            sys.executable,
            "-B",
            str(EXPORT),
            "--sessions-list",
            str(sessions_list),
            "--root",
            str(root if root is not None else self.root),
            "--canary-token",
            canary,
            "--patterns",
            str(patterns if patterns is not None else self.patterns),
            "--out-dir",
            str(out_dir),
        ]
        if role is not None:
            cmd += ["--role", role]
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(self.base))
        return proc, out_dir

    def read_record(self, out_dir, label):
        path = Path(out_dir) / (label + ".json")
        return path, json.loads(path.read_text(encoding="utf-8"))

    def test_normal_session(self):
        cwd = self.root / "w01"
        raw_arguments = '{"file_path": "/tmp/x/w01/RULES.md"}'
        events = [
            session_event(cwd, "session-1234"),
            header_event(),
            system_event("You are a careful writer."),
            user_event("Write five questions about chapter one."),
            user_event("Runtime context block.", kind="context"),
            call_event(20, "call_00_x", "read", raw_arguments),
            result_event(21, "call_00_x", "File contents here."),
        ]
        log_path, data = self.write_log("w01.jsonl", events)
        proc, out_dir = self.run_export([log_path], role="writer")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")

        out_path, record = self.read_record(out_dir, "w01")
        expected_result = "File contents here."
        expected = {
            "format": "lab01-wp4c-session-v1",
            "label": "w01",
            "session_id": "session-1234",
            "cwd": str(cwd),
            "provider": "deepseek-official",
            "model": "deepseek-flash",
            "reasoning_effort": "high",
            "raw_session_sha256": sha256_hex(data),
            "system_message_text": "You are a careful writer.",
            "user_message_texts": [
                "Write five questions about chapter one.",
                "Runtime context block.",
            ],
            "tool_names_available": ["bash", "read", "write"],
            "tool_calls": [
                {
                    "seq": 20,
                    "call_id": "call_00_x",
                    "name": "read",
                    "arguments": raw_arguments,
                    "result_chars": len(expected_result),
                    "result_sha256": sha256_hex(expected_result.encode("utf-8")),
                    "result_head": expected_result,
                }
            ],
            "scan": {
                "result_forbidden_hits": [],
                "input_forbidden_hits": [],
                "result_canary_hits": 0,
            },
        }
        self.assertEqual(record, expected)
        self.assertEqual(
            out_path.read_text(encoding="utf-8"),
            json.dumps(expected, indent=2, sort_keys=True) + "\n",
        )
        lines = proc.stdout.splitlines()
        self.assertEqual(len([line for line in lines if line.startswith("w01:")]), 1)
        self.assertTrue(any(line.startswith("skipped 0 ") for line in lines))

    def test_skipped_foreign_cwd_sessions(self):
        included_cwd = self.root / "w01"
        included_log, _ = self.write_log(
            "w01.jsonl",
            [session_event(included_cwd, "session-w01"), header_event()],
        )
        foreign_cwd = self.base / "elsewhere" / "w99"
        foreign_log, _ = self.write_log(
            "foreign.jsonl", [session_event(foreign_cwd, "session-w99")]
        )
        nested_cwd = included_cwd / "nested"
        nested_log, _ = self.write_log(
            "nested.jsonl", [session_event(nested_cwd, "session-nested")]
        )
        root_cwd_log, _ = self.write_log(
            "root.jsonl", [session_event(self.root, "session-root")]
        )
        proc, out_dir = self.run_export([included_log, foreign_log, nested_log, root_cwd_log])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(sorted(path.name for path in out_dir.iterdir()), ["w01.json"])
        self.assertFalse((out_dir / "w99.json").exists())
        skipped_lines = [
            line for line in proc.stdout.splitlines() if line.startswith("skipped ")
        ]
        self.assertEqual(len(skipped_lines), 1)
        self.assertTrue(skipped_lines[0].startswith("skipped 3 "), skipped_lines[0])
        summary_lines = [
            line for line in proc.stdout.splitlines() if ": " in line and not line.startswith("skipped ")
        ]
        self.assertEqual([line.split(":", 1)[0] for line in summary_lines], ["w01"])

    def test_duplicate_label_fails(self):
        cwd = self.root / "w01"
        log_a, _ = self.write_log(
            "a.jsonl", [session_event(cwd, "session-a"), header_event()]
        )
        log_b, _ = self.write_log(
            "b.jsonl", [session_event(cwd, "session-b"), header_event()]
        )
        proc, out_dir = self.run_export([log_a, log_b])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("duplicate", proc.stderr.lower())
        self.assertIn("w01", proc.stderr)
        self.assertFalse((out_dir / "w01.json").exists())

    def test_missing_session_event_fails(self):
        log_path, _ = self.write_log(
            "nosession.jsonl", [header_event(), user_event("No session event here.")]
        )
        proc, _ = self.run_export([log_path])
        self.assertEqual(proc.returncode, 1)
        self.assertIn("session", proc.stderr.lower())

    def test_forbidden_and_canary_hits_scan_full_results(self):
        cwd = self.root / "w01"
        result_one = "A" * 400 + " RETRIEVER appeared beyond the head " + "B" * 100
        result_two = "C" * 350 + " " + CANARY + " tail"
        events = [
            session_event(cwd, "session-scan"),
            header_event(),
            call_event(20, "call_forbidden", "read", '{"file_path": "one"}'),
            call_event(22, "call_canary", "read", '{"file_path": "two"}'),
            call_event(24, "call_clean", "read", '{"file_path": "three"}'),
            result_event(21, "call_forbidden", result_one),
            result_event(23, "call_canary", result_two),
            result_event(25, "call_clean", "nothing to report"),
        ]
        log_path, _ = self.write_log("scan.jsonl", events)
        proc, out_dir = self.run_export([log_path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        _, record = self.read_record(out_dir, "w01")
        calls = {call["call_id"]: call for call in record["tool_calls"]}
        self.assertEqual(calls["call_forbidden"]["result_head"], result_one[:300])
        self.assertNotIn("RETRIEVER", calls["call_forbidden"]["result_head"])
        self.assertEqual(calls["call_forbidden"]["result_chars"], len(result_one))
        self.assertEqual(
            calls["call_forbidden"]["result_sha256"],
            sha256_hex(result_one.encode("utf-8")),
        )
        self.assertEqual(calls["call_canary"]["result_head"], result_two[:300])
        self.assertNotIn(CANARY, calls["call_canary"]["result_head"])

        hits = record["scan"]["result_forbidden_hits"]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["call_id"], "call_forbidden")
        self.assertEqual(hits[0]["pattern"], "retriever")
        self.assertIn("RETRIEVER", hits[0]["excerpt"])
        self.assertLessEqual(len(hits[0]["excerpt"]), 80)
        self.assertEqual(record["scan"]["input_forbidden_hits"], [])
        self.assertEqual(record["scan"]["result_canary_hits"], 1)

    def test_input_forbidden_hits_ignore_session_path(self):
        cwd = self.root / "w01"
        assignment = "Do not mention forbiddenterm or touch %s/RULES.md." % cwd
        runtime = "Runtime context: wp4 outside the path."
        events = [
            session_event(cwd, "session-input"),
            header_event(),
            system_event("Working directory: %s." % cwd, "Second system line."),
            user_event(assignment),
            user_event(runtime, kind="context"),
        ]
        log_path, _ = self.write_log("input.jsonl", events)
        proc, out_dir = self.run_export([log_path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        _, record = self.read_record(out_dir, "w01")
        expected_system = "Working directory: %s.\nSecond system line." % cwd
        self.assertEqual(record["system_message_text"], expected_system)
        self.assertEqual(record["user_message_texts"], [assignment, runtime])

        hits = record["scan"]["input_forbidden_hits"]
        self.assertEqual(len(hits), 2)
        self.assertEqual({hit["pattern"] for hit in hits}, {"forbiddenterm", "wp4"})
        for hit in hits:
            self.assertIsNone(hit["call_id"])
            self.assertLessEqual(len(hit["excerpt"]), 80)
        by_pattern = {hit["pattern"]: hit for hit in hits}
        self.assertIn("forbiddenterm", by_pattern["forbiddenterm"]["excerpt"])
        self.assertIn("wp4", by_pattern["wp4"]["excerpt"])

    def test_arguments_are_kept_raw(self):
        cwd = self.root / "w01"
        raw_arguments = (
            '{ "file_path" : "/tmp/x/w01/RULES.md",\n'
            '  "note": "line \\"quoted\\" and unicode \\u00fc" }'
        )
        events = [
            session_event(cwd, "session-args"),
            header_event(),
            call_event(20, "call_raw", "write", raw_arguments),
            result_event(21, "call_raw", "ok"),
        ]
        log_path, _ = self.write_log("args.jsonl", events)
        proc, out_dir = self.run_export([log_path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        _, record = self.read_record(out_dir, "w01")
        self.assertEqual(record["tool_calls"][0]["arguments"], raw_arguments)
        self.assertIsInstance(record["tool_calls"][0]["arguments"], str)

    def test_results_matched_by_both_id_styles(self):
        cwd = self.root / "w01"
        style_two_result = {
            "type": "tool/result",
            "seq": 31,
            "data": {
                "source": {"callId": "call_source"},
                "message": {
                    "role": "tool",
                    "content": [
                        {"type": "text", "text": "beta"},
                        {"type": "text", "text": "result"},
                    ],
                },
            },
        }
        events = [
            session_event(cwd, "session-ids"),
            header_event(),
            call_event(20, "call_message", "read", '{"file_path": "a"}'),
            call_event(30, "call_source", "read", '{"file_path": "b"}'),
            call_event(40, "call_missing", "read", '{"file_path": "c"}'),
            result_event(21, "call_message", "alpha result"),
            style_two_result,
        ]
        log_path, _ = self.write_log("ids.jsonl", events)
        proc, out_dir = self.run_export([log_path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        _, record = self.read_record(out_dir, "w01")
        calls = {call["call_id"]: call for call in record["tool_calls"]}
        self.assertEqual(calls["call_message"]["result_chars"], len("alpha result"))
        self.assertEqual(
            calls["call_message"]["result_sha256"],
            sha256_hex(b"alpha result"),
        )
        expected_two = "beta\nresult"
        self.assertEqual(calls["call_source"]["result_chars"], len(expected_two))
        self.assertEqual(calls["call_source"]["result_head"], expected_two)
        self.assertEqual(
            calls["call_source"]["result_sha256"],
            sha256_hex(expected_two.encode("utf-8")),
        )
        self.assertEqual(calls["call_missing"]["result_chars"], 0)
        self.assertEqual(calls["call_missing"]["result_sha256"], EMPTY_SHA)
        self.assertEqual(calls["call_missing"]["result_head"], "")

    def test_session_without_tool_calls(self):
        cwd = self.root / "w01"
        events = [
            session_event(cwd, "session-empty"),
            header_event(tools=("bash",)),
            system_event("System instructions."),
            user_event("Assignment with no tool calls."),
        ]
        log_path, _ = self.write_log("empty.jsonl", events)
        proc, out_dir = self.run_export([log_path])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        _, record = self.read_record(out_dir, "w01")
        self.assertEqual(record["tool_calls"], [])
        self.assertEqual(record["tool_names_available"], ["bash"])
        self.assertEqual(record["scan"]["result_forbidden_hits"], [])
        self.assertEqual(record["scan"]["input_forbidden_hits"], [])
        self.assertEqual(record["scan"]["result_canary_hits"], 0)
        self.assertIn("w01:", proc.stdout)

    def test_output_is_deterministic(self):
        cwd = self.root / "w01"
        events = [
            session_event(cwd, "session-det"),
            header_event(),
            system_event("Deterministic system text."),
            user_event("Deterministic assignment."),
            call_event(20, "call_det", "read", '{"file_path": "a"}'),
            result_event(21, "call_det", "X" * 350 + " retriever " + CANARY),
        ]
        log_path, _ = self.write_log("det.jsonl", events)
        proc_one, out_one = self.run_export([log_path], out_dir=self.base / "out-det-1")
        proc_two, out_two = self.run_export([log_path], out_dir=self.base / "out-det-2")
        self.assertEqual(proc_one.returncode, 0, proc_one.stderr)
        self.assertEqual(proc_two.returncode, 0, proc_two.stderr)
        files_one = sorted(path.name for path in out_one.iterdir())
        files_two = sorted(path.name for path in out_two.iterdir())
        self.assertEqual(files_one, files_two)
        self.assertTrue(files_one)
        for name in files_one:
            self.assertEqual(
                (out_one / name).read_bytes(), (out_two / name).read_bytes()
            )
        self.assertEqual(proc_one.stdout, proc_two.stdout)

    def test_zstd_round_trip_if_available(self):
        try:
            import zstandard
        except ImportError:
            self.skipTest("zstandard is not importable")
        cwd = self.root / "w01"
        events = [
            session_event(cwd, "session-zstd"),
            header_event(),
            system_event("Zstd system text."),
            user_event("Zstd assignment."),
            call_event(20, "call_zstd", "read", '{"file_path": "RULES.md"}'),
            result_event(21, "call_zstd", "decompressed result"),
        ]
        plain = jsonl_bytes(events)
        plain_path = self.base / "w01.jsonl"
        plain_path.write_bytes(plain)
        compressed = zstandard.ZstdCompressor().compress(plain)
        zstd_path = self.base / "w01.jsonl.zstd"
        zstd_path.write_bytes(compressed)

        proc_plain, out_plain = self.run_export(
            [plain_path], out_dir=self.base / "out-plain"
        )
        proc_zstd, out_zstd = self.run_export(
            [zstd_path], out_dir=self.base / "out-zstd"
        )
        self.assertEqual(proc_plain.returncode, 0, proc_plain.stderr)
        self.assertEqual(proc_zstd.returncode, 0, proc_zstd.stderr)
        self.assertEqual(
            (out_plain / "w01.json").read_bytes(), (out_zstd / "w01.json").read_bytes()
        )
        _, record = self.read_record(out_zstd, "w01")
        self.assertEqual(record["raw_session_sha256"], sha256_hex(plain))
        self.assertNotEqual(record["raw_session_sha256"], sha256_hex(compressed))
        self.assertEqual(record["session_id"], "session-zstd")
        self.assertEqual(record["tool_calls"][0]["result_chars"], len("decompressed result"))


if __name__ == "__main__":
    unittest.main()
