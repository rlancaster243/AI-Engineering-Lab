"""Minimal Gemini REST speech client (STT/TTS) with fail-closed spend ledger."""

import base64
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request
import wave

from speech_models import estimate_cost_usd

ENV_API_KEY = "GEMINI_API_KEY"
DEFAULT_CAP_USD = 25.0
DEFAULT_NEXT_CALL_ESTIMATE_USD = 0.02
DEFAULT_TIMEOUT_S = 180
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
_KEY_RE = re.compile(r"AIza[0-9A-Za-z_\-]{10,}")


class SpeechClientError(Exception):
    """Base error for Gemini speech client failures."""

    def __init__(self, message=""):
        super().__init__(scrub(message))


class MissingApiKeyError(SpeechClientError):
    """Raised when GEMINI_API_KEY is missing or blank."""


class LedgerCorruptedError(SpeechClientError):
    """Raised when the spend ledger cannot be safely parsed."""


class SpendCapReachedError(SpeechClientError):
    """Raised when the next call could exceed the configured spend cap."""


class AllModelsExhaustedError(SpeechClientError):
    """Raised when no model in the fallback chain succeeded."""


def key_is_set() -> bool:
    return bool((os.environ.get(ENV_API_KEY) or "").strip())


def scrub(text: str) -> str:
    s = "" if text is None else str(text)
    key = os.environ.get(ENV_API_KEY) or ""
    if key:
        s = s.replace(key, "[REDACTED]")
    return _KEY_RE.sub("[REDACTED]", s)


def _reject_duplicate_keys(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"duplicate JSON key: {k!r}")
        obj[k] = v
    return obj


def _is_jsonl_ledger(path: Path) -> bool:
    try:
        raw = path.read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeDecodeError):
        return False
    for line in raw.splitlines():
        s = line.strip()
        if not s or not s.startswith("{"):
            continue
        try:
            if isinstance(json.loads(s), dict):
                return True
        except ValueError:
            continue
    return False


def spent(ledger_path) -> float:
    path = Path(ledger_path)
    if not path.exists():
        return 0.0
    try:
        text = path.read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeDecodeError) as exc:
        raise LedgerCorruptedError(scrub(f"ledger unreadable: {exc}")) from exc
    total = 0.0
    for idx, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s:
            continue
        try:
            row = json.loads(s, object_pairs_hook=_reject_duplicate_keys)
        except (ValueError, TypeError) as exc:
            raise LedgerCorruptedError(scrub(f"bad JSON on line {idx}: {exc}")) from exc
        if not isinstance(row, dict):
            raise LedgerCorruptedError(scrub(f"line {idx} is not a JSON object"))
        val = row.get("estimated_usd")
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise LedgerCorruptedError(scrub(f"line {idx} invalid estimated_usd"))
        try:
            fval = float(val)
        except OverflowError as exc:
            raise LedgerCorruptedError(scrub(f"line {idx} estimated_usd overflow")) from exc
        if not math.isfinite(fval) or fval < 0:
            raise LedgerCorruptedError(scrub(f"line {idx} estimated_usd out of range"))
        total += fval
        if not math.isfinite(total):
            raise LedgerCorruptedError(scrub(f"line {idx} ledger total overflow"))
    return total


def _append_ledger_row(ledger_path: Path, row: dict) -> None:
    path = Path(ledger_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    prefix = b""
    if path.exists() and path.stat().st_size > 0:
        with path.open("rb") as f:
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                prefix = b"\n"
    payload = prefix + (json.dumps(row, ensure_ascii=False) + "\n").encode("utf-8")
    with path.open("ab") as f:
        f.write(payload)


def _iter_parts(resp: dict):
    for cand in resp.get("candidates") or []:
        if isinstance(cand, dict):
            for part in (cand.get("content") or {}).get("parts") or []:
                if isinstance(part, dict):
                    yield part


def extract_stt_text(resp: dict) -> tuple[str, str]:
    trans_parts, text_parts = [], []
    for part in _iter_parts(resp):
        at = part.get("audioTranscription")
        if isinstance(at, dict) and isinstance(at.get("text"), str):
            trans_parts.append(at["text"])
        if not part.get("thought") and isinstance(part.get("text"), str):
            text_parts.append(part["text"])
    if trans_parts:
        text, shape = " ".join(trans_parts).strip(), "audioTranscription"
    else:
        text, shape = " ".join(text_parts).strip(), "text"
    low = text.lower()
    if low.startswith("thought\n") or low.startswith("thought\r\n"):
        text = text.split("\n", 1)[1].strip()
    return scrub(text), shape


def extract_tts_wav(resp: dict) -> bytes | None:
    for part in _iter_parts(resp):
        data = (part.get("inlineData") or {}).get("data")
        if isinstance(data, str) and data:
            raw = base64.b64decode(data)
            if raw.startswith(b"RIFF"):
                return raw
            buf = io.BytesIO()
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(raw)
            return buf.getvalue()
    return None


def _default_transport(url, headers, body_bytes, timeout_s) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body_bytes, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.getcode(), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def _validate_amount(name: str, value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a non-negative finite number")
    fval = float(value)
    if not math.isfinite(fval) or fval < 0:
        raise ValueError(f"{name} must be a non-negative finite number")
    return fval


def _usage(resp: dict, model: str) -> tuple[int, int, float, str]:
    meta = resp.get("usageMetadata") if isinstance(resp, dict) else None
    meta = meta if isinstance(meta, dict) else {}
    inp = int(meta.get("promptTokenCount") or 0) + int(meta.get("toolUsePromptTokenCount") or 0)
    out = int(meta.get("candidatesTokenCount") or 0) + int(meta.get("thoughtsTokenCount") or 0)
    rmodel = scrub(resp.get("modelVersion") or "") if isinstance(resp, dict) else ""
    return inp, out, estimate_cost_usd(model, inp, out), rmodel


def _make_row(event, model, response_model, model_index, fallback_reason, case_id,
              turn, try_num, direction, ok, error, http_status, input_tokens,
              output_tokens_incl_thinking, estimated_usd, latency_s) -> dict:
    return {
        "ts": datetime.now(timezone.utc).isoformat(), "event": event, "model": model,
        "response_model": response_model, "model_index": model_index,
        "fallback_reason": fallback_reason, "case_id": case_id, "turn": turn,
        "try_num": try_num, "direction": direction, "ok": ok, "error": scrub(error),
        "http_status": http_status, "input_tokens": input_tokens,
        "output_tokens_incl_thinking": output_tokens_incl_thinking,
        "estimated_usd": estimated_usd, "latency_s": round(latency_s, 4),
    }


class GeminiSpeechClient:
    """Calls Gemini STT/TTS models with spend-cap enforcement and model fallback."""

    def __init__(self, ledger_path, cap_usd=DEFAULT_CAP_USD,
                 next_call_estimate_usd=DEFAULT_NEXT_CALL_ESTIMATE_USD,
                 transport=None, sleep_fn=None, timeout_s=DEFAULT_TIMEOUT_S):
        self.ledger_path = Path(ledger_path)
        self.cap_usd = _validate_amount("cap_usd", cap_usd)
        self.next_call_estimate_usd = _validate_amount("next_call_estimate_usd", next_call_estimate_usd)
        self._transport = transport or _default_transport
        self._sleep_fn = sleep_fn or time.sleep
        self.timeout_s = timeout_s
        self.exhausted_models: set[str] = set()

    def _record(self, *args, **kwargs):
        _append_ledger_row(self.ledger_path, _make_row(*args, **kwargs))

    def _pre_call_check(self, model, model_index, case_id, turn, try_num, direction):
        if not key_is_set():
            raise MissingApiKeyError(scrub("GEMINI_API_KEY is not set"))
        try:
            cur_spent = spent(self.ledger_path)
        except LedgerCorruptedError as exc:
            if _is_jsonl_ledger(self.ledger_path):
                self._record("ledger_damaged", model, "", model_index, "", case_id, turn,
                             try_num, direction, False, str(exc), None, 0, 0, 0.0, 0.0)
            raise
        if cur_spent + self.next_call_estimate_usd > self.cap_usd:
            self._record("cap_stop", model, "", model_index, "", case_id, turn,
                         try_num, direction, False, "spend cap reached", None, 0, 0, 0.0, 0.0)
            raise SpendCapReachedError(scrub("spend cap reached"))

    def _call_chain(self, models, body, case_id, turn, direction, expect_audio=False):
        body_bytes = json.dumps(body).encode("utf-8")
        for idx, model in enumerate(models):
            if model in self.exhausted_models:
                continue
            url = API_URL.format(model=model)
            for try_num in (1, 2, 3):
                self._pre_call_check(model, idx, case_id, turn, try_num, direction)
                headers = {"Content-Type": "application/json", "x-goog-api-key": os.environ[ENV_API_KEY]}
                t0 = time.monotonic()
                try:
                    status, raw = self._transport(url, headers, body_bytes, self.timeout_s)
                except Exception as exc:
                    self._record("call", model, "", idx, "transport_error", case_id, turn,
                                 try_num, direction, False, str(exc), None, 0, 0, 0.0, time.monotonic() - t0)
                    if try_num < 3:
                        self._sleep_fn(try_num)
                        continue
                    break
                lat = time.monotonic() - t0
                if status == 200:
                    try:
                        resp = json.loads(raw.decode("utf-8"))
                    except (UnicodeDecodeError, ValueError) as exc:
                        self._record("call", model, "", idx, "bad_json", case_id, turn,
                                     try_num, direction, False, str(exc), status, 0, 0, 0.0, lat)
                        break
                    inp, out, cost, rmodel = _usage(resp, model)
                    if expect_audio:
                        wav = extract_tts_wav(resp)
                        if not wav:
                            self._record("call", model, rmodel, idx, "no_audio", case_id, turn,
                                         try_num, direction, False, "no audio in response", status, inp, out, cost, lat)
                            break
                        self._record("call", model, rmodel, idx, "", case_id, turn,
                                     try_num, direction, True, "", status, inp, out, cost, lat)
                        return {"wav_bytes": wav, "model": model, "response_model": rmodel, "input_tokens": inp,
                                "output_tokens_incl_thinking": out, "estimated_usd": cost, "latency_s": lat}
                    text, shape = extract_stt_text(resp)
                    self._record("call", model, rmodel, idx, "", case_id, turn,
                                 try_num, direction, True, "", status, inp, out, cost, lat)
                    return {"text": text, "response_shape": shape, "model": model, "response_model": rmodel,
                            "input_tokens": inp, "output_tokens_incl_thinking": out, "estimated_usd": cost, "latency_s": lat}
                err_txt = raw.decode("utf-8", errors="replace")[:500]
                if status == 429:
                    self._record("call", model, "", idx, "http_429_exhausted", case_id, turn,
                                 try_num, direction, False, err_txt, status, 0, 0, 0.0, lat)
                    self.exhausted_models.add(model)
                    break
                if status == 404:
                    self._record("call", model, "", idx, "http_404", case_id, turn,
                                 try_num, direction, False, err_txt, status, 0, 0, 0.0, lat)
                    break
                if 500 <= status <= 599:
                    reason = "http_5xx_retry" if try_num < 3 else "http_5xx_retries_exhausted"
                    self._record("call", model, "", idx, reason, case_id, turn,
                                 try_num, direction, False, err_txt, status, 0, 0, 0.0, lat)
                    if try_num < 3:
                        self._sleep_fn(try_num)
                        continue
                    break
                self._record("call", model, "", idx, "http_4xx_fatal", case_id, turn,
                             try_num, direction, False, err_txt, status, 0, 0, 0.0, lat)
                raise SpeechClientError(scrub(f"fatal HTTP {status} from {model}: {err_txt}"))
        self._record("all_models_exhausted", "", "", -1, "all_models_exhausted", case_id, turn,
                     0, direction, False, "all models exhausted", None, 0, 0, 0.0, 0.0)
        raise AllModelsExhaustedError(scrub("all models exhausted"))

    def transcribe_wav(self, wav_bytes: bytes, models, case_id="", turn=0, direction="stt") -> dict:
        body = {"contents": [{"parts": [
            {"text": "Transcribe the spoken audio verbatim. Return only the transcript."},
            {"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(wav_bytes).decode("ascii")}},
        ]}]}
        return self._call_chain(models, body, case_id, turn, direction, expect_audio=False)

    def synthesize_wav(self, text: str, models, voice="Kore", case_id="", turn=0, direction="caller_tts") -> dict:
        body = {
            "contents": [{"parts": [{"text": text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
            },
        }
        return self._call_chain(models, body, case_id, turn, direction, expect_audio=True)
