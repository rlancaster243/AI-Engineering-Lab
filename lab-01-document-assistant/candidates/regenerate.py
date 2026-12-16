#!/usr/bin/env python3
"""Pre-registered regenerate command for candidate d1 and d2 (interface I5).

Usage:
    python3 candidates/regenerate.py --candidate {d1,d2} --model-dir DIR \
        --out OUTDIR [--compare COMMITTED_DIR]

Runs ONE process that loads the candidate manifest, verifies and loads the
candidate embedder, runs the pre-run NOT RUN checks, checks the token limit of
every chunk (with prefix), runs the pooled-output cross-check on every chunk,
rebuilds the candidate store from the committed baseline store, embeds the 46
seen-set questions through the baseline Retriever, scores with
eval/heldout.evaluate_set and writes:

    OUTDIR/store/                  records.jsonl + manifest.json
    OUTDIR/seen-results.json       lab01-wp4b-setresults/1
    OUTDIR/seen-query-vectors.jsonl
    OUTDIR/run-log.json            status RAN or NOT_RUN, runtime facts, hashes

Exit codes:
    0  RAN
    1  Examiner --compare found a FAIL
    2  usage
    3  any other error (traceback to stderr; no run-log claiming RAN)
    5  refusal: OUTDIR already holds run-log.json or stale partial outputs
       (store/, seen-results.json, seen-query-vectors.jsonl)
    6  NOT RUN (run-log written with code and reason; no store/results except
       for the two post-run ceilings, which keep what they already wrote)

``--compare DIR`` runs the same pipeline into OUTDIR (which must be a new or
empty directory), then checks that every chunk vector has cosine >= 0.9999
with DIR/store and that every seen-set top-20 ranking equals the one in
DIR/seen-results.json.  It never writes into DIR.

Test seams (keyword-only arguments of ``main``): ``embedder_factory``,
``pre_run_checker``, ``baseline_store_dir``, ``seen_set``,
``resource_probe``, ``wall_clock``, ``session_factory``, ``tokenizer_factory``
and ``comparison_tokenizer_factory``.  The normal command uses none of them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import shutil
import sys
import time
import traceback
from typing import Any, Callable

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

import harness  # noqa: E402
import heldout  # noqa: E402
import onnx_candidate  # noqa: E402
import seen_set as seen_set_lib  # noqa: E402
import vector_check  # noqa: E402
from onnx_candidate import NotRun  # noqa: E402
from retriever import Retriever, write_query_vectors  # noqa: E402
from store import StoreError, read_store, write_store  # noqa: E402

CANDIDATE_MANIFESTS = {
    "d1": "d1-nomic-embed-text-v1.5.json",
    "d2": "d2-bge-m3.json",
}
MANIFESTS_DIR = os.path.join(_HERE, "manifests")
DEFAULT_BASELINE_STORE = os.path.join(
    _LAB_DIR, "store", "output", "pg43-chapters-1-5.store"
)
K = harness.K
DISPLAY_K = harness.DISPLAY_K
COMPARE_COSINE_MIN = 0.9999
RUN_LOG_FORMAT = "lab01-candidate-regenerate-runlog/1"
CEILING_CODES = frozenset(
    {"ceiling_rss", "ceiling_wall", "concurrent_children"}
)


def _sha256_file(path: str) -> str:
    return onnx_candidate.sha256_file(path)


def _remove_file_if_exists(path: str) -> None:
    try:
        if os.path.isfile(path) or os.path.islink(path):
            os.remove(path)
    except OSError:
        pass


def _write_text_atomic(path: str, text: str) -> None:
    parent = os.path.dirname(os.path.abspath(path))
    temp_path = os.path.join(
        parent, f".{os.path.basename(path)}.tmp-{os.getpid()}"
    )
    try:
        with open(temp_path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    finally:
        _remove_file_if_exists(temp_path)


def _write_run_log(out_dir: str, run_log: dict) -> None:
    path = os.path.join(out_dir, "run-log.json")
    text = json.dumps(run_log, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    _write_text_atomic(path, text)


def _output_hashes(out_dir: str) -> dict:
    hashes: dict[str, str] = {}
    for relative in (
        "store/manifest.json",
        "store/records.jsonl",
        "seen-results.json",
        "seen-query-vectors.jsonl",
    ):
        path = os.path.join(out_dir, relative)
        if os.path.isfile(path):
            hashes[relative] = _sha256_file(path)
    return hashes


def _default_resource_probe() -> dict:
    self_usage = resource.getrusage(resource.RUSAGE_SELF)
    child_usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return {
        "self_kib": int(self_usage.ru_maxrss),
        "children_kib": int(child_usage.ru_maxrss),
    }


def _probe_usage(
    resource_probe: Callable[[], dict] | None,
) -> tuple[int, bool]:
    """Return (peak_rss_bytes, child_started) from the usage probe."""
    probe = resource_probe if resource_probe is not None else _default_resource_probe
    usage = probe()
    if not isinstance(usage, dict):
        raise RuntimeError("resource probe must return a dict")
    self_kib = usage.get("self_kib", 0)
    child_kib = usage.get("children_kib", 0)
    if (
        isinstance(self_kib, bool)
        or not isinstance(self_kib, (int, float))
        or self_kib < 0
        or isinstance(child_kib, bool)
        or not isinstance(child_kib, (int, float))
        or child_kib < 0
    ):
        raise RuntimeError("resource probe returned invalid ru_maxrss values")
    child_started = child_kib > 0
    peak_kib = max(self_kib, child_kib) if child_started else self_kib
    return int(peak_kib * 1024), child_started


def _safe_runtime_info(embedder: Any) -> dict:
    if embedder is None:
        return {}
    method = getattr(embedder, "runtime_info", None)
    if not callable(method):
        return {}
    try:
        info = method()
    except Exception:
        return {}
    return info if isinstance(info, dict) else {}


def _verified_files_of(embedder: Any) -> list[dict]:
    if embedder is None:
        return []
    verified = getattr(embedder, "verified_files", None)
    if not isinstance(verified, list):
        return []
    result: list[dict] = []
    for entry in verified:
        if isinstance(entry, dict):
            result.append(dict(entry))
    return result


def _lookup_verified_sha(verified_files: list[dict], name: str) -> str | None:
    for entry in verified_files:
        if entry.get("path") == name and isinstance(entry.get("sha256"), str):
            return entry["sha256"]
    return None


def _embedder_info(embedder: Any, manifest: dict, verified: list[dict]) -> dict:
    weights_file = manifest["weights_file"]
    tokenizer_file = manifest["tokenizer_file"]
    weights_sha = getattr(embedder, "weights_sha256", None)
    if not isinstance(weights_sha, str):
        weights_sha = _lookup_verified_sha(verified, weights_file)
    if not isinstance(weights_sha, str):
        weights_sha = manifest["files"][weights_file].get("sha256")
    tokenizer_sha = getattr(embedder, "tokenizer_sha256", None)
    if not isinstance(tokenizer_sha, str):
        tokenizer_sha = _lookup_verified_sha(verified, tokenizer_file)
    if not isinstance(tokenizer_sha, str):
        tokenizer_sha = manifest["files"][tokenizer_file].get("sha256")
    return {
        "model_id": manifest["model_id"],
        "revision": manifest["revision"],
        "dim": manifest["dim"],
        "pooling": manifest["pooling"],
        "normalized": True,
        "tokenizer_sha256": tokenizer_sha,
        "weights_sha256": weights_sha,
        "max_tokens": manifest["max_tokens_limit"],
    }


class _RecordingQueryEmbedder:
    """Wrap an embedder and record the vectors returned for seen questions."""

    def __init__(self, inner: Any) -> None:
        self._inner = inner
        self.calls: list[tuple[str, list[float]]] = []

    def embed(self, text: str) -> list[float]:
        vector = self._inner.embed(text)
        copy = list(vector) if isinstance(vector, (list, tuple)) else vector
        if isinstance(text, str) and isinstance(copy, (list, tuple)):
            self.calls.append((text, list(copy)))
        return vector


def _seen_questions(seen_set: dict) -> list[dict]:
    if not isinstance(seen_set, dict):
        raise ValueError("seen set must be a JSON object")
    questions = seen_set.get("questions")
    if not isinstance(questions, list) or not questions:
        raise ValueError("seen set has no questions list")
    checked: list[dict] = []
    for index, question in enumerate(questions):
        if not isinstance(question, dict):
            raise ValueError(f"seen question {index} is not an object")
        if not isinstance(question.get("id"), str):
            raise ValueError(f"seen question {index} has no string id")
        if not isinstance(question.get("question"), str):
            raise ValueError(f"seen question {index} has no string question")
        checked.append(question)
    return checked


def _check_chunk_token_limits(
    embedder: Any, manifest: dict, records: list[dict]
) -> list[int]:
    """Enforce the limit on prefixed text and return unprefixed token counts.

    The pre-registered token limit applies to each chunk with its document
    prefix.  The store record's ``tokens`` field follows WP-3 semantics and
    counts the chunk's own paragraph text without any prefix.
    """
    limit = manifest["max_tokens_limit"]
    prefix = manifest["document_prefix"]
    counts: list[int] = []
    offenders: list[tuple[str, int]] = []
    for record in records:
        text = record.get("text")
        if not isinstance(text, str):
            raise ValueError(
                f"baseline record {record.get('id')!r} has no string text"
            )
        prefixed_count = embedder.count_tokens(prefix + text)
        if prefixed_count > limit:
            offenders.append((str(record.get("id")), prefixed_count))
            continue
        count = embedder.count_tokens(text)
        counts.append(count)
        if count > limit:
            offenders.append((str(record.get("id")), count))
    if offenders:
        details = ", ".join(f"{chunk_id} ({count})" for chunk_id, count in offenders)
        raise NotRun(
            "token_limit",
            f"token limit {limit} exceeded (with document prefix): {details}",
        )
    return counts


def _build_store_records(
    embedder: Any, baseline_records: list[dict], token_counts: list[int]
) -> list[dict]:
    records: list[dict] = []
    for baseline, count in zip(baseline_records, token_counts):
        if not isinstance(baseline, dict):
            raise ValueError("baseline record is not an object")
        record = {
            key: value
            for key, value in baseline.items()
            if key not in ("tokens", "vector")
        }
        # Keep the nested section dict independent of the baseline object.
        if isinstance(record.get("section"), dict):
            record["section"] = dict(record["section"])
        record["tokens"] = count
        record["vector"] = embedder.embed_document(record["text"])
        records.append(record)
    return records


def _build_meta(
    candidate: str,
    manifest: dict,
    manifest_file: str,
    store_manifest: dict,
    seen_set_obj: dict,
    embedder_info: dict,
) -> dict:
    return {
        "candidate": candidate,
        "model_id": manifest["model_id"],
        "revision": manifest["revision"],
        "manifest_sha256": _sha256_file(manifest_file),
        "dim": manifest["dim"],
        "pooling": manifest["pooling"],
        "normalized": True,
        "query_prefix": manifest["query_prefix"],
        "document_prefix": manifest["document_prefix"],
        "max_tokens_limit": manifest["max_tokens_limit"],
        "k": K,
        "display_k": DISPLAY_K,
        "similarity": "cosine",
        "tie_break": "id ascending",
        "store_records_sha256": store_manifest.get("records_sha256"),
        "embedder_weights_sha256": embedder_info.get("weights_sha256"),
        "embedder_tokenizer_sha256": embedder_info.get("tokenizer_sha256"),
        "test_set_id": seen_set_obj.get("test_set_id"),
        "test_set_question_count": len(seen_set_obj.get("questions", [])),
    }


def _build_run_log(
    *,
    candidate: str,
    out_dir: str,
    state: dict,
    start_time: float,
    clock: Callable[[], float],
    resource_probe: Callable[[], dict] | None,
    status: str,
    code: str | None,
    reason: str | None,
) -> dict:
    if "wall_seconds" in state and "peak_rss_bytes" in state:
        wall_seconds = state["wall_seconds"]
        peak_rss_bytes = state["peak_rss_bytes"]
    else:
        wall_seconds = max(0.0, float(clock() - start_time))
        peak_rss_bytes, _child = _probe_usage(resource_probe)
    info = state.get("runtime_info")
    if not isinstance(info, dict):
        info = _safe_runtime_info(state.get("embedder"))
    verified = state.get("verified_files")
    if not isinstance(verified, list):
        verified = _verified_files_of(state.get("embedder"))
    manifest = state.get("manifest")
    if not isinstance(manifest, dict):
        manifest = {}
    return {
        "format": RUN_LOG_FORMAT,
        "candidate": candidate,
        "manifest": state.get("manifest_file"),
        "model_id": manifest.get("model_id"),
        "revision": manifest.get("revision"),
        "status": status,
        "code": code,
        "reason": reason,
        "batch_size": info.get("batch_size"),
        "intra_op_num_threads": info.get("intra_op_num_threads"),
        "inter_op_num_threads": info.get("inter_op_num_threads"),
        "providers": info.get("providers"),
        "versions": info.get("versions", {}),
        "runtime_info": info,
        "peak_rss_bytes": peak_rss_bytes,
        "wall_seconds": wall_seconds,
        "verified_files": verified,
        "output_sha256": _output_hashes(out_dir),
    }


def _cleanup_created_outputs(out_dir: str, state: dict) -> None:
    store_dir = os.path.join(out_dir, "store")
    if state.get("wrote_store"):
        shutil.rmtree(store_dir, ignore_errors=True)
    if state.get("wrote_results"):
        _remove_file_if_exists(os.path.join(out_dir, "seen-results.json"))
    if state.get("wrote_vectors"):
        _remove_file_if_exists(os.path.join(out_dir, "seen-query-vectors.jsonl"))


def _rank_signature(question: dict) -> list[tuple] | None:
    ranking = question.get("ranking")
    if not isinstance(ranking, list):
        return None
    signature: list[tuple] = []
    for entry in ranking[:20]:
        if not isinstance(entry, dict):
            return None
        signature.append(
            (
                entry.get("rank"),
                entry.get("id"),
                entry.get("text_sha256"),
            )
        )
    return signature


def _compare_rankings(committed_results: Any, new_results: Any) -> list[str]:
    problems: list[str] = []
    if not isinstance(committed_results, dict) or not isinstance(new_results, dict):
        return ["results is not a JSON object"]
    committed_questions = committed_results.get("questions")
    new_questions = new_results.get("questions")
    if not isinstance(committed_questions, list) or not isinstance(new_questions, list):
        return ["results questions is not a list"]
    committed_ids = [
        q.get("id") if isinstance(q, dict) else None for q in committed_questions
    ]
    new_ids = [q.get("id") if isinstance(q, dict) else None for q in new_questions]
    if committed_ids != new_ids:
        problems.append(
            f"question ids/order differ: committed {committed_ids!r}, new {new_ids!r}"
        )
    committed_by_id = {
        q.get("id"): q
        for q in committed_questions
        if isinstance(q, dict) and isinstance(q.get("id"), str)
    }
    for question in new_questions:
        if not isinstance(question, dict):
            problems.append("new question is not an object")
            continue
        qid = question.get("id")
        committed = committed_by_id.get(qid)
        if committed is None:
            problems.append(f"{qid}: missing from committed seen-results.json")
            continue
        committed_signature = _rank_signature(committed)
        new_signature = _rank_signature(question)
        if new_signature is None:
            problems.append(f"{qid}: new ranking is malformed")
            continue
        if committed_signature is None:
            problems.append(f"{qid}: committed ranking is malformed")
            continue
        if committed_signature != new_signature:
            problems.append(
                f"{qid}: top-20 ranking differs: committed "
                f"{committed_signature!r}, new {new_signature!r}"
            )
    return problems


def _compare_outputs(
    committed_dir: str,
    new_records: list[dict],
    new_results: dict,
) -> tuple[list[str], list[str]]:
    """Return (printed_lines, failures); never writes into committed_dir."""
    lines: list[str] = []
    failures: list[str] = []

    committed_store = os.path.join(os.fspath(committed_dir), "store")
    committed_by_id: dict[str, dict] = {}
    committed_count = 0
    try:
        _manifest, committed_records = read_store(committed_store)
        committed_count = len(committed_records)
        for record in committed_records:
            if isinstance(record, dict) and isinstance(record.get("id"), str):
                committed_by_id[record["id"]] = record
    except Exception as exc:
        problems = [f"cannot read committed store {committed_store}: {exc}"]
        failures.extend(problems)
        lines.append("FAIL chunk vectors: " + "; ".join(problems))
    else:
        problems = []
        if len(new_records) != committed_count:
            problems.append(
                f"chunk count differs: committed {committed_count}, new {len(new_records)}"
            )
        new_ids = {record.get("id") for record in new_records}
        missing = sorted(
            cid for cid in committed_by_id if cid not in new_ids
        )
        extra = sorted(
            cid
            for cid in new_ids
            if isinstance(cid, str) and cid not in committed_by_id
        )
        if missing:
            problems.append(f"missing new chunk ids: {missing[:5]}")
        if extra:
            problems.append(f"unexpected new chunk ids: {extra[:5]}")
        min_cosine = 1.0
        checked = 0
        for record in new_records:
            cid = record.get("id")
            committed = committed_by_id.get(cid)
            if committed is None:
                continue
            try:
                cosine = vector_check.cosine(
                    record.get("vector"), committed.get("vector")
                )
            except Exception as exc:
                problems.append(f"{cid}: cosine failed: {exc}")
                continue
            checked += 1
            if cosine < min_cosine:
                min_cosine = cosine
            if cosine < COMPARE_COSINE_MIN:
                problems.append(
                    f"{cid}: cosine {cosine:.9g} below {COMPARE_COSINE_MIN}"
                )
        if problems:
            failures.extend(problems)
            detail = "; ".join(problems[:5])
            if len(problems) > 5:
                detail += f" (+{len(problems) - 5} more)"
            lines.append("FAIL chunk vectors: " + detail)
        else:
            lines.append(
                f"PASS chunk vectors: {checked} chunks, min cosine "
                f"{min_cosine:.9g} >= {COMPARE_COSINE_MIN}"
            )

    committed_results_path = os.path.join(
        os.fspath(committed_dir), "seen-results.json"
    )
    try:
        with open(committed_results_path, "r", encoding="utf-8") as handle:
            committed_results = json.load(handle)
    except Exception as exc:
        problems = [f"cannot read committed seen-results.json: {exc}"]
        failures.extend(problems)
        lines.append("FAIL seen ranking: " + "; ".join(problems))
    else:
        problems = _compare_rankings(committed_results, new_results)
        if problems:
            failures.extend(problems)
            detail = "; ".join(problems[:5])
            if len(problems) > 5:
                detail += f" (+{len(problems) - 5} more)"
            lines.append("FAIL seen ranking: " + detail)
        else:
            question_count = len(
                committed_results.get("questions", [])
                if isinstance(committed_results, dict)
                else []
            )
            lines.append(
                f"PASS seen ranking: {question_count} questions top-20 rankings identical"
            )
    return lines, failures


def _execute(
    args: argparse.Namespace,
    out_dir: str,
    start_time: float,
    clock: Callable[[], float],
    state: dict,
    *,
    embedder_factory: Callable[[dict, str], Any] | None,
    pre_run_checker: Callable[[dict, str, list[str]], None] | None,
    baseline_store_dir: str | None,
    seen_set_override: dict | None,
    resource_probe: Callable[[], dict] | None,
    session_factory: Callable[..., Any] | None,
    tokenizer_factory: Callable[[str], Any] | None,
    comparison_tokenizer_factory: Callable[[str], Any] | None,
) -> int:
    candidate = args.candidate
    model_dir = os.fspath(args.model_dir)
    manifest_file = (
        os.fspath(args.manifest)
        if getattr(args, "manifest", None)
        else os.path.join(MANIFESTS_DIR, CANDIDATE_MANIFESTS[candidate])
    )
    manifest = onnx_candidate.load_manifest(manifest_file)
    state["manifest"] = manifest
    state["manifest_file"] = manifest_file

    baseline_dir = (
        os.fspath(baseline_store_dir)
        if baseline_store_dir is not None
        else DEFAULT_BASELINE_STORE
    )
    _baseline_manifest, baseline_records = read_store(baseline_dir)
    chunk_texts: list[str] = []
    for record in baseline_records:
        if not isinstance(record, dict) or not isinstance(record.get("text"), str):
            raise ValueError("baseline store has a record without string text")
        chunk_texts.append(record["text"])

    seen_set_obj = (
        seen_set_override
        if seen_set_override is not None
        else seen_set_lib.load_seen_set(_LAB_DIR)
    )
    seen_questions = _seen_questions(seen_set_obj)
    question_texts = [question["question"] for question in seen_questions]

    if embedder_factory is not None:
        embedder = embedder_factory(manifest, model_dir)
    else:
        embedder = onnx_candidate.load_candidate(
            manifest_file, model_dir, verify_hashes=True
        )
    state["embedder"] = embedder
    state["verified_files"] = _verified_files_of(embedder)

    if pre_run_checker is not None:
        pre_run_checker(manifest, model_dir, chunk_texts + question_texts)
    else:
        existing_session = getattr(embedder, "session", None)
        onnx_candidate.check_pre_run(
            manifest,
            model_dir,
            chunk_texts + question_texts,
            session=existing_session,
            session_factory=session_factory,
            tokenizer_factory=tokenizer_factory,
            comparison_tokenizer_factory=comparison_tokenizer_factory,
        )

    token_counts = _check_chunk_token_limits(embedder, manifest, baseline_records)
    onnx_candidate.check_pooled_outputs(embedder, chunk_texts)
    new_records = _build_store_records(embedder, baseline_records, token_counts)

    verified = _verified_files_of(embedder)
    embedder_info = _embedder_info(embedder, manifest, verified)
    out_store_dir = os.path.join(out_dir, "store")
    store_manifest = write_store(out_store_dir, new_records, embedder_info)
    state["wrote_store"] = True

    query_adapter = embedder.query_adapter()
    recorder = _RecordingQueryEmbedder(query_adapter)
    retriever = Retriever(new_records, recorder)
    meta = _build_meta(
        candidate,
        manifest,
        manifest_file,
        store_manifest,
        seen_set_obj,
        embedder_info,
    )
    results = heldout.evaluate_set(
        seen_set_obj,
        retriever,
        seen_set_lib.store_corpus_hashes(new_records),
        k=K,
        display_k=DISPLAY_K,
        meta=meta,
    )

    recorded_vectors: dict[str, list[float]] = {}
    for text, vector in recorder.calls:
        recorded_vectors[text] = list(vector)
    query_items: list[tuple[str, str, list[float]]] = []
    for question in seen_questions:
        qid = question["id"]
        text = question["question"]
        vector = recorded_vectors.get(text)
        if vector is None:
            # Retriever skips embedding for blank questions; embed directly so
            # the query-vector file still has one entry per seen question.
            vector = list(query_adapter.embed(text))
            recorded_vectors[text] = vector
        query_items.append((qid, text, vector))

    results_path = os.path.join(out_dir, "seen-results.json")
    _write_text_atomic(results_path, harness.dump_results(results))
    state["wrote_results"] = True
    vectors_path = os.path.join(out_dir, "seen-query-vectors.jsonl")
    write_query_vectors(vectors_path, query_items)
    state["wrote_vectors"] = True

    runtime_info = embedder.runtime_info()
    if not isinstance(runtime_info, dict):
        raise RuntimeError("embedder.runtime_info() must return a dict")
    state["runtime_info"] = runtime_info
    state["verified_files"] = verified

    wall_end = clock()
    wall_seconds = max(0.0, float(wall_end - start_time))
    peak_rss_bytes, child_started = _probe_usage(resource_probe)
    state["wall_seconds"] = wall_seconds
    state["peak_rss_bytes"] = peak_rss_bytes

    onnx_candidate.check_ceilings(peak_rss_bytes, wall_seconds, child_started)

    run_log = _build_run_log(
        candidate=candidate,
        out_dir=out_dir,
        state=state,
        start_time=start_time,
        clock=clock,
        resource_probe=resource_probe,
        status="RAN",
        code=None,
        reason=None,
    )
    _write_run_log(out_dir, run_log)

    if args.compare is not None:
        lines, failures = _compare_outputs(
            args.compare, new_records, results
        )
        for line in lines:
            print(line)
        return 1 if failures else 0
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="regenerate.py",
        description="Pre-registered regenerate command for candidate d1/d2.",
    )
    parser.add_argument(
        "--candidate",
        required=True,
        choices=sorted(CANDIDATE_MANIFESTS),
        help="candidate code (d1 or d2)",
    )
    parser.add_argument("--model-dir", required=True, help="candidate model directory")
    parser.add_argument("--out", required=True, help="output directory for the run")
    parser.add_argument(
        "--compare",
        default=None,
        help="Examiner mode: compare with a committed candidate directory",
    )
    parser.add_argument(
        "--manifest",
        default=None,
        help="optional manifest path override (test seam)",
    )
    return parser


def main(
    argv: list[str] | None = None,
    *,
    embedder_factory: Callable[[dict, str], Any] | None = None,
    pre_run_checker: Callable[[dict, str, list[str]], None] | None = None,
    baseline_store_dir: str | None = None,
    seen_set: dict | None = None,
    resource_probe: Callable[[], dict] | None = None,
    wall_clock: Callable[[], float] | None = None,
    session_factory: Callable[..., Any] | None = None,
    tokenizer_factory: Callable[[str], Any] | None = None,
    comparison_tokenizer_factory: Callable[[str], Any] | None = None,
) -> int:
    clock = wall_clock if wall_clock is not None else time.monotonic
    start_time = clock()
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 2

    out_dir = os.fspath(args.out)
    stale_names = (
        "store",
        "seen-results.json",
        "seen-query-vectors.jsonl",
        "run-log.json",
    )
    try:
        if args.compare is not None:
            # Examiner mode writes into a new or empty directory only.
            if os.path.lexists(out_dir):
                if not os.path.isdir(out_dir):
                    print(
                        f"USAGE: --compare requires a new or empty --out "
                        f"directory: {out_dir}",
                        file=sys.stderr,
                    )
                    return 2
                try:
                    nonempty = bool(os.listdir(out_dir))
                except OSError as exc:
                    raise RuntimeError(
                        f"cannot inspect output directory {out_dir}: {exc}"
                    ) from exc
                if nonempty:
                    print(
                        f"USAGE: --compare requires a new or empty --out "
                        f"directory: {out_dir}",
                        file=sys.stderr,
                    )
                    return 2
        else:
            # A crashed earlier run may have left partial outputs behind; never
            # overwrite or mix with them.  The integrator decides.
            stale = [
                name
                for name in stale_names
                if os.path.lexists(os.path.join(out_dir, name))
            ]
            if stale:
                print(
                    f"REFUSAL: output directory already contains stale "
                    f"output(s) {', '.join(stale)}: {out_dir}",
                    file=sys.stderr,
                )
                return 5
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as exc:
            raise RuntimeError(f"cannot create output directory {out_dir}: {exc}") from exc
        if not os.path.isdir(out_dir):
            raise RuntimeError(f"output path is not a directory: {out_dir}")

        state: dict = {}
        try:
            return _execute(
                args,
                out_dir,
                start_time,
                clock,
                state,
                embedder_factory=embedder_factory,
                pre_run_checker=pre_run_checker,
                baseline_store_dir=baseline_store_dir,
                seen_set_override=seen_set,
                resource_probe=resource_probe,
                session_factory=session_factory,
                tokenizer_factory=tokenizer_factory,
                comparison_tokenizer_factory=comparison_tokenizer_factory,
            )
        except NotRun as exc:
            # Post-run ceiling violations keep what they already wrote; every
            # other NOT RUN writes only the run-log and no store/results.
            if exc.code not in CEILING_CODES:
                _cleanup_created_outputs(out_dir, state)
            run_log = _build_run_log(
                candidate=args.candidate,
                out_dir=out_dir,
                state=state,
                start_time=start_time,
                clock=clock,
                resource_probe=resource_probe,
                status="NOT_RUN",
                code=exc.code,
                reason=exc.reason,
            )
            _write_run_log(out_dir, run_log)
            print(f"NOT RUN [{exc.code}]: {exc.reason}", file=sys.stderr)
            return 6
    except Exception:
        traceback.print_exc(file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
