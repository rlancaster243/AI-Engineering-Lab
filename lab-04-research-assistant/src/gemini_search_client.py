"""Stdlib Gemini Google Search grounding client with fail-closed spend ledger."""
from __future__ import annotations

import json, math, os, re, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

MODEL = "gemini-4-helium"
ACCEPTED_RESPONSE_MODELS = frozenset({"gemini-4-helium", "gemini-helium"})
INPUT_PRICE_PER_M = 1.50
CACHED_INPUT_PRICE_PER_M = 0.075
OUTPUT_PRICE_PER_M = 7.50
PRICE_SOURCE = "harness rate table pricing_version gemini-standard-2026-12-13 (https://ai.google.dev/gemini-api/docs/pricing) + Russell 2026-12-20 10:48 AM CT"
PRICE_DATE = "2026-12-13"
ENV_API_KEY = "GEMINI_API_KEY"
ENV_FIRECRAWL_KEY = "FIRECRAWL_API_KEY"
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-4-helium:generateContent"
DEFAULT_CAP_USD = 25.0
DEFAULT_REQUEST_CAP = 40
DEFAULT_NEXT_CALL_ESTIMATE_USD = 0.05
DEFAULT_TIMEOUT_S = 180
PROMPT = "Answer this question about the Alder Quay Library using Google Search. If you cannot find a source that answers it, say 'no source found'. Question: "

_KEY_PATTERNS = (re.compile(r"AIza[0-9A-Za-z_-]{10,}"), re.compile(r"fc-[0-9A-Za-z_-]{10,}"))
_FORBIDDEN_LAB_SUBDIRS = frozenset({"outputs", "corpus", "tests"})


class LedgerCorruptedError(ValueError):
    """Raised when the spend ledger fails strict integrity validation."""


def key_is_set() -> bool:
    return bool(os.environ.get(ENV_API_KEY, "").strip())


def scrub(text: Any) -> str:
    s = "" if text is None else str(text)
    for env_name in (ENV_API_KEY, ENV_FIRECRAWL_KEY):
        val = os.environ.get(env_name, "")
        if val:
            s = s.replace(val, "[REDACTED]")
    for pat in _KEY_PATTERNS:
        s = pat.sub("[REDACTED]", s)
    return s


def scrub_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return scrub(obj)
    if isinstance(obj, dict):
        return {scrub(k): scrub_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub_obj(x) for x in obj]
    if isinstance(obj, tuple):
        return tuple(scrub_obj(x) for x in obj)
    return obj


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in pairs:
        if k in out:
            raise LedgerCorruptedError(f"duplicate JSON key: {k}")
        out[k] = v
    return out


def _is_jsonl_ledger(path: Path) -> bool:
    try:
        raw = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    for line in raw.splitlines():
        st = line.strip()
        if not st:
            continue
        if st.startswith("{"):
            try:
                if isinstance(json.loads(st), dict):
                    return True
            except (json.JSONDecodeError, ValueError):
                return True
    return False


def check_no_symlinks(path: Path | str) -> None:
    p = Path(os.path.abspath(str(path)))
    for candidate in (p, *p.parents):
        if os.path.islink(candidate):
            raise ValueError(f"symlink rejected: {candidate}")


def validate_safe_path(path: Path | str) -> Path:
    check_no_symlinks(path)
    p = Path(os.path.abspath(str(path)))
    parts = p.parts
    if ".github" in parts:
        raise ValueError(f"path inside .github rejected: {p}")
    for i, part in enumerate(parts):
        if part.startswith("lab-") and part != "lab-04-research-assistant":
            raise ValueError(f"path inside other lab rejected: {p}")
        if part == "lab-04-research-assistant" and i + 1 < len(parts) and parts[i + 1] in _FORBIDDEN_LAB_SUBDIRS:
            raise ValueError(f"path inside forbidden lab-04 subdir rejected: {p}")
    return p


def _valid_finite_nonneg(val: Any) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise LedgerCorruptedError("estimated_usd must be numeric non-bool")
    f = float(val)
    if not math.isfinite(f) or f < 0.0:
        raise LedgerCorruptedError("estimated_usd must be finite and >= 0")
    return f


def load_ledger_state(ledger_path: Path | str) -> tuple[float, int]:
    p = validate_safe_path(ledger_path)
    if not p.exists():
        return 0.0, 0
    try:
        text = p.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise LedgerCorruptedError(f"ledger read/utf8 error: {exc}") from exc
    total, live_calls = 0.0, 0
    for idx, line in enumerate(text.splitlines(), 1):
        st = line.strip()
        if not st:
            continue
        try:
            row = json.loads(st, object_pairs_hook=_reject_duplicate_keys)
        except LedgerCorruptedError:
            raise
        except (json.JSONDecodeError, ValueError) as exc:
            raise LedgerCorruptedError(f"invalid JSON on line {idx}") from exc
        if not isinstance(row, dict) or "estimated_usd" not in row:
            raise LedgerCorruptedError(f"invalid ledger row on line {idx}")
        total += _valid_finite_nonneg(row["estimated_usd"])
        if not math.isfinite(total):
            raise LedgerCorruptedError("running total is not finite")
        if row.get("event") in ("call", "model_mismatch"):
            live_calls += 1
    return total, live_calls


def _append_ledger_row(ledger_path: Path, row: dict[str, Any]) -> None:
    check_no_symlinks(ledger_path)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    needs_nl = False
    if ledger_path.exists() and ledger_path.stat().st_size > 0:
        with ledger_path.open("rb") as rf:
            rf.seek(-1, os.SEEK_END)
            needs_nl = rf.read(1) != b"\n"
    payload = ("\n" if needs_nl else "") + json.dumps(scrub_obj(row), sort_keys=True) + "\n"
    with ledger_path.open("a", encoding="utf-8") as wf:
        wf.write(payload)


def estimate_cost_usd(in_tok: int, cached_tok: int, out_tok: int) -> float:
    return (max(0, in_tok - cached_tok) * INPUT_PRICE_PER_M + max(0, cached_tok) * CACHED_INPUT_PRICE_PER_M + max(0, out_tok) * OUTPUT_PRICE_PER_M) / 1_000_000.0


def parse_grounded_response(raw_response: dict[str, Any], question_id: str, question_text: str) -> dict[str, Any]:
    raw = raw_response if isinstance(raw_response, dict) else {}
    cands = raw.get("candidates") if isinstance(raw.get("candidates"), list) else []
    cand = cands[0] if cands and isinstance(cands[0], dict) else {}
    parts = ((cand.get("content") or {}).get("parts") or []) if isinstance(cand.get("content"), dict) else []
    texts = [p["text"] for p in parts if isinstance(p, dict) and not p.get("thought") and isinstance(p.get("text"), str)]
    meta = cand.get("groundingMetadata") if isinstance(cand.get("groundingMetadata"), dict) else {}
    queries = [q for q in (meta.get("webSearchQueries") or []) if isinstance(q, str)]
    sources, titles = [], []
    for ch in meta.get("groundingChunks") or []:
        web = ch.get("web") if isinstance(ch, dict) and isinstance(ch.get("web"), dict) else None
        if web and isinstance(web.get("uri"), str):
            sources.append(web["uri"])
            titles.append(str(web.get("title", "")))
    answer = "\n".join(texts).strip()
    return scrub_obj({"id": question_id, "question": question_text, "requested_model": MODEL, "response_model": raw.get("modelVersion", ""), "ok": bool(answer), "answer": answer, "search_queries": queries, "sources": sources, "source_titles": titles, "error": None if answer else "empty answer"})


def default_transport(url: str, body: dict[str, Any], api_key: str, timeout_s: int) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": api_key})
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            data = json.loads(raw)
        except ValueError:
            data = {"error": {"message": scrub(raw)}}
        return exc.code, data if isinstance(data, dict) else {"error": str(data)}


class GeminiSearchClient:
    def __init__(self, ledger_path: Path | str, cap_usd: float = DEFAULT_CAP_USD, request_cap: int = DEFAULT_REQUEST_CAP, next_call_estimate_usd: float = DEFAULT_NEXT_CALL_ESTIMATE_USD, timeout_s: int = DEFAULT_TIMEOUT_S, transport: Callable[..., tuple[int, dict[str, Any]]] | None = None) -> None:
        if not math.isfinite(cap_usd) or cap_usd < 0 or request_cap < 0 or not math.isfinite(next_call_estimate_usd) or next_call_estimate_usd < 0:
            raise ValueError("invalid spend/request cap parameters")
        self.ledger_path = validate_safe_path(ledger_path)
        self.cap_usd, self.request_cap, self.next_call_estimate_usd, self.timeout_s = float(cap_usd), int(request_cap), float(next_call_estimate_usd), int(timeout_s)
        self.transport = transport or default_transport

    def _base_res(self, qid: str, qtext: str, try_num: int, **kw: Any) -> dict[str, Any]:
        return scrub_obj({"id": qid, "question": qtext, "try": try_num, "requested_model": MODEL, "response_model": "", "ok": False, "answer": "", "search_queries": [], "sources": [], "source_titles": [], "input_tokens": 0, "cached_tokens": 0, "output_tokens": 0, "estimated_usd": 0.0, "latency_ms": 0, "status": None, "ledger_damaged": False, "stopped_reason": None, "error": None, **kw})

    def _ledger_row(self, event: str, question_id: str, try_num: int, *, response_model: str = "", ok: bool = False, http_status: int | None = None, input_tokens: int = 0, cached_tokens: int = 0, output_tokens: int = 0, estimated_usd: float = 0.0, latency_ms: int = 0, error: str | None = None) -> dict[str, Any]:
        return {"ts": self._ts(), "event": event, "requested_model": MODEL, "response_model": response_model, "question_id": question_id, "try_num": try_num, "ok": ok, "http_status": http_status, "input_tokens": input_tokens, "cached_tokens": cached_tokens, "output_tokens": output_tokens, "estimated_usd": estimated_usd, "latency_ms": latency_ms, "error": error}

    def _ts(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def search(self, question_id: str, question_text: str, try_num: int = 1) -> dict[str, Any]:
        self.ledger_path = validate_safe_path(self.ledger_path)
        try:
            total_usd, live_calls = load_ledger_state(self.ledger_path)
        except LedgerCorruptedError as exc:
            if self.ledger_path.exists() and _is_jsonl_ledger(self.ledger_path):
                _append_ledger_row(self.ledger_path, self._ledger_row("ledger_damaged", question_id, try_num, error=scrub(exc)))
            return self._base_res(question_id, question_text, try_num, ledger_damaged=True, stopped_reason="ledger_damaged", error=scrub(exc))
        if total_usd + self.next_call_estimate_usd > self.cap_usd:
            _append_ledger_row(self.ledger_path, self._ledger_row("spend_cap_stop", question_id, try_num, error="spend cap reached"))
            return self._base_res(question_id, question_text, try_num, stopped_reason="spend_cap", error="spend cap reached")
        if live_calls >= self.request_cap:
            _append_ledger_row(self.ledger_path, self._ledger_row("request_cap_stop", question_id, try_num, error="request cap reached"))
            return self._base_res(question_id, question_text, try_num, stopped_reason="request_cap", error="request cap reached")
        if self.transport is default_transport and not key_is_set():
            return self._base_res(question_id, question_text, try_num, stopped_reason="missing_key", error=f"{ENV_API_KEY} not set")
        body = {"contents": [{"parts": [{"text": PROMPT + question_text}]}], "tools": [{"google_search": {}}]}
        t0 = time.monotonic()
        try:
            status, raw = self.transport(API_URL, body, os.environ.get(ENV_API_KEY, ""), self.timeout_s)
        except Exception as exc:
            latency_ms = int((time.monotonic() - t0) * 1000)
            _append_ledger_row(self.ledger_path, self._ledger_row("call", question_id, try_num, latency_ms=latency_ms, error=scrub(exc)))
            return self._base_res(question_id, question_text, try_num, latency_ms=latency_ms, error=scrub(exc))
        latency_ms = int((time.monotonic() - t0) * 1000)
        raw = scrub_obj(raw if isinstance(raw, dict) else {"raw": str(raw)})
        usage = raw.get("usageMetadata") if isinstance(raw.get("usageMetadata"), dict) else {}
        in_tok = int(usage.get("promptTokenCount", 0) or 0)
        cached_tok = int(usage.get("cachedContentTokenCount", 0) or 0)
        out_tok = int(usage.get("candidatesTokenCount", 0) or 0) + int(usage.get("thoughtsTokenCount", 0) or 0)
        cost = round(estimate_cost_usd(in_tok, cached_tok, out_tok), 8)
        resp_model = str(raw.get("modelVersion", ""))
        if status != 200:
            err = scrub(json.dumps(raw.get("error", raw)))
            _append_ledger_row(self.ledger_path, self._ledger_row("call", question_id, try_num, response_model=resp_model, ok=False, http_status=status, input_tokens=in_tok, cached_tokens=cached_tok, output_tokens=out_tok, estimated_usd=cost, latency_ms=latency_ms, error=err))
            return self._base_res(question_id, question_text, try_num, status=status, response_model=resp_model, input_tokens=in_tok, cached_tokens=cached_tok, output_tokens=out_tok, estimated_usd=cost, latency_ms=latency_ms, error=err)
        if resp_model not in ACCEPTED_RESPONSE_MODELS:
            err = f"unexpected model: {resp_model}"
            _append_ledger_row(self.ledger_path, self._ledger_row("model_mismatch", question_id, try_num, response_model=resp_model, ok=False, http_status=status, input_tokens=in_tok, cached_tokens=cached_tok, output_tokens=out_tok, estimated_usd=cost, latency_ms=latency_ms, error=err))
            return self._base_res(question_id, question_text, try_num, status=status, response_model=resp_model, input_tokens=in_tok, cached_tokens=cached_tok, output_tokens=out_tok, estimated_usd=cost, latency_ms=latency_ms, stopped_reason="model_mismatch", error=err)
        parsed = parse_grounded_response(raw, question_id, question_text)
        _append_ledger_row(self.ledger_path, self._ledger_row("call", question_id, try_num, response_model=resp_model, ok=parsed["ok"], http_status=status, input_tokens=in_tok, cached_tokens=cached_tok, output_tokens=out_tok, estimated_usd=cost, latency_ms=latency_ms, error=parsed["error"]))
        return scrub_obj({**parsed, "try": try_num, "status": status, "input_tokens": in_tok, "cached_tokens": cached_tok, "output_tokens": out_tok, "estimated_usd": cost, "latency_ms": latency_ms, "ledger_damaged": False, "stopped_reason": None})
