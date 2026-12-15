"""Tests for retriever/run_measurement.py, written from lab01-wp4-contract.md only.

Standard library only. No network. Offline modes run against a tiny synthetic
store in a temporary directory; the live test skips unless the model is set up.
"""

import contextlib
import hashlib
import importlib
import importlib.util
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("retriever", "store", "embedder", "eval"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import harness  # noqa: E402  (import after sys.path setup)
import retriever  # noqa: E402
import run_measurement  # noqa: E402
import store  # noqa: E402

RUN_MEASUREMENT_PATH = _LAB_DIR / "retriever" / "run_measurement.py"
COMMITTED_STORE_DIR = (
    _LAB_DIR / "store" / "output" / "pg43-chapters-1-5.store"
)
COMMITTED_OUT_DIR = _LAB_DIR / "retriever" / "output"
COMMITTED_STEM = "pg43-chapters-1-5"
REQUIRED_RUNTIME_MODULES = ("onnxruntime", "tokenizers", "numpy")

CHUNK_COUNT = 40
EMBEDDER_INFO = {
    "model_id": "fake/tiny-embedder",
    "revision": "deadbeef",
    "dim": CHUNK_COUNT,
    "max_tokens": 100,
    "pooling": "mean",
    "normalized": True,
    "weights_sha256": hashlib.sha256(b"tiny-weights").hexdigest(),
    "tokenizer_sha256": hashlib.sha256(b"tiny-tokenizer").hexdigest(),
}


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


_OPTION_CACHE = None


def _driver_options():
    """Pick the driver's override flag spellings from its source text.

    The contract fixes the default paths and the mode flags but does not spell
    the override flags for store, test set and out dir; accept the obvious
    spellings instead of failing on an arbitrary choice.
    """
    global _OPTION_CACHE
    if _OPTION_CACHE is not None:
        return _OPTION_CACHE
    try:
        source = RUN_MEASUREMENT_PATH.read_text(encoding="utf-8")
    except OSError:
        source = ""

    def pick(candidates):
        for candidate in candidates:
            if f'"{candidate}"' in source or f"'{candidate}'" in source:
                return candidate
        for candidate in candidates:
            if re.search(
                re.escape(candidate) + r"(?![A-Za-z0-9_-])", source
            ):
                return candidate
        return candidates[0]

    _OPTION_CACHE = {
        "store": pick(
            ["--store", "--store-dir", "--store-path", "--store_dir"]
        ),
        "test_set": pick(
            [
                "--test-set",
                "--testset",
                "--test-set-path",
                "--test-set-file",
                "--test_file",
            ]
        ),
        "out_dir": pick(
            [
                "--out-dir",
                "--outdir",
                "--out",
                "--output-dir",
                "--out_dir",
                "--output",
            ]
        ),
    }
    return _OPTION_CACHE


def _write_query_vectors(path, items):
    lines = []
    for qid, question, vector in items:
        obj = {
            "id": qid,
            "question": question,
            "question_sha256": _sha256_text(question),
            "vector": [float(f"{x:.9g}") for x in vector],
        }
        lines.append(json.dumps(obj, sort_keys=True, ensure_ascii=False))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_workspace(base, create_query_vectors=True):
    base = Path(base)
    cwd = base / "cwd"
    cwd.mkdir()
    store_dir = base / "tiny.store"
    out_dir = base / "out"
    out_dir.mkdir()
    test_set_path = base / "test-set.json"

    records = []
    for i in range(1, CHUNK_COUNT + 1):
        text = f"Tiny paragraph number {i}."
        vector = [0.0] * CHUNK_COUNT
        vector[i - 1] = 1.0
        record = {
            "id": f"tiny:01:{i:03d}",
            "source_id": "tiny",
            "source": "tiny.txt",
            "section": {"number": 1, "title": "TINY SECTION"},
            "ordinal": i,
            "line_start": i,
            "line_end": i,
            "text": text,
            "text_sha256": _sha256_text(text),
            "word_count": len(text.split()),
            "tokens": len(text.split()),
            "vector": [float(x) for x in vector],
        }
        records.append(record)
    store.write_store(str(store_dir), records, EMBEDDER_INFO)
    manifest = json.loads(
        (store_dir / "manifest.json").read_text(encoding="utf-8")
    )

    questions = []
    query_items = []
    for i in range(1, 17):
        qid = f"Q{i:02d}"
        question_text = f"Tiny question number {i}?"
        record = records[i - 1]
        questions.append(
            {
                "id": qid,
                "answerable": True,
                "question": question_text,
                "gold_passage": {
                    "book": "Tiny",
                    "chapter": 1,
                    "paragraph_in_chapter": i,
                    "line_start": record["line_start"],
                    "line_end": record["line_end"],
                    "text": record["text"],
                },
            }
        )
        query_items.append((qid, question_text, record["vector"]))
    for j in range(1, 5):
        qid = f"Q{16 + j:02d}"
        question_text = f"Tiny unanswerable question {j}?"
        questions.append(
            {
                "id": qid,
                "answerable": False,
                "question": question_text,
                "gold_passage": None,
            }
        )
        query_items.append(
            (qid, question_text, records[15 + j]["vector"])
        )
    test_set = {
        "test_set_id": "tiny-ts",
        "work_packet": "WP-4",
        "questions": questions,
    }
    test_set_bytes = (
        json.dumps(test_set, indent=1, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    test_set_path.write_bytes(test_set_bytes)

    query_vectors_path = out_dir / "tiny.query-vectors.jsonl"
    if create_query_vectors:
        _write_query_vectors(query_vectors_path, query_items)

    return {
        "base": base,
        "cwd": cwd,
        "store_dir": store_dir,
        "out_dir": out_dir,
        "test_set_path": test_set_path,
        "test_set_bytes": test_set_bytes,
        "manifest": manifest,
        "records": records,
        "query_items": query_items,
        "query_vectors_path": query_vectors_path,
    }


def artifact_paths(out_dir, stem="tiny"):
    out_dir = Path(out_dir)
    return {
        "results": out_dir / f"{stem}.results.json",
        "tally": out_dir / f"{stem}.tally.txt",
        "report": out_dir / f"{stem}.report.md",
        "query_vectors": out_dir / f"{stem}.query-vectors.jsonl",
    }


def rewrite_query_vectors(workspace, replacements):
    """Replace recorded query vectors keyed by question text."""
    new_items = []
    for qid, question, vector in workspace["query_items"]:
        if question in replacements:
            vector = replacements[question]
        new_items.append((qid, question, vector))
    _write_query_vectors(workspace["query_vectors_path"], new_items)
    workspace["query_items"] = new_items


def force_misses(workspace, miss_ids):
    """Point selected answerable questions at a non-gold record's vector."""
    question_by_id = {
        qid: question for qid, question, _vector in workspace["query_items"]
    }
    block_vector = workspace["records"][-1]["vector"]
    replacements = {
        question_by_id[qid]: block_vector for qid in miss_ids
    }
    rewrite_query_vectors(workspace, replacements)


def build_expected_report(workspace, results):
    embedder_obj = retriever.RecordedQueryEmbedder(
        workspace["query_vectors_path"]
    )
    retriever_obj = retriever.Retriever.from_store(
        workspace["store_dir"], embedder_obj, window=1
    )
    return run_measurement.build_report(
        results, retriever_obj, workspace["records"], "tiny"
    )


def driver_args(workspace, out_dir=None):
    opts = _driver_options()
    return [
        opts["store"],
        str(workspace["store_dir"]),
        opts["test_set"],
        str(workspace["test_set_path"]),
        opts["out_dir"],
        str(out_dir if out_dir is not None else workspace["out_dir"]),
    ]


def snapshot_tree(root):
    root = Path(root)
    snapshot = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_dir():
            snapshot[rel + "/"] = "dir"
        else:
            snapshot[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return snapshot


def run_driver(args, cwd):
    return subprocess.run(
        [sys.executable, "-B", str(RUN_MEASUREMENT_PATH), *args],
        capture_output=True,
        text=True,
        timeout=120,
        cwd=str(cwd),
    )


def call_driver_main(argv):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = run_measurement.main(list(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return code, out.getvalue(), err.getvalue()


def expected_meta(workspace):
    manifest = workspace["manifest"]
    return {
        "test_set_id": "tiny-ts",
        "test_set_sha256": hashlib.sha256(
            workspace["test_set_bytes"]
        ).hexdigest(),
        "store_records_sha256": manifest["records_sha256"],
        "embedder_model_id": EMBEDDER_INFO["model_id"],
        "embedder_revision": EMBEDDER_INFO["revision"],
        "embedder_weights_sha256": EMBEDDER_INFO["weights_sha256"],
        "k": 4,
        "display_k": 20,
        "window": 1,
        "query_prefix": "none",
        "similarity": "cosine",
        "tie_break": "id ascending",
    }


class RunMeasurementOfflineTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.workspace = make_workspace(self.base)

    def _produce_artifacts(self):
        proc = run_driver(
            driver_args(self.workspace) + ["--offline"],
            cwd=self.workspace["cwd"],
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        return proc

    def _produce_artifacts_any_verdict(self):
        proc = run_driver(
            driver_args(self.workspace) + ["--offline"],
            cwd=self.workspace["cwd"],
        )
        self.assertIn(
            proc.returncode,
            (0, 1),
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        return proc

    def _run_check_offline(self):
        return run_driver(
            driver_args(self.workspace) + ["--offline", "--check"],
            cwd=self.workspace["cwd"],
        )

    def _assert_check_exit_1_without_writes(self):
        before = snapshot_tree(self.base)
        proc = self._run_check_offline()
        combined = proc.stdout + proc.stderr
        self.assertEqual(
            proc.returncode,
            1,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", combined)
        self.assertTrue(
            [line for line in combined.splitlines() if line.strip()],
            msg="offline --check must print a line for each difference",
        )
        self.assertEqual(snapshot_tree(self.base), before)
        return proc

    def _tamper_committed_results(
        self, mutate, regenerate_report=True, expect_consistent=True
    ):
        paths = artifact_paths(self.workspace["out_dir"])
        results = harness.load_results(str(paths["results"]))
        mutate(results)
        problems = harness.check_consistent(results)
        if expect_consistent:
            self.assertEqual(problems, [])
        else:
            self.assertTrue(problems)
        paths["results"].write_text(
            harness.dump_results(results), encoding="utf-8"
        )
        if regenerate_report:
            paths["report"].write_text(
                build_expected_report(self.workspace, results),
                encoding="utf-8",
            )
        return results, problems

    def test_offline_mode_writes_four_valid_artifacts(self):
        workspace = self.workspace
        query_before = workspace["query_vectors_path"].read_bytes()
        proc = self._produce_artifacts()
        self.assertIn("VERDICT: PASS", proc.stdout)
        self.assertIn("SUMMARY: hits=16/16 verdict=PASS", proc.stdout)

        paths = artifact_paths(workspace["out_dir"])
        self.assertEqual(
            sorted(p.name for p in workspace["out_dir"].iterdir()),
            sorted(
                [
                    "tiny.results.json",
                    "tiny.tally.txt",
                    "tiny.report.md",
                    "tiny.query-vectors.jsonl",
                ]
            ),
        )
        for name, path in paths.items():
            with self.subTest(artifact=name):
                self.assertTrue(path.is_file())
                self.assertGreater(path.stat().st_size, 0)
                self.assertTrue(path.read_bytes().endswith(b"\n"))
        self.assertEqual(
            workspace["query_vectors_path"].read_bytes(), query_before
        )

        results = harness.load_results(str(paths["results"]))
        self.assertEqual(results["format"], harness.RESULTS_FORMAT)
        self.assertEqual(results["test_set_id"], "tiny-ts")
        self.assertEqual(results["k"], 4)
        self.assertEqual(results["display_k"], 20)
        self.assertEqual(results["bar"], {"hits": 12, "of": 16})
        self.assertEqual(results["meta"], expected_meta(workspace))
        self.assertEqual(harness.check_consistent(results), [])
        self.assertEqual(len(results["questions"]), 20)
        self.assertEqual(
            [q["id"] for q in results["questions"]],
            [f"Q{i:02d}" for i in range(1, 21)],
        )
        for entry in results["questions"]:
            if entry["answerable"]:
                self.assertTrue(entry["hit"])
                self.assertEqual(entry["gold_rank"], 1)
                self.assertEqual(entry["gold_rank_display"], 1)
                self.assertAlmostEqual(entry["rr"], 1.0)
            else:
                self.assertIsNone(entry["hit"])
                self.assertIsNone(entry["gold_rank"])
                self.assertEqual(entry["rr"], 0.0)
            self.assertEqual(len(entry["ranking"]), 20)
            self.assertEqual(
                [item["rank"] for item in entry["ranking"]],
                list(range(1, 21)),
            )
        expected_tally = {
            "answerable": 16,
            "hits": 16,
            "hit_rate_at_k": 1.0,
            "mrr_at_k": 1.0,
            "mrr_within_display_k_informational": 1.0,
            "bar_hits": 12,
            "bar_of": 16,
            "verdict": "PASS",
            "per_question": {f"Q{i:02d}": True for i in range(1, 17)},
        }
        self.assertEqual(results["tally"], expected_tally)

        tally_text = paths["tally"].read_text(encoding="utf-8")
        self.assertEqual(tally_text, harness.render_tally(results))
        self.assertIn("VERDICT: PASS", tally_text)

        report = paths["report"].read_text(encoding="utf-8")
        self.assertTrue(report.endswith("\n"))
        self.assertTrue(report.splitlines()[0].strip())
        for question in workspace["records"][:16]:
            self.assertIn(question["text"], report)
        for i in range(1, 21):
            self.assertIn(f"Q{i:02d}", report)
        self.assertIn("tiny:01:001", report)
        self.assertIn("context, not scored", report)
        self.assertIn("can-fail", report.lower())

    def test_offline_mode_is_deterministic(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        first = {
            name: path.read_bytes() for name, path in paths.items()
        }
        proc = run_driver(
            driver_args(self.workspace) + ["--offline"],
            cwd=self.workspace["cwd"],
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        second = {
            name: path.read_bytes() for name, path in paths.items()
        }
        self.assertEqual(second, first)

    def test_offline_writes_only_inside_out_dir(self):
        before = snapshot_tree(self.base)
        self._produce_artifacts()
        after = snapshot_tree(self.base)
        changed = {
            path
            for path in set(before) | set(after)
            if before.get(path) != after.get(path)
        }
        self.assertTrue(changed)
        for path in changed:
            with self.subTest(path=path):
                self.assertTrue(
                    path.startswith("out/"),
                    msg=f"offline mode wrote outside the out dir: {path}",
                )
        self.assertEqual(
            sorted(p.name for p in self.workspace["cwd"].iterdir()), []
        )

    def test_check_offline_identical_exits_0_and_writes_nothing(self):
        self._produce_artifacts()
        before = snapshot_tree(self.base)
        proc = run_driver(
            driver_args(self.workspace) + ["--offline", "--check"],
            cwd=self.workspace["cwd"],
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        self.assertEqual(snapshot_tree(self.base), before)

    def test_check_offline_changed_ranking_exits_1(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        results = harness.load_results(str(paths["results"]))
        # Change the measured ranking of an unanswerable question only, keeping
        # it consistent with the stored hit/gold/rank/tally fields: both swapped
        # entries have score 0.0, so the ranking stays valid and check_consistent
        # stays clean, while the first-k id sequence differs from the fresh run.
        entry = next(
            q for q in results["questions"] if q["id"] == "Q17"
        )
        ranking = entry["ranking"]
        self.assertEqual(ranking[1]["score"], ranking[2]["score"])
        ranking[1], ranking[2] = ranking[2], ranking[1]
        ranking[1]["rank"] = 2
        ranking[2]["rank"] = 3
        self.assertEqual(harness.check_consistent(results), [])
        paths["results"].write_text(
            harness.dump_results(results), encoding="utf-8"
        )
        before = snapshot_tree(self.base)
        proc = run_driver(
            driver_args(self.workspace) + ["--offline", "--check"],
            cwd=self.workspace["cwd"],
        )
        self.assertEqual(
            proc.returncode,
            1,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        self.assertTrue((proc.stdout + proc.stderr).strip())
        self.assertEqual(snapshot_tree(self.base), before)

    def test_check_offline_missing_vector_file_exits_4(self):
        self._produce_artifacts()
        workspace = self.workspace
        workspace["query_vectors_path"].unlink()
        before = snapshot_tree(self.base)
        proc = run_driver(
            driver_args(workspace) + ["--offline", "--check"],
            cwd=workspace["cwd"],
        )
        self.assertEqual(
            proc.returncode,
            4,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        combined = (proc.stdout + proc.stderr).lower()
        self.assertTrue(
            "vector" in combined or "missing" in combined or "error" in combined,
            msg=f"error message should say what is missing: {combined!r}",
        )
        self.assertEqual(snapshot_tree(self.base), before)
        self.assertFalse(workspace["query_vectors_path"].exists())

    def test_can_fail_mode_exits_0_with_fail_tally(self):
        workspace = self.workspace
        can_fail_file = self.base / "can-fail.txt"
        before = snapshot_tree(self.base)
        proc = run_driver(
            driver_args(workspace)
            + ["--offline", "--can-fail", str(can_fail_file)],
            cwd=workspace["cwd"],
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertTrue(can_fail_file.is_file())
        text = can_fail_file.read_text(encoding="utf-8")
        self.assertTrue(text.endswith("\n"))
        first_line = text.splitlines()[0].lower()
        self.assertIn("shuffled", first_line)
        self.assertIn("deliberately", first_line)
        self.assertIn("VERDICT: FAIL", text)
        self.assertIn("hits:", text)
        after = snapshot_tree(self.base)
        after.pop("can-fail.txt", None)
        before.pop("can-fail.txt", None)
        self.assertEqual(after, before)

    def test_can_fail_exits_1_when_shuffle_is_identity(self):
        workspace = self.workspace
        can_fail_file = self.base / "can-fail-identity.txt"

        def identity_shuffle(_self, _items):
            return None

        argv = driver_args(workspace) + [
            "--offline",
            "--can-fail",
            str(can_fail_file),
        ]
        with mock.patch.object(
            random.Random, "shuffle", identity_shuffle
        ):
            code, out, err = call_driver_main(argv)
        self.assertEqual(
            code, 1, msg=f"stdout={out!r} stderr={err!r}"
        )
        self.assertTrue(can_fail_file.is_file())
        text = can_fail_file.read_text(encoding="utf-8")
        self.assertIn("shuffled", text.splitlines()[0].lower())
        self.assertIn("VERDICT: PASS", text)

    def test_regenerated_report_summary_prints_9_over_16_without_none(self):
        force_misses(
            self.workspace, [f"Q{i:02d}" for i in range(5, 12)]
        )
        self._produce_artifacts_any_verdict()
        paths = artifact_paths(self.workspace["out_dir"])
        results = harness.load_results(str(paths["results"]))
        self.assertEqual(results["tally"]["hits"], 9)
        self.assertEqual(results["tally"]["verdict"], "FAIL")
        self.assertEqual(harness.check_consistent(results), [])
        report = paths["report"].read_text(encoding="utf-8")
        self.assertIn("hits: 9/16", report)
        self.assertNotIn("None", report)

    def test_check_offline_tampered_tally_verdict_exits_1(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        text = paths["tally"].read_text(encoding="utf-8")
        self.assertIn("VERDICT: PASS", text)
        paths["tally"].write_text(
            text.replace("VERDICT: PASS", "VERDICT: FAIL", 1),
            encoding="utf-8",
        )
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_report_exits_1(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        text = paths["report"].read_text(encoding="utf-8")
        self.assertIn("VERDICT: PASS", text)
        paths["report"].write_text(
            text.replace("VERDICT: PASS", "VERDICT: FAIL", 1),
            encoding="utf-8",
        )
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_meta_constants_exit_1(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        baseline_results = paths["results"].read_bytes()
        baseline_report = paths["report"].read_bytes()
        tampered_meta = {
            "similarity": "dot",
            "tie_break": "id descending",
            "k": 3,
            "display_k": 19,
            "window": 0,
            "test_set_sha256": "0" * 64,
            "store_records_sha256": "0" * 64,
        }
        for key, value in tampered_meta.items():
            with self.subTest(meta_key=key):
                results = harness.load_results(str(paths["results"]))
                self.assertNotEqual(results["meta"][key], value)
                results["meta"][key] = value
                self.assertEqual(harness.check_consistent(results), [])
                paths["results"].write_text(
                    harness.dump_results(results), encoding="utf-8"
                )
                # Keep the committed report identical to the report built
                # from the tampered results so only the meta check can catch
                # this change.
                paths["report"].write_text(
                    build_expected_report(self.workspace, results),
                    encoding="utf-8",
                )
                try:
                    self._assert_check_exit_1_without_writes()
                finally:
                    paths["results"].write_bytes(baseline_results)
                    paths["report"].write_bytes(baseline_report)

    def test_check_offline_tampered_meta_query_prefix_exits_1(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        results = harness.load_results(str(paths["results"]))
        self.assertEqual(results["meta"]["query_prefix"], "none")
        results["meta"]["query_prefix"] = "query: "
        self.assertEqual(harness.check_consistent(results), [])
        paths["results"].write_text(
            harness.dump_results(results), encoding="utf-8"
        )
        # Keep the report consistent with the tampered results so the report
        # comparison cannot catch the meta change on its own.
        paths["report"].write_text(
            build_expected_report(self.workspace, results),
            encoding="utf-8",
        )
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_meta_weights_sha_exits_1_with_message(self):
        self._produce_artifacts()
        tampered_value = "0" * 64
        self.assertNotEqual(EMBEDDER_INFO["weights_sha256"], tampered_value)

        def mutate(results):
            results["meta"]["embedder_weights_sha256"] = tampered_value

        self._tamper_committed_results(mutate)
        proc = self._assert_check_exit_1_without_writes()
        combined = proc.stdout + proc.stderr
        lines = [line for line in combined.splitlines() if line.strip()]
        self.assertTrue(
            any("embedder_weights_sha256" in line for line in lines),
            msg="expected an explicit message naming "
            f"meta.embedder_weights_sha256; got {lines!r}",
        )
        self.assertIn(EMBEDDER_INFO["weights_sha256"], combined)

    def test_check_offline_tampered_rr_only_consistency_catches_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            entry = next(
                question
                for question in results["questions"]
                if question["answerable"]
            )
            entry["rr"] = 0.5 if entry["rr"] != 0.5 else 0.25

        _results, problems = self._tamper_committed_results(
            mutate, expect_consistent=False
        )
        self.assertTrue(
            any("rr" in problem for problem in problems),
            msg=f"expected check_consistent to report rr; got {problems!r}",
        )
        proc = self._assert_check_exit_1_without_writes()
        combined = proc.stdout + proc.stderr
        self.assertTrue(
            any("rr" in line for line in combined.splitlines()),
            msg="expected the check_consistent rr problem to be printed; "
            f"got {combined!r}",
        )

    def test_check_offline_tampered_gold_line_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            entry = next(
                question
                for question in results["questions"]
                if question["answerable"]
            )
            entry["gold"]["line_start"] = entry["gold"]["line_start"] + 1000

        self._tamper_committed_results(mutate)
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_bar_hits_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            self.assertEqual(results["bar"], {"hits": 12, "of": 16})
            results["bar"]["hits"] = 11

        self._tamper_committed_results(mutate)
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_bar_of_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            self.assertEqual(results["bar"], {"hits": 12, "of": 16})
            results["bar"]["of"] = 15

        self._tamper_committed_results(mutate)
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_meta_test_set_id_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            self.assertEqual(results["meta"]["test_set_id"], "tiny-ts")
            results["meta"]["test_set_id"] = "tampered-test-set"

        self._tamper_committed_results(mutate)
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_meta_embedder_model_id_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            self.assertEqual(
                results["meta"]["embedder_model_id"],
                EMBEDDER_INFO["model_id"],
            )
            results["meta"]["embedder_model_id"] = "tampered/model"

        self._tamper_committed_results(mutate)
        self._assert_check_exit_1_without_writes()

    def test_check_offline_tampered_meta_embedder_revision_exits_1(self):
        self._produce_artifacts()

        def mutate(results):
            self.assertEqual(
                results["meta"]["embedder_revision"],
                EMBEDDER_INFO["revision"],
            )
            results["meta"]["embedder_revision"] = "0" * 40

        self._tamper_committed_results(mutate)
        self._assert_check_exit_1_without_writes()

    def test_check_offline_changed_question_text_exits_1(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        results = harness.load_results(str(paths["results"]))
        entry = results["questions"][0]
        entry["question"] = entry["question"] + " (changed)"
        self.assertEqual(harness.check_consistent(results), [])
        paths["results"].write_text(
            harness.dump_results(results), encoding="utf-8"
        )
        # Regenerate the report from the committed results so the report
        # comparison itself cannot hide the changed question text.
        paths["report"].write_text(
            build_expected_report(self.workspace, results),
            encoding="utf-8",
        )
        self._assert_check_exit_1_without_writes()

    def test_check_offline_missing_committed_artifact_exits_4(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        saved = {
            name: path.read_bytes() for name, path in paths.items()
        }
        for name in ("tally", "report", "results", "query_vectors"):
            with self.subTest(artifact=name):
                paths[name].unlink()
                try:
                    before = snapshot_tree(self.base)
                    proc = self._run_check_offline()
                    combined = proc.stdout + proc.stderr
                    self.assertEqual(
                        proc.returncode,
                        4,
                        msg=f"missing {name}: stdout={proc.stdout!r} "
                        f"stderr={proc.stderr!r}",
                    )
                    self.assertNotIn("Traceback", combined)
                    self.assertTrue(
                        combined.strip(),
                        msg=f"missing {name} must produce an error message",
                    )
                    self.assertEqual(snapshot_tree(self.base), before)
                finally:
                    paths[name].write_bytes(saved[name])

    def test_check_offline_reports_each_mismatch_on_its_own_line(self):
        self._produce_artifacts()
        paths = artifact_paths(self.workspace["out_dir"])
        tally_text = paths["tally"].read_text(encoding="utf-8")
        self.assertIn("VERDICT: PASS", tally_text)
        paths["tally"].write_text(
            tally_text.replace("VERDICT: PASS", "VERDICT: FAIL", 1),
            encoding="utf-8",
        )
        report_text = paths["report"].read_text(encoding="utf-8")
        self.assertIn("Q01", report_text)
        paths["report"].write_text(
            report_text.replace("Q01", "Q01-tampered", 1),
            encoding="utf-8",
        )
        proc = self._assert_check_exit_1_without_writes()
        lines = [
            line
            for line in (proc.stdout + proc.stderr).splitlines()
            if line.strip()
        ]
        self.assertGreaterEqual(
            len(lines),
            2,
            msg="each mismatch must be printed on its own line; got "
            f"{lines!r}",
        )

    def test_check_offline_failing_verdict_still_exits_0(self):
        force_misses(
            self.workspace, [f"Q{i:02d}" for i in range(5, 12)]
        )
        self._produce_artifacts_any_verdict()
        paths = artifact_paths(self.workspace["out_dir"])
        results = harness.load_results(str(paths["results"]))
        self.assertEqual(results["tally"]["hits"], 9)
        self.assertEqual(results["tally"]["verdict"], "FAIL")
        before = snapshot_tree(self.base)
        proc = self._run_check_offline()
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"a FAIL verdict must not fail the check: "
            f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        self.assertEqual(snapshot_tree(self.base), before)

    def test_usage_errors_exit_2(self):
        workspace = self.workspace
        model_dir = str(self.base / "missing-model")
        cases = [
            [],
            ["--check"],
            ["--can-fail", str(self.base / "cf.txt")],
            driver_args(workspace)
            + ["--offline", "--model-dir", model_dir],
        ]
        for args in cases:
            with self.subTest(args=args):
                proc = run_driver(args, cwd=workspace["cwd"])
                self.assertEqual(
                    proc.returncode,
                    2,
                    msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
                )
                self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        self.assertEqual(
            sorted(p.name for p in workspace["cwd"].iterdir()), []
        )
        self.assertFalse((self.base / "cf.txt").exists())


def _unavailable_runtime_modules():
    unavailable = []
    for module_name in REQUIRED_RUNTIME_MODULES:
        try:
            spec = importlib.util.find_spec(module_name)
        except (ImportError, ValueError) as exc:
            unavailable.append(f"{module_name} ({exc})")
            continue
        if spec is None:
            unavailable.append(f"{module_name} (not importable)")
    if unavailable:
        return unavailable
    for module_name in REQUIRED_RUNTIME_MODULES:
        try:
            importlib.import_module(module_name)
        except ImportError as exc:
            unavailable.append(f"{module_name} ({exc})")
    return unavailable


class LiveModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model_dir = os.environ.get("LAB01_MODEL_DIR")
        if not model_dir:
            raise unittest.SkipTest(
                "LAB01_MODEL_DIR is not set; live model tests are skipped"
            )
        if not Path(model_dir).is_dir():
            raise unittest.SkipTest(
                f"LAB01_MODEL_DIR={model_dir!r} is not an existing directory; "
                "live model tests are skipped"
            )
        missing = _unavailable_runtime_modules()
        if missing:
            raise unittest.SkipTest(
                "missing model runtime module(s) for the live model tests: "
                + ", ".join(missing)
            )
        cls.model_dir = model_dir

    def test_real_model_check_of_committed_artifacts_exits_0(self):
        required = [
            COMMITTED_OUT_DIR / f"{COMMITTED_STEM}.results.json",
            COMMITTED_OUT_DIR / f"{COMMITTED_STEM}.tally.txt",
            COMMITTED_OUT_DIR / f"{COMMITTED_STEM}.report.md",
            COMMITTED_OUT_DIR / f"{COMMITTED_STEM}.query-vectors.jsonl",
        ]
        missing = [
            path.name for path in required if not path.is_file()
        ]
        if missing:
            self.fail(
                "missing committed artifact(s) for the live check: "
                + ", ".join(missing)
            )
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(RUN_MEASUREMENT_PATH),
                "--check",
                "--model-dir",
                self.model_dir,
            ],
            capture_output=True,
            text=True,
            timeout=900,
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )


if __name__ == "__main__":
    unittest.main()
