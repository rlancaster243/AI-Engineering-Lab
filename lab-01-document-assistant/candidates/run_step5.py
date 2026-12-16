#!/usr/bin/env python3
"""WP-4c step 5: the single scored fresh-set run and its model-free check.

Implements the step-5 driver of ``docs/engineering/
lab01-wp4c-steps45-contract.md`` (I8) and pre-registration sections 2, 5 and
10 (amendment 1).

Modes:
  --baseline-model-dir DIR [--candidate-model-dir DIR] --out DIR
        The scored run, once.  Reads and validates the winner from
        step4/selection.json (against the step-4 results files and run-log
        statuses), verifies the fresh set sha256 through ``load_fresh_set``
        BEFORE anything is written, validates every required input (model
        directories, candidate manifest, stores) before the marker, writes
        step5/step5.outcome.json FIRST as the marker ``started`` (so a crash
        can never be followed by a second scoring), scores the winner and the
        baseline on the 30 fresh questions, and writes the fresh query
        vectors, fresh results, tally, report and the final outcome JSON.
        --candidate-model-dir is required only when the winner is d1 or d2.
        The default candidate manifest is the real committed manifest for d1
        or d2 (d1-nomic-embed-text-v1.5.json / d2-bge-m3.json).
  --offline --check --out DIR
        Writes nothing: recomputes the fresh results from the committed
        query vectors and store, recomputes the outcome, tally and report,
        and compares them with the committed files.  Exit 0 only if identical.

Exit codes (as retriever/run_window_measurement.py): 0 ok / check identical,
1 FAIL verdict or check differences, 2 usage, 3 data errors (including a
fresh-set sha256 mismatch or model/runtime error), 4 missing inputs or
committed artifacts, 5 refusal.

Test seams (module-level hooks; ``None`` selects the real implementation,
imported lazily so that this module imports without W21/W22's modules):
  SEEN_SET_LOADER(lab_dir) -> seen-set dict       (default seen_set.load_seen_set)
  FRESH_SET_LOADER(lab_dir) -> fresh-set dict     (default seen_set.load_fresh_set)
  STORE_CORPUS_HASHES(records) -> list[str]       (default seen_set.store_corpus_hashes)
  BM25_RETRIEVER_CLASS                            (default lexical.Bm25Retriever)
  RRF_RETRIEVER_CLASS                             (default fusion.RrfRetriever)
  BASELINE_EMBEDDER_FACTORY(model_dir, manifest_path) -> embedder
                                                  (default LocalOnnxEmbedder)
  CANDIDATE_LOADER(manifest_path, model_dir, verify_hashes=True)
                                                  (default onnx_candidate.load_candidate)

Standard library only.  The ONNX runtime is imported lazily by the embedders
and is needed only in the scored-run mode.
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
    os.path.join(_LAB_DIR, "retriever"),
):
    if _subpath not in sys.path:
        sys.path.insert(0, _subpath)

import harness  # noqa: E402  (import after sys.path setup)
import heldout  # noqa: E402
import selection as selection_module  # noqa: E402
from embedder import (  # noqa: E402
    LocalOnnxEmbedder,
    ModelUnavailableError,
    TokenLimitError,
)
from retriever import (  # noqa: E402
    Retriever,
    RetrieverError,
    load_query_vectors,
)
from store import StoreError, read_store  # noqa: E402

# ---------------------------------------------------------------------------
# Constants and test seams

STEM = "step5"
OUTCOME_FORMAT = "lab01-wp4c-step5-outcome/1"
K = harness.K
DISPLAY_K = harness.DISPLAY_K
FRESH_N = 30
PASS_HITS = 23  # ceil(0.75 * 30), fixed in the pre-registration

ROW1 = "row1: winner a, b or c reached 23 of 30"
ROW2 = (
    "row2: winner d1 or d2 reached 23 of 30, adoption waits for Russell"
)
ROW3 = "row3: nothing reaches 23 of 30 (winner and baseline both below 23)"
GAP = (
    "gap: winner fails, baseline passes, no code change, SA room and "
    "Russell decide"
)

DEFAULT_OUT_DIR = os.path.join(_HERE, "output", "step5")
DEFAULT_STORE = os.path.join(
    _LAB_DIR, "store", "output", "pg43-chapters-1-5.store"
)
DEFAULT_BASELINE_MANIFEST = os.path.join(
    _LAB_DIR, "embedder", "model-manifest.json"
)
DEFAULT_MANIFESTS_DIR = os.path.join(_HERE, "manifests")
# Real committed candidate manifest file names (same mapping as
# candidates/regenerate.py CANDIDATE_MANIFESTS).
CANDIDATE_MANIFESTS = {
    "d1": "d1-nomic-embed-text-v1.5.json",
    "d2": "d2-bge-m3.json",
}
SELECTION_FORMAT = "lab01-wp4c-selection/1"

# Test seams; see the module docstring.
SEEN_SET_LOADER = None
FRESH_SET_LOADER = None
STORE_CORPUS_HASHES = None
BM25_RETRIEVER_CLASS = None
RRF_RETRIEVER_CLASS = None
BASELINE_EMBEDDER_FACTORY = None
CANDIDATE_LOADER = None


# ---------------------------------------------------------------------------
# Errors


class DriverError(Exception):
    """A driver error carrying its process exit code."""

    code = 3


class UsageError(DriverError):
    """Bad command-line arguments (exit 2)."""

    code = 2


class DataError(DriverError):
    """Invalid data, sha256 mismatch or model/runtime error (exit 3)."""

    code = 3


class MissingInputError(DriverError):
    """A required input or committed artifact is missing (exit 4)."""

    code = 4


class ArtifactError(DriverError):
    """A committed artifact exists but cannot be read or parsed (exit 4)."""

    code = 4


class RefusalError(DriverError):
    """The scored fresh-set run is committed already (exit 5)."""

    code = 5


# ---------------------------------------------------------------------------
# Lazy adapters to the modules written in parallel by W21 and W22


def _load_seen_set(lab_dir: str) -> dict:
    try:
        if SEEN_SET_LOADER is not None:
            data = SEEN_SET_LOADER(lab_dir)
        else:
            import seen_set  # local import: W22's module

            data = seen_set.load_seen_set(lab_dir)
    except ValueError as exc:
        raise DataError(f"cannot load the seen set: {exc}") from exc
    if not isinstance(data, dict):
        raise DataError("the seen set is not a JSON object")
    return data


def _load_fresh_set(lab_dir: str) -> dict:
    try:
        if FRESH_SET_LOADER is not None:
            data = FRESH_SET_LOADER(lab_dir)
        else:
            import seen_set  # local import: W22's module

            data = seen_set.load_fresh_set(lab_dir)
    except ValueError as exc:
        raise DataError(f"fresh set verification failed: {exc}") from exc
    if not isinstance(data, dict):
        raise DataError("the fresh set is not a JSON object")
    return data


def _store_corpus_hashes(records: list[dict]) -> list[str]:
    if STORE_CORPUS_HASHES is not None:
        hashes = STORE_CORPUS_HASHES(records)
    else:
        import seen_set  # local import: W22's module

        hashes = seen_set.store_corpus_hashes(records)
    if not isinstance(hashes, list):
        raise DataError("store_corpus_hashes did not return a list")
    return hashes


def _bm25_class() -> Any:
    if BM25_RETRIEVER_CLASS is not None:
        return BM25_RETRIEVER_CLASS
    import lexical  # local import: W21's module

    return lexical.Bm25Retriever


def _rrf_class() -> Any:
    if RRF_RETRIEVER_CLASS is not None:
        return RRF_RETRIEVER_CLASS
    import fusion  # local import: W21's module

    return fusion.RrfRetriever


def _make_baseline_embedder(model_dir: str, manifest_path: str) -> Any:
    if BASELINE_EMBEDDER_FACTORY is not None:
        return BASELINE_EMBEDDER_FACTORY(model_dir, manifest_path)
    return LocalOnnxEmbedder(model_dir, manifest_path=manifest_path)


def _load_candidate(manifest_path: str, model_dir: str) -> Any:
    if CANDIDATE_LOADER is not None:
        return CANDIDATE_LOADER(
            manifest_path, model_dir, verify_hashes=True
        )
    import onnx_candidate  # local import: W22's module

    return onnx_candidate.load_candidate(
        manifest_path, model_dir, verify_hashes=True
    )


# ---------------------------------------------------------------------------
# Small helpers


def outcome_path(out_dir: str) -> str:
    return os.path.join(os.fspath(out_dir), "step5.outcome.json")


def tally_path(out_dir: str) -> str:
    return os.path.join(os.fspath(out_dir), "step5.tally.txt")


def report_path(out_dir: str) -> str:
    return os.path.join(os.fspath(out_dir), "step5.report.md")


def fresh_vectors_path(out_dir: str, code: str) -> str:
    return os.path.join(os.fspath(out_dir), f"{code}.fresh-query-vectors.jsonl")


def fresh_results_path(out_dir: str, code: str) -> str:
    return os.path.join(os.fspath(out_dir), f"{code}.fresh-results.json")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sanitize_line(text: Any) -> str:
    return str(text).replace("\r", " ").replace("\n", " ")


def _read_bytes(path: str, label: str) -> bytes:
    try:
        with open(os.fspath(path), "rb") as handle:
            return handle.read()
    except OSError as exc:
        raise MissingInputError(f"cannot read {label} {path}: {exc}") from exc


def _load_committed_json(path: str, label: str) -> tuple[dict, bytes]:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing {label}: {path}")
    raw = _read_bytes(path, label)
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        raise ArtifactError(f"cannot parse {label} {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ArtifactError(f"{label} {path} is not a JSON object")
    return data, raw


def _read_committed_text(path: str, label: str) -> str:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing {label}: {path}")
    raw = _read_bytes(path, label)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ArtifactError(
            f"committed {label} {path} is not valid UTF-8: {exc}"
        ) from exc


def _dumps(obj: Any) -> str:
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def _load_store(store_dir: str) -> tuple[dict, list[dict]]:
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
        manifest, records = read_store(store_path)
    except StoreError as exc:
        raise DataError(f"store error: {exc}") from exc
    if not isinstance(manifest, dict) or not isinstance(records, list):
        raise DataError("store manifest/records have an invalid shape")
    return manifest, records


def _questions(test_set: dict, label: str) -> list[dict]:
    questions = test_set.get("questions")
    if not isinstance(questions, list):
        raise DataError(f"{label} has no questions list")
    checked: list[dict] = []
    seen_ids: set[str] = set()
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            raise DataError(f"{label} question {index} is not an object")
        qid = question.get("id")
        if not isinstance(qid, str) or qid == "":
            raise DataError(f"{label} question {index} has no string id")
        if qid in seen_ids:
            raise DataError(f"{label} has duplicate question id {qid!r}")
        seen_ids.add(qid)
        if not isinstance(question.get("question"), str):
            raise DataError(f"{label} question {qid} has no string question")
        gold = question.get("gold_passage")
        if not isinstance(gold, dict) or not isinstance(gold.get("text"), str):
            raise DataError(
                f"{label} question {qid} has no gold_passage with string text"
            )
        checked.append(question)
    if not checked:
        raise DataError(f"{label} has no questions")
    return checked


def _render_query_vectors(
    items: list[tuple[str, str, list[float]]],
) -> str:
    """Render query-vector JSONL in the retriever.write_query_vectors format."""
    lines: list[str] = []
    for index, item in enumerate(items):
        try:
            qid, question, vector = item
        except (TypeError, ValueError) as exc:
            raise DataError(
                f"query-vector item {index} must be a triple"
            ) from exc
        if not isinstance(qid, str) or not isinstance(question, str):
            raise DataError(
                f"query-vector item {index} id/question must be strings"
            )
        question_hash = hashlib.sha256(question.encode("utf-8")).hexdigest()
        if not isinstance(vector, (list, tuple)) or not vector:
            raise DataError(
                f"query-vector item {index} vector must be a non-empty list"
            )
        formatted: list[float] = []
        for component_index, component in enumerate(vector):
            if isinstance(component, bool) or not isinstance(
                component, (int, float)
            ):
                raise DataError(
                    f"query-vector item {index} vector[{component_index}] is "
                    "not a number"
                )
            number = float(component)
            if not math.isfinite(number):
                raise DataError(
                    f"query-vector item {index} vector[{component_index}] is "
                    "not finite"
                )
            formatted.append(float(f"{number:.9g}"))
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


def _embed_questions(
    embedder_obj: Any,
    questions: list[dict],
    method_name: str,
) -> tuple[list[tuple[str, str, list[float]]], dict[str, list[float]]]:
    """Embed each question once with the named embedder method."""
    method = getattr(embedder_obj, method_name, None)
    if not callable(method):
        raise DataError(
            f"embedder has no callable {method_name}() method"
        )
    items: list[tuple[str, str, list[float]]] = []
    vector_map: dict[str, list[float]] = {}
    for question in questions:
        text = question["question"]
        vector = method(text)
        if not isinstance(vector, (list, tuple)) or not vector:
            raise DataError(
                f"{question['id']}: embedder returned an invalid vector"
            )
        copied: list[float] = []
        for component in vector:
            if isinstance(component, bool) or not isinstance(
                component, (int, float)
            ):
                raise DataError(
                    f"{question['id']}: embedder vector has a non-number"
                )
            number = float(component)
            if not math.isfinite(number):
                raise DataError(
                    f"{question['id']}: embedder vector has a non-finite value"
                )
            copied.append(number)
        if text in vector_map:
            raise DataError(f"duplicate question text in fresh set: {text!r}")
        vector_map[text] = copied
        items.append((question["id"], text, list(copied)))
    return items, vector_map


def _vector_map_problems(
    recorded_map: dict[str, list[float]],
    questions: list[dict],
    label: str,
) -> list[str]:
    problems: list[str] = []
    expected = {q["question"] for q in questions}
    if len(recorded_map) != len(expected):
        problems.append(
            f"{label} has {len(recorded_map)} vectors for {len(expected)} "
            "questions"
        )
    for question in questions:
        if question["question"] not in recorded_map:
            problems.append(f"missing query vector for {question['id']}")
    for text in sorted(set(recorded_map) - expected):
        problems.append(f"unexpected question text in {label}: {text!r}")
    return problems


def _results_problems(results: Any, questions: list[dict], code: str) -> list[str]:
    problems = [
        f"{code}: {problem}" for problem in heldout.check_set_consistent(results)
    ]
    if not isinstance(results, dict):
        return problems
    result_questions = results.get("questions")
    if not isinstance(result_questions, list):
        return problems + [f"{code}: questions is not a list"]
    got_ids = [
        q.get("id") if isinstance(q, dict) else None
        for q in result_questions
    ]
    expected_ids = [q["id"] for q in questions]
    if got_ids != expected_ids:
        problems.append(
            f"{code}: question ids/order differ from the fresh set: "
            f"{got_ids!r} != {expected_ids!r}"
        )
    return problems


def _fresh_meta(
    code: str, method: str, fresh_set: dict, manifest: dict
) -> dict:
    return {
        "candidate": code,
        "method": method,
        "test_set_id": fresh_set.get("test_set_id"),
        "k": K,
        "display_k": DISPLAY_K,
        "store_records_sha256": manifest.get("records_sha256"),
    }


# ---------------------------------------------------------------------------
# Fresh-versus-seen statistics (computed from the gold_passage texts)


def _median(values: list[int]) -> float:
    if not values:
        raise DataError("median of an empty list")
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2 == 1:
        return float(ordered[mid])
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def _gold_words_stats(questions: list[dict]) -> dict:
    counts = [len(q["gold_passage"]["text"].split()) for q in questions]
    chapters: dict[str, int] = {str(chapter): 0 for chapter in range(1, 6)}
    for question in questions:
        chapter = question["gold_passage"].get("chapter")
        if chapter is None:
            continue
        key = str(chapter)
        chapters[key] = chapters.get(key, 0) + 1
    return {
        "n": len(questions),
        "gold_words": {
            "median": _median(counts),
            "min": min(counts),
            "max": max(counts),
        },
        "chapter_counts": chapters,
    }


def compute_fresh_vs_seen(fresh_set: dict, seen_set: dict) -> dict:
    """Compute gold-word medians/min/max and chapter counts from the files."""
    fresh_questions = _questions(fresh_set, "fresh set")
    seen_questions = _questions(seen_set, "seen set")
    groups = {
        "fresh": fresh_questions,
        "seen_q01_q16": [
            q for q in seen_questions if str(q.get("id", "")).startswith("Q")
        ],
        "seen_h01_h30": [
            q for q in seen_questions if str(q.get("id", "")).startswith("H")
        ],
        "seen_46": seen_questions,
    }
    gold_words: dict[str, dict] = {}
    chapter_counts: dict[str, dict] = {}
    for name, questions in groups.items():
        if not questions:
            raise DataError(f"cannot compute statistics: {name} is empty")
        stats = _gold_words_stats(questions)
        gold_words[name] = {"n": stats["n"], **stats["gold_words"]}
        chapter_counts[name] = stats["chapter_counts"]
    return {
        "gold_words": gold_words,
        "chapter_counts": chapter_counts,
    }


# ---------------------------------------------------------------------------
# Outcome computation, tally and report (deterministic functions)


def _question_map(results: dict, code: str) -> dict[str, dict]:
    questions = results.get("questions")
    if not isinstance(questions, list):
        raise DataError(f"{code} results has no questions list")
    mapping: dict[str, dict] = {}
    for question in questions:
        if not isinstance(question, dict):
            raise DataError(f"{code} results has a non-object question")
        qid = question.get("id")
        if not isinstance(qid, str):
            raise DataError(f"{code} results has a question without string id")
        mapping[qid] = question
    return mapping


def _hits_of(results: dict, code: str) -> int:
    tally = results.get("tally")
    if not isinstance(tally, dict):
        raise DataError(f"{code} results has no tally object")
    hits = tally.get("hits")
    if isinstance(hits, bool) or not isinstance(hits, int) or hits < 0:
        raise DataError(f"{code} results tally.hits is invalid: {hits!r}")
    return hits


def outcome_row_for(
    winner: str, winner_hits: int, baseline_hits: int, pass_bar: int = PASS_HITS
) -> str:
    """Return the exact pre-registered section-10 outcome-table row."""
    if winner_hits >= pass_bar:
        if winner in ("a", "b", "c"):
            return ROW1
        return ROW2
    # Winner failed.  The gap case is only possible when the winner is not
    # the baseline (the baseline is the only other scored candidate).
    if winner != "a" and baseline_hits >= pass_bar:
        return GAP
    return ROW3


def compute_gains_losses(
    winner: str, baseline_results: dict, winner_results: dict
) -> dict:
    """Return which fresh questions each of winner and baseline gains/loses."""
    baseline_map = _question_map(baseline_results, "a")
    winner_map = _question_map(winner_results, winner)
    order = [q.get("id") for q in baseline_results.get("questions", [])]
    winner_gains: list[str] = []
    winner_losses: list[str] = []
    if winner != "a":
        for qid in order:
            if not isinstance(qid, str):
                continue
            base_q = baseline_map.get(qid)
            win_q = winner_map.get(qid)
            if base_q is None or win_q is None:
                raise DataError(
                    f"fresh results are missing question {qid!r} in one of "
                    "the scored candidates"
                )
            base_hit = base_q.get("hit") is True
            win_hit = win_q.get("hit") is True
            if win_hit and not base_hit:
                winner_gains.append(qid)
            elif base_hit and not win_hit:
                winner_losses.append(qid)
    return {
        "winner": winner,
        "baseline": "a",
        "winner_gains": winner_gains,
        "winner_losses": winner_losses,
        "baseline_gains": list(winner_losses),
        "baseline_losses": list(winner_gains),
    }


def build_outcome(
    winner: str,
    results_by_code: dict[str, dict],
    fresh_set: dict,
    seen_set: dict,
) -> dict:
    """Build the deterministic final step5.outcome.json payload."""
    if winner not in selection_module.CANDIDATE_ORDER:
        raise DataError(f"invalid winner code: {winner!r}")
    if "a" not in results_by_code or winner not in results_by_code:
        raise DataError("the baseline and winner fresh results are required")
    fresh_questions = _questions(fresh_set, "fresh set")
    n = len(fresh_questions)
    pass_bar = heldout.info_bar(n)
    baseline_results = results_by_code["a"]
    winner_results = results_by_code[winner]
    baseline_hits = _hits_of(baseline_results, "a")
    winner_hits = _hits_of(winner_results, winner)
    verdict = "PASS" if winner_hits >= pass_bar else "FAIL"
    row = outcome_row_for(winner, winner_hits, baseline_hits, pass_bar)
    return {
        "format": OUTCOME_FORMAT,
        "winner": winner,
        "winner_hits": winner_hits,
        "baseline_hits": baseline_hits,
        "n": n,
        "pass_bar": pass_bar,
        "verdict": verdict,
        "outcome_row": row,
        "fresh_vs_seen": compute_fresh_vs_seen(fresh_set, seen_set),
        "gains_losses": compute_gains_losses(
            winner, baseline_results, winner_results
        ),
    }


def _chapter_sequence(counts: dict) -> str:
    values: list[str] = []
    for chapter in range(1, 6):
        values.append(str(counts.get(str(chapter), 0)))
    for key in sorted(counts):
        if key not in {str(c) for c in range(1, 6)}:
            values.append(str(counts[key]))
    return "/".join(values)


def _stats_lines(outcome: dict) -> list[str]:
    stats = outcome.get("fresh_vs_seen", {})
    gold_words = stats.get("gold_words", {})
    chapters = stats.get("chapter_counts", {})
    lines: list[str] = []
    labels = (
        ("fresh", "fresh set"),
        ("seen_q01_q16", "seen Q01-Q16"),
        ("seen_h01_h30", "seen H01-H30"),
        ("seen_46", "seen 46 together"),
    )
    for key, label in labels:
        entry = gold_words.get(key)
        if not isinstance(entry, dict):
            continue
        counts = chapters.get(key, {})
        lines.append(
            f"{label}: n={entry.get('n')} median={entry.get('median')} "
            f"min={entry.get('min')} max={entry.get('max')} "
            f"chapters(1..5)={_chapter_sequence(counts)}"
        )
    return lines


def _hits_rate_mrr(results: dict) -> tuple[int, int, Any, Any]:
    tally = results.get("tally", {})
    hits = tally.get("hits")
    n = tally.get("n")
    return hits, n, tally.get("hit_rate"), tally.get("mrr")


def render_tally_step5(
    winner: str,
    results_by_code: dict[str, dict],
    outcome: dict,
    fresh_set: dict,
) -> str:
    """Render the deterministic step-5 tally text (newline-terminated)."""
    lines: list[str] = [
        "WP-4c step 5 fresh-set tally",
        f"winner: {winner}; baseline: a",
        f"verdict for the winner against {outcome.get('pass_bar')} of "
        f"{outcome.get('n')}: {outcome.get('verdict')}",
        f"winner hits: {outcome.get('winner_hits')}/{outcome.get('n')}; "
        f"baseline hits: {outcome.get('baseline_hits')}/{outcome.get('n')}",
        f"outcome table row: {outcome.get('outcome_row')}",
        "",
        "Fresh-versus-seen differences (computed from the files):",
    ]
    lines.extend(_stats_lines(outcome))
    gains = outcome.get("gains_losses", {})
    lines.append("")
    lines.append(
        f"winner gains vs baseline: {', '.join(gains.get('winner_gains', [])) or 'none'}"
    )
    lines.append(
        f"winner loses vs baseline: {', '.join(gains.get('winner_losses', [])) or 'none'}"
    )
    codes = ["a"]
    if winner != "a":
        codes.append(winner)
    for code in codes:
        results = results_by_code.get(code)
        if not isinstance(results, dict):
            continue
        lines.append("")
        lines.append(f"== {code} fresh-results ==")
        lines.append(
            heldout.render_set_tally(
                results, f"{code} (fresh set, reported on its own)"
            ).rstrip("\n")
        )
    return "\n".join(lines) + "\n"


def build_report_step5(
    winner: str,
    results_by_code: dict[str, dict],
    outcome: dict,
    fresh_set: dict,
) -> str:
    """Render the deterministic step-5 Markdown report (newline-terminated)."""
    fresh_questions = _questions(fresh_set, "fresh set")
    fresh_ids = [q["id"] for q in fresh_questions]
    baseline_results = results_by_code["a"]
    winner_results = results_by_code[winner]
    baseline_map = _question_map(baseline_results, "a")
    winner_map = _question_map(winner_results, winner)
    n = outcome.get("n")
    pass_bar = outcome.get("pass_bar")
    verdict = outcome.get("verdict")
    row = outcome.get("outcome_row")

    lines: list[str] = [
        f"WP-4c step 5 fresh-set report",
        "",
        f"VERDICT for the winner ({winner}) against {pass_bar} of {n}: {verdict}",
        f"Winner: {winner}; winner hits: {outcome.get('winner_hits')}/{n}; "
        f"baseline hits: {outcome.get('baseline_hits')}/{n}",
        f"Outcome table row: {row}",
        "",
    ]
    if winner == "a":
        lines.append(
            "The winner is the baseline (a); it is reported once, as the winner."
        )
        lines.append("")
    lines.append("The fresh set is reported on its own, never pooled with the seen set.")
    lines.append("")

    base_hits, base_n, base_rate, base_mrr = _hits_rate_mrr(baseline_results)
    win_hits, win_n, win_rate, win_mrr = _hits_rate_mrr(winner_results)
    lines.append("## Side-by-side fresh-set results")
    lines.append("")
    if winner == "a":
        lines.append("| Metric | a (winner = baseline) |")
        lines.append("| --- | --- |")
        lines.append(f"| hits | {base_hits}/{base_n} |")
        lines.append(f"| hit_rate@4 | {base_rate} |")
        lines.append(f"| MRR@4 | {base_mrr} |")
    else:
        lines.append("| Metric | Baseline (a) | Winner (" + winner + ") |")
        lines.append("| --- | --- | --- |")
        lines.append(f"| hits | {base_hits}/{base_n} | {win_hits}/{win_n} |")
        lines.append(f"| hit_rate@4 | {base_rate} | {win_rate} |")
        lines.append(f"| MRR@4 | {base_mrr} | {win_mrr} |")
    lines.append("")
    lines.append(
        "With n = 30 a hit rate carries a 95% interval of roughly +-17 "
        "percentage points; it is reported and not used to move the pass line."
    )
    lines.append("")

    lines.append("## Per-question ranks")
    lines.append("")
    if winner == "a":
        lines.append(
            "| Question | a gold rank | Hit | a display rank |"
        )
        lines.append("| --- | --- | --- | --- |")
        for qid in fresh_ids:
            q = baseline_map.get(qid, {})
            rank = q.get("gold_rank")
            display = q.get("gold_rank_display")
            lines.append(
                f"| {qid} | {'-' if rank is None else rank} | "
                f"{'HIT' if q.get('hit') is True else 'MISS'} | "
                f"{'-' if display is None else display} |"
            )
    else:
        lines.append(
            "| Question | Baseline gold rank | Winner gold rank | Baseline | "
            "Winner | Baseline display rank | Winner display rank |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for qid in fresh_ids:
            base_q = baseline_map.get(qid, {})
            win_q = winner_map.get(qid, {})
            base_rank = base_q.get("gold_rank")
            win_rank = win_q.get("gold_rank")
            base_display = base_q.get("gold_rank_display")
            win_display = win_q.get("gold_rank_display")
            lines.append(
                f"| {qid} | {'-' if base_rank is None else base_rank} | "
                f"{'-' if win_rank is None else win_rank} | "
                f"{'HIT' if base_q.get('hit') is True else 'MISS'} | "
                f"{'HIT' if win_q.get('hit') is True else 'MISS'} | "
                f"{'-' if base_display is None else base_display} | "
                f"{'-' if win_display is None else win_display} |"
            )
    lines.append("")

    lines.append("## Questions gained and lost against the baseline")
    lines.append("")
    gains = outcome.get("gains_losses", {})
    if winner == "a":
        lines.append("The winner is the baseline; there are no gains or losses.")
    else:
        lines.append(
            "Winner gains (winner HIT, baseline MISS): "
            + (", ".join(gains.get("winner_gains", [])) or "none")
        )
        lines.append("")
        lines.append(
            f"Winner loses (winner MISS, baseline HIT): "
            + (", ".join(gains.get("winner_losses", [])) or "none")
        )
        lines.append("")
        lines.append(
            "Baseline gains (baseline HIT, winner MISS): "
            + (", ".join(gains.get("baseline_gains", [])) or "none")
        )
        lines.append("")
        lines.append(
            "Baseline loses (baseline MISS, winner HIT): "
            + (", ".join(gains.get("baseline_losses", [])) or "none")
        )
    lines.append("")

    lines.append("## Fresh-versus-seen differences (computed from the files)")
    lines.append("")
    lines.extend(_stats_lines(outcome))
    lines.append("")
    lines.append(
        f"The pass line stays {pass_bar} of {n}; it is not adjusted for these "
        "differences."
    )
    lines.append("")
    lines.append("## Outcome table row")
    lines.append("")
    lines.append(row)
    lines.append("")
    lines.append("## How to regenerate")
    lines.append("")
    lines.append("The scored run (once; refuses when step5.outcome.json exists):")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/candidates/run_step5.py "
        "--baseline-model-dir DIR --out NEWDIR"
    )
    lines.append("```")
    lines.append("")
    lines.append("The model-free check (writes nothing):")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/candidates/run_step5.py "
        "--offline --check --out lab-01-document-assistant/candidates/output/step5"
    )
    lines.append("```")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Guards and artifact writing


def _guard_once(out_dir: str, marker_path: str) -> None:
    if os.path.exists(marker_path):
        raise RefusalError(
            "the scored step-5 fresh-set run is committed or was started "
            f"already ({marker_path}); no retry is permitted"
        )


def _write_marker(out_dir: str) -> str:
    """Write step5.outcome.json FIRST as the literal marker ``started``."""
    out = os.path.abspath(os.fspath(out_dir))
    try:
        os.makedirs(out, exist_ok=True)
    except OSError as exc:
        raise DataError(f"cannot create output directory {out_dir}: {exc}") from exc
    if not os.path.isdir(out):
        raise DataError(f"output path is not a directory: {out_dir}")
    marker = outcome_path(out)
    try:
        with open(marker, "wb") as handle:
            handle.write(b"started\n")
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise DataError(f"cannot write the step-5 guard marker {marker}: {exc}") from exc
    return marker


def _write_step5_artifacts(
    out_dir: str,
    contents: dict[str, bytes],
    outcome_bytes: bytes,
) -> None:
    """Write step-5 artifacts; the final outcome.json is replaced last.

    ``step5.outcome.json`` already exists as the ``started`` marker.  If any
    write fails, the marker is left in place so a second run is refused.
    """
    final_paths = dict(contents)
    marker = outcome_path(out_dir)
    existed_before = {
        path: os.path.lexists(path) for path in final_paths
    }
    temp_paths = {path: path + ".tmp" for path in final_paths}
    outcome_temp = marker + ".tmp"
    renamed: list[str] = []
    try:
        for path, data in final_paths.items():
            with open(temp_paths[path], "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
        with open(outcome_temp, "wb") as handle:
            handle.write(outcome_bytes)
            handle.flush()
            os.fsync(handle.fileno())
        for path in final_paths:
            os.replace(temp_paths[path], path)
            renamed.append(path)
        os.replace(outcome_temp, marker)
    except BaseException:
        for temp in list(temp_paths.values()) + [outcome_temp]:
            try:
                os.unlink(temp)
            except OSError:
                pass
        for path in reversed(renamed):
            if not existed_before.get(path, False):
                try:
                    os.unlink(path)
                except OSError:
                    pass
        raise


# ---------------------------------------------------------------------------
# Paths for candidate mode


def _resolve_step4_dir(args: argparse.Namespace) -> str:
    if args.step4_dir:
        return os.fspath(args.step4_dir)
    return os.path.join(
        os.path.dirname(os.path.abspath(os.fspath(args.out))), "step4"
    )


def _candidate_store_dir(args: argparse.Namespace, winner: str) -> str:
    if args.candidate_store:
        return os.fspath(args.candidate_store)
    return os.path.join(_HERE, "output", winner, "store")


def _candidate_manifest_path(args: argparse.Namespace, winner: str) -> str:
    if args.candidate_manifest:
        return os.fspath(args.candidate_manifest)
    filename = CANDIDATE_MANIFESTS.get(winner)
    if filename is None:
        raise UsageError(
            f"no default candidate manifest is defined for winner {winner!r}"
        )
    return os.path.join(DEFAULT_MANIFESTS_DIR, filename)


def _load_candidate_manifest(manifest_path: str) -> dict:
    try:
        import onnx_candidate  # local import: W22's module

        return onnx_candidate.load_manifest(manifest_path)
    except ValueError as exc:
        raise DataError(
            f"invalid candidate manifest {manifest_path}: {exc}"
        ) from exc


# ---------------------------------------------------------------------------
# Step-4 selection validation (F5)


def _results_gold_ranks(results: dict, code: str) -> list[Any]:
    questions = results.get("questions")
    if not isinstance(questions, list):
        raise DataError(f"step4 {code} seen-results has no questions list")
    return [
        question.get("gold_rank") if isinstance(question, dict) else None
        for question in questions
    ]


def _load_and_validate_selection(
    args: argparse.Namespace, seen_questions: list[dict]
) -> dict:
    """Load and validate step4/selection.json before any scoring/writing.

    Validates the format, that the winner is a RAN candidate and equals what
    ``selection.select_winner`` returns from the per-candidate hits and ranks
    recorded for the step-4 table, and that the committed a/b/c seen-results
    files and d1/d2 run-log statuses exist and agree with the table's hits
    and gold ranks.  Any mismatch raises ``DataError``.
    """
    step4_dir = _resolve_step4_dir(args)
    selection_path = os.path.join(step4_dir, "selection.json")
    if not os.path.isfile(selection_path):
        raise MissingInputError(
            f"missing step4 selection.json: {selection_path}"
        )
    selection_doc, _raw = _load_committed_json(
        selection_path, "step4 selection.json"
    )
    if selection_doc.get("format") != SELECTION_FORMAT:
        raise DataError(
            f"step4 selection.json format is "
            f"{selection_doc.get('format')!r}, expected {SELECTION_FORMAT!r}"
        )
    table = selection_doc.get("table")
    candidates = selection_doc.get("candidates")
    if not isinstance(table, list):
        raise DataError("step4 selection.json table is not a list")
    if not isinstance(candidates, dict):
        raise DataError("step4 selection.json candidates is not an object")

    rows: dict[str, dict] = {}
    for row in table:
        if not isinstance(row, dict):
            raise DataError("step4 selection.json table row is not an object")
        code = row.get("candidate")
        if code not in selection_module.CANDIDATE_ORDER:
            raise DataError(
                f"step4 selection.json table has unknown candidate {code!r}"
            )
        if code in rows:
            raise DataError(
                f"step4 selection.json table has duplicate candidate {code!r}"
            )
        rows[code] = row
    expected_codes = set(selection_module.CANDIDATE_ORDER)
    if set(rows) != expected_codes:
        raise DataError(
            "step4 selection.json table candidates are "
            f"{sorted(rows)!r}, expected {sorted(expected_codes)!r}"
        )
    if set(candidates) != expected_codes:
        raise DataError(
            "step4 selection.json candidates keys are "
            f"{sorted(candidates)!r}, expected {sorted(expected_codes)!r}"
        )

    for code in selection_module.CANDIDATE_ORDER:
        row = rows[code]
        entry = candidates[code]
        if not isinstance(entry, dict):
            raise DataError(
                f"step4 selection.json candidates.{code} is not an object"
            )
        status = row.get("status")
        if status not in ("RAN", "NOT_RUN"):
            raise DataError(
                f"step4 selection.json {code} status is {status!r}"
            )
        if entry.get("status") != status:
            raise DataError(
                f"step4 selection.json {code} status differs between the "
                "table and candidates"
            )
        if row.get("hits") != entry.get("hits"):
            raise DataError(
                f"step4 selection.json {code} hits differ between the table "
                "and candidates"
            )
        if status == "RAN":
            hits = row.get("hits")
            if isinstance(hits, bool) or not isinstance(hits, int) or hits < 0:
                raise DataError(
                    f"step4 selection.json {code} hits is invalid: {hits!r}"
                )
        elif row.get("hits") is not None:
            raise DataError(
                f"step4 selection.json {code} is NOT_RUN but has hits "
                f"{row.get('hits')!r}"
            )

    # Read the committed a/b/c seen-results files and compare hits and gold
    # ranks with the selection table.
    abc_results: dict[str, dict] = {}
    for code in ("a", "b", "c"):
        results_path = os.path.join(step4_dir, f"{code}.seen-results.json")
        if not os.path.isfile(results_path):
            raise MissingInputError(
                f"missing step4 {code}.seen-results.json: {results_path}"
            )
        results, _raw = _load_committed_json(
            results_path, f"step4 {code}.seen-results.json"
        )
        problems = _results_problems(results, seen_questions, code)
        if problems:
            raise DataError(
                f"step4 {code}.seen-results.json is invalid: "
                + "; ".join(problems)
            )
        abc_results[code] = results

    tally: dict[str, dict] = {}
    for code in selection_module.CANDIDATE_ORDER:
        row = rows[code]
        entry = candidates[code]
        status = row["status"]
        if status == "NOT_RUN":
            tally[code] = {"status": "NOT_RUN"}
            continue
        hits = row["hits"]
        entry_ranks = entry.get("ranks")
        row_ranks = row.get("ranks")
        if (
            entry_ranks is not None
            and row_ranks is not None
            and entry_ranks != row_ranks
        ):
            raise DataError(
                f"step4 selection.json {code} ranks differ between the "
                "table and candidates"
            )
        recorded_ranks = (
            entry_ranks if entry_ranks is not None else row_ranks
        )
        if code in abc_results:
            results = abc_results[code]
            results_hits = _hits_of(results, code)
            results_ranks = _results_gold_ranks(results, code)
            if results_hits != hits:
                raise DataError(
                    f"step4 selection.json {code} hits {hits} differ from "
                    f"step4 {code}.seen-results.json hits {results_hits}"
                )
            if recorded_ranks is not None:
                if recorded_ranks != results_ranks:
                    raise DataError(
                        f"step4 selection.json {code} gold ranks differ from "
                        f"step4 {code}.seen-results.json gold ranks"
                    )
                ranks = recorded_ranks
            else:
                ranks = results_ranks
        else:
            ranks = recorded_ranks
            if ranks is None:
                # Fall back to a candidate seen-results file if one sits next
                # to the step4 directory (or in step4/<code>/).
                candidate_paths = (
                    os.path.join(step4_dir, code, "seen-results.json"),
                    os.path.join(
                        os.path.dirname(os.path.abspath(step4_dir)),
                        code,
                        "seen-results.json",
                    ),
                )
                for candidate_path in candidate_paths:
                    if os.path.isfile(candidate_path):
                        results, _raw = _load_committed_json(
                            candidate_path,
                            f"step4 {code} seen-results",
                        )
                        problems = _results_problems(
                            results, seen_questions, code
                        )
                        if problems:
                            raise DataError(
                                f"step4 {code} seen-results is invalid: "
                                + "; ".join(problems)
                            )
                        results_hits = _hits_of(results, code)
                        if results_hits != hits:
                            raise DataError(
                                f"step4 selection.json {code} hits {hits} "
                                f"differ from step4 {code} seen-results hits "
                                f"{results_hits}"
                            )
                        ranks = _results_gold_ranks(results, code)
                        break
            if ranks is None:
                raise DataError(
                    f"step4 selection.json records no gold ranks for RAN "
                    f"candidate {code}; cannot recompute select_winner"
                )
            if not isinstance(ranks, list):
                raise DataError(
                    f"step4 selection.json {code} ranks is not a list"
                )
            if len(ranks) != len(seen_questions):
                raise DataError(
                    f"step4 selection.json {code} has {len(ranks)} gold "
                    f"ranks for {len(seen_questions)} seen questions"
                )
            count = sum(1 for rank in ranks if rank is not None)
            if count != hits:
                raise DataError(
                    f"step4 selection.json {code} hits {hits} do not match "
                    f"its {count} non-null gold ranks"
                )
        if not isinstance(ranks, list):
            raise DataError(
                f"step4 selection.json {code} ranks is not a list"
            )
        tally[code] = {"status": "RAN", "hits": hits, "ranks": ranks}

    # d1/d2 run-log statuses in step4/run-logs.json must agree with the table.
    run_logs_path = os.path.join(step4_dir, "run-logs.json")
    if not os.path.isfile(run_logs_path):
        raise MissingInputError(
            f"missing step4 run-logs.json: {run_logs_path}"
        )
    run_logs, _raw = _load_committed_json(
        run_logs_path, "step4 run-logs.json"
    )
    for code in ("d1", "d2"):
        log_entry = run_logs.get(code)
        if not isinstance(log_entry, dict):
            raise DataError(
                f"step4 run-logs.json is missing candidate {code}"
            )
        log_status = log_entry.get("status")
        if log_status not in ("RAN", "NOT_RUN"):
            raise DataError(
                f"step4 run-logs.json {code} status is invalid: "
                f"{log_status!r}"
            )
        if log_status != rows[code]["status"]:
            raise DataError(
                f"step4 selection.json {code} status "
                f"{rows[code]['status']!r} differs from step4 run-logs.json "
                f"status {log_status!r}"
            )

    try:
        computed = selection_module.select_winner(tally)
    except selection_module.SelectionError as exc:
        raise DataError(
            f"step4 selection.json tally is invalid: {exc}"
        ) from exc
    winner = selection_doc.get("winner")
    if winner != computed["winner"]:
        raise DataError(
            f"step4 selection.json winner {winner!r} differs from "
            f"select_winner recomputed from its table ({computed['winner']!r})"
        )
    if winner not in selection_module.CANDIDATE_ORDER:
        raise DataError(f"step4 selection.json invalid winner {winner!r}")
    if rows[winner]["status"] != "RAN":
        raise DataError(
            f"step4 selection.json winner {winner!r} status is not RAN"
        )
    if selection_doc.get("rule") != computed["rule"]:
        raise DataError(
            f"step4 selection.json rule {selection_doc.get('rule')!r} "
            f"differs from recomputed rule {computed['rule']!r}"
        )
    computed_rows = {
        row["candidate"]: row for row in computed["table"]
    }
    for code in selection_module.CANDIDATE_ORDER:
        expected_row = computed_rows[code]
        row = rows[code]
        entry = candidates[code]
        for field in ("status", "hits", "mrr", "mrr_fraction"):
            if row.get(field) != expected_row.get(field):
                raise DataError(
                    f"step4 selection.json table {code}.{field} "
                    f"{row.get(field)!r} differs from select_winner "
                    f"{expected_row.get(field)!r}"
                )
            if entry.get(field) != expected_row.get(field):
                raise DataError(
                    f"step4 selection.json candidates.{code}.{field} "
                    f"{entry.get(field)!r} differs from select_winner "
                    f"{expected_row.get(field)!r}"
                )
    return selection_doc


# ---------------------------------------------------------------------------
# Scored run


def _run_scored(args: argparse.Namespace) -> int:
    marker = outcome_path(args.out)
    _guard_once(args.out, marker)

    # The fresh set sha256 is verified (inside load_fresh_set) BEFORE any
    # scoring and before anything is written; a mismatch aborts here with no
    # output directory or marker created.
    fresh_test_set = _load_fresh_set(args.lab_dir)
    fresh_questions = _questions(fresh_test_set, "fresh set")

    # Read-only inputs and validation before the marker: seen set, step-4
    # selection and its evidence files, stores, model directories and the
    # candidate manifest.  A bad argument or bad input must never burn the
    # one-shot marker.
    seen_test_set = _load_seen_set(args.lab_dir)
    seen_questions = _questions(seen_test_set, "seen set")
    selection_doc = _load_and_validate_selection(args, seen_questions)
    winner = selection_doc["winner"]
    if winner in ("d1", "d2") and args.candidate_model_dir is None:
        raise UsageError(
            f"--candidate-model-dir is required because the winner is {winner}"
        )

    if not os.path.isdir(args.baseline_model_dir):
        raise MissingInputError(
            f"baseline model directory not found: {args.baseline_model_dir}"
        )
    if not os.path.isfile(args.baseline_manifest):
        raise MissingInputError(
            f"baseline model manifest not found: {args.baseline_manifest}"
        )
    try:
        import embedder as embedder_module  # local import; standard library

        embedder_module.load_manifest(args.baseline_manifest)
    except ModelUnavailableError as exc:
        raise DataError(f"invalid baseline model manifest: {exc}") from exc

    manifest, records = _load_store(args.store)
    baseline_corpus = _store_corpus_hashes(records)

    candidate_data = None
    if winner in ("d1", "d2"):
        if not os.path.isdir(args.candidate_model_dir):
            raise MissingInputError(
                f"candidate model directory not found: "
                f"{args.candidate_model_dir}"
            )
        candidate_manifest_path = _candidate_manifest_path(args, winner)
        if not os.path.isfile(candidate_manifest_path):
            raise MissingInputError(
                f"candidate manifest not found: {candidate_manifest_path}"
            )
        _load_candidate_manifest(candidate_manifest_path)
        candidate_store = _candidate_store_dir(args, winner)
        candidate_store_manifest, candidate_records = _load_store(
            candidate_store
        )
        candidate_corpus = _store_corpus_hashes(candidate_records)
        candidate_data = (
            candidate_manifest_path,
            candidate_store_manifest,
            candidate_records,
            candidate_corpus,
        )

    # FIRST write of the run: the guard marker "started".
    _write_marker(args.out)

    baseline_embedder = _make_baseline_embedder(
        args.baseline_model_dir, args.baseline_manifest
    )
    a_items, a_map = _embed_questions(
        baseline_embedder, fresh_questions, "embed"
    )
    a_retriever = Retriever(records, _MapEmbedder(a_map))
    a_results = heldout.evaluate_set(
        fresh_test_set,
        a_retriever,
        baseline_corpus,
        k=K,
        display_k=DISPLAY_K,
        meta=_fresh_meta("a", "baseline", fresh_test_set, manifest),
    )
    results_by_code: dict[str, dict] = {"a": a_results}
    vectors_by_code: dict[str, list[tuple[str, str, list[float]]]] = {
        "a": a_items
    }

    if winner != "a":
        if winner in ("b", "c"):
            lexical = _bm25_class()(records)
            if winner == "b":
                winner_retriever = lexical
                method = "bm25"
            else:
                dense = Retriever(records, _MapEmbedder(a_map))
                winner_retriever = _rrf_class()(dense, lexical)
                method = "rrf"
                # c uses the same baseline embedder; reuse the vectors
                # embedded once above and write them under c as well.
                vectors_by_code["c"] = a_items
            winner_results = heldout.evaluate_set(
                fresh_test_set,
                winner_retriever,
                baseline_corpus,
                k=K,
                display_k=DISPLAY_K,
                meta=_fresh_meta(winner, method, fresh_test_set, manifest),
            )
        else:
            (
                candidate_manifest_path,
                candidate_store_manifest,
                candidate_records,
                candidate_corpus,
            ) = candidate_data
            candidate_embedder = _load_candidate(
                candidate_manifest_path, args.candidate_model_dir
            )
            winner_items, winner_map = _embed_questions(
                candidate_embedder, fresh_questions, "embed_query"
            )
            winner_retriever = Retriever(
                candidate_records, _MapEmbedder(winner_map)
            )
            winner_results = heldout.evaluate_set(
                fresh_test_set,
                winner_retriever,
                candidate_corpus,
                k=K,
                display_k=DISPLAY_K,
                meta=_fresh_meta(
                    winner,
                    "candidate",
                    fresh_test_set,
                    candidate_store_manifest,
                ),
            )
            vectors_by_code[winner] = winner_items
        results_by_code[winner] = winner_results

    for code, results in results_by_code.items():
        problems = _results_problems(results, fresh_questions, code)
        if problems:
            raise DataError("; ".join(problems))

    outcome = build_outcome(
        winner, results_by_code, fresh_test_set, seen_test_set
    )
    tally_text = render_tally_step5(
        winner, results_by_code, outcome, fresh_test_set
    )
    report_text = build_report_step5(
        winner, results_by_code, outcome, fresh_test_set
    )

    contents: dict[str, bytes] = {}
    for code, items in vectors_by_code.items():
        contents[fresh_vectors_path(args.out, code)] = _render_query_vectors(
            items
        ).encode("utf-8")
    for code, results in results_by_code.items():
        contents[fresh_results_path(args.out, code)] = harness.dump_results(
            results
        ).encode("utf-8")
    contents[tally_path(args.out)] = tally_text.encode("utf-8")
    contents[report_path(args.out)] = report_text.encode("utf-8")

    _write_step5_artifacts(args.out, contents, _dumps(outcome).encode("utf-8"))
    sys.stdout.write(tally_text)
    return 0 if outcome["verdict"] == "PASS" else 1


# ---------------------------------------------------------------------------
# Offline check mode


def _compare_results_files(
    code: str,
    committed: dict,
    fresh: dict,
) -> list[str]:
    problems: list[str] = []
    try:
        compare = heldout.compare_set_results(
            committed, fresh, score_tol=1e-6
        )
    except Exception as exc:  # noqa: BLE001
        compare = [f"cannot compare results: {exc}"]
    for problem in compare:
        problems.append(f"committed {code}.fresh-results.json: {problem}")
    try:
        if harness.dump_results(committed) != harness.dump_results(fresh):
            problems.append(
                f"committed {code}.fresh-results.json differs from the "
                "freshly recomputed results"
            )
    except Exception:
        problems.append(
            f"committed {code}.fresh-results.json cannot be dumped for "
            "comparison"
        )
    return problems


def _run_check_offline(args: argparse.Namespace) -> int:
    # Same fresh-set verification as the scored run (through load_fresh_set).
    fresh_test_set = _load_fresh_set(args.lab_dir)
    fresh_questions = _questions(fresh_test_set, "fresh set")
    seen_test_set = _load_seen_set(args.lab_dir)
    seen_questions = _questions(seen_test_set, "seen set")
    # Same selection validation as the scored run (F5).
    selection_doc = _load_and_validate_selection(args, seen_questions)
    winner = selection_doc["winner"]

    marker = outcome_path(args.out)
    tally_file = tally_path(args.out)
    report_file = report_path(args.out)
    required = [
        (marker, "step5.outcome.json"),
        (tally_file, "step5.tally.txt"),
        (report_file, "step5.report.md"),
        (fresh_results_path(args.out, "a"), "a.fresh-results.json"),
    ]
    codes = ["a"] + ([winner] if winner != "a" else [])
    for code in codes:
        if code != "a":
            required.append(
                (fresh_results_path(args.out, code), f"{code}.fresh-results.json")
            )
    required.append(
        (fresh_vectors_path(args.out, "a"), "a.fresh-query-vectors.jsonl")
    )
    if winner in ("c", "d1", "d2"):
        required.append(
            (
                fresh_vectors_path(args.out, winner),
                f"{winner}.fresh-query-vectors.jsonl",
            )
        )
    for path, label in required:
        if not os.path.isfile(path):
            raise MissingInputError(f"missing committed {label}: {path}")

    committed_outcome, _raw = _load_committed_json(
        marker, "step5.outcome.json"
    )
    committed_results: dict[str, dict] = {}
    for code in codes:
        results, _raw = _load_committed_json(
            fresh_results_path(args.out, code),
            f"{code}.fresh-results.json",
        )
        committed_results[code] = results
    committed_tally_text = _read_committed_text(
        tally_file, "step5 tally file"
    )
    committed_report_text = _read_committed_text(
        report_file, "step5 report file"
    )

    differences: list[str] = []
    for code in codes:
        for problem in _results_problems(
            committed_results[code], fresh_questions, code
        ):
            differences.append(f"committed {problem}")

    # Committed fresh query vectors.
    vector_maps: dict[str, dict[str, list[float]] | None] = {}
    vector_map_ok: dict[str, bool] = {}
    for code in ("a", "b", "c", "d1", "d2"):
        has_vectors = code == "a" or (
            code == winner and winner in ("c", "d1", "d2")
        )
        if not has_vectors:
            vector_maps[code] = None
            vector_map_ok[code] = True
            continue
        path = fresh_vectors_path(args.out, code)
        try:
            recorded = load_query_vectors(path)
        except RetrieverError as exc:
            differences.append(
                f"committed {code}.fresh-query-vectors.jsonl is not "
                f"readable: {exc}"
            )
            vector_maps[code] = None
            vector_map_ok[code] = False
            continue
        problems = _vector_map_problems(
            recorded,
            fresh_questions,
            f"committed {code}.fresh-query-vectors.jsonl",
        )
        for problem in problems:
            differences.append(problem)
        vector_maps[code] = recorded
        vector_map_ok[code] = not problems

    manifest, records = _load_store(args.store)
    baseline_corpus = _store_corpus_hashes(records)
    candidate_manifest = None
    candidate_records = None
    candidate_corpus = None
    if winner in ("d1", "d2"):
        candidate_store = _candidate_store_dir(args, winner)
        candidate_manifest, candidate_records = _load_store(candidate_store)
        candidate_corpus = _store_corpus_hashes(candidate_records)

    fresh_results: dict[str, dict] = {}
    if vector_map_ok["a"] and vector_maps["a"] is not None:
        try:
            dense_a = Retriever(records, _MapEmbedder(vector_maps["a"]))
            fresh_results["a"] = heldout.evaluate_set(
                fresh_test_set,
                dense_a,
                baseline_corpus,
                k=K,
                display_k=DISPLAY_K,
                meta=_fresh_meta("a", "baseline", fresh_test_set, manifest),
            )
        except Exception as exc:  # noqa: BLE001
            differences.append(f"cannot recompute a fresh results: {exc}")
    else:
        differences.append("cannot recompute a fresh results from committed artifacts")

    if winner != "a":
        if winner == "b":
            try:
                lexical = _bm25_class()(records)
                fresh_results["b"] = heldout.evaluate_set(
                    fresh_test_set,
                    lexical,
                    baseline_corpus,
                    k=K,
                    display_k=DISPLAY_K,
                    meta=_fresh_meta("b", "bm25", fresh_test_set, manifest),
                )
            except Exception as exc:  # noqa: BLE001
                differences.append(f"cannot recompute b fresh results: {exc}")
        elif winner == "c":
            if vector_map_ok["c"] and vector_maps["c"] is not None:
                try:
                    dense_c = Retriever(
                        records, _MapEmbedder(vector_maps["c"])
                    )
                    lexical = _bm25_class()(records)
                    rrf = _rrf_class()(dense_c, lexical)
                    fresh_results["c"] = heldout.evaluate_set(
                        fresh_test_set,
                        rrf,
                        baseline_corpus,
                        k=K,
                        display_k=DISPLAY_K,
                        meta=_fresh_meta(
                            "c", "rrf", fresh_test_set, manifest
                        ),
                    )
                except Exception as exc:  # noqa: BLE001
                    differences.append(
                        f"cannot recompute c fresh results: {exc}"
                    )
            else:
                differences.append(
                    "cannot recompute c fresh results from committed artifacts"
                )
        else:
            if vector_map_ok[winner] and vector_maps[winner] is not None:
                try:
                    dense_w = Retriever(
                        candidate_records,
                        _MapEmbedder(vector_maps[winner]),
                    )
                    fresh_results[winner] = heldout.evaluate_set(
                        fresh_test_set,
                        dense_w,
                        candidate_corpus,
                        k=K,
                        display_k=DISPLAY_K,
                        meta=_fresh_meta(
                            winner,
                            "candidate",
                            fresh_test_set,
                            candidate_manifest,
                        ),
                    )
                except Exception as exc:  # noqa: BLE001
                    differences.append(
                        f"cannot recompute {winner} fresh results: {exc}"
                    )
            else:
                differences.append(
                    f"cannot recompute {winner} fresh results from committed "
                    "artifacts"
                )

    if "a" in fresh_results and winner in fresh_results:
        for code in codes:
            differences.extend(
                _compare_results_files(
                    code,
                    committed_results[code],
                    fresh_results[code],
                )
            )
        try:
            fresh_outcome = build_outcome(
                winner, fresh_results, fresh_test_set, seen_test_set
            )
        except Exception as exc:  # noqa: BLE001
            differences.append(f"cannot recompute outcome: {exc}")
        else:
            if _dumps(committed_outcome) != _dumps(fresh_outcome):
                differences.append(
                    "committed step5.outcome.json differs from the freshly "
                    "recomputed outcome"
                )
            try:
                fresh_tally_text = render_tally_step5(
                    winner, fresh_results, fresh_outcome, fresh_test_set
                )
                fresh_report_text = build_report_step5(
                    winner, fresh_results, fresh_outcome, fresh_test_set
                )
            except Exception as exc:  # noqa: BLE001
                differences.append(f"cannot render tally/report: {exc}")
            else:
                if committed_tally_text != fresh_tally_text:
                    differences.append(
                        "committed step5.tally.txt differs from the tally "
                        "rendered from the recomputed results"
                    )
                if committed_report_text != fresh_report_text:
                    differences.append(
                        "committed step5.report.md differs from the report "
                        "built from the recomputed results"
                    )
    else:
        differences.append(
            "cannot recompute outcome, tally and report from committed "
            "artifacts"
        )

    if differences:
        for problem in differences:
            print(_sanitize_line(problem))
        return 1
    print("OK: committed WP-4c step-5 artifacts are consistent")
    return 0


# ---------------------------------------------------------------------------
# CLI


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_step5.py",
        description=(
            "WP-4c step-5 single fresh-set scoring run (once), or "
            "--offline --check recomputation without a model."
        ),
    )
    parser.add_argument(
        "--out",
        "--out-dir",
        "--outdir",
        "--output-dir",
        dest="out",
        default=DEFAULT_OUT_DIR,
        help="output directory for the step-5 artifacts",
    )
    parser.add_argument(
        "--baseline-model-dir",
        dest="baseline_model_dir",
        default=None,
        help="baseline jina model directory for the scored run",
    )
    parser.add_argument(
        "--baseline-manifest",
        dest="baseline_manifest",
        default=DEFAULT_BASELINE_MANIFEST,
        help="baseline model manifest (default embedder/model-manifest.json)",
    )
    parser.add_argument(
        "--candidate-model-dir",
        dest="candidate_model_dir",
        default=None,
        help="candidate model directory (required only when the winner is d1 or d2)",
    )
    parser.add_argument(
        "--candidate-manifest",
        dest="candidate_manifest",
        default=None,
        help=(
            "candidate manifest path (default candidates/manifests/"
            "d1-nomic-embed-text-v1.5.json for d1, candidates/manifests/"
            "d2-bge-m3.json for d2)"
        ),
    )
    parser.add_argument(
        "--candidate-store",
        dest="candidate_store",
        default=None,
        help="candidate store directory (default candidates/output/<winner>/store)",
    )
    parser.add_argument(
        "--step4-dir",
        dest="step4_dir",
        default=None,
        help="directory holding step4/selection.json (default sibling step4)",
    )
    parser.add_argument(
        "--store",
        "--store-dir",
        dest="store",
        default=DEFAULT_STORE,
        help="committed baseline store directory (read-only)",
    )
    parser.add_argument(
        "--lab-dir",
        dest="lab_dir",
        default=_LAB_DIR,
        help="lab root directory (passed to load_seen_set/load_fresh_set)",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="model-free check mode (only with --check)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="compare without writing (only with --offline)",
    )
    return parser


def _validate_args(args: argparse.Namespace) -> str | None:
    if args.offline and args.check:
        if args.baseline_model_dir is not None:
            return "--baseline-model-dir cannot be used with --offline --check"
        if args.candidate_model_dir is not None:
            return "--candidate-model-dir cannot be used with --offline --check"
        return None
    if args.offline:
        return "--offline requires --check (the only model-free mode of step 5)"
    if args.check:
        return "--check requires --offline"
    if args.baseline_model_dir is None:
        return "--baseline-model-dir DIR is required for the scored run"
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
        if args.offline and args.check:
            return _run_check_offline(args)
        return _run_scored(args)
    except DriverError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    except ModelUnavailableError as exc:
        print(f"model unavailable: {exc}", file=sys.stderr)
        return 3
    except TokenLimitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except (StoreError, RetrieverError, harness.HarnessError) as exc:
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
