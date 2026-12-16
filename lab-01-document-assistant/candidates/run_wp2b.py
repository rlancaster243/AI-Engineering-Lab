#!/usr/bin/env python3
"""WP-2b driver: MRG-50 re-chunk, store build and the one scored run of retriever c.

Implements docs/engineering/wp2b-preregistration.md (sections 2 to 4, 8 and 10,
DEV-34, DEV-35). New step code; the WP-4c drivers (run_step4.py, run_step5.py),
eval/heldout.py and the text-sha256 gold matching path are not changed.

Commands (run from any directory):
  python3 run_wp2b.py parity
      Line-range gold equals sha256 gold on the committed 151 WP-2 chunks for
      all 76 scored questions (46 seen and 30 fresh). Exit 0 if equal.
  python3 run_wp2b.py rechunk --model-dir DIR [--out OUT]
      Regenerate the WP-2 chunks (must equal the committed output), apply
      MRG-50, check every scored gold maps to exactly one unit (stops before
      embedding otherwise), embed the units with the pinned jina model and
      write the units file, the store and a run log.
  python3 run_wp2b.py score --model-dir DIR [--out OUT]
      THE one scored run: retriever c (jina dense + BM25, RRF constant 60),
      k = 4, display 20, on the MRG-50 store for fresh F01-F30 and seen-46.
      Refuses a non-empty output directory; writes a started marker and the
      run log before any model call, and updates the run log during the run.
  python3 run_wp2b.py check [--out OUT]
      Offline (no model): re-rank from the committed query vectors and store
      and compare every committed number and file hash.

Gold matching (section 4): a unit is the gold unit when it comes from the
gold's file and unit.line_start <= gold.line_start and gold.line_end <=
unit.line_end. Exactly one unit must match for every scored question.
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
from fractions import Fraction
from typing import Any

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB_DIR = os.path.dirname(_HERE)
for _subpath in (
    _HERE,
    os.path.join(_LAB_DIR, "chunker"),
    os.path.join(_LAB_DIR, "store"),
    os.path.join(_LAB_DIR, "embedder"),
    os.path.join(_LAB_DIR, "retriever"),
):
    if _subpath not in sys.path:
        sys.path.insert(0, _subpath)

import chunker  # noqa: E402
import mrg50  # noqa: E402
import seen_set  # noqa: E402
from fusion import RrfRetriever  # noqa: E402
from lexical import Bm25Retriever  # noqa: E402
from retriever import Retriever  # noqa: E402
from store import read_store, write_store  # noqa: E402

K = 4
DISPLAY_K = 20
RRF_CONSTANT = 60
SOURCE_NAME = "lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt"
SOURCE_ID = "pg43-chapters-1-5"
CORPUS_PATH = os.path.join(_LAB_DIR, "tests", "corpus", "pg43-chapters-1-5.txt")
WP2_CHUNKS = os.path.join(_LAB_DIR, "chunker", "output", "pg43-chapters-1-5.chunks.jsonl")
WP2_STORE = os.path.join(_LAB_DIR, "store", "output", "pg43-chapters-1-5.store")
MANIFEST = os.path.join(_LAB_DIR, "embedder", "model-manifest.json")
WP4C_C_SEEN = os.path.join(_HERE, "output", "step4", "c.seen-results.json")
WP4C_C_FRESH = os.path.join(_HERE, "output", "step5", "c.fresh-results.json")
WP4C_SEEN_VECTORS = os.path.join(_HERE, "output", "step4", "a.seen-query-vectors.jsonl")
WP4C_FRESH_VECTORS = os.path.join(_HERE, "output", "step5", "c.fresh-query-vectors.jsonl")
DEFAULT_OUT = os.path.join(_HERE, "output", "wp2b")
QUERY_VECTOR_COSINE_MIN = 0.99999
RUN_LOG_FORMAT = "lab01-wp2b-runlog/1"
RESULTS_FORMAT = "lab01-wp2b-results/1"


class DriverError(Exception):
    """A refused or failed step; the message says why."""


# ---------------------------------------------------------------- utilities

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as handle:
        return sha256_bytes(handle.read())


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n"


def write_atomic(path: str, text: str) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def round9(value: float) -> float:
    return float(f"{value:.9g}")


def git_head(start: str = _LAB_DIR) -> str | None:
    """Read the git head commit from the files under .git, without a child process."""
    directory = os.path.abspath(start)
    while True:
        dot_git = os.path.join(directory, ".git")
        if os.path.exists(dot_git):
            break
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent
    try:
        if os.path.isfile(dot_git):
            with open(dot_git, encoding="utf-8") as handle:
                git_dir = handle.read().strip().split("gitdir:", 1)[1].strip()
        else:
            git_dir = dot_git
        common = git_dir
        common_file = os.path.join(git_dir, "commondir")
        if os.path.isfile(common_file):
            with open(common_file, encoding="utf-8") as handle:
                common = os.path.normpath(os.path.join(git_dir, handle.read().strip()))
        with open(os.path.join(git_dir, "HEAD"), encoding="utf-8") as handle:
            head = handle.read().strip()
        if not head.startswith("ref:"):
            return head
        ref = head.split(":", 1)[1].strip()
        for base in (git_dir, common):
            ref_path = os.path.join(base, ref)
            if os.path.isfile(ref_path):
                with open(ref_path, encoding="utf-8") as handle:
                    return handle.read().strip()
        packed = os.path.join(common, "packed-refs")
        if os.path.isfile(packed):
            with open(packed, encoding="utf-8") as handle:
                for line in handle:
                    parts = line.strip().split(" ")
                    if len(parts) == 2 and parts[1] == ref:
                        return parts[0]
    except (OSError, IndexError):
        return None
    return None


def peak_rss() -> dict:
    self_bytes = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024
    child_bytes = int(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) * 1024
    return {
        "peak_rss_bytes": max(self_bytes, child_bytes),
        "rusage_self_bytes": self_bytes,
        "rusage_children_bytes": child_bytes,
        "children_started": child_bytes > 0,
    }


def package_versions() -> dict:
    versions = {}
    for name in ("onnxruntime", "tokenizers", "numpy"):
        try:
            module = __import__(name)
            versions[name] = getattr(module, "__version__", None)
        except ImportError:
            versions[name] = None
    return versions


# ---------------------------------------------------------------- questions

def load_questions(lab_dir: str = _LAB_DIR) -> list[dict]:
    """Return the 76 scored questions: seen-46 (Q01-Q16, H01-H30) then F01-F30.

    The three files are sha256-verified by seen_set before parsing. Each item:
    {"id", "set" ("seen" or "fresh"), "question", "gold"}.
    """
    seen = seen_set.load_seen_set(lab_dir)["questions"]
    fresh = seen_set.load_fresh_set(lab_dir)["questions"]
    items = []
    for label, questions in (("seen", seen), ("fresh", fresh)):
        for question in questions:
            if not question.get("answerable", True):
                continue
            items.append({
                "id": question["id"],
                "set": label,
                "question": question["question"],
                "gold": question["gold_passage"],
            })
    ids = [item["id"] for item in items]
    if len(items) != 76 or len(set(ids)) != 76:
        raise DriverError(f"expected 76 distinct scored questions, got {len(items)}")
    return items


def set_members(items: list[dict]) -> dict[str, list[str]]:
    seen_ids = [i["id"] for i in items if i["set"] == "seen"]
    return {
        "fresh30": [i["id"] for i in items if i["set"] == "fresh"],
        "seen46": seen_ids,
        "heldout30": [q for q in seen_ids if q.startswith("H")],
        "q16": [q for q in seen_ids if q.startswith("Q")],
    }


# ---------------------------------------------------------------- gold matching

def line_range_gold(units: list[dict], gold: dict) -> list[str]:
    """Ids of the units that contain the gold's line range (same source file)."""
    return [
        unit["id"]
        for unit in units
        if unit["source"] == gold["file"]
        and unit["line_start"] <= gold["line_start"]
        and gold["line_end"] <= unit["line_end"]
    ]


def sha256_gold(chunks: list[dict], gold: dict) -> list[str]:
    """Ids of the chunks whose text sha256 equals the gold text's (WP-4c path)."""
    digest = sha256_bytes(gold["text"].encode("utf-8"))
    return [chunk["id"] for chunk in chunks if chunk["text_sha256"] == digest]


def parity_problems(chunks: list[dict], items: list[dict]) -> list[str]:
    problems = []
    for item in items:
        by_range = line_range_gold(chunks, item["gold"])
        by_hash = sha256_gold(chunks, item["gold"])
        if len(by_range) != 1 or by_range != by_hash:
            problems.append(f"{item['id']}: line range {by_range} vs sha256 {by_hash}")
    return problems


def gold_map(units: list[dict], items: list[dict]) -> dict[str, str]:
    mapping, problems = {}, []
    for item in items:
        found = line_range_gold(units, item["gold"])
        if len(found) != 1:
            problems.append(f"{item['id']}: {len(found)} matching units {found}")
        else:
            mapping[item["id"]] = found[0]
    if problems:
        raise DriverError("gold mapping is not one-to-one: " + "; ".join(problems))
    return mapping


def read_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


# ---------------------------------------------------------------- scoring

def tally(rows: list[dict], ids: list[str]) -> dict:
    by_id = {row["id"]: row for row in rows}
    selected = [by_id[i] for i in ids]
    hits = sum(1 for row in selected if row["hit"])
    rr = sum((Fraction(1, row["gold_rank"]) for row in selected if row["gold_rank"]), Fraction(0))
    mrr = rr / len(selected)
    words = Fraction(sum(row["words_top4"] for row in selected), len(selected))
    return {
        "n": len(selected),
        "hits": hits,
        "hit_rate": round9(hits / len(selected)),
        "mrr_fraction": f"{mrr.numerator}/{mrr.denominator}",
        "mrr": round9(float(mrr)),
        "mean_words_top4": round9(float(words)),
    }


def rank_rows(retriever: Any, items: list[dict], gold_ids: dict[str, str], words: dict[str, int]) -> list[dict]:
    rows = []
    for item in items:
        hits = retriever.retrieve(item["question"], k=DISPLAY_K)
        ranking = [
            {"rank": hit["rank"], "id": hit["id"], "score": hit["score"], "own_score": hit["own_score"]}
            for hit in hits
        ]
        gold_id = gold_ids[item["id"]]
        display = next((h["rank"] for h in ranking if h["id"] == gold_id), None)
        gold_rank = display if display is not None and display <= K else None
        rows.append({
            "id": item["id"],
            "set": item["set"],
            "question": item["question"],
            "gold": {
                "line_start": item["gold"]["line_start"],
                "line_end": item["gold"]["line_end"],
                "text_sha256": sha256_bytes(item["gold"]["text"].encode("utf-8")),
                "unit_id": gold_id,
            },
            "ranking": ranking,
            "gold_rank": gold_rank,
            "gold_rank_display": display,
            "hit": gold_rank is not None,
            "words_top4": sum(words[h["id"]] for h in ranking[:K]),
        })
    return rows


class MapEmbedder:
    """Returns recorded query vectors by question text (no model)."""

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self._vectors = vectors

    def embed(self, text: str) -> list[float]:
        return list(self._vectors[text])


def build_retriever_c(records: list[dict], vectors: dict[str, list[float]]) -> RrfRetriever:
    dense = Retriever(records, MapEmbedder(vectors))
    lexical = Bm25Retriever(records)
    return RrfRetriever(dense, lexical, constant=RRF_CONSTANT)


def wp2_budget(items: list[dict]) -> dict:
    """Context budget of retriever c on the 151-chunk WP-2 store, from the committed WP-4c results."""
    _manifest, records = read_store(WP2_STORE)
    words = {r["id"]: r["word_count"] for r in records}
    rows = []
    for path in (WP4C_C_SEEN, WP4C_C_FRESH):
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        for q in data["questions"]:
            rows.append({
                "id": q["id"],
                "hit": q["hit"],
                "gold_rank": q["gold_rank"],
                "words_top4": sum(words[h["id"]] for h in q["ranking"][:K]),
            })
    members = set_members(items)
    return {
        "store": "WP-2 paragraph store (151 chunks)",
        "store_records_sha256": sha256_file(os.path.join(WP2_STORE, "records.jsonl")),
        "n_units": len(records),
        "chance_rate_4_over_n": f"4/{len(records)}",
        "chance_rate": round9(4 / len(records)),
        "sets": {name: tally(rows, ids) for name, ids in members.items()},
    }


def mrg50_budget(records: list[dict], rows: list[dict], items: list[dict], store_dir: str) -> dict:
    members = set_members(items)
    return {
        "store": "MRG-50 store",
        "store_records_sha256": sha256_file(os.path.join(store_dir, "records.jsonl")),
        "n_units": len(records),
        "chance_rate_4_over_n": f"4/{len(records)}",
        "chance_rate": round9(4 / len(records)),
        "sets": {name: tally(rows, ids) for name, ids in members.items()},
    }


def render_vectors(items: list[dict], vectors: dict[str, list[float]]) -> str:
    lines = []
    for item in items:
        lines.append(json.dumps({
            "id": item["id"],
            "question": item["question"],
            "question_sha256": sha256_bytes(item["question"].encode("utf-8")),
            "vector": vectors[item["question"]],
        }, ensure_ascii=False, sort_keys=True))
    return "\n".join(lines) + "\n"


def recorded_vectors(path: str) -> dict[str, list[float]]:
    return {row["question"]: row["vector"] for row in read_jsonl(path)}


def cosine(a: list[float], b: list[float]) -> float:
    dot = math.fsum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(math.fsum(x * x for x in a)) * math.sqrt(math.fsum(y * y for y in b)))


def render_tally(results: dict, budgets: dict) -> str:
    out = ["WP-2b scored run: retriever c on MRG-50 units, k=4, display 20", ""]
    for name in ("fresh30", "seen46", "heldout30", "q16"):
        t = results["tallies"][name]
        out.append(f"{name}: hits {t['hits']}/{t['n']} MRR@4 {t['mrr_fraction']} = {t['mrr']} mean words top-4 {t['mean_words_top4']}")
    out.append("")
    for key in ("wp2", "mrg50"):
        b = budgets[key]
        out.append(f"{b['store']}: N = {b['n_units']}, chance 4/N = {b['chance_rate_4_over_n']} = {b['chance_rate']}")
        for name in ("fresh30", "seen46", "heldout30", "q16"):
            t = b["sets"][name]
            out.append(f"  {name}: hits {t['hits']}/{t['n']} mean words top-4 {t['mean_words_top4']}")
    out.append("")
    for row in results["questions"]:
        out.append(
            f"{row['id']}: {'HIT' if row['hit'] else 'MISS'} gold_rank={row['gold_rank'] or '-'} "
            f"gold_rank_display={row['gold_rank_display'] or '-'} gold={row['gold']['unit_id']} words_top4={row['words_top4']}"
        )
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- embedder

def make_embedder(model_dir: str) -> Any:
    from embedder import LocalOnnxEmbedder
    return LocalOnnxEmbedder(model_dir, manifest_path=MANIFEST)


class RecordingSession:
    """Proxy that records the batch size of every real input_ids feed."""

    def __init__(self, session: Any) -> None:
        self._wrapped = session
        self.batch_sizes: list[int] = []

    def run(self, output_names: Any, feeds: Any) -> Any:
        shape = getattr(feeds["input_ids"], "shape", None)
        self.batch_sizes.append(int(shape[0]))
        return self._wrapped.run(output_names, feeds)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._wrapped, name)


def wrap_session(embedder_obj: Any) -> RecordingSession:
    session = RecordingSession(embedder_obj._session)
    embedder_obj._session = session
    return session


def runtime_readback(session: RecordingSession) -> dict:
    if not session.batch_sizes:
        raise DriverError("no session.run call was observed; cannot read back the batch size")
    options = session.get_session_options()
    batch_sizes = sorted(set(session.batch_sizes))
    info = {
        "batch_size": session.batch_sizes[0],
        "batch_sizes_observed": batch_sizes,
        "intra_op_num_threads": options.intra_op_num_threads,
        "inter_op_num_threads": options.inter_op_num_threads,
        "providers": list(session.get_providers()),
        "session_run_calls": len(session.batch_sizes),
    }
    if batch_sizes != [1] or info["intra_op_num_threads"] != 1 or info["inter_op_num_threads"] != 1:
        raise DriverError(f"run pins violated: {info}")
    if info["providers"] != ["CPUExecutionProvider"]:
        raise DriverError(f"execution provider is not CPU only: {info['providers']}")
    return info


def model_inputs(model_dir: str, embedder_obj: Any) -> dict:
    info = embedder_obj.info()
    return {
        "model_dir": os.path.basename(os.path.normpath(model_dir)),
        "model_id": info["model_id"],
        "revision": info["revision"],
        "weights_sha256": info["weights_sha256"],
        "tokenizer_sha256": info["tokenizer_sha256"],
        "manifest_sha256": sha256_file(MANIFEST),
    }


def test_set_hashes(lab_dir: str = _LAB_DIR) -> dict:
    return {
        name: sha256_file(os.path.join(lab_dir, "tests", name))
        for name in ("test-set.json", "test-set-heldout.json", "test-set-fresh.json")
    }


def output_hashes(out_dir: str, names: list[str]) -> dict:
    return {name: sha256_file(os.path.join(out_dir, name)) for name in names}


# ---------------------------------------------------------------- commands

def cmd_parity(_args: argparse.Namespace) -> int:
    chunks = read_jsonl(WP2_CHUNKS)
    items = load_questions()
    problems = parity_problems(chunks, items)
    for problem in problems:
        print(f"PARITY MISMATCH {problem}")
    print(f"parity: {len(items) - len(problems)}/{len(items)} questions, line-range gold == sha256 gold on {len(chunks)} WP-2 chunks")
    return 1 if problems else 0


def _wp2_chunks_regenerated() -> list[dict]:
    chunks, _skipped, dropped = chunker.chunk_file(CORPUS_PATH, source_name=SOURCE_NAME, source_id=SOURCE_ID)
    if dropped:
        raise DriverError("the WP-2 chunker dropped chunks")
    committed = read_jsonl(WP2_CHUNKS)
    if chunks != committed:
        raise DriverError("regenerated WP-2 chunks differ from the committed chunk output")
    return chunks


def cmd_rechunk(args: argparse.Namespace) -> int:
    start = time.monotonic()
    out = args.out
    store_dir = os.path.join(out, "mrg50.store")
    units_path = os.path.join(out, "mrg50.units.jsonl")
    log_path = os.path.join(out, "rechunk-run-log.json")
    if os.path.exists(log_path) or os.path.exists(store_dir) or os.path.exists(units_path):
        raise DriverError(f"refusing: rechunk outputs already exist under {out}")
    os.makedirs(out, exist_ok=True)
    log = {
        "format": RUN_LOG_FORMAT,
        "command": "rechunk",
        "status": "STARTED",
        "rule": mrg50.RULE,
        "min_words": mrg50.MIN_WORDS,
        "git_head": git_head(),
        "inputs": {
            "corpus_sha256": sha256_file(CORPUS_PATH),
            "wp2_chunks_sha256": sha256_file(WP2_CHUNKS),
            "test_sets_sha256": test_set_hashes(),
        },
        "versions": package_versions(),
    }
    write_atomic(log_path, dumps(log))

    chunks = _wp2_chunks_regenerated()
    items = load_questions()
    problems = parity_problems(chunks, items)
    if problems:
        raise DriverError("parity failed: " + "; ".join(problems))
    with open(CORPUS_PATH, "r", encoding="utf-8", errors="strict", newline="") as handle:
        lines = chunker.split_lines(handle.read())
    units, joins_equal = mrg50.build_units(chunks, lines)
    mapping = gold_map(units, items)
    with open(units_path, "w", encoding="utf-8", newline="\n") as handle:
        for unit in units:
            handle.write(json.dumps(unit, ensure_ascii=False, sort_keys=True) + "\n")
    log.update({
        "units": len(units),
        "blank_line_join_equal": joins_equal,
        "gold_units": mapping,
        "stage": "units written, embedding",
    })
    write_atomic(log_path, dumps(log))

    embedder_obj = make_embedder(args.model_dir)
    session = wrap_session(embedder_obj)
    log["inputs"]["model"] = model_inputs(args.model_dir, embedder_obj)
    records = []
    for unit in units:
        record = {key: value for key, value in unit.items() if key != "member_ordinals"}
        record["tokens"] = embedder_obj.count_tokens(unit["text"])
        record["vector"] = embedder_obj.embed(unit["text"])
        records.append(record)
    log["runtime"] = runtime_readback(session)
    write_store(store_dir, records, embedder_obj.info())
    log.update(peak_rss())
    log["wall_seconds"] = round(time.monotonic() - start, 6)
    log["outputs_sha256"] = {
        "mrg50.units.jsonl": sha256_file(units_path),
        "mrg50.store/records.jsonl": sha256_file(os.path.join(store_dir, "records.jsonl")),
        "mrg50.store/manifest.json": sha256_file(os.path.join(store_dir, "manifest.json")),
    }
    log["status"] = "RAN"
    log.pop("stage", None)
    write_atomic(log_path, dumps(log))
    print(f"rechunk: {len(units)} MRG-50 units, store written, run log {log_path}")
    return 0


def _score_outputs(out_dir: str) -> dict[str, str]:
    return {
        "started": os.path.join(out_dir, "started.json"),
        "log": os.path.join(out_dir, "run-log.json"),
        "vectors": os.path.join(out_dir, "query-vectors.jsonl"),
        "results": os.path.join(out_dir, "results.json"),
        "budget": os.path.join(out_dir, "context-budget.json"),
        "tally": os.path.join(out_dir, "tally.txt"),
    }


def compute(records: list[dict], items: list[dict], vectors: dict[str, list[float]], store_dir: str) -> tuple[dict, dict]:
    units = [{k: v for k, v in r.items() if k != "vector"} for r in records]
    mapping = gold_map(units, items)
    words = {r["id"]: r["word_count"] for r in records}
    retriever_c = build_retriever_c(records, vectors)
    rows = rank_rows(retriever_c, items, mapping, words)
    members = set_members(items)
    results = {
        "format": RESULTS_FORMAT,
        "retriever": "c: jina-v2-small-en 44e7d1d6 dense + BM25 (k1 1.2, b 0.75), RRF constant 60",
        "k": K,
        "display_k": DISPLAY_K,
        "store_records_sha256": sha256_file(os.path.join(store_dir, "records.jsonl")),
        "questions": rows,
        "tallies": {name: tally(rows, ids) for name, ids in members.items()},
    }
    budgets = {"wp2": wp2_budget(items), "mrg50": mrg50_budget(records, rows, items, store_dir)}
    return results, budgets


def cmd_score(args: argparse.Namespace) -> int:
    start = time.monotonic()
    out = os.path.join(args.out, "score")
    store_dir = os.path.join(args.out, "mrg50.store")
    paths = _score_outputs(out)
    if os.path.exists(out) and os.listdir(out):
        raise DriverError(f"refusing: {out} is not empty (the scored run is once only)")
    os.makedirs(out, exist_ok=True)
    write_atomic(paths["started"], dumps({"command": "score", "git_head": git_head(), "started_unix": time.time()}))
    log = {
        "format": RUN_LOG_FORMAT,
        "command": "score",
        "status": "STARTED",
        "git_head": git_head(),
        "retriever": "c",
        "k": K,
        "rrf_constant": RRF_CONSTANT,
        "inputs": {
            "test_sets_sha256": test_set_hashes(),
            "mrg50_store_records_sha256": sha256_file(os.path.join(store_dir, "records.jsonl")),
            "mrg50_store_manifest_sha256": sha256_file(os.path.join(store_dir, "manifest.json")),
            "mrg50_units_sha256": sha256_file(os.path.join(args.out, "mrg50.units.jsonl")),
            "wp2_store_records_sha256": sha256_file(os.path.join(WP2_STORE, "records.jsonl")),
            "wp4c_c_seen_results_sha256": sha256_file(WP4C_C_SEEN),
            "wp4c_c_fresh_results_sha256": sha256_file(WP4C_C_FRESH),
        },
        "versions": package_versions(),
    }
    write_atomic(paths["log"], dumps(log))

    items = load_questions()
    _manifest, records = read_store(store_dir)
    embedder_obj = make_embedder(args.model_dir)
    session = wrap_session(embedder_obj)
    log["inputs"]["model"] = model_inputs(args.model_dir, embedder_obj)
    vectors = {}
    for item in items:
        vectors[item["question"]] = [round9(x) for x in embedder_obj.embed(item["question"])]
    log["runtime"] = runtime_readback(session)
    log["stage"] = "queries embedded"
    write_atomic(paths["log"], dumps(log))

    recorded = recorded_vectors(WP4C_SEEN_VECTORS)
    recorded.update(recorded_vectors(WP4C_FRESH_VECTORS))
    worst = min(cosine(vectors[i["question"]], recorded[i["question"]]) for i in items)
    log["query_vectors_min_cosine_vs_wp4c"] = round9(worst)
    if worst < QUERY_VECTOR_COSINE_MIN:
        write_atomic(paths["log"], dumps(log))
        raise DriverError(f"query vectors differ from the recorded WP-4c vectors (min cosine {worst})")

    write_atomic(paths["vectors"], render_vectors(items, vectors))
    results, budgets = compute(records, items, vectors, store_dir)
    write_atomic(paths["results"], dumps(results))
    write_atomic(paths["budget"], dumps(budgets))
    write_atomic(paths["tally"], render_tally(results, budgets))
    log.update(peak_rss())
    log["wall_seconds"] = round(time.monotonic() - start, 6)
    log["outputs_sha256"] = output_hashes(out, ["query-vectors.jsonl", "results.json", "context-budget.json", "tally.txt", "started.json"])
    log["status"] = "RAN"
    log.pop("stage", None)
    write_atomic(paths["log"], dumps(log))
    print(render_tally(results, budgets), end="")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    out = os.path.join(args.out, "score")
    store_dir = os.path.join(args.out, "mrg50.store")
    paths = _score_outputs(out)
    problems = []
    items = load_questions()
    _manifest, records = read_store(store_dir)
    units = read_jsonl(os.path.join(args.out, "mrg50.units.jsonl"))
    with open(CORPUS_PATH, "r", encoding="utf-8", errors="strict", newline="") as handle:
        lines = chunker.split_lines(handle.read())
    regenerated, _ = mrg50.build_units(_wp2_chunks_regenerated(), lines)
    if regenerated != units:
        problems.append("committed MRG-50 units differ from a fresh MRG-50 run on the corpus")
    stripped = [{k: v for k, v in r.items() if k not in ("tokens", "vector")} for r in records]
    if stripped != [{k: v for k, v in u.items() if k != "member_ordinals"} for u in units]:
        problems.append("store records do not match the committed units")
    vectors = {row["question"]: row["vector"] for row in read_jsonl(paths["vectors"])}
    results, budgets = compute(records, items, vectors, store_dir)
    with open(paths["results"], encoding="utf-8") as handle:
        if json.load(handle) != json.loads(dumps(results)):
            problems.append("results.json differs from the recomputation")
    with open(paths["budget"], encoding="utf-8") as handle:
        if json.load(handle) != json.loads(dumps(budgets)):
            problems.append("context-budget.json differs from the recomputation")
    with open(paths["tally"], encoding="utf-8") as handle:
        if handle.read() != render_tally(results, budgets):
            problems.append("tally.txt differs from the recomputation")
    with open(paths["log"], encoding="utf-8") as handle:
        log = json.load(handle)
    if log.get("status") != "RAN":
        problems.append(f"run log status is {log.get('status')!r}")
    runtime = log.get("runtime", {})
    for key, want in (("batch_size", 1), ("intra_op_num_threads", 1), ("inter_op_num_threads", 1)):
        if runtime.get(key) != want:
            problems.append(f"run log {key} is {runtime.get(key)!r}")
    for key in ("peak_rss_bytes", "wall_seconds", "git_head", "versions", "inputs", "outputs_sha256"):
        if log.get(key) in (None, {}, ""):
            problems.append(f"run log lacks {key}")
    for name, digest in log.get("outputs_sha256", {}).items():
        if sha256_file(os.path.join(out, name)) != digest:
            problems.append(f"{name} sha256 differs from the run log")
    for problem in problems:
        print(f"PROBLEM {problem}")
    if not problems:
        print("OK: committed WP-2b artifacts are consistent")
    return 1 if problems else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="WP-2b driver (MRG-50, retriever c)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("parity")
    for name in ("rechunk", "score"):
        p = sub.add_parser(name)
        p.add_argument("--model-dir", required=True)
        p.add_argument("--out", default=DEFAULT_OUT)
    p = sub.add_parser("check")
    p.add_argument("--out", default=DEFAULT_OUT)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"parity": cmd_parity, "rechunk": cmd_rechunk, "score": cmd_score, "check": cmd_check}
    try:
        return handlers[args.command](args)
    except DriverError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
