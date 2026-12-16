"""Tests for candidates/run_step4.py (WP-4c steps 4 contract I7).

Standard library only. No model, no network, no W21/W22 modules: the
documented module-level seams of run_step4 are patched with small fakes, and
all fixtures are synthetic files in a temporary directory.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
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
import run_step4  # noqa: E402

SEEN_QIDS = [f"Q{i:02d}" for i in range(1, 17)] + [
    f"H{i:02d}" for i in range(1, 31)
]
DIM = 47  # 46 gold one-hot dims (0..45) plus one shared decoy dim (46)
DECOY_DIM = 46
DECOY_INDICES = [46, 47, 48, 49]
EMBEDDER_INFO = {
    "model_id": "fake/tiny-baseline",
    "revision": "deadbeef",
    "dim": DIM,
    "max_tokens": 100,
    "pooling": "mean",
    "normalized": True,
    "weights_sha256": hashlib.sha256(b"weights").hexdigest(),
    "tokenizer_sha256": hashlib.sha256(b"tokenizer").hexdigest(),
}


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _one_hot(index, dim=DIM):
    vector = [0.0] * dim
    vector[index] = 1.0
    return vector


def _make_record(ordinal, text, vector, section=1):
    return {
        "id": f"src:{section:02d}:{ordinal:03d}",
        "source_id": "src",
        "source": "synthetic.txt",
        "section": {"number": section, "title": "Synthetic"},
        "ordinal": ordinal,
        "line_start": 1,
        "line_end": 2,
        "text": text,
        "text_sha256": _sha256_text(text),
        "word_count": len(text.split()),
        "tokens": min(max(len(text.split()), 1), 100),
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


def _question_text(qid):
    return f"Question {qid}?"


def _gold_text(qid):
    return f"Gold passage for {qid} with enough unique words for hashing."


def build_workspace(
    base,
    q_hits=9,
    h_hits=16,
    b_hit_qids=(),
    c_hit_qids=(),
    model_perturbation=None,
):
    """Create a synthetic store, seen set, recorded vectors and fake model."""
    base = Path(base)
    base.mkdir(parents=True, exist_ok=True)
    hit_qids = set(SEEN_QIDS[:q_hits]) | set(
        SEEN_QIDS[16 : 16 + h_hits]
    )

    gold_index = {qid: index for index, qid in enumerate(SEEN_QIDS)}
    question_to_qid = {_question_text(qid): qid for qid in SEEN_QIDS}

    records = []
    for index, qid in enumerate(SEEN_QIDS):
        records.append(
            _make_record(index + 1, _gold_text(qid), _one_hot(index))
        )
    for decoy_number in range(4):
        records.append(
            _make_record(
                47 + decoy_number,
                f"Decoy passage number {decoy_number} with unique words.",
                _one_hot(DECOY_DIM),
            )
        )

    store_dir = base / "synthetic.store"
    store.write_store(str(store_dir), records, EMBEDDER_INFO)

    questions = []
    for index, qid in enumerate(SEEN_QIDS):
        gold = _gold_text(qid)
        questions.append(
            {
                "id": qid,
                "answerable": True,
                "question": _question_text(qid),
                "gold_passage": {
                    "text": gold,
                    "chapter": (index % 5) + 1,
                    "paragraph_in_chapter": index + 1,
                    "line_start": 1,
                    "line_end": 2,
                },
                "gold_chunk_id": records[index]["id"],
            }
        )
    seen_set = {"test_set_id": "lab01-seen46-wp4c", "questions": questions}

    model_map = {}
    for qid in SEEN_QIDS:
        if qid in hit_qids:
            vector = _one_hot(gold_index[qid])
        else:
            vector = _one_hot(DECOY_DIM)
        model_map[_question_text(qid)] = vector
    if model_perturbation:
        model_map.update(model_perturbation)

    pr4_vectors = base / "pr4.query-vectors.jsonl"
    wp4b_vectors = base / "wp4b.heldout-query-vectors.jsonl"
    pr4_items = []
    wp4b_items = []
    for qid in SEEN_QIDS:
        item = (qid, _question_text(qid), model_map[_question_text(qid)])
        if qid.startswith("Q"):
            pr4_items.append(item)
        else:
            wp4b_items.append(item)
    retriever.write_query_vectors(str(pr4_vectors), pr4_items)
    retriever.write_query_vectors(str(wp4b_vectors), wp4b_items)

    fake_model_dir = base / "fake-model"
    fake_model_dir.mkdir()
    d1_dir = base / "d1"
    d2_dir = base / "d2"

    return {
        "base": base,
        "store_dir": store_dir,
        "seen_set": seen_set,
        "records": records,
        "gold_index": gold_index,
        "question_to_qid": question_to_qid,
        "model_map": model_map,
        "pr4_vectors": pr4_vectors,
        "wp4b_vectors": wp4b_vectors,
        "fake_model_dir": fake_model_dir,
        "d1_dir": d1_dir,
        "d2_dir": d2_dir,
        "hit_qids": hit_qids,
        "b_hit_qids": set(b_hit_qids),
        "c_hit_qids": set(c_hit_qids),
    }


def make_fake_model_factory(mapping, calls, runtime=None, fail_exc=None):
    if runtime is None:
        runtime = {
            "batch_size": 1,
            "intra_op_num_threads": 1,
            "inter_op_num_threads": 1,
        }

    def factory(model_dir, manifest_path):
        if fail_exc is not None:
            raise fail_exc

        class FakeBaselineEmbedder:
            def __init__(self):
                self.model_dir = model_dir
                self.manifest_path = manifest_path

            def embed(self, text):
                calls.append(text)
                if text not in mapping:
                    raise AssertionError(f"unexpected embed text {text!r}")
                return list(mapping[text])

            def runtime_info(self):
                return dict(runtime)

        return FakeBaselineEmbedder()

    return factory


def make_fake_retriever_classes(workspace, model_calls=None):
    records = workspace["records"]
    question_to_qid = workspace["question_to_qid"]
    gold_index = workspace["gold_index"]

    class BaseFakeRetriever:
        hit_qids = set()

        def __init__(self, records_arg):
            self.records = records_arg

        def retrieve(self, question, k):
            qid = question_to_qid[question]
            if qid in self.hit_qids:
                order = [gold_index[qid]]
            else:
                order = list(DECOY_INDICES)
            limit = max(0, int(k))
            order = order[:limit]
            hits = []
            for rank, index in enumerate(order, 1):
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
        hit_qids = set(workspace["b_hit_qids"])

    class FakeRrf(BaseFakeRetriever):
        hit_qids = set(workspace["c_hit_qids"])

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


def base_hook_values(workspace, model_factory):
    seen_set = workspace["seen_set"]
    bm25_cls, rrf_cls = make_fake_retriever_classes(workspace)
    return {
        "SEEN_SET_LOADER": lambda lab_dir: seen_set,
        "STORE_CORPUS_HASHES": lambda records: [
            rec["text_sha256"] for rec in records
        ],
        "BASELINE_EMBEDDER_FACTORY": model_factory,
        "BM25_RETRIEVER_CLASS": bm25_cls,
        "RRF_RETRIEVER_CLASS": rrf_cls,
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


def scored_argv(workspace, out_dir):
    return [
        "--baseline-model-dir",
        str(workspace["fake_model_dir"]),
        "--out",
        str(out_dir),
        "--store",
        str(workspace["store_dir"]),
        "--lab-dir",
        str(workspace["base"] / "lab"),
        "--pr4-vectors",
        str(workspace["pr4_vectors"]),
        "--wp4b-vectors",
        str(workspace["wp4b_vectors"]),
        "--d1-dir",
        str(workspace["d1_dir"]),
        "--d2-dir",
        str(workspace["d2_dir"]),
    ]


def offline_argv(workspace, out_dir):
    return [
        "--offline",
        "--check",
        "--out",
        str(out_dir),
        "--store",
        str(workspace["store_dir"]),
        "--lab-dir",
        str(workspace["base"] / "lab"),
        "--d1-dir",
        str(workspace["d1_dir"]),
        "--d2-dir",
        str(workspace["d2_dir"]),
        "--pr4-vectors",
        str(workspace["pr4_vectors"]),
        "--wp4b-vectors",
        str(workspace["wp4b_vectors"]),
    ]


def run_scored(workspace, out_dir, model_calls=None, fail_exc=None, runtime=None):
    if model_calls is None:
        model_calls = []
    factory = make_fake_model_factory(
        workspace["model_map"],
        model_calls,
        runtime=runtime,
        fail_exc=fail_exc,
    )
    hooks = base_hook_values(workspace, factory)
    with patch_hooks(run_step4, **hooks):
        return call_main(run_step4, scored_argv(workspace, out_dir))


def write_candidate_dir(
    workspace,
    dir_path,
    hit_qids,
    run_log,
    records=None,
):
    """Write a committed d1/d2 directory with a valid seen-results.json."""
    dir_path = Path(dir_path)
    dir_path.mkdir(parents=True, exist_ok=True)
    _dump_json(dir_path / "run-log.json", run_log)
    if "status" in run_log and run_log["status"] == "RAN":
        records = workspace["records"] if records is None else records
        question_to_qid = workspace["question_to_qid"]
        gold_index = workspace["gold_index"]

        class FakeCandidateRetriever:
            def __init__(self, records_arg):
                self.records = records_arg

            def retrieve(self, question, k):
                qid = question_to_qid[question]
                order = (
                    [gold_index[qid]] if qid in hit_qids else list(DECOY_INDICES)
                )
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

        corpus_hashes = [rec["text_sha256"] for rec in records]
        results = heldout.evaluate_set(
            workspace["seen_set"],
            FakeCandidateRetriever(records),
            corpus_hashes,
            k=4,
            display_k=20,
            meta={"candidate": "candidate"},
        )
        (dir_path / "seen-results.json").write_text(
            harness.dump_results(results), encoding="utf-8"
        )


class Step4Tests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _workspace(self, **kwargs):
        return build_workspace(self.base / "fixture", **kwargs)

    def test_scored_run_writes_all_artifacts_and_passes_cross_check(self):
        workspace = self._workspace()
        out_dir = self.base / "step4"
        calls = []
        code, stdout, stderr = run_scored(workspace, out_dir, model_calls=calls)
        self.assertEqual(code, 0, stderr)
        expected_files = {
            "a.seen-query-vectors.jsonl",
            "a.seen-results.json",
            "b.seen-results.json",
            "c.seen-results.json",
            "run-logs.json",
            "step4.tally.txt",
            "step4.report.md",
            "selection.json",
        }
        self.assertEqual(
            {p.name for p in out_dir.iterdir()}, expected_files
        )
        # The baseline model embedded each of the 46 questions exactly once.
        self.assertEqual(len(calls), 46)
        self.assertEqual(set(calls), {q["question"] for q in workspace["seen_set"]["questions"]})
        self.assertEqual(len(set(calls)), 46)

        vectors = retriever.load_query_vectors(
            str(out_dir / "a.seen-query-vectors.jsonl")
        )
        self.assertEqual(len(vectors), 46)
        for q in workspace["seen_set"]["questions"]:
            self.assertEqual(
                vectors[q["question"]], workspace["model_map"][q["question"]]
            )

        results = {}
        for code_name in ("a", "b", "c"):
            data = json.loads(
                (out_dir / f"{code_name}.seen-results.json").read_text()
            )
            results[code_name] = data
            self.assertEqual(data["format"], heldout.RESULTS_FORMAT)
            self.assertEqual(heldout.check_set_consistent(data), [])
        self.assertEqual(results["a"]["tally"]["hits"], 25)
        self.assertEqual(results["b"]["tally"]["hits"], 0)
        self.assertEqual(results["c"]["tally"]["hits"], 0)

        run_logs = json.loads((out_dir / "run-logs.json").read_text())
        for code_name in ("a", "b", "c"):
            log = run_logs[code_name]
            self.assertEqual(log["status"], "RAN")
            self.assertEqual(log["batch_size"], 1)
            self.assertEqual(log["intra_op_num_threads"], 1)
            self.assertEqual(log["inter_op_num_threads"], 1)
            self.assertIsInstance(log["peak_rss_bytes"], int)
            self.assertGreaterEqual(log["peak_rss_bytes"], 0)
            self.assertGreaterEqual(log["wall_seconds"], 0)
        self.assertEqual(
            run_logs["d1"], {"status": "NOT_RUN", "reason": "not run"}
        )
        self.assertEqual(
            run_logs["d2"], {"status": "NOT_RUN", "reason": "not run"}
        )

        selection_data = json.loads((out_dir / "selection.json").read_text())
        self.assertEqual(selection_data["winner"], "a")
        self.assertEqual(selection_data["rule"], "baseline")
        self.assertEqual(
            [row["candidate"] for row in selection_data["table"]],
            ["a", "b", "c", "d1", "d2"],
        )
        self.assertEqual(selection_data["candidates"]["a"]["hits"], 25)
        self.assertEqual(selection_data["candidates"]["a"]["status"], "RAN")
        self.assertIsNone(selection_data["candidates"]["a"]["reason"])
        self.assertEqual(
            selection_data["candidates"]["d1"],
            {
                "status": "NOT_RUN",
                "hits": None,
                "mrr": None,
                "mrr_fraction": None,
                "reason": "not run",
            },
        )

        report = (out_dir / "step4.report.md").read_text()
        tally = (out_dir / "step4.tally.txt").read_text()
        self.assertIn("BASELINE CROSS-CHECK: PASS", report)
        self.assertIn("BASELINE CROSS-CHECK: PASS", tally)
        self.assertIn("9/16", report)
        self.assertIn("16/30", report)
        self.assertIn("winner: a (rule: baseline)", tally)

    def test_once_guard_refuses_when_selection_json_exists(self):
        workspace = self._workspace()
        out_dir = self.base / "step4"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        before = _snapshot(out_dir)
        second_calls = []
        code, _stdout, stderr = run_scored(
            workspace, out_dir, model_calls=second_calls
        )
        self.assertEqual(code, 5)
        self.assertIn("committed already", stderr.lower())
        self.assertEqual(second_calls, [])
        self.assertEqual(_snapshot(out_dir), before)

    def test_baseline_cross_check_fails_with_wrong_baseline_hits(self):
        # Q hits 8 instead of the committed 9; recorded vectors still match
        # the fake model so the cosine check passes.
        workspace = self._workspace(q_hits=8, h_hits=16)
        out_dir = self.base / "step4-fail-crosscheck"
        code, stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 1, stderr)
        self.assertIn("BASELINE CROSS-CHECK: FAIL", stdout)
        self.assertIn(
            "BASELINE CROSS-CHECK: FAIL",
            (out_dir / "step4.report.md").read_text(),
        )
        selection_data = json.loads((out_dir / "selection.json").read_text())
        self.assertEqual(selection_data["candidates"]["a"]["hits"], 24)

    def test_vector_cosine_mismatch_aborts_with_nothing_written(self):
        workspace = self._workspace()
        # The fake model returns a different vector for one question than
        # the recorded PR #4 query-vector file holds.
        qid = "Q01"
        text = _question_text(qid)
        perturbed = dict(workspace["model_map"])
        perturbed[text] = _one_hot(45)
        workspace["model_map"] = perturbed
        out_dir = self.base / "step4-mismatch"
        calls = []
        code, _stdout, stderr = run_scored(workspace, out_dir, model_calls=calls)
        self.assertEqual(code, 3)
        self.assertIn("cosine", stderr)
        self.assertFalse(out_dir.exists())

    def test_d1_ran_and_d2_missing_are_selected_and_copied(self):
        workspace = self._workspace(b_hit_qids=[], c_hit_qids=[])
        run_log = {
            "status": "RAN",
            "batch_size": 1,
            "intra_op_num_threads": 1,
            "inter_op_num_threads": 1,
            "peak_rss_bytes": 123456,
            "wall_seconds": 0.5,
        }
        hit_qids = set(SEEN_QIDS[:16]) | set(SEEN_QIDS[16:30])  # 30 hits
        write_candidate_dir(workspace, workspace["d1_dir"], hit_qids, run_log)
        out_dir = self.base / "step4-d1"
        code, stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        self.assertIn("winner: d1 (rule: hits)", stdout)
        selection_data = json.loads((out_dir / "selection.json").read_text())
        self.assertEqual(selection_data["winner"], "d1")
        self.assertEqual(selection_data["rule"], "hits")
        self.assertEqual(selection_data["candidates"]["d1"]["hits"], 30)
        self.assertEqual(selection_data["candidates"]["d2"]["status"], "NOT_RUN")
        self.assertEqual(selection_data["candidates"]["d2"]["reason"], "not run")
        run_logs = json.loads((out_dir / "run-logs.json").read_text())
        self.assertEqual(run_logs["d1"], run_log)
        self.assertEqual(
            run_logs["d2"], {"status": "NOT_RUN", "reason": "not run"}
        )
        # Offline check recomputes selection/report/tally from the same dirs.
        online_snapshot = _snapshot(out_dir)
        factory_calls = []
        hooks = base_hook_values(
            workspace,
            make_fake_model_factory(
                workspace["model_map"],
                factory_calls,
                fail_exc=AssertionError("model must not be loaded offline"),
            ),
        )
        with patch_hooks(run_step4, **hooks):
            code, _stdout, stderr = call_main(
                run_step4, offline_argv(workspace, out_dir)
            )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(factory_calls, [])
        self.assertEqual(_snapshot(out_dir), online_snapshot)

    def test_candidate_runlog_not_run_reason_and_code_are_reported(self):
        workspace = self._workspace()
        workspace["d1_dir"].mkdir(parents=True)
        _dump_json(
            workspace["d1_dir"] / "run-log.json",
            {
                "status": "NOT_RUN",
                "code": "token_limit",
                "reason": "a chunk exceeded 2048 tokens",
            },
        )
        out_dir = self.base / "step4-notrun-log"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        selection_data = json.loads((out_dir / "selection.json").read_text())
        entry = selection_data["candidates"]["d1"]
        self.assertEqual(entry["status"], "NOT_RUN")
        self.assertEqual(entry["reason"], "a chunk exceeded 2048 tokens")
        self.assertEqual(entry["code"], "token_limit")
        self.assertEqual(selection_data["winner"], "a")
        run_logs = json.loads((out_dir / "run-logs.json").read_text())
        self.assertEqual(run_logs["d1"]["status"], "NOT_RUN")
        self.assertEqual(run_logs["d1"]["code"], "token_limit")

    def test_offline_check_passes_on_synthetic_artifacts_and_writes_nothing(self):
        workspace = self._workspace()
        out_dir = self.base / "step4-offline"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        before = _snapshot(out_dir)
        model_calls = []
        hooks = base_hook_values(
            workspace,
            make_fake_model_factory(
                workspace["model_map"],
                model_calls,
                fail_exc=AssertionError("model must not be loaded offline"),
            ),
        )
        with patch_hooks(run_step4, **hooks):
            code, stdout, stderr = call_main(
                run_step4, offline_argv(workspace, out_dir)
            )
        self.assertEqual(code, 0, stdout + stderr)
        self.assertIn("OK: committed WP-4c step-4 artifacts are consistent", stdout)
        self.assertEqual(model_calls, [])
        self.assertEqual(_snapshot(out_dir), before)

    def test_offline_check_fails_on_changed_hit(self):
        workspace = self._workspace()
        out_dir = self.base / "step4-changed"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        results_path = out_dir / "a.seen-results.json"
        results = json.loads(results_path.read_text(encoding="utf-8"))
        # Turn one baseline miss into a self-consistent-looking hit by moving
        # the gold chunk to rank 1 and re-tallying.
        target = next(
            q for q in results["questions"] if q.get("hit") is False
        )
        gold_sha = target["gold"]["text_sha256"]
        old_ranking = target["ranking"]
        gold_entry = None
        others = []
        for entry in old_ranking:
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
        new_ranking = [gold_entry]
        new_ranking.extend(others)
        for position, entry in enumerate(new_ranking, 1):
            entry["rank"] = position
            entry["score"] = 1.0 if position == 1 else 0.0
        target["ranking"] = new_ranking
        retalled = heldout.retally_set(results)
        results_path.write_text(
            harness.dump_results(retalled), encoding="utf-8"
        )
        edited_snapshot = _snapshot(out_dir)

        hooks = base_hook_values(
            workspace,
            make_fake_model_factory(
                workspace["model_map"],
                [],
                fail_exc=AssertionError("model must not be loaded offline"),
            ),
        )
        with patch_hooks(run_step4, **hooks):
            code, stdout, _stderr = call_main(
                run_step4, offline_argv(workspace, out_dir)
            )
        self.assertEqual(code, 1)
        self.assertNotIn("OK:", stdout)
        self.assertIn("differs", stdout)
        self.assertEqual(_snapshot(out_dir), edited_snapshot)

    def test_offline_check_missing_artifact_exits_4(self):
        workspace = self._workspace()
        out_dir = self.base / "step4-missing"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)
        (out_dir / "step4.report.md").unlink()
        hooks = base_hook_values(
            workspace,
            make_fake_model_factory(workspace["model_map"], []),
        )
        with patch_hooks(run_step4, **hooks):
            code, _stdout, _stderr = call_main(
                run_step4, offline_argv(workspace, out_dir)
            )
        self.assertEqual(code, 4)

    def test_runtime_fallback_reads_batch_from_feed_and_threads_from_options(self):
        workspace = self._workspace()
        out_dir = self.base / "step4-symbolic-runtime"
        calls = []

        class ShapeArray:
            def __init__(self, shape):
                self.shape = shape

        class SymbolicInput:
            def __init__(self, name, shape):
                self.name = name
                self.shape = shape

        class Options:
            intra_op_num_threads = 2
            inter_op_num_threads = 3

        class FakeSession:
            def __init__(self, batch=1):
                self.batch = batch
                self.observed_batches = []
                self.options = Options()

            def get_inputs(self):
                # ONNX dynamic axes are symbolic strings (or None), never an
                # int batch dimension.
                return [
                    SymbolicInput("input_ids", ["batch_size", "sequence_length"]),
                    SymbolicInput("attention_mask", [None, "sequence_length"]),
                    SymbolicInput("token_type_ids", ["batch_size", None]),
                ]

            def get_session_options(self):
                return self.options

            def run(self, output_names, feeds):
                self.observed_batches.append(feeds["input_ids"].shape[0])
                return [None]

        class FakeBaselineNoRuntime:
            def __init__(self, batch=1):
                self._session = FakeSession(batch=batch)

            def embed(self, text):
                calls.append(text)
                length = len(text)
                self._session.run(
                    ["last_hidden_state"],
                    {
                        "input_ids": ShapeArray((self._session.batch, length)),
                        "attention_mask": ShapeArray((self._session.batch, length)),
                        "token_type_ids": ShapeArray((self._session.batch, length)),
                    },
                )
                return list(workspace["model_map"][text])

        def factory(model_dir, manifest_path):
            return FakeBaselineNoRuntime()

        hooks = base_hook_values(workspace, factory)
        with patch_hooks(run_step4, **hooks):
            code, _stdout, stderr = call_main(
                run_step4, scored_argv(workspace, out_dir)
            )
        self.assertEqual(code, 0, stderr)
        run_logs = json.loads((out_dir / "run-logs.json").read_text())
        for code_name in ("a", "b", "c"):
            log = run_logs[code_name]
            self.assertEqual(log["batch_size"], 1)
            # Values read back from session options, not typed constants.
            self.assertEqual(log["intra_op_num_threads"], 2)
            self.assertEqual(log["inter_op_num_threads"], 3)

        # A feed with batch size != 1 is rejected by the recording proxy.
        bad_out = self.base / "step4-bad-batch"
        bad_calls = []

        def bad_factory(model_dir, manifest_path):
            return FakeBaselineNoRuntime(batch=2)

        hooks = base_hook_values(workspace, bad_factory)
        with patch_hooks(run_step4, **hooks):
            code, _stdout, stderr = call_main(
                run_step4, scored_argv(workspace, bad_out)
            )
        self.assertEqual(code, 3)
        self.assertIn("batch size", stderr)
        self.assertFalse(bad_out.exists())

    def test_candidate_results_validation_rejects_bad_k_id_and_display_k(self):
        base_run_log = {
            "status": "RAN",
            "batch_size": 1,
            "intra_op_num_threads": 1,
            "inter_op_num_threads": 1,
            "peak_rss_bytes": 123456,
            "wall_seconds": 0.5,
        }
        cases = (
            ("k", lambda results: results.__setitem__("k", 20)),
            (
                "test_set_id",
                lambda results: results.__setitem__("test_set_id", "wrong-id"),
            ),
            (
                "display_k",
                lambda results: results.__setitem__("display_k", 25),
            ),
            (
                "meta_test_set_id",
                lambda results: results.setdefault("meta", {}).__setitem__(
                    "test_set_id", "wrong-meta-id"
                ),
            ),
        )
        for index, (name, mutate) in enumerate(cases):
            with self.subTest(case=name):
                workspace = build_workspace(
                    self.base / f"fixture-f3-{index}"
                )
                write_candidate_dir(
                    workspace,
                    workspace["d1_dir"],
                    set(SEEN_QIDS[:10]),
                    base_run_log,
                )
                results_path = workspace["d1_dir"] / "seen-results.json"
                results = json.loads(results_path.read_text(encoding="utf-8"))
                mutate(results)
                _dump_json(results_path, results)
                out_dir = self.base / f"step4-invalid-candidate-{index}"
                model_calls = []
                code, _stdout, stderr = run_scored(
                    workspace, out_dir, model_calls=model_calls
                )
                self.assertEqual(code, 3, stderr)
                self.assertIn("seen-results.json is invalid", stderr)
                self.assertFalse(out_dir.exists())
                self.assertEqual(model_calls, [])

    def test_offline_check_rejects_tampered_a_vectors_and_results_pair(self):
        workspace = self._workspace()
        out_dir = self.base / "step4-tampered-pair"
        code, _stdout, stderr = run_scored(workspace, out_dir)
        self.assertEqual(code, 0, stderr)

        # Replace Q01's committed vector with a different direction (cosine
        # below COSINE_MIN against the recorded PR #4 vector) that still ranks
        # the gold chunk first, then update a.seen-results.json to match it.
        vectors_path = out_dir / "a.seen-query-vectors.jsonl"
        vectors = retriever.load_query_vectors(str(vectors_path))
        target_text = _question_text("Q01")
        tampered = list(vectors[target_text])
        tampered[DECOY_DIM] = 0.01
        items = []
        for qid in SEEN_QIDS:
            text = _question_text(qid)
            vector = tampered if qid == "Q01" else vectors[text]
            items.append((qid, text, vector))
        retriever.write_query_vectors(str(vectors_path), items)
        reloaded = retriever.load_query_vectors(str(vectors_path))
        manifest, _records = store.read_store(str(workspace["store_dir"]))
        dense_a = run_step4.Retriever(
            workspace["records"], run_step4._MapEmbedder(reloaded)
        )
        corpus_hashes = [rec["text_sha256"] for rec in workspace["records"]]
        fresh_a = heldout.evaluate_set(
            workspace["seen_set"],
            dense_a,
            corpus_hashes,
            k=4,
            display_k=20,
            meta=run_step4._meta_for(
                "a", "baseline", workspace["seen_set"], manifest
            ),
        )
        (out_dir / "a.seen-results.json").write_text(
            harness.dump_results(fresh_a), encoding="utf-8"
        )
        before = _snapshot(out_dir)

        hooks = base_hook_values(
            workspace,
            make_fake_model_factory(
                workspace["model_map"],
                [],
                fail_exc=AssertionError("model must not be loaded offline"),
            ),
        )
        with patch_hooks(run_step4, **hooks):
            code, stdout, _stderr = call_main(
                run_step4, offline_argv(workspace, out_dir)
            )
        self.assertEqual(code, 1, stdout)
        self.assertIn("cosine", stdout)
        self.assertIn("below", stdout)
        self.assertNotIn("OK:", stdout)
        self.assertEqual(_snapshot(out_dir), before)

    def test_once_guard_refuses_any_leftover_step4_artifact(self):
        workspace = self._workspace()
        artifact_names = (
            "a.seen-query-vectors.jsonl",
            "a.seen-results.json",
            "b.seen-results.json",
            "c.seen-results.json",
            "run-logs.json",
            "step4.tally.txt",
            "step4.report.md",
            "selection.json",
        )
        for index, name in enumerate(artifact_names):
            with self.subTest(artifact=name):
                out_dir = self.base / f"step4-leftover-{index}"
                out_dir.mkdir()
                leftover = out_dir / name
                leftover.write_text("partial\n", encoding="utf-8")
                before = _snapshot(out_dir)
                calls = []
                code, _stdout, stderr = run_scored(
                    workspace, out_dir, model_calls=calls
                )
                self.assertEqual(code, 5, stderr)
                self.assertIn("committed already", stderr.lower())
                self.assertEqual(calls, [])
                self.assertEqual(_snapshot(out_dir), before)

    def test_usage_errors_exit_2(self):
        workspace = self._workspace()
        with patch_hooks(
            run_step4,
            **base_hook_values(
                workspace,
                make_fake_model_factory(workspace["model_map"], []),
            ),
        ):
            code, _out, _err = call_main(run_step4, ["--offline"])
            self.assertEqual(code, 2)
            code, _out, _err = call_main(run_step4, ["--check"])
            self.assertEqual(code, 2)
            code, _out, _err = call_main(run_step4, ["--out", str(self.base / "x")])
            self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
