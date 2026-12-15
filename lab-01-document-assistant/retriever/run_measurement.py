#!/usr/bin/env python3
"""WP-4 one-command measurement driver (retriever + harness).

Modes (exactly one of --model-dir / --offline is required):
  --model-dir DIR            regenerate with the real model and write the
                             four artifacts into the out dir
  --offline                  evaluate from the existing query-vector file in
                             the out dir (no model, no runtime) and write the
                             results/tally/report artifacts
  --offline --check          evaluate from the recorded query vectors in
                             memory, write nothing, and compare with the
                             committed artifacts (near-zero tolerance)
  --model-dir DIR --check    real-model check: re-embed every store chunk and
                             every question, check cosines with vector_check,
                             recompute the ranking, compare with committed
                             artifacts; never writes
  --offline --can-fail FILE  deliberately shuffled ranking; writes the tally
                             to FILE; exit 0 only when its verdict is FAIL

Exit codes: 0 ok, 1 FAIL verdict or differences, 2 usage, 3 model unavailable,
4 store / test-set / gold-mapping / recorded-vector error.
Standard library only; the model runtime is imported lazily by
embedder.LocalOnnxEmbedder only in --model-dir modes.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
import tempfile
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

K = harness.K
DISPLAY_K = harness.DISPLAY_K
WINDOW = 1
QUERY_PREFIX = "none"
SIMILARITY = "cosine"
TIE_BREAK = "id ascending"
CAN_FAIL_SEED = 20261215

DEFAULT_STORE = os.path.join(
    _LAB_DIR, "store", "output", "pg43-chapters-1-5.store"
)
DEFAULT_TEST_SET = os.path.join(_LAB_DIR, "tests", "test-set.json")
DEFAULT_OUT_DIR = os.path.join(_HERE, "output")


class MeasurementError(Exception):
    """A driver-level input or artifact error (exit code 4)."""


# ---------------------------------------------------------------------------
# Small helpers


def stem_for_store(store_dir: str) -> str:
    """Stem = store directory name without the trailing '.store'."""
    name = os.path.basename(os.path.normpath(os.fspath(store_dir)))
    if name.endswith(".store"):
        name = name[: -len(".store")]
    if not name or name in (".", ".."):
        raise MeasurementError(f"cannot derive a stem from store path {store_dir!r}")
    return name


def artifact_paths(out_dir: str, stem: str) -> dict[str, str]:
    """Return the four artifact paths for ``stem`` in ``out_dir``."""
    base = os.fspath(out_dir)
    return {
        "results": os.path.join(base, f"{stem}.results.json"),
        "tally": os.path.join(base, f"{stem}.tally.txt"),
        "report": os.path.join(base, f"{stem}.report.md"),
        "query_vectors": os.path.join(base, f"{stem}.query-vectors.jsonl"),
    }


def _atomic_write_text(path: str, text: str) -> None:
    """Write UTF-8 text atomically (temp file in the same dir, os.replace)."""
    if not isinstance(text, str):
        raise MeasurementError(f"text to write to {path!r} is not a string")
    target = os.fspath(path)
    directory = os.path.dirname(os.path.abspath(target))
    basename = os.path.basename(target)
    data = text.encode("utf-8")
    fd, temp_path = tempfile.mkstemp(
        prefix=f".{basename}.tmp-", dir=directory
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, target)
        temp_path = None
    finally:
        if temp_path is not None:
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def _load_test_set(path: str) -> tuple[dict, str]:
    try:
        with open(os.fspath(path), "rb") as handle:
            raw = handle.read()
    except OSError as exc:
        raise MeasurementError(f"cannot read test set {path}: {exc}") from exc
    test_set_sha = hashlib.sha256(raw).hexdigest()
    try:
        test_set = harness.load_test_set(path)
    except (OSError, ValueError) as exc:
        raise MeasurementError(f"cannot load test set {path}: {exc}") from exc
    if not isinstance(test_set, dict):
        raise MeasurementError("test set is not a JSON object")
    return test_set, test_set_sha


def _questions(test_set: dict) -> list[dict]:
    questions = test_set.get("questions")
    if not isinstance(questions, list):
        raise MeasurementError("test set has no questions list")
    checked: list[dict] = []
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            raise MeasurementError(f"test-set question {index} is not an object")
        if not isinstance(question.get("id"), str):
            raise MeasurementError(
                f"test-set question {index} has no string id"
            )
        if not isinstance(question.get("question"), str):
            raise MeasurementError(
                f"test-set question {index} has no string question"
            )
        checked.append(question)
    return checked


def _load_store(store_dir: str) -> tuple[dict, list[dict]]:
    manifest, records = read_store(store_dir)
    if not isinstance(manifest, dict):
        raise MeasurementError("store manifest is not an object")
    return manifest, records


def _manifest_embedder_info(manifest: dict) -> dict:
    info = manifest.get("embedder")
    if not isinstance(info, dict):
        raise MeasurementError("store manifest has no embedder object")
    return info


def _embedder_info(embedder_obj: Any) -> dict:
    info_method = getattr(embedder_obj, "info", None)
    if callable(info_method):
        info = info_method()
        if isinstance(info, dict):
            return info
    return {}


def _make_meta(
    test_set: dict,
    test_set_sha: str,
    manifest: dict,
    embedder_info: dict,
) -> dict:
    if not isinstance(embedder_info, dict):
        embedder_info = {}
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


def _evaluate(
    retriever_obj: Any,
    test_set: dict,
    records: list[dict],
    meta: dict,
) -> dict:
    corpus_hashes = [record["text_sha256"] for record in records]
    return harness.evaluate(
        test_set,
        retriever_obj,
        corpus_hashes,
        k=K,
        display_k=DISPLAY_K,
        meta=meta,
    )


def _truncate_text(text: Any, limit: int) -> str:
    value = text if isinstance(text, str) else str(text)
    if len(value) > limit:
        return value[:limit] + "..."
    return value


def _rank_text(value: Any) -> str:
    return "-" if value is None else str(value)


# ---------------------------------------------------------------------------
# Report


def build_report(
    results: dict,
    retriever_obj: Any,
    records: list[dict],
    stem: str | None = None,
) -> str:
    """Build the deterministic Markdown report (newline-terminated)."""
    del stem  # kept in the signature for callers; no path appears in the report
    records_by_id: dict[str, dict] = {}
    for record in records:
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            records_by_id[record["id"]] = record

    meta = results.get("meta") if isinstance(results.get("meta"), dict) else {}
    tally = (
        results.get("tally") if isinstance(results.get("tally"), dict) else {}
    )
    test_set_id = results.get("test_set_id", "")
    k = results.get("k", K)
    display_k = results.get("display_k", DISPLAY_K)
    window_n = meta.get("window", WINDOW)

    lines: list[str] = []
    lines.append(f"# WP-4 retrieval report: {test_set_id}")
    lines.append("")
    lines.append("## Tally")
    lines.append("")
    lines.append(f"- k (measured): {k}")
    lines.append(f"- display k: {display_k}")
    lines.append(f"- window: {window_n}")
    lines.append(f"- similarity: {meta.get('similarity', SIMILARITY)}")
    lines.append(f"- tie break: {meta.get('tie_break', TIE_BREAK)}")
    lines.append(f"- query prefix: {meta.get('query_prefix', QUERY_PREFIX)}")
    lines.append(
        "- method: gold chunk matched by text sha256; HIT = gold chunk in "
        "top-k; MRR@k as defined in wp4-measurement-protocol.md"
    )
    lines.append(f"- hits: {tally.get('hits')}/{tally.get('of')}")
    lines.append(f"- hit_rate@4: {tally.get('hit_rate_at_k')}")
    lines.append(f"- MRR@4: {tally.get('mrr_at_k')}")
    lines.append(
        "- MRR within display k (INFORMATIONAL, not the reported MRR): "
        f"{tally.get('mrr_within_display_k_informational')}"
    )
    lines.append(
        f"- bar: at least {tally.get('bar_hits')} of {tally.get('bar_of')}"
    )
    lines.append(f"- VERDICT: {tally.get('verdict')}")
    lines.append("")

    for question in results.get("questions", []):
        qid = question.get("id")
        lines.append(f"## {qid}")
        lines.append("")
        lines.append(f"Question: {question.get('question')}")
        lines.append("")
        answerable = bool(question.get("answerable"))
        lines.append(f"Answerable: {'yes' if answerable else 'no'}")
        if answerable:
            gold = (
                question.get("gold")
                if isinstance(question.get("gold"), dict)
                else {}
            )
            lines.append(
                f"Gold lines: {gold.get('line_start')}-{gold.get('line_end')}"
            )
            if question.get("hit"):
                lines.append(
                    f"Result: HIT (gold rank {_rank_text(question.get('gold_rank'))}; "
                    f"within display {_rank_text(question.get('gold_rank_display'))})"
                )
            else:
                lines.append(
                    f"Result: MISS (gold rank {_rank_text(question.get('gold_rank'))}; "
                    f"within display {_rank_text(question.get('gold_rank_display'))})"
                )
        else:
            lines.append("Result: not scored (unanswerable question)")
        lines.append("")

        ranking = question.get("ranking")
        if not isinstance(ranking, list):
            ranking = []
        top = ranking[:k]
        lines.append("| rank | score | id | lines |")
        lines.append("| --- | --- | --- | --- |")
        for hit in top:
            line_start = hit.get("line_start")
            line_end = hit.get("line_end")
            lines.append(
                f"| {hit.get('rank')} | {float(hit.get('score')):.6f} | "
                f"{hit.get('id')} | {line_start}-{line_end} |"
            )
        lines.append("")

        for hit in top:
            hit_id = hit.get("id")
            lines.append(f"### Rank {hit.get('rank')}: {hit_id}")
            lines.append("")
            record = records_by_id.get(hit_id)
            if record is None:
                raise MeasurementError(
                    f"hit id {hit_id!r} is not among the store records"
                )
            lines.append(f"Text: {_truncate_text(record.get('text'), 400)}")
            lines.append("")
            neighbours = retriever_obj.window_for(hit_id)
            before = (
                neighbours.get("before", [])
                if isinstance(neighbours, dict)
                else []
            )
            after = (
                neighbours.get("after", [])
                if isinstance(neighbours, dict)
                else []
            )
            lines.append("Previous paragraph (context, not scored):")
            if before:
                for entry in before:
                    lines.append(
                        f"- {entry.get('id')} (lines {entry.get('line_start')}-"
                        f"{entry.get('line_end')}): "
                        f"{_truncate_text(entry.get('text'), 200)}"
                    )
            else:
                lines.append("- (none)")
            lines.append("")
            lines.append("Next paragraph (context, not scored):")
            if after:
                for entry in after:
                    lines.append(
                        f"- {entry.get('id')} (lines {entry.get('line_start')}-"
                        f"{entry.get('line_end')}): "
                        f"{_truncate_text(entry.get('text'), 200)}"
                    )
            else:
                lines.append("- (none)")
            lines.append("")

    lines.append(
        "Can-fail record: the deliberately shuffled offline ranking run "
        "(--offline --can-fail FILE) must show VERDICT: FAIL; see "
        "retriever/README.md."
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Artifact writing


def _write_artifacts(
    out_dir: str,
    stem: str,
    results: dict,
    retriever_obj: Any,
    records: list[dict],
    query_items: list[tuple[str, str, list[float]]] | None = None,
) -> dict[str, str]:
    paths = artifact_paths(out_dir, stem)
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as exc:
        raise MeasurementError(
            f"cannot create output directory {out_dir}: {exc}"
        ) from exc
    if not os.path.isdir(out_dir):
        raise MeasurementError(f"output path is not a directory: {out_dir}")
    if query_items is not None:
        write_query_vectors(paths["query_vectors"], query_items)
    _atomic_write_text(paths["results"], harness.dump_results(results))
    _atomic_write_text(paths["tally"], harness.render_tally(results))
    _atomic_write_text(
        paths["report"],
        build_report(results, retriever_obj, records, stem),
    )
    return paths


def _print_tally_and_summary(results: dict) -> int:
    tally = results.get("tally")
    if not isinstance(tally, dict):
        raise MeasurementError("results have no tally object")
    tally_text = harness.render_tally(results)
    sys.stdout.write(tally_text)
    if not tally_text.endswith("\n"):
        sys.stdout.write("\n")
    hits = tally.get("hits")
    bar_of = tally.get("bar_of", 16)
    verdict = tally.get("verdict")
    sys.stdout.write(
        f"SUMMARY: hits={hits}/{bar_of} verdict={verdict}\n"
    )
    return 0 if verdict == "PASS" else 1


# ---------------------------------------------------------------------------
# Modes


def _run_model(args: argparse.Namespace) -> int:
    embedder_obj = LocalOnnxEmbedder(args.model_dir)
    test_set, test_set_sha = _load_test_set(args.test_set)
    questions = _questions(test_set)
    manifest, records = _load_store(args.store)

    query_items: list[tuple[str, str, list[float]]] = []
    for question in questions:
        vector = embedder_obj.embed(question["question"])
        query_items.append((question["id"], question["question"], vector))

    retriever_obj = Retriever.from_store(
        args.store, embedder_obj, window=WINDOW
    )
    meta = _make_meta(
        test_set,
        test_set_sha,
        manifest,
        _embedder_info(embedder_obj),
    )
    results = _evaluate(retriever_obj, test_set, records, meta)
    stem = stem_for_store(args.store)
    _write_artifacts(
        args.out,
        stem,
        results,
        retriever_obj,
        records,
        query_items=query_items,
    )
    return _print_tally_and_summary(results)


def _run_offline(args: argparse.Namespace) -> int:
    test_set, test_set_sha = _load_test_set(args.test_set)
    _questions(test_set)
    manifest, records = _load_store(args.store)
    stem = stem_for_store(args.store)
    paths = artifact_paths(args.out, stem)
    recorded_embedder = RecordedQueryEmbedder(paths["query_vectors"])
    retriever_obj = Retriever.from_store(
        args.store, recorded_embedder, window=WINDOW
    )
    meta = _make_meta(
        test_set,
        test_set_sha,
        manifest,
        _manifest_embedder_info(manifest),
    )
    results = _evaluate(retriever_obj, test_set, records, meta)
    _write_artifacts(
        args.out,
        stem,
        results,
        retriever_obj,
        records,
        query_items=None,
    )
    return _print_tally_and_summary(results)


def _run_can_fail(args: argparse.Namespace) -> int:
    test_set, test_set_sha = _load_test_set(args.test_set)
    _questions(test_set)
    manifest, records = _load_store(args.store)
    stem = stem_for_store(args.store)
    paths = artifact_paths(args.out, stem)
    recorded_embedder = RecordedQueryEmbedder(paths["query_vectors"])
    retriever_obj = Retriever.from_store(
        args.store, recorded_embedder, window=WINDOW
    )
    meta = _make_meta(
        test_set,
        test_set_sha,
        manifest,
        _manifest_embedder_info(manifest),
    )
    shuffled = harness.ShuffledRanking(retriever_obj, seed=CAN_FAIL_SEED)
    results = _evaluate(shuffled, test_set, records, meta)
    tally_text = harness.render_tally(results)
    if not tally_text.endswith("\n"):
        tally_text += "\n"
    content = (
        "Deliberately shuffled ranking (can-fail check: this ranking is "
        "not the real ranking; the harness must report VERDICT: FAIL)\n"
        + tally_text
    )
    _atomic_write_text(args.can_fail, content)
    verdict = results.get("tally", {}).get("verdict")
    return 0 if verdict == "FAIL" else 1


def _run_check_offline(args: argparse.Namespace) -> int:
    test_set, test_set_sha = _load_test_set(args.test_set)
    questions = _questions(test_set)
    manifest, records = _load_store(args.store)
    stem = stem_for_store(args.store)
    paths = artifact_paths(args.out, stem)

    committed = harness.load_results(paths["results"])
    recorded_map = load_query_vectors(paths["query_vectors"])

    differences: list[str] = []
    missing = [
        question
        for question in questions
        if question["question"] not in recorded_map
    ]
    for question in missing:
        differences.append(
            f"missing recorded query vector for {question['id']}"
        )

    fresh: dict | None = None
    if not missing:
        recorded_embedder = RecordedQueryEmbedder(paths["query_vectors"])
        retriever_obj = Retriever.from_store(
            args.store, recorded_embedder, window=WINDOW
        )
        meta = _make_meta(
            test_set,
            test_set_sha,
            manifest,
            _manifest_embedder_info(manifest),
        )
        fresh = _evaluate(retriever_obj, test_set, records, meta)

    differences.extend(harness.check_consistent(committed))

    committed_meta = (
        committed.get("meta")
        if isinstance(committed, dict)
        and isinstance(committed.get("meta"), dict)
        else {}
    )
    manifest_records_sha = manifest.get("records_sha256")
    if committed_meta.get("store_records_sha256") != manifest_records_sha:
        differences.append(
            "committed meta store_records_sha256 "
            f"{committed_meta.get('store_records_sha256')!r} differs from "
            f"store manifest records_sha256 {manifest_records_sha!r}"
        )
    manifest_weights_sha = _manifest_embedder_info(manifest).get(
        "weights_sha256"
    )
    committed_weights_sha = committed_meta.get("embedder_weights_sha256")
    if committed_weights_sha != manifest_weights_sha:
        differences.append(
            "committed meta embedder_weights_sha256 "
            f"{committed_weights_sha!r} differs from store manifest "
            f"weights_sha256 {manifest_weights_sha!r}"
        )

    if fresh is not None:
        differences.extend(
            harness.compare_results(committed, fresh, score_tol=1e-6)
        )

    if differences:
        for problem in differences:
            print(problem)
        return 1
    print("OK: committed artifacts are consistent")
    return 0


class _MapEmbedder:
    """Embedder returning precomputed vectors for exact text lookup."""

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self._vectors = {
            text: list(vector) for text, vector in vectors.items()
        }

    def embed(self, text: str) -> list[float]:
        if text not in self._vectors:
            raise RetrieverError(
                f"no freshly embedded query vector for text: {text!r}"
            )
        return list(self._vectors[text])


def _format_cosine(value: float) -> str:
    return f"{float(value):.9g}"


def _run_check_model(args: argparse.Namespace) -> int:
    embedder_obj = LocalOnnxEmbedder(args.model_dir)
    test_set, test_set_sha = _load_test_set(args.test_set)
    questions = _questions(test_set)
    manifest, records = _load_store(args.store)
    stem = stem_for_store(args.store)
    paths = artifact_paths(args.out, stem)
    committed = harness.load_results(paths["results"])
    recorded_map = load_query_vectors(paths["query_vectors"])

    differences: list[str] = []

    # (b) every store chunk text is re-embedded and checked against its vector
    chunk_pairs: list[tuple[Any, Any]] = []
    for record in records:
        fresh_vector = embedder_obj.embed(record["text"])
        chunk_pairs.append((record.get("vector"), fresh_vector))
    chunk_min, _ = vector_check.min_cosine(chunk_pairs)
    for index, pair in enumerate(chunk_pairs):
        problems = vector_check.check_pairs(
            [pair], tol=vector_check.COSINE_MIN
        )
        for problem in problems:
            record_id = records[index].get("id")
            differences.append(
                f"chunk {index} ({record_id}): {problem}"
            )

    # (c) every question re-embedded and checked against the recorded vector
    fresh_vectors: dict[str, list[float]] = {}
    query_pairs: list[tuple[Any, Any]] = []
    pair_questions: list[dict] = []
    for question in questions:
        text = question["question"]
        fresh_vector = embedder_obj.embed(text)
        fresh_vectors[text] = list(fresh_vector)
        recorded_vector = recorded_map.get(text)
        if recorded_vector is None:
            differences.append(
                f"missing recorded query vector for {question['id']}"
            )
            continue
        query_pairs.append((fresh_vector, recorded_vector))
        pair_questions.append(question)
    query_min, _ = vector_check.min_cosine(query_pairs)
    for index, pair in enumerate(query_pairs):
        problems = vector_check.check_pairs(
            [pair], tol=vector_check.COSINE_MIN
        )
        for problem in problems:
            differences.append(
                f"query {pair_questions[index]['id']}: {problem}"
            )

    # (d) ranking recomputed from the freshly embedded queries
    fresh_retriever = Retriever(
        records, _MapEmbedder(fresh_vectors), window=WINDOW
    )
    meta = _make_meta(
        test_set,
        test_set_sha,
        manifest,
        _embedder_info(embedder_obj),
    )
    fresh_results = _evaluate(fresh_retriever, test_set, records, meta)
    differences.extend(harness.check_consistent(committed))
    differences.extend(
        harness.compare_results(committed, fresh_results, score_tol=1e-4)
    )

    for problem in differences:
        print(problem)
    print(
        "SUMMARY: "
        f"chunks={len(records)} "
        f"min_cosine={_format_cosine(chunk_min)} "
        f"queries={len(questions)} "
        f"min_query_cosine={_format_cosine(query_min)} "
        f"differences={len(differences)}"
    )
    return 1 if differences else 0


# ---------------------------------------------------------------------------
# CLI


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_measurement.py",
        description=(
            "WP-4 retrieval measurement driver. Choose exactly one of "
            "--model-dir DIR and --offline."
        ),
    )
    parser.add_argument(
        "--store",
        default=DEFAULT_STORE,
        help="store directory (read-only)",
    )
    parser.add_argument(
        "--test-set",
        default=DEFAULT_TEST_SET,
        help="test-set JSON file",
    )
    parser.add_argument(
        "--out",
        default=DEFAULT_OUT_DIR,
        help="output directory for artifacts",
    )
    parser.add_argument(
        "--model-dir",
        default=None,
        help="model directory for the real LocalOnnxEmbedder",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="use the recorded query-vector file; no model runtime",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="check committed artifacts without writing",
    )
    parser.add_argument(
        "--can-fail",
        metavar="FILE",
        default=None,
        help="with --offline: write a deliberately shuffled tally to FILE",
    )
    return parser


def _validate_args(args: argparse.Namespace) -> str | None:
    has_model = args.model_dir is not None
    if has_model and args.offline:
        return "choose exactly one of --model-dir and --offline, not both"
    if not has_model and not args.offline:
        return "choose exactly one of --model-dir and --offline"
    if args.can_fail is not None:
        if not args.offline:
            return "--can-fail requires --offline"
        if args.check:
            return "--can-fail cannot be combined with --check"
        if has_model:
            return "--can-fail requires --offline"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else 2

    usage_error = _validate_args(args)
    if usage_error is not None:
        print(f"usage error: {usage_error}", file=sys.stderr)
        return 2

    try:
        if args.can_fail is not None:
            return _run_can_fail(args)
        if args.check and args.offline:
            return _run_check_offline(args)
        if args.check and args.model_dir is not None:
            return _run_check_model(args)
        if args.offline:
            return _run_offline(args)
        return _run_model(args)
    except ModelUnavailableError as exc:
        print(f"model unavailable: {exc}", file=sys.stderr)
        return 3
    except TokenLimitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except (StoreError, RetrieverError, harness.HarnessError, MeasurementError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
