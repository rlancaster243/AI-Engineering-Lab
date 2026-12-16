#!/usr/bin/env python3
"""Tests for candidates/onnx_candidate.py (interface I3), using fakes only."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_CANDIDATES_DIR = os.path.dirname(_TESTS_DIR)
_LAB_DIR = os.path.dirname(_CANDIDATES_DIR)
if _CANDIDATES_DIR not in sys.path:
    sys.path.insert(0, _CANDIDATES_DIR)

import onnx_candidate  # noqa: E402
from onnx_candidate import NotRun  # noqa: E402

HAS_NUMPY = importlib.util.find_spec("numpy") is not None


def _get_numpy(testcase):
    if not HAS_NUMPY:
        testcase.skipTest("numpy is not installed")
    import numpy as np
    return np


def _git_blob_id(content: bytes) -> str:
    header = f"blob {len(content)}\0".encode("ascii")
    return hashlib.sha1(header + content).hexdigest()


def _sha(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _base_manifest(dim=768, pooling="mean", **overrides):
    files = {
        "onnx/model.onnx": {"sha256": "1" * 64, "bytes": 10},
        "tokenizer.json": {"sha256": "2" * 64, "bytes": 10},
        "config.json": {"sha256": "3" * 64, "bytes": 10},
        "1_Pooling/config.json": {"sha256": "4" * 64, "bytes": 10},
    }
    manifest = {
        "format": "lab01-candidate-manifest/1",
        "model_id": "synthetic/model",
        "revision": "rev1",
        "license": "MIT",
        "dim": dim,
        "pooling": pooling,
        "query_prefix": "search_query: " if dim == 768 else "",
        "document_prefix": "search_document: " if dim == 768 else "",
        "max_tokens_limit": 2048 if dim == 768 else 8192,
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
    manifest.update(overrides)
    return manifest


def _pooling_config(pooling="mean", extra=None):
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
    if extra:
        config.update(extra)
    return config


def _create_candidate(
    tmp,
    *,
    dim=768,
    pooling="mean",
    query_prefix=None,
    document_prefix=None,
    max_tokens_limit=None,
    config_hidden=None,
    pooling_config=None,
    comparison=False,
    file_modes=None,
    extra_manifest=None,
):
    """Write synthetic model files and a valid manifest into ``tmp``."""
    model_dir = os.path.join(tmp, "model")
    os.makedirs(model_dir, exist_ok=True)
    contents = {
        "onnx/model.onnx": b"synthetic-weights",
        "tokenizer.json": b"synthetic-tokenizer",
        "config.json": json.dumps(
            {"hidden_size": dim if config_hidden is None else config_hidden}
        ).encode("utf-8"),
        "1_Pooling/config.json": json.dumps(
            _pooling_config(pooling) if pooling_config is None else pooling_config
        ).encode("utf-8"),
    }
    if comparison:
        contents["comparison-tokenizer.json"] = b"synthetic-tokenizer-root"
    files = {}
    for name, content in contents.items():
        path = os.path.join(model_dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(content)
        mode = (file_modes or {}).get(name, "sha")
        if mode == "sha":
            entry = {"sha256": _sha(content), "bytes": len(content)}
        elif mode == "git":
            entry = {
                "sha256": None,
                "bytes": len(content),
                "git_blob": _git_blob_id(content),
            }
        elif mode == "none":
            entry = {"sha256": None, "bytes": None, "git_blob": None}
        elif isinstance(mode, dict):
            entry = mode
        else:
            raise AssertionError(f"unknown file mode {mode!r}")
        files[name] = entry
    manifest = _base_manifest(dim=dim, pooling=pooling)
    manifest["files"] = files
    if query_prefix is not None:
        manifest["query_prefix"] = query_prefix
    if document_prefix is not None:
        manifest["document_prefix"] = document_prefix
    if max_tokens_limit is not None:
        manifest["max_tokens_limit"] = max_tokens_limit
    if comparison:
        manifest["comparison_tokenizer_file"] = "comparison-tokenizer.json"
    if extra_manifest:
        manifest.update(extra_manifest)
    manifest_path = os.path.join(tmp, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle)
    return manifest_path, model_dir, manifest


class FakeEncoding:
    def __init__(self, ids, mask):
        self.ids = list(ids)
        self.attention_mask = list(mask)


class FakeTokenizer:
    """Small tokenizer with deterministic ids and configurable mask/variant."""

    def __init__(self, *, mask=None, variant=0, ids_func=None):
        self.encode_calls = []
        self.no_truncation_calls = 0
        self.no_padding_calls = 0
        self._mask = mask
        self._variant = variant
        self._ids_func = ids_func

    def no_truncation(self):
        self.no_truncation_calls += 1

    def no_padding(self):
        self.no_padding_calls += 1

    def encode(self, text, add_special_tokens=True):
        self.encode_calls.append(
            {"text": text, "add_special_tokens": add_special_tokens}
        )
        if self._ids_func is not None:
            ids = list(self._ids_func(text, add_special_tokens))
        else:
            body = [ord(ch) % 97 + 3 for ch in text] if add_special_tokens else [
                ord(ch) % 97 + 3 for ch in text
            ]
            ids = ([1] + body + [2]) if add_special_tokens else body
        if self._variant:
            ids = ids + [self._variant]
        if self._mask is None:
            mask = [1] * len(ids)
        else:
            mask = list(self._mask)
            if len(mask) < len(ids):
                mask = mask + [1] * (len(ids) - len(mask))
            mask = mask[: len(ids)]
        return FakeEncoding(ids, mask)


class FakeTensor:
    def __init__(self, name, shape):
        self.name = name
        self.shape = shape


class FakeOptions:
    def __init__(self, intra=1, inter=1):
        self.intra_op_num_threads = intra
        self.inter_op_num_threads = inter


def _fake_hidden(np, ids, hidden):
    """Deterministic [1, tokens, hidden] array used by FakeSession and tests."""
    tokens = len(ids)
    ids_col = np.asarray(ids, dtype=np.float64)[:, None]
    positions = np.arange(1, tokens + 1, dtype=np.float64)[:, None]
    dims = np.arange(hidden, dtype=np.float64)[None, :]
    values = (ids_col % 13 + 1) * ((dims % 7) + 1) * positions * 0.01
    return values[None, :, :]


def _fake_embedding(np, ids, attention, hidden, pooling):
    hidden_matrix = _fake_hidden(np, ids, hidden)[0]
    if pooling == "mean":
        mask = np.asarray(attention, dtype=np.float64)
        pooled = (hidden_matrix * mask[:, None]).sum(axis=0) / float(mask.sum())
    else:
        pooled = hidden_matrix[0]
    norm = float(np.sqrt(np.sum(pooled * pooled)))
    return pooled / norm


class FakeSession:
    def __init__(
        self,
        np,
        *,
        hidden=768,
        pooling="mean",
        input_names=("input_ids", "attention_mask", "token_type_ids"),
        extra_names=(),
        extra_output_mode="match",
        runtime_last_mode="ok",
        options_intra=1,
        options_inter=1,
        providers=("CPUExecutionProvider",),
        declare_last_hidden=True,
        last_hidden_shape=None,
        run_error=None,
    ):
        self.np = np
        self.run_error = run_error
        self.hidden = hidden
        self.pooling = pooling
        self.extra_output_mode = extra_output_mode
        self.runtime_last_mode = runtime_last_mode
        self._inputs = [
            FakeTensor(name, [None, None]) for name in input_names
        ]
        declared = last_hidden_shape if last_hidden_shape is not None else [
            None,
            None,
            hidden,
        ]
        self._outputs = []
        if declare_last_hidden:
            self._outputs.append(FakeTensor("last_hidden_state", declared))
        for name in extra_names:
            self._outputs.append(FakeTensor(name, [None, hidden]))
        self._options = FakeOptions(options_intra, options_inter)
        self._providers = list(providers)
        self.run_calls = []

    def get_inputs(self):
        return self._inputs

    def get_outputs(self):
        return self._outputs

    def get_session_options(self):
        return self._options

    def get_providers(self):
        return self._providers

    def run(self, output_names, feeds):
        if self.run_error is not None:
            raise self.run_error
        np = self.np
        ids_flat = np.asarray(feeds["input_ids"]).reshape(-1)
        ids = [int(value) for value in ids_flat]
        if "attention_mask" in feeds:
            attention = [int(value) for value in np.asarray(feeds["attention_mask"]).reshape(-1)]
        else:
            attention = [1] * len(ids)
        self.run_calls.append(
            {
                "output_names": list(output_names),
                "feeds": {
                    key: np.asarray(value).shape for key, value in feeds.items()
                },
            }
        )
        hidden = _fake_hidden(np, ids, self.hidden)
        if self.runtime_last_mode == "wrong_dim":
            hidden = hidden[:, :, : self.hidden - 1]
        elif self.runtime_last_mode == "rank2":
            hidden = hidden[0]

        outputs = {}
        for name in output_names:
            if name == "last_hidden_state":
                outputs[name] = hidden
                continue
            normed = _fake_embedding(
                np, ids, attention, self.hidden, self.pooling
            )
            if self.extra_output_mode == "match":
                outputs[name] = normed.reshape(1, self.hidden)
            elif self.extra_output_mode == "mismatch":
                outputs[name] = (-normed).reshape(1, self.hidden)
            elif self.extra_output_mode == "shape":
                outputs[name] = np.zeros((1, 1, self.hidden), dtype=np.float64)
            else:
                outputs[name] = np.zeros((1, self.hidden), dtype=np.float64)
        return [outputs.get(name, hidden) for name in output_names]


class RecordingSessionFactory:
    def __init__(self, session):
        self.session = session
        self.calls = []

    def __call__(self, weights_path, intra, inter, providers):
        self.calls.append(
            {
                "weights_path": weights_path,
                "intra": intra,
                "inter": inter,
                "providers": list(providers),
            }
        )
        return self.session


class ManifestAndPreRunTests(unittest.TestCase):
    def test_real_manifests_match_pre_registration(self):
        def assert_small_sha256(entry, label):
            digest = entry.get("sha256")
            self.assertIsInstance(digest, str, label)
            self.assertEqual(len(digest), 64, label)
            self.assertTrue(
                all(char in "0123456789abcdef" for char in digest),
                f"{label} sha256 is not lowercase hex: {digest!r}",
            )
            blob = entry.get("git_blob")
            if blob is not None:
                # When a git_blob id is pinned the manifest must carry a
                # consistent entry: a 64-hex sha256, a 40-hex blob id and a
                # pinned byte size.
                self.assertIsInstance(blob, str, label)
                self.assertEqual(len(blob), 40, label)
                self.assertTrue(
                    all(char in "0123456789abcdef" for char in blob),
                    f"{label} git_blob is not lowercase hex: {blob!r}",
                )
                self.assertIsInstance(entry.get("bytes"), int, label)
                self.assertGreaterEqual(entry.get("bytes"), 0, label)

        d1 = onnx_candidate.load_manifest(
            os.path.join(_LAB_DIR, "candidates", "manifests", "d1-nomic-embed-text-v1.5.json")
        )
        self.assertEqual(d1["model_id"], "nomic-ai/nomic-embed-text-v1.5")
        self.assertEqual(
            d1["revision"], "e9b6763023c676ca8431644204f50c2b100d9aab"
        )
        self.assertEqual(d1["dim"], 768)
        self.assertEqual(d1["pooling"], "mean")
        self.assertEqual(d1["query_prefix"], "search_query: ")
        self.assertEqual(d1["document_prefix"], "search_document: ")
        self.assertEqual(d1["max_tokens_limit"], 2048)
        self.assertEqual(
            set(d1["files"]),
            {
                "onnx/model.onnx",
                "tokenizer.json",
                "config.json",
                "1_Pooling/config.json",
            },
        )
        self.assertEqual(
            d1["files"]["onnx/model.onnx"]["sha256"],
            "147d5aa88c2101237358e17796cf3a227cead1ec304ec34b465bb08e9d952965",
        )
        self.assertEqual(d1["files"]["onnx/model.onnx"]["bytes"], 547310275)
        self.assertEqual(
            d1["files"]["tokenizer.json"]["sha256"],
            "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
        )
        self.assertEqual(d1["files"]["tokenizer.json"]["bytes"], 711396)
        self.assertEqual(
            d1["files"]["config.json"]["git_blob"],
            "785a8d58b3e2c47f9709d7ac87759a6ac96a106f",
        )
        self.assertEqual(d1["files"]["config.json"]["bytes"], 2538)
        assert_small_sha256(d1["files"]["config.json"], "d1 config.json")
        assert_small_sha256(
            d1["files"]["1_Pooling/config.json"], "d1 1_Pooling/config.json"
        )
        self.assertNotIn("comparison_tokenizer_file", d1)

        d2 = onnx_candidate.load_manifest(
            os.path.join(_LAB_DIR, "candidates", "manifests", "d2-bge-m3.json")
        )
        self.assertEqual(d2["model_id"], "BAAI/bge-m3")
        self.assertEqual(
            d2["revision"], "5617a9f61b028005a4858fdac845db406aefb181"
        )
        self.assertEqual(d2["dim"], 1024)
        self.assertEqual(d2["pooling"], "cls")
        self.assertEqual(d2["query_prefix"], "")
        self.assertEqual(d2["document_prefix"], "")
        self.assertEqual(d2["max_tokens_limit"], 8192)
        self.assertEqual(
            set(d2["files"]),
            {
                "onnx/model.onnx",
                "onnx/model.onnx_data",
                "onnx/Constant_7_attr__value",
                "onnx/tokenizer.json",
                "tokenizer.json",
                "config.json",
                "1_Pooling/config.json",
            },
        )
        self.assertEqual(
            d2["files"]["onnx/model.onnx_data"]["sha256"],
            "1eebfb28493f67bba03ce0ef64bfdc7fc5a3bd9d7493f818bb1d78cd798416b4",
        )
        self.assertEqual(d2["files"]["onnx/model.onnx_data"]["bytes"], 2266820608)
        self.assertEqual(
            d2["files"]["onnx/Constant_7_attr__value"]["git_blob"],
            "3cdc05e5f550d8bd136f28efcea0ad5e6b4169c8",
        )
        self.assertEqual(d2["files"]["onnx/Constant_7_attr__value"]["bytes"], 65552)
        assert_small_sha256(
            d2["files"]["onnx/Constant_7_attr__value"],
            "d2 onnx/Constant_7_attr__value",
        )
        assert_small_sha256(d2["files"]["config.json"], "d2 config.json")
        assert_small_sha256(
            d2["files"]["1_Pooling/config.json"], "d2 1_Pooling/config.json"
        )
        self.assertEqual(
            d2["files"]["onnx/tokenizer.json"]["sha256"],
            "6710678b12670bc442b99edc952c4d996ae309a7020c1fa0096dd245c2faf790",
        )
        self.assertEqual(
            d2["files"]["tokenizer.json"]["sha256"],
            "21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08",
        )
        self.assertEqual(d2["comparison_tokenizer_file"], "tokenizer.json")
        self.assertEqual(d2["tokenizer_file"], "onnx/tokenizer.json")
        self.assertEqual(d2["weights_file"], "onnx/model.onnx")

    def test_manifest_validation_rejects_bad_manifests(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "manifest.json")
            valid = _base_manifest()
            mutations = [
                {"format": "wrong"},
                {"dim": 512},
                {"pooling": "max"},
                {"onnx_output": "sentence_embedding"},
                {"runtime": {"onnxruntime": "0.0", "tokenizers": "0.23.3", "numpy": "2.5.5"}},
                {"intra_op_num_threads": 2},
                {"batch_size": 2},
                {"expected_hidden_size": 1024},
                {"weights_file": "missing.onnx"},
                {"max_tokens_limit": 0},
            ]
            for index, change in enumerate(mutations):
                manifest = json.loads(json.dumps(valid))
                manifest.update(change)
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(manifest, handle)
                with self.subTest(index=index, change=change):
                    with self.assertRaises(ValueError):
                        onnx_candidate.load_manifest(path)
            bad_files = [
                {"config.json": {"sha256": "not-a-sha", "bytes": 1}},
                {"../config.json": {"sha256": None, "bytes": 1, "git_blob": "a" * 40}},
                {"config.json": {"sha256": None, "bytes": -1}},
            ]
            for index, bad in enumerate(bad_files):
                manifest = json.loads(json.dumps(valid))
                manifest["files"].update(bad)
                with open(path, "w", encoding="utf-8") as handle:
                    json.dump(manifest, handle)
                with self.subTest(bad_files_index=index):
                    with self.assertRaises(ValueError):
                        onnx_candidate.load_manifest(path)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            with self.assertRaises(ValueError):
                onnx_candidate.load_manifest(path)

    def test_verify_null_sha_uses_size_and_git_blob(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path, model_dir, manifest = _create_candidate(
                tmp, file_modes={"config.json": "git"}
            )
            self.assertEqual(manifest["files"]["config.json"]["sha256"], None)
            reports = onnx_candidate.verify_manifest_files(manifest, model_dir)
            by_path = {entry["path"]: entry for entry in reports}
            with open(os.path.join(model_dir, "config.json"), "rb") as handle:
                content = handle.read()
            self.assertEqual(by_path["config.json"]["sha256"], _sha(content))
            self.assertEqual(by_path["config.json"]["bytes"], len(content))
            self.assertTrue(by_path["config.json"]["git_blob_verified"])
            self.assertEqual(
                by_path["config.json"]["git_blob_computed"], _git_blob_id(content)
            )

    def test_verify_failures_raise_sha256_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Wrong git blob id.
            manifest_path, model_dir, manifest = _create_candidate(
                tmp, file_modes={"config.json": "git"}
            )
            manifest["files"]["config.json"]["git_blob"] = "0" * 40
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.verify_manifest_files(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "sha256_mismatch")
        # Fresh temp dirs for the remaining failure modes.
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            manifest["files"]["config.json"]["bytes"] = 1
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.verify_manifest_files(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "sha256_mismatch")
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            manifest["files"]["config.json"]["sha256"] = "0" * 64
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.verify_manifest_files(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "sha256_mismatch")
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            os.remove(os.path.join(model_dir, "config.json"))
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.verify_manifest_files(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "sha256_mismatch")
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(
                tmp, file_modes={"config.json": "none"}
            )
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.verify_manifest_files(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "sha256_mismatch")

    def test_load_candidate_verifies_before_runtime_factories(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path, model_dir, manifest = _create_candidate(tmp)

            def forbidden_factory(*args, **kwargs):
                raise AssertionError("runtime factory must not be called")

            with open(os.path.join(model_dir, "config.json"), "ab") as handle:
                handle.write(b"corrupt")
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.load_candidate(
                    manifest_path,
                    model_dir,
                    session_factory=forbidden_factory,
                    tokenizer_factory=forbidden_factory,
                )
            self.assertEqual(ctx.exception.code, "sha256_mismatch")

    def test_default_session_factory_propagates_ordinary_load_errors(self):
        class FakeSessionOptions:
            def __init__(self):
                self.intra_op_num_threads = None
                self.inter_op_num_threads = None

        for error_type in (OSError, RuntimeError):
            fake_module = types.ModuleType("onnxruntime")
            fake_module.__version__ = "1.32.0"
            fake_module.SessionOptions = FakeSessionOptions

            def failing_inference_session(
                *args, _error_type=error_type, **kwargs
            ):
                raise _error_type("synthetic session creation failure")

            fake_module.InferenceSession = failing_inference_session
            with self.subTest(error_type=error_type.__name__):
                with mock.patch.dict(sys.modules, {"onnxruntime": fake_module}):
                    with self.assertRaises(error_type) as ctx:
                        onnx_candidate._default_session_factory(
                            "model.onnx", 1, 1, ["CPUExecutionProvider"]
                        )
                    self.assertNotIsInstance(ctx.exception, NotRun)

    def test_load_candidate_session_factory_errors_are_ordinary(self):
        for error_type in (OSError, RuntimeError):
            with tempfile.TemporaryDirectory() as tmp:
                manifest_path, model_dir, _manifest = _create_candidate(tmp)

                def failing_factory(*args, _error_type=error_type, **kwargs):
                    raise _error_type("synthetic session creation failure")

                with self.subTest(error_type=error_type.__name__):
                    with self.assertRaises(error_type) as ctx:
                        onnx_candidate.load_candidate(
                            manifest_path,
                            model_dir,
                            session_factory=failing_factory,
                            tokenizer_factory=lambda path: FakeTokenizer(),
                            numpy_module=types.SimpleNamespace(
                                __version__="2.5.5"
                            ),
                            runtime_versions={
                                "onnxruntime": "1.32.0",
                                "tokenizers": "0.23.3",
                                "numpy": "2.5.5",
                            },
                        )
                    self.assertNotIsInstance(ctx.exception, NotRun)

    def test_check_pre_run_hidden_size_and_pooling(self):
        with tempfile.TemporaryDirectory() as tmp:
            manifest_path, model_dir, manifest = _create_candidate(
                tmp, config_hidden=512
            )

            def forbidden_factory(*args, **kwargs):
                raise AssertionError("session must not be created")

            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(
                    manifest, model_dir, session_factory=forbidden_factory
                )
            self.assertEqual(ctx.exception.code, "hidden_size")

        with tempfile.TemporaryDirectory() as tmp:
            bad = _pooling_config("mean", {"pooling_mode_cls_token": True})
            _, model_dir, manifest = _create_candidate(tmp, pooling_config=bad)
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(
                    manifest,
                    model_dir,
                    session_factory=lambda *a, **k: (_ for _ in ()).throw(
                        AssertionError("session must not be created")
                    ),
                )
            self.assertEqual(ctx.exception.code, "pooling_config")

        with tempfile.TemporaryDirectory() as tmp:
            bad = _pooling_config("mean")
            bad["pooling_mode_mean_tokens"] = False
            _, model_dir, manifest = _create_candidate(tmp, pooling_config=bad)
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "pooling_config")

        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(
                tmp, dim=1024, pooling="cls",
                pooling_config=_pooling_config("mean")
            )
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(manifest, model_dir)
            self.assertEqual(ctx.exception.code, "pooling_config")

        # Nomic-style configs may name the hidden size n_embd.
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            with open(os.path.join(model_dir, "config.json"), "w", encoding="utf-8") as f:
                json.dump({"n_embd": 768}, f)
            onnx_candidate.check_pre_run(
                manifest,
                model_dir,
                session=FakeSession(None, hidden=768),
            )
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            with open(os.path.join(model_dir, "config.json"), "w", encoding="utf-8") as f:
                json.dump({"hidden_size": 768, "n_embd": 512}, f)
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(
                    manifest,
                    model_dir,
                    session=FakeSession(None, hidden=768),
                )
            self.assertEqual(ctx.exception.code, "hidden_size")

    def test_check_pre_run_graph_output_shape_and_inputs(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp, dim=1024, pooling="cls")
            session = FakeSession(
                np, hidden=1024, pooling="cls",
                last_hidden_shape=["batch", "sequence", 1024],
            )
            factory = RecordingSessionFactory(session)
            onnx_candidate.check_pre_run(
                manifest, model_dir, session_factory=factory
            )
            self.assertEqual(len(factory.calls), 1)
            call = factory.calls[0]
            self.assertEqual(call["intra"], 1)
            self.assertEqual(call["inter"], 1)
            self.assertEqual(call["providers"], ["CPUExecutionProvider"])
            self.assertTrue(call["weights_path"].endswith("onnx/model.onnx"))

        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            session = FakeSession(np, hidden=768, declare_last_hidden=False)
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(
                    manifest, model_dir, session=session
                )
            self.assertEqual(ctx.exception.code, "output_missing")

        for shape in ([None, None, 1024], [None, 768], [None, None, None, 768]):
            with tempfile.TemporaryDirectory() as tmp:
                _, model_dir, manifest = _create_candidate(tmp)
                session = FakeSession(
                    np, hidden=768, last_hidden_shape=shape
                )
                with self.subTest(shape=shape):
                    with self.assertRaises(NotRun) as ctx:
                        onnx_candidate.check_pre_run(
                            manifest, model_dir, session=session
                        )
                    self.assertEqual(ctx.exception.code, "output_shape")

        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            session = FakeSession(
                np, hidden=768,
                input_names=("input_ids", "attention_mask", "position_ids"),
            )
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(manifest, model_dir, session=session)
            self.assertEqual(ctx.exception.code, "unsupported_input")

    def test_check_tokenizer_ids_compares_all_texts_with_same_settings(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp, comparison=True)
            session = FakeSession(np, hidden=768)
            tok_a = FakeTokenizer()
            tok_b = FakeTokenizer()
            by_path = {
                os.path.join(model_dir, "tokenizer.json"): tok_a,
                os.path.join(model_dir, "comparison-tokenizer.json"): tok_b,
            }

            def factory(path):
                return by_path[path]

            onnx_candidate.check_pre_run(
                manifest,
                model_dir,
                ["chunk one", "seen question?"],
                session=session,
                tokenizer_factory=factory,
            )
            for tokenizer in (tok_a, tok_b):
                self.assertEqual(tokenizer.no_truncation_calls, 1)
                self.assertEqual(tokenizer.no_padding_calls, 1)
                self.assertEqual(len(tokenizer.encode_calls), 2)
                self.assertTrue(
                    all(call["add_special_tokens"] is True for call in tokenizer.encode_calls)
                )
                self.assertEqual(
                    [call["text"] for call in tokenizer.encode_calls],
                    ["chunk one", "seen question?"],
                )

            tok_b = FakeTokenizer(variant=99)
            by_path[
                os.path.join(model_dir, "comparison-tokenizer.json")
            ] = tok_b
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pre_run(
                    manifest,
                    model_dir,
                    ["chunk one"],
                    session=session,
                    tokenizer_factory=factory,
                )
            self.assertEqual(ctx.exception.code, "tokenizer_ids_differ")

    def test_d1_manifest_without_comparison_file_skips_tokenizer_check(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            _, model_dir, manifest = _create_candidate(tmp)
            session = FakeSession(np, hidden=768)

            def forbidden_factory(path):
                raise AssertionError("no comparison tokenizer for d1")

            onnx_candidate.check_pre_run(
                manifest,
                model_dir,
                ["chunk one"],
                session=session,
                tokenizer_factory=forbidden_factory,
            )

    def test_ceilings(self):
        onnx_candidate.check_ceilings(
            onnx_candidate.CEILING_RSS_BYTES,
            onnx_candidate.CEILING_WALL_SECONDS,
            False,
        )
        with self.assertRaises(NotRun) as ctx:
            onnx_candidate.check_ceilings(
                onnx_candidate.CEILING_RSS_BYTES + 1, 0.0, False
            )
        self.assertEqual(ctx.exception.code, "ceiling_rss")
        with self.assertRaises(NotRun) as ctx:
            onnx_candidate.check_ceilings(
                0, onnx_candidate.CEILING_WALL_SECONDS + 0.1, False
            )
        self.assertEqual(ctx.exception.code, "ceiling_wall")
        with self.assertRaises(NotRun) as ctx:
            onnx_candidate.check_ceilings(0, 0.0, True)
        self.assertEqual(ctx.exception.code, "concurrent_children")


@unittest.skipUnless(HAS_NUMPY, "numpy is not installed")
class CandidateEmbedderTests(unittest.TestCase):
    def _load(
        self,
        tmp,
        *,
        session=None,
        tokenizer=None,
        session_factory=None,
        tokenizer_factory=None,
        **candidate_kwargs,
    ):
        np = _get_numpy(self)
        manifest_path, model_dir, manifest = _create_candidate(tmp, **candidate_kwargs)
        if session is None:
            session = FakeSession(
                np,
                hidden=manifest["dim"],
                pooling=manifest["pooling"],
            )
        if session_factory is None:
            session_factory = RecordingSessionFactory(session)
        if tokenizer is None:
            tokenizer = FakeTokenizer()
        if tokenizer_factory is None:
            tokenizer_factory = lambda path: tokenizer
        embedder = onnx_candidate.load_candidate(
            manifest_path,
            model_dir,
            session_factory=session_factory,
            tokenizer_factory=tokenizer_factory,
            numpy_module=np,
            runtime_versions={
                "onnxruntime": "1.32.0",
                "tokenizers": "0.23.3",
                "numpy": np.__version__,
            },
        )
        return embedder, manifest, session, tokenizer, session_factory

    def test_embed_mean_pooling_prefix_rounding_and_adapter(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            embedder, manifest, session, tokenizer, _factory = self._load(tmp)
            self.assertEqual(tokenizer.no_truncation_calls, 1)
            self.assertEqual(tokenizer.no_padding_calls, 1)
            vector = embedder.embed_document("abc")
            self.assertEqual(
                tokenizer.encode_calls[-1]["text"], "search_document: abc"
            )
            self.assertTrue(tokenizer.encode_calls[-1]["add_special_tokens"])
            ids = [1] + [ord(ch) % 97 + 3 for ch in "search_document: abc"] + [2]
            raw = _fake_embedding(
                np, ids, [1] * len(ids), 768, "mean"
            )
            expected = [float(f"{float(value):.9g}") for value in raw]
            self.assertEqual(vector, expected)
            self.assertEqual(len(vector), 768)
            self.assertAlmostEqual(
                sum(x * x for x in vector) ** 0.5, 1.0, places=7
            )
            # The fake session received input_ids/attention_mask/token_type_ids.
            feed_shapes = session.run_calls[-1]["feeds"]
            self.assertEqual(set(feed_shapes), {"input_ids", "attention_mask", "token_type_ids"})
            self.assertEqual(feed_shapes["input_ids"], (1, len(ids)))

            query_vector = embedder.embed_query("q")
            self.assertEqual(
                tokenizer.encode_calls[-1]["text"], "search_query: q"
            )
            adapter = embedder.query_adapter()
            adapter_vector = adapter.embed("q")
            self.assertEqual(adapter_vector, query_vector)
            self.assertEqual(
                tokenizer.encode_calls[-1]["text"], "search_query: q"
            )

    def test_embed_cls_pooling_without_prefix(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            embedder, _manifest, _session, tokenizer, _f = self._load(
                tmp, dim=1024, pooling="cls", query_prefix="", document_prefix=""
            )
            vector = embedder.embed_document("xyz")
            self.assertEqual(tokenizer.encode_calls[-1]["text"], "xyz")
            ids = [1] + [ord(ch) % 97 + 3 for ch in "xyz"] + [2]
            raw = _fake_embedding(
                np, ids, [1] * len(ids), 1024, "cls"
            )
            expected = [float(f"{float(value):.9g}") for value in raw]
            self.assertEqual(vector, expected)
            self.assertEqual(embedder.pooling, "cls")
            self.assertEqual(embedder.dim, 1024)

    def test_mean_pooling_honours_attention_mask(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            tokenizer = FakeTokenizer(mask=[1, 1, 0])
            embedder, _manifest, _session, _tokenizer, _f = self._load(
                tmp, tokenizer=tokenizer, document_prefix="", query_prefix=""
            )
            vector = embedder.embed_document("ab")
            ids = [1, ord("a") % 97 + 3, ord("b") % 97 + 3, 2]
            self.assertEqual(len(ids), 4)
            # FakeTokenizer masks position 3 (the last token).
            mask = [1, 1, 0, 1]
            raw = _fake_embedding(np, ids, mask, 768, "mean")
            expected = [float(f"{float(value):.9g}") for value in raw]
            self.assertEqual(vector, expected)

    def test_token_limit_counts_prefix_and_specials(self):
        with tempfile.TemporaryDirectory() as tmp:
            embedder, _manifest, _session, _tokenizer, _f = self._load(
                tmp,
                max_tokens_limit=8,
                query_prefix="",
                document_prefix="p",
            )
            self.assertEqual(embedder.count_tokens("1234567"), 9)
            with self.assertRaises(NotRun) as ctx:
                embedder.embed_document("1234567")
            self.assertEqual(ctx.exception.code, "token_limit")
            # prefix "p" + 6 chars + 2 specials = 9 > 8.
            with self.assertRaises(NotRun) as ctx:
                embedder.embed_document("123456")
            self.assertEqual(ctx.exception.code, "token_limit")
            # 5 chars + prefix + 2 specials = 8, allowed.
            vector = embedder.embed_document("12345")
            self.assertEqual(len(vector), 768)

    def test_runtime_output_shape_and_missing_output(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            bad_session = FakeSession(
                np, hidden=768, runtime_last_mode="wrong_dim"
            )
            embedder, _m, _s, _t, _f = self._load(tmp, session=bad_session)
            with self.assertRaises(NotRun) as ctx:
                embedder.embed_document("abc")
            self.assertEqual(ctx.exception.code, "output_shape")
        with tempfile.TemporaryDirectory() as tmp:
            bad_session = FakeSession(
                np, hidden=768, runtime_last_mode="rank2"
            )
            embedder, _m, _s, _t, _f = self._load(tmp, session=bad_session)
            with self.assertRaises(NotRun) as ctx:
                embedder.embed_document("abc")
            self.assertEqual(ctx.exception.code, "output_shape")
        with tempfile.TemporaryDirectory() as tmp:
            no_output = FakeSession(
                np, hidden=768, declare_last_hidden=False
            )
            embedder, _m, _s, _t, _f = self._load(tmp, session=no_output)
            with self.assertRaises(NotRun) as ctx:
                embedder.embed_document("abc")
            self.assertEqual(ctx.exception.code, "output_missing")

    def test_session_run_errors_are_ordinary_not_not_run(self):
        np = _get_numpy(self)
        for error_type in (OSError, RuntimeError):
            with tempfile.TemporaryDirectory() as tmp:
                session = FakeSession(
                    np,
                    hidden=768,
                    run_error=error_type("synthetic run failure"),
                )
                embedder, _m, _s, _t, _f = self._load(tmp, session=session)
                with self.subTest(error_type=error_type.__name__):
                    with self.assertRaises(RuntimeError) as ctx:
                        embedder.embed_document("abc")
                    self.assertNotIsInstance(ctx.exception, NotRun)
                    self.assertIn(
                        "ONNX session run failed", str(ctx.exception)
                    )

    def test_unsupported_graph_inputs_raise(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(
                np, hidden=768,
                input_names=("input_ids", "attention_mask", "position_ids"),
            )
            with self.assertRaises(NotRun) as ctx:
                self._load(tmp, session=session)
            self.assertEqual(ctx.exception.code, "unsupported_input")
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(
                np, hidden=768, input_names=("input_ids", "position_ids")
            )
            with self.assertRaises(NotRun) as ctx:
                self._load(tmp, session=session)
            self.assertEqual(ctx.exception.code, "unsupported_input")

    def test_check_pooled_outputs_pass_fail_and_shape(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(
                np, hidden=768,
                extra_names=("sentence_embedding",),
                extra_output_mode="match",
            )
            embedder, _m, _s, tokenizer, _f = self._load(
                tmp, session=session, document_prefix="search_document: "
            )
            onnx_candidate.check_pooled_outputs(embedder, ["chunk one", "chunk two"])
            self.assertEqual(
                tokenizer.encode_calls[-1]["text"], "search_document: chunk two"
            )
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(
                np, hidden=768,
                extra_names=("sentence_embedding",),
                extra_output_mode="mismatch",
            )
            embedder, _m, _s, _t, _f = self._load(tmp, session=session)
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pooled_outputs(embedder, ["ok", "bad"])
            self.assertEqual(ctx.exception.code, "pooled_mismatch")
            self.assertIn("chunk 0", ctx.exception.reason)
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(
                np, hidden=768,
                extra_names=("sentence_embedding",),
                extra_output_mode="shape",
            )
            embedder, _m, _s, _t, _f = self._load(tmp, session=session)
            with self.assertRaises(NotRun) as ctx:
                onnx_candidate.check_pooled_outputs(embedder, ["bad shape"])
            self.assertEqual(ctx.exception.code, "output_shape")
        with tempfile.TemporaryDirectory() as tmp:
            session = FakeSession(np, hidden=768)
            embedder, _m, _s, _t, _f = self._load(tmp, session=session)
            calls_before = len(session.run_calls)
            onnx_candidate.check_pooled_outputs(embedder, ["a", "b"])
            self.assertEqual(len(session.run_calls), calls_before)

    def test_runtime_info_reads_back_session_options_and_batch_size(self):
        np = _get_numpy(self)
        with tempfile.TemporaryDirectory() as tmp:
            # The session deliberately reports different options/providers to
            # prove runtime_info reads them back from the session rather than
            # from manifest constants.
            session = FakeSession(
                np,
                hidden=768,
                options_intra=5,
                options_inter=6,
                providers=("ReadBackProvider",),
            )
            embedder, manifest, _s, _t, factory = self._load(
                tmp, session=session
            )
            self.assertEqual(factory.calls[0]["intra"], 1)
            self.assertEqual(factory.calls[0]["inter"], 1)
            self.assertEqual(
                factory.calls[0]["providers"], ["CPUExecutionProvider"]
            )
            self.assertIsNone(embedder.runtime_info()["batch_size"])
            embedder.embed_document("abc")
            info = embedder.runtime_info()
            self.assertEqual(info["batch_size"], 1)
            self.assertEqual(info["intra_op_num_threads"], 5)
            self.assertEqual(info["inter_op_num_threads"], 6)
            self.assertEqual(info["providers"], ["ReadBackProvider"])
            self.assertEqual(
                info["versions"],
                {
                    "onnxruntime": "1.32.0",
                    "tokenizers": "0.23.3",
                    "numpy": np.__version__,
                },
            )
            self.assertEqual(
                info["input_names"],
                ["input_ids", "attention_mask", "token_type_ids"],
            )
            self.assertEqual(info["output_names"], ["last_hidden_state"])
            self.assertEqual(
                info["output_shapes"]["last_hidden_state"], [None, None, 768]
            )
            self.assertEqual(info["input_shapes"]["input_ids"], [None, None])


if __name__ == "__main__":
    unittest.main()
