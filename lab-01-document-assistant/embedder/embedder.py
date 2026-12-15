#!/usr/bin/env python3
"""Local ONNX embedder for Lab 01 (WP-3).

Implements lab-01-document-assistant/docs/engineering/lab01-wp3-contract.md.

Standard library only at import time. The model runtime (onnxruntime,
tokenizers, numpy) is imported lazily inside ``LocalOnnxEmbedder`` and is
needed only when that class is actually constructed.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from typing import Any, Iterable

_MANIFEST_NAME = "model-manifest.json"
_REQUIRED_ONNX_INPUTS = ("input_ids", "attention_mask", "token_type_ids")


class ModelUnavailableError(Exception):
    """The embedding model or its runtime is unavailable (ES-3)."""


class TokenLimitError(Exception):
    """One or more texts exceed the embedder's token limit.

    Attributes:
        offenders: list of ``(chunk_id, token_count)`` pairs, in input order.
        limit: the ``max_tokens`` limit that was exceeded.
    """

    def __init__(
        self,
        offenders: Iterable[tuple[str, int]],
        limit: int,
    ) -> None:
        self.offenders = [(str(chunk_id), int(count)) for chunk_id, count in offenders]
        self.limit = int(limit)
        details = ", ".join(
            f"{chunk_id} ({count} tokens)" for chunk_id, count in self.offenders
        )
        message = f"token limit exceeded (limit={self.limit})"
        if details:
            message += ": " + details
        super().__init__(message)


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _invalid_manifest(path: Any, message: str) -> ModelUnavailableError:
    return ModelUnavailableError(f"invalid model manifest {path}: {message}")


def _validate_manifest(manifest: Any, path: Any) -> None:
    if not isinstance(manifest, dict):
        raise _invalid_manifest(path, "not a JSON object")

    for key in ("model_id", "revision"):
        value = manifest.get(key)
        if not isinstance(value, str) or value.strip() == "":
            raise _invalid_manifest(path, f"{key} must be a non-empty string")

    for key in ("dim", "max_tokens"):
        value = manifest.get(key)
        if not _is_int(value) or value < 1:
            raise _invalid_manifest(path, f"{key} must be a positive integer")

    if manifest.get("pooling") != "mean":
        raise _invalid_manifest(path, 'pooling must be "mean"')
    if manifest.get("normalized") is not True:
        raise _invalid_manifest(path, "normalized must be true")

    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        raise _invalid_manifest(path, "files must be a non-empty object")
    for name, entry in files.items():
        if not isinstance(name, str) or name == "":
            raise _invalid_manifest(path, "file names must be non-empty strings")
        if not isinstance(entry, dict):
            raise _invalid_manifest(path, f"files.{name} must be an object")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or digest == "":
            raise _invalid_manifest(path, f"files.{name}.sha256 must be a non-empty string")
        size = entry.get("bytes")
        if not _is_int(size) or size < 0:
            raise _invalid_manifest(
                path, f"files.{name}.bytes must be a non-negative integer"
            )

    for key in ("weights_file", "tokenizer_file"):
        value = manifest.get(key)
        if not isinstance(value, str) or value == "":
            raise _invalid_manifest(path, f"{key} must be a non-empty string")
        if value not in files:
            raise _invalid_manifest(path, f"{key} {value!r} is not listed in files")

    inputs = manifest.get("onnx_inputs")
    if not isinstance(inputs, list) or any(
        not isinstance(name, str) for name in inputs
    ):
        raise _invalid_manifest(path, "onnx_inputs must be a list of strings")
    if len(inputs) != len(_REQUIRED_ONNX_INPUTS) or set(inputs) != set(
        _REQUIRED_ONNX_INPUTS
    ):
        raise _invalid_manifest(
            path,
            "onnx_inputs must be input_ids, attention_mask and token_type_ids",
        )

    output = manifest.get("onnx_output")
    if not isinstance(output, str) or output == "":
        raise _invalid_manifest(path, "onnx_output must be a non-empty string")


def load_manifest(path: str | os.PathLike | None = None) -> dict:
    """Read and validate the model manifest.

    By default reads ``model-manifest.json`` next to this file. Raises
    ModelUnavailableError if the file is missing, is not valid JSON, or lacks
    the keys/values the embedder relies on.
    """
    if path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        manifest_path: Any = os.path.join(here, _MANIFEST_NAME)
    else:
        manifest_path = path

    try:
        with open(manifest_path, "r", encoding="utf-8") as handle:
            manifest = json.load(handle)
    except OSError as exc:
        raise ModelUnavailableError(
            f"cannot read model manifest {manifest_path}: {exc}"
        ) from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise _invalid_manifest(manifest_path, str(exc)) from exc

    _validate_manifest(manifest, manifest_path)
    return manifest


def check_token_limits(chunks: Iterable[dict], embedder: Any) -> list[int]:
    """Count every chunk with the embedder's tokenizer and enforce the limit.

    Returns the token counts in chunk order. If any count exceeds
    ``embedder.max_tokens`` (or the limit is zero or negative), raises
    TokenLimitError listing every offender. Nothing is truncated.
    """
    counts: list[int] = []
    offenders: list[tuple[str, int]] = []
    limit = embedder.max_tokens
    for chunk in chunks:
        count = embedder.count_tokens(chunk["text"])
        counts.append(count)
        if limit <= 0 or count > limit:
            offenders.append((chunk["id"], count))
    if offenders:
        raise TokenLimitError(offenders, limit)
    return counts


class LocalOnnxEmbedder:
    """CPU-only ONNX embedder backed by files in ``model_dir``.

    Checks the manifest files (existence, and sha256 unless verify_hashes is
    False) before importing the runtime. The tokenizer is loaded with
    truncation and padding explicitly disabled; each ``embed`` call runs one
    text with batch size 1 and no padding.
    """

    def __init__(
        self,
        model_dir: str | os.PathLike,
        manifest_path: str | os.PathLike | None = None,
        verify_hashes: bool = True,
    ) -> None:
        manifest = load_manifest(manifest_path)
        self._manifest = manifest
        self.model_dir = os.fspath(model_dir)

        self.model_id = manifest["model_id"]
        self.revision = manifest["revision"]
        self.dim = manifest["dim"]
        self.max_tokens = manifest["max_tokens"]
        self.pooling = manifest["pooling"]
        self.normalized = manifest["normalized"]

        files = manifest["files"]
        weights_file = manifest["weights_file"]
        tokenizer_file = manifest["tokenizer_file"]
        self._weights_file = weights_file
        self._tokenizer_file = tokenizer_file
        self.weights_sha256 = files[weights_file]["sha256"]
        self.tokenizer_sha256 = files[tokenizer_file]["sha256"]

        # Existence (and optional hash) checks come BEFORE importing the
        # runtime, so a missing/corrupt model is ModelUnavailableError even
        # where onnxruntime is not installed.
        for name, entry in files.items():
            file_path = os.path.join(self.model_dir, name)
            if not os.path.isfile(file_path):
                raise ModelUnavailableError(f"model file missing: {file_path}")
            if verify_hashes:
                try:
                    actual = _sha256_file(file_path)
                except OSError as exc:
                    raise ModelUnavailableError(
                        f"cannot read model file {file_path}: {exc}"
                    ) from exc
                expected = entry["sha256"]
                if actual != expected:
                    raise ModelUnavailableError(
                        f"sha256 mismatch for {file_path}: expected {expected}, "
                        f"got {actual}"
                    )

        weights_path = os.path.join(self.model_dir, weights_file)
        tokenizer_path = os.path.join(self.model_dir, tokenizer_file)
        self._weights_path = weights_path
        self._tokenizer_path = tokenizer_path

        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise ModelUnavailableError(
                f"embedding runtime is not installed: {exc}"
            ) from exc

        try:
            tokenizer = Tokenizer.from_file(tokenizer_path)
            tokenizer.no_truncation()
            tokenizer.no_padding()
        except Exception as exc:
            raise ModelUnavailableError(
                f"cannot load tokenizer {tokenizer_path}: {exc}"
            ) from exc

        try:
            options = ort.SessionOptions()
            options.intra_op_num_threads = 1
            options.inter_op_num_threads = 1
            session = ort.InferenceSession(
                weights_path,
                sess_options=options,
                providers=["CPUExecutionProvider"],
            )
        except Exception as exc:
            raise ModelUnavailableError(
                f"cannot load ONNX model {weights_path}: {exc}"
            ) from exc

        self._np = np
        self._tokenizer = tokenizer
        self._session = session
        self._onnx_inputs = list(manifest["onnx_inputs"])
        self._onnx_output = manifest["onnx_output"]

    def info(self) -> dict:
        return {
            "model_id": self.model_id,
            "revision": self.revision,
            "dim": self.dim,
            "max_tokens": self.max_tokens,
            "pooling": self.pooling,
            "normalized": self.normalized,
            "weights_sha256": self.weights_sha256,
            "tokenizer_sha256": self.tokenizer_sha256,
        }

    def count_tokens(self, text: str) -> int:
        encoding = self._tokenizer.encode(text, add_special_tokens=True)
        return len(encoding.ids)

    def embed(self, text: str) -> list[float]:
        encoding = self._tokenizer.encode(text, add_special_tokens=True)
        ids = list(encoding.ids)
        count = len(ids)
        if self.max_tokens <= 0 or count > self.max_tokens:
            raise TokenLimitError([("<text>", count)], self.max_tokens)

        attention = (
            list(encoding.attention_mask)
            if encoding.attention_mask is not None
            else [1] * count
        )
        if len(attention) != count:
            raise ModelUnavailableError(
                "tokenizer returned mismatched attention mask length"
            )

        np = self._np
        input_ids = np.asarray([ids], dtype=np.int64)
        attention_mask = np.asarray([attention], dtype=np.int64)
        token_type_ids = np.zeros((1, count), dtype=np.int64)

        feeds = {}
        for name in self._onnx_inputs:
            if name == "input_ids":
                feeds[name] = input_ids
            elif name == "attention_mask":
                feeds[name] = attention_mask
            elif name == "token_type_ids":
                feeds[name] = token_type_ids
            else:
                raise ModelUnavailableError(
                    f"unsupported ONNX input in manifest: {name}"
                )

        last_hidden_state = self._session.run([self._onnx_output], feeds)[0]
        hidden = np.asarray(last_hidden_state[0], dtype=np.float64)
        mask = np.asarray(attention, dtype=np.float64)
        total = float(mask.sum())
        if total <= 0.0:
            raise ModelUnavailableError("empty attention mask")

        pooled = (hidden * mask[:, None]).sum(axis=0) / total
        norm = float(np.sqrt(np.sum(pooled * pooled)))
        if not math.isfinite(norm) or norm == 0.0:
            raise ModelUnavailableError("model produced an invalid embedding norm")
        normalised = pooled / norm

        if len(normalised) != self.dim:
            raise ModelUnavailableError(
                f"model returned dimension {len(normalised)}, expected {self.dim}"
            )

        result: list[float] = []
        for value in normalised:
            component = float(value)
            if not math.isfinite(component):
                raise ModelUnavailableError(
                    "model produced a non-finite embedding component"
                )
            result.append(float(f"{component:.9g}"))
        return result
