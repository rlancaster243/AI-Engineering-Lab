"""Tests for candidates/run_step5.py (WP-4c steps 4/5 contract I8).

Standard library only. No model, no network, no W21/W22 modules, and the
real fresh-set file is never opened: the documented module-level seams are
patched with synthetic fixtures in a temporary directory.
"""

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("candidates", "eval", "store", "embedder", "retriever"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import harness  # noqa: E402
import heldout  # noqa: E402
import retriever  # noqa: E402
import store  # noqa: E402
import selection  # noqa: E402
import run_step5  # noqa: E402

FRESH_IDS = [f"F{i:02d}" for i in range(1, 31)]
Q_IDS = [f"Q{i:02d}" for i in range(1, 17)]
H_IDS = [f"H{i:02d}" for i in range(1, 31)]
SEEN_IDS = Q_IDS + H_IDS
BASELINE_DIM = 77  # 30 fresh + 46 seen unique dims, plus one decoy dim
BASELINE_DECOY_DIM = 76
BASELINE_DECOY_INDICES = [76, 77, 78, 79]
CANDIDATE_DIM = 31  # 30 fresh unique dims, plus one shared dim for seen/decoys
CANDIDATE_SHARED_DIM = 30
EMBEDDER_INFO_BASE = {
    "model_id": "fake/tiny-baseline",
    "revision": "deadbeef",
    "dim": BASELINE_DIM,
    "max_tokens": 200,
    "pooling": "mean",
    "normalized": True,
    "weights_sha256": hashlib.sha256(b"base-weights").hexdigest(),
    "tokenizer_sha256": hashlib.sha256(b"base-tokenizer").hexdigest(),
}
EMBEDDER_INFO_CANDIDATE = {
    "model_id": "fake/tiny-candidate",
    "revision": "cafebabe",
    "dim": CANDIDATE_DIM,
    "max_tokens": 200,
    "pooling": "mean",
    "normalized": True,
    "weights_sha256": hashlib.sha256(b"cand-weights").hexdigest(),
    "tokenizer_sha256": hashlib.sha256(b"cand-tokenizer").hexdigest(),
}

FRESH_CHAPTERS = [1] * 6 + [2] * 9 + [4] * 6 + [5] * 9
Q_CHAPTERS = [1] * 5 + [2] * 3 + [3] * 3 + [4] * 3 + [5] * 2
H_CHAPTERS = [1] * 8 + [2] * 7 + [3] * 5 + [4] * 5 + [5] * 5


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _one_hot(index, dim):
    vector = [0.0] * dim
    vector[index] = 1.0
    return vector


def _fresh_text(index, word_count):
    # Extra whitespace proves the statistics use len(text.split()).
    words = [f"fresh{index:02d}"] + ["word"] * (word_count - 1)
    return "  \n".join(words)


def _seen_text(qid, word_count):
    words = [f"seen{int(qid[1:]):02d}"] + ["word"] * (word_count - 1)
    return "  \n".join(words)


def _make_record(ordinal, text, vector):
    return {
        "id": f"src:01:{ordinal:03d}",
        "source_id": "src",
        "source": "synthetic.txt",
        "section": {"number": 1, "title": "Synthetic"},
        "ordinal": ordinal,
        "line_start": 1,
        "line_end": 2,
        "text": text,
        "text_sha256": _sha256_text(text),
        "word_count": len(text.split()),
        "tokens": min(max(len(text.split()), 1), 200),
        "vector": [float(x) for x in vector],
    }


def _dump_json(path, obj):
    Path(path).write_text(
        json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _snapshot(root):
    root = Path(root)
    result = {}
    if not root.exists():
        return result
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_dir():
            result[rel + "/"] = "dir"
        else:
            result[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def _fresh_question_text(qid):
    return f"Fresh question {qid}?"


def _seen_question_text(qid):
    return f"Seen question {qid}?"


def build_workspace(
    base,
    winner,
    baseline_hits=(),
    b_hits=(),
    c_hits=(),
    candidate_hits=(),
):
    """Create synthetic fresh/seen sets, stores, selection and fake models."""
    base = Path(base)
    base.mkdir(parents=True, exist_ok=True)

    fresh_texts = {}
    fresh_questions = []
    for index, qid in enumerate(FRESH_IDS):
        word_count = 20 + index
        text = _fresh_text(index, word_count)
        fresh_texts[qid] = text
        fresh_questions.append(
            {
                "id": qid,
                "answerable": True,
                "question": _fresh_question_text(qid),
                "gold_passage": {
                    "text": text,
                    "chapter": FRESH_CHAPTERS[index],
                    "paragraph_in_chapter": index + 1,
                    "line_start": 1,
                    "line_end": 2,
                },
                "gold_chunk_id": f"src:01:{index + 1:03d}",
            }
        )
    fresh_set = {"test_set_id": "synthetic-fresh-30", "questions": fresh_questions}

    seen_texts = {}
    seen_questions = []
    for index, qid in enumerate(SEEN_IDS):
        if qid.startswith("Q"):
            q_index = Q_IDS.index(qid)
            word_count = 10 + q_index
            chapter = Q_CHAPTERS[q_index]
        else:
            h_index = H_IDS.index(qid)
            word_count = 40 + h_index
            chapter = H_CHAPTERS[h_index]
        text = _seen_text(qid, word_count)
        seen_texts[qid] = text
        seen_questions.append(
            {
                "id": qid,
                "answerable": True,
                "question": _seen_question_text(qid),
                "gold_passage": {
                    "text": text,
                    "chapter": chapter,
                    "paragraph_in_chapter": index + 1,
                    "line_start": 1,
                    "line_end": 2,
                },
                "gold_chunk_id": f"src:01:{30 + index + 1:03d}",
            }
        )
    seen_set = {"test_set_id": "synthetic-seen-46", "questions": seen_questions}

    baseline_records = []
    for index, qid in enumerate(FRESH_IDS):
        baseline_records.append(
            _make_record(
                index + 1,
                fresh_texts[qid],
                _one_hot(index, BASELINE_DIM),
            )
        )
    for index, qid in enumerate(SEEN_IDS):
        baseline_records.append(
            _make_record(
                30 + index + 1,
                seen_texts[qid],
                _one_hot(30 + index, BASELINE_DIM),
            )
        )
    for decoy in range(4):
        baseline_records.append(
            _make_record(
                30 + 46 + decoy + 1,
                f"Baseline decoy passage number {decoy}.",
                _one_hot(BASELINE_DECOY_DIM, BASELINE_DIM),
            )
        )

    candidate_records = []
    for index, qid in enumerate(FRESH_IDS):
        candidate_records.append(
            _make_record(
                index + 1,
                fresh_texts[qid],
                _one_hot(index, CANDIDATE_DIM),
            )
        )
    for index, qid in enumerate(SEEN_IDS):
        candidate_records.append(
            _make_record(
                30 + index + 1,
                seen_texts[qid],
                _one_hot(CANDIDATE_SHARED_DIM, CANDIDATE_DIM),
            )
        )
    for decoy in range(4):
        candidate_records.append(
            _make_record(
                30 + 46 + decoy + 1,
                f"Baseline decoy passage number {decoy}.",
                _one_hot(CANDIDATE_SHARED_DIM, CANDIDATE_DIM),
            )
        )

    baseline_store = base / "baseline.store"
    candidate_store = base / "candidate.store"
    store.write_store(str(baseline_store), baseline_records, EMBEDDER_INFO_BASE)
    store.write_store(
        str(candidate_store), candidate_records, EMBEDDER_INFO_CANDIDATE
    )

    baseline_hit_set = set(baseline_hits)
    baseline_model_map = {}
    for index, qid in enumerate(FRESH_IDS):
        if qid in baseline_hit_set:
            vector = _one_hot(index, BASELINE_DIM)
        else:
            vector = _one_hot(BASELINE_DECOY_DIM, BASELINE_DIM)
        baseline_model_map[_fresh_question_text(qid)] = vector

    candidate_hit_set = set(candidate_hits)
    candidate_model_map = {}
    for index, qid in enumerate(FRESH_IDS):
        if qid in candidate_hit_set:
            vector = _one_hot(index, CANDIDATE_DIM)
        else:
            vector = _one_hot(CANDIDATE_SHARED_DIM, CANDIDATE_DIM)
        candidate_model_map[_fresh_question_text(qid)] = vector

    fake_baseline_model_dir = base / "fake-baseline-model"
    fake_baseline_model_dir.mkdir()
    candidate_model_dir = base / "fake-candidate-model"
    candidate_model_dir.mkdir()
    candidate_manifest = base / "d2.manifest.json"
    fake_sha = hashlib.sha256(b"synthetic-manifest-file").hexdigest()
    _dump_json(
        candidate_manifest,
        {
            "format": "lab01-candidate-manifest/1",
            "model_id": "fake/tiny-candidate",
            "revision": "cafebabe",
            "license": "MIT",
            "dim": CANDIDATE_DIM + 993,
            "pooling": "cls",
            "query_prefix": "",
            "document_prefix": "",
            "max_tokens_limit": 8192,
            "files": {
                "onnx/model.onnx": {"sha256": fake_sha, "bytes": 1},
                "tokenizer.json": {"sha256": fake_sha, "bytes": 1},
                "config.json": {"sha256": fake_sha, "bytes": 1},
                "1_Pooling/config.json": {"sha256": fake_sha, "bytes": 1},
            },
            "weights_file": "onnx/model.onnx",
            "tokenizer_file": "tokenizer.json",
            "config_file": "config.json",
            "pooling_config_file": "1_Pooling/config.json",
            "onnx_output": "last_hidden_state",
            "runtime": {
                "onnxruntime": "1.32.0",
                "tokenizers": "0.23.3",
                "numpy": "2.5.5",
            },
            "intra_op_num_threads": 1,
            "inter_op_num_threads": 1,
            "batch_size": 1,
            "expected_hidden_size": CANDIDATE_DIM + 993,
        },
    )

    step4_dir = base / "step4"
    step4_dir.mkdir(exist_ok=True)
    seen_question_to_qid = {
        _seen_question_text(qid): qid for qid in SEEN_IDS
    }
    hits_by_winner = {
        "a": {"a": 25, "b": 10, "c": 12},
        "b": {"a": 10, "b": 20, "c": 12},
        "c": {"a": 10, "b": 12, "c": 20},
        "d1": {"a": 10, "b": 12, "c": 15, "d1": 20},
        "d2": {"a": 12, "b": 10, "c": 15, "d2": 20},
    }
    if winner not in hits_by_winner:
        raise AssertionError(f"unknown winner {winner!r}")
    hit_sets = {
        code: set(SEEN_IDS[:count])
        for code, count in hits_by_winner[winner].items()
    }
    baseline_corpus = [rec["text_sha256"] for rec in baseline_records]

    class SeenRetriever:
        def __init__(self, hit_qids):
            self.hit_qids = set(hit_qids)

        def retrieve(self, question, k):
            qid = seen_question_to_qid[question]
            if qid in self.hit_qids:
                order = [30 + SEEN_IDS.index(qid)] + list(
                    BASELINE_DECOY_INDICES
                )
            else:
                order = list(BASELINE_DECOY_INDICES)
            hits = []
            for rank, index in enumerate(order[: max(0, int(k))], 1):
                rec = baseline_records[index]
                hits.append(
                    {
                        "rank": rank,
                        "id": rec["id"],
                        "score": float(f"{1.0 / rank:.9g}"),
                        "text_sha256": rec["text_sha256"],
                        "text": rec["text"],
                    }
                )
            return hits

    ranks_by_code = {}
    for code in ("a", "b", "c"):
        results = heldout.evaluate_set(
            seen_set,
            SeenRetriever(hit_sets.get(code, set())),
            baseline_corpus,
            k=4,
            display_k=20,
            meta={"candidate": code},
        )
        (step4_dir / f"{code}.seen-results.json").write_text(
            harness.dump_results(results), encoding="utf-8"
        )
        ranks_by_code[code] = [
            q["gold_rank"] for q in results["questions"]
        ]
    tally = {}
    for code in ("a", "b", "c", "d1", "d2"):
        if code in hit_sets:
            if code in ("d1", "d2"):
                ranks_by_code[code] = [
                    1 if qid in hit_sets[code] else None
                    for qid in SEEN_IDS
                ]
            tally[code] = {
                "status": "RAN",
                "hits": len(hit_sets[code]),
                "ranks": list(ranks_by_code[code]),
            }
        else:
            tally[code] = {"status": "NOT_RUN"}
    selected = selection.select_winner(tally)
    if selected["winner"] != winner:
        raise AssertionError(
            f"synthetic step4 selection chose {selected['winner']!r}, "
            f"expected {winner!r}"
        )
    candidate_entries = {}
    rule = selected["rule"]
    table = selected["table"]
    for row in table:
        code = row["candidate"]
        entry = {
            "status": row["status"],
            "hits": row["hits"],
            "mrr": row["mrr"],
            "mrr_fraction": row["mrr_fraction"],
            "reason": None if row["status"] == "RAN" else "not run",
        }
        if row["status"] == "RAN":
            entry["ranks"] = list(ranks_by_code[code])
        candidate_entries[code] = entry
    _dump_json(
        step4_dir / "selection.json",
        {
            "format": "lab01-wp4c-selection/1",
            "winner": selected["winner"],
            "rule": rule,
            "table": table,
            "candidates": candidate_entries,
        },
    )
    step4_run_logs = {}
    for code in ("a", "b", "c"):
        step4_run_logs[code] = {
            "status": "RAN",
            "batch_size": 1,
            "intra_op_num_threads": 1,
            "inter_op_num_threads": 1,
            "peak_rss_bytes": 1000,
            "wall_seconds": 0.1,
        }
    for code in ("d1", "d2"):
        if tally[code]["status"] == "RAN":
            step4_run_logs[code] = {
                "status": "RAN",
                "batch_size": 1,
                "intra_op_num_threads": 1,
                "inter_op_num_threads": 1,
                "peak_rss_bytes": 1000,
                "wall_seconds": 0.1,
            }
        else:
            step4_run_logs[code] = {"status": "NOT_RUN", "reason": "not run"}
    _dump_json(step4_dir / "run-logs.json", step4_run_logs)

    return {
        "base": base,
        "fresh_set": fresh_set,
        "seen_set": seen_set,
        "fresh_questions": fresh_questions,
        "baseline_records": baseline_records,
        "candidate_records": candidate_records,
        "baseline_store": baseline_store,
        "candidate_store": candidate_store,
        "baseline_model_map": baseline_model_map,
        "candidate_model_map": candidate_model_map,
        "fake_baseline_model_dir": fake_baseline_model_dir,
        "candidate_model_dir": candidate_model_dir,
        "candidate_manifest": candidate_manifest,
        "step4_dir": step4_dir,
        "question_to_qid": {
            _fresh_question_text(qid): qid for qid in FRESH_IDS
        },
        "fresh_index": {qid: index for index, qid in enumerate(FRESH_IDS)},
        "b_hits": set(b_hits),
        "c_hits": set(c_hits),
        "candidate_hits": candidate_hit_set,
    }


def make_fake_baseline_factory(mapping, calls, fail_exc=None):
    def factory(model_dir, manifest_path):
        if fail_exc is not None:
            raise fail_exc

        class FakeBaselineEmbedder:
            def embed(self, text):
                calls.append(text)
                if text not in mapping:
                    raise AssertionError(f"unexpected embed text {text!r}")
                return list(mapping[text])

        return FakeBaselineEmbedder()

    return factory


def make_fake_candidate_loader(mapping, calls, loader_calls, fail_exc=None):
    def loader(manifest_path, model_dir, verify_hashes=True):
        loader_calls.append(
            {
                "manifest_path": manifest_path,
                "model_dir": model_dir,
                "verify_hashes": verify_hashes,
            }
        )
        if fail_exc is not None:
            raise fail_exc

        class FakeCandidateEmbedder:
            def embed_query(self, text):
                calls.append(text)
                if text not in mapping:
                    raise AssertionError(
                        f"unexpected candidate embed_query text {text!r}"
                    )
                return list(mapping[text])

            def embed_document(self, text):
                return list(mapping[text])

        return FakeCandidateEmbedder()

    return loader


def make_fake_retriever_classes(workspace):
    records = workspace["baseline_records"]
    question_to_qid = workspace["question_to_qid"]
    fresh_index = workspace["fresh_index"]

    class BaseFakeRetriever:
        hit_qids = set()

        def __init__(self, records_arg):
            self.records = records_arg

        def retrieve(self, question, k):
            qid = question_to_qid[question]
            if qid in self.hit_qids:
                order = [fresh_index[qid]]
            else:
                order = list(BASELINE_DECOY_INDICES)
            hits = []
            for rank, index in enumerate(order[: max(0, int(k))], 1):
                rec = self.records[index]
                hits.append(
                    {
                        "rank": rank,
                        "id": rec["id"],
                        "score": float(f"{1.0 / rank:.9g}"),
                        "text_sha256": rec["text_sha256"],
                        "text": rec["text"],
                    }
                )
            return hits

    class FakeBm25(BaseFakeRetriever):
        hit_qids = set(workspace["b_hits"])

    class FakeRrf(BaseFakeRetriever):
        hit_qids = set(workspace["c_hits"])

        def __init__(self, dense, lexical, constant=60):
            self.dense = dense
            self.lexical = lexical
            self.constant = constant
            self.records = lexical.records

    return FakeBm25, FakeRrf


@contextlib.contextmanager
def patch_hooks(module, **hooks):
    saved = {}
    for name, value in hooks.items():
        saved[name] = getattr(module, name)
        setattr(module, name, value)
    try:
        yield
    finally:
        for name, value in saved.items():
            setattr(module, name, value)


def base_hook_values(workspace, baseline_factory=None, candidate_loader=None):
    bm25_cls, rrf_cls = make_fake_retriever_classes(workspace)
    return {
        "SEEN_SET_LOADER": lambda lab_dir: workspace["seen_set"],
        "FRESH_SET_LOADER": lambda lab_dir: workspace["fresh_set"],
        "STORE_CORPUS_HASHES": lambda records: [
            rec["text_sha256"] for rec in records
        ],
        "BM25_RETRIEVER_CLASS": bm25_cls,
        "RRF_RETRIEVER_CLASS": rrf_cls,
        "BASELINE_EMBEDDER_FACTORY": baseline_factory,
        "CANDIDATE_LOADER": candidate_loader,
    }


def call_main(module, argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = module.main(list(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return code, out.getvalue(), err.getvalue()


def scored_argv(workspace, out_dir, include_candidate_model_dir=True):
    args = [
        "--baseline-model-dir",
        str(workspace["fake_baseline_model_dir"]),
        "--out",
        str(out_dir),
        "--store",
        str(workspace["baseline_store"]),
        "--lab-dir",
        str(workspace["base"] / "lab"),
        "--step4-dir",
        str(workspace["step4_dir"]),
        "--candidate-store",
        str(workspace["candidate_store"]),
        "--candidate-manifest",
        str(workspace["candidate_manifest"]),
    ]
    if include_candidate_model_dir:
        args += [
            "--candidate-model-dir",
            str(workspace["candidate_model_dir"]),
        ]
    return args


def _replace_arg(argv, flag, value):
    updated = list(argv)
    index = updated.index(flag)
    updated[index + 1] = value
    return updated


def offline_argv(workspace, out_dir):
    return [
        "--offline",
        "--check",
        "--out",
        str(out_dir),
        "--store",
        str(workspace["baseline_store"]),
        "--lab-dir",
        str(workspace["base"] / "lab"),
        "--step4-dir",
        str(workspace["step4_dir"]),
        "--candidate-store",
        str(workspace["candidate_store"]),
    ]


def run_scored(
    workspace,
    out_dir,
    baseline_calls=None,
    candidate_calls=None,
    loader_calls=None,
    baseline_fail=None,
    candidate_fail=None,
    include_candidate_model_dir=True,
):
    if baseline_calls is None:
        baseline_calls = []
    if candidate_calls is None:
        candidate_calls = []
    if loader_calls is None:
        loader_calls = []
    baseline_factory = make_fake_baseline_factory(
        workspace["baseline_model_map"],
        baseline_calls,
        fail_exc=baseline_fail,
    )
    candidate_loader = make_fake_candidate_loader(
        workspace["candidate_model_map"],
        candidate_calls,
        loader_calls,
        fail_exc=candidate_fail,
    )
    hooks = base_hook_values(workspace, baseline_factory, candidate_loader)
    with patch_hooks(run_step5, **hooks):
        return call_main(
            run_step5,
            scored_argv(
                workspace,
                out_dir,
                include_candidate_model_dir=include_candidate_model_dir,
            ),
        )


def run_offline(workspace, out_dir):
    baseline_factory = make_fake_baseline_factory(
        workspace["baseline_model_map"],
        [],
        fail_exc=AssertionError("model must not be loaded offline"),
    )
    candidate_loader = make_fake_candidate_loader(
        workspace["candidate_model_map"],
        [],
        [],
        fail_exc=AssertionError("load_candidate must not be called offline"),
    )
    hooks = base_hook_values(workspace, baseline_factory, candidate_loader)
    with patch_hooks(run_step5, **hooks):
        return call_main(run_step5, offline_argv(workspace, out_dir))


class Step5Tests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _workspace(self, **kwargs):
        self._workspace_counter = getattr(self, "_workspace_counter", 0) + 1
        return build_workspace(
            self.base / f"fixture-{self._workspace_counter}", **kwargs
        )

    def _read_outcome(self, out_dir):
        return json.loads((out_dir / "step5.outcome.json").read_text())

    def test_row1_winner_a_passes_reported_once_and_stats_exact(self):
        workspace = self._workspace(
            winner="a", baseline_hits=FRESH_IDS[:24]
        )
        out_dir = workspace["base"] / "step5"
        calls = []
        # Omit --step4-dir here to exercise the default sibling step4 lookup.
        argv = [
            "--baseline-model-dir",
            str(workspace["fake_baseline_model_dir"]),
            "--out",
            str(out_dir),
            "--store",
            str(workspace["baseline_store"]),
            "--lab-dir",
            str(workspace["base"] / "lab"),
        ]
        factory = make_fake_baseline_factory(
            workspace["baseline_model_map"], calls
        )
        hooks = base_hook_values(workspace, factory, None)
        with patch_hooks(run_step5, **hooks):
            code, stdout, stderr = call_main(run_step5, argv)
        self.assertEqual(code, 0, stderr)
        self.assertEqual(
            {p.name for p in out_dir.iterdir()},
            {
                "a.fresh-query-vectors.jsonl",
                "a.fresh-results.json",
                "step5.tally.txt",
                "step5.report.md",
                "step5.outcome.json",
            },
        )
        # Exactly one embedding call per fresh question, no duplicates.
        self.assertEqual(len(calls), 30)
        self.assertEqual(len(set(calls)), 30)
        vectors = retriever.load_query_vectors(
            str(out_dir / "a.fresh-query-vectors.jsonl")
        )
        self.assertEqual(len(vectors), 30)
        for q in workspace["fresh_questions"]:
            self.assertEqual(
                vectors[q["question"]],
                workspace["baseline_model_map"][q["question"]],
            )

        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner"], "a")
        self.assertEqual(outcome["winner_hits"], 24)
        self.assertEqual(outcome["baseline_hits"], 24)
        self.assertEqual(outcome["verdict"], "PASS")
        self.assertEqual(
            outcome["outcome_row"],
            "row1: winner a, b or c reached 23 of 30",
        )
        self.assertEqual(
            outcome["gains_losses"]["winner_gains"], []
        )
        self.assertEqual(
            outcome["gains_losses"]["baseline_losses"], []
        )

        stats = outcome["fresh_vs_seen"]
        self.assertEqual(stats["gold_words"]["fresh"]["median"], 34.5)
        self.assertEqual(stats["gold_words"]["fresh"]["min"], 20)
        self.assertEqual(stats["gold_words"]["fresh"]["max"], 49)
        self.assertEqual(stats["gold_words"]["seen_q01_q16"]["median"], 17.5)
        self.assertEqual(stats["gold_words"]["seen_q01_q16"]["min"], 10)
        self.assertEqual(stats["gold_words"]["seen_q01_q16"]["max"], 25)
        self.assertEqual(stats["gold_words"]["seen_h01_h30"]["median"], 54.5)
        self.assertEqual(stats["gold_words"]["seen_h01_h30"]["min"], 40)
        self.assertEqual(stats["gold_words"]["seen_h01_h30"]["max"], 69)
        self.assertEqual(stats["gold_words"]["seen_46"]["median"], 46.5)
        self.assertEqual(stats["gold_words"]["seen_46"]["min"], 10)
        self.assertEqual(stats["gold_words"]["seen_46"]["max"], 69)
        self.assertEqual(
            stats["chapter_counts"]["fresh"],
            {"1": 6, "2": 9, "3": 0, "4": 6, "5": 9},
        )
        self.assertEqual(
            stats["chapter_counts"]["seen_46"],
            {"1": 13, "2": 10, "3": 8, "4": 8, "5": 7},
        )

        report = (out_dir / "step5.report.md").read_text()
        self.assertIn("reported once", report)
        self.assertIn("VERDICT for the winner (a) against 23 of 30: PASS", report)
        self.assertIn(
            "row1: winner a, b or c reached 23 of 30", report
        )
        self.assertIn("median=34.5", report)
        self.assertIn("chapters(1..5)=6/9/0/6/9", report)
        self.assertIn("never pooled with the seen set", report)

        # Once-guard: a second scored run refuses and writes nothing.
        before = _snapshot(out_dir)
        second_calls = []
        code, _stdout, stderr = run_scored(
            workspace, out_dir, baseline_calls=second_calls
        )
        self.assertEqual(code, 5)
        self.assertIn("committed or was started", stderr)
        self.assertEqual(second_calls, [])
        self.assertEqual(_snapshot(out_dir), before)

    def test_row1_winner_b_reports_gains_and_losses_without_b_vectors(self):
        baseline_hits = FRESH_IDS[:15]           # F01..F15
        b_hits = FRESH_IDS[6:30]                 # F07..F30 (24 hits)
        workspace = self._workspace(
            winner="b", baseline_hits=baseline_hits, b_hits=b_hits
        )
        out_dir = self.base / "step5-b"
        calls = []
        code, stdout, stderr = run_scored(
            workspace, out_dir, baseline_calls=calls
        )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(calls), 30)
        self.assertFalse((out_dir / "b.fresh-query-vectors.jsonl").exists())
        self.assertTrue((out_dir / "a.fresh-query-vectors.jsonl").exists())
        self.assertTrue((out_dir / "a.fresh-results.json").exists())
        self.assertTrue((out_dir / "b.fresh-results.json").exists())
        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner"], "b")
        self.assertEqual(outcome["winner_hits"], 24)
        self.assertEqual(outcome["baseline_hits"], 15)
        self.assertEqual(outcome["verdict"], "PASS")
        self.assertEqual(
            outcome["outcome_row"],
            "row1: winner a, b or c reached 23 of 30",
        )
        gains = outcome["gains_losses"]
        self.assertEqual(gains["winner_gains"], FRESH_IDS[15:30])
        self.assertEqual(gains["winner_losses"], FRESH_IDS[:6])
        self.assertEqual(gains["baseline_gains"], FRESH_IDS[:6])
        self.assertEqual(gains["baseline_losses"], FRESH_IDS[15:30])
        report = (out_dir / "step5.report.md").read_text()
        self.assertIn("Winner (b)", report)
        self.assertIn("F16", report)
        self.assertIn("F01", report)
        self.assertIn("Winner gains", report)

    def test_row1_winner_c_reuses_baseline_embeddings(self):
        workspace = self._workspace(
            winner="c",
            baseline_hits=FRESH_IDS[:15],
            c_hits=FRESH_IDS[:25],
        )
        out_dir = self.base / "step5-c"
        calls = []
        code, _stdout, stderr = run_scored(
            workspace, out_dir, baseline_calls=calls
        )
        self.assertEqual(code, 0, stderr)
        # The baseline embedder is called once per question, not twice.
        self.assertEqual(len(calls), 30)
        self.assertTrue((out_dir / "c.fresh-query-vectors.jsonl").exists())
        self.assertTrue((out_dir / "c.fresh-results.json").exists())
        a_vectors = (out_dir / "a.fresh-query-vectors.jsonl").read_bytes()
        c_vectors = (out_dir / "c.fresh-query-vectors.jsonl").read_bytes()
        self.assertEqual(a_vectors, c_vectors)
        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner"], "c")
        self.assertEqual(outcome["winner_hits"], 25)
        self.assertEqual(outcome["baseline_hits"], 15)
        self.assertEqual(outcome["verdict"], "PASS")
        self.assertEqual(
            outcome["outcome_row"],
            "row1: winner a, b or c reached 23 of 30",
        )

    def test_row2_winner_d2_passes_and_offline_check_succeeds(self):
        workspace = self._workspace(
            winner="d2",
            baseline_hits=FRESH_IDS[:12],
            candidate_hits=FRESH_IDS[:24],
        )
        out_dir = self.base / "step5-d2"
        baseline_calls = []
        candidate_calls = []
        loader_calls = []
        code, _stdout, stderr = run_scored(
            workspace,
            out_dir,
            baseline_calls=baseline_calls,
            candidate_calls=candidate_calls,
            loader_calls=loader_calls,
        )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(baseline_calls), 30)
        self.assertEqual(len(candidate_calls), 30)
        self.assertEqual(len(set(candidate_calls)), 30)
        self.assertEqual(len(loader_calls), 1)
        self.assertTrue(loader_calls[0]["verify_hashes"])
        self.assertEqual(
            loader_calls[0]["model_dir"], str(workspace["candidate_model_dir"])
        )
        self.assertEqual(
            set(p.name for p in out_dir.iterdir()),
            {
                "a.fresh-query-vectors.jsonl",
                "a.fresh-results.json",
                "d2.fresh-query-vectors.jsonl",
                "d2.fresh-results.json",
                "step5.tally.txt",
                "step5.report.md",
                "step5.outcome.json",
            },
        )
        d2_vectors = retriever.load_query_vectors(
            str(out_dir / "d2.fresh-query-vectors.jsonl")
        )
        self.assertEqual(len(d2_vectors), 30)
        for q in workspace["fresh_questions"]:
            self.assertEqual(
                d2_vectors[q["question"]],
                workspace["candidate_model_map"][q["question"]],
            )
        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner"], "d2")
        self.assertEqual(outcome["winner_hits"], 24)
        self.assertEqual(outcome["baseline_hits"], 12)
        self.assertEqual(outcome["verdict"], "PASS")
        self.assertEqual(
            outcome["outcome_row"],
            "row2: winner d1 or d2 reached 23 of 30, adoption waits for "
            "Russell",
        )
        report = (out_dir / "step5.report.md").read_text()
        self.assertIn("adoption waits for Russell", report)

        before = _snapshot(out_dir)
        code, stdout, stderr = run_offline(workspace, out_dir)
        self.assertEqual(code, 0, stdout + stderr)
        self.assertIn("OK: committed WP-4c step-5 artifacts are consistent", stdout)
        self.assertEqual(_snapshot(out_dir), before)

    def test_row3_nothing_reaches_23_fails_but_writes_artifacts(self):
        workspace = self._workspace(
            winner="b",
            baseline_hits=FRESH_IDS[:10],
            b_hits=FRESH_IDS[:12],
        )
        out_dir = self.base / "step5-row3"
        # A FAIL verdict is a valid result: artifacts are written and the
        # process exits 1 (as run_window_measurement returns 1 on FAIL).
        code, stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 1, stderr)
        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner_hits"], 12)
        self.assertEqual(outcome["baseline_hits"], 10)
        self.assertEqual(outcome["verdict"], "FAIL")
        self.assertEqual(
            outcome["outcome_row"],
            "row3: nothing reaches 23 of 30 (winner and baseline both below 23)",
        )
        self.assertIn("row3: nothing reaches 23 of 30", stdout)
        self.assertTrue((out_dir / "step5.report.md").exists())
        self.assertTrue((out_dir / "step5.tally.txt").exists())

    def test_gap_case_winner_fails_baseline_passes(self):
        workspace = self._workspace(
            winner="b",
            baseline_hits=FRESH_IDS[:24],   # 24: passes
            b_hits=FRESH_IDS[:20],          # 20: fails
        )
        out_dir = self.base / "step5-gap"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 1, stderr)
        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner"], "b")
        self.assertEqual(outcome["winner_hits"], 20)
        self.assertEqual(outcome["baseline_hits"], 24)
        self.assertEqual(outcome["verdict"], "FAIL")
        self.assertEqual(
            outcome["outcome_row"],
            "gap: winner fails, baseline passes, no code change, SA room and "
            "Russell decide",
        )
        gains = outcome["gains_losses"]
        self.assertEqual(gains["winner_gains"], [])
        self.assertEqual(gains["winner_losses"], FRESH_IDS[20:24])
        self.assertEqual(gains["baseline_gains"], FRESH_IDS[20:24])
        self.assertIn(
            "gap: winner fails, baseline passes", (out_dir / "step5.tally.txt").read_text()
        )

    def test_baseline_winner_below_23_is_row3_not_gap(self):
        workspace = self._workspace(
            winner="a", baseline_hits=FRESH_IDS[:18]
        )
        out_dir = self.base / "step5-a-fail"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 1, stderr)
        outcome = self._read_outcome(out_dir)
        self.assertEqual(outcome["winner"], "a")
        self.assertEqual(outcome["winner_hits"], 18)
        self.assertEqual(outcome["baseline_hits"], 18)
        self.assertEqual(outcome["verdict"], "FAIL")
        self.assertEqual(
            outcome["outcome_row"],
            "row3: nothing reaches 23 of 30 (winner and baseline both below 23)",
        )
        self.assertEqual(outcome["gains_losses"]["winner_gains"], [])
        self.assertEqual(outcome["gains_losses"]["winner_losses"], [])

    def test_wrong_fresh_sha_aborts_with_nothing_written(self):
        workspace = self._workspace(
            winner="a", baseline_hits=FRESH_IDS[:24]
        )
        out_dir = self.base / "step5-bad-sha"
        calls = []
        baseline_factory = make_fake_baseline_factory(
            workspace["baseline_model_map"], calls
        )
        hooks = base_hook_values(workspace, baseline_factory, None)
        hooks["FRESH_SET_LOADER"] = lambda lab_dir: (_ for _ in ()).throw(
            ValueError("fresh set sha256 mismatch")
        )
        with patch_hooks(run_step5, **hooks):
            code, _stdout, stderr = call_main(
                run_step5, scored_argv(workspace, out_dir)
            )
        self.assertEqual(code, 3)
        self.assertIn("fresh set verification failed", stderr)
        self.assertFalse(out_dir.exists())
        self.assertEqual(calls, [])

        # Also with a pre-existing empty output directory: still nothing
        # written (no marker, no artifacts).
        out_dir.mkdir()
        with patch_hooks(run_step5, **hooks):
            code, _stdout, _stderr = call_main(
                run_step5, scored_argv(workspace, out_dir)
            )
        self.assertEqual(code, 3)
        self.assertEqual(list(out_dir.iterdir()), [])
        self.assertEqual(calls, [])

    def test_marker_written_first_and_crash_blocks_second_run(self):
        workspace = self._workspace(
            winner="a", baseline_hits=FRESH_IDS[:24]
        )
        out_dir = self.base / "step5-crash"
        code, _stdout, stderr = run_scored(
            workspace,
            out_dir,
            baseline_fail=RuntimeError("boom after the marker"),
        )
        self.assertEqual(code, 3)
        self.assertIn("boom after the marker", stderr)
        self.assertEqual(
            [p.name for p in out_dir.iterdir()],
            ["step5.outcome.json"],
        )
        self.assertEqual(
            (out_dir / "step5.outcome.json").read_text(), "started\n"
        )
        # A second run after the crash is refused with exit 5 and no model
        # call is made; the marker/artifact tree is untouched.
        before = _snapshot(out_dir)
        second_calls = []
        code, _stdout, stderr = run_scored(
            workspace, out_dir, baseline_calls=second_calls
        )
        self.assertEqual(code, 5)
        self.assertIn("no retry", stderr)
        self.assertEqual(second_calls, [])
        self.assertEqual(_snapshot(out_dir), before)

    def test_offline_check_identical_passes_and_changed_hit_fails(self):
        workspace = self._workspace(
            winner="b",
            baseline_hits=FRESH_IDS[:15],
            b_hits=FRESH_IDS[6:30],
        )
        out_dir = self.base / "step5-offline"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        before = _snapshot(out_dir)
        code, stdout, stderr = run_offline(workspace, out_dir)
        self.assertEqual(code, 0, stdout + stderr)
        self.assertIn("OK: committed WP-4c step-5 artifacts are consistent", stdout)
        self.assertEqual(_snapshot(out_dir), before)

        # Turn one committed baseline miss into a self-consistent hit; the
        # model-free recomputation from committed vectors must catch it.
        results_path = out_dir / "a.fresh-results.json"
        results = json.loads(results_path.read_text(encoding="utf-8"))
        target = next(q for q in results["questions"] if q.get("hit") is False)
        gold_sha = target["gold"]["text_sha256"]
        gold_entry = None
        others = []
        for entry in target["ranking"]:
            if entry.get("text_sha256") == gold_sha and gold_entry is None:
                gold_entry = dict(entry)
            else:
                others.append(dict(entry))
        if gold_entry is None:
            gold_entry = {
                "id": target["gold"].get("chunk_id") or "gold-chunk",
                "score": 1.0,
                "text_sha256": gold_sha,
            }
        new_ranking = [gold_entry] + others
        for position, entry in enumerate(new_ranking, 1):
            entry["rank"] = position
            entry["score"] = 1.0 if position == 1 else 0.0
        target["ranking"] = new_ranking
        retalled = heldout.retally_set(results)
        results_path.write_text(harness.dump_results(retalled), encoding="utf-8")
        edited_snapshot = _snapshot(out_dir)
        code, stdout, _stderr = run_offline(workspace, out_dir)
        self.assertEqual(code, 1)
        self.assertNotIn("OK:", stdout)
        self.assertIn("differs", stdout)
        self.assertEqual(_snapshot(out_dir), edited_snapshot)

    def test_candidate_winner_requires_candidate_model_dir_usage_error(self):
        workspace = self._workspace(
            winner="d2",
            baseline_hits=FRESH_IDS[:12],
            candidate_hits=FRESH_IDS[:24],
        )
        out_dir = self.base / "step5-no-candidate-model"
        code, _stdout, stderr = run_scored(
            workspace, out_dir, include_candidate_model_dir=False
        )
        self.assertEqual(code, 2)
        self.assertIn("--candidate-model-dir", stderr)
        self.assertFalse(out_dir.exists())

    def test_default_candidate_manifest_maps_d1_and_d2_to_real_names(self):
        expected = {
            "d1": ("d1-nomic-embed-text-v1.5.json", "nomic-ai/nomic-embed-text-v1.5"),
            "d2": ("d2-bge-m3.json", "BAAI/bge-m3"),
        }
        for index, winner in enumerate(("d1", "d2")):
            with self.subTest(winner=winner):
                workspace = self._workspace(
                    winner=winner,
                    baseline_hits=FRESH_IDS[:12],
                    candidate_hits=FRESH_IDS[:24],
                )
                out_dir = self.base / f"step5-default-manifest-{index}"
                baseline_calls = []
                candidate_calls = []
                loader_calls = []
                factory = make_fake_baseline_factory(
                    workspace["baseline_model_map"], baseline_calls
                )
                loader = make_fake_candidate_loader(
                    workspace["candidate_model_map"],
                    candidate_calls,
                    loader_calls,
                )
                hooks = base_hook_values(workspace, factory, loader)
                argv = scored_argv(workspace, out_dir)
                marker = argv.index("--candidate-manifest")
                del argv[marker : marker + 2]
                with patch_hooks(run_step5, **hooks):
                    code, _stdout, stderr = call_main(run_step5, argv)
                self.assertEqual(code, 0, stderr)
                self.assertEqual(len(loader_calls), 1)
                manifest_path = loader_calls[0]["manifest_path"]
                filename, model_id = expected[winner]
                expected_path = os.path.join(
                    str(Path(__file__).resolve().parents[1]),
                    "manifests",
                    filename,
                )
                self.assertEqual(manifest_path, expected_path)
                self.assertTrue(os.path.isfile(manifest_path))
                with open(manifest_path, "r", encoding="utf-8") as handle:
                    manifest = json.load(handle)
                self.assertEqual(manifest["model_id"], model_id)

    def test_candidate_path_inputs_are_validated_before_started_marker(self):
        cases = (
            (
                "missing_baseline_model_dir",
                lambda workspace, argv: _replace_arg(
                    argv,
                    "--baseline-model-dir",
                    str(workspace["base"] / "no-such-baseline-dir"),
                ),
                4,
            ),
            (
                "missing_candidate_model_dir",
                lambda workspace, argv: _replace_arg(
                    argv,
                    "--candidate-model-dir",
                    str(workspace["base"] / "no-such-candidate-dir"),
                ),
                4,
            ),
            (
                "missing_candidate_manifest",
                lambda workspace, argv: _replace_arg(
                    argv,
                    "--candidate-manifest",
                    str(workspace["base"] / "no-such-manifest.json"),
                ),
                4,
            ),
            (
                "invalid_candidate_manifest",
                lambda workspace, argv: _replace_arg(
                    argv,
                    "--candidate-manifest",
                    str(workspace["candidate_manifest"]),
                ),
                3,
            ),
        )
        for index, (name, mutate, expected_code) in enumerate(cases):
            with self.subTest(case=name):
                workspace = self._workspace(
                    winner="d2",
                    baseline_hits=FRESH_IDS[:12],
                    candidate_hits=FRESH_IDS[:24],
                )
                if name == "invalid_candidate_manifest":
                    _dump_json(workspace["candidate_manifest"], {"format": "bad"})
                out_dir = self.base / f"step5-bad-input-{index}"
                baseline_calls = []
                candidate_calls = []
                loader_calls = []
                factory = make_fake_baseline_factory(
                    workspace["baseline_model_map"], baseline_calls
                )
                loader = make_fake_candidate_loader(
                    workspace["candidate_model_map"],
                    candidate_calls,
                    loader_calls,
                )
                hooks = base_hook_values(workspace, factory, loader)
                argv = mutate(workspace, scored_argv(workspace, out_dir))
                with patch_hooks(run_step5, **hooks):
                    code, _stdout, stderr = call_main(run_step5, argv)
                self.assertEqual(code, expected_code, stderr)
                self.assertFalse(out_dir.exists())
                self.assertFalse((out_dir / "step5.outcome.json").exists())
                self.assertEqual(baseline_calls, [])
                self.assertEqual(candidate_calls, [])
                self.assertEqual(loader_calls, [])

    def test_fresh_vs_seen_report_includes_n_for_each_group(self):
        workspace = self._workspace(
            winner="a", baseline_hits=FRESH_IDS[:24]
        )
        out_dir = self.base / "step5-stats-n"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        outcome = self._read_outcome(out_dir)
        gold_words = outcome["fresh_vs_seen"]["gold_words"]
        self.assertEqual(gold_words["fresh"]["n"], 30)
        self.assertEqual(gold_words["seen_q01_q16"]["n"], 16)
        self.assertEqual(gold_words["seen_h01_h30"]["n"], 30)
        self.assertEqual(gold_words["seen_46"]["n"], 46)
        report = (out_dir / "step5.report.md").read_text(encoding="utf-8")
        self.assertIn("fresh set: n=30", report)
        self.assertIn("seen Q01-Q16: n=16", report)
        self.assertIn("seen H01-H30: n=30", report)
        self.assertIn("seen 46 together: n=46", report)
        self.assertNotIn("n=None", report)

    def test_scored_run_rejects_tampered_selection_before_marker(self):
        cases = (
            "format",
            "winner",
            "table_hits",
            "results_gold_rank",
            "run_log_status",
        )
        for index, name in enumerate(cases):
            with self.subTest(case=name):
                workspace = self._workspace(
                    winner="b",
                    baseline_hits=FRESH_IDS[:15],
                    b_hits=FRESH_IDS[6:30],
                )
                selection_path = workspace["step4_dir"] / "selection.json"
                selection_doc = json.loads(
                    selection_path.read_text(encoding="utf-8")
                )
                if name == "format":
                    selection_doc["format"] = "wrong-format/1"
                    _dump_json(selection_path, selection_doc)
                    expected = "format"
                elif name == "winner":
                    selection_doc["winner"] = "a"
                    _dump_json(selection_path, selection_doc)
                    expected = "winner"
                elif name == "table_hits":
                    selection_doc["table"][1]["hits"] = 19
                    selection_doc["candidates"]["b"]["hits"] = 19
                    _dump_json(selection_path, selection_doc)
                    expected = "hits"
                elif name == "results_gold_rank":
                    results_path = (
                        workspace["step4_dir"] / "b.seen-results.json"
                    )
                    results = json.loads(
                        results_path.read_text(encoding="utf-8")
                    )
                    target = results["questions"][0]
                    self.assertEqual(target["gold_rank"], 1)
                    # Keep the question a hit but move the gold chunk to
                    # rank 2, then retally consistently.
                    ranking = target["ranking"]
                    self.assertGreaterEqual(len(ranking), 2)
                    first = ranking[0]
                    second = ranking[1]
                    first["rank"], second["rank"] = 2, 1
                    first_score, second_score = (
                        first["score"],
                        second["score"],
                    )
                    first["score"], second["score"] = (
                        second_score,
                        first_score,
                    )
                    target["ranking"] = [second, first] + ranking[2:]
                    target["gold_rank"] = 2
                    target["gold_rank_display"] = 2
                    target["hit"] = True
                    target["rr"] = float(f"{1.0 / 2:.9g}")
                    results["tally"] = heldout.retally_set(results)
                    results_path.write_text(
                        harness.dump_results(results), encoding="utf-8"
                    )
                    expected = "gold ranks"
                else:
                    run_logs_path = workspace["step4_dir"] / "run-logs.json"
                    run_logs = json.loads(
                        run_logs_path.read_text(encoding="utf-8")
                    )
                    run_logs["d1"] = {"status": "RAN"}
                    _dump_json(run_logs_path, run_logs)
                    expected = "run-logs.json status"

                out_dir = self.base / f"step5-bad-selection-{index}"
                baseline_calls = []
                factory = make_fake_baseline_factory(
                    workspace["baseline_model_map"], baseline_calls
                )
                hooks = base_hook_values(workspace, factory, None)
                with patch_hooks(run_step5, **hooks):
                    code, _stdout, stderr = call_main(
                        run_step5, scored_argv(workspace, out_dir)
                    )
                self.assertEqual(code, 3, stderr)
                self.assertIn(expected, stderr)
                self.assertFalse(out_dir.exists())
                self.assertFalse((out_dir / "step5.outcome.json").exists())
                self.assertEqual(baseline_calls, [])

    def test_offline_check_rejects_tampered_selection(self):
        workspace = self._workspace(
            winner="b",
            baseline_hits=FRESH_IDS[:15],
            b_hits=FRESH_IDS[6:30],
        )
        out_dir = self.base / "step5-offline-bad-selection"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        before = _snapshot(out_dir)
        selection_path = workspace["step4_dir"] / "selection.json"
        selection_doc = json.loads(selection_path.read_text(encoding="utf-8"))
        selection_doc["winner"] = "a"
        _dump_json(selection_path, selection_doc)
        code, stdout, stderr = run_offline(workspace, out_dir)
        self.assertEqual(code, 3, stdout + stderr)
        self.assertIn("winner", stderr)
        self.assertEqual(_snapshot(out_dir), before)

    def test_usage_errors_exit_2(self):
        workspace = self._workspace(winner="a")
        hooks = base_hook_values(
            workspace,
            make_fake_baseline_factory(workspace["baseline_model_map"], []),
            None,
        )
        with patch_hooks(run_step5, **hooks):
            code, _out, _err = call_main(run_step5, ["--out", str(self.base / "x")])
            self.assertEqual(code, 2)
            code, _out, _err = call_main(
                run_step5,
                [
                    "--baseline-model-dir",
                    str(workspace["fake_baseline_model_dir"]),
                    "--offline",
                    "--check",
                ],
            )
            self.assertEqual(code, 2)
            code, _out, _err = call_main(run_step5, ["--offline"])
            self.assertEqual(code, 2)
            code, _out, _err = call_main(
                run_step5,
                [
                    "--check",
                    "--out",
                    str(self.base / "y"),
                ],
            )
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
