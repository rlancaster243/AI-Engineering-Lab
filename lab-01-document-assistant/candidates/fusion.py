#!/usr/bin/env python3
"""Reciprocal rank fusion hybrid retriever for WP-4c candidate c (I2).

Implements pre-registration section 3c (``docs/engineering/wp4c-preregistration.md``):
    fused(d) = 1/(60 + rank_a(d)) + 1/(60 + rank_b(d))
where rank_a is the 1-based dense rank over all records by the baseline
``Retriever`` rule (cosine rounded to 9 significant digits descending, ties by
chunk id ascending) and rank_b is the 1-based BM25 rank over the chunks with a
positive BM25 score (raw BM25 score descending, ties by chunk id ascending).
A chunk without a BM25 rank adds nothing from the lexical side.  Constant 60,
equal weights; ties by the raw unrounded dense cosine descending, then chunk
id ascending.

Public interface (``docs/engineering/lab01-wp4c-steps45-contract.md``, I2):
    RrfRetriever(dense, lexical, constant=60)
    RrfRetriever.retrieve(question, k=4) -> list of hit dicts

Standard library only.  ``dense`` is a ``retriever.Retriever``; this module
calls its ``_raw_cosines(question)`` exactly once per retrieval and never
calls ``dense.retrieve``.  ``lexical`` is a ``lexical.Bm25Retriever``.
"""

from __future__ import annotations

import math
from typing import Any

DEFAULT_CONSTANT = 60


class RrfRetriever:
    """Hybrid retriever fusing the dense and BM25 rankings with RRF."""

    def __init__(
        self, dense: Any, lexical: Any, constant: float = DEFAULT_CONSTANT
    ) -> None:
        if isinstance(constant, bool) or not isinstance(constant, (int, float)):
            raise TypeError(
                f"constant must be a positive number, got {constant!r}"
            )
        if not math.isfinite(float(constant)) or constant <= 0:
            raise ValueError(
                f"constant must be a positive finite number, got {constant!r}"
            )
        self._dense = dense
        self._lexical = lexical
        self._constant = constant

    def retrieve(self, question: str, k: int = 4) -> list[dict]:
        """Return at most ``k`` hits ranked by raw fused score.

        Each hit dict has ``rank`` (1-based), ``id``, ``score`` (raw fused
        value rounded to 9 significant digits), ``own_score`` (the dense
        9-significant-digit cosine), ``text_sha256`` and ``text``.  All
        records take part in the fused ranking (every chunk has a dense rank);
        only the first ``k`` are returned.  Fused scores are non-increasing.
        """
        if not isinstance(question, str):
            raise TypeError(
                f"question must be a string, got {type(question).__name__}"
            )
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f"k must be an integer (not bool), got {k!r}")
        if k <= 0:
            return []

        # Use the baseline Retriever's raw cosines exactly once for this
        # question; do not call dense.retrieve or re-embed.
        pairs = self._dense._raw_cosines(question)
        if not pairs:
            return []

        # Dense ranking by the Retriever's own rule: round each cosine to 9
        # significant digits, sort by (-rounded_score, id).  Keep the raw
        # unrounded cosine for the final tiebreak and the dense rank.
        dense_entries: list[tuple[float, str, dict, float]] = []
        for record, raw_cosine in pairs:
            rounded_cosine = float(format(raw_cosine, ".9g"))
            dense_entries.append(
                (rounded_cosine, record["id"], record, raw_cosine)
            )
        dense_entries.sort(key=lambda item: (-item[0], item[1]))

        dense_rank: dict[str, int] = {}
        for rank_a, (_rounded, record_id, _record, _raw) in enumerate(
            dense_entries, 1
        ):
            dense_rank[record_id] = rank_a

        # BM25 ranking over chunks with a positive raw BM25 score: raw score
        # descending, ties by chunk id ascending.  Chunks with no positive
        # BM25 score get no rank_b and add nothing to the fused score.
        lexical_scores = self._lexical.raw_scores(question)
        lexical_ordered = sorted(
            (
                (raw_score, record_id)
                for record_id, raw_score in lexical_scores.items()
                if raw_score > 0.0
            ),
            key=lambda item: (-item[0], item[1]),
        )
        lexical_rank: dict[str, int] = {}
        for rank_b, (_raw_score, record_id) in enumerate(lexical_ordered, 1):
            lexical_rank[record_id] = rank_b

        fused_entries: list[tuple[float, float, str, dict, float]] = []
        for rounded_cosine, record_id, record, raw_cosine in dense_entries:
            fused = 1.0 / (self._constant + dense_rank[record_id])
            rank_b = lexical_rank.get(record_id)
            if rank_b is not None:
                fused += 1.0 / (self._constant + rank_b)
            fused_entries.append(
                (fused, raw_cosine, record_id, record, rounded_cosine)
            )
        # Raw fused score descending, then raw unrounded dense cosine
        # descending, then chunk id ascending.
        fused_entries.sort(key=lambda item: (-item[0], -item[1], item[2]))

        hits: list[dict] = []
        for rank, (
            fused,
            _raw_cosine,
            record_id,
            record,
            rounded_cosine,
        ) in enumerate(fused_entries[:k], 1):
            hits.append(
                {
                    "rank": rank,
                    "id": record_id,
                    "score": float(format(fused, ".9g")),
                    "own_score": rounded_cosine,
                    "text_sha256": record["text_sha256"],
                    "text": record["text"],
                }
            )
        return hits
