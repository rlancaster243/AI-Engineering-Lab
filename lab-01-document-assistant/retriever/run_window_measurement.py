#!/usr/bin/env python3
"""WP-4b window-rule measurement driver (seen + held-out sets, both rankers).

Implements the driver section of ``docs/engineering/lab01-wp4b-contract.md``
and the fixed rule WM-1 and predictions of ``docs/engineering/
wp4b-preregistration.md``.

Modes (exactly one of --model-dir DIR / --offline is required):
  --model-dir DIR            the scored run: embed the 30 held-out questions
                             verbatim with LocalOnnxEmbedder, write the
                             held-out query vectors, re-embed the 20 seen
                             questions and require cosine >= COSINE_MIN with
                             the recorded PR #4 vectors, then evaluate both
                             sets with the baseline and window rankers and
                             write the artifacts.  Refuses (exit 5) when the
                             output directory already holds wp4b.results.json.
  --offline                  the same evaluation from the recorded seen
                             vectors and the held-out query-vector file in
                             the output directory (or at --vectors); no model.
                             Writes to --out with the same refusal rule.
  --offline --check          write nothing: recompute everything from the
                             committed vectors and compare with the committed
                             results, tally, report and held-out query
                             vectors; check consistency, the PR #4 baseline,
                             held-out gold hashes and gold chunk ids.
  --model-dir DIR --check    real-model check: re-embed the held-out
                             questions and require cosine >= COSINE_MIN with
                             the committed held-out query vectors.

Exit codes: 0 ok (scored run: seen window verdict PASS), 1 FAIL verdict or
check differences, 2 usage, 3 data errors (including a cosine mismatch or a
model/runtime error), 4 missing inputs or committed artifacts, 5 refusal.
Standard library only; the model runtime is imported lazily by
``embedder.LocalOnnxEmbedder`` and is needed only in ``--model-dir`` modes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from typing import Any

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB_DIR = os.path.dirname(_HERE)
for _subpath in (
    _HERE,
    os.path.join(_LAB_DIR, "eval"),
    os.path.join(_LAB_DIR, "store"),
    os.path.join(_LAB_DIR, "embedder"),
):
    if _subpath not in sys.path:
        sys.path.insert(0, _subpath)

import harness  # noqa: E402  (import after sys.path setup)
import retriever as _retriever_module  # noqa: E402
import vector_check  # noqa: E402
from embedder import (  # noqa: E402
    LocalOnnxEmbedder,
    ModelUnavailableError,
    TokenLimitError,
)
from retriever import (  # noqa: E402
    RecordedQueryEmbedder,
    Retriever,
    RetrieverError,
    load_query_vectors,
    write_query_vectors,
)
from store import StoreError, read_store  # noqa: E402

try:
    import heldout  # noqa: E402
except ModuleNotFoundError:  # pragma: no cover - w13 lands in the same phase
    heldout = None

# w12 adds WindowMeanRetriever to retriever.py; resolve it at import time but
# let it be absent before w12 lands (the --help path must work on its own).
WindowMeanRetriever = getattr(_retriever_module, "WindowMeanRetriever", None)

STEM = "wp4b"
OUT_DIR = os.path.join(_LAB_DIR, "retriever", "output", "wp4b")
DEFAULT_STORE = os.path.join(
    _LAB_DIR, "store", "output", "pg43-chapters-1-5.store"
)
DEFAULT_SEEN_TEST_SET = os.path.join(_LAB_DIR, "tests", "test-set.json")
DEFAULT_HELDOUT_TEST_SET = os.path.join(
    _LAB_DIR, "tests", "test-set-heldout.json"
)
DEFAULT_SEEN_VECTORS = os.path.join(
    _HERE, "output", "pg43-chapters-1-5.query-vectors.jsonl"
)
DEFAULT_SEEN_RESULTS = os.path.join(
    _HERE, "output", "pg43-chapters-1-5.results.json"
)
DEFAULT_PREREG = os.path.join(
    _LAB_DIR, "docs", "engineering", "wp4b-preregistration.md"
)

# Friendly aliases for callers that inspect the module constants.
HELDOUT_TEST_SET = DEFAULT_HELDOUT_TEST_SET
SEEN_VECTORS = DEFAULT_SEEN_VECTORS
SEEN_RESULTS = DEFAULT_SEEN_RESULTS
PREREG_PATH = DEFAULT_PREREG

K = harness.K
DISPLAY_K = harness.DISPLAY_K
WINDOW = 1
QUERY_PREFIX = "none"
SIMILARITY = "cosine"
TIE_BREAK = "id ascending"
RESULTS_FORMAT = "lab01-wp4b-results/1"
HELDOUT_INFO_BAR_PREREG = 23  # ceil(0.75 * 30), fixed in the prereg


class DriverError(Exception):
    """A driver error carrying its process exit code."""

    code = 3


class UsageError(DriverError):
    """Bad command-line arguments (exit 2)."""

    code = 2


class DataError(DriverError):
    """Invalid data, gold mapping, vector check or model error (exit 3)."""

    code = 3


class MissingInputError(DriverError):
    """A required input or committed artifact is missing (exit 4)."""

    code = 4


class ArtifactError(DriverError):
    """A committed artifact exists but cannot be read/parsed (exit 4)."""

    code = 4


class RefusalError(DriverError):
    """The scored run is committed already (exit 5)."""

    code = 5


# ---------------------------------------------------------------------------
# Small helpers


def artifact_paths(out_dir: str) -> dict[str, str]:
    """Return the four WP-4b artifact paths in ``out_dir``."""
    base = os.fspath(out_dir)
    return {
        "results": os.path.join(base, f"{STEM}.results.json"),
        "tally": os.path.join(base, f"{STEM}.tally.txt"),
        "report": os.path.join(base, f"{STEM}.report.md"),
        "heldout_query_vectors": os.path.join(
            base, f"{STEM}.heldout-query-vectors.jsonl"
        ),
    }


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_bytes(path: str, label: str) -> bytes:
    try:
        with open(os.fspath(path), "rb") as handle:
            return handle.read()
    except OSError as exc:
        raise MissingInputError(f"cannot read {label} {path}: {exc}") from exc


def _sha256_file(path: str) -> str:
    return _sha256_bytes(_read_bytes(path, "file"))


def _render_query_vectors(
    items: list[tuple[str, str, list[float]]],
) -> str:
    """Render query-vector JSONL text in the PR #4 format, without writing."""
    lines: list[str] = []
    for index, item in enumerate(items):
        try:
            qid, question, vector = item
        except (TypeError, ValueError) as exc:
            raise DataError(
                f"query-vector item {index} must be a (qid, question, vector) "
                "triple"
            ) from exc
        if not isinstance(qid, str):
            raise DataError(f"query-vector item {index} qid must be a string")
        if not isinstance(question, str):
            raise DataError(
                f"query-vector item {index} question must be a string"
            )
        try:
            question_hash = hashlib.sha256(
                question.encode("utf-8")
            ).hexdigest()
        except UnicodeEncodeError as exc:
            raise DataError(
                f"query-vector item {index} question is not valid UTF-8"
            ) from exc
        if not isinstance(vector, (list, tuple)):
            raise DataError(
                f"query-vector item {index} vector must be a list of floats"
            )
        raw_vector: list[float] = []
        for component_index, component in enumerate(vector):
            if isinstance(component, bool) or not isinstance(
                component, (int, float)
            ):
                raise DataError(
                    f"query-vector item {index} vector[{component_index}] is "
                    "not a number"
                )
            try:
                number = float(component)
            except (OverflowError, ValueError) as exc:
                raise DataError(
                    f"query-vector item {index} vector[{component_index}] is "
                    "not a valid float"
                ) from exc
            if not math.isfinite(number):
                raise DataError(
                    f"query-vector item {index} vector[{component_index}] is "
                    "not a finite float"
                )
            raw_vector.append(number)
        formatted = [float(f"{component:.9g}") for component in raw_vector]
        record = {
            "id": qid,
            "question": question,
            "question_sha256": question_hash,
            "vector": formatted,
        }
        lines.append(
            json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n"
        )
    return "".join(lines)


def _strict_equal(left: Any, right: Any) -> bool:
    """JSON-value equality that does not treat booleans as numbers."""
    if isinstance(left, bool) or isinstance(right, bool):
        return (
            isinstance(left, bool)
            and isinstance(right, bool)
            and left == right
        )
    if left is None or right is None:
        return left is right
    if isinstance(left, dict) and isinstance(right, dict):
        return set(left) == set(right) and all(
            _strict_equal(left[key], right[key]) for key in left
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            _strict_equal(a, b) for a, b in zip(left, right)
        )
    return left == right


def _sanitize_line(text: Any) -> str:
    return str(text).replace("\r", " ").replace("\n", " ")


class _MapEmbedder:
    """Embedder returning precomputed vectors for exact question texts."""

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self._vectors = {
            text: list(vector) for text, vector in vectors.items()
        }

    def embed(self, text: str) -> list[float]:
        if text not in self._vectors:
            raise RetrieverError(
                f"no recorded query vector for question text: {text!r}"
            )
        return list(self._vectors[text])


# ---------------------------------------------------------------------------
# Input loading


def _load_json_input(path: str, label: str) -> tuple[dict, str]:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing {label}: {path}")
    try:
        with open(os.fspath(path), "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise MissingInputError(f"cannot read {label} {path}: {exc}") from exc
    sha = _sha256_bytes(raw)
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise DataError(f"cannot parse {label} {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise DataError(f"{label} {path} is not a JSON object")
    return data, sha


def _load_test_set(path: str, label: str) -> tuple[dict, str]:
    return _load_json_input(path, label)


def _questions(test_set: dict, label: str) -> list[dict]:
    questions = test_set.get("questions")
    if not isinstance(questions, list):
        raise DataError(f"{label} has no questions list")
    checked: list[dict] = []
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            raise DataError(f"{label} question {index} is not an object")
        if not isinstance(question.get("id"), str):
            raise DataError(f"{label} question {index} has no string id")
        if not isinstance(question.get("question"), str):
            raise DataError(f"{label} question {index} has no string question")
        checked.append(question)
    return checked


def _load_store(store_dir: str) -> tuple[dict, list[dict], str]:
    store_path = os.fspath(store_dir)
    if not os.path.isdir(store_path):
        raise MissingInputError(f"store directory not found: {store_dir}")
    manifest_path = os.path.join(store_path, "manifest.json")
    records_path = os.path.join(store_path, "records.jsonl")
    if not os.path.isfile(manifest_path) or not os.path.isfile(records_path):
        raise MissingInputError(
            f"store is missing manifest.json or records.jsonl: {store_dir}"
        )
    try:
        with open(manifest_path, "rb") as handle:
            manifest_raw = handle.read()
    except OSError as exc:
        raise MissingInputError(
            f"cannot read store manifest {manifest_path}: {exc}"
        ) from exc
    manifest_sha = _sha256_bytes(manifest_raw)
    try:
        manifest, records = read_store(store_path)
    except StoreError as exc:
        raise DataError(f"store error: {exc}") from exc
    if not isinstance(manifest, dict):
        raise DataError("store manifest is not an object")
    if not isinstance(records, list):
        raise DataError("store records are not a list")
    return manifest, records, manifest_sha


def _load_vectors(path: str, label: str) -> dict[str, list[float]]:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing {label}: {path}")
    try:
        return load_query_vectors(path)
    except RetrieverError as exc:
        raise DataError(f"{label} error: {exc}") from exc


_PREREG_RULE_MARKERS = (
    "- Window size:",
    "- How the ranks merge:",
    "- Final ranking:",
)


def _load_prereg(path: str) -> tuple[str, str]:
    """Return the three WM-1 bullets copied verbatim from the preregistration."""
    if not os.path.isfile(path):
        raise MissingInputError(f"missing preregistration file: {path}")
    try:
        with open(os.fspath(path), "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise MissingInputError(f"cannot read preregistration {path}: {exc}") from exc
    sha = _sha256_bytes(raw)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DataError(f"preregistration {path} is not valid UTF-8: {exc}") from exc
    lines = text.splitlines()
    bullets: list[str] = []
    search_from = 0
    for marker in _PREREG_RULE_MARKERS:
        for index in range(search_from, len(lines)):
            if lines[index].lstrip().startswith(marker):
                bullets.append(lines[index].rstrip("\r\n"))
                search_from = index + 1
                break
        else:
            raise DataError(
                f"cannot find the WM-1 rule bullet starting {marker!r} in "
                f"preregistration {path}"
            )
    return "\n".join(bullets), sha


def _heldout_vector_map_problems(
    recorded_map: dict[str, list[float]],
    heldout_questions: list[dict],
) -> list[str]:
    problems: list[str] = []
    expected = {q["question"] for q in heldout_questions}
    if len(recorded_map) != len(expected):
        problems.append(
            f"held-out query-vector file has {len(recorded_map)} vectors for "
            f"{len(expected)} held-out questions"
        )
    for question in heldout_questions:
        if question["question"] not in recorded_map:
            problems.append(
                f"missing held-out query vector for {question['id']}"
            )
    for text in sorted(set(recorded_map) - expected):
        problems.append(
            f"unexpected question text in held-out query-vector file: {text!r}"
        )
    return problems


def _heldout_data_problems(
    heldout_test_set: dict, records: list[dict]
) -> list[str]:
    """Check held-out gold hashes and gold_chunk_id against the store."""
    questions = heldout_test_set.get("questions")
    if not isinstance(questions, list):
        return ["held-out test set has no questions list"]
    record_ids: set[Any] = set()
    hash_counts: dict[Any, int] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        record_ids.add(record.get("id"))
        text_sha = record.get("text_sha256")
        hash_counts[text_sha] = hash_counts.get(text_sha, 0) + 1
    problems: list[str] = []
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            problems.append(
                f"held-out question {index + 1} is not an object"
            )
            continue
        qid = question.get("id")
        label = qid if isinstance(qid, str) else f"held-out question {index + 1}"
        if question.get("answerable") is not True:
            problems.append(f"{label}: held-out question is not answerable")
        gold_passage = question.get("gold_passage")
        if not isinstance(gold_passage, dict):
            problems.append(f"{label}: held-out question has no gold_passage object")
        else:
            try:
                gold_sha = harness.gold_hash(gold_passage)
            except harness.HarnessError as exc:
                problems.append(f"{label}: {exc}")
            else:
                if hash_counts.get(gold_sha, 0) < 1:
                    problems.append(
                        f"{label}: gold text_sha256 {gold_sha} is not in the store"
                    )
        gold_chunk_id = question.get("gold_chunk_id")
        if gold_chunk_id is not None:
            if (
                not isinstance(gold_chunk_id, str)
                or gold_chunk_id not in record_ids
            ):
                problems.append(
                    f"{label}: gold_chunk_id {gold_chunk_id!r} is not among "
                    "the store record ids"
                )
    return problems


# ---------------------------------------------------------------------------
# Meta and computation


def _embedder_info(embedder_obj: Any, manifest: dict) -> dict:
    base: dict = {}
    manifest_embedder = manifest.get("embedder")
    if isinstance(manifest_embedder, dict):
        base = dict(manifest_embedder)
    if embedder_obj is not None:
        info_method = getattr(embedder_obj, "info", None)
        if callable(info_method):
            info = info_method()
            if isinstance(info, dict):
                merged = dict(base)
                for key, value in info.items():
                    if value is not None:
                        merged[key] = value
                return merged
    if not base:
        raise DataError("no embedder information available in the store manifest")
    return base


def _seen_meta(
    test_set: dict,
    test_set_sha: str,
    manifest: dict,
    embedder_info: dict,
) -> dict:
    return {
        "test_set_id": test_set.get("test_set_id"),
        "test_set_sha256": test_set_sha,
        "store_records_sha256": manifest.get("records_sha256"),
        "embedder_model_id": embedder_info.get("model_id"),
        "embedder_revision": embedder_info.get("revision"),
        "embedder_weights_sha256": embedder_info.get("weights_sha256"),
        "k": K,
        "display_k": DISPLAY_K,
        "window": WINDOW,
        "query_prefix": QUERY_PREFIX,
        "similarity": SIMILARITY,
        "tie_break": TIE_BREAK,
    }


def _heldout_meta(
    test_set: dict,
    test_set_sha: str,
    manifest: dict,
    embedder_info: dict,
) -> dict:
    return {
        "test_set_id": test_set.get("test_set_id"),
        "test_set_sha256": test_set_sha,
        "store_records_sha256": manifest.get("records_sha256"),
        "embedder_model_id": embedder_info.get("model_id"),
        "embedder_revision": embedder_info.get("revision"),
        "embedder_weights_sha256": embedder_info.get("weights_sha256"),
        "k": K,
        "display_k": DISPLAY_K,
        "window": WINDOW,
        "query_prefix": QUERY_PREFIX,
        "similarity": SIMILARITY,
        "tie_break": TIE_BREAK,
    }


def _top_meta(
    rule_text: str,
    prereg_sha: str,
    seen_test_set: dict,
    seen_sha: str,
    heldout_test_set: dict,
    heldout_sha: str,
    manifest: dict,
    manifest_sha: str,
    embedder_info: dict,
) -> dict:
    return {
        "rule": "WM-1",
        "rule_text": rule_text,
        "k": K,
        "display_k": DISPLAY_K,
        "window": WINDOW,
        "query_prefix": QUERY_PREFIX,
        "similarity": SIMILARITY,
        "tie_break": TIE_BREAK,
        "store_records_sha256": manifest.get("records_sha256"),
        "store_manifest_sha256": manifest_sha,
        "seen_test_set_id": seen_test_set.get("test_set_id"),
        "seen_test_set_sha256": seen_sha,
        "heldout_test_set_id": heldout_test_set.get("test_set_id"),
        "heldout_test_set_sha256": heldout_sha,
        "embedder_model_id": embedder_info.get("model_id"),
        "embedder_revision": embedder_info.get("revision"),
        "embedder_weights_sha256": embedder_info.get("weights_sha256"),
        "prereg_sha256": prereg_sha,
    }


def _make_window_retriever(records: list[dict], embedder_obj: Any) -> Any:
    cls = WindowMeanRetriever
    if cls is None:
        raise DataError(
            "retriever.WindowMeanRetriever is not available (w12)"
        )
    return cls(records, embedder_obj, window=WINDOW)


def compute_results(
    records: list[dict],
    seen_test_set: dict,
    heldout_test_set: dict,
    seen_vectors_map: dict[str, list[float]],
    heldout_vectors_map: dict[str, list[float]],
    seen_meta: dict,
    heldout_meta: dict,
) -> dict:
    """Score both sets with both rankers and return seen/heldout blocks."""
    if heldout is None:
        raise DataError("eval/heldout.py is not available (w13)")
    corpus_hashes = [record["text_sha256"] for record in records]
    seen_embedder = _MapEmbedder(seen_vectors_map)
    heldout_embedder = _MapEmbedder(heldout_vectors_map)

    seen_baseline = harness.evaluate(
        seen_test_set,
        Retriever(records, seen_embedder, window=WINDOW),
        corpus_hashes,
        k=K,
        display_k=DISPLAY_K,
        meta=seen_meta,
    )
    seen_window = harness.evaluate(
        seen_test_set,
        _make_window_retriever(records, seen_embedder),
        corpus_hashes,
        k=K,
        display_k=DISPLAY_K,
        meta=seen_meta,
    )
    heldout_baseline = heldout.evaluate_set(
        heldout_test_set,
        Retriever(records, heldout_embedder, window=WINDOW),
        corpus_hashes,
        k=K,
        display_k=DISPLAY_K,
        meta=heldout_meta,
    )
    heldout_window = heldout.evaluate_set(
        heldout_test_set,
        _make_window_retriever(records, heldout_embedder),
        corpus_hashes,
        k=K,
        display_k=DISPLAY_K,
        meta=heldout_meta,
    )
    return {
        "seen": {"baseline": seen_baseline, "window": seen_window},
        "heldout": {"baseline": heldout_baseline, "window": heldout_window},
    }


def _build_results(
    records: list[dict],
    seen_test_set: dict,
    heldout_test_set: dict,
    seen_vectors_map: dict[str, list[float]],
    heldout_vectors_map: dict[str, list[float]],
    seen_meta: dict,
    heldout_meta: dict,
    meta: dict,
) -> dict:
    computed = compute_results(
        records,
        seen_test_set,
        heldout_test_set,
        seen_vectors_map,
        heldout_vectors_map,
        seen_meta,
        heldout_meta,
    )
    return {
        "format": RESULTS_FORMAT,
        "meta": meta,
        "seen": computed["seen"],
        "heldout": computed["heldout"],
    }


# ---------------------------------------------------------------------------
# Tally and report (deterministic functions of results.json)


def _section_block(results: dict, name: str) -> dict:
    if not isinstance(results, dict):
        return {}
    top = results.get(name)
    if not isinstance(top, dict):
        return {}
    return top


def _section(results: dict, name: str, ranker: str) -> dict:
    top = _section_block(results, name)
    block = top.get(ranker)
    return block if isinstance(block, dict) else {}


def _tally_of(section: dict) -> dict:
    tally = section.get("tally") if isinstance(section, dict) else None
    return tally if isinstance(tally, dict) else {}


def _questions_of(section: dict) -> list[dict]:
    questions = section.get("questions") if isinstance(section, dict) else None
    if not isinstance(questions, list):
        return []
    return [question for question in questions if isinstance(question, dict)]


def _question_map(section: dict) -> dict[str, dict]:
    mapping: dict[str, dict] = {}
    for question in _questions_of(section):
        qid = question.get("id")
        if isinstance(qid, str):
            mapping[qid] = question
    return mapping


def _format_rank(value: Any) -> str:
    if value is None:
        return "-"
    return str(value)


def _format_value(value: Any) -> str:
    if value is None:
        return "-"
    return str(value)


def _format_outcome(question: dict | None) -> str:
    if not isinstance(question, dict):
        return "missing"
    word = "HIT" if question.get("hit") is True else "MISS"
    return f"{word} (gold rank {_format_rank(question.get('gold_rank'))})"


def _hits_of(section: dict, answerable_only: bool) -> int:
    tally = _tally_of(section)
    hits = tally.get("hits")
    if isinstance(hits, int) and not isinstance(hits, bool):
        return hits
    count = 0
    for question in _questions_of(section):
        if answerable_only and question.get("answerable") is not True:
            continue
        if question.get("hit") is True:
            count += 1
    return count


def _seen_window_hits(results: dict) -> int:
    return _hits_of(_section(results, "seen", "window"), answerable_only=True)


def _seen_baseline_hits(results: dict) -> int:
    return _hits_of(_section(results, "seen", "baseline"), answerable_only=True)


def _seen_window_verdict(results: dict) -> str:
    hits = _seen_window_hits(results)
    return "PASS" if hits >= harness.BAR_HITS else "FAIL"


def _heldout_n(section: dict) -> int:
    tally = _tally_of(section)
    n = tally.get("n")
    if isinstance(n, int) and not isinstance(n, bool):
        return n
    answerable = tally.get("answerable")
    if isinstance(answerable, int) and not isinstance(answerable, bool):
        return answerable
    return len(_questions_of(section))


def _heldout_hits(section: dict) -> int:
    tally = _tally_of(section)
    hits = tally.get("hits")
    if isinstance(hits, int) and not isinstance(hits, bool):
        return hits
    return sum(
        1
        for question in _questions_of(section)
        if question.get("hit") is True
    )


def _heldout_rate(section: dict) -> float:
    tally = _tally_of(section)
    value = tally.get("hit_rate")
    if value is None:
        value = tally.get("hit_rate_at_k")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        n = _heldout_n(section)
        value = (_heldout_hits(section) / n) if n else 0.0
    return float(value)


def _heldout_mrr(section: dict) -> Any:
    tally = _tally_of(section)
    value = tally.get("mrr")
    if value is None:
        value = tally.get("mrr_at_k")
    return value


def _heldout_mrr_display(section: dict) -> Any:
    tally = _tally_of(section)
    value = tally.get("mrr_display")
    if value is None:
        value = tally.get("mrr_within_display_k_informational")
    return value


def _heldout_info(section: dict) -> tuple[int, str]:
    tally = _tally_of(section)
    n = _heldout_n(section)
    info_bar = tally.get("info_bar")
    if isinstance(info_bar, bool) or not isinstance(info_bar, int):
        info_bar = (3 * n + 3) // 4
    verdict = tally.get("info_verdict")
    if not isinstance(verdict, str):
        verdict = "AT OR ABOVE" if _heldout_hits(section) >= info_bar else "BELOW"
    return info_bar, verdict


def render_tally(results: dict) -> str:
    """Render the deterministic WP-4b tally text (newline-terminated)."""
    if not isinstance(results, dict):
        raise DataError("results must be a JSON object")
    if heldout is None:
        raise DataError("eval/heldout.py is not available (w13)")
    lines: list[str] = ["WP-4b retrieval measurement tally"]
    blocks = (
        ("Seen set: baseline (own cosine)", "seen", "baseline", "harness"),
        ("Seen set: window rule (WM-1)", "seen", "window", "harness"),
        ("Held-out set: baseline (own cosine)", "heldout", "baseline", "set"),
        ("Held-out set: window rule (WM-1)", "heldout", "window", "set"),
    )
    for label, set_name, ranker, kind in blocks:
        section = _section(results, set_name, ranker)
        if kind == "harness":
            text = harness.render_tally(section)
        else:
            text = heldout.render_set_tally(section, label)
        lines.append("")
        lines.append(f"== {label} ==")
        lines.append(text.rstrip("\n"))
    return "\n".join(lines) + "\n"


def prediction_rows(results: dict) -> list[dict]:
    """Compute the pre-registered prediction rows from results.json."""
    seen_base = _section(results, "seen", "baseline")
    seen_win = _section(results, "seen", "window")
    held_base = _section(results, "heldout", "baseline")
    held_win = _section(results, "heldout", "window")
    seen_base_map = _question_map(seen_base)
    seen_win_map = _question_map(seen_win)
    held_base_map = _question_map(held_base)
    held_win_map = _question_map(held_win)

    rows: list[dict] = []

    def add(claim: str, observed: str, held: bool) -> None:
        rows.append(
            {"claim": claim, "observed": observed, "held": bool(held)}
        )

    def qrow(qid: str, kind: str, claim: str) -> None:
        base_q = seen_base_map.get(qid)
        win_q = seen_win_map.get(qid)
        present = base_q is not None or win_q is not None
        observed = (
            f"baseline: {_format_outcome(base_q)}; "
            f"window: {_format_outcome(win_q)}"
        )
        if kind == "hit":
            held = bool(present and isinstance(win_q, dict) and win_q.get("hit") is True)
        else:
            held = bool(present and isinstance(win_q, dict) and win_q.get("hit") is not True)
        add(claim, observed, held)

    for qid in ("Q06", "Q07", "Q10", "Q11", "Q13"):
        qrow(
            qid,
            "hit",
            f"{qid} rises into the top 4 under WM-1: MISS under baseline, "
            "HIT under WM-1",
        )
    for qid in ("Q05", "Q08"):
        qrow(
            qid,
            "miss",
            f"{qid} does not rise under WM-1: MISS under WM-1",
        )
    for qid in ("Q04", "Q14"):
        qrow(
            qid,
            "hit",
            f"{qid} (baseline gold rank 4) stays in the top 4 under WM-1 "
            "(rank 1 to 4)",
        )

    seen_window_hits = _seen_window_hits(results)
    seen_bar_hits = harness.BAR_HITS
    seen_bar_of = harness.BAR_OF
    add(
        "Seen-set WM-1 tally is 9 to 11 hits (inclusive)",
        f"window hits {seen_window_hits}/{seen_bar_of}",
        9 <= seen_window_hits <= 11,
    )
    add(
        f"Seen-set bar of {seen_bar_hits} of {seen_bar_of} is NOT reached "
        f"under WM-1 (holds iff window hits < {seen_bar_hits})",
        f"window hits {seen_window_hits}/{seen_bar_of}; "
        f"bar {seen_bar_hits} of {seen_bar_of}",
        seen_window_hits < seen_bar_hits,
    )

    base_rate = _heldout_rate(held_base)
    base_hits = _heldout_hits(held_base)
    win_hits = _heldout_hits(held_win)
    held_n = _heldout_n(held_win) or _heldout_n(held_base)
    add(
        "Held-out baseline hit rate is between 0.41 and 0.71 inclusive",
        f"{base_rate:.9g} ({base_hits}/{held_n})",
        0.41 <= base_rate <= 0.71,
    )
    add(
        "Held-out WM-1 hit count is at least the baseline hit count",
        f"window {win_hits}/{held_n}, baseline {base_hits}/{held_n}",
        win_hits >= base_hits,
    )
    info_bar, info_verdict = _heldout_info(held_win)
    add(
        f"Held-out WM-1 hits are below {HELDOUT_INFO_BAR_PREREG} of 30 "
        "(informational line not reached)",
        f"window hits {win_hits}/{held_n}; informational line "
        f"info_bar {info_bar} of {held_n} -> {info_verdict}",
        win_hits < HELDOUT_INFO_BAR_PREREG,
    )
    return rows


def build_report(results: dict) -> str:
    """Build the deterministic WP-4b Markdown report (newline-terminated)."""
    if not isinstance(results, dict):
        raise DataError("results must be a JSON object")
    meta = results.get("meta") if isinstance(results.get("meta"), dict) else {}
    seen_base = _section(results, "seen", "baseline")
    seen_win = _section(results, "seen", "window")
    held_base = _section(results, "heldout", "baseline")
    held_win = _section(results, "heldout", "window")
    seen_base_map = _question_map(seen_base)
    seen_win_map = _question_map(seen_win)
    held_base_map = _question_map(held_base)
    held_win_map = _question_map(held_win)

    seen_window_hits = _seen_window_hits(results)
    seen_baseline_hits = _seen_baseline_hits(results)
    seen_bar_hits = harness.BAR_HITS
    seen_bar_of = harness.BAR_OF
    seen_verdict = _seen_window_verdict(results)

    lines: list[str] = [
        f"VERDICT: {seen_verdict}",
        f"Seen set, window rule (WM-1): {seen_window_hits}/{seen_bar_of} hits, "
        f"bar {seen_bar_hits} of {seen_bar_of}",
        f"Seen set, baseline (own cosine): {seen_baseline_hits}/{seen_bar_of} hits",
        "",
    ]

    # (2) Seen set table and totals.
    lines.append(
        "## Seen set (the original 16 answerable questions; Q17 to Q20 unscored)"
    )
    lines.append("")
    lines.append(
        "| Question | Baseline gold rank | Window gold rank | Baseline | "
        "Window | Baseline display rank | Window display rank |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for question in _questions_of(seen_base):
        if question.get("answerable") is not True:
            continue
        qid = question.get("id")
        win_q = seen_win_map.get(qid, {})
        lines.append(
            "| "
            + " | ".join(
                [
                    _format_value(qid),
                    _format_rank(question.get("gold_rank")),
                    _format_rank(win_q.get("gold_rank")),
                    "HIT" if question.get("hit") is True else "MISS",
                    "HIT" if win_q.get("hit") is True else "MISS",
                    _format_rank(question.get("gold_rank_display")),
                    _format_rank(win_q.get("gold_rank_display")),
                ]
            )
            + " |"
        )
    lines.append("")
    lines.append("| Seen totals | Baseline | Window (WM-1) |")
    lines.append("| --- | --- | --- |")
    lines.append(
        f"| hits | {seen_baseline_hits}/{seen_bar_of} | "
        f"{seen_window_hits}/{seen_bar_of} |"
    )
    base_tally = _tally_of(seen_base)
    win_tally = _tally_of(seen_win)
    lines.append(
        f"| hit_rate@4 | {_format_value(base_tally.get('hit_rate_at_k'))} | "
        f"{_format_value(win_tally.get('hit_rate_at_k'))} |"
    )
    lines.append(
        f"| MRR@4 | {_format_value(base_tally.get('mrr_at_k'))} | "
        f"{_format_value(win_tally.get('mrr_at_k'))} |"
    )
    lines.append("")

    # (3) Held-out set table and totals.
    lines.append("## Held-out set (30 questions, reported on its own)")
    lines.append("")
    lines.append(
        "The held-out set is reported on its own; no numbers are pooled with "
        "the seen set."
    )
    lines.append("")
    lines.append(
        "| Question | Baseline gold rank | Window gold rank | Baseline | "
        "Window | Baseline display rank | Window display rank |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for question in _questions_of(held_win):
        qid = question.get("id")
        base_q = held_base_map.get(qid, {})
        lines.append(
            "| "
            + " | ".join(
                [
                    _format_value(qid),
                    _format_rank(base_q.get("gold_rank")),
                    _format_rank(question.get("gold_rank")),
                    "HIT" if base_q.get("hit") is True else "MISS",
                    "HIT" if question.get("hit") is True else "MISS",
                    _format_rank(base_q.get("gold_rank_display")),
                    _format_rank(question.get("gold_rank_display")),
                ]
            )
            + " |"
        )
    lines.append("")
    held_n = _heldout_n(held_win) or _heldout_n(held_base)
    held_base_hits = _heldout_hits(held_base)
    held_win_hits = _heldout_hits(held_win)
    lines.append("| Held-out totals | Baseline | Window (WM-1) |")
    lines.append("| --- | --- | --- |")
    lines.append(
        f"| hits | {held_base_hits}/{held_n} | {held_win_hits}/{held_n} |"
    )
    lines.append(
        f"| hit_rate@4 | {_format_value(_heldout_rate(held_base))} | "
        f"{_format_value(_heldout_rate(held_win))} |"
    )
    lines.append(
        f"| MRR@4 | {_format_value(_heldout_mrr(held_base))} | "
        f"{_format_value(_heldout_mrr(held_win))} |"
    )
    lines.append(
        "| MRR within display k (informational) | "
        f"{_format_value(_heldout_mrr_display(held_base))} | "
        f"{_format_value(_heldout_mrr_display(held_win))} |"
    )
    lines.append("")
    base_info_bar, base_info_verdict = _heldout_info(held_base)
    win_info_bar, win_info_verdict = _heldout_info(held_win)
    lines.append(
        f"Informational line (baseline): info_bar {base_info_bar} of "
        f"{held_n}; verdict {base_info_verdict}"
    )
    lines.append(
        f"Informational line (window rule WM-1): info_bar {win_info_bar} of "
        f"{held_n}; verdict {win_info_verdict}"
    )
    lines.append("")

    # (4) Predictions.
    lines.append(
        "## Predictions (pre-registered in wp4b-preregistration.md)"
    )
    lines.append("")
    lines.append("| Prediction | Observed | Result |")
    lines.append("| --- | --- | --- |")
    for row in prediction_rows(results):
        result = "HELD" if row["held"] else "DID NOT HOLD"
        lines.append(
            f"| {row['claim']} | {row['observed']} | {result} |"
        )
    lines.append("")

    # (5) How to regenerate. The commands are fixed text, independent of the
    # output directory used for the current run.
    lines.append("## How to regenerate")
    lines.append("")
    lines.append(
        "(a) The scored run (real model, once). NEWDIR must not contain "
        "wp4b.results.json; the committed directory refuses by design."
    )
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/retriever/"
        "run_window_measurement.py --model-dir DIR --out NEWDIR"
    )
    lines.append("```")
    lines.append("")
    lines.append(
        "(b) The model-free regeneration into NEWDIR, followed by a recursive "
        "diff against the committed output directory (the diff must be empty):"
    )
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/retriever/"
        "run_window_measurement.py --offline --out NEWDIR "
        "--vectors lab-01-document-assistant/retriever/output/wp4b/"
        "wp4b.heldout-query-vectors.jsonl"
    )
    lines.append(
        "diff -r NEWDIR "
        "lab-01-document-assistant/retriever/output/wp4b"
    )
    lines.append("```")
    lines.append("")
    lines.append("(c) The model-free check (writes nothing):")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/retriever/"
        "run_window_measurement.py --offline --check"
    )
    lines.append("```")
    lines.append("")
    lines.append("(d) The real-model check (writes nothing):")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/retriever/"
        "run_window_measurement.py --model-dir DIR --check"
    )
    lines.append("```")
    lines.append("")

    # (6) Rule text copied from the prereg.
    rule_text = meta.get("rule_text")
    if not isinstance(rule_text, str):
        rule_text = ""
    lines.append("Rule text (WM-1, copied from wp4b-preregistration.md):")
    lines.append("")
    lines.append(rule_text)
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Guards and artifact writing


def _guard_once(out_dir: str) -> None:
    results_path = artifact_paths(out_dir)["results"]
    if os.path.exists(results_path):
        raise RefusalError(
            "the scored run is committed already "
            f"({results_path}); use --out DIR with a different empty or new "
            "directory"
        )


def _render_artifacts(
    results: dict, heldout_vectors_content: bytes
) -> dict[str, bytes]:
    """Render and validate every artifact in memory before any write."""
    if not isinstance(heldout_vectors_content, (bytes, bytearray)):
        raise DataError("held-out query-vector content must be bytes")
    results_text = harness.dump_results(results)
    tally_text = render_tally(results)
    report_text = build_report(results)
    if not isinstance(results_text, str) or not isinstance(tally_text, str):
        raise DataError("rendered results and tally must be strings")
    if not isinstance(report_text, str):
        raise DataError("rendered report must be a string")
    if not results_text.strip() or not tally_text.strip() or not report_text.strip():
        raise DataError("rendered artifacts must not be empty")
    try:
        parsed_results = json.loads(results_text)
    except (TypeError, ValueError) as exc:
        raise DataError(f"rendered results are not valid JSON: {exc}") from exc
    if not isinstance(parsed_results, dict):
        raise DataError("rendered results are not a JSON object")
    if parsed_results.get("format") != RESULTS_FORMAT:
        raise DataError(
            f"rendered results format is {parsed_results.get('format')!r}, "
            f"expected {RESULTS_FORMAT!r}"
        )
    for set_name, ranker in (
        ("seen", "baseline"),
        ("seen", "window"),
        ("heldout", "baseline"),
        ("heldout", "window"),
    ):
        section = _section(parsed_results, set_name, ranker)
        if not section:
            raise DataError(
                f"rendered results lack the {set_name}.{ranker} section"
            )
        if set_name == "seen":
            problems = harness.check_consistent(section)
        elif heldout is not None:
            problems = heldout.check_set_consistent(section)
        else:
            problems = ["eval/heldout.py is not available"]
        if problems:
            raise DataError(
                f"rendered results {set_name}.{ranker} are not consistent: "
                + "; ".join(str(problem) for problem in problems)
            )
    try:
        vectors_text = bytes(heldout_vectors_content).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DataError(
            f"rendered held-out query vectors are not valid UTF-8: {exc}"
        ) from exc
    if not vectors_text.strip():
        raise DataError("rendered held-out query vectors must not be empty")
    try:
        for line in vectors_text.splitlines():
            item = json.loads(line)
            if not isinstance(item, dict):
                raise ValueError("line is not a JSON object")
    except ValueError as exc:
        raise DataError(
            f"rendered held-out query vectors are not valid JSONL: {exc}"
        ) from exc
    return {
        "heldout_query_vectors": bytes(heldout_vectors_content),
        "tally": tally_text.encode("utf-8"),
        "report": report_text.encode("utf-8"),
        "results": results_text.encode("utf-8"),
    }


def _create_out_dir(out_dir: str) -> list[str]:
    """Create ``out_dir``; return the newly created directories deepest-first."""
    out = os.path.abspath(os.fspath(out_dir))
    missing: list[str] = []
    cursor = out
    while cursor and not os.path.exists(cursor):
        missing.append(cursor)
        parent = os.path.dirname(cursor)
        if parent == cursor:
            break
        cursor = parent
    try:
        os.makedirs(out, exist_ok=True)
    except OSError as exc:
        raise DataError(
            f"cannot create output directory {out_dir}: {exc}"
        ) from exc
    if not os.path.isdir(out):
        raise DataError(f"output path is not a directory: {out_dir}")
    return missing


def _write_artifacts(
    out_dir: str, results: dict, heldout_vectors_content: bytes
) -> dict[str, str]:
    """Write the four artifacts all-or-nothing; results.json is renamed last."""
    paths = artifact_paths(out_dir)
    contents = _render_artifacts(results, heldout_vectors_content)
    ordered = [
        ("heldout_query_vectors", paths["heldout_query_vectors"]),
        ("tally", paths["tally"]),
        ("report", paths["report"]),
        ("results", paths["results"]),
    ]
    created_dirs = _create_out_dir(out_dir)
    existed_before = {
        key: os.path.lexists(path) for key, path in ordered
    }
    temp_paths = {key: path + ".tmp" for key, path in ordered}
    renamed: list[tuple[str, str]] = []
    try:
        # Phase 1: write every artifact to <name>.tmp in the output directory.
        for key, _path in ordered:
            temp_path = temp_paths[key]
            with open(temp_path, "wb") as handle:
                handle.write(contents[key])
                handle.flush()
                os.fsync(handle.fileno())
        # Phase 2: rename into place, with results.json (the once-guard key)
        # last so a failure before it leaves no results.json behind.
        for key, path in ordered:
            os.replace(temp_paths[key], path)
            renamed.append((key, path))
    except BaseException:
        for key, _path in ordered:
            try:
                os.unlink(temp_paths[key])
            except OSError:
                pass
        for key, path in reversed(renamed):
            if not existed_before.get(key, False):
                try:
                    os.unlink(path)
                except OSError:
                    pass
        for directory in created_dirs:
            try:
                os.rmdir(directory)
            except OSError:
                pass
        raise
    return paths


# ---------------------------------------------------------------------------
# Modes


def _run_model(args: argparse.Namespace) -> int:
    _guard_once(args.out)
    rule_text, prereg_sha = _load_prereg(args.prereg)
    seen_test_set, seen_sha = _load_test_set(args.test_set, "seen test set")
    heldout_test_set, heldout_sha = _load_test_set(
        args.heldout, "held-out test set"
    )
    seen_questions = _questions(seen_test_set, "seen test set")
    heldout_questions = _questions(heldout_test_set, "held-out test set")
    manifest, records, manifest_sha = _load_store(args.store)
    heldout_problems = _heldout_data_problems(heldout_test_set, records)
    if heldout_problems:
        raise DataError("; ".join(heldout_problems))
    seen_map = _load_vectors(
        args.seen_vectors, "recorded seen query vectors"
    )
    missing_seen = [
        question["id"]
        for question in seen_questions
        if question["question"] not in seen_map
    ]
    if missing_seen:
        raise DataError(
            "recorded seen query vectors are missing for: "
            + ", ".join(missing_seen)
        )

    embedder_obj = LocalOnnxEmbedder(args.model_dir)
    heldout_items: list[tuple[str, str, list[float]]] = []
    heldout_map: dict[str, list[float]] = {}
    for question in heldout_questions:
        vector = embedder_obj.embed(question["question"])
        heldout_items.append(
            (question["id"], question["question"], vector)
        )
        heldout_map[question["question"]] = list(vector)

    cosine_problems: list[str] = []
    for question in seen_questions:
        recorded = seen_map.get(question["question"])
        if recorded is None:
            raise DataError(
                f"recorded seen query vector is missing for {question['id']}"
            )
        fresh = embedder_obj.embed(question["question"])
        try:
            cosine = vector_check.cosine(fresh, recorded)
        except ValueError as exc:
            cosine_problems.append(f"{question['id']}: {exc}")
            continue
        if cosine < vector_check.COSINE_MIN:
            cosine_problems.append(
                f"{question['id']}: cosine {cosine:.9g} below "
                f"{vector_check.COSINE_MIN:.9g}"
            )
    if cosine_problems:
        raise DataError(
            "seen query vectors do not match the recorded vectors: "
            + "; ".join(cosine_problems)
        )

    embedder_info = _embedder_info(embedder_obj, manifest)
    seen_meta = _seen_meta(seen_test_set, seen_sha, manifest, embedder_info)
    heldout_meta = _heldout_meta(
        heldout_test_set, heldout_sha, manifest, embedder_info
    )
    meta = _top_meta(
        rule_text,
        prereg_sha,
        seen_test_set,
        seen_sha,
        heldout_test_set,
        heldout_sha,
        manifest,
        manifest_sha,
        embedder_info,
    )
    results = _build_results(
        records,
        seen_test_set,
        heldout_test_set,
        seen_map,
        heldout_map,
        seen_meta,
        heldout_meta,
        meta,
    )
    heldout_vectors_text = _render_query_vectors(heldout_items)
    _write_artifacts(
        args.out, results, heldout_vectors_text.encode("utf-8")
    )
    sys.stdout.write(render_tally(results))
    return 0 if _seen_window_verdict(results) == "PASS" else 1


def _run_offline(args: argparse.Namespace) -> int:
    _guard_once(args.out)
    rule_text, prereg_sha = _load_prereg(args.prereg)
    seen_test_set, seen_sha = _load_test_set(args.test_set, "seen test set")
    heldout_test_set, heldout_sha = _load_test_set(
        args.heldout, "held-out test set"
    )
    seen_questions = _questions(seen_test_set, "seen test set")
    heldout_questions = _questions(heldout_test_set, "held-out test set")
    manifest, records, manifest_sha = _load_store(args.store)
    heldout_problems = _heldout_data_problems(heldout_test_set, records)
    if heldout_problems:
        raise DataError("; ".join(heldout_problems))
    seen_map = _load_vectors(
        args.seen_vectors, "recorded seen query vectors"
    )
    missing_seen = [
        question["id"]
        for question in seen_questions
        if question["question"] not in seen_map
    ]
    if missing_seen:
        raise DataError(
            "recorded seen query vectors are missing for: "
            + ", ".join(missing_seen)
        )
    heldout_vectors_path = (
        args.vectors
        if args.vectors
        else os.path.join(
            os.fspath(args.out), f"{STEM}.heldout-query-vectors.jsonl"
        )
    )
    heldout_map = _load_vectors(
        heldout_vectors_path, "held-out query vectors"
    )
    vector_problems = _heldout_vector_map_problems(
        heldout_map, heldout_questions
    )
    if vector_problems:
        raise DataError("; ".join(vector_problems))

    embedder_info = _embedder_info(None, manifest)
    seen_meta = _seen_meta(seen_test_set, seen_sha, manifest, embedder_info)
    heldout_meta = _heldout_meta(
        heldout_test_set, heldout_sha, manifest, embedder_info
    )
    meta = _top_meta(
        rule_text,
        prereg_sha,
        seen_test_set,
        seen_sha,
        heldout_test_set,
        heldout_sha,
        manifest,
        manifest_sha,
        embedder_info,
    )
    results = _build_results(
        records,
        seen_test_set,
        heldout_test_set,
        seen_map,
        heldout_map,
        seen_meta,
        heldout_meta,
        meta,
    )
    heldout_vectors_content = _read_bytes(
        heldout_vectors_path, "held-out query vectors"
    )
    _write_artifacts(args.out, results, heldout_vectors_content)
    sys.stdout.write(render_tally(results))
    return 0 if _seen_window_verdict(results) == "PASS" else 1


def _load_committed_results(path: str) -> dict:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing committed results file: {path}")
    try:
        with open(os.fspath(path), "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise ArtifactError(
            f"cannot read committed results file {path}: {exc}"
        ) from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ArtifactError(
            f"cannot parse committed results file {path}: {exc}"
        ) from exc
    if not isinstance(data, dict):
        raise ArtifactError(
            f"committed results file {path} is not a JSON object"
        )
    return data


def _read_committed_text(path: str, label: str) -> str:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing committed {label}: {path}")
    try:
        with open(os.fspath(path), "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise ArtifactError(
            f"cannot read committed {label} {path}: {exc}"
        ) from exc
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ArtifactError(
            f"committed {label} {path} is not valid UTF-8: {exc}"
        ) from exc


def _compare_meta(committed_meta: Any, fresh_meta: dict) -> list[str]:
    problems: list[str] = []
    if not isinstance(committed_meta, dict):
        return [f"committed meta is not an object: {committed_meta!r}"]
    for key in sorted(set(committed_meta) | set(fresh_meta)):
        if key not in committed_meta:
            problems.append(
                f"committed meta.{key} is missing (fresh {fresh_meta[key]!r})"
            )
        elif key not in fresh_meta:
            problems.append(
                f"committed meta.{key} is unexpected "
                f"({committed_meta[key]!r})"
            )
        elif not _strict_equal(committed_meta[key], fresh_meta[key]):
            problems.append(
                f"committed meta.{key} {committed_meta[key]!r} differs from "
                f"fresh {fresh_meta[key]!r}"
            )
    return problems


def _run_check_offline(args: argparse.Namespace) -> int:
    rule_text, prereg_sha = _load_prereg(args.prereg)
    seen_test_set, seen_sha = _load_test_set(args.test_set, "seen test set")
    heldout_test_set, heldout_sha = _load_test_set(
        args.heldout, "held-out test set"
    )
    seen_questions = _questions(seen_test_set, "seen test set")
    heldout_questions = _questions(heldout_test_set, "held-out test set")
    manifest, records, manifest_sha = _load_store(args.store)
    seen_map = _load_vectors(
        args.seen_vectors, "recorded seen query vectors"
    )
    if not os.path.isfile(args.seen_results):
        raise MissingInputError(
            f"missing committed PR #4 results file: {args.seen_results}"
        )
    pr4_results = _load_committed_results(args.seen_results)

    paths = artifact_paths(args.out)
    for key, label in (
        ("results", "results file"),
        ("tally", "tally file"),
        ("report", "report file"),
        ("heldout_query_vectors", "held-out query-vectors file"),
    ):
        if not os.path.isfile(paths[key]):
            raise MissingInputError(
                f"missing committed {label}: {paths[key]}"
            )

    committed_results = _load_committed_results(paths["results"])
    committed_tally_text = _read_committed_text(paths["tally"], "tally file")
    committed_report_text = _read_committed_text(paths["report"], "report file")

    differences: list[str] = []

    # Committed held-out query vectors: readable and matching the held-out texts.
    committed_heldout_map: dict[str, list[float]] | None = None
    try:
        committed_heldout_map = load_query_vectors(
            paths["heldout_query_vectors"]
        )
    except RetrieverError as exc:
        differences.append(
            "committed held-out query-vectors file is not readable: "
            f"{exc}"
        )
    if committed_heldout_map is not None:
        differences.extend(
            "committed held-out query-vectors: " + problem
            for problem in _heldout_vector_map_problems(
                committed_heldout_map, heldout_questions
            )
        )

    heldout_problems = _heldout_data_problems(heldout_test_set, records)
    differences.extend(heldout_problems)

    # Consistency of the committed results in memory.
    seen_committed = _section_block(committed_results, "seen")
    heldout_committed = _section_block(committed_results, "heldout")
    for set_name, block, checker in (
        ("seen", seen_committed, harness.check_consistent),
        ("heldout", heldout_committed, None),
    ):
        for ranker in ("baseline", "window"):
            section = block.get(ranker)
            if not isinstance(section, dict):
                differences.append(
                    f"committed results.{set_name}.{ranker} is missing or "
                    "not an object"
                )
                continue
            try:
                if set_name == "seen":
                    problems = checker(section)
                elif heldout is not None:
                    problems = heldout.check_set_consistent(section)
                else:
                    problems = ["eval/heldout.py is not available"]
            except Exception as exc:  # noqa: BLE001 - report as a difference
                differences.append(
                    f"committed results.{set_name}.{ranker}: cannot check "
                    f"consistency: {exc}"
                )
                continue
            for problem in problems:
                differences.append(
                    f"committed results.{set_name}.{ranker}: {problem}"
                )

    # Top-level format and meta against freshly computed meta.
    if committed_results.get("format") != RESULTS_FORMAT:
        differences.append(
            f"committed results format is {committed_results.get('format')!r}, "
            f"expected {RESULTS_FORMAT!r}"
        )
    embedder_info = _embedder_info(None, manifest)
    fresh_seen_meta = _seen_meta(
        seen_test_set, seen_sha, manifest, embedder_info
    )
    fresh_heldout_meta = _heldout_meta(
        heldout_test_set, heldout_sha, manifest, embedder_info
    )
    fresh_meta = _top_meta(
        rule_text,
        prereg_sha,
        seen_test_set,
        seen_sha,
        heldout_test_set,
        heldout_sha,
        manifest,
        manifest_sha,
        embedder_info,
    )
    differences.extend(_compare_meta(committed_results.get("meta"), fresh_meta))

    # Recompute everything from the committed vectors.
    missing_seen = [
        question["id"]
        for question in seen_questions
        if question["question"] not in seen_map
    ]
    for qid in missing_seen:
        differences.append(f"missing recorded seen query vector for {qid}")
    missing_heldout: list[str] = []
    if committed_heldout_map is not None:
        missing_heldout = [
            question["id"]
            for question in heldout_questions
            if question["question"] not in committed_heldout_map
        ]

    fresh_results: dict | None = None
    if (
        not missing_seen
        and committed_heldout_map is not None
        and not missing_heldout
        and not heldout_problems
    ):
        try:
            fresh_results = _build_results(
                records,
                seen_test_set,
                heldout_test_set,
                seen_map,
                committed_heldout_map,
                fresh_seen_meta,
                fresh_heldout_meta,
                fresh_meta,
            )
        except Exception as exc:  # noqa: BLE001 - report as a difference
            differences.append(
                f"cannot recompute results from committed vectors: {exc}"
            )

    if fresh_results is not None:
        result_differences: list[str] = []
        for set_name in ("seen", "heldout"):
            for ranker in ("baseline", "window"):
                committed_section = _section(
                    committed_results, set_name, ranker
                )
                fresh_section = _section(fresh_results, set_name, ranker)
                if not isinstance(committed_section, dict) or not committed_section:
                    result_differences.append(
                        f"committed results.{set_name}.{ranker} is missing"
                    )
                    continue
                try:
                    if set_name == "seen":
                        problems = harness.compare_results(
                            committed_section,
                            fresh_section,
                            score_tol=1e-6,
                        )
                    elif heldout is not None:
                        problems = heldout.compare_set_results(
                            committed_section,
                            fresh_section,
                            score_tol=1e-6,
                        )
                    else:
                        problems = ["eval/heldout.py is not available"]
                except Exception as exc:  # noqa: BLE001
                    result_differences.append(
                        f"cannot compare results.{set_name}.{ranker}: {exc}"
                    )
                    continue
                for problem in problems:
                    result_differences.append(
                        f"results.{set_name}.{ranker}: {problem}"
                    )
        if not result_differences:
            try:
                committed_dump = harness.dump_results(committed_results)
                fresh_dump = harness.dump_results(fresh_results)
            except Exception:
                committed_dump = fresh_dump = None
            if committed_dump != fresh_dump:
                result_differences.append(
                    "committed results.json differs from the freshly "
                    "recomputed results"
                )
        differences.extend(result_differences)

    # Seen baseline must equal the committed PR #4 results (within 1e-6).
    committed_seen_baseline = _section(committed_results, "seen", "baseline")
    if committed_seen_baseline:
        for problem in harness.compare_results(
            pr4_results, committed_seen_baseline, score_tol=1e-6
        ):
            differences.append(
                f"seen baseline vs committed PR #4 results: {problem}"
            )
    else:
        differences.append(
            "committed results has no seen baseline to compare with PR #4"
        )

    # Tally and report are deterministic functions of results.json.
    try:
        expected_tally_text = render_tally(committed_results)
    except Exception as exc:  # noqa: BLE001
        differences.append(
            f"cannot render tally from committed results: {exc}"
        )
    else:
        if committed_tally_text != expected_tally_text:
            differences.append(
                "committed tally.txt differs from the tally rendered from "
                "the committed results"
            )
    try:
        expected_report_text = build_report(committed_results)
    except Exception as exc:  # noqa: BLE001
        differences.append(
            f"cannot build report from committed results: {exc}"
        )
    else:
        if committed_report_text != expected_report_text:
            differences.append(
                "committed report.md differs from the report built from "
                "the committed results"
            )

    if differences:
        for problem in differences:
            print(_sanitize_line(problem))
        return 1
    print("OK: committed WP-4b artifacts are consistent")
    return 0


def _run_check_model(args: argparse.Namespace) -> int:
    embedder_obj = LocalOnnxEmbedder(args.model_dir)
    heldout_test_set, _heldout_sha = _load_test_set(
        args.heldout, "held-out test set"
    )
    heldout_questions = _questions(heldout_test_set, "held-out test set")
    paths = artifact_paths(args.out)
    vectors_path = paths["heldout_query_vectors"]
    if not os.path.isfile(vectors_path):
        raise MissingInputError(
            f"missing committed held-out query-vectors file: {vectors_path}"
        )
    try:
        recorded_map = load_query_vectors(vectors_path)
    except RetrieverError as exc:
        raise ArtifactError(
            "cannot read committed held-out query-vectors file "
            f"{vectors_path}: {exc}"
        ) from exc

    differences: list[str] = []
    expected_texts = {question["question"] for question in heldout_questions}
    cosines: list[float] = []
    for question in heldout_questions:
        text = question["question"]
        recorded = recorded_map.get(text)
        if recorded is None:
            differences.append(
                f"{question['id']}: missing recorded held-out query vector"
            )
            continue
        fresh = embedder_obj.embed(text)
        try:
            cosine = vector_check.cosine(fresh, recorded)
        except ValueError as exc:
            differences.append(
                f"{question['id']}: cannot compare vectors: {exc}"
            )
            continue
        cosines.append(cosine)
        if cosine < vector_check.COSINE_MIN:
            differences.append(
                f"{question['id']}: cosine {cosine:.9g} below "
                f"{vector_check.COSINE_MIN:.9g}"
            )
    for extra in sorted(set(recorded_map) - expected_texts):
        differences.append(
            "unexpected question text in committed held-out query vectors: "
            f"{extra!r}"
        )
    if len(recorded_map) != len(heldout_questions):
        differences.append(
            f"committed held-out query-vectors file has {len(recorded_map)} "
            f"vectors, expected {len(heldout_questions)}"
        )

    for problem in differences:
        print(_sanitize_line(problem))
    min_cosine = min(cosines) if cosines else 1.0
    print(
        f"SUMMARY: queries={len(heldout_questions)} "
        f"min_query_cosine={min_cosine:.9g} differences={len(differences)}"
    )
    return 1 if differences else 0


# ---------------------------------------------------------------------------
# CLI


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_window_measurement.py",
        description=(
            "WP-4b window-rule (WM-1) measurement driver. Choose exactly one "
            "of --model-dir DIR and --offline."
        ),
    )
    parser.add_argument(
        "--store",
        "--store-dir",
        "--store-path",
        dest="store",
        default=DEFAULT_STORE,
        help="store directory (read-only)",
    )
    parser.add_argument(
        "--test-set",
        "--test-set-file",
        "--test-set-path",
        "--seen-set",
        "--seen-test-set",
        "--seen-test-set-file",
        dest="test_set",
        default=DEFAULT_SEEN_TEST_SET,
        help="seen test-set JSON file",
    )
    parser.add_argument(
        "--heldout",
        "--heldout-set",
        "--heldout-test-set",
        "--heldout-test-set-file",
        "--heldout-set-path",
        "--heldout-set-file",
        "--heldout-file",
        "--heldout-json",
        dest="heldout",
        default=DEFAULT_HELDOUT_TEST_SET,
        help="held-out test-set JSON file",
    )
    parser.add_argument(
        "--seen-vectors",
        "--seen-vector-file",
        "--seen-vectors-file",
        "--seen-query-vectors",
        "--seen-query-vectors-file",
        "--recorded-seen-vectors",
        "--recorded-vectors",
        "--recorded-vectors-file",
        "--recorded-query-vectors",
        "--pr4-vectors",
        "--pr4-query-vectors",
        "--seen-vectors-jsonl",
        dest="seen_vectors",
        default=DEFAULT_SEEN_VECTORS,
        help="recorded PR #4 seen query-vector JSONL file",
    )
    parser.add_argument(
        "--seen-results",
        "--seen-results-file",
        "--seen-results-json",
        "--pr4-results",
        "--pr4-results-file",
        "--pr4-results-json",
        "--baseline-results",
        "--baseline-results-file",
        "--committed-seen-results",
        "--recorded-results",
        "--recorded-results-json",
        dest="seen_results",
        default=DEFAULT_SEEN_RESULTS,
        help="committed PR #4 results JSON file",
    )
    parser.add_argument(
        "--vectors",
        "--heldout-vectors",
        "--heldout-vector-file",
        "--heldout-query-vectors",
        dest="vectors",
        default=None,
        help="held-out query-vector JSONL file (default: in --out)",
    )
    parser.add_argument(
        "--prereg",
        "--prereg-path",
        "--preregistration",
        "--prereg-file",
        dest="prereg",
        default=DEFAULT_PREREG,
        help="WP-4b pre-registration Markdown file",
    )
    parser.add_argument(
        "--out",
        "--out-dir",
        "--outdir",
        "--output-dir",
        "--output",
        dest="out",
        default=OUT_DIR,
        help="output directory for the WP-4b artifacts",
    )
    parser.add_argument(
        "--model-dir",
        default=None,
        help="model directory for the real LocalOnnxEmbedder",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="use recorded query vectors; no model runtime",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare without writing",
    )
    return parser


def _validate_args(args: argparse.Namespace) -> str | None:
    has_model = args.model_dir is not None
    if has_model and args.offline:
        return "choose exactly one of --model-dir and --offline, not both"
    if not has_model and not args.offline:
        return "choose exactly one of --model-dir and --offline"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 2

    usage_error = _validate_args(args)
    if usage_error is not None:
        print(f"usage error: {usage_error}", file=sys.stderr)
        return 2

    try:
        if args.check and args.offline:
            return _run_check_offline(args)
        if args.check and args.model_dir is not None:
            return _run_check_model(args)
        if args.offline:
            return _run_offline(args)
        return _run_model(args)
    except DriverError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    except ModelUnavailableError as exc:
        print(f"model unavailable: {exc}", file=sys.stderr)
        return 3
    except TokenLimitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except (
        StoreError,
        RetrieverError,
        harness.HarnessError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except Exception as exc:  # noqa: BLE001 - no traceback from data errors
        print(f"error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
