#!/usr/bin/env python3
"""Tests for candidates/regenerate.py using a synthetic candidate and store."""

from __future__ import annotations

import hashlib
import io
import json
import math
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES_DIR = os.path.dirname(_TESTS_DIR)
_LAB_DIR = os.path.dirname(_CANDIDATES_DIR)
for _subpath in (
    _CANDIDATES_DIR,
    os.path.join(_LAB_DIR, "eval"),
    os.path.join(_LAB_DIR, "store"),
    os.path.join(_LAB_DIR, "embedder"),
    os.path.join(_LAB_DIR, "retriever"),
):
    if _subpath not in sys.path:
        sys.path.insert(0, _subpath)

import regenerate  # noqa: E402
from onnx_candidate import NotRun  # noqa: E402
from retriever import load_query_vectors  # noqa: E402
from store import read_store, validate_record, write_store  # noqa: E402


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


def _pooling_config(pooling):
    config = {
        "pooling_mode_cls_token": False,
        "pooling_mode_mean_tokens": False,
        "pooling_mode_max_tokens": False,
        "pooling_mode_mean_sqrt_len_tokens": False,
        "pooling_mode_weightedmean_tokens": False,
        "pooling_mode_lasttoken": False,
    }
    config[
        "pooling_mode_cls_token" if pooling == "cls" else "pooling_mode_mean_tokens"
    ] = True
    return config


def _synthetic_vector(dim, seed):
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    raw = []
    while len(raw) < dim:
        for byte in digest:
            raw.append((byte - 127.5) / 127.5)
            if len(raw) == dim:
                break
        digest = hashlib.sha256(digest).digest()
    norm = math.sqrt(math.fsum(value * value for value in raw))
    return [float(f"{value / norm:.9g}") for value in raw]


class FakeQueryAdapter:
    def __init__(self, embedder):
        self._embedder = embedder

    def embed(self, text):
        return self._embedder.embed_query(text)


class FakeEmbedder:
    """Tiny deterministic embedder injected through the factory seam."""

    def __init__(
        self,
        manifest,
        model_dir,
        *,
        vector_variant="a",
        token_count_override=None,
        pooled_bad_texts=(),
        fail_embed_document=None,
        fail_embed_query=None,
        fail_exception=RuntimeError,
    ):
        self.manifest = manifest
        self.model_dir = model_dir
        self.model_id = manifest["model_id"]
        self.revision = manifest["revision"]
        self.dim = manifest["dim"]
        self.pooling = manifest["pooling"]
        self.max_tokens = manifest["max_tokens_limit"]
        self.query_prefix = manifest["query_prefix"]
        self.document_prefix = manifest["document_prefix"]
        self.vector_variant = vector_variant
        self.token_count_override = token_count_override or {}
        self.pooled_bad_texts = set(pooled_bad_texts)
        self.fail_embed_document = fail_embed_document
        self.fail_embed_query = fail_embed_query
        self.fail_exception = fail_exception
        self.count_calls = []
        self.pooled_checked = []
        self.embed_document_calls = []
        self.embed_query_calls = []

        self.verified_files = []
        files = manifest["files"]
        for name, entry in files.items():
            path = os.path.join(model_dir, name)
            with open(path, "rb") as handle:
                content = handle.read()
            self.verified_files.append(
                {
                    "path": name,
                    "bytes": len(content),
                    "sha256": _sha(content),
                    "expected_sha256": entry.get("sha256"),
                    "git_blob": entry.get("git_blob"),
                    "git_blob_computed": _git_blob(content)
                    if entry.get("sha256") is None
                    else None,
                    "git_blob_verified": True
                    if entry.get("sha256") is None
                    else None,
                }
            )
        with open(os.path.join(model_dir, manifest["weights_file"]), "rb") as handle:
            self.weights_sha256 = _sha(handle.read())
        with open(os.path.join(model_dir, manifest["tokenizer_file"]), "rb") as handle:
            self.tokenizer_sha256 = _sha(handle.read())

    def count_tokens(self, text):
        self.count_calls.append(text)
        if callable(self.token_count_override):
            return self.token_count_override(text)
        if isinstance(self.token_count_override, dict) and text in self.token_count_override:
            return self.token_count_override[text]
        return max(1, len(text))

    def _embed(self, full_text, kind):
        if kind == "document" and self.fail_embed_document is not None:
            if self.fail_embed_document is True or self.fail_embed_document == full_text:
                raise self.fail_exception("synthetic document embed failure")
        if kind == "query" and self.fail_embed_query is not None:
            if self.fail_embed_query is True or self.fail_embed_query == full_text:
                raise self.fail_exception("synthetic query embed failure")
        seed = f"{self.vector_variant}:{kind}:{full_text}"
        return _synthetic_vector(self.dim, seed)

    def embed_document(self, text):
        self.embed_document_calls.append(text)
        return self._embed(self.document_prefix + text, "document")

    def embed_query(self, text):
        self.embed_query_calls.append(text)
        return self._embed(self.query_prefix + text, "query")

    def query_adapter(self):
        return FakeQueryAdapter(self)

    def check_pooled_output(self, text):
        self.pooled_checked.append(text)
        if text in self.pooled_bad_texts:
            raise NotRun(
                "pooled_mismatch", f"fake pooled mismatch for {text!r}"
            )
        return None

    def runtime_info(self):
        return {
            "batch_size": 1,
            "intra_op_num_threads": 1,
            "inter_op_num_threads": 1,
            "providers": ["CPUExecutionProvider"],
            "versions": {
                "onnxruntime": "1.32.0",
                "tokenizers": "0.23.3",
                "numpy": "2.5.5",
            },
            "input_names": ["input_ids", "attention_mask"],
            "output_names": ["last_hidden_state"],
            "input_shapes": {"input_ids": [None, None]},
            "output_shapes": {"last_hidden_state": [None, None, self.dim]},
        }


class SimpleTensor:
    def __init__(self, name, shape):
        self.name = name
        self.shape = shape


class SimpleSession:
    """Session double used only by check_pre_run's graph checks."""

    def __init__(
        self,
        hidden=768,
        *,
        declare_last_hidden=True,
        last_hidden_shape=None,
        input_names=("input_ids", "attention_mask", "token_type_ids"),
    ):
        self._inputs = [SimpleTensor(name, [None, None]) for name in input_names]
        self._outputs = []
        if declare_last_hidden:
            shape = last_hidden_shape if last_hidden_shape is not None else [
                None,
                None,
                hidden,
            ]
            self._outputs.append(SimpleTensor("last_hidden_state", shape))

    def get_inputs(self):
        return self._inputs

    def get_outputs(self):
        return self._outputs


class SimpleEncoding:
    def __init__(self, ids):
        self.ids = ids
        self.attention_mask = [1] * len(ids)


class SimpleTokenizer:
    def __init__(self, variant=0):
        self.variant = variant
        self.no_truncation_calls = 0
        self.no_padding_calls = 0

    def no_truncation(self):
        self.no_truncation_calls += 1

    def no_padding(self):
        self.no_padding_calls += 1

    def encode(self, text, add_special_tokens=True):
        ids = [1] + [ord(ch) % 97 + 3 for ch in text] + [2]
        if self.variant:
            ids.append(self.variant)
        return SimpleEncoding(ids)


def _synthetic_baseline_store(store_dir):
    records = []
    for ordinal, (section_number, section_title, text) in enumerate(
        (
            (1, "One", "alpha chunk"),
            (1, "One", "beta chunk"),
            (2, "Two", "gamma chunk"),
        ),
        start=1,
    ):
        section_ordinal = ordinal if section_number == 1 else 1
        records.append(
            {
                "id": f"syn:{section_number:02d}:{section_ordinal:03d}",
                "source_id": "syn",
                "source": "synthetic.txt",
                "section": {"number": section_number, "title": section_title},
                "ordinal": section_ordinal,
                "line_start": ordinal,
                "line_end": ordinal,
                "text": text,
                "text_sha256": _sha(text.encode("utf-8")),
                "word_count": len(text.split()),
                "tokens": 2,
                "vector": [0.5, 0.5, 0.5, 0.5],
            }
        )
    # Fix ordinal for the second section's only chunk.
    records[2]["ordinal"] = 1
    records[2]["id"] = "syn:02:001"
    embedder_info = {
        "model_id": "baseline/model",
        "revision": "base-rev",
        "dim": 4,
        "pooling": "mean",
        "normalized": True,
        "tokenizer_sha256": "a" * 64,
        "weights_sha256": "b" * 64,
        "max_tokens": 8192,
    }
    write_store(store_dir, records, embedder_info)
    return store_dir, records


def _synthetic_seen_set():
    return {
        "test_set_id": "synthetic-seen",
        "questions": [
            {
                "id": "S01",
                "answerable": True,
                "question": "What is alpha?",
                "gold_passage": {
                    "chapter": 1,
                    "paragraph_in_chapter": 1,
                    "line_start": 1,
                    "line_end": 1,
                    "text": "alpha chunk",
                },
                "gold_chunk_id": "syn:01:001",
            },
            {
                "id": "S02",
                "answerable": True,
                "question": "What is beta?",
                "gold_passage": {
                    "chapter": 1,
                    "paragraph_in_chapter": 2,
                    "line_start": 2,
                    "line_end": 2,
                    "text": "beta chunk",
                },
                "gold_chunk_id": "syn:01:002",
            },
        ],
    }


def _build_fixture(
    tmp,
    *,
    dim=768,
    pooling="mean",
    config_hidden=None,
    pooling_config=None,
    comparison=False,
    query_prefix=None,
    document_prefix=None,
    max_tokens_limit=None,
):
    model_dir = os.path.join(tmp, "model")
    os.makedirs(model_dir, exist_ok=True)
    contents = {
        "onnx/model.onnx": b"synthetic-model-bytes",
        "tokenizer.json": b"synthetic-tokenizer-bytes",
        "config.json": json.dumps(
            {"hidden_size": dim if config_hidden is None else config_hidden}
        ).encode("utf-8"),
        "1_Pooling/config.json": json.dumps(
            _pooling_config(pooling) if pooling_config is None else pooling_config
        ).encode("utf-8"),
    }
    if comparison:
        contents["comparison-tokenizer.json"] = b"synthetic-comparison-tokenizer"
    files = {}
    for name, content in contents.items():
        path = os.path.join(model_dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(content)
        if name in ("onnx/model.onnx", "tokenizer.json", "comparison-tokenizer.json"):
            entry = {"sha256": _sha(content), "bytes": len(content)}
        else:
            # Null sha256: the manifest pins size + git blob instead, and the
            # run-log must record the computed sha256.
            entry = {
                "sha256": None,
                "bytes": len(content),
                "git_blob": _git_blob(content),
            }
        files[name] = entry
    manifest = {
        "format": "lab01-candidate-manifest/1",
        "model_id": "synthetic/candidate",
        "revision": "rev-syn",
        "license": "MIT",
        "dim": dim,
        "pooling": pooling,
        "query_prefix": (
            ("search_query: " if dim == 768 else "")
            if query_prefix is None
            else query_prefix
        ),
        "document_prefix": (
            ("search_document: " if dim == 768 else "")
            if document_prefix is None
            else document_prefix
        ),
        "max_tokens_limit": (
            (2048 if dim == 768 else 8192)
            if max_tokens_limit is None
            else max_tokens_limit
        ),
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
        "expected_hidden_size": dim,
    }
    if comparison:
        manifest["comparison_tokenizer_file"] = "comparison-tokenizer.json"
    manifest_path = os.path.join(tmp, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle)
    baseline_store, _records = _synthetic_baseline_store(
        os.path.join(tmp, "baseline.store")
    )
    return {
        "model_dir": model_dir,
        "manifest_path": manifest_path,
        "manifest": manifest,
        "baseline_store": baseline_store,
        "seen_set": _synthetic_seen_set(),
    }


def _run_main(fixture, out_dir, *, candidate="d1", fake_kwargs=None, **kwargs):
    captured = {}
    embedder_factory = kwargs.pop("embedder_factory", None)
    compare = kwargs.pop("compare", None)
    if embedder_factory is None:
        def embedder_factory(manifest, model_dir):
            embedder = FakeEmbedder(manifest, model_dir, **(fake_kwargs or {}))
            captured["embedder"] = embedder
            return embedder
    argv = [
        "--candidate",
        candidate,
        "--model-dir",
        fixture["model_dir"],
        "--out",
        out_dir,
        "--manifest",
        fixture["manifest_path"],
    ]
    if compare is not None:
        argv.extend(["--compare", compare])
    defaults = {
        "baseline_store_dir": fixture["baseline_store"],
        "seen_set": fixture["seen_set"],
        "wall_clock": lambda: 0.0,
        "resource_probe": lambda: {"self_kib": 100, "children_kib": 0},
        "session_factory": lambda weights, intra, inter, providers: SimpleSession(
            fixture["manifest"]["dim"],
            last_hidden_shape=[
                None,
                None,
                fixture["manifest"]["dim"],
            ],
        ),
    }
    defaults.update(kwargs)
    code = regenerate.main(
        argv,
        embedder_factory=embedder_factory,
        **defaults,
    )
    return code, captured.get("embedder")


class RegenerateRanTests(unittest.TestCase):
    def test_ran_writes_store_results_vectors_and_runlog(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            code, embedder = _run_main(fixture, out_dir)
            self.assertEqual(code, 0)
            self.assertIsNotNone(embedder)
            log_path = os.path.join(out_dir, "run-log.json")
            self.assertTrue(os.path.isfile(log_path))
            with open(log_path, encoding="utf-8") as handle:
                run_log = json.load(handle)
            self.assertEqual(run_log["status"], "RAN")
            self.assertIsNone(run_log["code"])
            self.assertIsNone(run_log["reason"])
            self.assertEqual(run_log["candidate"], "d1")
            self.assertEqual(run_log["model_id"], "synthetic/candidate")
            self.assertEqual(run_log["revision"], "rev-syn")
            self.assertEqual(run_log["batch_size"], 1)
            self.assertEqual(run_log["intra_op_num_threads"], 1)
            self.assertEqual(run_log["inter_op_num_threads"], 1)
            self.assertEqual(run_log["peak_rss_bytes"], 100 * 1024)
            self.assertEqual(run_log["wall_seconds"], 0.0)
            self.assertEqual(
                run_log["versions"],
                {
                    "onnxruntime": "1.32.0",
                    "tokenizers": "0.23.3",
                    "numpy": "2.5.5",
                },
            )
            verified = {entry["path"]: entry for entry in run_log["verified_files"]}
            self.assertEqual(len(verified), 4)
            for name in ("config.json", "1_Pooling/config.json"):
                with open(os.path.join(fixture["model_dir"], name), "rb") as handle:
                    content = handle.read()
                self.assertIsNone(verified[name]["expected_sha256"])
                self.assertEqual(verified[name]["sha256"], _sha(content))

            # Every output file is listed in output_sha256 with its true hash.
            for relative in (
                "store/manifest.json",
                "store/records.jsonl",
                "seen-results.json",
                "seen-query-vectors.jsonl",
            ):
                self.assertIn(relative, run_log["output_sha256"])
                with open(os.path.join(out_dir, relative), "rb") as handle:
                    self.assertEqual(
                        run_log["output_sha256"][relative], _sha(handle.read())
                    )

            # Store content and embedder_info.
            store_manifest, records = read_store(os.path.join(out_dir, "store"))
            self.assertEqual(store_manifest["vector_dim"], 768)
            self.assertEqual(store_manifest["embedder"], {
                "model_id": "synthetic/candidate",
                "revision": "rev-syn",
                "dim": 768,
                "pooling": "mean",
                "normalized": True,
                "tokenizer_sha256": embedder.tokenizer_sha256,
                "weights_sha256": embedder.weights_sha256,
                "max_tokens": 2048,
            })
            self.assertEqual(
                [record["id"] for record in records],
                ["syn:01:001", "syn:01:002", "syn:02:001"],
            )
            self.assertEqual(
                [record["text"] for record in records],
                ["alpha chunk", "beta chunk", "gamma chunk"],
            )
            self.assertEqual(
                [record["section"]["number"] for record in records], [1, 1, 2]
            )
            for record in records:
                self.assertEqual(len(record["vector"]), 768)
                self.assertAlmostEqual(
                    math.sqrt(math.fsum(x * x for x in record["vector"])),
                    1.0,
                    places=6,
                )
            # token counts were taken with the document prefix.
            self.assertIn(
                "search_document: alpha chunk", embedder.count_calls
            )
            self.assertEqual(embedder.pooled_checked, ["alpha chunk", "beta chunk", "gamma chunk"])

            # Seen results and query vectors.
            with open(
                os.path.join(out_dir, "seen-results.json"), encoding="utf-8"
            ) as handle:
                results = json.load(handle)
            self.assertEqual(results["format"], "lab01-wp4b-setresults/1")
            self.assertEqual(results["test_set_id"], "synthetic-seen")
            self.assertEqual(results["k"], 4)
            self.assertEqual(results["display_k"], 20)
            self.assertEqual(
                [q["id"] for q in results["questions"]], ["S01", "S02"]
            )
            self.assertEqual(results["meta"]["candidate"], "d1")
            vectors = load_query_vectors(
                os.path.join(out_dir, "seen-query-vectors.jsonl")
            )
            self.assertEqual(
                set(vectors), {"What is alpha?", "What is beta?"}
            )
            for question in ("What is alpha?", "What is beta?"):
                expected = embedder.embed_query(question)
                self.assertEqual(vectors[question], expected)

    def test_refusal_when_out_already_has_run_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            os.makedirs(out_dir)
            sentinel_path = os.path.join(out_dir, "run-log.json")
            with open(sentinel_path, "w", encoding="utf-8") as handle:
                handle.write("sentinel")
            called = []

            def factory(manifest, model_dir):
                called.append(True)
                raise AssertionError("must refuse before loading model")

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = regenerate.main(
                    [
                        "--candidate",
                        "d1",
                        "--model-dir",
                        fixture["model_dir"],
                        "--out",
                        out_dir,
                        "--manifest",
                        fixture["manifest_path"],
                    ],
                    embedder_factory=factory,
                    baseline_store_dir=fixture["baseline_store"],
                    seen_set=fixture["seen_set"],
                )
            self.assertEqual(code, 5)
            self.assertEqual(called, [])
            with open(sentinel_path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "sentinel")
            self.assertFalse(os.path.exists(os.path.join(out_dir, "store")))

    def test_store_tokens_are_unprefixed_while_limit_uses_prefix(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            code, embedder = _run_main(fixture, out_dir)
            self.assertEqual(code, 0)
            store_manifest, records = read_store(os.path.join(out_dir, "store"))
            prefix = fixture["manifest"]["document_prefix"]
            expected_tokens = [
                embedder.count_tokens(record["text"]) for record in records
            ]
            self.assertEqual(
                [record["tokens"] for record in records], expected_tokens
            )
            self.assertEqual(
                expected_tokens, [len(record["text"]) for record in records]
            )
            for record in records:
                prefixed = embedder.count_tokens(prefix + record["text"])
                self.assertEqual(
                    record["tokens"], embedder.count_tokens(record["text"])
                )
                self.assertNotEqual(record["tokens"], prefixed)
                self.assertEqual(
                    validate_record(
                        record,
                        store_manifest["vector_dim"],
                        store_manifest["embedder"]["max_tokens"],
                    ),
                    [],
                )
                self.assertLessEqual(
                    record["tokens"], store_manifest["embedder"]["max_tokens"]
                )
            self.assertEqual(
                store_manifest["max_tokens_observed"], max(expected_tokens)
            )
            self.assertIn("search_document: alpha chunk", embedder.count_calls)
            self.assertIn("alpha chunk", embedder.count_calls)

    def test_token_limit_still_enforced_on_prefixed_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            # "search_document: alpha chunk" has 28 characters (> 20), while
            # the unprefixed "alpha chunk" has 11 (<= 20).
            fixture = _build_fixture(tmp, max_tokens_limit=20)
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _embedder = _run_main(fixture, out_dir)
            self.assertEqual(code, 6)
            with open(
                os.path.join(out_dir, "run-log.json"), encoding="utf-8"
            ) as handle:
                run_log = json.load(handle)
            self.assertEqual(run_log["status"], "NOT_RUN")
            self.assertEqual(run_log["code"], "token_limit")
            self.assertFalse(os.path.exists(os.path.join(out_dir, "store")))

    def test_refusal_when_out_has_stale_outputs(self):
        stale_names = (
            "store",
            "seen-results.json",
            "seen-query-vectors.jsonl",
            "run-log.json",
        )
        for stale_name in stale_names:
            with self.subTest(stale=stale_name), tempfile.TemporaryDirectory() as tmp:
                fixture = _build_fixture(tmp)
                out_dir = os.path.join(tmp, "out")
                os.makedirs(out_dir)
                stale_path = os.path.join(out_dir, stale_name)
                if stale_name == "store":
                    os.makedirs(stale_path)
                    sentinel_path = os.path.join(stale_path, "partial.txt")
                else:
                    sentinel_path = stale_path
                with open(sentinel_path, "w", encoding="utf-8") as handle:
                    handle.write("sentinel")
                called = []

                def factory(manifest, model_dir):
                    called.append(True)
                    raise AssertionError("must refuse before loading model")

                stderr = io.StringIO()
                with redirect_stderr(stderr):
                    code = regenerate.main(
                        [
                            "--candidate",
                            "d1",
                            "--model-dir",
                            fixture["model_dir"],
                            "--out",
                            out_dir,
                            "--manifest",
                            fixture["manifest_path"],
                        ],
                        embedder_factory=factory,
                        baseline_store_dir=fixture["baseline_store"],
                        seen_set=fixture["seen_set"],
                    )
                self.assertEqual(code, 5)
                self.assertEqual(called, [])
                self.assertIn("REFUSAL", stderr.getvalue())
                with open(sentinel_path, encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), "sentinel")
                self.assertFalse(
                    os.path.exists(os.path.join(out_dir, "store", "manifest.json"))
                )

    def test_fresh_empty_out_dir_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            os.makedirs(out_dir)
            code, _embedder = _run_main(fixture, out_dir)
            self.assertEqual(code, 0)
            self.assertTrue(
                os.path.isfile(os.path.join(out_dir, "run-log.json"))
            )

    def test_ordinary_load_and_run_errors_exit_3_no_not_run_log(self):
        for error_type in (OSError, RuntimeError):
            with tempfile.TemporaryDirectory() as tmp:
                fixture = _build_fixture(tmp)
                out_dir = os.path.join(tmp, "load-fail")

                def failing_factory(manifest, model_dir, _error_type=error_type):
                    raise _error_type("synthetic embedder load failure")

                stderr = io.StringIO()
                with self.subTest(stage="embedder_load", error_type=error_type.__name__):
                    with redirect_stderr(stderr):
                        code, _embedder = _run_main(
                            fixture, out_dir, embedder_factory=failing_factory
                        )
                self.assertEqual(code, 3)
                self.assertIn("Traceback", stderr.getvalue())
                self.assertFalse(
                    os.path.exists(os.path.join(out_dir, "run-log.json"))
                )
                self.assertFalse(os.path.exists(os.path.join(out_dir, "store")))
            with tempfile.TemporaryDirectory() as tmp:
                fixture = _build_fixture(tmp)
                out_dir = os.path.join(tmp, "session-fail")

                def failing_session_factory(
                    weights, intra, inter, providers, _error_type=error_type
                ):
                    raise _error_type("synthetic session load failure")

                stderr = io.StringIO()
                with self.subTest(
                    stage="session_load", error_type=error_type.__name__
                ):
                    with redirect_stderr(stderr):
                        code, _embedder = _run_main(
                            fixture,
                            out_dir,
                            session_factory=failing_session_factory,
                        )
                self.assertEqual(code, 3)
                self.assertIn("Traceback", stderr.getvalue())
                self.assertFalse(
                    os.path.exists(os.path.join(out_dir, "run-log.json"))
                )
                self.assertFalse(os.path.exists(os.path.join(out_dir, "store")))
            for stage, flag in (
                ("document_run", "fail_embed_document"),
                ("query_run", "fail_embed_query"),
            ):
                with tempfile.TemporaryDirectory() as tmp, self.subTest(
                    stage=stage, error_type=error_type.__name__
                ):
                    fixture = _build_fixture(tmp)
                    out_dir = os.path.join(tmp, stage)
                    stderr = io.StringIO()
                    with redirect_stderr(stderr):
                        code, _embedder = _run_main(
                            fixture,
                            out_dir,
                            fake_kwargs={
                                flag: True,
                                "fail_exception": error_type,
                            },
                        )
                    self.assertEqual(code, 3)
                    self.assertIn("Traceback", stderr.getvalue())
                    log_path = os.path.join(out_dir, "run-log.json")
                    self.assertFalse(os.path.exists(log_path))

    def test_error_exit_3_has_no_run_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = regenerate.main(
                    [
                        "--candidate",
                        "d1",
                        "--model-dir",
                        fixture["model_dir"],
                        "--out",
                        out_dir,
                        "--manifest",
                        fixture["manifest_path"],
                    ],
                    baseline_store_dir=os.path.join(tmp, "missing.store"),
                    seen_set=fixture["seen_set"],
                    wall_clock=lambda: 0.0,
                    resource_probe=lambda: {"self_kib": 1, "children_kib": 0},
                )
            self.assertEqual(code, 3)
            self.assertIn("Traceback", stderr.getvalue())
            self.assertFalse(
                os.path.exists(os.path.join(out_dir, "run-log.json"))
            )

        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out2")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _embedder = _run_main(
                    fixture,
                    out_dir,
                    fake_kwargs={"fail_embed_document": True},
                )
            self.assertEqual(code, 3)
            self.assertIn("Traceback", stderr.getvalue())
            self.assertFalse(
                os.path.exists(os.path.join(out_dir, "run-log.json"))
            )


class RegenerateNotRunTests(unittest.TestCase):
    def _assert_not_run(self, out_dir, code, expected_code, *, outputs_kept=False):
        self.assertEqual(code, 6)
        log_path = os.path.join(out_dir, "run-log.json")
        self.assertTrue(os.path.isfile(log_path))
        with open(log_path, encoding="utf-8") as handle:
            run_log = json.load(handle)
        self.assertEqual(run_log["status"], "NOT_RUN")
        self.assertEqual(run_log["code"], expected_code)
        self.assertTrue(isinstance(run_log["reason"], str) and run_log["reason"])
        if not outputs_kept:
            self.assertFalse(os.path.exists(os.path.join(out_dir, "store")))
            self.assertFalse(
                os.path.exists(os.path.join(out_dir, "seen-results.json"))
            )
            self.assertFalse(
                os.path.exists(os.path.join(out_dir, "seen-query-vectors.jsonl"))
            )
        else:
            self.assertTrue(
                os.path.isfile(os.path.join(out_dir, "store", "manifest.json"))
            )
            self.assertTrue(
                os.path.isfile(os.path.join(out_dir, "seen-results.json"))
            )
            self.assertTrue(
                os.path.isfile(os.path.join(out_dir, "seen-query-vectors.jsonl"))
            )
            self.assertTrue(run_log["output_sha256"])
        return run_log

    def test_not_run_hidden_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp, config_hidden=512)
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _ = _run_main(fixture, out_dir)
            self._assert_not_run(out_dir, code, "hidden_size")

    def test_not_run_pooling_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = _pooling_config("mean")
            bad["pooling_mode_cls_token"] = True
            fixture = _build_fixture(tmp, pooling_config=bad)
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _ = _run_main(fixture, out_dir)
            self._assert_not_run(out_dir, code, "pooling_config")

    def test_not_run_graph_output_shape_and_unsupported_input(self):
        cases = [
            (
                "output_missing",
                SimpleSession(768, declare_last_hidden=False),
            ),
            (
                "output_shape",
                SimpleSession(768, last_hidden_shape=[None, None, 512]),
            ),
            (
                "unsupported_input",
                SimpleSession(
                    768,
                    input_names=("input_ids", "attention_mask", "position_ids"),
                ),
            ),
        ]
        for expected_code, session in cases:
            with tempfile.TemporaryDirectory() as tmp:
                fixture = _build_fixture(tmp)
                out_dir = os.path.join(tmp, "out")
                stderr = io.StringIO()
                with self.subTest(code=expected_code):
                    with redirect_stderr(stderr):
                        code, _ = _run_main(
                            fixture,
                            out_dir,
                            session_factory=lambda w, i, o, p, s=session: s,
                        )
                    self._assert_not_run(out_dir, code, expected_code)

    def test_not_run_tokenizer_ids_differ(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(
                tmp, dim=1024, pooling="cls", comparison=True
            )
            out_dir = os.path.join(tmp, "out")

            def tokenizer_factory(path):
                if path.endswith("comparison-tokenizer.json"):
                    return SimpleTokenizer(variant=77)
                return SimpleTokenizer()

            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _ = _run_main(
                    fixture,
                    out_dir,
                    tokenizer_factory=tokenizer_factory,
                )
            self._assert_not_run(out_dir, code, "tokenizer_ids_differ")

    def test_not_run_sha256_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            # Corrupt the model file after the manifest pinned its sha256.
            with open(
                os.path.join(fixture["model_dir"], "onnx/model.onnx"), "ab"
            ) as handle:
                handle.write(b"corrupt")
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = regenerate.main(
                    [
                        "--candidate",
                        "d1",
                        "--model-dir",
                        fixture["model_dir"],
                        "--out",
                        out_dir,
                        "--manifest",
                        fixture["manifest_path"],
                    ],
                    baseline_store_dir=fixture["baseline_store"],
                    seen_set=fixture["seen_set"],
                    wall_clock=lambda: 0.0,
                    resource_probe=lambda: {"self_kib": 1, "children_kib": 0},
                )
            self._assert_not_run(out_dir, code, "sha256_mismatch")

    def test_not_run_token_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _ = _run_main(
                    fixture,
                    out_dir,
                    fake_kwargs={
                        "token_count_override": lambda text: 9999
                        if "alpha" in text
                        else len(text)
                    },
                )
            self._assert_not_run(out_dir, code, "token_limit")

    def test_not_run_pooled_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            out_dir = os.path.join(tmp, "out")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _ = _run_main(
                    fixture,
                    out_dir,
                    fake_kwargs={"pooled_bad_texts": {"beta chunk"}},
                )
            self._assert_not_run(out_dir, code, "pooled_mismatch")

    def test_not_run_ceilings_keep_outputs(self):
        cases = [
            (
                "ceiling_rss",
                {"self_kib": 8 * 1024 * 1024 + 1, "children_kib": 0},
                lambda: 0.0,
            ),
            (
                "ceiling_wall",
                {"self_kib": 100, "children_kib": 0},
                iter([0.0, 1801.0]).__next__,
            ),
            (
                "concurrent_children",
                {"self_kib": 100, "children_kib": 200},
                lambda: 0.0,
            ),
        ]
        for expected_code, probe, clock in cases:
            with tempfile.TemporaryDirectory() as tmp:
                fixture = _build_fixture(tmp)
                out_dir = os.path.join(tmp, "out")
                stderr = io.StringIO()
                with self.subTest(code=expected_code):
                    with redirect_stderr(stderr):
                        code, _ = _run_main(
                            fixture,
                            out_dir,
                            resource_probe=lambda p=probe: p,
                            wall_clock=clock,
                        )
                    run_log = self._assert_not_run(
                        out_dir, code, expected_code, outputs_kept=True
                    )
                    self.assertIn(
                        "store/records.jsonl", run_log["output_sha256"]
                    )


class RegenerateCompareTests(unittest.TestCase):
    def _snapshot(self, directory):
        snapshot = {}
        for root, _dirs, files in os.walk(directory):
            for name in files:
                path = os.path.join(root, name)
                relative = os.path.relpath(path, directory)
                with open(path, "rb") as handle:
                    snapshot[relative] = handle.read()
        return snapshot

    def _committed_run(self, fixture, committed_dir):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code, _ = _run_main(fixture, committed_dir)
        self.assertEqual(code, 0)

    def test_compare_pass_and_never_writes_committed_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            committed = os.path.join(tmp, "committed")
            self._committed_run(fixture, committed)
            snapshot = self._snapshot(committed)

            out_dir = os.path.join(tmp, "compare-pass")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code, _ = _run_main(
                    fixture, out_dir, compare=committed
                )
            self.assertEqual(code, 0)
            output = stdout.getvalue()
            self.assertIn("PASS chunk vectors", output)
            self.assertIn("PASS seen ranking", output)
            self.assertNotIn("FAIL", output)
            self.assertEqual(self._snapshot(committed), snapshot)
            self.assertTrue(
                os.path.isfile(os.path.join(out_dir, "run-log.json"))
            )

    def test_compare_fail_on_changed_ranking(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            committed = os.path.join(tmp, "committed")
            self._committed_run(fixture, committed)
            bad = os.path.join(tmp, "committed-bad-ranking")
            import shutil

            shutil.copytree(committed, bad)
            results_path = os.path.join(bad, "seen-results.json")
            with open(results_path, encoding="utf-8") as handle:
                results = json.load(handle)
            ranking = results["questions"][0]["ranking"]
            self.assertGreaterEqual(len(ranking), 2)
            ranking[0], ranking[1] = ranking[1], ranking[0]
            for rank, entry in enumerate(ranking, start=1):
                entry["rank"] = rank
            with open(results_path, "w", encoding="utf-8") as handle:
                json.dump(results, handle)

            out_dir = os.path.join(tmp, "compare-fail-ranking")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code, _ = _run_main(fixture, out_dir, compare=bad)
            self.assertEqual(code, 1)
            self.assertIn("FAIL seen ranking", stdout.getvalue())

    def test_compare_fail_on_changed_vector(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            committed = os.path.join(tmp, "committed")
            self._committed_run(fixture, committed)
            bad = os.path.join(tmp, "committed-bad-vector")
            import shutil

            shutil.copytree(committed, bad)
            store_dir = os.path.join(bad, "store")
            manifest, records = read_store(store_dir)
            records[0]["vector"] = [-value for value in records[0]["vector"]]
            write_store(store_dir, records, manifest["embedder"])

            out_dir = os.path.join(tmp, "compare-fail-vector")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code, _ = _run_main(fixture, out_dir, compare=bad)
            self.assertEqual(code, 1)
            self.assertIn("FAIL chunk vectors", stdout.getvalue())
            self.assertIn("cosine", stdout.getvalue())

    def test_compare_requires_empty_out_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = _build_fixture(tmp)
            committed = os.path.join(tmp, "committed")
            self._committed_run(fixture, committed)
            out_dir = os.path.join(tmp, "nonempty")
            os.makedirs(out_dir)
            with open(os.path.join(out_dir, "keep.txt"), "w", encoding="utf-8") as handle:
                handle.write("keep")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code, _ = _run_main(fixture, out_dir, compare=committed)
            self.assertEqual(code, 2)
            with open(os.path.join(out_dir, "keep.txt"), encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "keep")
            self.assertFalse(
                os.path.exists(os.path.join(out_dir, "run-log.json"))
            )


if __name__ == "__main__":
    unittest.main()
