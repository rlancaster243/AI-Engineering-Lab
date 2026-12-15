"""Checks for the committed WP-4b artifacts.

The WP-4b artifacts are committed under retriever/output/wp4b/; these tests
verify the offline check, the seen-set baseline against the committed PR #4
results, the held-out question texts, and the rule text copied from the
pre-registration.  There is deliberately NO assertion on the window-rule
numbers.

Standard library only. No network. The real model is never run here.
"""

import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_REPO_ROOT = _LAB_DIR.parent
for _subdir in ("retriever", "eval", "store", "embedder"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import harness  # noqa: E402  (import after sys.path setup)
import retriever  # noqa: E402

DRIVER_PATH = _LAB_DIR / "retriever" / "run_window_measurement.py"
OUT_DIR = _LAB_DIR / "retriever" / "output" / "wp4b"
ARTIFACTS = {
    "results": ("results file", OUT_DIR / "wp4b.results.json"),
    "tally": ("tally text file", OUT_DIR / "wp4b.tally.txt"),
    "report": ("report file", OUT_DIR / "wp4b.report.md"),
    "heldout_vectors": (
        "recorded held-out query vectors file",
        OUT_DIR / "wp4b.heldout-query-vectors.jsonl",
    ),
}
PR4_RESULTS_PATH = (
    _LAB_DIR / "retriever" / "output" / "pg43-chapters-1-5.results.json"
)
HELDOUT_SET_PATH = _LAB_DIR / "tests" / "test-set-heldout.json"
PREREG_PATH = _LAB_DIR / "docs" / "engineering" / "wp4b-preregistration.md"
RULE_BULLET_PREFIXES = (
    "- Window size:",
    "- How the ranks merge:",
    "- Final ranking:",
)


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _require_driver(test):
    if not DRIVER_PATH.is_file():
        test.fail(
            f"MISSING IMPLEMENTATION: WP-4b driver not found at {DRIVER_PATH}. "
            "The integrator must commit the implementation before this test "
            "can pass."
        )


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
            + ". The integrator must generate and commit the WP-4b artifacts "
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


def _walk_strings(obj):
    if isinstance(obj, dict):
        for value in obj.values():
            yield from _walk_strings(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from _walk_strings(value)
    elif isinstance(obj, str):
        yield obj


def _rule_text_variants(prereg_path=PREREG_PATH):
    """Return the three WM-1 bullets of the prereg as (raw, marker-stripped)."""
    lines = Path(prereg_path).read_text(encoding="utf-8").splitlines()
    bullets = []
    for prefix in RULE_BULLET_PREFIXES:
        matches = [
            line
            for line in lines
            if line.startswith(prefix) or line.lstrip().startswith(prefix)
        ]
        if len(matches) != 1:
            raise AssertionError(
                f"expected exactly one WM-1 bullet starting {prefix!r} in "
                f"{prereg_path}, found {matches!r}"
            )
        bullets.append(matches[0].rstrip("\r"))
    raw = "\n".join(bullets)
    stripped_lines = []
    for line in bullets:
        marker = line.find("- ")
        stripped_lines.append(line[marker + 2 :] if marker != -1 else line)
    stripped = "\n".join(stripped_lines)
    return raw, stripped


def _find_rule_text(meta):
    candidates = [
        value
        for value in _walk_strings(meta)
        if len(value) >= 60
        and (
            "window" in value.lower()
            or "ordinal" in value.lower()
            or "wm-1" in value.lower()
        )
    ]
    if not candidates:
        return None
    return max(candidates, key=len)


class CommittedOfflineCheckTests(unittest.TestCase):
    def test_offline_check_exits_0_and_writes_nothing(self):
        _require_driver(self)
        _require_artifacts(
            self, ["results", "tally", "report", "heldout_vectors"]
        )
        if not OUT_DIR.is_dir():
            self.fail(
                f"MISSING COMMITTED ARTIFACT DIRECTORY: {OUT_DIR}"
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
                str(DRIVER_PATH),
                "--offline",
                "--check",
            ],
            capture_output=True,
            text=True,
            timeout=120,
            cwd=str(_REPO_ROOT),
        )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"offline --check on committed WP-4b artifacts failed: "
            f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        after = {
            path.name: _sha256_bytes(path.read_bytes())
            for path in sorted(OUT_DIR.iterdir())
            if path.is_file()
        }
        self.assertEqual(
            after, before, msg="--offline --check must not write any file"
        )


class CommittedBaselineTests(unittest.TestCase):
    def test_seen_baseline_equals_pr4_results_top4_ids_and_9_of_16(self):
        _require_artifacts(self, ["results"])
        _require_file(self, PR4_RESULTS_PATH, "committed PR #4 results file")
        results = _read_json(
            self, ARTIFACTS["results"][1], "committed WP-4b results file"
        )
        pr4 = _read_json(
            self, PR4_RESULTS_PATH, "committed PR #4 results file"
        )
        self.assertIsInstance(results, dict)
        self.assertIn("seen", results)
        self.assertIn("baseline", results["seen"])
        baseline = results["seen"]["baseline"]
        self.assertIsInstance(baseline, dict)
        self.assertEqual(baseline.get("format"), harness.RESULTS_FORMAT)
        self.assertEqual(baseline.get("k"), 4)
        self.assertEqual(baseline.get("display_k"), 20)
        self.assertEqual(
            harness.check_consistent(baseline),
            [],
            msg="the seen baseline block is not self-consistent",
        )
        baseline_questions = baseline.get("questions")
        pr4_questions = pr4.get("questions")
        self.assertIsInstance(baseline_questions, list)
        self.assertIsInstance(pr4_questions, list)
        self.assertEqual(
            [q.get("id") for q in baseline_questions],
            [q.get("id") for q in pr4_questions],
            msg="seen baseline question ids/order differ from PR #4 results",
        )
        pr4_by_id = {q.get("id"): q for q in pr4_questions}
        for question in baseline_questions:
            qid = question.get("id")
            pr4_question = pr4_by_id[qid]
            baseline_ids = [
                entry.get("id")
                for entry in question.get("ranking", [])[:4]
            ]
            pr4_ids = [
                entry.get("id")
                for entry in pr4_question.get("ranking", [])[:4]
            ]
            with self.subTest(question=qid):
                self.assertEqual(
                    baseline_ids,
                    pr4_ids,
                    msg=f"{qid} top-4 ids differ between WP-4b baseline and "
                    "PR #4 committed results",
                )
        tally = baseline.get("tally")
        self.assertIsInstance(tally, dict)
        self.assertEqual(
            tally.get("hits"),
            9,
            msg="the seen baseline must be 9 of 16",
        )
        self.assertEqual(tally.get("bar_of", harness.BAR_OF), 16)
        pr4_tally = pr4.get("tally")
        self.assertIsInstance(pr4_tally, dict)
        self.assertEqual(pr4_tally.get("hits"), 9)


class CommittedHeldoutTests(unittest.TestCase):
    def test_heldout_set_has_30_questions_and_texts_equal_file(self):
        _require_artifacts(self, ["results", "heldout_vectors"])
        heldout_file = _read_json(
            self, HELDOUT_SET_PATH, "committed held-out test set"
        )
        file_questions = heldout_file.get("questions")
        self.assertIsInstance(file_questions, list)
        self.assertEqual(
            len(file_questions),
            30,
            msg="tests/test-set-heldout.json must contain 30 questions",
        )
        file_text_by_id = {
            question.get("id"): question.get("question")
            for question in file_questions
        }
        file_ids = [question.get("id") for question in file_questions]

        results = _read_json(
            self, ARTIFACTS["results"][1], "committed WP-4b results file"
        )
        self.assertIn("heldout", results)
        for ranker in ("baseline", "window"):
            with self.subTest(ranker=ranker):
                block = results["heldout"].get(ranker)
                self.assertIsInstance(block, dict)
                questions = block.get("questions")
                self.assertIsInstance(questions, list)
                self.assertEqual(
                    len(questions),
                    30,
                    msg=f"held-out {ranker} must have 30 questions",
                )
                self.assertEqual(
                    [q.get("id") for q in questions],
                    file_ids,
                    msg=f"held-out {ranker} question ids/order differ from "
                    "tests/test-set-heldout.json",
                )
                for question in questions:
                    qid = question.get("id")
                    with self.subTest(ranker=ranker, question=qid):
                        self.assertEqual(
                            question.get("question"),
                            file_text_by_id.get(qid),
                            msg=f"{ranker} {qid} question text differs from "
                            "tests/test-set-heldout.json",
                        )

        # The committed held-out query-vectors file carries the same texts.
        try:
            vectors = retriever.load_query_vectors(
                str(ARTIFACTS["heldout_vectors"][1])
            )
        except Exception as exc:  # noqa: BLE001 - report clearly
            self.fail(
                f"cannot read committed held-out query vectors file "
                f"{ARTIFACTS['heldout_vectors'][1]}: {exc}"
            )
        self.assertEqual(
            len(vectors),
            30,
            msg="committed held-out query-vectors file must hold 30 vectors",
        )
        self.assertEqual(
            set(vectors),
            set(file_text_by_id.values()),
            msg="committed held-out vector question texts differ from "
            "tests/test-set-heldout.json",
        )


class CommittedRuleTextTests(unittest.TestCase):
    def test_committed_rule_text_equals_three_prereg_bullets(self):
        _require_artifacts(self, ["results", "report"])
        results = _read_json(
            self, ARTIFACTS["results"][1], "committed WP-4b results file"
        )
        meta = results.get("meta")
        self.assertIsInstance(meta, dict)
        rule_text = meta.get("rule_text")
        self.assertIsInstance(
            rule_text,
            str,
            msg="committed results meta has no rule_text copied from the "
            "pre-registration",
        )
        raw_bullets, stripped_bullets = _rule_text_variants(PREREG_PATH)
        self.assertIn(
            rule_text,
            (raw_bullets, stripped_bullets),
            msg="the committed rule text must equal the three WM-1 bullets "
            "(Window size, How the ranks merge, Final ranking) read verbatim "
            "from docs/engineering/wp4b-preregistration.md and joined with a "
            "newline",
        )
        self.assertEqual(
            len(rule_text.splitlines()),
            3,
            msg="the committed rule text must be the three WM-1 bullets",
        )
        prereg_sha = _sha256_bytes(PREREG_PATH.read_bytes())
        self.assertIn(
            prereg_sha,
            list(_walk_strings(meta)),
            msg="committed results meta must record the sha256 of the "
            "pre-registration file",
        )
        report = ARTIFACTS["report"][1].read_text(encoding="utf-8")
        self.assertIn(
            rule_text,
            report,
            msg="the committed report must contain the rule text copied from "
            "the pre-registration",
        )


if __name__ == "__main__":
    unittest.main()
