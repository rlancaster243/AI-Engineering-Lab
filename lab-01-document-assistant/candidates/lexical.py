#!/usr/bin/env python3
"""BM25 lexical retriever for WP-4c candidate b (I1).

Implements pre-registration section 3b (``docs/engineering/wp4c-preregistration.md``)
with the fixed tokenizer, Lucene-style idf, k1 = 1.2, b = 0.75, raw term
frequency, query-token multiplicity, and per-document scoring with
``math.fsum`` in query-token order.  Standard library only.

Public interface (``docs/engineering/lab01-wp4c-steps45-contract.md``, I1):
    bm25_tokenize(text) -> list[str]
    Bm25Index(records): n_docs, avgdl, scores(question) -> dict id -> float
    Bm25Retriever(records): retrieve(question, k=4), raw_scores(question)

``records`` are store record dicts; this module reads only ``id``, ``text``
and ``text_sha256`` from each record.  A chunk with BM25 score 0 has no BM25
rank and is never returned by ``Bm25Retriever.retrieve``.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from typing import Any, Iterable

# Fixed BM25 parameters from pre-registration section 3b (never tuned).
K1 = 1.2
B = 0.75

# The four apostrophe characters the tokenizer deletes before splitting.
_APOSTROPHE_CHARS = ("\u2019", "\u2018", "'", "`")
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def bm25_tokenize(text: str) -> list[str]:
    """Tokenize ``text`` exactly as pre-registration section 3b prescribes.

    Order: Unicode NFKD, drop combining marks, lower-case, delete the
    apostrophe characters U+2019, U+2018, U+0027 and the backtick, then
    ``re.findall(r"[a-z0-9]+", text)``.  There is no stemming, no stop-word
    list, no minimum length and no n-grams.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a string, got {type(text).__name__}")
    decomposed = unicodedata.normalize("NFKD", text)
    # Drop every combining mark (general categories Mn, Mc and Me) left by the
    # compatibility decomposition.  Accented letters keep their base letter.
    without_marks = "".join(
        char
        for char in decomposed
        if not unicodedata.category(char).startswith("M")
    )
    lowered = without_marks.lower()
    without_apostrophes = lowered
    for char in _APOSTROPHE_CHARS:
        without_apostrophes = without_apostrophes.replace(char, "")
    return _TOKEN_RE.findall(without_apostrophes)


def _validate_records(records: Iterable[dict]) -> list[dict]:
    """Return copies of the records with only the three fields we use.

    Raises TypeError for a non-iterable, a non-dict record, or a non-string
    field; raises ValueError for a missing field or a duplicate record id.
    """
    try:
        records_list = list(records)
    except TypeError as exc:
        raise TypeError("records must be an iterable of record dicts") from exc

    validated: list[dict] = []
    seen_ids: set[str] = set()
    for index, record in enumerate(records_list):
        if not isinstance(record, dict):
            raise TypeError(f"record {index} is not a dict")
        for key in ("id", "text", "text_sha256"):
            if key not in record:
                raise ValueError(f"record {index} lacks required key: {key}")
            if not isinstance(record[key], str):
                raise TypeError(
                    f"record {index} key {key} must be a string"
                )
        record_id = record["id"]
        if record_id in seen_ids:
            raise ValueError(f"duplicate record id: {record_id!r}")
        seen_ids.add(record_id)
        validated.append(
            {
                "id": record_id,
                "text": record["text"],
                "text_sha256": record["text_sha256"],
            }
        )
    return validated


class Bm25Index:
    """BM25 index over the given chunk records (the whole corpus, nothing else).

    ``n_docs`` is the number of records given (151 in use); ``avgdl`` is the
    mean token count over those records.  ``scores(question)`` returns a dict
    mapping chunk id to its positive raw BM25 score; chunks with score 0 are
    omitted (a chunk with score 0 has no BM25 rank).
    """

    def __init__(self, records: Iterable[dict]) -> None:
        validated = _validate_records(records)
        self.n_docs: int = len(validated)
        self._ids: list[str] = []
        self._text_sha256: dict[str, str] = {}
        self._term_frequencies: list[dict[str, int]] = []
        self._doc_lengths: list[int] = []
        document_frequencies: Counter[str] = Counter()

        for record in validated:
            tokens = bm25_tokenize(record["text"])
            counts = Counter(tokens)
            self._ids.append(record["id"])
            self._text_sha256[record["id"]] = record["text_sha256"]
            self._term_frequencies.append(dict(counts))
            self._doc_lengths.append(len(tokens))
            # Each chunk contributes 1 to n_t for every distinct token in it.
            for token in counts:
                document_frequencies[token] += 1

        self._document_frequencies: dict[str, int] = dict(document_frequencies)
        if self.n_docs:
            self.avgdl: float = sum(self._doc_lengths) / self.n_docs
        else:
            self.avgdl = 0.0

    def scores(self, question: str) -> dict[str, float]:
        """Return positive BM25 scores for ``question`` keyed by chunk id.

        For each query token occurrence t the per-term value is exactly:
            idf(t) * tf(t,d) * (k1 + 1)
                / (tf(t,d) + k1 * (1 - b + b * dl(d) / avgdl))
        with idf(t) = ln(1 + (N - n_t + 0.5) / (n_t + 0.5)), tf = raw count,
        dl = chunk token count, N = n_docs, n_t = chunks containing t.  A
        token in no chunk contributes 0.  Per-term values are summed in
        query-token order with math.fsum (duplicates add).
        """
        if not isinstance(question, str):
            raise TypeError(
                f"question must be a string, got {type(question).__name__}"
            )
        query_tokens = bm25_tokenize(question)
        if not query_tokens or self.n_docs == 0:
            return {}

        # idf is constant over documents; a token absent from every chunk
        # contributes 0 by pre-registration ("a token in no chunk contributes
        # 0"), so it has no idf entry here.
        idf_by_token: dict[str, float] = {}
        for token in set(query_tokens):
            n_t = self._document_frequencies.get(token, 0)
            if n_t > 0:
                idf_by_token[token] = math.log(
                    1.0 + (self.n_docs - n_t + 0.5) / (n_t + 0.5)
                )

        results: dict[str, float] = {}
        for index, record_id in enumerate(self._ids):
            term_frequencies = self._term_frequencies[index]
            dl = self._doc_lengths[index]
            # One per-term value per query-token occurrence, in query-token
            # order; absent tokens contribute 0.0.
            values: list[float] = []
            for token in query_tokens:
                tf = term_frequencies.get(token, 0)
                if tf == 0:
                    values.append(0.0)
                    continue
                idf = idf_by_token[token]
                # Arithmetic order exactly as printed in the pre-registration.
                value = (
                    idf * tf * (K1 + 1)
                    / (tf + K1 * (1 - B + B * dl / self.avgdl))
                )
                values.append(value)
            score = math.fsum(values)
            if score > 0.0:
                results[record_id] = score
        return results


class Bm25Retriever:
    """BM25 retriever implementing the hit-dict interface of contract I1."""

    def __init__(self, records: Iterable[dict]) -> None:
        validated = _validate_records(records)
        self._text: dict[str, str] = {}
        self._text_sha256: dict[str, str] = {}
        for record in validated:
            self._text[record["id"]] = record["text"]
            self._text_sha256[record["id"]] = record["text_sha256"]
        self._index = Bm25Index(validated)

    def raw_scores(self, question: str) -> dict[str, float]:
        """Return unrounded positive BM25 scores keyed by chunk id."""
        return self._index.scores(question)

    def retrieve(self, question: str, k: int = 4) -> list[dict]:
        """Return at most ``k`` positive-score hits ranked by raw BM25 score.

        Ordered by raw score descending, ties by chunk id ascending.  Each hit
        dict has ``rank`` (1-based), ``id``, ``score`` (raw float rounded to 9
        significant digits), ``text_sha256`` and ``text``.  Chunks with score
        0 are not returned; a question with no positive-score chunk returns
        ``[]``.
        """
        if not isinstance(question, str):
            raise TypeError(
                f"question must be a string, got {type(question).__name__}"
            )
        if isinstance(k, bool) or not isinstance(k, int):
            raise TypeError(f"k must be an integer (not bool), got {k!r}")
        if k <= 0 or question.strip() == "" or self._index.n_docs == 0:
            return []

        raw_scores = self._index.scores(question)
        ordered = sorted(
            raw_scores.items(), key=lambda item: (-item[1], item[0])
        )
        hits: list[dict] = []
        for rank, (record_id, raw_score) in enumerate(ordered[:k], 1):
            hits.append(
                {
                    "rank": rank,
                    "id": record_id,
                    # Output score is rounded; ordering above used raw scores.
                    "score": float(format(raw_score, ".9g")),
                    "text_sha256": self._text_sha256[record_id],
                    "text": self._text[record_id],
                }
            )
        return hits
