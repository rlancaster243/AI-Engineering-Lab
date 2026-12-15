#!/usr/bin/env python3
"""Retriever and query-vector tooling for AI Engineering Lab 01 (WP-4).

Plug-in interface (what a measurement harness sees)
---------------------------------------------------
A retriever is any object with::

    retrieve(question: str, k: int) -> list[dict]

The returned list has at most ``k`` hit dicts, ranked 1..n, each with::

    {
        "rank": int (1-based),
        "id": str,
        "score": float,
        "text_sha256": str,
        "section": {"number": int, "title": str},
        "ordinal": int,
        "line_start": int,
        "line_end": int,
        "text": str,
    }

``Retriever`` implements that interface on top of the WP-3 store records and
the WP-3 embedder protocol (any object with ``embed(text) -> list[float]``).
It scores every record by cosine similarity (the dot product divided by both
norms, using ``math.fsum``), rounds scores to 9 significant digits, sorts by
score descending and then chunk id ascending (string order), and returns the
first ``k``.  A blank question, ``k <= 0``, or an empty record list returns
``[]`` without calling the embedder.  ``window_for`` returns display-only
neighbouring paragraphs of the same section; windows never feed the ranking.

The measurement protocol is ``docs/engineering/wp4-measurement-protocol.md``
and the binding interface contract is
``docs/engineering/lab01-wp4-contract.md``.  This module uses only the Python
standard library plus the read-only ``store`` and ``embedder`` modules; the
model runtime is imported lazily by ``LocalOnnxEmbedder``.

Command line::

    python3 retriever.py --store DIR --model-dir DIR [--k 4] [--window 1] QUESTION

Exit codes: 0 ok (also for no passages), 1 store error, 2 usage error,
3 model unavailable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
from typing import Any, Iterable

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB_DIR = os.path.dirname(_HERE)
for _subdir in ("store", "embedder"):
    _subpath = os.path.join(_LAB_DIR, _subdir)
    if _subpath not in sys.path:
        sys.path.insert(0, _subpath)

from embedder import LocalOnnxEmbedder, ModelUnavailableError  # noqa: E402
from store import StoreError, read_store  # noqa: E402


class RetrieverError(Exception):
    """Invalid retriever input, store, or query-vector file."""


_REQUIRED_STRING_FIELDS = ("id", "text", "text_sha256")
_REQUIRED_INT_FIELDS = ("ordinal", "line_start", "line_end")

# WP-4b rule WM-1: neighbor-window radius in paragraph ordinals.
WM_WINDOW = 1


def _is_int(value: Any) -> bool:
    """Return True for an int that is not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


def _coerce_vector(value: Any, label: str) -> list[float]:
    """Validate a vector as a list of finite floats and return a copy.

    Raises RetrieverError for non-list/tuple values, bool or non-numeric
    entries, and non-finite components.
    """
    if not isinstance(value, (list, tuple)):
        raise RetrieverError(f"{label} must be a list of floats")
    result: list[float] = []
    for index, component in enumerate(value):
        if isinstance(component, bool) or not isinstance(component, (int, float)):
            raise RetrieverError(f"{label}[{index}] is not a number")
        try:
            number = float(component)
        except (OverflowError, ValueError) as exc:
            raise RetrieverError(f"{label}[{index}] is not a valid float") from exc
        if not math.isfinite(number):
            raise RetrieverError(f"{label}[{index}] is not a finite float")
        result.append(number)
    return result


def _vector_norm(vector: list[float]) -> float:
    """Return the Euclidean norm computed with math.fsum."""
    return math.sqrt(math.fsum(component * component for component in vector))


class Retriever:
    """Cosine-similarity retriever over validated store records.

    ``records`` is a list of store record dicts (WP-3 fields including
    ``vector``); ``embedder`` is any object with ``embed(text) -> list[float]``;
    ``window`` is the default number of paragraphs before/after a hit used by
    ``window_for``.  An empty record list is allowed and retrieves nothing.
    """

    def __init__(
        self, records: Iterable[dict], embedder: Any, window: int = 1
    ) -> None:
        if not _is_int(window) or window < 0:
            raise RetrieverError(
                f"window must be a non-negative integer (not bool), got {window!r}"
            )
        try:
            records_list = list(records)
        except TypeError as exc:
            raise RetrieverError("records must be an iterable of record dicts") from exc

        self._window = window
        self._embedder = embedder
        self._records: list[dict] = []
        self._dim: int | None = None
        self._by_id: dict[str, dict] = {}
        self._sections: dict[tuple, list[dict]] = {}

        for index, record in enumerate(records_list):
            self._records.append(self._validate_record(index, record))

        for internal in self._records:
            record_id = internal["id"]
            if record_id in self._by_id:
                raise RetrieverError(f"duplicate record id: {record_id!r}")
            self._by_id[record_id] = internal
            section_key = (
                internal["source_id"],
                internal["section"]["number"],
                internal["section"]["title"],
            )
            self._sections.setdefault(section_key, []).append(internal)

        for section_records in self._sections.values():
            section_records.sort(key=lambda item: (item["ordinal"], item["id"]))

    def _validate_record(self, index: int, record: Any) -> dict:
        """Validate one record and return an internal immutable-by-use copy."""
        if not isinstance(record, dict):
            raise RetrieverError(f"record {index} is not a dict")
        for key in _REQUIRED_STRING_FIELDS:
            if key not in record:
                raise RetrieverError(f"record {index} lacks required key: {key}")
            if not isinstance(record[key], str):
                raise RetrieverError(f"record {index} key {key} must be a string")
        for key in _REQUIRED_INT_FIELDS:
            if key not in record:
                raise RetrieverError(f"record {index} lacks required key: {key}")
            if not _is_int(record[key]):
                raise RetrieverError(
                    f"record {index} key {key} must be an integer (not bool)"
                )
        if "vector" not in record:
            raise RetrieverError(f"record {index} lacks required key: vector")
        vector = _coerce_vector(record["vector"], f"record {index} vector")
        if not vector:
            raise RetrieverError(f"record {index} vector is empty")
        norm = _vector_norm(vector)
        if norm == 0.0 or not math.isfinite(norm):
            raise RetrieverError(f"record {index} vector has zero or invalid norm")
        if self._dim is None:
            self._dim = len(vector)
        elif len(vector) != self._dim:
            raise RetrieverError(
                f"record {index} vector length {len(vector)} differs from "
                f"{self._dim}"
            )

        if "section" not in record:
            raise RetrieverError(f"record {index} lacks required key: section")
        section = record["section"]
        if not isinstance(section, dict):
            raise RetrieverError(f"record {index} section must be a dict")
        for key in ("number", "title"):
            if key not in section:
                raise RetrieverError(
                    f"record {index} section lacks required key: {key}"
                )
        if not _is_int(section["number"]):
            raise RetrieverError(
                f"record {index} section.number must be an integer (not bool)"
            )
        if not isinstance(section["title"], str):
            raise RetrieverError(f"record {index} section.title must be a string")

        source_id = record.get("source_id")
        if not isinstance(source_id, str):
            source_id = None

        return {
            "id": record["id"],
            "text": record["text"],
            "text_sha256": record["text_sha256"],
            "section": {"number": section["number"], "title": section["title"]},
            "source_id": source_id,
            "ordinal": record["ordinal"],
            "line_start": record["line_start"],
            "line_end": record["line_end"],
            "vector": vector,
            "norm": norm,
        }

    @classmethod
    def from_store(
        cls, store_dir: str | os.PathLike, embedder: Any, window: int = 1
    ) -> "Retriever":
        """Load a store read-only with ``store.read_store`` and build a retriever."""
        try:
            _manifest, records = read_store(store_dir)
        except StoreError as exc:
            raise RetrieverError(f"store error: {exc}") from exc
        return cls(records, embedder, window=window)

    def retrieve(self, question: str, k: int = 4) -> list[dict]:
        """Return the top ``k`` hits for ``question`` (verbatim, no prefix)."""
        if not _is_int(k):
            raise RetrieverError(
                f"k must be an integer (not bool), got {type(k).__name__}"
            )
        if not isinstance(question, str):
            raise RetrieverError("question must be a string")
        if k <= 0 or question.strip() == "" or not self._records:
            return []

        raw_query = self._embedder.embed(question)
        query = _coerce_vector(raw_query, "query vector")
        if len(query) != self._dim:
            raise RetrieverError(
                f"query vector length {len(query)} differs from store "
                f"dimension {self._dim}"
            )
        query_norm = _vector_norm(query)
        if query_norm == 0.0 or not math.isfinite(query_norm):
            raise RetrieverError("query vector has zero or invalid norm")

        scored: list[tuple[float, str, dict]] = []
        for record in self._records:
            record_vector = record["vector"]
            dot = math.fsum(
                q * r for q, r in zip(query, record_vector)
            )
            cosine = dot / (query_norm * record["norm"])
            score = float(f"{cosine:.9g}")
            scored.append((score, record["id"], record))
        scored.sort(key=lambda item: (-item[0], item[1]))

        hits: list[dict] = []
        for rank, (score, _record_id, record) in enumerate(scored[:k], 1):
            hits.append(
                {
                    "rank": rank,
                    "id": record["id"],
                    "score": score,
                    "text_sha256": record["text_sha256"],
                    "section": {
                        "number": record["section"]["number"],
                        "title": record["section"]["title"],
                    },
                    "ordinal": record["ordinal"],
                    "line_start": record["line_start"],
                    "line_end": record["line_end"],
                    "text": record["text"],
                }
            )
        return hits

    def _raw_cosines(self, question: str) -> list[tuple[dict, float]]:
        """Return ``(record, raw_cosine)`` for every record in store order.

        Validates the question and computes the query vector exactly as
        ``retrieve`` does (same errors); raw cosines are unrounded.
        """
        if not isinstance(question, str):
            raise RetrieverError("question must be a string")
        if question.strip() == "" or not self._records:
            return []

        raw_query = self._embedder.embed(question)
        query = _coerce_vector(raw_query, "query vector")
        if len(query) != self._dim:
            raise RetrieverError(
                f"query vector length {len(query)} differs from store "
                f"dimension {self._dim}"
            )
        query_norm = _vector_norm(query)
        if query_norm == 0.0 or not math.isfinite(query_norm):
            raise RetrieverError("query vector has zero or invalid norm")

        pairs: list[tuple[dict, float]] = []
        for record in self._records:
            record_vector = record["vector"]
            dot = math.fsum(q * r for q, r in zip(query, record_vector))
            raw_cosine = dot / (query_norm * record["norm"])
            pairs.append((record, raw_cosine))
        return pairs

    def window_for(self, hit_id: str, n: int | None = None) -> dict:
        """Return display-only same-section paragraphs before/after ``hit_id``."""
        if n is None:
            count = self._window
        else:
            if not _is_int(n) or n < 0:
                raise RetrieverError(
                    f"n must be a non-negative integer (not bool), got {n!r}"
                )
            count = n
        if not isinstance(hit_id, str) or hit_id not in self._by_id:
            raise RetrieverError(f"unknown hit id: {hit_id!r}")
        target = self._by_id[hit_id]
        section_key = (
            target["source_id"],
            target["section"]["number"],
            target["section"]["title"],
        )
        before: list[dict] = []
        after: list[dict] = []
        target_ordinal = target["ordinal"]
        for record in self._sections[section_key]:
            delta = record["ordinal"] - target_ordinal
            if -count <= delta < 0:
                before.append(self._window_entry(record))
            elif 0 < delta <= count:
                after.append(self._window_entry(record))
        return {"before": before, "after": after}

    @staticmethod
    def _window_entry(record: dict) -> dict:
        return {
            "id": record["id"],
            "ordinal": record["ordinal"],
            "line_start": record["line_start"],
            "line_end": record["line_end"],
            "text": record["text"],
        }


class WindowMeanRetriever(Retriever):
    """Retriever implementing the WP-4b rule WM-1 (neighbor-window mean).

    Each chunk is scored by the unrounded arithmetic mean of the raw query
    cosines of its window: itself plus same-section chunks whose ordinal
    differs by at most ``WM_WINDOW``.  All chunks are sorted by merged score
    descending, then own raw cosine descending, then chunk id ascending.
    Returned hits carry the base-class keys plus ``own_score`` and
    ``window_ids`` (in ordinal order); scores are rounded to 9 significant
    digits for output only.
    """

    def retrieve(self, question: str, k: int = 4) -> list[dict]:
        """Return the top ``k`` chunks for ``question`` under rule WM-1."""
        if not _is_int(k):
            raise RetrieverError(
                f"k must be an integer (not bool), got {type(k).__name__}"
            )
        if not isinstance(question, str):
            raise RetrieverError("question must be a string")
        if k <= 0 or question.strip() == "" or not self._records:
            return []

        pairs = self._raw_cosines(question)
        raw_by_id = {record["id"]: cosine for record, cosine in pairs}

        scored: list[tuple[float, float, str, dict, list[str]]] = []
        for record, own_cosine in pairs:
            section_key = (
                record["source_id"],
                record["section"]["number"],
                record["section"]["title"],
            )
            target_ordinal = record["ordinal"]
            window_ids: list[str] = []
            window_cosines: list[float] = []
            for other in self._sections[section_key]:
                if abs(other["ordinal"] - target_ordinal) <= WM_WINDOW:
                    window_ids.append(other["id"])
                    window_cosines.append(raw_by_id[other["id"]])
            merged = math.fsum(window_cosines) / len(window_cosines)
            scored.append(
                (merged, own_cosine, record["id"], record, window_ids)
            )
        scored.sort(key=lambda item: (-item[0], -item[1], item[2]))

        hits: list[dict] = []
        for rank, (
            merged,
            own_cosine,
            _record_id,
            record,
            window_ids,
        ) in enumerate(scored[:k], 1):
            hits.append(
                {
                    "rank": rank,
                    "id": record["id"],
                    "score": float(f"{merged:.9g}"),
                    "text_sha256": record["text_sha256"],
                    "section": {
                        "number": record["section"]["number"],
                        "title": record["section"]["title"],
                    },
                    "ordinal": record["ordinal"],
                    "line_start": record["line_start"],
                    "line_end": record["line_end"],
                    "text": record["text"],
                    "own_score": float(f"{own_cosine:.9g}"),
                    "window_ids": list(window_ids),
                }
            )
        return hits


class RecordedQueryEmbedder:
    """Embedder that replays query vectors from a recorded query-vector file."""

    def __init__(self, path: str | os.PathLike) -> None:
        self._vectors = load_query_vectors(path)

    def embed(self, text: str) -> list[float]:
        """Return a copy of the recorded vector for exactly ``text``."""
        if not isinstance(text, str) or text not in self._vectors:
            raise RetrieverError(
                f"question text was not recorded in the query-vector file: {text!r}"
            )
        return list(self._vectors[text])


def load_query_vectors(path: str | os.PathLike) -> dict[str, list[float]]:
    """Load and validate a recorded query-vector JSONL file.

    Returns a mapping from question text to its vector.  Raises RetrieverError
    for unreadable/invalid UTF-8 or JSON, missing keys, hash mismatches,
    non-finite or differently-sized vectors, and duplicate question texts.
    """
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise RetrieverError(f"cannot read query-vector file: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise RetrieverError(f"query-vector file is not valid UTF-8: {exc}") from exc

    if text == "":
        return {}
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    vectors: dict[str, list[float]] = {}
    expected_length: int | None = None
    for line_number, line in enumerate(lines, 1):
        try:
            item = json.loads(line)
        except (json.JSONDecodeError, ValueError) as exc:
            raise RetrieverError(
                f"query-vector line {line_number} is not valid JSON: {exc}"
            ) from exc
        if not isinstance(item, dict):
            raise RetrieverError(
                f"query-vector line {line_number} is not a JSON object"
            )
        for key in ("id", "question", "question_sha256", "vector"):
            if key not in item:
                raise RetrieverError(
                    f"query-vector line {line_number} lacks key: {key}"
                )
        question = item["question"]
        if not isinstance(question, str):
            raise RetrieverError(
                f"query-vector line {line_number} question must be a string"
            )
        if not isinstance(item["id"], str):
            raise RetrieverError(
                f"query-vector line {line_number} id must be a string"
            )
        if not isinstance(item["question_sha256"], str):
            raise RetrieverError(
                f"query-vector line {line_number} question_sha256 must be a string"
            )
        try:
            expected_hash = hashlib.sha256(question.encode("utf-8")).hexdigest()
        except UnicodeEncodeError as exc:
            raise RetrieverError(
                f"query-vector line {line_number} question is not valid UTF-8"
            ) from exc
        if item["question_sha256"] != expected_hash:
            raise RetrieverError(
                f"query-vector line {line_number} question_sha256 does not match "
                "the question text"
            )
        vector = _coerce_vector(
            item["vector"], f"query-vector line {line_number} vector"
        )
        if expected_length is None:
            expected_length = len(vector)
        elif len(vector) != expected_length:
            raise RetrieverError(
                f"query-vector line {line_number} vector length {len(vector)} "
                f"differs from {expected_length}"
            )
        if question in vectors:
            raise RetrieverError(
                f"duplicate question text in query-vector file at line {line_number}"
            )
        vectors[question] = vector
    return vectors


def write_query_vectors(
    path: str | os.PathLike, items: Iterable[tuple[str, str, list[float]]]
) -> None:
    """Atomically write ``(qid, question, vector)`` items as query-vector JSONL."""
    lines: list[str] = []
    for index, item in enumerate(items):
        try:
            qid, question, vector = item
        except (TypeError, ValueError) as exc:
            raise RetrieverError(
                f"query-vector item {index} must be a (qid, question, vector) triple"
            ) from exc
        if not isinstance(qid, str):
            raise RetrieverError(f"query-vector item {index} qid must be a string")
        if not isinstance(question, str):
            raise RetrieverError(
                f"query-vector item {index} question must be a string"
            )
        try:
            question_hash = hashlib.sha256(question.encode("utf-8")).hexdigest()
        except UnicodeEncodeError as exc:
            raise RetrieverError(
                f"query-vector item {index} question is not valid UTF-8"
            ) from exc
        raw_vector = _coerce_vector(vector, f"query-vector item {index} vector")
        formatted = [float(f"{component:.9g}") for component in raw_vector]
        record = {
            "id": qid,
            "question": question,
            "question_sha256": question_hash,
            "vector": formatted,
        }
        lines.append(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")

    target = os.path.abspath(os.fspath(path))
    parent = os.path.dirname(target)
    fd: int | None = None
    temp_path: str | None = None
    try:
        fd, temp_path = tempfile.mkstemp(
            prefix=".query-vectors-", suffix=".tmp", dir=parent
        )
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            fd = None
            handle.write("".join(lines))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, target)
        temp_path = None
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if temp_path is not None:
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def _print_context(label: str, entries: list[dict]) -> None:
    """Print display-only window neighbours, indented and labelled as context."""
    if not entries:
        return
    print(f"  context {label} (display only):")
    for entry in entries:
        print(
            f"    {entry['id']} lines "
            f"{entry['line_start']}-{entry['line_end']}"
        )
        for text_line in entry["text"].splitlines() or [""]:
            print(f"      {text_line}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="retriever.py",
        description="Retrieve the top-k paragraphs for a question (WP-4).",
    )
    parser.add_argument("--store", required=True, help="WP-3 store directory")
    parser.add_argument(
        "--model-dir", required=True, help="directory holding the model files"
    )
    parser.add_argument("--k", type=int, default=4, help="number of hits (default 4)")
    parser.add_argument(
        "--window",
        type=int,
        default=1,
        help="display window paragraphs before/after each hit (default 1)",
    )
    parser.add_argument("question", help="question text (embedded verbatim)")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; returns the process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.window < 0:
        parser.error("--window must be a non-negative integer")

    try:
        _manifest, records = read_store(args.store)
    except StoreError as exc:
        print(f"store error: {exc}", file=sys.stderr)
        return 1

    try:
        embedder = LocalOnnxEmbedder(args.model_dir)
    except ModelUnavailableError as exc:
        print(f"model unavailable: {exc}", file=sys.stderr)
        return 3

    try:
        retriever = Retriever(records, embedder, window=args.window)
    except RetrieverError as exc:
        print(f"store error: {exc}", file=sys.stderr)
        return 1

    try:
        hits = retriever.retrieve(args.question, k=args.k)
    except ModelUnavailableError as exc:
        print(f"model unavailable: {exc}", file=sys.stderr)
        return 3
    except RetrieverError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if not hits:
        print("no passages")
        return 0

    for hit in hits:
        print(
            f"#{hit['rank']} score {hit['score']:.6f} {hit['id']} "
            f"lines {hit['line_start']}-{hit['line_end']}"
        )
        print(hit["text"])
        window = retriever.window_for(hit["id"])
        _print_context("before", window["before"])
        _print_context("after", window["after"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
