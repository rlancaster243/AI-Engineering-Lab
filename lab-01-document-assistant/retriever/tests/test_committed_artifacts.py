"""Checks for the committed WP-4 artifacts.

The WP-4 artifacts are committed under retriever/output/; these tests verify
that the WP-3 store and chunker output pins are unchanged, that the committed
results/tally/query vectors are consistent and pass the offline check, that the
can-fail record says VERDICT: FAIL, and that an independent oracle (which does
not call the harness code) reproduces the per-question hits and the verdict.
Missing artifacts are named in the failure message.

Standard library only. No network. The real model is never run here.
"""

import hashlib
import json
import math
import subprocess
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_REPO_ROOT = _LAB_DIR.parent
for _subdir in ("retriever", "eval"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import harness  # noqa: E402  (import after sys.path setup)
import retriever  # noqa: E402

STORE_DIR = _LAB_DIR / "store" / "output" / "pg43-chapters-1-5.store"
RECORDS_PATH = STORE_DIR / "records.jsonl"
MANIFEST_PATH = STORE_DIR / "manifest.json"
CHUNKER_OUTPUT_PATH = (
    _LAB_DIR / "chunker" / "output" / "pg43-chapters-1-5.chunks.jsonl"
)
TEST_SET_PATH = _LAB_DIR / "tests" / "test-set.json"
OUT_DIR = _LAB_DIR / "retriever" / "output"
STEM = "pg43-chapters-1-5"
RUN_MEASUREMENT_PATH = _LAB_DIR / "retriever" / "run_measurement.py"

EXPECTED_RECORDS_SHA256 = (
    "eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1"
)
EXPECTED_MANIFEST_SHA256 = (
    "8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62"
)
EXPECTED_CHUNKER_OUTPUT_SHA256 = (
    "a9cfd3edda52573457890a60d50c6603aab7bf1421ad453ca22b1ce92538f9a6"
)

ARTIFACTS = {
    "results": (
        "results file",
        OUT_DIR / f"{STEM}.results.json",
    ),
    "tally": ("tally text file", OUT_DIR / f"{STEM}.tally.txt"),
    "report": ("report file", OUT_DIR / f"{STEM}.report.md"),
    "query_vectors": (
        "recorded query vectors file",
        OUT_DIR / f"{STEM}.query-vectors.jsonl",
    ),
}


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _require_artifacts(test, keys):
    missing = []
    for key in keys:
        label, path = ARTIFACTS[key]
        if not path.is_file():
            missing.append(f"{label} {path.name!r} at {path}")
    if missing:
        test.fail(
            "MISSING COMMITTED ARTIFACT(S): "
            + "; ".join(missing)
            + ". The integrator must generate and commit the WP-4 artifacts "
            "before these tests can pass."
        )


def _require_file(test, path, what):
    if not path.is_file():
        test.fail(f"MISSING COMMITTED FILE: {what} at {path}")
    return path


def _read_json(test, path, what):
    _require_file(test, path, what)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        test.fail(f"cannot read {what} {path}: {exc}")


class Wp3PinsTests(unittest.TestCase):
    def test_wp3_store_and_chunker_output_hashes_are_unchanged(self):
        pins = (
            (
                RECORDS_PATH,
                EXPECTED_RECORDS_SHA256,
                "WP-3 store records.jsonl (protocol pin)",
            ),
            (
                MANIFEST_PATH,
                EXPECTED_MANIFEST_SHA256,
                "WP-3 store manifest.json (protocol pin)",
            ),
            (
                CHUNKER_OUTPUT_PATH,
                EXPECTED_CHUNKER_OUTPUT_SHA256,
                "committed chunker output (contract pin)",
            ),
        )
        for path, expected, what in pins:
            if not path.is_file():
                self.fail(f"MISSING COMMITTED FILE: {what} at {path}")
            actual = _sha256_bytes(path.read_bytes())
            self.assertEqual(
                actual,
                expected,
                msg=f"{what} at {path} was modified: sha256 {actual} != {expected}",
            )


class CommittedResultsTests(unittest.TestCase):
    def test_committed_results_pass_check_consistent(self):
        _require_artifacts(self, ["results"])
        path = ARTIFACTS["results"][1]
        try:
            results = harness.load_results(str(path))
        except Exception as exc:  # noqa: BLE001 - report clearly
            self.fail(
                f"MISSING OR UNREADABLE COMMITTED ARTIFACT: results file "
                f"{path.name!r} at {path}: {exc}"
            )
        self.assertEqual(
            results.get("format"),
            harness.RESULTS_FORMAT,
            msg=f"committed results format must be {harness.RESULTS_FORMAT!r}",
        )
        problems = harness.check_consistent(results)
        self.assertEqual(
            problems,
            [],
            msg=f"committed results file {path.name!r} is inconsistent: "
            f"{problems}",
        )

    def test_results_meta_store_records_sha256_matches_manifest(self):
        _require_artifacts(self, ["results"])
        results = _read_json(
            self, ARTIFACTS["results"][1], "committed results file"
        )
        manifest = _read_json(self, MANIFEST_PATH, "WP-3 store manifest")
        meta = results.get("meta")
        self.assertIsInstance(
            meta, dict, msg="committed results must have a meta object"
        )
        self.assertEqual(
            meta.get("store_records_sha256"),
            manifest.get("records_sha256"),
            msg="meta.store_records_sha256 must equal the store manifest's "
            "records_sha256",
        )
        manifest_embedder = manifest.get("embedder", {})
        if "embedder_weights_sha256" in meta:
            self.assertEqual(
                meta.get("embedder_weights_sha256"),
                manifest_embedder.get("weights_sha256"),
                msg="meta.embedder_weights_sha256 must equal the store "
                "manifest embedder weights_sha256",
            )

    def test_tally_text_equals_render_tally_of_results(self):
        _require_artifacts(self, ["results", "tally"])
        results_path = ARTIFACTS["results"][1]
        try:
            results = harness.load_results(str(results_path))
        except Exception as exc:  # noqa: BLE001
            self.fail(
                f"MISSING OR UNREADABLE COMMITTED ARTIFACT: results file "
                f"{results_path.name!r} at {results_path}: {exc}"
            )
        tally_path = ARTIFACTS["tally"][1]
        expected = harness.render_tally(results)
        actual = tally_path.read_text(encoding="utf-8")
        self.assertEqual(
            actual,
            expected,
            msg=f"committed tally file {tally_path.name!r} must equal "
            "harness.render_tally(results)",
        )


class CommittedQueryVectorsTests(unittest.TestCase):
    def test_every_question_has_vector_of_right_length_and_unit_norm(self):
        _require_artifacts(self, ["query_vectors"])
        path = ARTIFACTS["query_vectors"][1]
        try:
            vectors = retriever.load_query_vectors(str(path))
        except Exception as exc:  # noqa: BLE001
            self.fail(
                f"MISSING OR INVALID COMMITTED ARTIFACT: recorded query "
                f"vectors file {path.name!r} at {path}: {exc}"
            )
        manifest = _read_json(self, MANIFEST_PATH, "WP-3 store manifest")
        test_set = _read_json(
            self, TEST_SET_PATH, "WP-1 test set"
        )
        vector_dim = manifest.get("vector_dim")
        self.assertIsInstance(
            vector_dim, int, msg="manifest vector_dim must be an int"
        )
        missing_questions = []
        for question in test_set["questions"]:
            qid = question["id"]
            text = question["question"]
            if text not in vectors:
                missing_questions.append(qid)
                continue
            vector = vectors[text]
            with self.subTest(question=qid):
                self.assertEqual(
                    len(vector),
                    vector_dim,
                    msg=f"{qid} recorded vector length {len(vector)} != "
                    f"manifest vector_dim {vector_dim}",
                )
                for component in vector:
                    self.assertIsInstance(
                        component, float,
                        msg=f"{qid} vector components must be floats",
                    )
                    self.assertTrue(
                        math.isfinite(component),
                        msg=f"{qid} vector component is not finite",
                    )
                norm = math.sqrt(math.fsum(x * x for x in vector))
                self.assertLessEqual(
                    abs(norm - 1.0),
                    1e-4,
                    msg=f"{qid} recorded vector norm {norm} is not 1 within "
                    "1e-4",
                )
        if missing_questions:
            self.fail(
                f"missing recorded query vector(s) in {path.name!r} for "
                f"test-set question(s): {', '.join(missing_questions)}"
            )


class CommittedCheckAndCanFailTests(unittest.TestCase):
    def test_offline_check_passes_on_committed_artifacts(self):
        _require_artifacts(
            self, ["results", "tally", "report", "query_vectors"]
        )
        before = {
            path.name: _sha256_bytes(path.read_bytes())
            for path in sorted(OUT_DIR.iterdir())
            if path.is_file()
        }
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                str(RUN_MEASUREMENT_PATH),
                "--check",
                "--offline",
            ],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(_REPO_ROOT),
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"offline --check on committed artifacts failed: "
            f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        after = {
            path.name: _sha256_bytes(path.read_bytes())
            for path in sorted(OUT_DIR.iterdir())
            if path.is_file()
        }
        self.assertEqual(
            after, before, msg="offline --check must not write any file"
        )

    def test_can_fail_record_exists_and_says_verdict_fail(self):
        if not OUT_DIR.is_dir():
            self.fail(
                f"MISSING COMMITTED ARTIFACT: output directory does not "
                f"exist at {OUT_DIR}"
            )
        files = sorted(p for p in OUT_DIR.iterdir() if p.is_file())
        examined = []
        for path in files:
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            examined.append(path.name)
            if "VERDICT: FAIL" in text:
                first_line = text.splitlines()[0].lower() if text else ""
                if "shuffled" in text.lower() and "shuffled" in first_line:
                    self.assertIn("VERDICT: FAIL", text)
                    return
        self.fail(
            "MISSING COMMITTED ARTIFACT: the can-fail record in "
            f"{OUT_DIR} was not found: no file says it is a deliberately "
            "shuffled ranking with 'VERDICT: FAIL' (files examined: "
            + (", ".join(examined) if examined else "none")
            + ")"
        )


class IndependentOracleTests(unittest.TestCase):
    def test_independent_hit_oracle_matches_committed_results(self):
        _require_artifacts(self, ["results"])
        _require_file(self, RECORDS_PATH, "WP-3 store records.jsonl")
        results_path = ARTIFACTS["results"][1]
        try:
            results = json.loads(results_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.fail(
                f"MISSING OR UNREADABLE COMMITTED ARTIFACT: results file "
                f"{results_path.name!r} at {results_path}: {exc}"
            )
        try:
            test_set = json.loads(TEST_SET_PATH.read_text(encoding="utf-8"))
            records = [
                json.loads(line)
                for line in RECORDS_PATH.read_text(
                    encoding="utf-8"
                ).splitlines()
                if line.strip()
            ]
        except (OSError, ValueError) as exc:
            self.fail(f"cannot read store or test set for the oracle: {exc}")

        self.assertTrue(records, msg="store records must not be empty")
        by_id = {}
        hash_counts = {}
        for record in records:
            by_id[record["id"]] = record
            text_hash = record["text_sha256"]
            hash_counts[text_hash] = hash_counts.get(text_hash, 0) + 1

        self.assertEqual(results.get("format"), "lab01-wp4-results/1")
        self.assertEqual(results.get("k"), 4)
        self.assertEqual(results.get("display_k"), 20)
        self.assertEqual(results.get("bar"), {"hits": 12, "of": 16})
        entries = results.get("questions", [])
        test_questions = test_set["questions"]
        self.assertEqual(
            [entry.get("id") for entry in entries],
            [question["id"] for question in test_questions],
            msg="committed results must list every test-set question in order",
        )
        entries_by_id = {entry["id"]: entry for entry in entries}
        answerable_count = 0
        hits = 0
        rr_sum = 0.0
        for question in test_questions:
            qid = question["id"]
            entry = entries_by_id[qid]
            self.assertEqual(
                entry.get("answerable"),
                question["answerable"],
                msg=f"{qid} answerable flag differs from the test set",
            )
            if not question["answerable"]:
                self.assertIsNone(
                    entry.get("hit"),
                    msg=f"unanswerable {qid} must not have a HIT/MISS",
                )
                self.assertIsNone(
                    entry.get("gold_rank"),
                    msg=f"unanswerable {qid} must have no gold rank",
                )
                self.assertIsNone(
                    entry.get("gold_rank_display"),
                    msg=f"unanswerable {qid} must have no display gold rank",
                )
                self.assertEqual(entry.get("rr"), 0.0)
                continue
            answerable_count += 1
            gold_hash = _sha256_text(question["gold_passage"]["text"])
            self.assertEqual(
                hash_counts.get(gold_hash, 0),
                1,
                msg=f"gold hash for {qid} must appear exactly once in the "
                f"store, found {hash_counts.get(gold_hash, 0)}",
            )
            ranking = entry.get("ranking", [])
            self.assertGreaterEqual(
                len(ranking),
                4,
                msg=f"{qid} ranking must have at least the top 4 entries",
            )
            top4_hashes = []
            for hit_entry in ranking[:4]:
                hit_id = hit_entry.get("id")
                self.assertIn(
                    hit_id,
                    by_id,
                    msg=f"{qid} ranking id {hit_id!r} is not in the store",
                )
                record_hash = by_id[hit_id]["text_sha256"]
                self.assertEqual(
                    hit_entry.get("text_sha256"),
                    record_hash,
                    msg=f"{qid} ranking text_sha256 for {hit_id!r} does not "
                    "match the store record",
                )
                top4_hashes.append(record_hash)
            expected_hit = gold_hash in top4_hashes
            expected_gold_rank = (
                top4_hashes.index(gold_hash) + 1 if expected_hit else None
            )
            self.assertIs(
                entry.get("hit"),
                expected_hit,
                msg=f"{qid} committed hit {entry.get('hit')!r} differs from "
                f"the independent oracle {expected_hit!r}",
            )
            self.assertEqual(
                entry.get("gold_rank"),
                expected_gold_rank,
                msg=f"{qid} committed gold_rank {entry.get('gold_rank')!r} "
                f"differs from the independent oracle {expected_gold_rank!r}",
            )
            display_rank = None
            for position, hit_entry in enumerate(ranking, 1):
                record = by_id.get(hit_entry.get("id"))
                if (
                    record is not None
                    and record["text_sha256"] == gold_hash
                ):
                    display_rank = position
                    break
            self.assertEqual(
                entry.get("gold_rank_display"),
                display_rank,
                msg=f"{qid} committed gold_rank_display differs from the "
                "independent oracle",
            )
            if expected_hit:
                hits += 1
                expected_rr = 1.0 / expected_gold_rank
                rr_sum += expected_rr
                self.assertAlmostEqual(
                    entry.get("rr"),
                    expected_rr,
                    places=12,
                    msg=f"{qid} committed rr differs from the independent "
                    "oracle",
                )
            else:
                self.assertEqual(entry.get("rr"), 0.0)

        self.assertEqual(
            answerable_count,
            16,
            msg="the test set must have 16 answerable questions",
        )
        expected_verdict = "PASS" if hits >= 12 else "FAIL"
        tally = results.get("tally", {})
        self.assertEqual(
            tally.get("hits"),
            hits,
            msg=f"committed tally hits {tally.get('hits')!r} differs from the "
            f"independent oracle count {hits}",
        )
        self.assertEqual(
            tally.get("hit_rate_at_k"),
            float(f"{hits / 16:.9g}"),
            msg="committed hit_rate_at_k differs from the independent oracle",
        )
        self.assertEqual(
            tally.get("mrr_at_k"),
            float(f"{rr_sum / 16:.9g}"),
            msg="committed mrr_at_k differs from the independent oracle",
        )
        self.assertEqual(
            tally.get("verdict"),
            expected_verdict,
            msg=f"committed verdict {tally.get('verdict')!r} differs from the "
            f"independent oracle verdict {expected_verdict!r}",
        )
        self.assertEqual(tally.get("bar_hits"), 12)
        self.assertEqual(tally.get("bar_of"), 16)


if __name__ == "__main__":
    unittest.main()
