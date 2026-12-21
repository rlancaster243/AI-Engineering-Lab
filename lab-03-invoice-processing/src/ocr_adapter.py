#!/usr/bin/env python3
"""OCR adapter interface, result builders, and selector for Lab 03 WP-4.

Scope A ships only the fake OCR adapter (``fake_ocr``). No real OCR service,
third-party library, or network call is used here.
"""

import os
from pathlib import Path
from typing import Callable

ADAPTER_SCHEMA_VERSION = "1"
DEFAULT_ADAPTER = "fake_ocr"
ENV_ADAPTER_VAR = "LAB03_OCR_ADAPTER"
RESULT_KEYS = (
    "adapter",
    "source",
    "status",
    "kind",
    "text",
    "record",
    "reason",
    "confidence",
)


def ok_text(
    adapter: str,
    source: str,
    text: str,
    confidence: int | float | None = None,
) -> dict:
    """Build an ok text-kind adapter result."""
    return {
        "adapter": adapter,
        "source": source,
        "status": "ok",
        "kind": "text",
        "text": text,
        "record": None,
        "reason": None,
        "confidence": confidence,
    }


def ok_record(
    adapter: str,
    source: str,
    record: dict,
    confidence: int | float | None = None,
) -> dict:
    """Build an ok record-kind adapter result."""
    return {
        "adapter": adapter,
        "source": source,
        "status": "ok",
        "kind": "record",
        "text": None,
        "record": record,
        "reason": None,
        "confidence": confidence,
    }


def error_result(
    adapter: str,
    source: str,
    reason: str,
    kind: str = "text",
    confidence: int | float | None = None,
) -> dict:
    """Build an error adapter result with a guaranteed non-empty reason."""
    clean_reason = reason.strip() if isinstance(reason, str) and reason.strip() else "adapter error"
    return {
        "adapter": adapter,
        "source": source,
        "status": "error",
        "kind": kind if kind in ("text", "record") else "text",
        "text": None,
        "record": None,
        "reason": clean_reason,
        "confidence": confidence,
    }


def fake_ocr_adapter(path: str | Path) -> dict:
    """Read one plain-text invoice file as UTF-8 and return an adapter result.

    Never raises on any input or filesystem error.
    """
    adapter_name = "fake_ocr"
    try:
        source = str(path)
    except Exception as exc:  # pragma: no cover - defensive guard
        return error_result(adapter_name, "", f"invalid path: {exc}")

    if not isinstance(path, (str, Path)):
        return error_result(adapter_name, source, f"unsupported path type: {type(path).__name__}")

    try:
        p = Path(path)
        if not p.exists():
            return error_result(adapter_name, source, f"file not found: {source}")
        if p.is_dir():
            return error_result(adapter_name, source, f"path is a directory: {source}")
        raw = p.read_bytes()
        text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeDecodeError as exc:
        return error_result(adapter_name, source, f"invalid UTF-8: {exc}")
    except OSError as exc:
        return error_result(adapter_name, source, f"read error: {exc}")
    except Exception as exc:  # pragma: no cover - defensive guard
        return error_result(adapter_name, source, f"unexpected adapter error: {exc}")

    return ok_text(adapter_name, source, text, confidence=None)


ADAPTERS: dict[str, Callable[[str | Path], dict]] = {
    "fake_ocr": fake_ocr_adapter,
}


def chosen_adapter_name(cli_value: str | None = None) -> str:
    """Resolve adapter name from CLI flag, then LAB03_OCR_ADAPTER, then default."""
    if cli_value is not None:
        return cli_value
    env_value = os.environ.get(ENV_ADAPTER_VAR)
    if env_value:
        return env_value
    return DEFAULT_ADAPTER


def select_adapter(name: str) -> Callable[[str | Path], dict] | None:
    """Return the registered adapter callable for ``name``, or None if unknown."""
    if not isinstance(name, str):
        return None
    return ADAPTERS.get(name)
