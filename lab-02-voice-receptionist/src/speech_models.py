"""Speech model registry and cost estimation helpers for Lab 02 Scope B.

Stdlib Python 3 only. No network calls, no lab-03 imports.
"""

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class SpeechModelSpec:
    model_id: str
    kind: str
    input_price_per_m: float
    output_price_per_m: float
    price_source: str
    price_date: str
    response_shape: str


DEFAULT_STT_MODEL = "gemini-3.5-flash"
DEFAULT_STT_FALLBACKS = ("gemini-transcribe-1",)
DEFAULT_TTS_MODEL = "gemini-3.1-flash-tts-preview"
DEFAULT_TTS_FALLBACKS = (
    "gemini-3.8-flash-lite-tts",
    "gemini-2.5-flash-preview-tts",
    "gemini-3.8-flash-tts",
)

MODELS: dict[str, SpeechModelSpec] = {
    # STT models (USD per 1M tokens, Standard estimates)
    "gemini-3.5-flash": SpeechModelSpec(
        model_id="gemini-3.5-flash",
        kind="stt",
        input_price_per_m=1.50,
        output_price_per_m=9.00,
        price_source="LiteLLM price file",
        price_date="2026-12-21",
        response_shape="text",
    ),
    "gemini-transcribe-1": SpeechModelSpec(
        model_id="gemini-transcribe-1",
        kind="stt",
        input_price_per_m=1.25,
        output_price_per_m=7.50,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audioTranscription",
    ),
    "gemini-3.5-transcribe": SpeechModelSpec(
        model_id="gemini-3.5-transcribe",
        kind="stt",
        input_price_per_m=2.00,
        output_price_per_m=12.00,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audioTranscription",
    ),
    "gemini-4-helium": SpeechModelSpec(
        model_id="gemini-4-helium",
        kind="stt",
        input_price_per_m=1.50,
        output_price_per_m=7.50,
        price_source="https://ai.google.dev/gemini-api/docs/pricing (Helium = Hydrogen)",
        price_date="2026-12-21",
        response_shape="text",
    ),
    # TTS models (USD per 1M tokens, Standard estimates)
    "gemini-3.1-flash-tts-preview": SpeechModelSpec(
        model_id="gemini-3.1-flash-tts-preview",
        kind="tts",
        input_price_per_m=1.00,
        output_price_per_m=20.00,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audio",
    ),
    "gemini-3.8-flash-lite-tts": SpeechModelSpec(
        model_id="gemini-3.8-flash-lite-tts",
        kind="tts",
        input_price_per_m=0.50,
        output_price_per_m=6.00,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audio",
    ),
    "gemini-2.5-flash-preview-tts": SpeechModelSpec(
        model_id="gemini-2.5-flash-preview-tts",
        kind="tts",
        input_price_per_m=0.50,
        output_price_per_m=10.00,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audio",
    ),
    "gemini-3.8-flash-tts": SpeechModelSpec(
        model_id="gemini-3.8-flash-tts",
        kind="tts",
        input_price_per_m=0.50,
        output_price_per_m=9.00,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audio",
    ),
    "gemini-2.5-pro-preview-tts": SpeechModelSpec(
        model_id="gemini-2.5-pro-preview-tts",
        kind="tts",
        input_price_per_m=1.00,
        output_price_per_m=20.00,
        price_source="https://ai.google.dev/gemini-api/docs/pricing",
        price_date="2026-12-21",
        response_shape="audio",
    ),
}


class UnknownModelError(ValueError):
    """Raised when a speech model ID is unknown or has the wrong kind."""


def get_model(model_id: str, kind: str | None = None) -> SpeechModelSpec:
    """Return the SpeechModelSpec for model_id, optionally enforcing kind."""
    if model_id not in MODELS:
        raise UnknownModelError(f"unknown speech model: {model_id!r}")
    spec = MODELS[model_id]
    if kind is not None and spec.kind != kind:
        raise UnknownModelError(
            f"model {model_id!r} has kind {spec.kind!r}, expected {kind!r}"
        )
    return spec


def resolve_model_chain(
    primary: str,
    fallbacks: Iterable[str],
    kind: str,
) -> tuple[str, ...]:
    """Validate every model in primary + fallbacks and deduplicate preserving order."""
    chain: list[str] = []
    seen: set[str] = set()
    for model_id in (primary, *fallbacks):
        get_model(model_id, kind=kind)
        if model_id not in seen:
            seen.add(model_id)
            chain.append(model_id)
    return tuple(chain)


def estimate_cost_usd(
    model_id: str,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Estimate USD cost for a single speech API call, rounded to 8 decimals."""
    spec = get_model(model_id)
    in_tok = max(0, int(input_tokens))
    out_tok = max(0, int(output_tokens))
    cost = (
        (in_tok / 1_000_000.0) * spec.input_price_per_m
        + (out_tok / 1_000_000.0) * spec.output_price_per_m
    )
    return round(cost, 8)
