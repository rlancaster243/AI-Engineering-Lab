#!/usr/bin/env python3
"""Tests for candidates/fetch_candidate.py using a local 127.0.0.1 server."""

from __future__ import annotations

import hashlib
import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES_DIR = os.path.dirname(_TESTS_DIR)
if _CANDIDATES_DIR not in sys.path:
    sys.path.insert(0, _CANDIDATES_DIR)

import fetch_candidate  # noqa: E402


MODEL_ID = "synthetic/model"
REVISION = "rev123"


def _sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _git_blob_id(content: bytes) -> str:
    return hashlib.sha1(
        f"blob {len(content)}\0".encode("ascii") + content
    ).hexdigest()


def _make_manifest_and_fixture():
    contents = {
        "onnx/model.onnx": b"synthetic weights bytes",
        "tokenizer.json": b'{"version": "1.0"}',
        "config.json": b'{"hidden_size": 768}\n',
        "1_Pooling/config.json": b'{"pooling_mode_mean_tokens": true}\n',
    }
    files = {
        "onnx/model.onnx": {
            "sha256": _sha(contents["onnx/model.onnx"]),
            "bytes": len(contents["onnx/model.onnx"]),
        },
        "tokenizer.json": {
            "sha256": _sha(contents["tokenizer.json"]),
            "bytes": len(contents["tokenizer.json"]),
        },
        "config.json": {
            "sha256": None,
            "bytes": len(contents["config.json"]),
            "git_blob": _git_blob_id(contents["config.json"]),
        },
        "1_Pooling/config.json": {
            "sha256": None,
            "bytes": None,
            "git_blob": None,
        },
    }
    manifest = {
        "format": "lab01-candidate-manifest/1",
        "model_id": MODEL_ID,
        "revision": REVISION,
        "license": "MIT",
        "dim": 768,
        "pooling": "mean",
        "query_prefix": "search_query: ",
        "document_prefix": "search_document: ",
        "max_tokens_limit": 2048,
        "files": files,
        "weights_file": "onnx/model.onnx",
        "tokenizer_file": "tokenizer.json",
        "config_file": "config.json",
        "pooling_config_file": "1_Pooling/config.json",
        "onnx_output": "last_hidden_state",
        "runtime": {
            "onnxruntime": "1.32.0",
            "tokenizers": "0.23.3",
            "numpy": "2.5.5",
        },
        "intra_op_num_threads": 1,
        "inter_op_num_threads": 1,
        "batch_size": 1,
        "expected_hidden_size": 768,
    }
    fixture = {
        f"/{MODEL_ID}/resolve/{REVISION}/{name}": content
        for name, content in contents.items()
    }
    return manifest, contents, fixture


class LocalFileServer:
    """Tiny HTTP server bound to 127.0.0.1 serving an in-memory fixture."""

    def __init__(self, fixture):
        self.fixture = dict(fixture)
        self.requests = []
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                path = urllib.parse.urlsplit(self.path).path
                outer.requests.append(path)
                body = outer.fixture.get(path)
                if body is None:
                    self.send_response(404)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                return

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


class FetchCandidateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.manifest, self.contents, self.fixture = _make_manifest_and_fixture()
        self.manifest_path = os.path.join(self.tmp.name, "manifest.json")
        with open(self.manifest_path, "w", encoding="utf-8") as handle:
            json.dump(self.manifest, handle)
        self.dest = os.path.join(self.tmp.name, "dest")

    def _run(self, server, *, dest=None, argv=None):
        if argv is None:
            argv = [
                "--candidate",
                "d1",
                "--manifest",
                self.manifest_path,
                "--dest",
                dest or self.dest,
                "--base-url",
                server.base_url,
            ]
        return fetch_candidate.main(argv)

    def test_fetch_downloads_verifies_reports_and_skips_on_rerun(self):
        with LocalFileServer(self.fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 0)
            self.assertEqual(len(server.requests), 4)
            for name, content in self.contents.items():
                with open(os.path.join(self.dest, name), "rb") as handle:
                    self.assertEqual(handle.read(), content)
            report_path = os.path.join(self.dest, "fetch-report.json")
            with open(report_path, encoding="utf-8") as handle:
                report = json.load(handle)
            self.assertEqual(report["status"], "OK")
            self.assertEqual(report["candidate"], "d1")
            self.assertEqual(report["model_id"], MODEL_ID)
            self.assertEqual(len(report["files"]), 4)
            by_path = {entry["path"]: entry for entry in report["files"]}
            for name in self.contents:
                self.assertEqual(by_path[name]["status"], "downloaded")
                self.assertEqual(
                    by_path[name]["sha256"], _sha(self.contents[name])
                )
                self.assertEqual(
                    by_path[name]["bytes"], len(self.contents[name])
                )
            self.assertEqual(
                by_path["config.json"]["git_blob_computed"],
                _git_blob_id(self.contents["config.json"]),
            )
            self.assertTrue(by_path["config.json"]["git_blob_verified"])
            self.assertIsNone(by_path["1_Pooling/config.json"]["git_blob"])
            self.assertIsNone(
                by_path["1_Pooling/config.json"]["expected_sha256"]
            )

            # A second run skips every present verified file without network.
            total_requests = len(server.requests)
            code = self._run(server)
            self.assertEqual(code, 0)
            self.assertEqual(len(server.requests), total_requests)
            with open(report_path, encoding="utf-8") as handle:
                report = json.load(handle)
            self.assertTrue(
                all(entry["status"] == "skipped" for entry in report["files"])
            )
        # No temp files are left behind.
        for root, _dirs, files in os.walk(self.dest):
            for name in files:
                self.assertFalse(name.startswith("."), name)

    def test_fetch_reports_null_sha_file_hashes_to_stdout(self):
        import io
        from contextlib import redirect_stdout

        with LocalFileServer(self.fixture) as server:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = self._run(server)
            self.assertEqual(code, 0)
            output = buffer.getvalue()
            self.assertIn(
                f"SHA256 config.json {_sha(self.contents['config.json'])}", output
            )
            self.assertIn(
                "SHA256 1_Pooling/config.json "
                f"{_sha(self.contents['1_Pooling/config.json'])}",
                output,
            )

    def test_fetch_replaces_stale_bad_present_file(self):
        target = os.path.join(self.dest, "config.json")
        os.makedirs(self.dest, exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(b"stale")
        with LocalFileServer(self.fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 0)
            self.assertEqual(len(server.requests), 4)
            with open(target, "rb") as handle:
                self.assertEqual(handle.read(), self.contents["config.json"])

    def test_fetch_removes_stale_temp_files_for_same_target(self):
        os.makedirs(os.path.join(self.dest, "onnx"), exist_ok=True)
        stale_same = [
            os.path.join(self.dest, ".config.json.tmp-111"),
            os.path.join(self.dest, ".config.json.tmp-222"),
            os.path.join(self.dest, "onnx", ".model.onnx.tmp-333"),
        ]
        unrelated = [
            os.path.join(self.dest, ".other.json.tmp-444"),
            os.path.join(self.dest, "onnx", ".config.json.tmp-555"),
        ]
        for path in stale_same + unrelated:
            with open(path, "wb") as handle:
                handle.write(b"partial")
        with LocalFileServer(self.fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 0)
            self.assertEqual(len(server.requests), 4)
        for path in stale_same:
            self.assertFalse(os.path.exists(path), path)
        for path in unrelated:
            self.assertTrue(os.path.exists(path), path)
        for name, content in self.contents.items():
            with open(os.path.join(self.dest, name), "rb") as handle:
                self.assertEqual(handle.read(), content)

    def test_fetch_deletes_file_on_sha_mismatch(self):
        bad_fixture = dict(self.fixture)
        wrong = b"WRONG" + b"x" * (len(self.contents["onnx/model.onnx"]) - 5)
        bad_fixture[f"/{MODEL_ID}/resolve/{REVISION}/onnx/model.onnx"] = wrong
        with LocalFileServer(bad_fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 1)
            self.assertFalse(
                os.path.exists(os.path.join(self.dest, "onnx/model.onnx"))
            )
            with open(
                os.path.join(self.dest, "fetch-report.json"), encoding="utf-8"
            ) as handle:
                report = json.load(handle)
            self.assertEqual(report["status"], "FAILED")
            self.assertEqual(report["files"][0]["status"], "failed")
            self.assertIn("sha256 mismatch", report["files"][0]["error"])
        for root, _dirs, files in os.walk(self.dest):
            for name in files:
                self.assertFalse(".tmp-" in name, name)

    def test_fetch_deletes_file_on_git_blob_mismatch(self):
        # Same byte length, different content: only the git blob id catches it.
        config = self.contents["config.json"]
        wrong_config = config[:-2] + b"X\n"
        self.assertEqual(len(wrong_config), len(config))
        bad_fixture = dict(self.fixture)
        bad_fixture[f"/{MODEL_ID}/resolve/{REVISION}/config.json"] = wrong_config
        with LocalFileServer(bad_fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 1)
            self.assertFalse(os.path.exists(os.path.join(self.dest, "config.json")))
            with open(
                os.path.join(self.dest, "fetch-report.json"), encoding="utf-8"
            ) as handle:
                report = json.load(handle)
            failed = [entry for entry in report["files"] if entry["status"] == "failed"]
            self.assertEqual(len(failed), 1)
            self.assertEqual(failed[0]["path"], "config.json")
            self.assertIn("git blob id mismatch", failed[0]["error"])

    def test_fetch_deletes_file_on_size_mismatch(self):
        self.manifest["files"]["onnx/model.onnx"]["bytes"] += 1
        with open(self.manifest_path, "w", encoding="utf-8") as handle:
            json.dump(self.manifest, handle)
        with LocalFileServer(self.fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 1)
            self.assertFalse(
                os.path.exists(os.path.join(self.dest, "onnx/model.onnx"))
            )
            with open(
                os.path.join(self.dest, "fetch-report.json"), encoding="utf-8"
            ) as handle:
                report = json.load(handle)
            self.assertIn("size mismatch", report["files"][0]["error"])

    def test_fetch_http_error_fails_cleanly(self):
        bad_fixture = dict(self.fixture)
        del bad_fixture[f"/{MODEL_ID}/resolve/{REVISION}/tokenizer.json"]
        with LocalFileServer(bad_fixture) as server:
            code = self._run(server)
            self.assertEqual(code, 1)
            self.assertFalse(
                os.path.exists(os.path.join(self.dest, "tokenizer.json"))
            )
            with open(
                os.path.join(self.dest, "fetch-report.json"), encoding="utf-8"
            ) as handle:
                report = json.load(handle)
            self.assertEqual(report["status"], "FAILED")
            failed = [entry for entry in report["files"] if entry["status"] == "failed"]
            self.assertEqual(failed[0]["path"], "tokenizer.json")

    def test_fetch_usage_and_manifest_errors(self):
        with LocalFileServer(self.fixture) as server:
            self.assertEqual(fetch_candidate.main([]), 2)
            self.assertEqual(
                fetch_candidate.main(
                    ["--candidate", "d9", "--dest", self.dest]
                ),
                2,
            )
            self.assertEqual(
                fetch_candidate.main(
                    [
                        "--candidate",
                        "d1",
                        "--manifest",
                        os.path.join(self.tmp.name, "missing.json"),
                        "--dest",
                        self.dest,
                        "--base-url",
                        server.base_url,
                    ]
                ),
                1,
            )
            self.assertEqual(server.requests, [])


if __name__ == "__main__":
    unittest.main()
