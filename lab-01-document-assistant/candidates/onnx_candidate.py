#!/usr/bin/env python3
"""Candidate ONNX embedders for WP-4c steps 4 and 5 (interfaces I3).

Implements the pre-registered NOT RUN rules of
``docs/engineering/wp4c-preregistration.md`` section 3 (i) (1) to (4), (ii),
and the ceilings of section 2, without discretion:

* hidden size read from ``config.json``;
* mean-only / CLS-only pooling read from ``1_Pooling/config.json``;
* an ONNX output named ``last_hidden_state`` with declared shape
  ``[batch, tokens, hidden size]``;
* embeddings always computed in numpy (masked mean for d1, first token for
  d2) and L2-normalised;
* every other declared ONNX output is a pooled-output check: shape
  ``[batch, hidden]`` and cosine >= 0.9999 with the numpy embedding on every
  chunk;
* for d2, the two tokenizers must give identical ids on the texts given by the
  caller (the 151 chunks and the 46 seen-set questions);
* peak RSS > 8 GiB, wall > 1800 s, or a run that started a child process is
  NOT RUN.

Standard library only at import time.  ``numpy``, ``onnxruntime`` and
``tokenizers`` are imported lazily inside the embedder/check code.  Tests
inject fake session and tokenizer objects through the documented seams:

* ``load_candidate(..., session_factory=..., tokenizer_factory=...,
  numpy_module=..., runtime_versions=...)``;
* ``check_pre_run(..., session=..., session_factory=...,
  tokenizer_factory=..., comparison_tokenizer_factory=...)``.

``session_factory(weights_path, intra_op_num_threads,
inter_op_num_threads, providers)`` returns an object with the same methods as
``onnxruntime.InferenceSession`` used here.  ``tokenizer_factory(path)``
returns an object with ``encode(text, add_special_tokens=True)`` returning an
encoding with ``ids`` and ``attention_mask``, plus optional
``no_truncation()`` / ``no_padding()``.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from typing import Any, Callable, Iterable

CANDIDATE_MANIFEST_FORMAT = "lab01-candidate-manifest/1"
MANIFEST_REQUIRED_FILES = (
    "weights_file",
    "tokenizer_file",
    "config_file",
    "pooling_config_file",
)
ALLOWED_ONNX_INPUTS = ("input_ids", "attention_mask", "token_type_ids")
# Fixed runtime pins of the pre-registration (section 7).
RUNTIME_PINS = {
    "onnxruntime": "1.32.0",
    "tokenizers": "0.23.3",
    "numpy": "2.5.5",
}
POOLED_COSINE_MIN = 0.9999
CEILING_RSS_BYTES = 8 * 1024**3
CEILING_WALL_SECONDS = 1800.0

_POOLING_FLAGS = {
    "mean": "pooling_mode_mean_tokens",
    "cls": "pooling_mode_cls_token",
}

_NOT_RUN_CODES = frozenset(
    {
        "hidden_size",
        "pooling_config",
        "output_missing",
        "output_shape",
        "pooled_mismatch",
        "tokenizer_ids_differ",
        "token_limit",
        "ceiling_rss",
        "ceiling_wall",
        "concurrent_children",
        "unsupported_input",
        "sha256_mismatch",
    }
)


class NotRun(Exception):
    """A pre-registered NOT RUN condition (never used for ordinary errors)."""

    def __init__(self, code: str, reason: str) -> None:
        self.code = str(code)
        self.reason = str(reason)
        super().__init__(f"NOT RUN [{self.code}]: {self.reason}")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_hex(value: Any, length: int) -> bool:
    if not isinstance(value, str) or len(value) != length:
        return False
    return all(char in "0123456789abcdef" for char in value)


def _validate_relative_path(name: Any, path_label: Any) -> str:
    if not isinstance(name, str) or name == "":
        raise ValueError(f"invalid manifest {path_label}: file names must be non-empty strings")
    if "\x00" in name or "\\" in name or os.path.isabs(name) or name.startswith("/"):
        raise ValueError(f"invalid manifest {path_label}: unsafe file path {name!r}")
    parts = name.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"invalid manifest {path_label}: unsafe file path {name!r}")
    return name


def _validate_manifest(manifest: Any, path: Any) -> None:
    """Validate the candidate manifest structure; raise ValueError if bad."""
    if not isinstance(manifest, dict):
        raise ValueError(f"invalid candidate manifest {path}: not a JSON object")
    if manifest.get("format") != CANDIDATE_MANIFEST_FORMAT:
        raise ValueError(
            f"invalid candidate manifest {path}: format must be "
            f"{CANDIDATE_MANIFEST_FORMAT!r}, got {manifest.get('format')!r}"
        )
    for key in ("model_id", "revision", "license"):
        value = manifest.get(key)
        if not isinstance(value, str) or value.strip() == "":
            raise ValueError(
                f"invalid candidate manifest {path}: {key} must be a non-empty string"
            )
    dim = manifest.get("dim")
    if not _is_int(dim) or dim not in (768, 1024):
        raise ValueError(
            f"invalid candidate manifest {path}: dim must be 768 or 1024, got {dim!r}"
        )
    pooling = manifest.get("pooling")
    if pooling not in ("mean", "cls"):
        raise ValueError(
            f"invalid candidate manifest {path}: pooling must be 'mean' or 'cls'"
        )
    for key in ("query_prefix", "document_prefix"):
        if not isinstance(manifest.get(key), str):
            raise ValueError(
                f"invalid candidate manifest {path}: {key} must be a string"
            )
    limit = manifest.get("max_tokens_limit")
    if not _is_int(limit) or limit < 1:
        raise ValueError(
            f"invalid candidate manifest {path}: max_tokens_limit must be a positive integer"
        )

    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise ValueError(
            f"invalid candidate manifest {path}: files must be a non-empty object"
        )
    for name, entry in files.items():
        _validate_relative_path(name, path)
        if not isinstance(entry, dict):
            raise ValueError(
                f"invalid candidate manifest {path}: files.{name} must be an object"
            )
        digest = entry.get("sha256")
        if digest is not None and not _is_hex(digest, 64):
            raise ValueError(
                f"invalid candidate manifest {path}: files.{name}.sha256 must be "
                "null or a 64-character lowercase hex string"
            )
        size = entry.get("bytes")
        if size is not None and (not _is_int(size) or size < 0):
            raise ValueError(
                f"invalid candidate manifest {path}: files.{name}.bytes must be "
                "null or a non-negative integer"
            )
        blob = entry.get("git_blob")
        if blob is not None and not _is_hex(blob, 40):
            raise ValueError(
                f"invalid candidate manifest {path}: files.{name}.git_blob must be "
                "null or a 40-character lowercase hex string"
            )

    for key in MANIFEST_REQUIRED_FILES:
        value = manifest.get(key)
        if not isinstance(value, str) or value == "":
            raise ValueError(
                f"invalid candidate manifest {path}: {key} must be a non-empty string"
            )
        if value not in files:
            raise ValueError(
                f"invalid candidate manifest {path}: {key} {value!r} is not listed in files"
            )
    comparison = manifest.get("comparison_tokenizer_file")
    if comparison is not None:
        if not isinstance(comparison, str) or comparison == "":
            raise ValueError(
                f"invalid candidate manifest {path}: comparison_tokenizer_file "
                "must be a non-empty string or absent"
            )
        if comparison not in files:
            raise ValueError(
                f"invalid candidate manifest {path}: comparison_tokenizer_file "
                f"{comparison!r} is not listed in files"
            )

    if manifest.get("onnx_output") != "last_hidden_state":
        raise ValueError(
            f"invalid candidate manifest {path}: onnx_output must be 'last_hidden_state'"
        )
    runtime = manifest.get("runtime")
    if not isinstance(runtime, dict):
        raise ValueError(
            f"invalid candidate manifest {path}: runtime must be an object"
        )
    for key, expected in RUNTIME_PINS.items():
        if runtime.get(key) != expected:
            raise ValueError(
                f"invalid candidate manifest {path}: runtime.{key} must be "
                f"{expected!r}, got {runtime.get(key)!r}"
            )
    for key in ("intra_op_num_threads", "inter_op_num_threads", "batch_size"):
        value = manifest.get(key)
        if not _is_int(value) or value != 1:
            raise ValueError(
                f"invalid candidate manifest {path}: {key} must be 1, got {value!r}"
            )
    expected_hidden = manifest.get("expected_hidden_size")
    if not _is_int(expected_hidden) or expected_hidden != dim:
        raise ValueError(
            f"invalid candidate manifest {path}: expected_hidden_size must equal dim ({dim})"
        )


def load_manifest(path: str | os.PathLike) -> dict:
    """Read and validate a "lab01-candidate-manifest/1" JSON file."""
    manifest_path = os.fspath(path)
    try:
        with open(manifest_path, "r", encoding="utf-8") as handle:
            manifest = json.load(handle)
    except OSError as exc:
        raise ValueError(f"cannot read candidate manifest {manifest_path}: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"invalid candidate manifest {manifest_path}: {exc}"
        ) from exc
    _validate_manifest(manifest, manifest_path)
    return manifest


def sha256_file(path: str | os.PathLike) -> str:
    """Return the lowercase hex sha256 digest of a file."""
    digest = hashlib.sha256()
    with open(os.fspath(path), "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git_blob_sha1_file(
    path: str | os.PathLike, size: int | None = None
) -> str:
    """Return git's blob object id: sha1 of 'blob <size>' + NUL + content."""
    file_path = os.fspath(path)
    if size is None:
        size = os.path.getsize(file_path)
    digest = hashlib.sha1()
    digest.update(f"blob {size}".encode("ascii") + b"\x00")
    with open(file_path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_manifest_file(
    model_dir: str | os.PathLike,
    name: str,
    entry: dict,
    verify_hashes: bool = True,
) -> dict:
    """Verify one manifest file and return its report entry.

    A non-null manifest sha256 is checked (plus byte size when pinned).  A
    null sha256 is verified by byte size and git blob id instead, exactly as
    the contract requires.  Any failure raises NotRun("sha256_mismatch"), and
    the computed sha256 is always included so a null-sha256 file's content can
    be recorded in the fetch report and run-log.
    """
    file_path = os.path.join(os.fspath(model_dir), name)
    report = {
        "path": name,
        "bytes": None,
        "sha256": None,
        "expected_sha256": entry.get("sha256"),
        "git_blob": entry.get("git_blob"),
        "git_blob_computed": None,
        "git_blob_verified": None,
    }
    if not os.path.isfile(file_path):
        raise NotRun("sha256_mismatch", f"model file missing: {file_path}")
    try:
        actual_size = os.path.getsize(file_path)
        actual_sha = sha256_file(file_path)
    except OSError as exc:
        raise NotRun(
            "sha256_mismatch", f"cannot read model file {file_path}: {exc}"
        ) from exc
    report["bytes"] = actual_size
    report["sha256"] = actual_sha

    if not verify_hashes:
        return report

    expected_sha = entry.get("sha256")
    expected_size = entry.get("bytes")
    expected_blob = entry.get("git_blob")

    if expected_sha is not None:
        if expected_size is not None and actual_size != expected_size:
            raise NotRun(
                "sha256_mismatch",
                f"size mismatch for {file_path}: expected {expected_size}, "
                f"got {actual_size}",
            )
        if actual_sha != expected_sha:
            raise NotRun(
                "sha256_mismatch",
                f"sha256 mismatch for {file_path}: expected {expected_sha}, "
                f"got {actual_sha}",
            )
        return report

    # Null sha256: verify size and git blob id instead (never continue blindly).
    if not _is_int(expected_size):
        raise NotRun(
            "sha256_mismatch",
            f"manifest entry for {file_path} has null sha256 and no pinned byte size",
        )
    if not _is_hex(expected_blob, 40):
        raise NotRun(
            "sha256_mismatch",
            f"manifest entry for {file_path} has null sha256 and no pinned git blob id",
        )
    if actual_size != expected_size:
        raise NotRun(
            "sha256_mismatch",
            f"size mismatch for {file_path}: expected {expected_size}, got {actual_size}",
        )
    try:
        computed_blob = git_blob_sha1_file(file_path, actual_size)
    except OSError as exc:
        raise NotRun(
            "sha256_mismatch", f"cannot read model file {file_path}: {exc}"
        ) from exc
    report["git_blob_computed"] = computed_blob
    if computed_blob != expected_blob:
        raise NotRun(
            "sha256_mismatch",
            f"git blob id mismatch for {file_path}: expected {expected_blob}, "
            f"got {computed_blob}",
        )
    report["git_blob_verified"] = True
    return report


def verify_manifest_files(
    manifest: dict, model_dir: str | os.PathLike, verify_hashes: bool = True
) -> list[dict]:
    """Verify every file in the manifest and return the verified file list."""
    reports: list[dict] = []
    for name, entry in manifest["files"].items():
        reports.append(
            verify_manifest_file(model_dir, name, entry, verify_hashes=verify_hashes)
        )
    return reports


def _shape_to_list(shape: Any) -> list:
    if shape is None:
        return []
    result: list = []
    for dim in shape:
        if dim is None or isinstance(dim, (int, str)):
            result.append(dim)
        elif isinstance(dim, bool):
            result.append(int(dim))
        else:
            result.append(str(dim))
    return result


def _tensor_info_from_object(item: Any) -> dict:
    if isinstance(item, dict):
        name = item.get("name")
        shape = item.get("shape")
    else:
        name = getattr(item, "name", None)
        shape = getattr(item, "shape", None)
    if not isinstance(name, str):
        name = str(name)
    return {"name": name, "shape": _shape_to_list(shape)}


def _describe_tensors(session: Any, method_name: str) -> list[dict]:
    getter = getattr(session, method_name, None)
    if not callable(getter):
        raise RuntimeError(f"session object has no {method_name}() method")
    items = getter()
    if items is None:
        return []
    return [_tensor_info_from_object(item) for item in items]


def _default_session_factory(
    weights_path: str, intra: int, inter: int, providers: list[str]
) -> Any:
    try:
        import onnxruntime as ort
    except ImportError as exc:
        raise RuntimeError(f"the ONNX runtime is not installed: {exc}") from exc
    # Session creation/load failures (out of memory, missing external data,
    # corrupt graph, provider errors) are ordinary errors, not pre-registered
    # NOT RUN conditions; let them propagate.
    options = ort.SessionOptions()
    options.intra_op_num_threads = intra
    options.inter_op_num_threads = inter
    return ort.InferenceSession(
        weights_path, sess_options=options, providers=list(providers)
    )


def _make_session(
    weights_path: str,
    intra: int,
    inter: int,
    session_factory: Callable[..., Any] | None,
) -> Any:
    providers = ["CPUExecutionProvider"]
    if session_factory is not None:
        return session_factory(weights_path, intra, inter, providers)
    return _default_session_factory(weights_path, intra, inter, providers)


def _runtime_version_info(
    runtime_versions: dict | None,
    numpy_module: Any = None,
) -> dict:
    versions = (
        {key: runtime_versions.get(key) for key in ("onnxruntime", "tokenizers", "numpy")}
        if isinstance(runtime_versions, dict)
        else {"onnxruntime": None, "tokenizers": None, "numpy": None}
    )
    if numpy_module is not None and versions.get("numpy") is None:
        versions["numpy"] = getattr(numpy_module, "__version__", None)
    for module_name in ("onnxruntime", "tokenizers", "numpy"):
        if versions.get(module_name) is not None:
            continue
        try:
            module = __import__(module_name)
        except Exception:
            continue
        versions[module_name] = getattr(module, "__version__", None)
    return versions


def _lookup_verified(verified_files: Iterable[dict], name: str) -> str | None:
    for entry in verified_files:
        if isinstance(entry, dict) and entry.get("path") == name:
            value = entry.get("sha256")
            if isinstance(value, str):
                return value
    return None


class _QueryAdapter:
    """Adapter exposing ``embed(text)`` = ``CandidateEmbedder.embed_query``."""

    def __init__(self, embedder: "CandidateEmbedder") -> None:
        self._embedder = embedder

    def embed(self, text: str) -> list[float]:
        return self._embedder.embed_query(text)


class CandidateEmbedder:
    """CPU candidate embedder with numpy pooling and L2 normalisation."""

    def __init__(
        self,
        manifest: dict,
        model_dir: str | os.PathLike,
        verified_files: list[dict],
        *,
        session_factory: Callable[..., Any] | None = None,
        tokenizer_factory: Callable[[str], Any] | None = None,
        numpy_module: Any = None,
        runtime_versions: dict | None = None,
    ) -> None:
        self.manifest = manifest
        self.model_dir = os.fspath(model_dir)
        self.model_id = manifest["model_id"]
        self.revision = manifest["revision"]
        self.dim = manifest["dim"]
        self.pooling = manifest["pooling"]
        self.max_tokens = manifest["max_tokens_limit"]
        self.query_prefix = manifest["query_prefix"]
        self.document_prefix = manifest["document_prefix"]
        self.weights_file = manifest["weights_file"]
        self.tokenizer_file = manifest["tokenizer_file"]
        self.config_file = manifest["config_file"]
        self.pooling_config_file = manifest["pooling_config_file"]
        self.comparison_tokenizer_file = manifest.get("comparison_tokenizer_file")
        self.verified_files = [dict(entry) for entry in verified_files]

        files = manifest["files"]
        self.weights_sha256 = _lookup_verified(
            self.verified_files, self.weights_file
        ) or files[self.weights_file].get("sha256")
        self.tokenizer_sha256 = _lookup_verified(
            self.verified_files, self.tokenizer_file
        ) or files[self.tokenizer_file].get("sha256")

        # Lazy runtime imports: nothing heavier than the standard library is
        # imported when this module itself is imported.
        if numpy_module is not None:
            np = numpy_module
        else:
            try:
                import numpy as np
            except ImportError as exc:
                raise RuntimeError(f"numpy is not installed: {exc}") from exc
        self._np = np
        self._versions = _runtime_version_info(runtime_versions, np)

        tokenizer_path = os.path.join(self.model_dir, self.tokenizer_file)
        if tokenizer_factory is not None:
            tokenizer = tokenizer_factory(tokenizer_path)
        else:
            try:
                from tokenizers import Tokenizer
            except ImportError as exc:
                raise RuntimeError(
                    f"the tokenizers runtime is not installed: {exc}"
                ) from exc
            try:
                tokenizer = Tokenizer.from_file(tokenizer_path)
            except Exception as exc:
                raise RuntimeError(
                    f"cannot load tokenizer {tokenizer_path}: {exc}"
                ) from exc
        _disable_truncation_and_padding(tokenizer)
        self._tokenizer = tokenizer

        weights_path = os.path.join(self.model_dir, self.weights_file)
        session = _make_session(
            weights_path,
            manifest["intra_op_num_threads"],
            manifest["inter_op_num_threads"],
            session_factory,
        )
        self._session = session
        self._inputs = _describe_tensors(session, "get_inputs")
        self._outputs = _describe_tensors(session, "get_outputs")
        self._input_names = [item["name"] for item in self._inputs]
        self._output_names = [item["name"] for item in self._outputs]
        self._validate_graph_inputs()
        self._last_batch_size: int | None = None

    def _validate_graph_inputs(self) -> None:
        missing = [
            name
            for name in ("input_ids", "attention_mask")
            if name not in self._input_names
        ]
        if missing:
            raise NotRun(
                "unsupported_input",
                f"ONNX graph lacks required input(s): {', '.join(missing)}",
            )
        unknown = [
            name for name in self._input_names if name not in ALLOWED_ONNX_INPUTS
        ]
        if unknown:
            raise NotRun(
                "unsupported_input",
                f"ONNX graph declares unsupported input(s): {', '.join(unknown)}",
            )

    @property
    def session(self) -> Any:
        return self._session

    def _encode(self, text: str) -> tuple[list[int], list[int]]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        try:
            encoding = self._tokenizer.encode(text, add_special_tokens=True)
        except Exception as exc:
            raise RuntimeError(f"tokenizer encode failed: {exc}") from exc
        if hasattr(encoding, "ids"):
            ids = list(encoding.ids)
            mask_value = getattr(encoding, "attention_mask", None)
        elif isinstance(encoding, dict):
            ids = list(encoding.get("ids", []))
            mask_value = encoding.get("attention_mask")
        else:
            raise RuntimeError("tokenizer encoding has no ids")
        if mask_value is None:
            attention = [1] * len(ids)
        else:
            attention = list(mask_value)
        if len(attention) != len(ids):
            raise NotRun(
                "unsupported_input",
                "tokenizer returned an attention mask whose length differs from ids",
            )
        return ids, attention

    def count_tokens(self, text: str) -> int:
        """Count tokens of ``text`` verbatim (prefix is not added here)."""
        ids, _attention = self._encode(text)
        return len(ids)

    def _run_forward(self, full_text: str) -> tuple[Any, dict, list[int]]:
        ids, attention = self._encode(full_text)
        count = len(ids)
        if self.max_tokens <= 0 or count > self.max_tokens:
            raise NotRun(
                "token_limit",
                f"text has {count} tokens with prefix, limit is {self.max_tokens}",
            )
        if "last_hidden_state" not in self._output_names:
            raise NotRun(
                "output_missing",
                "ONNX graph declares no output named 'last_hidden_state'",
            )
        np = self._np
        ids_array = np.asarray([ids], dtype=np.int64)
        mask_array = np.asarray([attention], dtype=np.int64)
        feeds: dict[str, Any] = {}
        for name in self._input_names:
            if name == "input_ids":
                feeds[name] = ids_array
            elif name == "attention_mask":
                feeds[name] = mask_array
            elif name == "token_type_ids":
                feeds[name] = np.zeros_like(ids_array)
            else:  # pragma: no cover - checked in _validate_graph_inputs
                raise NotRun(
                    "unsupported_input", f"unsupported graph input {name!r}"
                )
        # Batch size is read back from the shape[0] of the last input tensor.
        last_input = feeds[self._input_names[-1]]
        self._last_batch_size = int(np.asarray(last_input).shape[0])

        try:
            raw_outputs = self._session.run(list(self._output_names), feeds)
        except NotRun:
            raise
        except Exception as exc:
            raise RuntimeError(f"ONNX session run failed: {exc}") from exc
        if isinstance(raw_outputs, dict):
            outputs = {
                name: raw_outputs[name]
                for name in self._output_names
                if name in raw_outputs
            }
        else:
            values = list(raw_outputs)
            if len(values) != len(self._output_names):
                raise NotRun(
                    "output_shape",
                    f"session returned {len(values)} outputs for "
                    f"{len(self._output_names)} declared outputs",
                )
            outputs = dict(zip(self._output_names, values))
        if "last_hidden_state" not in outputs:
            raise NotRun(
                "output_missing",
                "session result lacks the declared output 'last_hidden_state'",
            )

        last_hidden = np.asarray(outputs["last_hidden_state"])
        if last_hidden.ndim != 3:
            raise NotRun(
                "output_shape",
                f"last_hidden_state has shape {list(last_hidden.shape)}, "
                f"expected [batch, tokens, {self.dim}]",
            )
        batch, tokens, hidden = last_hidden.shape
        expected_batch = int(ids_array.shape[0])
        if batch != expected_batch or tokens != count or hidden != self.dim:
            raise NotRun(
                "output_shape",
                f"last_hidden_state has shape {list(last_hidden.shape)}, "
                f"expected [{expected_batch}, {count}, {self.dim}]",
            )

        hidden_matrix = np.asarray(last_hidden[0], dtype=np.float64)
        if self.pooling == "mean":
            mask = np.asarray(attention, dtype=np.float64)
            total = float(mask.sum())
            if not math.isfinite(total) or total <= 0.0:
                raise NotRun("output_shape", "empty attention mask")
            pooled = (hidden_matrix * mask[:, None]).sum(axis=0) / total
        elif self.pooling == "cls":
            pooled = hidden_matrix[0]
        else:  # pragma: no cover - manifest validation rejects other values
            raise NotRun("unsupported_input", f"unsupported pooling {self.pooling!r}")
        pooled = np.asarray(pooled, dtype=np.float64)
        if pooled.shape != (self.dim,):
            raise NotRun(
                "output_shape",
                f"pooled numpy embedding has shape {list(pooled.shape)}, "
                f"expected [{self.dim}]",
            )
        norm = float(np.sqrt(np.sum(pooled * pooled)))
        if not math.isfinite(norm) or norm == 0.0:
            raise NotRun("output_shape", f"invalid embedding norm {norm!r}")
        normalised = pooled / norm
        if not bool(np.all(np.isfinite(normalised))):
            raise NotRun("output_shape", "non-finite numpy embedding")
        return normalised, outputs, attention

    def _embed_text(self, full_text: str) -> list[float]:
        normalised, _outputs, _attention = self._run_forward(full_text)
        result: list[float] = []
        for value in normalised:
            component = float(value)
            if not math.isfinite(component):
                raise NotRun("output_shape", "non-finite embedding component")
            result.append(float(f"{component:.9g}"))
        return result

    def embed_document(self, text: str) -> list[float]:
        if not isinstance(text, str):
            raise TypeError("document text must be a string")
        return self._embed_text(self.document_prefix + text)

    def embed_query(self, text: str) -> list[float]:
        if not isinstance(text, str):
            raise TypeError("query text must be a string")
        return self._embed_text(self.query_prefix + text)

    def query_adapter(self) -> _QueryAdapter:
        return _QueryAdapter(self)

    def check_pooled_output(self, text: str) -> None:
        """Rule (i)(4) check for one chunk text (document prefix applied)."""
        extra_names = [
            name
            for name in self._output_names
            if name != self.manifest["onnx_output"]
        ]
        if not extra_names:
            # A graph with no other output passes (4) trivially.
            return None
        normalised, outputs, _attention = self._run_forward(
            self.document_prefix + text
        )
        np = self._np
        for name in extra_names:
            if name not in outputs:
                raise NotRun(
                    "output_missing",
                    f"declared pooled output {name!r} was not returned",
                )
            array = np.asarray(outputs[name])
            if (
                array.ndim != 2
                or int(array.shape[0]) != 1
                or int(array.shape[1]) != self.dim
            ):
                raise NotRun(
                    "output_shape",
                    f"pooled output {name!r} has shape {list(array.shape)}; "
                    f"expected [1, {self.dim}]",
                )
            vector = np.asarray(array[0], dtype=np.float64)
            norm = float(np.sqrt(np.sum(vector * vector)))
            if not math.isfinite(norm) or norm == 0.0:
                raise NotRun(
                    "pooled_mismatch",
                    f"pooled output {name!r} has invalid norm {norm!r}",
                )
            normalised_pooled = vector / norm
            cosine = float(np.sum(normalised * normalised_pooled))
            if not math.isfinite(cosine) or cosine < POOLED_COSINE_MIN:
                raise NotRun(
                    "pooled_mismatch",
                    f"pooled output {name!r} cosine {cosine:.9g} is below "
                    f"{POOLED_COSINE_MIN}",
                )
        return None

    def runtime_info(self) -> dict:
        session = self._session
        options = None
        get_options = getattr(session, "get_session_options", None)
        if callable(get_options):
            try:
                options = get_options()
            except Exception:
                options = None
        intra = getattr(options, "intra_op_num_threads", None)
        inter = getattr(options, "inter_op_num_threads", None)
        providers: list[str] = []
        get_providers = getattr(session, "get_providers", None)
        if callable(get_providers):
            try:
                providers = list(get_providers())
            except Exception:
                providers = []
        return {
            "batch_size": self._last_batch_size,
            "intra_op_num_threads": intra,
            "inter_op_num_threads": inter,
            "providers": providers,
            "versions": dict(self._versions),
            "input_names": list(self._input_names),
            "output_names": list(self._output_names),
            "input_shapes": {
                item["name"]: list(item["shape"]) for item in self._inputs
            },
            "output_shapes": {
                item["name"]: list(item["shape"]) for item in self._outputs
            },
            "inputs": [
                {"name": item["name"], "shape": list(item["shape"])}
                for item in self._inputs
            ],
            "outputs": [
                {"name": item["name"], "shape": list(item["shape"])}
                for item in self._outputs
            ],
        }


def _disable_truncation_and_padding(tokenizer: Any) -> None:
    for method_name in ("no_truncation", "no_padding"):
        method = getattr(tokenizer, method_name, None)
        if callable(method):
            method()


def load_candidate(
    manifest_path: str | os.PathLike,
    model_dir: str | os.PathLike,
    verify_hashes: bool = True,
    *,
    session_factory: Callable[..., Any] | None = None,
    tokenizer_factory: Callable[[str], Any] | None = None,
    numpy_module: Any = None,
    runtime_versions: dict | None = None,
) -> CandidateEmbedder:
    """Load a candidate embedder after verifying every manifest file.

    File existence, size and sha256 (or size and git blob id when sha256 is
    null) are checked BEFORE any runtime module is imported or any session or
    tokenizer factory is called.  Any failure raises NotRun("sha256_mismatch").
    """
    manifest = load_manifest(manifest_path)
    verified_files = verify_manifest_files(
        manifest, model_dir, verify_hashes=verify_hashes
    )
    return CandidateEmbedder(
        manifest,
        model_dir,
        verified_files,
        session_factory=session_factory,
        tokenizer_factory=tokenizer_factory,
        numpy_module=numpy_module,
        runtime_versions=runtime_versions,
    )


def _read_config_object(
    model_dir: str | os.PathLike, relative_path: str, code: str, label: str
) -> dict:
    path = os.path.join(os.fspath(model_dir), relative_path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise NotRun(code, f"cannot read {label} {path}: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise NotRun(code, f"invalid {label} {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise NotRun(code, f"{label} {path} is not a JSON object")
    return data


def _check_hidden_size(manifest: dict, model_dir: str | os.PathLike) -> None:
    config = _read_config_object(
        model_dir,
        manifest["config_file"],
        "hidden_size",
        "config.json",
    )
    expected = manifest["expected_hidden_size"]
    # BERT-style configs use "hidden_size"; nomic's NomicBertConfig also
    # carries "n_embd".  Read the hidden size from config.json, accepting the
    # n_embd name as a fallback when hidden_size is absent, and requiring every
    # present value to match the pinned size.
    present = []
    for key in ("hidden_size", "n_embd"):
        if key in config:
            value = config.get(key)
            present.append((key, value))
    if not present:
        raise NotRun(
            "hidden_size",
            f"config.json has no hidden_size (or n_embd); expected {expected}",
        )
    for key, value in present:
        if not _is_int(value) or value != expected:
            raise NotRun(
                "hidden_size",
                f"config.json {key} is {value!r}; expected {expected}",
            )


def _check_pooling_config(manifest: dict, model_dir: str | os.PathLike) -> None:
    config = _read_config_object(
        model_dir,
        manifest["pooling_config_file"],
        "pooling_config",
        "1_Pooling/config.json",
    )
    expected = manifest["pooling"]
    expected_key = _POOLING_FLAGS[expected]
    if config.get(expected_key) is not True:
        raise NotRun(
            "pooling_config",
            f"1_Pooling/config.json does not record {expected} pooling only: "
            f"{expected_key} is {config.get(expected_key)!r}",
        )
    for key, value in config.items():
        if key.startswith("pooling_mode_") and key != expected_key:
            if value not in (False, None, 0):
                raise NotRun(
                    "pooling_config",
                    f"1_Pooling/config.json records another pooling mode: "
                    f"{key}={value!r}",
                )
    pooling_mode = config.get("pooling_mode")
    if isinstance(pooling_mode, str):
        if pooling_mode.strip().lower() not in ("", expected):
            raise NotRun(
                "pooling_config",
                f"1_Pooling/config.json pooling_mode is {pooling_mode!r}; "
                f"expected {expected!r}",
            )


def _validate_last_hidden_shape(shape: Any, expected_hidden: int) -> None:
    if not isinstance(shape, (list, tuple)) or len(shape) != 3:
        raise NotRun(
            "output_shape",
            f"declared last_hidden_state shape {shape!r} is not "
            f"[batch, tokens, {expected_hidden}]",
        )
    for index in (0, 1):
        dim = shape[index]
        if isinstance(dim, bool):
            raise NotRun(
                "output_shape",
                f"declared last_hidden_state shape {shape!r} has invalid dim {dim!r}",
            )
        if dim is not None and not isinstance(dim, (int, str)):
            raise NotRun(
                "output_shape",
                f"declared last_hidden_state shape {shape!r} has invalid dim {dim!r}",
            )
    last = shape[2]
    if not _is_int(last) or last != expected_hidden:
        raise NotRun(
            "output_shape",
            f"declared last_hidden_state hidden size {last!r} is not "
            f"{expected_hidden}",
        )


def _ids_for_tokenizer(tokenizer: Any, text: str) -> list[int]:
    try:
        encoding = tokenizer.encode(text, add_special_tokens=True)
    except Exception as exc:
        raise NotRun(
            "tokenizer_ids_differ", f"tokenizer encode failed: {exc}"
        ) from exc
    if hasattr(encoding, "ids"):
        return list(encoding.ids)
    if isinstance(encoding, dict) and "ids" in encoding:
        return list(encoding["ids"])
    raise NotRun("tokenizer_ids_differ", "tokenizer encoding has no ids")


def _load_tokenizer_for_compare(
    path: str, factory: Callable[[str], Any] | None
) -> Any:
    if factory is not None:
        tokenizer = factory(path)
    else:
        try:
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise RuntimeError(
                f"the tokenizers runtime is not installed: {exc}"
            ) from exc
        try:
            tokenizer = Tokenizer.from_file(path)
        except Exception as exc:
            raise NotRun(
                "tokenizer_ids_differ", f"cannot load tokenizer {path}: {exc}"
            ) from exc
    _disable_truncation_and_padding(tokenizer)
    return tokenizer


def check_tokenizer_ids(
    manifest: dict,
    model_dir: str | os.PathLike,
    texts: Iterable[str],
    *,
    tokenizer_factory: Callable[[str], Any] | None = None,
    comparison_tokenizer_factory: Callable[[str], Any] | None = None,
) -> None:
    """Rule (ii): the two bge-m3 tokenizers must give identical token ids."""
    comparison_file = manifest.get("comparison_tokenizer_file")
    if not comparison_file:
        return None
    model_path = os.fspath(model_dir)
    tokenizer_path = os.path.join(model_path, manifest["tokenizer_file"])
    comparison_path = os.path.join(model_path, comparison_file)
    tokenizer_a = _load_tokenizer_for_compare(tokenizer_path, tokenizer_factory)
    tokenizer_b = _load_tokenizer_for_compare(
        comparison_path,
        comparison_tokenizer_factory
        if comparison_tokenizer_factory is not None
        else tokenizer_factory,
    )
    for index, text in enumerate(texts):
        if not isinstance(text, str):
            raise NotRun(
                "tokenizer_ids_differ", f"text {index} is not a string"
            )
        ids_a = _ids_for_tokenizer(tokenizer_a, text)
        ids_b = _ids_for_tokenizer(tokenizer_b, text)
        if ids_a != ids_b:
            first_diff = min(len(ids_a), len(ids_b))
            for position, (left, right) in enumerate(zip(ids_a, ids_b)):
                if left != right:
                    first_diff = position
                    break
            raise NotRun(
                "tokenizer_ids_differ",
                f"token ids differ for text {index} at position {first_diff} "
                f"(lengths {len(ids_a)} vs {len(ids_b)})",
            )
    return None


def check_pre_run(
    manifest: dict,
    model_dir: str | os.PathLike,
    texts: Iterable[str] | None = None,
    *,
    session: Any = None,
    session_factory: Callable[..., Any] | None = None,
    tokenizer_factory: Callable[[str], Any] | None = None,
    comparison_tokenizer_factory: Callable[[str], Any] | None = None,
) -> None:
    """Run the pre-embedding NOT RUN checks of pre-registration section 3.

    Checks (i)(1) hidden size and pooling config, (i)(2) the graph's
    ``last_hidden_state`` output and shape, and (ii) for a manifest with a
    ``comparison_tokenizer_file`` and caller-supplied ``texts`` the token-id
    identity of the two tokenizers.  Raises NotRun on any violation.
    """
    model_path = os.fspath(model_dir)
    _check_hidden_size(manifest, model_path)
    _check_pooling_config(manifest, model_path)
    if session is None:
        weights_path = os.path.join(model_path, manifest["weights_file"])
        session = _make_session(
            weights_path,
            manifest["intra_op_num_threads"],
            manifest["inter_op_num_threads"],
            session_factory,
        )
    outputs = _describe_tensors(session, "get_outputs")
    output_by_name = {item["name"]: item["shape"] for item in outputs}
    onnx_output = manifest["onnx_output"]
    if onnx_output not in output_by_name:
        raise NotRun(
            "output_missing",
            f"ONNX graph does not declare an output named {onnx_output!r}",
        )
    _validate_last_hidden_shape(
        output_by_name[onnx_output], manifest["expected_hidden_size"]
    )
    inputs = _describe_tensors(session, "get_inputs")
    input_names = [item["name"] for item in inputs]
    missing = [
        name for name in ("input_ids", "attention_mask") if name not in input_names
    ]
    if missing:
        raise NotRun(
            "unsupported_input",
            f"ONNX graph lacks required input(s): {', '.join(missing)}",
        )
    unknown = [name for name in input_names if name not in ALLOWED_ONNX_INPUTS]
    if unknown:
        raise NotRun(
            "unsupported_input",
            f"ONNX graph declares unsupported input(s): {', '.join(unknown)}",
        )
    if texts is not None and manifest.get("comparison_tokenizer_file"):
        check_tokenizer_ids(
            manifest,
            model_path,
            texts,
            tokenizer_factory=tokenizer_factory,
            comparison_tokenizer_factory=comparison_tokenizer_factory,
        )
    return None


def check_pooled_outputs(embedder: Any, texts: Iterable[str]) -> None:
    """Rule (i)(4) pooled-output cross-check over every text given.

    Delegates each text to ``embedder.check_pooled_output(text)`` and raises
    NotRun on any shape or cosine violation.  A graph without other outputs
    passes trivially.
    """
    checker = getattr(embedder, "check_pooled_output", None)
    if not callable(checker):
        raise TypeError("embedder does not provide check_pooled_output(text)")
    for index, text in enumerate(texts):
        if not isinstance(text, str):
            raise TypeError(f"text {index} is not a string")
        try:
            checker(text)
        except NotRun as exc:
            raise NotRun(exc.code, f"chunk {index}: {exc.reason}") from exc
    return None


def check_ceilings(
    peak_rss_bytes: float, wall_seconds: float, child_started: bool = False
) -> None:
    """Raise NotRun when the section 2 ceilings are violated."""
    if child_started:
        raise NotRun(
            "concurrent_children",
            "a child process was started during the regenerate run",
        )
    if peak_rss_bytes > CEILING_RSS_BYTES:
        raise NotRun(
            "ceiling_rss",
            f"peak RSS {peak_rss_bytes} bytes exceeds {CEILING_RSS_BYTES} bytes",
        )
    if wall_seconds > CEILING_WALL_SECONDS:
        raise NotRun(
            "ceiling_wall",
            f"wall time {wall_seconds} seconds exceeds {CEILING_WALL_SECONDS} seconds",
        )
    return None
