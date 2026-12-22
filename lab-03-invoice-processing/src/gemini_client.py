#!/usr/bin/env python3
"""Stdlib Gemini generateContent client with ledger and pre-call cap check.

Uses only the Python standard library. Reads GEMINI_API_KEY from the environment
only when making a request, sends it in the ``x-goog-api-key`` header (never in
the URL), and scrubs the key value from error strings before returning or
recording them.
"""

import base64
import datetime
import http.client
import json
import math
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

MODEL = "gemini-4-helium"
ACCEPTED_RESPONSE_MODELS = frozenset({"gemini-4-helium", "gemini-helium"})

INPUT_PRICE_PER_M = 1.50
CACHED_INPUT_PRICE_PER_M = 0.075
OUTPUT_PRICE_PER_M = 7.50
PRICE_SOURCE = (
    "harness rate table pricing_version gemini-standard-2026-12-13 from "
    "https://ai.google.dev/gemini-api/docs/pricing, and Russell 2026-12-20 "
    "10:48 AM CT (Helium has the same price as Hydrogen)"
)

ENV_API_KEY = "GEMINI_API_KEY"
DEFAULT_TIMEOUT_S = 180
DEFAULT_CAP_USD = 25.0
DEFAULT_NEXT_CALL_ESTIMATE_USD = 0.05

PROMPT = (
    "Transcribe this invoice image exactly as printed. Keep the line breaks "
    "and the ' | ' separators. Output only the transcription as plain text, "
    "with no commentary and no code fences."
)


class LedgerCorruptedError(ValueError):
    """Raised when a JSONL spend ledger cannot be decoded or validated safely."""


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict:
    """json object_pairs_hook that rejects duplicate keys in any JSON object."""
    obj: dict = {}
    for key, val in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = val
    return obj


def _is_jsonl_ledger(path: Path) -> bool:
    """Return True when path looks like a JSONL ledger file by content (CB-1)."""
    try:
        raw = path.read_bytes()
    except OSError:
        return True
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("{"):
            return True
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return True
    return False


def key_is_set() -> bool:
    """Return True when GEMINI_API_KEY is set and non-empty."""
    return bool(os.environ.get(ENV_API_KEY))


def scrub(text: object) -> str:
    """Replace the API key value with '[REDACTED]' when the key is set."""
    s = "" if text is None else str(text)
    key = os.environ.get(ENV_API_KEY)
    if key:
        s = s.replace(key, "[REDACTED]")
    return s


def _validate_non_negative_finite(value: object, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative finite number, got {value!r}")
    fval = float(value)
    if not math.isfinite(fval) or fval < 0.0:
        raise ValueError(f"{name} must be a non-negative finite number, got {value!r}")
    return fval


def _now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def _safe_int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0
    return int(value)


def _estimate_cost_usd(
    input_tokens: int,
    cached_tokens: int,
    output_tokens: int,
) -> float:
    uncached = max(0, input_tokens - cached_tokens)
    cost = (
        (uncached / 1_000_000.0) * INPUT_PRICE_PER_M
        + (max(0, cached_tokens) / 1_000_000.0) * CACHED_INPUT_PRICE_PER_M
        + (max(0, output_tokens) / 1_000_000.0) * OUTPUT_PRICE_PER_M
    )
    return round(cost, 8)


def _extract_text(response: object) -> str:
    if not isinstance(response, dict):
        return ""
    candidates = response.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        return ""
    first = candidates[0]
    if not isinstance(first, dict):
        return ""
    content = first.get("content")
    if not isinstance(content, dict):
        return ""
    parts = content.get("parts")
    if not isinstance(parts, list):
        return ""
    chunks: list[str] = []
    for part in parts:
        if not isinstance(part, dict):
            continue
        if part.get("thought") is True:
            continue
        txt = part.get("text")
        if isinstance(txt, str):
            chunks.append(txt)
    return "".join(chunks)


def _extract_usage(response: object) -> tuple[int, int, int]:
    if not isinstance(response, dict):
        return 0, 0, 0
    meta = response.get("usageMetadata")
    if not isinstance(meta, dict):
        return 0, 0, 0
    prompt_tokens = _safe_int(meta.get("promptTokenCount"))
    cached_tokens = _safe_int(meta.get("cachedContentTokenCount"))
    cand_tokens = _safe_int(meta.get("candidatesTokenCount"))
    thought_tokens = _safe_int(meta.get("thoughtsTokenCount"))
    return prompt_tokens, cached_tokens, cand_tokens + thought_tokens


def _extract_error_message(response: object, status: int) -> str:
    if isinstance(response, dict):
        err = response.get("error")
        if isinstance(err, dict):
            msg = err.get("message")
            if isinstance(msg, str) and msg.strip():
                return f"HTTP {status}: {msg.strip()}"
        elif isinstance(err, str) and err.strip():
            return f"HTTP {status}: {err.strip()}"
        raw_err = response.get("_raw_error")
        if isinstance(raw_err, str) and raw_err.strip():
            return f"HTTP {status}: {raw_err.strip()}"
    return f"HTTP {status}"


def _default_transport(
    url: str,
    body_bytes: bytes,
    headers: dict[str, str],
) -> tuple[int, dict]:
    req = urllib.request.Request(url, data=body_bytes, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=DEFAULT_TIMEOUT_S) as resp:
            status = int(resp.status)
            raw = resp.read()
    except urllib.error.HTTPError as exc:
        status = int(exc.code)
        try:
            raw = exc.read()
        except OSError:
            raw = b""
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, ValueError):
            parsed = {"_raw_error": raw.decode("utf-8", errors="replace")}
        if not isinstance(parsed, dict):
            parsed = {"_raw_error": str(parsed)}
        return status, parsed

    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, ValueError) as exc:
        return status, {"_raw_error": f"invalid JSON response: {exc}"}
    if not isinstance(parsed, dict):
        return status, {"_raw_error": "response JSON is not an object"}
    return status, parsed


def build_ocr_body(png_bytes: bytes, prompt: str = PROMPT) -> dict:
    """Build a Gemini generateContent request body for one PNG image."""
    b64 = base64.b64encode(png_bytes).decode("ascii")
    return {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": prompt},
                    {
                        "inlineData": {
                            "mimeType": "image/png",
                            "data": b64,
                        }
                    },
                ],
            }
        ]
    }


def _read_ledger_lines(path: Path) -> list[dict]:
    if not path.exists():
        return []
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LedgerCorruptedError(f"ledger {path} is not valid UTF-8: {exc}") from exc

    items: list[dict] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s, object_pairs_hook=_reject_duplicate_keys)
        except ValueError as exc:
            raise LedgerCorruptedError(
                f"ledger {path} line {line_no} is invalid JSON: {exc}"
            ) from exc
        if not isinstance(obj, dict):
            raise LedgerCorruptedError(
                f"ledger {path} line {line_no} is not a JSON object"
            )
        if "estimated_usd" not in obj:
            raise LedgerCorruptedError(
                f"ledger {path} line {line_no} is missing estimated_usd"
            )
        est = obj["estimated_usd"]
        if isinstance(est, bool) or not isinstance(est, (int, float)):
            raise LedgerCorruptedError(
                f"ledger {path} line {line_no} has invalid estimated_usd: {est!r}"
            )
        try:
            fval = float(est)
        except OverflowError as exc:
            raise LedgerCorruptedError(
                f"ledger {path} line {line_no} has overflowing estimated_usd: {est!r}"
            ) from exc
        if not math.isfinite(fval) or fval < 0.0:
            raise LedgerCorruptedError(
                f"ledger {path} line {line_no} has non-finite or negative estimated_usd: {est!r}"
            )
        items.append(obj)
    return items


def ledger_summary(path: str | Path) -> dict:
    """Summarize ledger entries at ``path``."""
    p = Path(path)
    entries = _read_ledger_lines(p)
    calls = 0
    ok_count = 0
    errors = 0
    cap_stops = 0
    input_tokens = 0
    cached_tokens = 0
    output_tokens = 0
    estimated_usd = 0.0

    for item in entries:
        event = item.get("event")
        if event == "call":
            calls += 1
            if item.get("ok") is True:
                ok_count += 1
            else:
                errors += 1
        elif event == "cap_stop":
            cap_stops += 1

        input_tokens += _safe_int(item.get("input_tokens"))
        cached_tokens += _safe_int(item.get("cached_tokens"))
        output_tokens += _safe_int(item.get("output_tokens"))
        estimated_usd += float(item["estimated_usd"])

    return {
        "lines": len(entries),
        "calls": calls,
        "ok": ok_count,
        "errors": errors,
        "cap_stops": cap_stops,
        "input_tokens": input_tokens,
        "cached_tokens": cached_tokens,
        "output_tokens": output_tokens,
        "estimated_usd": round(estimated_usd, 8),
    }


def _is_retryable_status(status: int) -> bool:
    return status == 429 or 500 <= status <= 599


class GeminiClient:
    """Client for Gemini generateContent with JSONL ledger and pre-call cap."""

    def __init__(
        self,
        ledger_path: str | Path,
        cap_usd: float = DEFAULT_CAP_USD,
        transport=None,
        model: str = MODEL,
        next_call_estimate_usd: float = DEFAULT_NEXT_CALL_ESTIMATE_USD,
    ) -> None:
        self.ledger_path = Path(ledger_path)
        self.cap_usd = _validate_non_negative_finite(cap_usd, "cap_usd")
        self.transport = transport if transport is not None else _default_transport
        self.model = model
        self.next_call_estimate_usd = _validate_non_negative_finite(
            next_call_estimate_usd, "next_call_estimate_usd"
        )

    def _endpoint_url(self) -> str:
        return (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )

    def _append_ledger(self, record: dict) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        prefix = ""
        if self.ledger_path.exists() and self.ledger_path.stat().st_size > 0:
            with self.ledger_path.open("rb") as rfh:
                rfh.seek(-1, os.SEEK_END)
                if rfh.read(1) != b"\n":
                    prefix = "\n"
        line = prefix + json.dumps(record, allow_nan=False) + "\n"
        with self.ledger_path.open("a", encoding="utf-8") as fh:
            fh.write(line)

    def spent(self) -> float:
        """Return total estimated_usd summed over ledger lines."""
        total = 0.0
        for item in _read_ledger_lines(self.ledger_path):
            total += float(item["estimated_usd"])
        return total

    def generate(
        self,
        body: dict,
        invoice_id: str,
        max_retries: int = 2,
    ) -> dict:
        """Call generateContent with pre-call cap check, retries, and ledger logging."""
        api_key = os.environ.get(ENV_API_KEY)
        if not api_key:
            return {
                "ok": False,
                "text": None,
                "error": f"{ENV_API_KEY} is not set",
                "tries": 0,
                "cap_stopped": False,
                "ledger_damaged": False,
                "model_mismatch": False,
                "billing_error": False,
                "response_model": None,
            }

        retries = max(0, int(max_retries))
        max_tries = retries + 1
        url = self._endpoint_url()
        body_bytes = json.dumps(body).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }

        last_error = "unknown error"
        last_response_model: str | None = None
        tries = 0

        for try_num in range(1, max_tries + 1):
            try:
                spent_usd = self.spent()
            except (LedgerCorruptedError, OSError) as exc:
                err_msg = scrub(f"ledger damaged or unreadable: {exc}")
                if _is_jsonl_ledger(self.ledger_path):
                    try:
                        self._append_ledger(
                            {
                                "ts": _now_iso(),
                                "event": "ledger_damaged",
                                "model": self.model,
                                "response_model": None,
                                "invoice_id": invoice_id,
                                "try": try_num,
                                "ok": False,
                                "error": err_msg,
                                "http_status": None,
                                "input_tokens": 0,
                                "cached_tokens": 0,
                                "output_tokens": 0,
                                "estimated_usd": 0.0,
                                "latency_s": 0.0,
                            }
                        )
                    except OSError:
                        pass
                return {
                    "ok": False,
                    "text": None,
                    "error": err_msg,
                    "tries": tries,
                    "cap_stopped": False,
                    "ledger_damaged": True,
                    "model_mismatch": False,
                    "billing_error": False,
                    "response_model": None,
                }

            if not ((spent_usd + self.next_call_estimate_usd) <= self.cap_usd):
                reason = (
                    f"cap stop: spent {spent_usd:.6f} + estimate "
                    f"{self.next_call_estimate_usd:.6f} > cap {self.cap_usd:.6f}"
                )
                self._append_ledger(
                    {
                        "ts": _now_iso(),
                        "event": "cap_stop",
                        "model": self.model,
                        "response_model": None,
                        "invoice_id": invoice_id,
                        "try": try_num,
                        "ok": False,
                        "error": scrub(reason),
                        "http_status": None,
                        "input_tokens": 0,
                        "cached_tokens": 0,
                        "output_tokens": 0,
                        "estimated_usd": 0.0,
                        "latency_s": 0.0,
                    }
                )
                return {
                    "ok": False,
                    "text": None,
                    "error": scrub(reason),
                    "tries": tries,
                    "cap_stopped": True,
                    "ledger_damaged": False,
                    "model_mismatch": False,
                    "billing_error": False,
                    "response_model": last_response_model,
                }

            tries = try_num
            t0 = time.monotonic()
            http_status: int | None = None
            response: object = None
            network_error: str | None = None

            try:
                http_status, response = self.transport(url, body_bytes, headers)
            except (
                urllib.error.URLError,
                http.client.HTTPException,
                TimeoutError,
                OSError,
            ) as exc:
                network_error = scrub(f"network error ({type(exc).__name__}): {exc}")
            except Exception as exc:
                err_msg = scrub(f"transport error ({type(exc).__name__}): {exc}")
                latency_s = round(time.monotonic() - t0, 4)
                self._append_ledger(
                    {
                        "ts": _now_iso(),
                        "event": "call",
                        "model": self.model,
                        "response_model": None,
                        "invoice_id": invoice_id,
                        "try": try_num,
                        "ok": False,
                        "error": err_msg,
                        "http_status": None,
                        "input_tokens": 0,
                        "cached_tokens": 0,
                        "output_tokens": 0,
                        "estimated_usd": 0.0,
                        "latency_s": latency_s,
                    }
                )
                return {
                    "ok": False,
                    "text": None,
                    "error": err_msg,
                    "tries": tries,
                    "cap_stopped": False,
                    "ledger_damaged": False,
                    "model_mismatch": False,
                    "billing_error": False,
                    "response_model": None,
                }

            latency_s = round(time.monotonic() - t0, 4)

            if network_error is not None:
                last_error = network_error
                self._append_ledger(
                    {
                        "ts": _now_iso(),
                        "event": "call",
                        "model": self.model,
                        "response_model": None,
                        "invoice_id": invoice_id,
                        "try": try_num,
                        "ok": False,
                        "error": network_error,
                        "http_status": None,
                        "input_tokens": 0,
                        "cached_tokens": 0,
                        "output_tokens": 0,
                        "estimated_usd": 0.0,
                        "latency_s": latency_s,
                    }
                )
                if try_num < max_tries:
                    continue
                return {
                    "ok": False,
                    "text": None,
                    "error": last_error,
                    "tries": tries,
                    "cap_stopped": False,
                    "ledger_damaged": False,
                    "model_mismatch": False,
                    "billing_error": False,
                    "response_model": None,
                }

            status = _safe_int(http_status)
            in_tok, cached_tok, out_tok = _extract_usage(response)
            est_usd = _estimate_cost_usd(in_tok, cached_tok, out_tok)
            resp_model = (
                response.get("modelVersion")
                if isinstance(response, dict) and isinstance(response.get("modelVersion"), str)
                else None
            )
            safe_resp_model = scrub(resp_model) if isinstance(resp_model, str) else None
            last_response_model = safe_resp_model

            if 200 <= status <= 299:
                if isinstance(response, dict) and "_raw_error" in response:
                    err_msg = scrub(_extract_error_message(response, status))
                    self._append_ledger(
                        {
                            "ts": _now_iso(),
                            "event": "call",
                            "model": self.model,
                            "response_model": None,
                            "invoice_id": invoice_id,
                            "try": try_num,
                            "ok": False,
                            "error": err_msg,
                            "http_status": status,
                            "input_tokens": 0,
                            "cached_tokens": 0,
                            "output_tokens": 0,
                            "estimated_usd": 0.0,
                            "latency_s": latency_s,
                        }
                    )
                    return {
                        "ok": False,
                        "text": None,
                        "error": err_msg,
                        "tries": tries,
                        "cap_stopped": False,
                        "ledger_damaged": False,
                        "model_mismatch": False,
                        "billing_error": False,
                        "response_model": None,
                    }

                if resp_model not in ACCEPTED_RESPONSE_MODELS:
                    err_msg = scrub(
                        f"model mismatch: response modelVersion {safe_resp_model!r} "
                        f"not in {sorted(ACCEPTED_RESPONSE_MODELS)}"
                    )
                    self._append_ledger(
                        {
                            "ts": _now_iso(),
                            "event": "call",
                            "model": self.model,
                            "response_model": safe_resp_model,
                            "invoice_id": invoice_id,
                            "try": try_num,
                            "ok": False,
                            "error": err_msg,
                            "http_status": status,
                            "input_tokens": in_tok,
                            "cached_tokens": cached_tok,
                            "output_tokens": out_tok,
                            "estimated_usd": est_usd,
                            "latency_s": latency_s,
                        }
                    )
                    return {
                        "ok": False,
                        "text": None,
                        "error": err_msg,
                        "tries": tries,
                        "cap_stopped": False,
                        "ledger_damaged": False,
                        "model_mismatch": True,
                        "billing_error": False,
                        "response_model": safe_resp_model,
                    }

                text = scrub(_extract_text(response))
                self._append_ledger(
                    {
                        "ts": _now_iso(),
                        "event": "call",
                        "model": self.model,
                        "response_model": safe_resp_model,
                        "invoice_id": invoice_id,
                        "try": try_num,
                        "ok": True,
                        "error": None,
                        "http_status": status,
                        "input_tokens": in_tok,
                        "cached_tokens": cached_tok,
                        "output_tokens": out_tok,
                        "estimated_usd": est_usd,
                        "latency_s": latency_s,
                    }
                )
                return {
                    "ok": True,
                    "text": text,
                    "error": None,
                    "tries": tries,
                    "cap_stopped": False,
                    "ledger_damaged": False,
                    "model_mismatch": False,
                    "billing_error": False,
                    "response_model": safe_resp_model,
                }

            err_msg = scrub(_extract_error_message(response, status))
            is_billing_error = status == 402 or (
                not _is_retryable_status(status) and "billing" in err_msg.lower()
            )
            last_error = err_msg
            self._append_ledger(
                {
                    "ts": _now_iso(),
                    "event": "call",
                    "model": self.model,
                    "response_model": safe_resp_model,
                    "invoice_id": invoice_id,
                    "try": try_num,
                    "ok": False,
                    "error": err_msg,
                    "http_status": status,
                    "input_tokens": in_tok,
                    "cached_tokens": cached_tok,
                    "output_tokens": out_tok,
                    "estimated_usd": est_usd,
                    "latency_s": latency_s,
                }
            )
            if is_billing_error:
                return {
                    "ok": False,
                    "text": None,
                    "error": last_error,
                    "tries": tries,
                    "cap_stopped": False,
                    "ledger_damaged": False,
                    "model_mismatch": False,
                    "billing_error": True,
                    "response_model": safe_resp_model,
                }
            if _is_retryable_status(status) and try_num < max_tries:
                continue
            return {
                "ok": False,
                "text": None,
                "error": last_error,
                "tries": tries,
                "cap_stopped": False,
                "ledger_damaged": False,
                "model_mismatch": False,
                "billing_error": False,
                "response_model": safe_resp_model,
            }

        return {
            "ok": False,
            "text": None,
            "error": scrub(last_error),
            "tries": tries,
            "cap_stopped": False,
            "ledger_damaged": False,
            "model_mismatch": False,
            "billing_error": False,
            "response_model": last_response_model,
        }
