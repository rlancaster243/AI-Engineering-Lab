#!/usr/bin/env python3
"""Opt-in Gemini OCR adapter implementing Lab 03 WP-4 contract version 1.

Reads one PNG image, sends it to Gemini generateContent through ``GeminiClient``,
and returns a contract version 1 ``text``-kind result built via ``ocr_adapter``.
Never added to ``ocr_adapter.ADAPTERS``; never raises.
"""

from pathlib import Path
from typing import Callable

from gemini_client import GeminiClient, PROMPT, build_ocr_body, scrub
import ocr_adapter

ADAPTER_NAME = "gemini_ocr"
CONTRACT_VERSION = "1"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _strip_single_code_fence(text: str) -> str:
    """Remove one surrounding markdown code fence if present."""
    lines = text.split("\n")
    if not lines or not lines[0].strip().startswith("```"):
        return text
    last_idx = len(lines) - 1
    while last_idx >= 0 and lines[last_idx] == "":
        last_idx -= 1
    if last_idx <= 0 or lines[last_idx].strip() != "```":
        return text
    return "\n".join(lines[1:last_idx])


def _normalize_text(raw: str) -> str:
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    return _strip_single_code_fence(text)


class GeminiOcrAdapter:
    """Contract v1 image OCR adapter backed by ``GeminiClient``."""

    def __init__(
        self,
        client: GeminiClient,
        invoice_id_fn: Callable[[Path], str] | None = None,
        prompt: str = PROMPT,
    ) -> None:
        self.client = client
        self.invoice_id_fn = invoice_id_fn if invoice_id_fn is not None else (lambda p: p.stem)
        self.prompt = prompt
        self.last_client_result: dict | None = None

    def __call__(self, path: str | Path) -> dict:
        self.last_client_result = None
        try:
            source = str(path)
        except Exception as exc:  # pragma: no cover - defensive guard
            return ocr_adapter.error_result(ADAPTER_NAME, "", scrub(f"invalid path: {exc}"))

        if not isinstance(path, (str, Path)):
            return ocr_adapter.error_result(
                ADAPTER_NAME,
                source,
                scrub(f"unsupported path type: {type(path).__name__}"),
            )

        try:
            p = Path(path)
            if not p.exists():
                return ocr_adapter.error_result(
                    ADAPTER_NAME, source, scrub(f"file not found: {source}")
                )
            if p.is_dir():
                return ocr_adapter.error_result(
                    ADAPTER_NAME, source, scrub(f"path is a directory: {source}")
                )
            raw = p.read_bytes()
        except OSError as exc:
            return ocr_adapter.error_result(
                ADAPTER_NAME, source, scrub(f"read error: {exc}")
            )
        except Exception as exc:  # pragma: no cover - defensive guard
            return ocr_adapter.error_result(
                ADAPTER_NAME, source, scrub(f"unexpected read error: {exc}")
            )

        if not raw.startswith(PNG_SIGNATURE):
            return ocr_adapter.error_result(
                ADAPTER_NAME, source, "unreadable image bytes"
            )

        try:
            inv_id = self.invoice_id_fn(p)
            if not isinstance(inv_id, str) or not inv_id.strip():
                inv_id = p.stem
            body = build_ocr_body(raw, self.prompt)
            res = self.client.generate(body, inv_id)
            if not isinstance(res, dict):
                return ocr_adapter.error_result(
                    ADAPTER_NAME, source, "client returned non-object result"
                )
            self.last_client_result = res

            if not res.get("ok"):
                err = res.get("error")
                if res.get("cap_stopped"):
                    reason = err if isinstance(err, str) and err.strip() else "cap stop"
                elif res.get("billing_error"):
                    reason = err if isinstance(err, str) and err.strip() else "billing error"
                elif res.get("model_mismatch"):
                    reason = err if isinstance(err, str) and err.strip() else "model mismatch"
                else:
                    reason = err if isinstance(err, str) and err.strip() else "client error"
                return ocr_adapter.error_result(ADAPTER_NAME, source, scrub(reason))

            raw_text = res.get("text")
            if not isinstance(raw_text, str):
                return ocr_adapter.error_result(
                    ADAPTER_NAME, source, "empty model text"
                )
            text = _normalize_text(raw_text)
            if not text.strip():
                return ocr_adapter.error_result(
                    ADAPTER_NAME, source, "empty model text"
                )
            return ocr_adapter.ok_text(ADAPTER_NAME, source, text, confidence=None)
        except Exception as exc:
            return ocr_adapter.error_result(
                ADAPTER_NAME, source, scrub(f"unexpected adapter error: {exc}")
            )


def make_adapter(
    client: GeminiClient,
    invoice_id_fn: Callable[[Path], str] | None = None,
    prompt: str = PROMPT,
) -> GeminiOcrAdapter:
    """Create a ``GeminiOcrAdapter`` instance."""
    return GeminiOcrAdapter(client=client, invoice_id_fn=invoice_id_fn, prompt=prompt)
