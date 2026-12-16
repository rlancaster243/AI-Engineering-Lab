#!/usr/bin/env python3
"""WP-4c step 4: score the five candidates on the 46-question seen set.

Implements the step-4 driver of ``docs/engineering/
lab01-wp4c-steps45-contract.md`` (I7) and pre-registration sections 3 and 4.

Modes (exactly one of them):
  --baseline-model-dir DIR --out DIR
        The scored run, once.  Loads the committed baseline store and the
        baseline jina model (LocalOnnxEmbedder, hashes verified), embeds the
        46 seen-set questions once verbatim, checks the vectors against the
        recorded PR #4 (Q01-Q16) and WP-4b (H01-H30) query vectors, writes
        step4/a.seen-query-vectors.jsonl, scores a (Retriever), b
        (Bm25Retriever) and c (RrfRetriever) with eval/heldout.evaluate_set,
        reads d1 and d2 from their output directories, and writes the step-4
        artifacts.  Refuses with exit 5 when any step-4 output artifact
        already exists in the output directory.
  --offline --check --out DIR
        Writes nothing: recomputes everything from the committed step-4
        artifacts (the committed a query vectors and the store, no model),
        recomputes the selection, tally, report and baseline cross-check,
        and checks them against the committed files.  Exit 0 only when
        identical.

Exit codes (as retriever/run_window_measurement.py): 0 ok / check identical,
1 FAIL verdict or check differences, 2 usage, 3 data errors (including a
vector cosine mismatch or model/runtime error), 4 missing inputs or committed
artifacts, 5 refusal.

Test seams (module-level hooks; ``None`` selects the real implementation,
imported lazily so that this module imports without W21/W22's modules):
  SEEN_SET_LOADER(lab_dir) -> seen-set dict       (default seen_set.load_seen_set)
  STORE_CORPUS_HASHES(records) -> list[str]       (default seen_set.store_corpus_hashes)
  BM25_RETRIEVER_CLASS                            (default lexical.Bm25Retriever)
  RRF_RETRIEVER_CLASS                             (default fusion.RrfRetriever)
  BASELINE_EMBEDDER_FACTORY(model_dir, manifest_path) -> embedder
                                                  (default LocalOnnxEmbedder)

Standard library only.  The ONNX runtime is imported lazily by the embedder
and is needed only in the scored-run mode.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import resource
import sys
import time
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
import vector_check  # noqa: E402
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

STEM = "step4"
SELECTION_FORMAT = "lab01-wp4c-selection/1"
RESULTS_FORMAT = heldout.RESULTS_FORMAT
K = harness.K
DISPLAY_K = harness.DISPLAY_K
SEEN_N = 46
SEEN_TEST_SET_ID = "lab01-seen46-wp4c"
# Committed baseline counts from the pre-registration section 3 / PR #4 and
# PR #5 (OBSERVED): 9 of 16 on Q01-Q16 and 16 of 30 on H01-H30.
PR4_HITS = 9
PR4_OF = 16
PR5_HITS = 16
PR5_OF = 30

DEFAULT_OUT_DIR = os.path.join(_HERE, "output", "step4")
DEFAULT_STORE = os.path.join(
    _LAB_DIR, "store", "output", "pg43-chapters-1-5.store"
)
DEFAULT_BASELINE_MANIFEST = os.path.join(
    _LAB_DIR, "embedder", "model-manifest.json"
)
DEFAULT_PR4_VECTORS = os.path.join(
    _LAB_DIR, "retriever", "output", "pg43-chapters-1-5.query-vectors.jsonl"
)
DEFAULT_WP4B_VECTORS = os.path.join(
    _LAB_DIR,
    "retriever",
    "output",
    "wp4b",
    "wp4b.heldout-query-vectors.jsonl",
)
DEFAULT_D1_DIR = os.path.join(_HERE, "output", "d1")
DEFAULT_D2_DIR = os.path.join(_HERE, "output", "d2")

# Test seams; see the module docstring.
SEEN_SET_LOADER = None
STORE_CORPUS_HASHES = None
BM25_RETRIEVER_CLASS = None
RRF_RETRIEVER_CLASS = None
BASELINE_EMBEDDER_FACTORY = None


# ---------------------------------------------------------------------------
# Errors


class DriverError(Exception):
    """A driver error carrying its process exit code."""

    code = 3


class UsageError(DriverError):
    """Bad command-line arguments (exit 2)."""

    code = 2


class DataError(DriverError):
    """Invalid data, vector check or model/runtime error (exit 3)."""

    code = 3


class MissingInputError(DriverError):
    """A required input or committed artifact is missing (exit 4)."""

    code = 4


class ArtifactError(DriverError):
    """A committed artifact exists but cannot be read or parsed (exit 4)."""

    code = 4


class RefusalError(DriverError):
    """The scored run is committed already (exit 5)."""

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


# ---------------------------------------------------------------------------
# Small helpers


def artifact_paths(out_dir: str) -> dict[str, str]:
    """Return the step-4 artifact paths in ``out_dir``."""
    base = os.fspath(out_dir)
    return {
        "a_vectors": os.path.join(base, "a.seen-query-vectors.jsonl"),
        "a_results": os.path.join(base, "a.seen-results.json"),
        "b_results": os.path.join(base, "b.seen-results.json"),
        "c_results": os.path.join(base, "c.seen-results.json"),
        "run_logs": os.path.join(base, "run-logs.json"),
        "tally": os.path.join(base, f"{STEM}.tally.txt"),
        "report": os.path.join(base, f"{STEM}.report.md"),
        "selection": os.path.join(base, "selection.json"),
    }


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
        if not isinstance(question.get("gold_passage"), dict):
            raise DataError(f"{label} question {qid} has no gold_passage object")
        checked.append(question)
    if not checked:
        raise DataError(f"{label} has no questions")
    return checked


def _load_recorded_vectors(path: str, label: str) -> dict[str, list[float]]:
    if not os.path.isfile(path):
        raise MissingInputError(f"missing {label}: {path}")
    try:
        return load_query_vectors(path)
    except RetrieverError as exc:
        raise DataError(f"{label} error: {exc}") from exc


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


class _RecordingSession:
    """Proxy around an ONNX session that records the real feed batch size.

    ``LocalOnnxEmbedder.embed`` calls ``session.run(output_names, feeds)``
    with ``feeds["input_ids"]`` of shape ``[1, n]``.  The graph's declared
    input shapes may use symbolic strings or ``None``, so the batch size is
    read back from the actual feed tensor on every real call.
    """

    def __init__(self, session: Any) -> None:
        self._wrapped_session = session
        self.batch_sizes: list[int] = []

    def run(self, output_names: Any, feeds: Any) -> Any:
        if not isinstance(feeds, dict) or "input_ids" not in feeds:
            raise DataError(
                "baseline session.run call has no input_ids feed tensor"
            )
        input_ids = feeds["input_ids"]
        shape = getattr(input_ids, "shape", None)
        if not isinstance(shape, (list, tuple)) or not shape:
            raise DataError(
                f"cannot read the input_ids feed shape: {shape!r}"
            )
        batch = shape[0]
        if isinstance(batch, bool) or not isinstance(batch, int):
            raise DataError(
                f"batch size read back from the input_ids feed is not an "
                f"int: {batch!r}"
            )
        self.batch_sizes.append(batch)
        return self._wrapped_session.run(output_names, feeds)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._wrapped_session, name)


def _prepare_baseline_runtime_readback(embedder_obj: Any) -> None:
    """Wrap a baseline LocalOnnxEmbedder session before its first embed call.

    Embedders with a ``runtime_info()`` method (the documented seam for
    fakes and candidates) need no wrapping.  The baseline LocalOnnxEmbedder
    has no ``runtime_info()``, so its session is replaced by a narrow
    recording proxy; the batch size is taken from the first real
    ``session.run`` call by ``_runtime_from_embedder`` afterwards.
    """
    if callable(getattr(embedder_obj, "runtime_info", None)):
        return
    session = getattr(embedder_obj, "_session", None)
    if session is None:
        raise DataError(
            "the baseline embedder exposes neither runtime_info() nor a "
            "session for runtime read-back"
        )
    if isinstance(session, _RecordingSession):
        return
    try:
        embedder_obj._session = _RecordingSession(session)
    except Exception as exc:  # noqa: BLE001 - model/runtime error
        raise DataError(
            f"cannot wrap the baseline session for batch-size read-back: {exc}"
        ) from exc


def _runtime_from_embedder(embedder_obj: Any) -> dict:
    """Read batch size and thread counts back from the embedder's session.

    A candidate-style ``runtime_info()`` method is used when present (the
    documented seam for fakes); otherwise the wrapped baseline
    LocalOnnxEmbedder session supplies the batch size observed in its real
    ``input_ids`` feeds and its thread counts from
    ``session.get_session_options()``.
    """
    method = getattr(embedder_obj, "runtime_info", None)
    if callable(method):
        info = method()
        if not isinstance(info, dict):
            raise DataError("runtime_info() did not return an object")
        batch = info.get("batch_size")
        intra = info.get("intra_op_num_threads")
        inter = info.get("inter_op_num_threads")
    else:
        session = getattr(embedder_obj, "_session", None)
        if session is None:
            raise DataError(
                "the baseline embedder exposes neither runtime_info() nor a "
                "session for runtime read-back"
            )
        if not isinstance(session, _RecordingSession):
            raise DataError(
                "the baseline session was not wrapped for runtime read-back "
                "before embedding"
            )
        try:
            options = session.get_session_options()
        except Exception as exc:  # noqa: BLE001 - model/runtime error
            raise DataError(
                f"cannot read baseline session runtime info: {exc}"
            ) from exc
        if not session.batch_sizes:
            raise DataError(
                "no real baseline session.run call was observed; cannot read "
                "the batch size back from the input_ids feed"
            )
        bad = sorted({size for size in session.batch_sizes if size != 1})
        if bad:
            raise DataError(
                "baseline input_ids feed batch size must be 1; observed "
                f"{bad!r}"
            )
        batch = session.batch_sizes[0]
        try:
            intra = getattr(options, "intra_op_num_threads")
            inter = getattr(options, "inter_op_num_threads")
        except AttributeError as exc:
            raise DataError(
                f"cannot read thread counts from session options: {exc}"
            ) from exc
    if isinstance(batch, bool) or not isinstance(batch, int):
        raise DataError(
            f"batch size read back from the session is not an int: {batch!r}"
        )
    for label, value in (
        ("intra_op_num_threads", intra),
        ("inter_op_num_threads", inter),
    ):
        if isinstance(value, bool) or not isinstance(value, int):
            raise DataError(
                f"{label} read back from the session is not an int: {value!r}"
            )
    return {
        "batch_size": batch,
        "intra_op_num_threads": intra,
        "inter_op_num_threads": inter,
    }


def _meta_for(code: str, method: str, test_set: dict, manifest: dict) -> dict:
    return {
        "candidate": code,
        "method": method,
        "test_set_id": test_set.get("test_set_id"),
        "k": K,
        "display_k": DISPLAY_K,
        "store_records_sha256": manifest.get("records_sha256"),
    }


def _seen_vector_map_problems(
    recorded_map: dict[str, list[float]],
    questions: list[dict],
) -> list[str]:
    problems: list[str] = []
    expected = {q["question"] for q in questions}
    if len(recorded_map) != len(expected):
        problems.append(
            f"query-vector file has {len(recorded_map)} vectors for "
            f"{len(expected)} questions"
        )
    for question in questions:
        if question["question"] not in recorded_map:
            problems.append(
                f"missing query vector for {question['id']}"
            )
    for text in sorted(set(recorded_map) - expected):
        problems.append(
            f"unexpected question text in query-vector file: {text!r}"
        )
    return problems


def _check_recorded_vectors(
    items: list[tuple[str, str, list[float]]],
    pr4_map: dict[str, list[float]],
    wp4b_map: dict[str, list[float]],
) -> list[str]:
    """Check model query vectors against recorded PR #4 and WP-4b vectors."""
    problems: list[str] = []
    for qid, text, vector in items:
        if qid.startswith("Q"):
            recorded = pr4_map.get(text)
            label = "PR #4 vector"
        elif qid.startswith("H"):
            recorded = wp4b_map.get(text)
            label = "WP-4b vector"
        else:
            problems.append(f"{qid}: no recorded vector family for this id")
            continue
        if recorded is None:
            problems.append(f"{qid}: missing recorded {label}")
            continue
        try:
            cosine = vector_check.cosine(vector, recorded)
        except ValueError as exc:
            problems.append(f"{qid}: cannot compare with {label}: {exc}")
            continue
        if cosine < vector_check.COSINE_MIN:
            problems.append(
                f"{qid}: cosine {cosine:.9g} with {label} is below "
                f"{vector_check.COSINE_MIN:.9g}"
            )
    return problems


def _results_problems(results: Any, questions: list[dict], code: str) -> list[str]:
    """Consistency and question-order problems for a seen-set results dict."""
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
            f"{code}: question ids/order differ from the seen set: "
            f"{got_ids!r} != {expected_ids!r}"
        )
    return problems


def _ranks_from_results(results: dict) -> list[Any]:
    questions = results.get("questions")
    if not isinstance(questions, list):
        raise DataError("results has no questions list")
    return [
        question.get("gold_rank") if isinstance(question, dict) else None
        for question in questions
    ]


# ---------------------------------------------------------------------------
# d1 / d2 directories


def _read_candidate_dir(
    dir_path: str,
    code: str,
    seen_questions: list[dict],
) -> dict:
    """Read a d1/d2 output directory into tally, meta, run-log and results."""
    if not os.path.isdir(dir_path):
        missing = {"status": "NOT_RUN", "reason": "not run"}
        return {
            "tally": {"status": "NOT_RUN"},
            "meta": {"reason": "not run"},
            "run_log": missing,
            "results": None,
        }
    run_log_path = os.path.join(dir_path, "run-log.json")
    if not os.path.isfile(run_log_path):
        raise MissingInputError(
            f"missing {code} run-log.json: {run_log_path}"
        )
    run_log, _raw = _load_committed_json(run_log_path, f"{code} run-log")
    status = run_log.get("status")
    if status == "NOT_RUN":
        reason = run_log.get("reason")
        if not isinstance(reason, str) or reason == "":
            reason = "NOT_RUN"
        meta: dict = {"reason": reason}
        if isinstance(run_log.get("code"), str):
            meta["code"] = run_log["code"]
        return {
            "tally": {"status": "NOT_RUN"},
            "meta": meta,
            "run_log": dict(run_log),
            "results": None,
        }
    if status != "RAN":
        raise DataError(
            f"{code} run-log.json status must be 'RAN' or 'NOT_RUN', got "
            f"{status!r}"
        )
    results_path = os.path.join(dir_path, "seen-results.json")
    if not os.path.isfile(results_path):
        raise MissingInputError(
            f"missing {code} seen-results.json: {results_path}"
        )
    results, _raw = _load_committed_json(
        results_path, f"{code} seen-results"
    )
    problems = _results_problems(results, seen_questions, code)
    k = results.get("k")
    if isinstance(k, bool) or not isinstance(k, int) or k != K:
        problems.append(f"{code}: k is {k!r}, expected {K}")
    display_k = results.get("display_k")
    if (
        isinstance(display_k, bool)
        or not isinstance(display_k, int)
        or display_k != DISPLAY_K
    ):
        problems.append(
            f"{code}: display_k is {display_k!r}, expected {DISPLAY_K}"
        )
    if results.get("test_set_id") != SEEN_TEST_SET_ID:
        problems.append(
            f"{code}: test_set_id is {results.get('test_set_id')!r}, "
            f"expected {SEEN_TEST_SET_ID!r}"
        )
    meta = results.get("meta")
    if isinstance(meta, dict) and "test_set_id" in meta:
        if meta.get("test_set_id") != SEEN_TEST_SET_ID:
            problems.append(
                f"{code}: meta.test_set_id is "
                f"{meta.get('test_set_id')!r}, expected {SEEN_TEST_SET_ID!r}"
            )
    if problems:
        raise DataError(
            f"{code} seen-results.json is invalid: " + "; ".join(problems)
        )
    hits = results["tally"]["hits"]
    ranks = _ranks_from_results(results)
    return {
        "tally": {"status": "RAN", "hits": hits, "ranks": ranks},
        "meta": {"reason": None},
        "run_log": dict(run_log),
        "results": results,
    }


# ---------------------------------------------------------------------------
# Selection payload, tally and report (deterministic functions)


def _selection_payload(
    tally_input: dict[str, dict],
    candidate_meta: dict[str, dict],
) -> dict:
    selected = selection_module.select_winner(tally_input)
    rows_by_code = {row["candidate"]: row for row in selected["table"]}
    candidates: dict[str, dict] = {}
    for code in selection_module.CANDIDATE_ORDER:
        if code not in rows_by_code:
            continue
        row = rows_by_code[code]
        meta = candidate_meta.get(code, {})
        entry = {
            "status": row["status"],
            "hits": row["hits"],
            "mrr": row["mrr"],
            "mrr_fraction": row["mrr_fraction"],
            "reason": meta.get("reason"),
        }
        if meta.get("code") is not None:
            entry["code"] = meta.get("code")
        if row["status"] == "RAN":
            ranks = tally_input.get(code, {}).get("ranks")
            if isinstance(ranks, list):
                entry["ranks"] = list(ranks)
        candidates[code] = entry
    return {
        "format": SELECTION_FORMAT,
        "winner": selected["winner"],
        "rule": selected["rule"],
        "table": selected["table"],
        "candidates": candidates,
    }


def _baseline_cross_check(a_results: dict) -> dict:
    """Cross-check candidate a against the committed PR #4 and PR #5 baseline."""
    questions = a_results.get("questions")
    if not isinstance(questions, list):
        questions = []
    q_hits = q_n = h_hits = h_n = 0
    for question in questions:
        if not isinstance(question, dict):
            continue
        qid = question.get("id")
        hit = question.get("hit") is True
        if isinstance(qid, str) and qid.startswith("Q"):
            q_n += 1
            if hit:
                q_hits += 1
        elif isinstance(qid, str) and qid.startswith("H"):
            h_n += 1
            if hit:
                h_hits += 1
    passed = (
        q_hits == PR4_HITS
        and q_n == PR4_OF
        and h_hits == PR5_HITS
        and h_n == PR5_OF
    )
    line = (
        f"BASELINE CROSS-CHECK: {'PASS' if passed else 'FAIL'} "
        f"(a on Q01-Q16: {q_hits}/{q_n}, committed PR #4 baseline {PR4_HITS}/"
        f"{PR4_OF}; a on H01-H30: {h_hits}/{h_n}, committed PR #5 baseline "
        f"{PR5_HITS}/{PR5_OF})"
    )
    return {
        "pass": passed,
        "q_hits": q_hits,
        "q_n": q_n,
        "h_hits": h_hits,
        "h_n": h_n,
        "line": line,
    }


def render_tally(
    results_map: dict[str, dict],
    selection_payload: dict,
    cross_check: dict,
) -> str:
    """Render the deterministic step-4 tally text (newline-terminated)."""
    lines: list[str] = [
        "WP-4c step 4 seen-set selection tally",
        f"test set: the 46 seen questions (Q01-Q16 and H01-H30), k={K}, display_k={DISPLAY_K}",
        f"winner: {selection_payload.get('winner')} (rule: {selection_payload.get('rule')})",
        str(cross_check.get("line", "")),
        "",
        "Candidate table:",
    ]
    table = selection_payload.get("table")
    if not isinstance(table, list):
        table = []
    for row in table:
        if not isinstance(row, dict):
            continue
        hits = row.get("hits")
        hits_text = "-" if hits is None else str(hits)
        mrr = row.get("mrr")
        mrr_text = "-" if mrr is None else str(mrr)
        fraction = row.get("mrr_fraction")
        fraction_text = "-" if fraction is None else str(fraction)
        lines.append(
            f"{row.get('candidate')}: status={row.get('status')} "
            f"hits={hits_text}/{SEEN_N} MRR@4={mrr_text} "
            f"(exact {fraction_text})"
        )
    for code in ("a", "b", "c"):
        results = results_map.get(code)
        if not isinstance(results, dict):
            continue
        lines.append("")
        lines.append(f"== {code} seen-results ==")
        lines.append(
            heldout.render_set_tally(
                results, f"{code} (46 seen questions)"
            ).rstrip("\n")
        )
    return "\n".join(lines) + "\n"


def build_report(
    results_map: dict[str, dict],
    selection_payload: dict,
    cross_check: dict,
) -> str:
    """Render the deterministic step-4 Markdown report (newline-terminated)."""
    winner = selection_payload.get("winner")
    rule = selection_payload.get("rule")
    lines: list[str] = [
        "WP-4c step 4 selection report",
        "",
        "The 46 seen questions only (Q01-Q16 and H01-H30); "
        f"k = {K}, display_k = {DISPLAY_K}. The fresh set is not read in step 4.",
        "",
        "## Candidate table",
        "",
        "| Candidate | Status | Hits | Hits rate@4 | MRR@4 | MRR@4 (exact) | Reason |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    candidates = selection_payload.get("candidates")
    if not isinstance(candidates, dict):
        candidates = {}
    table = selection_payload.get("table")
    if not isinstance(table, list):
        table = []
    for row in table:
        if not isinstance(row, dict):
            continue
        code = row.get("candidate")
        hits = row.get("hits")
        meta = candidates.get(code) if isinstance(candidates.get(code), dict) else {}
        reason = meta.get("reason")
        if reason is None:
            reason = "-"
        if hits is None:
            lines.append(
                f"| {code} | {row.get('status')} | - | - | - | - | {reason} |"
            )
            continue
        rate = float(f"{hits / SEEN_N:.9g}")
        lines.append(
            f"| {code} | {row.get('status')} | {hits}/{SEEN_N} | {rate} | "
            f"{row.get('mrr')} | {row.get('mrr_fraction')} | {reason} |"
        )
    lines.append("")
    lines.append(
        f"Selection: winner {winner} by rule {rule} "
        "(pre-registration section 4: most hits, then higher exact MRR@4, "
        "then fixed order a, b, c, d1, d2; the baseline wins unless another "
        "candidate is strictly better; NOT_RUN candidates are excluded)."
    )
    lines.append("")
    lines.append(str(cross_check.get("line", "")))
    lines.append("")
    lines.append(
        "The baseline cross-check compares candidate a on Q01-Q16 with the "
        "committed PR #4 baseline (9 of 16) and on H01-H30 with the committed "
        "PR #5 baseline (16 of 30)."
    )
    lines.append("")
    for code in ("a", "b", "c"):
        results = results_map.get(code)
        if not isinstance(results, dict):
            continue
        lines.append(f"## Seen results: {code}")
        lines.append("")
        lines.append("```")
        lines.append(
            heldout.render_set_tally(
                results, f"{code} (46 seen questions)"
            ).rstrip("\n")
        )
        lines.append("```")
        lines.append("")
    lines.append("## How to regenerate")
    lines.append("")
    lines.append("The scored run (once; refuses when selection.json exists):")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/candidates/run_step4.py "
        "--baseline-model-dir DIR --out NEWDIR"
    )
    lines.append("```")
    lines.append("")
    lines.append("The model-free check (writes nothing):")
    lines.append("")
    lines.append("```sh")
    lines.append(
        "python3 -B lab-01-document-assistant/candidates/run_step4.py "
        "--offline --check --out lab-01-document-assistant/candidates/output/step4"
    )
    lines.append("```")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Guards and artifact writing


def _guard_once(out_dir: str) -> None:
    paths = artifact_paths(out_dir)
    existing = [
        (key, path)
        for key, path in paths.items()
        if os.path.lexists(path)
    ]
    if existing:
        details = ", ".join(f"{key}={path}" for key, path in existing)
        raise RefusalError(
            "the scored step-4 run is committed already or was started "
            f"(existing step-4 artifact(s): {details}); use --out DIR with a "
            "different new directory"
        )


def _create_out_dir(out_dir: str) -> list[str]:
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
        raise DataError(f"cannot create output directory {out_dir}: {exc}") from exc
    if not os.path.isdir(out):
        raise DataError(f"output path is not a directory: {out_dir}")
    return missing


def _render_artifacts(
    items: list[tuple[str, str, list[float]]],
    results_map: dict[str, dict],
    run_logs: dict[str, dict],
    selection_payload: dict,
    tally_text: str,
    report_text: str,
) -> dict[str, bytes]:
    """Render and validate every artifact in memory before any write."""
    for code in ("a", "b", "c"):
        results = results_map.get(code)
        if not isinstance(results, dict):
            raise DataError(f"results for candidate {code} are missing")
        if not isinstance(harness.dump_results(results), str):
            raise DataError(f"cannot dump results for candidate {code}")
        if results.get("format") != RESULTS_FORMAT:
            raise DataError(
                f"results for candidate {code} has format "
                f"{results.get('format')!r}, expected {RESULTS_FORMAT!r}"
            )
    if not isinstance(run_logs, dict):
        raise DataError("run logs must be an object")
    for code in ("a", "b", "c", "d1", "d2"):
        if not isinstance(run_logs.get(code), dict):
            raise DataError(f"run-logs.json has no object for candidate {code}")
    if not isinstance(selection_payload, dict) or selection_payload.get(
        "winner"
    ) not in selection_module.CANDIDATE_ORDER:
        raise DataError("selection payload has no valid winner")
    if not isinstance(tally_text, str) or not tally_text.strip():
        raise DataError("rendered tally must be a non-empty string")
    if not isinstance(report_text, str) or not report_text.strip():
        raise DataError("rendered report must be a non-empty string")
    return {
        "a_vectors": _render_query_vectors(items).encode("utf-8"),
        "a_results": harness.dump_results(results_map["a"]).encode("utf-8"),
        "b_results": harness.dump_results(results_map["b"]).encode("utf-8"),
        "c_results": harness.dump_results(results_map["c"]).encode("utf-8"),
        "run_logs": _dumps(run_logs).encode("utf-8"),
        "tally": tally_text.encode("utf-8"),
        "report": report_text.encode("utf-8"),
        "selection": _dumps(selection_payload).encode("utf-8"),
    }


def _write_artifacts(out_dir: str, contents: dict[str, bytes]) -> dict[str, str]:
    """Write all step-4 artifacts atomically; selection.json is renamed last."""
    paths = artifact_paths(out_dir)
    order = (
        "a_vectors",
        "a_results",
        "b_results",
        "c_results",
        "run_logs",
        "tally",
        "report",
        "selection",
    )
    created_dirs = _create_out_dir(out_dir)
    existed_before = {key: os.path.lexists(paths[key]) for key in order}
    temp_paths = {key: paths[key] + ".tmp" for key in order}
    renamed: list[tuple[str, str]] = []
    try:
        for key in order:
            with open(temp_paths[key], "wb") as handle:
                handle.write(contents[key])
                handle.flush()
                os.fsync(handle.fileno())
        for key in order:
            os.replace(temp_paths[key], paths[key])
            renamed.append((key, paths[key]))
    except BaseException:
        for key in order:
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
# Scored run


def _embed_seen_questions(
    embedder_obj: Any,
    seen_questions: list[dict],
) -> tuple[list[tuple[str, str, list[float]]], dict[str, list[float]]]:
    """Embed each seen-set question once, verbatim, with no prefix."""
    items: list[tuple[str, str, list[float]]] = []
    vector_map: dict[str, list[float]] = {}
    for question in seen_questions:
        text = question["question"]
        vector = embedder_obj.embed(text)
        if not isinstance(vector, (list, tuple)) or not vector:
            raise DataError(
                f"{question['id']}: embedder returned an invalid vector"
            )
        copied = [float(component) for component in vector]
        if text in vector_map:
            raise DataError(
                f"duplicate question text in seen set: {text!r}"
            )
        vector_map[text] = copied
        items.append((question["id"], text, list(copied)))
    return items, vector_map


def _run_scored(args: argparse.Namespace) -> int:
    _guard_once(args.out)
    seen_test_set = _load_seen_set(args.lab_dir)
    seen_questions = _questions(seen_test_set, "seen set")

    # F3: validate committed d1/d2 directories before anything is scored or
    # written; a RAN directory with invalid results is a data error, never
    # silently treated as NOT RUN.
    d1 = _read_candidate_dir(args.d1_dir, "d1", seen_questions)
    d2 = _read_candidate_dir(args.d2_dir, "d2", seen_questions)

    manifest, records = _load_store(args.store)

    pr4_map = _load_recorded_vectors(args.pr4_vectors, "recorded PR #4 query vectors")
    wp4b_map = _load_recorded_vectors(
        args.wp4b_vectors, "recorded WP-4b query vectors"
    )

    embedder_obj = _make_baseline_embedder(
        args.baseline_model_dir, args.baseline_manifest
    )
    _prepare_baseline_runtime_readback(embedder_obj)
    items, vector_map = _embed_seen_questions(embedder_obj, seen_questions)
    runtime = _runtime_from_embedder(embedder_obj)

    vector_problems = _check_recorded_vectors(items, pr4_map, wp4b_map)
    if vector_problems:
        raise DataError(
            "seen query vectors do not match the recorded vectors: "
            + "; ".join(vector_problems)
        )

    corpus_hashes = _store_corpus_hashes(records)
    dense_a = Retriever(records, _MapEmbedder(vector_map))
    lexical_b = _bm25_class()(records)
    retriever_c = _rrf_class()(dense_a, lexical_b)
    runnables = (
        ("a", "baseline", dense_a),
        ("b", "bm25", lexical_b),
        ("c", "rrf", retriever_c),
    )
    results_map: dict[str, dict] = {}
    run_logs: dict[str, dict] = {}
    for code, method, retriever_obj in runnables:
        meta = _meta_for(code, method, seen_test_set, manifest)
        start = time.monotonic()
        results = heldout.evaluate_set(
            seen_test_set,
            retriever_obj,
            corpus_hashes,
            k=K,
            display_k=DISPLAY_K,
            meta=meta,
        )
        elapsed = time.monotonic() - start
        peak_rss = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024
        results_map[code] = results
        run_logs[code] = {
            "status": "RAN",
            "batch_size": runtime["batch_size"],
            "intra_op_num_threads": runtime["intra_op_num_threads"],
            "inter_op_num_threads": runtime["inter_op_num_threads"],
            "peak_rss_bytes": peak_rss,
            "wall_seconds": round(float(elapsed), 6),
        }

    run_logs["d1"] = d1["run_log"]
    run_logs["d2"] = d2["run_log"]

    tally_input: dict[str, dict] = {}
    for code in ("a", "b", "c"):
        results = results_map[code]
        tally_input[code] = {
            "status": "RAN",
            "hits": results["tally"]["hits"],
            "ranks": _ranks_from_results(results),
        }
    tally_input["d1"] = d1["tally"]
    tally_input["d2"] = d2["tally"]

    candidate_meta: dict[str, dict] = {
        "a": {"reason": None},
        "b": {"reason": None},
        "c": {"reason": None},
        "d1": d1["meta"],
        "d2": d2["meta"],
    }
    selection_payload = _selection_payload(tally_input, candidate_meta)
    cross_check = _baseline_cross_check(results_map["a"])
    tally_text = render_tally(results_map, selection_payload, cross_check)
    report_text = build_report(results_map, selection_payload, cross_check)

    contents = _render_artifacts(
        items,
        results_map,
        run_logs,
        selection_payload,
        tally_text,
        report_text,
    )
    _write_artifacts(args.out, contents)
    sys.stdout.write(tally_text)
    return 0 if cross_check["pass"] else 1


# ---------------------------------------------------------------------------
# Offline check mode


def _check_run_logs(
    committed_logs: Any,
    selection_payload: dict,
    d1: dict,
    d2: dict,
) -> list[str]:
    problems: list[str] = []
    if not isinstance(committed_logs, dict):
        return ["committed run-logs.json is not a JSON object"]
    expected_codes = ("a", "b", "c", "d1", "d2")
    for code in expected_codes:
        entry = committed_logs.get(code)
        if not isinstance(entry, dict):
            problems.append(f"committed run-logs.json is missing {code}")
            continue
        if code in ("a", "b", "c"):
            if entry.get("status") != "RAN":
                problems.append(
                    f"committed run-logs.{code}.status is "
                    f"{entry.get('status')!r}, expected 'RAN'"
                )
            for key in (
                "batch_size",
                "intra_op_num_threads",
                "inter_op_num_threads",
            ):
                value = entry.get(key)
                if isinstance(value, bool) or not isinstance(value, int):
                    problems.append(
                        f"committed run-logs.{code}.{key} is not an int: "
                        f"{value!r}"
                    )
            peak = entry.get("peak_rss_bytes")
            if (
                isinstance(peak, bool)
                or not isinstance(peak, int)
                or peak < 0
            ):
                problems.append(
                    f"committed run-logs.{code}.peak_rss_bytes is invalid: "
                    f"{peak!r}"
                )
            wall = entry.get("wall_seconds")
            if (
                isinstance(wall, bool)
                or not isinstance(wall, (int, float))
                or not math.isfinite(wall)
                or wall < 0
            ):
                problems.append(
                    f"committed run-logs.{code}.wall_seconds is invalid: "
                    f"{wall!r}"
                )
            candidates = selection_payload.get("candidates", {})
            if (
                isinstance(candidates, dict)
                and isinstance(candidates.get(code), dict)
                and candidates[code].get("status") != "RAN"
            ):
                problems.append(
                    f"committed selection status for {code} differs from "
                    "run-logs status RAN"
                )
        else:
            expected_entry = d1["run_log"] if code == "d1" else d2["run_log"]
            if entry != expected_entry:
                problems.append(
                    f"committed run-logs.{code} differs from the candidate "
                    "directory run-log"
                )
            candidates = selection_payload.get("candidates", {})
            if (
                isinstance(candidates, dict)
                and isinstance(candidates.get(code), dict)
                and candidates[code].get("status") != entry.get("status")
            ):
                problems.append(
                    f"committed selection status for {code} differs from "
                    "run-logs status"
                )
    for extra in sorted(set(committed_logs) - set(expected_codes)):
        problems.append(
            f"unexpected candidate in committed run-logs.json: {extra!r}"
        )
    return problems


def _run_check_offline(args: argparse.Namespace) -> int:
    paths = artifact_paths(args.out)
    for key, label in (
        ("selection", "selection.json"),
        ("a_vectors", "a.seen-query-vectors.jsonl"),
        ("a_results", "a.seen-results.json"),
        ("b_results", "b.seen-results.json"),
        ("c_results", "c.seen-results.json"),
        ("run_logs", "run-logs.json"),
        ("tally", "step4.tally.txt"),
        ("report", "step4.report.md"),
    ):
        if not os.path.isfile(paths[key]):
            raise MissingInputError(f"missing committed {label}: {paths[key]}")

    seen_test_set = _load_seen_set(args.lab_dir)
    seen_questions = _questions(seen_test_set, "seen set")
    # Read d1 and d2 directories the same way as the scored run (F3: bad RAN
    # results are a data error, never silently NOT RUN).
    d1 = _read_candidate_dir(args.d1_dir, "d1", seen_questions)
    d2 = _read_candidate_dir(args.d2_dir, "d2", seen_questions)
    manifest, records = _load_store(args.store)

    committed_selection, _raw = _load_committed_json(
        paths["selection"], "selection.json"
    )
    committed_results: dict[str, dict] = {}
    for code in ("a", "b", "c"):
        results, _raw = _load_committed_json(
            paths[f"{code}_results"], f"{code}.seen-results.json"
        )
        committed_results[code] = results
    committed_logs, _raw = _load_committed_json(
        paths["run_logs"], "run-logs.json"
    )
    committed_tally_text = _read_committed_text(
        paths["tally"], "step4 tally file"
    )
    committed_report_text = _read_committed_text(
        paths["report"], "step4 report file"
    )

    differences: list[str] = []

    # Committed a query vectors: parse and validate against the 46 seen
    # questions.
    a_vectors_map: dict[str, list[float]] | None = None
    try:
        a_vectors_map = load_query_vectors(paths["a_vectors"])
    except RetrieverError as exc:
        differences.append(
            f"committed a.seen-query-vectors.jsonl is not readable: {exc}"
        )
    if a_vectors_map is not None:
        differences.extend(
            "committed a.seen-query-vectors: " + problem
            for problem in _seen_vector_map_problems(
                a_vectors_map, seen_questions
            )
        )
        # F6: reload the recorded PR #4 and WP-4b seen query vectors (the
        # DEFAULT_* paths used by the scored run) and require cosine >=
        # COSINE_MIN against the committed a vectors, so a consistently
        # tampered a-vector and a-results pair still fails.
        pr4_map = _load_recorded_vectors(
            args.pr4_vectors, "recorded PR #4 query vectors"
        )
        wp4b_map = _load_recorded_vectors(
            args.wp4b_vectors, "recorded WP-4b query vectors"
        )
        recorded_items = [
            (question["id"], question["question"], a_vectors_map[question["question"]])
            for question in seen_questions
            if question["question"] in a_vectors_map
        ]
        for problem in _check_recorded_vectors(
            recorded_items, pr4_map, wp4b_map
        ):
            differences.append(
                "committed a.seen-query-vectors vs recorded vectors: "
                + problem
            )

    # Consistency of committed a/b/c results.
    for code in ("a", "b", "c"):
        for problem in _results_problems(
            committed_results[code], seen_questions, code
        ):
            differences.append(f"committed {problem}")

    # Recompute a, b and c from the committed vectors and the store.
    fresh_results: dict[str, dict] = {}
    can_recompute = a_vectors_map is not None and not [
        problem
        for problem in _seen_vector_map_problems(a_vectors_map, seen_questions)
    ]
    if can_recompute:
        corpus_hashes = _store_corpus_hashes(records)
        dense_a = Retriever(records, _MapEmbedder(a_vectors_map))
        lexical_b = _bm25_class()(records)
        retriever_c = _rrf_class()(dense_a, lexical_b)
        runnables = (
            ("a", "baseline", dense_a),
            ("b", "bm25", lexical_b),
            ("c", "rrf", retriever_c),
        )
        for code, method, retriever_obj in runnables:
            try:
                fresh_results[code] = heldout.evaluate_set(
                    seen_test_set,
                    retriever_obj,
                    corpus_hashes,
                    k=K,
                    display_k=DISPLAY_K,
                    meta=_meta_for(code, method, seen_test_set, manifest),
                )
            except Exception as exc:  # noqa: BLE001 - report as difference
                differences.append(
                    f"cannot recompute {code} results from committed a "
                    f"vectors and the store: {exc}"
                )

    if len(fresh_results) == 3:
        for code in ("a", "b", "c"):
            committed_section = committed_results[code]
            fresh_section = fresh_results[code]
            try:
                compare = heldout.compare_set_results(
                    committed_section, fresh_section, score_tol=1e-6
                )
            except Exception as exc:  # noqa: BLE001
                compare = [f"cannot compare results: {exc}"]
            for problem in compare:
                differences.append(
                    f"committed {code}.seen-results.json: {problem}"
                )
            try:
                if harness.dump_results(committed_section) != harness.dump_results(
                    fresh_section
                ):
                    differences.append(
                        f"committed {code}.seen-results.json differs from "
                        "the freshly recomputed results"
                    )
            except Exception:
                differences.append(
                    f"committed {code}.seen-results.json cannot be dumped "
                    "for comparison"
                )
    else:
        differences.append(
            "cannot recompute a/b/c results from committed artifacts"
        )

    fresh_selection: dict | None = None
    fresh_tally_text: str | None = None
    fresh_report_text: str | None = None
    cross_check: dict | None = None
    if len(fresh_results) == 3:
        tally_input: dict[str, dict] = {}
        for code in ("a", "b", "c"):
            results = fresh_results[code]
            tally_input[code] = {
                "status": "RAN",
                "hits": results["tally"]["hits"],
                "ranks": _ranks_from_results(results),
            }
        tally_input["d1"] = d1["tally"]
        tally_input["d2"] = d2["tally"]
        candidate_meta = {
            "a": {"reason": None},
            "b": {"reason": None},
            "c": {"reason": None},
            "d1": d1["meta"],
            "d2": d2["meta"],
        }
        fresh_selection = _selection_payload(tally_input, candidate_meta)
        cross_check = _baseline_cross_check(fresh_results["a"])
        fresh_tally_text = render_tally(
            fresh_results, fresh_selection, cross_check
        )
        fresh_report_text = build_report(
            fresh_results, fresh_selection, cross_check
        )
        try:
            if _dumps(committed_selection) != _dumps(fresh_selection):
                differences.append(
                    "committed selection.json differs from the freshly "
                    "recomputed selection"
                )
        except Exception as exc:  # noqa: BLE001
            differences.append(f"cannot compare selection.json: {exc}")
        if cross_check["pass"] is not True:
            differences.append(
                "baseline cross-check failed: " + cross_check["line"]
            )
        if committed_tally_text != fresh_tally_text:
            differences.append(
                "committed step4.tally.txt differs from the tally rendered "
                "from the recomputed results"
            )
        if committed_report_text != fresh_report_text:
            differences.append(
                "committed step4.report.md differs from the report built "
                "from the recomputed results"
            )
    else:
        differences.append(
            "cannot recompute selection, tally and report from committed "
            "artifacts"
        )

    differences.extend(
        _check_run_logs(
            committed_logs,
            fresh_selection if fresh_selection is not None else committed_selection,
            d1,
            d2,
        )
    )

    if differences:
        for problem in differences:
            print(_sanitize_line(problem))
        return 1
    print("OK: committed WP-4c step-4 artifacts are consistent")
    return 0


# ---------------------------------------------------------------------------
# CLI


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_step4.py",
        description=(
            "WP-4c step-4 candidate selection driver (scored run once, or "
            "--offline --check recomputation without a model)."
        ),
    )
    parser.add_argument(
        "--out",
        "--out-dir",
        "--outdir",
        "--output-dir",
        dest="out",
        default=DEFAULT_OUT_DIR,
        help="output directory for the step-4 artifacts",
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
        "--d1-dir",
        dest="d1_dir",
        default=DEFAULT_D1_DIR,
        help="d1 candidate output directory (run-log.json/seen-results.json)",
    )
    parser.add_argument(
        "--d2-dir",
        dest="d2_dir",
        default=DEFAULT_D2_DIR,
        help="d2 candidate output directory (run-log.json/seen-results.json)",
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
        help="lab root directory (passed to load_seen_set)",
    )
    parser.add_argument(
        "--pr4-vectors",
        dest="pr4_vectors",
        default=DEFAULT_PR4_VECTORS,
        help="recorded PR #4 query vectors for Q01-Q16",
    )
    parser.add_argument(
        "--wp4b-vectors",
        dest="wp4b_vectors",
        default=DEFAULT_WP4B_VECTORS,
        help="recorded WP-4b query vectors for H01-H30",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="model-free mode (only with --check)",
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
        return None
    if args.offline:
        return "--offline requires --check (the only model-free mode of step 4)"
    if args.check:
        return "--check requires --offline"
    if args.baseline_model_dir is None:
        return "choose --baseline-model-dir DIR (scored run) or --offline --check"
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
