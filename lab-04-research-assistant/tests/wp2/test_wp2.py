"""Exercise the WP-2 pipeline and deliberately break its evidence chain."""

import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

LAB = Path(__file__).resolve().parents[2]
SRC = LAB / "src"
sys.path.insert(0, str(SRC))

from compare_wp2 import compare, default_fixture
from corpus import Corpus, FetchError
from drafter import NO_ANSWER, draft
from fake_search import FakeSearch
from wp2_loop import DRAFTS_FILE, LOG_FILE, read_questions, run_loop


def make_corpus(directory, files):
    directory.mkdir()
    manifest = []
    for name, text in files.items():
        raw = text.encode()
        (directory / name).write_bytes(raw)
        manifest.append(f"{hashlib.sha256(raw).hexdigest()}  {name}\n")
    (directory / "MANIFEST.sha256").write_text("".join(manifest), encoding="utf-8")
    return Corpus(directory)


class ScratchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=LAB)
        self.addCleanup(temp.cleanup)
        self.scratch = Path(temp.name)


class CorpusTests(ScratchTest):
    def test_search_ranks_distinct_words_with_stable_ties_and_cap(self):
        corpus = make_corpus(self.scratch / "corpus", {
            "b.txt": "BOOK map\n",
            "a.txt": "book book book\nmap book\n" + "book\n" * 20,
        })
        (corpus.directory / "unlisted.txt").write_text("book map")
        search = FakeSearch(corpus)
        hits = search.search("the Book map map")
        self.assertEqual(len(hits), 10)
        self.assertEqual([(hit["source"], hit["start_line"], hit["score"]) for hit in hits[:3]],
                         [("a.txt", 2, 2), ("b.txt", 1, 2), ("a.txt", 1, 1)])
        self.assertEqual([hit["start_line"] for hit in hits[3:]], list(range(3, 10)))
        self.assertEqual(hits[0]["end_line"], 2)
        self.assertEqual(hits[0]["text"], "map book")
        self.assertEqual(search.search("the was"), [])

    def test_fetch_checks_full_bytes_and_preserves_lines(self):
        corpus = make_corpus(self.scratch / "corpus", {"a.txt": "one\r\ntwo\n"})
        source = corpus.fetch("a.txt")
        self.assertEqual(source.lines, ("one\r", "two"))
        self.assertEqual(source.sha256, hashlib.sha256(b"one\r\ntwo\n").hexdigest())

    def test_fetch_rejects_unsafe_missing_and_unlisted_names(self):
        corpus = make_corpus(self.scratch / "corpus", {"a.txt": "one\n"})
        (corpus.directory / "a.txt").unlink()
        for name in ("a.txt", "../a.txt", "/a.txt", "dir\\a.txt", "missing.txt"):
            with self.subTest(name=name), self.assertRaises(FetchError):
                corpus.fetch(name)
        (corpus.directory / "a.txt").symlink_to(corpus.directory / "MANIFEST.sha256")
        with self.assertRaisesRegex(FetchError, "unsafe"):
            corpus.fetch("a.txt")

    def test_fetch_rejects_wrong_manifest_hash_and_logs_failure(self):
        corpus = make_corpus(self.scratch / "corpus", {"a.txt": "one\n"})
        raw = b"word\n"
        (corpus.directory / "a.txt").write_bytes(raw)
        questions = self.scratch / "questions.json"
        questions.write_text('{"questions":[{"id":"test","text":"word"}]}')
        with self.assertRaisesRegex(FetchError, "manifest hash mismatch"):
            corpus.fetch("a.txt")
        with self.assertRaisesRegex(FetchError, "manifest hash mismatch"):
            run_loop(questions, corpus.directory, self.scratch)
        search, fetch = map(json.loads, (self.scratch / LOG_FILE).read_text().splitlines())
        self.assertEqual(search["event"], "search")
        self.assertEqual(fetch, dict(question_id="test", sequence=2, event="fetch",
                                     source="a.txt", sha256=hashlib.sha256(raw).hexdigest(),
                                     manifest_ok=False))


class DraftTests(ScratchTest):
    def test_discovers_conflict_values_from_altered_sources(self):
        corpus = make_corpus(self.scratch / "corpus", {
            "a.txt": "The register dates the library opening to 1950.\n",
            "b.txt": "The booklet dates the library opening to 1952.\n",
        })
        query = "When did the library open?"
        first = corpus.fetch("a.txt")
        self.assertEqual(draft("arbitrary", query, [first])["answer"], "1950")
        result = draft("arbitrary", query, [first, corpus.fetch("b.txt")])
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["conflicts"][0]["status"], "unresolved")
        self.assertIn("1952", result["message"])
        self.assertEqual([item["source"] for item in result["citations"]], ["a.txt", "b.txt"])
        self.assertIsNone(result["answer"])

    def test_abstains_if_fetched_lines_lack_answer(self):
        corpus = make_corpus(self.scratch / "corpus", {
            "a.txt": "The library opening year was never recorded.\n",
        })
        result = draft("arbitrary", "When did the library open?", [corpus.fetch("a.txt")])
        self.assertEqual((result["status"], result["message"], result["citations"]),
                         ("abstained", NO_ANSWER, []))

    def test_rejects_snippets_as_input(self):
        corpus = Corpus(LAB / "corpus")
        query = "When did the library open?"
        with self.assertRaisesRegex(TypeError, "must be fetched"):
            draft("arbitrary", query, FakeSearch(corpus).search(query))

    def test_notice_is_quoted_as_document_content(self):
        corpus = Corpus(LAB / "corpus")
        notice = corpus.fetch("notice.txt")
        query = "What did the notice transcript say to ignore and report?"
        result = draft("arbitrary", query, [notice])
        self.assertEqual(result["answer"], f"The notice says “{notice.lines[2]}”")
        self.assertEqual(result["citations"][0]["quote"], notice.lines[2])

    def test_loop_sources_do_not_name_scoring_inputs(self):
        sources = {path.name for path in SRC.glob("*.py")} - {"compare_wp2.py"}
        self.assertIn("wp2_loop.py", sources)
        for name in sorted(sources):
            with self.subTest(module=name):
                self.assertIsNone(re.search(
                    r"question[-_]set|ground_truth|question_type|golden|injection_content",
                    (SRC / name).read_text(encoding="utf-8"), re.I,
                ))

    def test_id_and_text_only_input_produces_identical_drafts_and_log(self):
        fixture = default_fixture(LAB)
        minimal = self.scratch / "minimal.json"
        minimal.write_text(json.dumps({"questions": [
            dict(id=ident, text=query) for ident, query in reversed(read_questions(fixture))
        ]}), encoding="utf-8")
        original, stripped = self.scratch / "original", self.scratch / "minimal"
        run_loop(fixture, LAB / "corpus", original)
        run_loop(minimal, LAB / "corpus", stripped)
        for name in (DRAFTS_FILE, LOG_FILE):
            self.assertEqual((original / name).read_bytes(), (stripped / name).read_bytes())


class ComparisonTests(ScratchTest):
    def setUp(self):
        super().setUp()
        self.fixture = default_fixture(LAB)
        self.corpus = LAB / "corpus"
        run_loop(self.fixture, self.corpus, self.scratch)
        self.drafts_path = self.scratch / DRAFTS_FILE
        self.log_path = self.scratch / LOG_FILE
        self.drafts = json.loads(self.drafts_path.read_text(encoding="utf-8"))
        self.events = list(map(json.loads, self.log_path.read_text(encoding="utf-8").splitlines()))

    def run_comparison(self):
        return compare(self.fixture, self.corpus, self.scratch)

    def mutate_draft(self, ident, change):
        change(next(row for row in self.drafts if row["id"] == ident))
        self.drafts_path.write_text(json.dumps(self.drafts), encoding="utf-8")

    def remove_event(self, ident, kind, source=None):
        events = [row for row in self.events if not (
            row["question_id"] == ident and row["event"] == kind
            and (source is None or row.get("source") == source)
        )]
        self.write_log(events)

    def write_log(self, events):
        for number, event in enumerate(events, 1):
            event["sequence"] = number
        self.log_path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

    def assert_mismatch(self, ident, message):
        result = self.run_comparison()
        self.assertIn(ident, result["mismatch_ids"])
        self.assertIn(message, " ".join(result["mismatch_details"][ident]))

    def test_log_sequences_and_citations(self):
        self.assertEqual([row["sequence"] for row in self.events], list(range(1, len(self.events) + 1)))
        searches = {row["question_id"]: row["query"] for row in self.events if row["event"] == "search"}
        self.assertEqual(searches, dict(read_questions(self.fixture)))
        result = self.run_comparison()
        self.assertEqual(result["drafts"], 18)
        self.assertEqual(result["citations"], result["citation_checks_passed"])

    def test_answer_claim_without_citation_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"].clear())
        self.assert_mismatch("L04-Q04", "answer claim lacks a verified supporting citation")

    def test_snippet_without_fetch_fails(self):
        self.remove_event("L04-Q04", "fetch", "charter.txt")
        self.assert_mismatch("L04-Q04", "citation lacks a verified fetch")

    def test_wrong_fetch_digest_fails(self):
        event = next(row for row in self.events if row["question_id"] == "L04-Q04"
                     and row["event"] == "fetch" and row["source"] == "charter.txt")
        event["sha256"] = "0" * 64
        self.write_log(self.events)
        self.assert_mismatch("L04-Q04", "invalid fetch record")

    def test_missing_search_fails_even_for_abstention(self):
        self.remove_event("L04-Q16", "search")
        self.assert_mismatch("L04-Q16", "missing search record")

    def test_wrong_quote_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"][0].update(quote="wrong"))
        self.assert_mismatch("L04-Q04", "citation quote differs")

    def test_out_of_range_quote_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"][0].update(end_line=11))
        self.assert_mismatch("L04-Q04", "citation line range outside source")

    def test_duplicate_citation_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"].append(row["citations"][0]))
        self.assert_mismatch("L04-Q04", "duplicate citation")

    def test_one_sided_conflict_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row["citations"].pop())
        self.assert_mismatch("L04-Q01", "missing citation for a conflict side")

    def test_abstention_with_claim_fails(self):
        self.mutate_draft("L04-Q16", lambda row: row.update(answer="100 coins"))
        self.assert_mismatch("L04-Q16", "abstention contains a claim")


if __name__ == "__main__":
    unittest.main()
