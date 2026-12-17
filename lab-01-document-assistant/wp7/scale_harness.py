#!/usr/bin/env python3
"""WP-7 Step 2 scale harness (driver only; adds no pipeline piece).

Implements docs/engineering/wp7-preregistration.md sections 1.4-1.6, 2.1-2.2,
4.1-4.2 and 7.1-7.5.  Every number it logs comes from existing modules
(store/, embedder/, retriever/, candidates/, eval/, chunker/).  Run it from the
repository root so that store `source` values are repo-relative:

    /workspace/wenv/bin/python -B lab-01-document-assistant/wp7/scale_harness.py SUBCOMMAND ...

Subcommands: corpus, guard, gates, ingest, check, score, merge-a4, canfail,
check-thresholds.  Standard library plus the repo modules only.
"""

from __future__ import annotations

import argparse
import copy
import glob
import hashlib
import json
import math
import os
import re
import resource
import subprocess
import sys
import time
from fractions import Fraction

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_LAB)
for _sub in ("eval", "candidates", "retriever", "store", "embedder", "chunker"):
    _p = os.path.join(_LAB, _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)
if _HERE not in sys.path:
    sys.path.append(_HERE)

import chunker  # noqa: E402
import fusion  # noqa: E402
import harness as eval_harness  # noqa: E402  (eval/harness.py)
import heldout  # noqa: E402
import lexical  # noqa: E402
import seen_set  # noqa: E402
import vector_check  # noqa: E402
from embedder import LocalOnnxEmbedder, ModelUnavailableError  # noqa: E402
from retriever import (  # noqa: E402
    RecordedQueryEmbedder,
    Retriever,
    RetrieverError,
    load_query_vectors,
)
from store import StoreError, read_store, validate_record  # noqa: E402
from store_scan import scan_store  # noqa: E402


class HarnessError(Exception):
    """A harness-level refusal or failed gate (message is printed)."""


# ---------------------------------------------------------------------------
# Pinned values (pre-registration sections 1.6, 2.1, 2.2, 7.3)

LAB_REL = "lab-01-document-assistant"
WP7 = os.path.join(_LAB, "wp7")
CORPUS = os.path.join(WP7, "corpus")
RAW = os.path.join(CORPUS, "raw")
OUTPUT = os.path.join(WP7, "output")
SCALED_STORE = os.path.join(OUTPUT, "pg500.store")
REBUILD_STORE = os.path.join(OUTPUT, "canfail", "rebuild.store")
SMALL_STORE = os.path.join(_LAB, "store", "output", "pg43-chapters-1-5.store")
DEFAULT_MODEL_DIR = "/workspace/ai-eng-lab-models/jina-v2-small-en"

BOOKS = (
    # id, title, raw sha256, cleaned sha256, raw bytes, cleaned bytes,
    # words, lines, sections, chunks
    (43, "The Strange Case of Dr. Jekyll and Mr. Hyde",
     "b43448a88391591f9cf82b25553df00faf47a2752a873185fcdd1156eebdb990",
     "f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a",
     163495, 141045, 25631, 2523, 10, 339),
    (74, "The Adventures of Tom Sawyer",
     "74d77384b123a6360db9ab58463cff8b38df8525fbdc6000c81ee388e1f3cf10",
     "2916861ef4ef54817daf06703575026ed69888dd9925cdef674515819c5ccaa8",
     434357, 405472, 70800, 8731, 40, 2062),
    (2814, "Dubliners",
     "6be7d8400ac2549459307d1c1a20a25c86a736984269d3e9d989c817814be60c",
     "f1d4b190b758c9cd0570f3d739d69f387607bb0bb5f9026d4ae48a4df8950749",
     405706, 377955, 67559, 7824, 16, 1675),
)
CORPUS_MANIFEST_SHA = "b87fc57ca7ae19994ad6651557ac953cfcd84536e9f1b6586ef04e3b08432129"
SECTION_TABLE_SHA = "64cacaa144599fd57d30e77805c1078e9ff718bfa5f2338e1b5b38ca13c6fde6"
TOTAL_WORDS = 163990
TOTAL_CHUNKS = 4076
SMALL_CHUNKS = 151
PG43_FULL_REL = "tests/corpus/pg43-cleaned-full.txt"
PG43_FULL_SHA = "f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a"

TEST_FILES = {
    "tests/test-set.json": "5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4",
    "tests/test-set-heldout.json": "9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad",
    "tests/test-set-fresh.json": "f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465",
}
PROTECTED_STORES = {
    "store/output/pg43-chapters-1-5.store/records.jsonl": "eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1",
    "store/output/pg43-chapters-1-5.store/manifest.json": "8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62",
    "candidates/output/d1/store/records.jsonl": "f43541123af9d99f8ab40c8e8a5a65670e769e9340c71ed6050fc730a3c681a3",
    "candidates/output/d1/store/manifest.json": "78dc00ff81de67b5e531ed025a3bca84e0a5654c944815320f4d14185808686c",
    "candidates/output/wp2b/mrg50.store/records.jsonl": "d4311ed37db39a781222625e189701f2474efee0ff7005972834035230399dc4",
    "candidates/output/wp2b/mrg50.store/manifest.json": "c4c67ba0e6a96f976f0bc9df4ee455e789752f5888d354ba173730fc63fa00e2",
}
SEEN_VECTORS = os.path.join(_LAB, "candidates", "output", "step4", "a.seen-query-vectors.jsonl")
FRESH_VECTORS = os.path.join(_LAB, "candidates", "output", "step5", "c.fresh-query-vectors.jsonl")
STEPD_VECTORS = os.path.join(_LAB, "retriever", "output", "pg43-chapters-1-5.query-vectors.jsonl")
COMMITTED_SEEN = os.path.join(_LAB, "candidates", "output", "step4", "c.seen-results.json")
COMMITTED_FRESH = os.path.join(_LAB, "candidates", "output", "step5", "c.fresh-results.json")

K = 4
DISPLAY_K = 20
COSINE_MIN = vector_check.COSINE_MIN
RSS_UNIT = 1024
TOM_SAWYER_LIST_SECTIONS = (2, 3)  # CONTENTS, ILLUSTRATIONS in pg74
ANCHORS = ("Poole", "Carew", "Newcomen", "Guest", "Jekyll", "Hyde", "Utterson",
           "Lanyon", r"Scotland\s+Yard")


# ---------------------------------------------------------------------------
# Small helpers


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def lab_path(rel: str) -> str:
    return os.path.join(_LAB, rel)


def repo_rel(path: str) -> str:
    """Repo-root-relative path (as ingest source values)."""
    return os.path.relpath(os.path.abspath(path), _ROOT).replace(os.sep, "/")


def write_json(path: str, data) -> None:
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def peak_rss_self() -> int:
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * RSS_UNIT


def machine_state() -> dict:
    state = {"loadavg": None, "mem_available_kib": None}
    try:
        state["loadavg"] = list(os.getloadavg())
    except OSError:
        pass
    try:
        with open("/proc/meminfo", "r", encoding="ascii") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    state["mem_available_kib"] = int(line.split()[1])
    except OSError:
        pass
    return state


def versions() -> dict:
    out = {"python": sys.version.split()[0]}
    for name in ("onnxruntime", "numpy", "tokenizers"):
        try:
            mod = __import__(name)
            out[name] = getattr(mod, "__version__", "unknown")
        except ImportError:
            out[name] = None
    return out


def nearest_rank(sorted_values, pct: float):
    n = len(sorted_values)
    if n == 0:
        return None
    idx = max(0, math.ceil(pct / 100.0 * n) - 1)
    return sorted_values[idx]


def latency_summary(samples_ms):
    s = sorted(samples_ms)
    return {
        "n": len(s),
        "p50": nearest_rank(s, 50),
        "p95": nearest_rank(s, 95),
        "min": s[0] if s else None,
        "max": s[-1] if s else None,
    }


# ---------------------------------------------------------------------------
# Corpus (pre-registration 1.4-1.6)

_START = (
    re.compile(r"\*\*\*\s*START OF (?:THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S),
    re.compile(r"\*\*\*\s*START OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S),
)
_END = (
    re.compile(r"\*\*\*\s*END OF (?:THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S),
    re.compile(r"\*\*\*\s*END OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*", re.I | re.S),
)


def strip_gutenberg_boilerplate(raw: str) -> str:
    """Identical to gutenberg_experiment/data/clean.py at the pinned commit."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    for pat in _START:
        m = pat.search(text)
        if m:
            text = text[m.end():]
            break
    for pat in _END:
        m = pat.search(text)
        if m:
            text = text[: m.start()]
            break
    text = text.strip()
    return re.sub(r"\n{3,}", "\n\n", text)


def clean_raw_bytes(raw: bytes) -> str:
    return strip_gutenberg_boilerplate(raw.decode("utf-8-sig"))


def corpus_chunk(book_id: int, path: str | None = None):
    """Run the unmodified chunker on a corpus file (repo-relative source)."""
    path = path or os.path.join(CORPUS, f"pg{book_id}.txt")
    return chunker.chunk_file(path, source_name=repo_rel(path), source_id=f"pg{book_id}")


def section_rows(book_id: int, chunks) -> list:
    rows = []
    by_section: dict[int, list] = {}
    for c in chunks:
        by_section.setdefault(c["section"]["number"], []).append(c)
    for number in sorted(by_section):
        cs = by_section[number]
        rows.append((book_id, number, cs[0]["section"]["title"],
                     min(c["line_start"] for c in cs), max(c["line_end"] for c in cs),
                     len(cs), sum(c["word_count"] for c in cs)))
    return rows


def render_section_table(rows) -> str:
    return "".join(f"{i}\t{n}\t{t}\t{a}\t{b}\t{c}\t{w}\n" for i, n, t, a, b, c, w in rows)


def render_manifest_tsv(entries) -> str:
    return "".join(f"{e['id']}\t{e['raw_sha256']}\t{e['cleaned_sha256']}\t{e['words']}\t{e['lines']}\n"
                   for e in entries)


def build_corpus() -> dict:
    """Verify raw, clean exactly per 1.4, write corpus files, manifests, tables.

    A raw sha256 mismatch is a STOP for that book (nothing is cleaned or written
    for it, nothing is re-cleaned).  Existing corpus files are never overwritten
    (they are read-only after the first build).
    """
    log = {"books": [], "problems": []}
    os.makedirs(CORPUS, exist_ok=True)
    cleaned = {}
    for (bid, title, raw_sha, clean_sha, raw_bytes, clean_bytes, words, lines, _s, _c) in BOOKS:
        raw_path = os.path.join(RAW, f"pg{bid}.txt")
        out_path = os.path.join(CORPUS, f"pg{bid}.txt")
        if not os.path.isfile(raw_path):
            log["problems"].append(f"{bid}: raw file missing: {raw_path}")
            continue
        with open(raw_path, "rb") as fh:
            raw = fh.read()
        if sha256_bytes(raw) != raw_sha:
            log["problems"].append(
                f"{bid}: RAW SHA256 MISMATCH (STOP for this item): expected {raw_sha}, got {sha256_bytes(raw)}")
            continue
        text = clean_raw_bytes(raw)
        data = text.encode("utf-8")
        cleaned[bid] = text
        if os.path.exists(out_path):
            if sha256_file(out_path) != sha256_bytes(data):
                log["problems"].append(f"{bid}: existing {out_path} differs from fresh clean; not overwritten")
        else:
            with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        log["books"].append({"id": bid, "cleaned_sha256": sha256_bytes(data), "words": len(text.split()),
                             "lines": len(text.split("\n"))})
    if log["problems"]:
        return log
    # per-book checks and chunking
    entries, rows = [], []
    for (bid, title, raw_sha, clean_sha, raw_bytes, clean_bytes, words, lines, nsec, nchunks) in BOOKS:
        path = os.path.join(CORPUS, f"pg{bid}.txt")
        data = open(path, "rb").read()
        got = {"cleaned_sha256": sha256_bytes(data), "cleaned_bytes": len(data),
               "words": len(data.decode("utf-8").split()), "lines": len(data.decode("utf-8").split("\n"))}
        want = {"cleaned_sha256": clean_sha, "cleaned_bytes": clean_bytes, "words": words, "lines": lines}
        for k, v in want.items():
            if got[k] != v:
                log["problems"].append(f"{bid}: cleaned {k} {got[k]} != pinned {v}")
        chunks, skipped, dropped = corpus_chunk(bid)
        book_rows = section_rows(bid, chunks)
        if len(chunks) != nchunks or len(book_rows) != nsec or dropped:
            log["problems"].append(
                f"{bid}: chunks={len(chunks)} (want {nchunks}) sections={len(book_rows)} (want {nsec}) "
                f"dropped={len(dropped)}")
        rows.extend(book_rows)
        entries.append({"id": bid, "title": title, "file": f"pg{bid}.txt", "raw_sha256": raw_sha,
                        "cleaned_sha256": got["cleaned_sha256"], "raw_bytes": raw_bytes,
                        "cleaned_bytes": got["cleaned_bytes"], "words": got["words"], "lines": got["lines"],
                        "chunks": len(chunks), "sections": len(book_rows), "words_in_chunks":
                        sum(c["word_count"] for c in chunks), "skipped_paragraphs": len(skipped)})
    tsv = render_manifest_tsv(entries).encode("utf-8")
    table = render_section_table(rows).encode("utf-8")
    log["manifest_tsv_sha256"] = sha256_bytes(tsv)
    log["section_table_sha256"] = sha256_bytes(table)
    log["total_words"] = sum(e["words"] for e in entries)
    log["total_chunks"] = sum(e["chunks"] for e in entries)
    if log["manifest_tsv_sha256"] != CORPUS_MANIFEST_SHA:
        log["problems"].append(f"manifest tsv sha256 {log['manifest_tsv_sha256']} != {CORPUS_MANIFEST_SHA}")
    if log["section_table_sha256"] != SECTION_TABLE_SHA:
        log["problems"].append(f"section table sha256 {log['section_table_sha256']} != {SECTION_TABLE_SHA}")
    if log["total_words"] != TOTAL_WORDS or log["total_chunks"] != TOTAL_CHUNKS:
        log["problems"].append(f"totals words={log['total_words']} chunks={log['total_chunks']}")
    if log["problems"]:
        return log
    for name, payload in (("corpus-manifest.tsv", tsv), ("section-table.tsv", table)):
        p = os.path.join(CORPUS, name)
        if os.path.exists(p):
            if sha256_file(p) != sha256_bytes(payload):
                log["problems"].append(f"existing {p} differs; not overwritten")
        else:
            with open(p, "wb") as fh:
                fh.write(payload)
    mj = os.path.join(CORPUS, "corpus-manifest.json")
    if not os.path.exists(mj):
        write_json(mj, {"format": "wp7-corpus-manifest/1", "corpus_hash": CORPUS_MANIFEST_SHA,
                        "section_table_sha256": SECTION_TABLE_SHA, "total_words": TOTAL_WORDS,
                        "total_chunks": TOTAL_CHUNKS, "books": entries})
    if not log["problems"]:
        for name in ("pg43.txt", "pg74.txt", "pg2814.txt", "corpus-manifest.tsv", "section-table.tsv",
                     "corpus-manifest.json"):
            os.chmod(os.path.join(CORPUS, name), 0o444)
    return log


def verify_corpus(require_raw: bool = False) -> dict:
    """Check every corpus pin (G4 corpus part). Returns {pass, checks, problems}."""
    checks, problems = {}, []

    def expect(label, actual, want):
        ok = actual == want
        checks[label] = {"actual": actual, "expected": want, "ok": ok}
        if not ok:
            problems.append(f"{label}: {actual} != {want}")

    for (bid, _t, raw_sha, clean_sha, _rb, clean_bytes, words, lines, _s, _c) in BOOKS:
        p = os.path.join(CORPUS, f"pg{bid}.txt")
        if not os.path.isfile(p):
            problems.append(f"missing corpus file {p}")
            continue
        data = open(p, "rb").read()
        expect(f"cleaned_sha256.pg{bid}", sha256_bytes(data), clean_sha)
        expect(f"cleaned_bytes.pg{bid}", len(data), clean_bytes)
        text = data.decode("utf-8")
        expect(f"words.pg{bid}", len(text.split()), words)
        expect(f"lines.pg{bid}", len(text.split("\n")), lines)
        rp = os.path.join(RAW, f"pg{bid}.txt")
        if os.path.isfile(rp):
            expect(f"raw_sha256.pg{bid}", sha256_file(rp), raw_sha)
        elif require_raw:
            problems.append(f"raw file missing: {rp}")
        else:
            checks[f"raw_sha256.pg{bid}"] = {"actual": None, "expected": raw_sha, "ok": None,
                                             "note": "raw file absent (git-ignored); not checked"}
    for name, want in (("corpus-manifest.tsv", CORPUS_MANIFEST_SHA), ("section-table.tsv", SECTION_TABLE_SHA)):
        p = os.path.join(CORPUS, name)
        if os.path.isfile(p):
            expect(f"{name}.sha256", sha256_file(p), want)
        else:
            problems.append(f"missing {p}")
    p43_full = lab_path(PG43_FULL_REL)
    if os.path.isfile(p43_full) and os.path.isfile(os.path.join(CORPUS, "pg43.txt")):
        expect("pg43_equals_tests_corpus_full", sha256_file(os.path.join(CORPUS, "pg43.txt")), sha256_file(p43_full))
        expect("tests_corpus_full_sha256", sha256_file(p43_full), PG43_FULL_SHA)
    else:
        problems.append("cannot compare pg43.txt with tests/corpus/pg43-cleaned-full.txt")
    return {"pass": not problems, "checks": checks, "problems": problems}


# ---------------------------------------------------------------------------
# Test sets, query vectors, embedder


def load_questions():
    """Return (ordered list of (subset, question dict) for all 76, unanswerable Q17-Q20 list).

    Hashes of the three test files are verified by candidates.seen_set before
    parsing.  Order is file order: Q01-Q16, H01-H30, F01-F30.
    """
    try:
        seen = seen_set.load_seen_set(_LAB)
        fresh = seen_set.load_fresh_set(_LAB)
    except ValueError as exc:
        raise HarnessError(f"test file check failed: {exc}") from exc
    qs, hs = [], []
    for q in seen["questions"]:
        (qs if q["id"].startswith("Q") else hs).append(q)
    fs = list(fresh["questions"])
    if (len(qs), len(hs), len(fs)) != (16, 30, 30):
        raise HarnessError(f"unexpected set sizes Q={len(qs)} H={len(hs)} F={len(fs)}")
    ordered = [("Q", q) for q in qs] + [("H", q) for q in hs] + [("F", q) for q in fs]
    raw = open(lab_path("tests/test-set.json"), "rb").read()
    if sha256_bytes(raw) != TEST_FILES["tests/test-set.json"]:
        raise HarnessError("tests/test-set.json sha256 mismatch")
    all_q = json.loads(raw.decode("utf-8"))["questions"]
    unans = [q for q in all_q if q.get("answerable") is False]
    return ordered, unans


class MergedRecordedEmbedder:
    """RecordedQueryEmbedder over several recorded files (first file that has the text wins)."""

    def __init__(self, paths):
        self._embedders = [RecordedQueryEmbedder(p) for p in paths]
        self.paths = list(paths)

    def embed(self, text):
        for e in self._embedders:
            try:
                return e.embed(text)
            except RetrieverError:
                continue
        raise RetrieverError(f"question text was not recorded in any query-vector file: {text!r}")


class _RecordingSession:
    """Proxy that records the input batch dimension of every real session.run."""

    def __init__(self, session):
        self._session = session
        self.batch_sizes = set()

    def run(self, outputs, feeds, *a, **k):
        self.batch_sizes.add(int(feeds["input_ids"].shape[0]))
        return self._session.run(outputs, feeds, *a, **k)

    def __getattr__(self, name):
        return getattr(self._session, name)


def make_live_embedder(model_dir: str):
    """LocalOnnxEmbedder with read-back of thread settings; refuses if they differ."""
    try:
        emb = LocalOnnxEmbedder(model_dir)
    except ModelUnavailableError as exc:
        raise HarnessError(f"model unavailable: {exc}") from exc
    emb._session = _RecordingSession(emb._session)
    opts = emb._session.get_session_options()
    intra, inter = int(opts.intra_op_num_threads), int(opts.inter_op_num_threads)
    if (intra, inter) != (1, 1):
        raise HarnessError(f"embedder thread settings differ from 1/1: intra={intra} inter={inter}")
    return emb


def runtime_readback(emb) -> dict:
    opts = emb._session.get_session_options()
    return {"intra_op_num_threads": int(opts.intra_op_num_threads),
            "inter_op_num_threads": int(opts.inter_op_num_threads),
            "batch_sizes_observed": sorted(getattr(emb._session, "batch_sizes", [])),
            "batch_size_by_construction": 1, "providers": ["CPUExecutionProvider"]}


# ---------------------------------------------------------------------------
# Scoring core


def tag_hit(hit_id: str) -> dict:
    parts = hit_id.split(":")
    src = parts[0]
    sec = int(parts[1]) if len(parts) > 2 and parts[1].isdigit() else None
    return {"id": hit_id, "source_id": src, "section": sec,
            "tom_sawyer_list_fragment": bool(src == "pg74" and sec in TOM_SAWYER_LIST_SECTIONS)}


def derange(ordered):
    """Cyclic shift of gold passages in file order; shift further while any question keeps its own gold."""
    n = len(ordered)
    hashes = [eval_harness.gold_hash(q["gold_passage"]) for _s, q in ordered]
    for shift in range(1, n):
        if all(hashes[(i + shift) % n] != hashes[i] for i in range(n)):
            break
    else:
        raise HarnessError("no derangement exists")
    out = []
    for i, (s, q) in enumerate(ordered):
        q2 = copy.deepcopy(q)
        q2["gold_passage"] = copy.deepcopy(ordered[(i + shift) % n][1]["gold_passage"])
        out.append((s, q2))
    return out, shift


def totals_for(per_question, subset_codes):
    sel = [p for p in per_question if p["subset"] in subset_codes]
    n = len(sel)
    hits = sum(1 for p in sel if p["gold_rank"] is not None)
    mrr_frac = sum((Fraction(1, p["gold_rank"]) for p in sel if p["gold_rank"] is not None), Fraction(0))
    return {"n": n, "hits": hits, "hit_rate": (hits / n if n else 0.0),
            "mrr_at_4": float(mrr_frac / n) if n else 0.0,
            "mrr_exact": f"{(mrr_frac / n).numerator}/{(mrr_frac / n).denominator}" if n else "0/1",
            "mrr_sum_exact": f"{mrr_frac.numerator}/{mrr_frac.denominator}"}


def run_scoring(retriever_c, ordered, corpus_hashes, meta):
    """evaluate_set on Q, H, F separately; returns (sets, per_question, totals)."""
    sets, per_question = {}, []
    for code, name in (("Q", "seen-Q01-Q16"), ("H", "heldout-H01-H30"), ("F", "fresh-F01-F30")):
        qs = [q for s, q in ordered if s == code]
        res = heldout.evaluate_set({"test_set_id": name, "questions": qs}, retriever_c, corpus_hashes,
                                   k=K, display_k=DISPLAY_K, meta=dict(meta, subset=code))
        sets[code] = res
        for q in res["questions"]:
            ids = [r["id"] for r in q["ranking"]]
            per_question.append({
                "id": q["id"], "subset": code, "gold_rank": q["gold_rank"],
                "gold_rank_display": q["gold_rank_display"],
                "ranking_top4": ids[:K], "ranking_top20": ids,
                "top4_tags": [tag_hit(i) for i in ids[:K]],
            })
    totals = {"all": totals_for(per_question, "QHF"), "seen46": totals_for(per_question, "QH"),
              "Q": totals_for(per_question, "Q"), "H": totals_for(per_question, "H"),
              "F": totals_for(per_question, "F")}
    totals["hits"] = totals["all"]["hits"]
    totals["mrr_at_4"] = totals["all"]["mrr_at_4"]
    return sets, per_question, totals


def build_retrievers(records, embedder):
    bm25 = lexical.Bm25Retriever(records)
    dense = Retriever(records, embedder)
    return fusion.RrfRetriever(dense, bm25)


def render_scores_txt(label, store, sets, totals) -> str:
    lines = [f"WP-7 scores: {label} ({store})", "retriever c = RRF(dense, BM25), k=4, display_k=20", ""]
    for code in "QHF":
        lines.append(heldout.render_set_tally(sets[code], code).rstrip("\n"))
        lines.append("")
    lines.append("TOTALS")
    for key in ("Q", "H", "F", "seen46", "all"):
        t = totals[key]
        lines.append(f"  {key:7s} n={t['n']:2d} hits={t['hits']:2d} hit_rate={t['hit_rate']:.4f} "
                     f"mrr@4={t['mrr_at_4']:.6f} (exact {t['mrr_exact']})")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# guard


def protected_paths_ok(out_real: str) -> None:
    for rel in ("store/output", "candidates/output", "checker/output", "retriever/output", "chunker/output",
                "tests", "docs", "wp7/corpus"):
        prot = os.path.realpath(lab_path(rel))
        if out_real == prot or out_real.startswith(prot + os.sep):
            raise HarnessError(f"--out {out_real} is inside protected path {prot}")


def check_pinned_hashes() -> list:
    problems = []
    for rel, want in {**TEST_FILES, **PROTECTED_STORES}.items():
        p = lab_path(rel)
        if not os.path.isfile(p):
            problems.append(f"missing protected file {rel}")
        elif sha256_file(p) != want:
            problems.append(f"protected hash changed: {rel}")
    return problems


def cmd_guard(args) -> int:
    out_real = os.path.realpath(args.out)
    allowed = (os.path.realpath(SCALED_STORE), os.path.realpath(REBUILD_STORE))
    problems = []
    try:
        if out_real not in allowed:
            raise HarnessError(f"--out must be one of {allowed}, got {out_real}")
        protected_paths_ok(out_real)
    except HarnessError as exc:
        problems.append(str(exc))
    if not args.post and os.path.lexists(args.out):
        problems.append(f"pre-ingest guard: --out already exists: {args.out}")
    problems += check_pinned_hashes()
    if args.list_protected:
        write_protected_list(args.list_protected)
    cv = verify_corpus()
    problems += cv["problems"]
    if args.post and not os.path.isdir(args.out):
        problems.append(f"post-ingest guard: store not found at {args.out}")
    for p in problems:
        print(f"GUARD FAIL: {p}")
    print("GUARD " + ("FAIL" if problems else f"OK ({'post' if args.post else 'pre'} mode, out={out_real})"))
    return 1 if problems else 0


def write_protected_list(path: str) -> None:
    """sha256sum-format list of the 7.3 protected set (repo-relative paths from the repo root)."""
    files = []
    for rel in ("store/output", "candidates/output", "checker/output/wp6", "retriever/output",
                "chunker/output", "tests", "docs/engineering"):
        for dp, _dn, fn in os.walk(lab_path(rel)):
            if "__pycache__" in dp:
                continue
            for f in fn:
                files.append(os.path.join(dp, f))
    skip = {lab_path("docs/engineering/deviations.md"), lab_path("docs/engineering/wp7-record.md"),
            lab_path("docs/engineering/wp7-preregistration.md")}
    lines = []
    for f in sorted(set(files) - skip):
        lines.append(f"{sha256_file(f)}  {repo_rel(f)}")
    for name in ("pg43.txt", "pg74.txt", "pg2814.txt", "corpus-manifest.tsv", "section-table.tsv",
                 "corpus-manifest.json"):
        p = os.path.join(CORPUS, name)
        if os.path.isfile(p):
            lines.append(f"{sha256_file(p)}  {repo_rel(p)}")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# gates


def gate_g0(store_dir: str, work_dir: str) -> dict:
    """G0: replay the committed small-store result with recorded vectors; also B3 small-store value."""
    ordered, _ = load_questions()
    _m, records = read_store(store_dir)
    emb = MergedRecordedEmbedder([SEEN_VECTORS, FRESH_VECTORS])
    c = build_retrievers(records, emb)
    hashes = seen_set.store_corpus_hashes(records)
    sets, per_q, totals = run_scoring(c, ordered, hashes, {"gate": "G0"})
    problems = []
    if totals["hits"] != 54:
        problems.append(f"hits {totals['hits']} != 54")
    if totals["all"]["mrr_sum_exact"] != "75/2" or totals["all"]["mrr_exact"] != "75/152":
        problems.append(f"MRR {totals['all']['mrr_exact']} != 75/152")
    committed = {"seen": read_json(COMMITTED_SEEN), "fresh": read_json(COMMITTED_FRESH)}
    by_id = {q["id"]: q for q in per_q}
    compared = 0
    top20_compared = 0
    for key, res in committed.items():
        for cq in res["questions"]:
            pq = by_id.get(cq["id"])
            compared += 1
            if pq is None:
                problems.append(f"{cq['id']}: missing in replay")
                continue
            if pq["gold_rank"] != cq["gold_rank"] or pq["gold_rank_display"] != cq["gold_rank_display"]:
                problems.append(f"{cq['id']}: gold rank {pq['gold_rank']}/{pq['gold_rank_display']} != "
                                f"{cq['gold_rank']}/{cq['gold_rank_display']}")
            cids = [r["id"] for r in cq["ranking"]]
            if pq["ranking_top4"] != cids[:4]:
                problems.append(f"{cq['id']}: top-4 ids differ")
            if pq["ranking_top20"] != cids:
                problems.append(f"{cq['id']}: top-20 ids differ")
            top20_compared += len(cids)
    # committed-vs-replay full comparison (scores within 1e-4, CF-7) via heldout.compare_set_results
    for key, code_list in (("seen", "QH"), ("fresh", "F")):
        qs = []
        for code in code_list:
            qs.extend(sets[code]["questions"])
        replay = {"questions": qs, "meta": {}}
        diff = heldout.compare_set_results({"questions": committed[key]["questions"], "meta": {}}, replay,
                                           score_tol=1e-4)
        for d in diff:
            problems.append(f"compare_set_results[{key}]: {d}")
    # B3 on the small store (derangement) must be 4 of 76
    dq, shift = derange(ordered)
    _s2, per_q2, totals2 = run_scoring(c, dq, hashes, {"gate": "G0-B3"})
    b3 = totals2["hits"]
    if b3 != 4:
        problems.append(f"small-store B3 derangement hits {b3} != 4")
    return {"pass": not problems, "hits": totals["hits"], "mrr_exact": totals["all"]["mrr_exact"],
            "questions_compared": compared, "top20_ids_compared": top20_compared,
            "subsets": {k: totals[k] for k in ("Q", "H", "F", "seen46", "all")},
            "b3_small_hits": b3, "b3_shift": shift, "problems": problems}


def gate_g2(model_dir: str) -> dict:
    """G2: live re-embed of 80 questions vs committed vectors, cosine >= 0.99999."""
    ordered, unans = load_questions()
    recorded = {}
    for p in (SEEN_VECTORS, FRESH_VECTORS, STEPD_VECTORS):
        for text, vec in load_query_vectors(p).items():
            recorded.setdefault(text, (os.path.basename(p), vec))
    items = [(q["id"], q["question"]) for _s, q in ordered] + [(q["id"], q["question"]) for q in unans]
    emb = make_live_embedder(model_dir)
    rows, problems, mn = [], [], 1.0
    for qid, text in items:
        if text not in recorded:
            problems.append(f"{qid}: no recorded vector")
            continue
        src, vec = recorded[text]
        cos = vector_check.cosine(emb.embed(text), vec)
        mn = min(mn, cos)
        rows.append({"id": qid, "cosine": cos, "file": src})
        if cos < COSINE_MIN:
            problems.append(f"{qid}: cosine {cos:.9g} < {COSINE_MIN}")
    return {"pass": not problems and len(rows) == 80, "n": len(rows), "min_cosine": mn,
            "runtime": runtime_readback(emb), "rows": rows, "problems": problems}


def gate_g3() -> dict:
    out, problems = {}, []
    for (bid, _t, _r, _c, _rb, _cb, words, _l, nsec, nchunks) in BOOKS:
        chunks, skipped, dropped = corpus_chunk(bid)
        rows = section_rows(bid, chunks)
        in_chunks = sum(c["word_count"] for c in chunks)
        mx = max(chunks, key=lambda c: c["word_count"])
        out[f"pg{bid}"] = {"sections": len(rows), "chunks": len(chunks), "words_in_chunks": in_chunks,
                           "pct_words_in_chunks": round(100.0 * in_chunks / words, 2),
                           "skipped_paragraphs": len(skipped), "dropped": len(dropped),
                           "max_words": mx["word_count"], "max_words_chunk": mx["id"]}
        if len(rows) != nsec or len(chunks) != nchunks or dropped:
            problems.append(f"pg{bid}: sections={len(rows)} (want {nsec}) chunks={len(chunks)} (want {nchunks}) "
                            f"dropped={len(dropped)}")
        if len(rows) < 10 or in_chunks < 0.95 * words:
            problems.append(f"pg{bid}: fails eligibility gate")
    return {"pass": not problems, "books": out, "problems": problems}


def gate_g4() -> dict:
    problems = check_pinned_hashes()
    cv = verify_corpus()
    problems += cv["problems"]
    return {"pass": not problems, "protected_hash_checks": len(TEST_FILES) + len(PROTECTED_STORES),
            "corpus": cv, "problems": problems}


def cmd_gates(args) -> int:
    which = [n for n in ("g0", "g2", "g3", "g4") if getattr(args, n)] or ["g2", "g0", "g3", "g4"]
    result = {}
    if os.path.isfile(args.out_json):
        try:
            result = read_json(args.out_json)
        except (OSError, ValueError):
            result = {}
    rc = 0
    order = [n for n in ("g2", "g0", "g3", "g4") if n in which]
    for name in order:
        try:
            if name == "g2":
                r = gate_g2(args.model_dir)
            elif name == "g0":
                g2 = result.get("G2", {})
                if not g2.get("pass"):
                    raise HarnessError("G0 replays recorded vectors only after G2 has passed; G2 has not passed")
                r = gate_g0(SMALL_STORE, os.path.dirname(os.path.abspath(args.out_json)))
            elif name == "g3":
                r = gate_g3()
            else:
                r = gate_g4()
        except HarnessError as exc:
            r = {"pass": False, "problems": [str(exc)]}
        result[name.upper()] = r
        print(f"{name.upper()}: {'PASS' if r['pass'] else 'FAIL'}"
              + ("" if r["pass"] else " " + "; ".join(r.get("problems", [])[:5])))
        if not r["pass"]:
            rc = 1
    write_json(args.out_json, result)
    return rc


# ---------------------------------------------------------------------------
# ingest


def parse_summary(log_text: str):
    summary = None
    errors = []
    for line in log_text.splitlines():
        if line.startswith("SUMMARY:"):
            summary = line
        elif line.startswith("ERROR ") and not line.startswith("ERROR:"):
            errors.append(line)
    return summary, errors


def cmd_ingest(args) -> int:
    out_real = os.path.realpath(args.out)
    allowed = {os.path.realpath(SCALED_STORE): "ingest-run.json",
               os.path.realpath(REBUILD_STORE): os.path.join("canfail", "rebuild-run.json")}
    if out_real not in allowed:
        raise HarnessError(f"--out must resolve to one of {sorted(allowed)}, got {out_real}")
    protected_paths_ok(out_real)
    if os.path.lexists(args.out):
        raise HarnessError(f"pre-ingest guard: --out already exists: {args.out}")
    problems = check_pinned_hashes() + verify_corpus()["problems"]
    if problems:
        raise HarnessError("pinned inputs changed: " + "; ".join(problems))
    run_json = args.json or os.path.join(OUTPUT, allowed[out_real])
    # thread read-back (refuse if different); the embedder object is dropped before the child starts
    emb = make_live_embedder(args.model_dir)
    readback = runtime_readback(emb)
    del emb
    files = [repo_rel(os.path.join(CORPUS, f"pg{b[0]}.txt")) for b in BOOKS]
    cmd = [sys.executable, "-B", repo_rel(os.path.join(_LAB, "store", "ingest.py")), "--model-dir", args.model_dir,
           "--out", repo_rel(args.out) if not os.path.isabs(args.out) else os.path.relpath(args.out, _ROOT)] + files
    os.makedirs(os.path.dirname(os.path.abspath(args.log)), exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    state = machine_state()
    with open(args.log, "wb") as logfh:
        t0 = time.monotonic()
        proc = subprocess.Popen(cmd, cwd=_ROOT, stdout=logfh, stderr=subprocess.STDOUT, env=env)
        pid, status, ru = os.wait4(proc.pid, 0)
        wall = time.monotonic() - t0
        proc.returncode = 0  # reaped by wait4; avoid a second wait
    if os.WIFEXITED(status):
        code = os.WEXITSTATUS(status)
    elif os.WIFSIGNALED(status):
        code = -os.WTERMSIG(status)
    else:
        code = -1000
    log_text = open(args.log, "r", encoding="utf-8", errors="replace").read()
    summary, errlines = parse_summary(log_text)
    rec = {"command": cmd, "cwd": _ROOT, "exit_code": code, "wall_seconds": wall,
           "peak_rss_bytes": int(ru.ru_maxrss) * RSS_UNIT, "child_user_cpu_seconds": ru.ru_utime,
           "child_system_cpu_seconds": ru.ru_stime, "summary": summary, "log": os.path.abspath(args.log),
           "log_sha256": sha256_file(args.log), "thread_readback": readback,
           "thread_readback_note": "read from a harness-side LocalOnnxEmbedder of the same class (the child "
                                   "store/ingest.py builds its own embedder with the same hard-coded 1/1 settings)",
           "machine_state_before": state, "versions": versions(),
           "harness_peak_rss_bytes": peak_rss_self(),
           "inputs": {f"pg{b[0]}.txt": sha256_file(os.path.join(CORPUS, f"pg{b[0]}.txt")) for b in BOOKS},
           "failed_inputs": [], "out": os.path.realpath(args.out)}
    mpath = os.path.join(args.out, "manifest.json")
    if os.path.isfile(mpath):
        try:
            rec["failed_inputs"] = read_json(mpath).get("failed_inputs", [])
        except (OSError, ValueError):
            pass
        rec["outputs"] = {n: sha256_file(os.path.join(args.out, n)) for n in ("records.jsonl", "manifest.json")
                          if os.path.isfile(os.path.join(args.out, n))}
    elif errlines:
        rec["failed_inputs"] = errlines
    if args.compare_to:
        same = False
        try:
            same = all(sha256_file(os.path.join(args.out, n)) == sha256_file(os.path.join(args.compare_to, n))
                       for n in ("records.jsonl", "manifest.json"))
        except OSError:
            same = False
        rec["rebuild_identical"] = bool(same) and code == 0
        rec["compare_to"] = os.path.realpath(args.compare_to)
    write_json(run_json, rec)
    print(f"ingest exit={code} wall={wall:.2f}s peak_rss={rec['peak_rss_bytes']} {summary or ''}")
    print(f"wrote {run_json}")
    return 0 if code == 0 else 1


# ---------------------------------------------------------------------------
# check


def read_records_lenient(records_path: str):
    """Parse records.jsonl without read_store: (n_lines, records, unparseable_line_numbers)."""
    data = open(records_path, "rb").read()
    text = data.decode("utf-8", errors="replace")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    recs, bad = [], []
    for i, line in enumerate(lines, 1):
        try:
            r = json.loads(line)
            if not isinstance(r, dict):
                raise ValueError("not an object")
            recs.append((i, r))
        except ValueError:
            bad.append(i)
    return len(lines), recs, bad


def cmd_check(args) -> int:
    store = args.store
    res = {"store_path": os.path.realpath(store), "g1": None, "store": {}, "t5": {}}
    rpath, mpath = os.path.join(store, "records.jsonl"), os.path.join(store, "manifest.json")
    manifest, records = None, None
    try:
        manifest, records = read_store(store)
        read_ok = True
        res["t5"]["read_store_error"] = None
    except StoreError as exc:
        read_ok = False
        res["t5"]["read_store_error"] = str(exc)
    res["t5"]["read_store_ok"] = read_ok
    # sizes
    rb = os.stat(rpath).st_size if os.path.isfile(rpath) else None
    mb = os.stat(mpath).st_size if os.path.isfile(mpath) else None
    res["store"]["records_bytes"], res["store"]["manifest_bytes"] = rb, mb
    if rb is not None and mb is not None:
        res["store"]["total_bytes"] = rb + mb
    man = manifest
    if man is None and os.path.isfile(mpath):
        try:
            man = read_json(mpath)
        except (OSError, ValueError):
            man = None
    rc_manifest = man.get("record_count") if isinstance(man, dict) else None
    res["store"]["record_count"] = rc_manifest
    if rc_manifest and res["store"].get("total_bytes"):
        res["store"]["bytes_per_record"] = res["store"]["total_bytes"] / rc_manifest
    dim = 512
    max_tokens = 8192
    if isinstance(man, dict) and isinstance(man.get("embedder"), dict):
        dim = man["embedder"].get("dim", dim)
        max_tokens = man["embedder"].get("max_tokens", max_tokens)
    # T5 model-free items, lenient parse
    if os.path.isfile(rpath):
        n_lines, recs, bad = read_records_lenient(rpath)
        res["t5"]["records_lines"] = n_lines
        failures = len(bad)
        for _i, r in recs:
            if validate_record(r, dim, max_tokens):
                failures += 1
        res["t5"]["record_rule_failures"] = failures
        res["t5"]["unparseable_lines"] = bad
        ids = [r.get("id") for _i, r in recs]
        res["store"]["distinct_ids"] = len(set(ids))
    else:
        recs = []
        res["t5"]["records_lines"] = None
        res["t5"]["record_rule_failures"] = None
    try:
        _n, problems = scan_store(store)
        res["t5"]["store_scan_problems"] = len(problems)
        res["t5"]["store_scan_problem_lines"] = problems[:20]
    except Exception as exc:  # noqa: BLE001 - scan failure is evidence, not a crash
        res["t5"]["store_scan_problems"] = 1
        res["t5"]["store_scan_problem_lines"] = [f"scan_store raised {type(exc).__name__}: {exc}"]
    expected_books = [f"pg{b[0]}" for b in BOOKS]
    have = {r.get("source_id") for _i, r in recs}
    res["t5"]["books_without_records"] = sum(1 for b in expected_books if b not in have) if recs else len(expected_books)
    res["t5"]["records_per_book"] = {b: sum(1 for _i, r in recs if r.get("source_id") == b) for b in expected_books}
    # G1 gold uniqueness
    try:
        ordered, _u = load_questions()
        counts_by_hash = {}
        for _i, r in recs:
            counts_by_hash[r.get("text_sha256")] = counts_by_hash.get(r.get("text_sha256"), 0) + 1
        g1_rows, g1_bad = [], []
        for _s, q in ordered:
            gh = eval_harness.gold_hash(q["gold_passage"])
            n = counts_by_hash.get(gh, 0)
            g1_rows.append({"id": q["id"], "gold_text_sha256": gh, "matches": n})
            if n != 1:
                g1_bad.append(q["id"])
        res["g1"] = {"pass": not g1_bad, "n": len(g1_rows), "not_unique": g1_bad, "rows": g1_rows,
                     "distinct_gold_hashes": len({r["gold_text_sha256"] for r in g1_rows})}
    except HarnessError as exc:
        res["g1"] = {"pass": False, "error": str(exc)}
    # stored-vs-stored small-store cosines (needs no model; see lane log)
    small_below = None
    try:
        _sm, small_records = read_store(SMALL_STORE)
        by_sha = {}
        for _i, r in recs:
            by_sha.setdefault(r.get("text_sha256"), []).append(r)
        below = 0
        for sr in small_records:
            cand = by_sha.get(sr["text_sha256"], [])
            if len(cand) != 1:
                below += 1
                continue
            try:
                if vector_check.cosine(cand[0]["vector"], sr["vector"]) < COSINE_MIN:
                    below += 1
            except (ValueError, KeyError, TypeError):
                below += 1
        small_below = below
    except StoreError:
        pass
    res["t5"]["small_below_count"] = small_below
    res["t5"]["small_checked"] = SMALL_CHUNKS
    # sampled re-embedding (needs the local model)
    if args.no_model:
        res["t5"]["sample_below_count"] = None
        res["t5"]["sample_note"] = "--no-model: re-embedded sample skipped"
    elif not recs:
        res["t5"]["sample_below_count"] = None
    else:
        emb = make_live_embedder(args.model_dir)
        ids_sorted = sorted(r["id"] for _i, r in recs if isinstance(r.get("id"), str))
        step = len(ids_sorted) // 100
        idxs = [i * step for i in range(100)] if step > 0 else list(range(len(ids_sorted)))
        sample_ids = [ids_sorted[i] for i in idxs]
        by_id = {r["id"]: r for _i, r in recs if isinstance(r.get("id"), str)}
        below, mn = 0, 1.0
        for sid in sample_ids:
            c = vector_check.cosine(emb.embed(by_id[sid]["text"]), by_id[sid]["vector"])
            mn = min(mn, c)
            if c < COSINE_MIN:
                below += 1
        res["t5"]["sample_below_count"] = below
        res["t5"]["sample_n"] = len(sample_ids)
        res["t5"]["sample_min_cosine"] = mn
        res["t5"]["sample_ids"] = sample_ids
        res["t5"]["runtime"] = runtime_readback(emb)
    res["harness_peak_rss_bytes"] = peak_rss_self()
    write_json(args.out, res)
    print(f"check: read_store_ok={read_ok} record_count={rc_manifest} lines={res['t5']['records_lines']} "
          f"record_rule_failures={res['t5']['record_rule_failures']} scan_problems={res['t5']['store_scan_problems']} "
          f"G1={'PASS' if res['g1'] and res['g1'].get('pass') else 'FAIL'} "
          f"sample_below={res['t5'].get('sample_below_count')} small_below={small_below}")
    ok = read_ok and res["t5"]["store_scan_problems"] == 0 and res["t5"]["record_rule_failures"] == 0 \
        and res["g1"] and res["g1"].get("pass")
    return 0 if ok else 1


# ---------------------------------------------------------------------------
# score


def cmd_score(args) -> int:
    ordered, unans = load_questions()
    try:
        manifest, records = None, None
        t0 = time.perf_counter()
        manifest, records = read_store(args.store)
    except StoreError as exc:
        raise HarnessError(f"read_store failed: {exc}") from exc
    t_read = time.perf_counter() - t0
    state_before = machine_state()
    live = None
    runtime = None
    vec_paths = [SEEN_VECTORS, FRESH_VECTORS]
    if args.extra_query_vectors:
        vec_paths.append(args.extra_query_vectors)
    recorded = MergedRecordedEmbedder(vec_paths)
    query = {"peak_rss_bytes": None, "load_seconds": None, "latency_ms": None,
             "state_before": state_before}
    if not args.no_latency:
        live = make_live_embedder(args.model_dir)
        runtime = runtime_readback(live)
    t1 = time.perf_counter()
    bm25 = lexical.Bm25Retriever(records)
    dense_rec = Retriever(records, recorded)
    c_rec = fusion.RrfRetriever(dense_rec, bm25)
    t_build = time.perf_counter() - t1
    query["load_seconds"] = t_read + t_build
    query["load_breakdown"] = {"read_store_seconds": t_read, "retriever_build_seconds": t_build}
    # latency passes (live local embedder)
    mismatches = []
    timed_top4 = []
    if not args.no_latency:
        dense_live = Retriever(records, live)
        c_live = fusion.RrfRetriever(dense_live, bm25)
        texts = [q["question"] for _s, q in ordered]
        for t in texts:  # warm-up pass, untimed
            c_live.retrieve(t, K)
        samples = []
        for p in range(5):
            row = []
            for t in texts:
                a = time.perf_counter_ns()
                hits = c_live.retrieve(t, K)
                samples.append((time.perf_counter_ns() - a) / 1e6)
                row.append(hits)
            timed_top4.append(row)
        lat = latency_summary(samples)
        emb_samples = []
        for t in texts:
            a = time.perf_counter_ns()
            live.embed(t)
            emb_samples.append((time.perf_counter_ns() - a) / 1e6)
        ret_samples = []
        for t in texts:
            a = time.perf_counter_ns()
            c_rec.retrieve(t, K)
            ret_samples.append((time.perf_counter_ns() - a) / 1e6)
        lat["embed_p50"] = nearest_rank(sorted(emb_samples), 50)
        lat["embed_n"] = len(emb_samples)
        lat["retrieve_only_p50"] = nearest_rank(sorted(ret_samples), 50)
        lat["retrieve_only_n"] = len(ret_samples)
        lat["passes_timed"] = 5
        lat["warmup_passes"] = 1
        query["latency_ms"] = lat
        runtime = runtime_readback(live)
    # untimed scoring pass with recorded vectors
    corpus_hashes = seen_set.store_corpus_hashes(records)
    if args.corpus_hashes_from:
        _m2, rec2 = read_store(args.corpus_hashes_from)
        corpus_hashes = seen_set.store_corpus_hashes(rec2)
    retr = c_rec
    mods = {}
    if args.shuffle_seed is not None:
        pool = args.shuffle_pool or len(records)
        retr = eval_harness.ShuffledRanking(c_rec, seed=args.shuffle_seed, pool=pool)
        mods["shuffle"] = {"seed": args.shuffle_seed, "pool": pool}
    score_q = ordered
    if args.derange_golds:
        score_q, shift = derange(ordered)
        mods["derange_golds"] = {"shift": shift}
    meta = {"label": args.label, "store": os.path.realpath(args.store), "retriever": "c", "method": "rrf",
            "k": K, "display_k": DISPLAY_K, "store_records_sha256": manifest.get("records_sha256")}
    try:
        sets, per_q, totals = run_scoring(retr, score_q, corpus_hashes, meta)
    except eval_harness.HarnessError as exc:
        print(f"HARNESS ERROR: {exc}")
        return 2
    # compare timed live top-4 with scoring-pass top-4 (CF-7: same ids in same order; scores within 1e-4)
    if timed_top4:
        score_top4 = {p["id"]: p["ranking_top4"] for p in per_q}
        id_of = [q["id"] for _s, q in ordered]
        for pi, row in enumerate(timed_top4):
            for qi, hits in enumerate(row):
                if [h["id"] for h in hits] != score_top4.get(id_of[qi]):
                    mismatches.append({"pass": pi, "id": id_of[qi], "live_top4": [h["id"] for h in hits],
                                       "recorded_top4": score_top4.get(id_of[qi])})
        query["live_vs_recorded_top4_mismatches"] = len(mismatches)
        query["live_vs_recorded_mismatch_detail"] = mismatches[:20]
    # CF-4 step D
    stepd_path = None
    if args.cf4_step_d:
        rows = []
        for q in unans:
            hits = c_rec.retrieve(q["question"], K)
            top = []
            for h in hits:
                t = tag_hit(h["id"])
                t.update({"text_sha256": h["text_sha256"], "score": h["score"],
                          "anchor_names": [a.replace(r"\s+", " ").replace("\\s+", " ") for a in ANCHORS
                                           if re.search(r"\b" + a + r"\b", h["text"], re.I)]})
                t["other_book_with_anchor"] = bool(t["anchor_names"]) and t["source_id"] != "pg43"
                top.append(t)
            rows.append({"id": q["id"], "question": q["question"], "top4": top})
        stepd_path = os.path.join(args.out_dir, f"cf4-stepd.{args.label}.json")
        write_json(stepd_path, {"label": args.label, "store": os.path.realpath(args.store),
                                "vectors": [os.path.relpath(p, _ROOT) for p in vec_paths], "questions": rows})
    query["peak_rss_bytes"] = peak_rss_self()
    query["record_count"] = len(records)
    out = {"label": args.label, "store": os.path.realpath(args.store), "query": query, "modifiers": mods,
           "runtime": runtime, "versions": versions(), "no_latency": bool(args.no_latency),
           "query_vector_files": [os.path.relpath(p, _ROOT) for p in vec_paths]}
    os.makedirs(args.out_dir, exist_ok=True)
    write_json(os.path.join(args.out_dir, f"query-{args.label}.json"), out)
    scores = {"label": args.label, "store": os.path.realpath(args.store), "modifiers": mods, "sets": sets,
              "totals": totals, "per_question": per_q}
    write_json(os.path.join(args.out_dir, f"scores.{args.label}.json"), scores)
    with open(os.path.join(args.out_dir, f"scores.{args.label}.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render_scores_txt(args.label, os.path.realpath(args.store), sets, totals))
    t = totals["all"]
    print(f"score {args.label}: hits={t['hits']}/{t['n']} mrr@4={t['mrr_at_4']:.6f} (exact {t['mrr_exact']}) "
          f"Q={totals['Q']['hits']}/16 H={totals['H']['hits']}/30 F={totals['F']['hits']}/30")
    if query.get("latency_ms"):
        l = query["latency_ms"]
        print(f"latency p50={l['p50']:.1f}ms p95={l['p95']:.1f}ms load={query['load_seconds']:.2f}s "
              f"rss={query['peak_rss_bytes']}")
    if mismatches:
        print(f"G2 DRIFT: {len(mismatches)} timed-pass top-4 lists differ from the recorded-vector scoring pass")
        return 4
    return 0


# ---------------------------------------------------------------------------
# merge-a4 (builds the single JSON that check-thresholds reads)


def cmd_merge_a4(args) -> int:
    d = args.dir
    ing = read_json(os.path.join(d, "ingest-run.json"))
    chk = read_json(os.path.join(d, "check.json"))
    qs = read_json(os.path.join(d, "query-scaled.json"))
    qb = read_json(os.path.join(d, "query-small.json"))
    sc = read_json(os.path.join(d, "scores.scaled.json"))
    rebuild = None
    rp = os.path.join(d, "canfail", "rebuild-run.json")
    if os.path.isfile(rp):
        rebuild = read_json(rp).get("rebuild_identical")
    a4 = {
        "ingest": {"exit_code": ing.get("exit_code"), "wall_seconds": ing.get("wall_seconds"),
                   "peak_rss_bytes": ing.get("peak_rss_bytes"), "failed_inputs": ing.get("failed_inputs"),
                   "summary": ing.get("summary"), "rebuild_identical": rebuild,
                   "harness_peak_rss_bytes": ing.get("harness_peak_rss_bytes")},
        "store": chk.get("store", {}),
        "t5": chk.get("t5", {}),
        "query": qs.get("query", {}),
        "baseline": {"query": {"latency_ms": {"p50": (qb.get("query", {}).get("latency_ms") or {}).get("p50")}}},
        "scores": {"scaled": {"hits": sc["totals"]["hits"], "mrr_at_4": sc["totals"]["mrr_at_4"]}},
    }
    write_json(args.out or os.path.join(d, "a4-input.json"), a4)
    print(f"wrote {args.out or os.path.join(d, 'a4-input.json')}")
    return 0


# ---------------------------------------------------------------------------
# delegation (lane C modules)


def cmd_canfail(argv) -> int:
    try:
        import canfail_suite  # noqa: WPS433
    except ImportError as exc:
        print(f"ERROR: canfail_suite.py (lane C) is not available: {exc}", file=sys.stderr)
        return 2
    return int(canfail_suite.main(argv) or 0)


def cmd_check_thresholds(argv) -> int:
    try:
        import thresholds  # noqa: WPS433
    except ImportError as exc:
        print(f"ERROR: thresholds.py (lane C) is not available: {exc}", file=sys.stderr)
        return 2
    return int(thresholds.main(argv) or 0)


def cmd_corpus(args) -> int:
    if args.build:
        log = build_corpus()
        for p in log["problems"]:
            print(f"CORPUS PROBLEM: {p}")
        for k in ("manifest_tsv_sha256", "section_table_sha256", "total_words", "total_chunks"):
            print(f"{k}: {log.get(k)}")
        if log["problems"]:
            return 1
    v = verify_corpus(require_raw=args.require_raw)
    for p in v["problems"]:
        print(f"CORPUS PROBLEM: {p}")
    print("CORPUS " + ("OK" if v["pass"] else "FAIL"))
    return 0 if v["pass"] else 1


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "canfail":
        return cmd_canfail(argv[1:])
    if argv and argv[0] == "check-thresholds":
        return cmd_check_thresholds(argv[1:])
    ap = argparse.ArgumentParser(prog="scale_harness.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("guard")
    g.add_argument("--out", required=True)
    g.add_argument("--post", action="store_true")
    g.add_argument("--list-protected", metavar="PATH", help="also write the sha256sum list of the 7.3 protected set")
    ga = sub.add_parser("gates")
    for n in ("g2", "g0", "g3", "g4"):
        ga.add_argument(f"--{n}", action="store_true")
    ga.add_argument("--out-json", required=True)
    ga.add_argument("--model-dir", default=DEFAULT_MODEL_DIR)
    ig = sub.add_parser("ingest")
    ig.add_argument("--out", required=True)
    ig.add_argument("--log", required=True)
    ig.add_argument("--json", help="run JSON path (default output/ingest-run.json or output/canfail/rebuild-run.json)")
    ig.add_argument("--compare-to", help="store dir whose bytes the new store must equal (rebuild check)")
    ig.add_argument("--model-dir", default=DEFAULT_MODEL_DIR)
    ck = sub.add_parser("check")
    ck.add_argument("--store", required=True)
    ck.add_argument("--out", required=True)
    ck.add_argument("--no-model", action="store_true")
    ck.add_argument("--model-dir", default=DEFAULT_MODEL_DIR)
    sc = sub.add_parser("score")
    sc.add_argument("--store", required=True)
    sc.add_argument("--label", required=True)
    sc.add_argument("--out-dir", required=True)
    sc.add_argument("--no-latency", action="store_true")
    sc.add_argument("--corpus-hashes-from")
    sc.add_argument("--shuffle-seed")
    sc.add_argument("--shuffle-pool", type=int)
    sc.add_argument("--derange-golds", action="store_true")
    sc.add_argument("--extra-query-vectors")
    sc.add_argument("--cf4-step-d", action="store_true")
    sc.add_argument("--model-dir", default=DEFAULT_MODEL_DIR)
    ma = sub.add_parser("merge-a4")
    ma.add_argument("--dir", default=OUTPUT)
    ma.add_argument("--out")
    co = sub.add_parser("corpus")
    co.add_argument("--build", action="store_true")
    co.add_argument("--require-raw", action="store_true")
    args = ap.parse_args(argv)
    try:
        return {"guard": cmd_guard, "gates": cmd_gates, "ingest": cmd_ingest, "check": cmd_check,
                "score": cmd_score, "merge-a4": cmd_merge_a4, "corpus": cmd_corpus}[args.cmd](args)
    except HarnessError as exc:
        print(f"HARNESS ERROR: {exc}")
        return 2
    except eval_harness.HarnessError as exc:
        print(f"HARNESS ERROR: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
