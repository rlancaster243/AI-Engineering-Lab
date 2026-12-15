#!/usr/bin/env python3
"""Cosine-similarity checks for vectors (WP-4, CF-7).

Vectors are compared by cosine similarity with a tolerance, never by byte
identity or exact equality. Standard library only.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

COSINE_MIN = 0.99999


def _as_finite_floats(vector: Any, label: str) -> list[float]:
    """Return ``vector`` as a list of finite floats, or raise ValueError."""
    if vector is None or isinstance(vector, (str, bytes, bytearray)):
        raise ValueError(f"{label} must be a sequence of numbers")
    try:
        items = list(vector)
    except TypeError as exc:
        raise ValueError(f"{label} must be a sequence of numbers") from exc
    result: list[float] = []
    for index, value in enumerate(items):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(
                f"{label}[{index}] is not a number: {type(value).__name__}"
            )
        number = float(value)
        if not math.isfinite(number):
            raise ValueError(f"{label}[{index}] is not finite")
        result.append(number)
    return result


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    """Cosine similarity of two vectors; ValueError on bad length or norm."""
    va = _as_finite_floats(a, "a")
    vb = _as_finite_floats(b, "b")
    if len(va) != len(vb):
        raise ValueError(
            f"vector lengths differ: {len(va)} != {len(vb)}"
        )
    if not va:
        raise ValueError("zero norm vector")
    norm_a = math.sqrt(math.fsum(x * x for x in va))
    norm_b = math.sqrt(math.fsum(y * y for y in vb))
    if norm_a == 0.0 or norm_b == 0.0:
        raise ValueError("zero norm vector")
    if not (math.isfinite(norm_a) and math.isfinite(norm_b)):
        raise ValueError("vector norm is not finite")
    dot = math.fsum(x * y for x, y in zip(va, vb))
    value = dot / (norm_a * norm_b)
    # Floating-point rounding may put a cosine a hair outside [-1, 1].
    if value > 1.0:
        value = 1.0
    elif value < -1.0:
        value = -1.0
    return float(value)


def min_cosine(pairs: Iterable[Any]) -> tuple[float, int]:
    """Return (smallest cosine, its index); (1.0, -1) for an empty list."""
    best = 1.0
    best_index = -1
    for index, pair in enumerate(pairs):
        try:
            a, b = pair
        except (TypeError, ValueError) as exc:
            raise ValueError(f"pair {index} is not a pair of vectors") from exc
        value = cosine(a, b)
        if best_index == -1 or value < best:
            best = value
            best_index = index
    if best_index == -1:
        return (1.0, -1)
    return (float(best), best_index)


def check_pairs(
    pairs: Iterable[Any], tol: float = COSINE_MIN
) -> list[str]:
    """Return one problem string per pair whose cosine is below ``tol``.

    Invalid pairs (unequal length, zero norm, non-finite or non-numeric
    components) are reported as problems instead of raising.
    """
    problems: list[str] = []
    for index, pair in enumerate(pairs):
        try:
            a, b = pair
            value = cosine(a, b)
        except (TypeError, ValueError) as exc:
            problems.append(f"pair {index}: {exc}")
            continue
        if value < tol:
            problems.append(
                f"pair {index}: cosine {value:.9g} below {tol:.9g}"
            )
    return problems
