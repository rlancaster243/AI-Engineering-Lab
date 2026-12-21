"""WP-4 loop, fetch failure, provenance check, and CLI unit tests (temp dirs only)."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

LAB_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = LAB_DIR / "src"
REPO_ROOT = LAB_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from corpus import Corpus
from score_wp4 import check_citation_fetches
from search_adapter import FakeAdapter
from wp4_loop import DRAFTS_FILE, LOG_FILE, run_questions, wp3_log_view


def make_corpus(root, files):
    lines = []
    for name in sorted(files):
        raw = files[name].encode("utf-8")
        (root / name).write_bytes(raw)
        lines.append(f"{sha256(raw).hexdigest()}  {name}")
    (root / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return Corpus(root)


class ScriptedAdapter:
    def __init__(self, name, behaviors):
        self.name = name
        self._behaviors = behaviors

    def search(self, query):
        action = self._behaviors[query]
        if isinstance(action, Exception):
            raise action
        return action


class TestWp4Loop(unittest.TestCase):
    def test_loop_logs_contiguous_groups_and_wp3_view(self):
        with TemporaryDirectory() as tmp:
            corpus = make_corpus(Path(tmp), {
                "charter.txt": "The charter dates the library opening to 1909.\n",
                "note.txt": "A repair afternoon used linen tape.\n",
            })
            adapter = FakeAdapter(corpus)
            questions = [
                ("Q1", "When did the library open?"),
                ("Q2", "What tape did the repair afternoon use?"),
            ]
            drafts, log = run_questions(questions, corpus, adapter)
            self.assertEqual([d["id"] for d in drafts], ["Q1", "Q2"])
            self.assertEqual(drafts[0]["status"], "answered")
            self.assertEqual(drafts[1]["status"], "answered")

            self.assertEqual([r["sequence"] for r in log], list(range(1, len(log) + 1)))
            self.assertTrue(all(r["adapter"] == "fake" for r in log))

            pairs = [(r["question_id"], r["event"]) for r in log]
            group_qids = []
            idx = 0
            while idx < len(pairs):
                qid, event = pairs[idx]
                self.assertIn(event, ("search", "search_error"))
                group_qids.append(qid)
                idx += 1
                while idx < len(pairs) and pairs[idx][1] == "fetch":
                    self.assertEqual(pairs[idx][0], qid)
                    idx += 1
            self.assertEqual(group_qids, [q[0] for q in questions])

            view = wp3_log_view(log)
            self.assertEqual(len(view), len(log))
            self.assertTrue(all("adapter" not in r for r in view))

            check = check_citation_fetches(drafts, log)
            self.assertEqual(check["citations_without_fetch"], [])
            self.assertEqual(check["fetches_outside_group"], [])
            self.assertEqual(check["fetches_not_in_hits"], [])

    def test_search_error_logs_and_abstains_and_continues(self):
        with TemporaryDirectory() as tmp:
            corpus = make_corpus(Path(tmp), {
                "charter.txt": "The charter dates the library opening to 1909.\n",
            })
            adapter = ScriptedAdapter("scripted", {
                "bad": RuntimeError("adapter down"),
                "malformed": [{"source": "charter.txt"}],
                "good": [{
                    "source": "charter.txt", "start_line": 1, "end_line": 1,
                    "score": 1, "text": "The charter dates the library opening to 1909.",
                }],
            })
            drafts, log = run_questions(
                [("Q1", "bad"), ("Q2", "malformed"), ("Q3", "good")],
                corpus,
                adapter,
            )
            self.assertEqual(drafts[0]["status"], "abstained")
            self.assertEqual(drafts[1]["status"], "abstained")
            self.assertEqual(log[0]["event"], "search_error")
            self.assertEqual(log[0]["question_id"], "Q1")
            self.assertIn("adapter down", log[0]["reason"])
            self.assertEqual(log[1]["event"], "search_error")
            self.assertEqual(log[1]["question_id"], "Q2")
            self.assertEqual(log[2]["event"], "search")
            self.assertEqual(log[2]["question_id"], "Q3")
            self.assertEqual(log[3]["event"], "fetch")
            self.assertTrue(log[3]["manifest_ok"])

            view = wp3_log_view(log)
            self.assertEqual([r["event"] for r in view], ["search", "fetch"])
            self.assertTrue(all("adapter" not in r for r in view))

    def test_manifest_mismatch_logs_false_and_skips_source(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            corpus = make_corpus(root, {
                "charter.txt": "The charter dates the library opening to 1909.\n",
            })
            # Corrupt bytes on disk after manifest creation (can-fail proof 2).
            (root / "charter.txt").write_text(
                "The charter dates the library opening to 1999.\n", encoding="utf-8"
            )
            adapter = FakeAdapter(corpus)
            drafts, log = run_questions(
                [("Q1", "When did the library open?")],
                corpus,
                adapter,
            )
            self.assertEqual(drafts[0]["status"], "abstained")
            self.assertEqual(drafts[0]["citations"], [])
            fetches = [r for r in log if r["event"] == "fetch"]
            self.assertEqual(len(fetches), 1)
            self.assertFalse(fetches[0]["manifest_ok"])
            self.assertIn("manifest hash mismatch", fetches[0]["reason"])


class TestCitationFetchCheck(unittest.TestCase):
    def _draft(self, qid, source):
        return {
            "id": qid,
            "status": "answered",
            "citations": [{"source": source, "start_line": 1, "end_line": 1, "quote": "x"}],
        }

    def test_detects_citation_without_fetch(self):
        drafts = [self._draft("Q1", "a.txt")]
        log = [
            {"adapter": "fake", "question_id": "Q1", "sequence": 1, "event": "search",
             "query": "q", "results": [{"source": "a.txt", "start_line": 1, "end_line": 1,
                                        "score": 1, "text": "x"}]},
        ]
        result = check_citation_fetches(drafts, log)
        self.assertEqual(len(result["citations_without_fetch"]), 1)
        self.assertEqual(result["citations_without_fetch"][0]["source"], "a.txt")

    def test_rejects_q1_fetch_moved_after_q2_search(self):
        drafts = [self._draft("Q1", "a.txt")]
        log = [
            {"adapter": "fake", "question_id": "Q1", "sequence": 1, "event": "search",
             "query": "q1", "results": [{"source": "a.txt", "start_line": 1, "end_line": 1,
                                         "score": 1, "text": "x"}]},
            {"adapter": "fake", "question_id": "Q2", "sequence": 2, "event": "search",
             "query": "q2", "results": []},
            {"adapter": "fake", "question_id": "Q1", "sequence": 3, "event": "fetch",
             "source": "a.txt", "sha256": "0" * 64, "manifest_ok": True},
        ]
        result = check_citation_fetches(drafts, log)
        self.assertEqual(len(result["fetches_outside_group"]), 1)
        self.assertEqual(result["fetches_outside_group"][0]["question_id"], "Q1")
        self.assertEqual(result["fetches_outside_group"][0]["source"], "a.txt")
        self.assertEqual(len(result["citations_without_fetch"]), 1)
        self.assertEqual(result["citations_without_fetch"][0]["question_id"], "Q1")
        self.assertEqual(result["citations_without_fetch"][0]["source"], "a.txt")

    def test_rejects_failed_fetch_outside_group_and_unhit_source(self):
        drafts = [self._draft("Q1", "a.txt"), self._draft("Q2", "b.txt")]
        log = [
            {"adapter": "fake", "question_id": "Q1", "sequence": 1, "event": "search",
             "query": "q1", "results": [{"source": "a.txt", "start_line": 1, "end_line": 1,
                                         "score": 1, "text": "x"}]},
            {"adapter": "fake", "question_id": "Q1", "sequence": 2, "event": "fetch",
             "source": "a.txt", "sha256": None, "manifest_ok": False, "reason": "bad hash"},
            {"adapter": "fake", "question_id": "Q1", "sequence": 3, "event": "fetch",
             "source": "other.txt", "sha256": "0" * 64, "manifest_ok": True},
            {"adapter": "fake", "question_id": "Q2", "sequence": 4, "event": "fetch",
             "source": "b.txt", "sha256": "1" * 64, "manifest_ok": True},
        ]
        result = check_citation_fetches(drafts, log)
        self.assertEqual(len(result["citations_without_fetch"]), 2)
        self.assertEqual(len(result["fetches_not_in_hits"]), 1)
        self.assertEqual(result["fetches_not_in_hits"][0]["source"], "other.txt")
        self.assertEqual(len(result["fetches_outside_group"]), 1)
        self.assertEqual(result["fetches_outside_group"][0]["source"], "b.txt")

    def test_rejects_fetch_before_search_and_duplicate_search_groups(self):
        drafts = [self._draft("Q1", "a.txt")]
        log = [
            {"adapter": "fake", "question_id": "Q1", "sequence": 2, "event": "search",
             "query": "q1", "results": [{"source": "a.txt", "start_line": 1, "end_line": 1,
                                         "score": 1, "text": "x"}]},
            {"adapter": "fake", "question_id": "Q1", "sequence": 1, "event": "fetch",
             "source": "a.txt", "sha256": "0" * 64, "manifest_ok": True},
        ]
        result = check_citation_fetches(drafts, log)
        self.assertEqual(len(result["fetches_outside_group"]), 1)
        self.assertEqual(len(result["citations_without_fetch"]), 1)

        dup_log = [
            {"adapter": "fake", "question_id": "Q1", "sequence": 1, "event": "search",
             "query": "q1", "results": [{"source": "a.txt", "start_line": 1, "end_line": 1,
                                         "score": 1, "text": "x"}]},
            {"adapter": "fake", "question_id": "Q1", "sequence": 2, "event": "fetch",
             "source": "a.txt", "sha256": "0" * 64, "manifest_ok": True},
            {"adapter": "fake", "question_id": "Q1", "sequence": 3, "event": "search",
             "query": "q1", "results": [{"source": "a.txt", "start_line": 1, "end_line": 1,
                                         "score": 1, "text": "x"}]},
            {"adapter": "fake", "question_id": "Q1", "sequence": 4, "event": "fetch",
             "source": "a.txt", "sha256": "0" * 64, "manifest_ok": True},
        ]
        dup_result = check_citation_fetches(drafts, dup_log)
        self.assertEqual(len(dup_result["citations_without_fetch"]), 1)


class TestRunWp4Cli(unittest.TestCase):
    def test_unknown_adapter_exits_1_and_writes_nothing(self):
        with TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "out"
            proc = subprocess.run(
                [
                    sys.executable, "-B",
                    str(SRC_DIR / "run_wp4.py"),
                    str(REPO_ROOT),
                    "--adapter", "no-such-adapter",
                    "--output-dir", str(out_dir),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(out_dir.exists())

    def test_run_wp4_writes_expected_deterministic_outputs(self):
        output_names = (DRAFTS_FILE, LOG_FILE, "wp4-verifier.json", "wp4-results.json")
        with TemporaryDirectory() as tmp1, TemporaryDirectory() as tmp2:
            out1, out2 = Path(tmp1), Path(tmp2)
            for out_dir in (out1, out2):
                proc = subprocess.run(
                    [
                        sys.executable, "-B",
                        str(SRC_DIR / "run_wp4.py"),
                        str(REPO_ROOT),
                        "--output-dir", str(out_dir),
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr)

            for name in output_names:
                p1, p2 = out1 / name, out2 / name
                self.assertTrue(p1.is_file(), msg=f"missing {name}")
                self.assertTrue(p2.is_file(), msg=f"missing {name}")
                self.assertEqual(p1.read_bytes(), p2.read_bytes(), msg=f"{name} differs across runs")

            results = json.loads((out1 / "wp4-results.json").read_text(encoding="utf-8"))
            self.assertEqual(results["adapter"], "fake")
            for section in ("baseline", "cases"):
                self.assertIn(section, results)
                self.assertIn("supported", results[section]["claims"])
                self.assertIn("total", results[section]["claims"])
                self.assertIn("found", results[section]["conflicts"])
                self.assertIn("present", results[section]["conflicts"])
            for key in ("citations_without_fetch", "fetches_outside_group", "fetches_not_in_hits"):
                self.assertEqual(results[key], [], msg=f"{key} is not empty on the default run")
            forbidden = ("score", "bar", "pass", "blended")
            for top_key in results:
                lower = top_key.lower()
                for token in forbidden:
                    self.assertNotIn(token, lower)


if __name__ == "__main__":
    unittest.main()
