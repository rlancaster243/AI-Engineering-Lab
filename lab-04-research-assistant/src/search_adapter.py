"""Adapter contract, hit validation, safe execution, and adapter selector for WP-4."""

import math

from fake_search import FakeSearch


HIT_KEYS = frozenset(("source", "start_line", "end_line", "score", "text"))
MAX_HITS = 10
DEFAULT_ADAPTER = "fake"


def validate_hits(hits, manifest_sources):
    """Return an error reason if hits violate the WP-4 contract, else None."""
    if not isinstance(hits, list):
        return f"hits must be a list, got {type(hits).__name__}"
    if len(hits) > MAX_HITS:
        return f"too many hits: {len(hits)} exceeds limit {MAX_HITS}"
    for index, hit in enumerate(hits):
        if not isinstance(hit, dict):
            return f"hit {index} must be a dict"
        keys = set(hit.keys())
        if keys != HIT_KEYS:
            missing = sorted(HIT_KEYS - keys)
            extra = sorted(keys - HIT_KEYS)
            parts = []
            if missing:
                parts.append(f"missing keys {missing}")
            if extra:
                parts.append(f"unexpected keys {extra}")
            return f"hit {index} has invalid key set: " + "; ".join(parts)
        source = hit["source"]
        if not isinstance(source, str) or source not in manifest_sources:
            return f"hit {index} references unlisted source {source!r}"
        start, end = hit["start_line"], hit["end_line"]
        if type(start) is not int or type(end) is not int or not (1 <= start <= end):
            return f"hit {index} has invalid line bounds {start!r}..{end!r}"
        score = hit["score"]
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not math.isfinite(score):
            return f"hit {index} has non-number score {score!r}"
        if not isinstance(hit["text"], str):
            return f"hit {index} has non-string text"
    order_keys = [(-hit["score"], hit["source"], hit["start_line"]) for hit in hits]
    if order_keys != sorted(order_keys):
        return "hits are not in contract order"
    return None


def safe_search(adapter, query, manifest_sources):
    """Call adapter.search(query) and return (hits, error_reason)."""
    try:
        hits = adapter.search(query)
    except Exception as exc:
        return [], f"{type(exc).__name__}: {exc}"
    error = validate_hits(hits, manifest_sources)
    if error is not None:
        return [], error
    return hits, None


class FakeAdapter:
    """Adapter wrapper around the existing FakeSearch implementation."""

    name = "fake"

    def __init__(self, corpus):
        self._search = FakeSearch(corpus)

    def search(self, query):
        return self._search.search(query)


ADAPTERS = {
    DEFAULT_ADAPTER: FakeAdapter,
}


def select_adapter(name, corpus):
    """Return an adapter instance for name, or an error record dict if unknown."""
    if not isinstance(name, str) or name not in ADAPTERS:
        return {"adapter": name, "reason": f"unknown adapter: {name!r}"}
    return ADAPTERS[name](corpus)
