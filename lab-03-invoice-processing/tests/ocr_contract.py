#!/usr/bin/env python3
"""Reusable OCR adapter contract suite for Lab 03 WP-4.

Any OCR adapter (fake or real) registered in ``ocr_adapter.ADAPTERS`` must pass
all checks in ``contract_checks``.
"""

import json
import math
from pathlib import Path
import tempfile
from typing import Callable

REQUIRED_KEYS = (
    "adapter",
    "source",
    "status",
    "kind",
    "text",
    "record",
    "reason",
    "confidence",
)


def _is_number(value) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def validate_result_schema(result: object, expected_adapter: str) -> None:
    """Assert that an adapter result matches the WP-4 contract schema."""
    if not isinstance(result, dict):
        raise AssertionError(f"result must be a dict, got {type(result).__name__}")
    missing_keys = [k for k in REQUIRED_KEYS if k not in result]
    if missing_keys:
        raise AssertionError(f"result missing required keys: {missing_keys}")
    extra_keys = [k for k in result if k not in REQUIRED_KEYS]
    if extra_keys:
        raise AssertionError(f"result has unexpected keys: {extra_keys}")

    if not isinstance(result["adapter"], str) or not result["adapter"]:
        raise AssertionError(f"adapter must be a non-empty str, got {result['adapter']!r}")
    if result["adapter"] != expected_adapter:
        raise AssertionError(
            f"adapter name {result['adapter']!r} != registered name {expected_adapter!r}"
        )
    if not isinstance(result["source"], str):
        raise AssertionError(f"source must be a str, got {type(result['source']).__name__}")

    status = result["status"]
    kind = result["kind"]
    if status not in ("ok", "error"):
        raise AssertionError(f"status must be 'ok' or 'error', got {status!r}")
    if kind not in ("text", "record"):
        raise AssertionError(f"kind must be 'text' or 'record', got {kind!r}")

    confidence = result["confidence"]
    if confidence is not None and not _is_number(confidence):
        raise AssertionError(f"confidence must be a finite number or None, got {confidence!r}")

    if status == "ok":
        if result["reason"] is not None:
            raise AssertionError(f"ok result must have reason=None, got {result['reason']!r}")
        if kind == "text":
            if not isinstance(result["text"], str):
                raise AssertionError("ok text result must have str 'text'")
            if result["record"] is not None:
                raise AssertionError("ok text result must have record=None")
        else:
            if not isinstance(result["record"], dict):
                raise AssertionError("ok record result must have dict 'record'")
            if result["text"] is not None:
                raise AssertionError("ok record result must have text=None")
    else:
        if result["text"] is not None:
            raise AssertionError("error result must have text=None")
        if result["record"] is not None:
            raise AssertionError("error result must have record=None")
        if not isinstance(result["reason"], str) or not result["reason"].strip():
            raise AssertionError(f"error result must have non-empty str reason, got {result['reason']!r}")

    # Must be valid JSON (reject non-serializable types and NaN/Infinity).
    try:
        json.dumps(result, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise AssertionError(f"result must be valid JSON: {exc}") from exc


def _safe_call(adapter: Callable, path: Path, label: str) -> dict:
    try:
        result = adapter(path)
    except Exception as exc:
        raise AssertionError(f"{label}: adapter must not raise, raised {type(exc).__name__}: {exc}") from exc
    return result


def contract_checks(
    adapter: Callable[[Path], dict],
    name: str,
    sample_path_factory: Callable[[Path], Path],
    input_kind: str = "text",
) -> list[str]:
    """Run all WP-4 OCR adapter contract checks; raise AssertionError on any failure."""
    if input_kind not in ("text", "image"):
        raise ValueError(f"input_kind must be 'text' or 'image', got {input_kind!r}")
    passed: list[str] = []

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        # 1. Valid invoice gives status ok with matching text (or dict record).
        sample_path = sample_path_factory(tmp_dir)
        expected_text = sample_path.read_text(encoding="utf-8") if input_kind == "text" else None
        res1 = _safe_call(adapter, sample_path, "valid_invoice")
        validate_result_schema(res1, name)
        if res1["status"] != "ok":
            raise AssertionError(f"valid_invoice: expected status 'ok', got {res1['status']!r} ({res1['reason']!r})")
        if res1["kind"] == "text" and expected_text is not None and res1["text"] != expected_text:
            raise AssertionError("valid_invoice: returned text does not match file text")
        passed.append("valid_invoice")

        # 2. Deterministic for the same input.
        res2 = _safe_call(adapter, sample_path, "determinism")
        validate_result_schema(res2, name)
        if json.dumps(res1, sort_keys=True) != json.dumps(res2, sort_keys=True):
            raise AssertionError("determinism: repeated calls returned different results")
        passed.append("determinism")

        # 3. Missing file gives status error with reason and no crash.
        ext = ".png" if input_kind == "image" else ".txt"
        missing_path = tmp_dir / f"does-not-exist{ext}"
        res_missing = _safe_call(adapter, missing_path, "missing_file")
        validate_result_schema(res_missing, name)
        if res_missing["status"] != "error":
            raise AssertionError(f"missing_file: expected status 'error', got {res_missing['status']!r}")
        passed.append("missing_file")

        # 4. Directory gives status error with reason and no crash.
        dir_path = tmp_dir / "a_directory"
        dir_path.mkdir()
        res_dir = _safe_call(adapter, dir_path, "directory")
        validate_result_schema(res_dir, name)
        if res_dir["status"] != "error":
            raise AssertionError(f"directory: expected status 'error', got {res_dir['status']!r}")
        passed.append("directory")

        # 5. Invalid UTF-8 / unreadable bytes gives status error with reason and no crash.
        check_name = "unreadable_bytes" if input_kind == "image" else "invalid_utf8"
        bad_name = f"bad_image{ext}" if input_kind == "image" else f"bad_utf8{ext}"
        bad_bytes_path = tmp_dir / bad_name
        bad_bytes_path.write_bytes(b"\xff\xfe\x80\x00invalid")
        res_bad = _safe_call(adapter, bad_bytes_path, check_name)
        validate_result_schema(res_bad, name)
        if res_bad["status"] != "error":
            raise AssertionError(f"{check_name}: expected status 'error', got {res_bad['status']!r}")
        passed.append(check_name)

    return passed
