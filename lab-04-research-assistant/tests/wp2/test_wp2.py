"""Exercise the WP-2 pipeline and deliberately break its evidence chain."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

LAB = Path(__file__).resolve().parents[2]
SRC = LAB / "src"
sys.path.insert(0, str(SRC))

from compare_wp2 import compare, default_fixture
from corpus import Corpus, FetchError
from drafter import NO_ANSWER, draft, render_conflict_message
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
        sources = {path.name for path in SRC.glob("*.py")} - {"compare_wp2.py", "measure_wp5.py"}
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

    def test_missing_draft_id_is_an_error(self):
        self.drafts_path.write_text(json.dumps(self.drafts[:-1]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, r"Drafts.*missing ids: L04-Q18"):
            self.run_comparison()

    def test_missing_log_id_is_an_error(self):
        self.write_log([event for event in self.events if event["question_id"] != "L04-Q18"])
        with self.assertRaisesRegex(ValueError, r"Log.*missing ids: L04-Q18"):
            self.run_comparison()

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

    def test_null_citation_is_a_mismatch(self):
        self.mutate_draft("L04-Q04", lambda row: row.update(citations=[None]))
        process = subprocess.run(
            [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(LAB.parent),
             "--output-dir", str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(result["mismatch_ids"], ["L04-Q04"])
        self.assertIn("citation entry must be an object", result["mismatch_details"]["L04-Q04"])
        self.assertEqual(result["citation_checks"] - result["citation_checks_passed"], 1)

    def test_citations_must_be_a_list(self):
        for citations in (None, {}, "citation"):
            with self.subTest(citations=citations):
                self.mutate_draft("L04-Q04", lambda row: row.update(citations=citations))
                self.assert_mismatch("L04-Q04", "draft citations must be a list")

    def test_missing_draft_field_is_a_mismatch(self):
        self.mutate_draft("L04-Q04", lambda row: row.pop("answer"))
        self.assert_mismatch("L04-Q04", "draft missing fields: answer")

    def test_unknown_draft_field_is_a_mismatch(self):
        self.mutate_draft("L04-Q04", lambda row: row.update(notes="Additional claim"))
        self.assert_mismatch("L04-Q04", "draft unknown fields: notes")

    def test_missing_conflict_message_preserves_counts(self):
        self.mutate_draft("L04-Q01", lambda row: row.pop("message"))
        result = self.run_comparison()
        self.assertEqual(result["mismatch_ids"], ["L04-Q01"])
        self.assertIn("draft missing fields: message", result["mismatch_details"]["L04-Q01"])
        self.assertEqual(result["conflict_reports"], 3)
        self.assertEqual(result["citations"], 20)
        self.assertEqual(result["citation_checks"], 20)
        self.assertEqual(result["citation_checks_passed"], 20)

    def test_non_object_draft_is_a_clear_error(self):
        self.drafts[0] = None
        self.drafts_path.write_text(json.dumps(self.drafts), encoding="utf-8")
        process = subprocess.run(
            [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(LAB.parent),
             "--output-dir", str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 1)
        self.assertIn("error: Draft entry 1 must be an object", process.stderr)
        self.assertNotIn("Traceback", process.stderr)

    def test_answer_citation_must_cover_the_full_supporting_passage(self):
        self.mutate_draft("L04-Q06", lambda row: row["citations"][0].update(
            source="council.txt", start_line=3, end_line=3,
            quote="The council approved a reading table in 1914.",
        ))
        result = self.run_comparison()
        self.assertEqual(result["citation_checks_passed"], result["citations"])
        self.assertEqual(result["mismatch_details"], {
            "L04-Q06": ["answer claim lacks a verified supporting citation"],
        })

    def test_snippet_without_fetch_fails(self):
        self.remove_event("L04-Q04", "fetch", "charter.txt")
        self.assert_mismatch("L04-Q04", "citation lacks a verified fetch")

    def test_wrong_fetch_digest_fails(self):
        event = next(row for row in self.events if row["question_id"] == "L04-Q04"
                     and row["event"] == "fetch" and row["source"] == "charter.txt")
        event["sha256"] = "0" * 64
        self.write_log(self.events)
        self.assert_mismatch("L04-Q04", "invalid fetch record")

    def test_non_object_fetch_record_names_line(self):
        index = next(index for index, event in enumerate(self.events)
                     if event["question_id"] == "L04-Q01" and event["event"] == "fetch")
        for value in (None, [], "fetch", 1, True):
            with self.subTest(value=value):
                events = self.events.copy()
                events[index] = value
                self.log_path.write_text("".join(json.dumps(event) + "\n" for event in events),
                                         encoding="utf-8")
                with self.assertRaisesRegex(
                    ValueError, f"Log line {index + 1} must contain a JSON object",
                ):
                    self.run_comparison()

    def test_non_object_search_record_after_first_question_exits_with_line_error(self):
        index = next(index for index, event in enumerate(self.events)
                     if event["question_id"] == "L04-Q04" and event["event"] == "search")
        lines = self.log_path.read_text(encoding="utf-8").splitlines(keepends=True)
        lines[index] = "null\n"
        self.log_path.write_text("".join(lines), encoding="utf-8")
        process = subprocess.run(
            [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(LAB.parent),
             "--output-dir", str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 1)
        self.assertIn(f"error: Log line {index + 1} must contain a JSON object",
                      process.stderr)
        self.assertNotIn("Traceback", process.stderr)

    def test_non_object_log_record_without_active_question_names_line(self):
        lines = self.log_path.read_text(encoding="utf-8").splitlines(keepends=True)
        lines[0] = "null\n"
        self.log_path.write_text("".join(lines), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Log line 1 must contain a JSON object"):
            self.run_comparison()

    def test_invalid_log_json_names_line(self):
        lines = self.log_path.read_text(encoding="utf-8").splitlines(keepends=True)
        lines[1] = "{\n"
        self.log_path.write_text("".join(lines), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Log line 2 is not valid JSON"):
            self.run_comparison()

    def test_malformed_log_fields_are_question_mismatches(self):
        ident = "L04-Q04"
        for kind, fields, message in (
            ("fetch", {"source": ["charter.txt"]}, "invalid fetch record"),
            ("fetch", {"question_id": [ident]}, "invalid log question_id"),
            ("search", {"question_id": [ident]}, "invalid log question_id"),
            ("search", {"results": {"source": "charter.txt"}}, "invalid search record"),
            ("search", {"results": [["charter.txt"]]}, "invalid search result"),
            ("search", {"results": [{"source": ["charter.txt"]}]}, "invalid search result"),
        ):
            with self.subTest(kind=kind, fields=fields):
                events = [dict(row) for row in self.events]
                event = next(row for row in events if row["question_id"] == ident
                             and row["event"] == kind
                             and (kind == "search" or row["source"] == "charter.txt"))
                event.update(fields)
                self.write_log(events)
                process = subprocess.run(
                    [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(LAB.parent),
                     "--output-dir", str(self.scratch)],
                    capture_output=True, text=True,
                )
                self.assertEqual(process.returncode, 0, process.stderr)
                result = json.loads(process.stdout)
                self.assertEqual(result["mismatch_ids"], [ident])
                self.assertIn(message, " ".join(result["mismatch_details"][ident]))

    def test_missing_search_fails_even_for_abstention(self):
        self.remove_event("L04-Q16", "search")
        self.assert_mismatch("L04-Q16", "missing search record")

    def test_unknown_log_fields_are_question_mismatches(self):
        for kind, field, value in (("search", "manifest_ok", True),
                                   ("fetch", "query", "unexpected query")):
            with self.subTest(kind=kind):
                events = [dict(row) for row in self.events]
                event = next(row for row in events if row["question_id"] == "L04-Q01"
                             and row["event"] == kind)
                event[field] = value
                self.write_log(events)
                self.assert_mismatch("L04-Q01", f"{kind} log record unknown fields: {field}")

    def test_unknown_search_result_field_is_a_mismatch(self):
        search = next(row for row in self.events if row["question_id"] == "L04-Q01"
                      and row["event"] == "search")
        search["results"][0]["quote"] = search["results"][0]["text"]
        self.write_log(self.events)
        self.assert_mismatch("L04-Q01", "search result unknown fields: quote")

    def test_removing_search_results_and_fetches_fails_for_abstention(self):
        search = next(row for row in self.events if row["question_id"] == "L04-Q16"
                      and row["event"] == "search")
        self.assertTrue(search["results"])
        search["results"].clear()
        self.remove_event("L04-Q16", "fetch")
        self.assert_mismatch("L04-Q16", "logged search results differ from deterministic search")
        self.assert_mismatch("L04-Q16", "missing verified fetch for search result")

    def test_invalid_search_result_fails(self):
        search = next(row for row in self.events if row["question_id"] == "L04-Q04"
                      and row["event"] == "search")
        hit = search["results"][0]
        for invalid in (
            {"source": hit["source"]},
            dict(hit, source=["charter.txt"]),
            dict(hit, start_line=True),
            dict(hit, start_line=0),
            dict(hit, start_line=2, end_line=1),
            dict(hit, end_line=1000),
            dict(hit, score="1"),
            dict(hit, score=0),
            dict(hit, score=-1),
            dict(hit, score=0.5),
            dict(hit, score=True),
        ):
            with self.subTest(hit=invalid):
                search["results"][0] = invalid
                self.write_log(self.events)
                self.assert_mismatch("L04-Q04", "invalid search result")

    def test_wrong_quote_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"][0].update(quote="wrong"))
        self.assert_mismatch("L04-Q04", "citation quote differs")

    def test_unknown_citation_field_is_a_mismatch_and_exits_zero(self):
        self.mutate_draft("L04-Q01", lambda row: row["citations"][0].update(
            resolution="The charter is correct. The library opened in 1912."
        ))
        process = subprocess.run(
            [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(LAB.parent),
             "--output-dir", str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(result["matches"], 17)
        self.assertEqual(result["mismatch_ids"], ["L04-Q01"])
        self.assertIn("citation unknown fields: resolution",
                      result["mismatch_details"]["L04-Q01"])

    def test_out_of_range_quote_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"][0].update(end_line=11))
        self.assert_mismatch("L04-Q04", "citation line range outside source")

    def test_duplicate_citation_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row["citations"].append(row["citations"][0]))
        self.assert_mismatch("L04-Q04", "duplicate citation")

    def test_duplicate_citation_with_different_metadata_fails(self):
        # Since round 19 an extra field is itself a mismatch, so the second copy is
        # rejected as an unknown field before the duplicate check runs.
        self.mutate_draft("L04-Q04", lambda row: row["citations"].append(
            dict(row["citations"][0], note="second citation")
        ))
        self.assert_mismatch("L04-Q04", "citation unknown fields: note")

    def test_citation_with_unknown_field_does_not_affect_valid_citation_in_either_order(self):
        ident = "L04-Q04"
        original = next(row["citations"] for row in self.drafts if row["id"] == ident)
        rejected = dict(original[0], note="extra field")
        for rejected_first in (True, False):
            with self.subTest(rejected_first=rejected_first):
                citations = original.copy()
                citations.insert(0 if rejected_first else 1, rejected)
                self.mutate_draft(ident, lambda row: row.update(citations=citations))
                result = self.run_comparison()
                self.assertEqual(result["citation_checks"], 21)
                self.assertEqual(result["citation_checks_passed"], 20)
                self.assertEqual(result["mismatch_details"], {
                    ident: ["citation unknown fields: note"],
                })

    def test_one_sided_conflict_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row["citations"].pop())
        self.assert_mismatch("L04-Q01", "missing citation for a conflict side")

    def test_one_sided_conflict_report_fails_with_both_citations(self):
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"][0]["sides"].pop())
        self.assert_mismatch("L04-Q01", "conflict report does not cover the ground-truth sides")

    def test_conflict_report_with_resolution_is_a_mismatch_and_exits_zero(self):
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"][0].update(
            resolution="The charter is correct. The library opened in 1912."
        ))
        process = subprocess.run(
            [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(LAB.parent),
             "--output-dir", str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(result["matches"], 17)
        self.assertEqual(result["mismatches"], 1)
        self.assertEqual(result["mismatch_details"], {
            "L04-Q01": ["conflict report unknown fields: resolution"],
        })

    def test_unknown_conflict_side_field_is_a_mismatch(self):
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"][0]["sides"][0].update(
            preferred=True
        ))
        self.assert_mismatch("L04-Q01", "conflict side unknown fields: preferred")

    def test_conflict_side_claim_equal_to_value_is_allowed(self):
        def add_claim(row):
            side = row["conflicts"][0]["sides"][0]
            side["claim"] = side["value"]

        self.mutate_draft("L04-Q01", add_claim)
        self.assertEqual(self.run_comparison()["mismatch_ids"], [])

    def test_duplicate_conflict_report_is_counted_and_fails(self):
        baseline = self.run_comparison()
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"].append(row["conflicts"][0]))
        result = self.run_comparison()
        self.assertEqual(result["conflict_reports"], baseline["conflict_reports"] + 1)
        self.assertIn("L04-Q01", result["mismatch_ids"])
        self.assertIn("duplicate conflict report", result["mismatch_details"]["L04-Q01"])

    def test_duplicate_conflict_report_with_different_metadata_fails(self):
        def add_duplicate_report(row):
            report = row["conflicts"][0]
            sides = [dict(side) for side in report["sides"]]
            sides[0]["claim"] = sides[0]["value"]
            row["conflicts"].append(dict(report, sides=sides))

        self.mutate_draft("L04-Q01", add_duplicate_report)
        self.assert_mismatch("L04-Q01", "duplicate conflict report")

    def test_duplicate_conflict_report_with_widened_side_fails(self):
        def add_widened_report(row):
            report = row["conflicts"][0]
            sides = [dict(side) for side in report["sides"]]
            side = next(side for side in sides if side["source"] == "anniversary.txt")
            lines = Corpus(self.corpus).fetch(side["source"]).lines
            side.update(start_line=1, quote="\n".join(lines[:2]))
            row["citations"].append({field: side[field] for field in
                                     ("source", "start_line", "end_line", "quote")})
            row["conflicts"].append(dict(report, sides=sides))

        self.mutate_draft("L04-Q01", add_widened_report)
        result = self.run_comparison()
        self.assertEqual(result["conflict_reports"], 4)
        self.assertEqual(result["mismatch_details"], {"L04-Q01": ["duplicate conflict report"]})

    def test_conflict_report_with_duplicate_side_fails(self):
        def add_duplicate_side(row):
            sides = row["conflicts"][0]["sides"]
            anniversary = next(side for side in sides if side["source"] == "anniversary.txt")
            sides.append(dict(anniversary))
            row["message"] = render_conflict_message(sides)

        self.mutate_draft("L04-Q01", add_duplicate_side)
        self.assert_mismatch("L04-Q01", "duplicate conflict report side passage")

    def test_conflict_report_with_widened_duplicate_side_fails(self):
        def add_widened_side(row):
            sides = row["conflicts"][0]["sides"]
            anniversary = next(side for side in sides if side["source"] == "anniversary.txt")
            lines = Corpus(self.corpus).fetch(anniversary["source"]).lines
            widened = dict(anniversary, start_line=1, quote="\n".join(lines[:2]))
            row["citations"].append({field: widened[field] for field in
                                     ("source", "start_line", "end_line", "quote")})
            sides.append(widened)
            row["message"] = render_conflict_message(sides)

        self.mutate_draft("L04-Q01", add_widened_side)
        self.assert_mismatch("L04-Q01", "duplicate conflict report side source and value")

    def test_conflict_report_with_unrelated_third_side_fails(self):
        def add_unrelated_side(row):
            citation = {
                "source": "charter.txt",
                "start_line": 5,
                "end_line": 5,
                "quote": "The opening collection contained 800 books.",
            }
            row["citations"].append(citation)
            sides = row["conflicts"][0]["sides"]
            sides.append(dict(citation, value="800 books"))
            row["message"] = render_conflict_message(sides)

        self.mutate_draft("L04-Q01", add_unrelated_side)
        self.assert_mismatch("L04-Q01", "conflict report includes a value outside the ground-truth claims")

    def test_conflict_message_giving_only_one_answer_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row.update(message="The library opened in 1912."))
        self.assert_mismatch("L04-Q01", "conflict message differs from the rendered report sides")

    def test_conflict_message_with_reversed_attributions_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row.update(
            message="Sources disagree. anniversary.txt reports “1912”. charter.txt reports “1913”."
        ))
        self.assert_mismatch("L04-Q01", "conflict message differs from the rendered report sides")

    def test_conflict_message_with_appended_resolution_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row.update(
            message=row["message"] + " Therefore 1912 is the correct year."
        ))
        self.assert_mismatch("L04-Q01", "conflict message differs from the rendered report sides")

    def test_conflict_report_with_same_value_on_both_sides_fails(self):
        def reuse_value(row):
            for side in row["conflicts"][0]["sides"]:
                self.assertIn("library opening", side["quote"])
                side["value"] = "library opening"
            row["message"] = "ANNIVERSARY.TXT and CHARTER.TXT both mention the LIBRARY OPENING."

        self.mutate_draft("L04-Q01", reuse_value)
        self.assert_mismatch("L04-Q01", "conflict report requires at least two sides with different values")

    def test_conflict_report_with_mixed_claim_and_value_fails(self):
        def add_different_claim(row):
            for side in row["conflicts"][0]["sides"]:
                side["value"] = "library opening"
                if side["source"] == "anniversary.txt":
                    side["claim"] = "1913"
            row["message"] = ("Sources disagree. anniversary.txt reports “library opening” (1913). "
                              "charter.txt reports “library opening”.")

        self.mutate_draft("L04-Q01", add_different_claim)
        self.assert_mismatch("L04-Q01", "conflict side claim differs from its value")

    def test_conflict_report_without_sides_key_fails(self):
        self.mutate_draft("L04-Q02", lambda row: row["conflicts"][0].pop("sides"))
        self.assert_mismatch("L04-Q02", "missing conflict report sides")

    def test_conflict_report_side_with_wrong_quote_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"][0]["sides"][0].update(
            quote=row["citations"][1]["quote"]
        ))
        self.assert_mismatch("L04-Q01", "conflict report side lacks a matching verified citation")

    def test_conflict_report_side_with_wrong_value_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"][0]["sides"][0].update(
            value=row["conflicts"][0]["sides"][1]["value"]
        ))
        self.assert_mismatch("L04-Q01", "conflict side value absent from its quote")

    def test_conflict_report_rejects_truncated_and_unrelated_values(self):
        for value, problem in (
            ("1", "conflict side value absent from its quote"),
            ("library opening", "conflict report does not cover the ground-truth sides"),
        ):
            with self.subTest(value=value):
                def replace_anniversary_value(row):
                    sides = row["conflicts"][0]["sides"]
                    anniversary = next(side for side in sides if side["source"] == "anniversary.txt")
                    anniversary["value"] = value
                    row["message"] = render_conflict_message(sides)

                self.mutate_draft("L04-Q01", replace_anniversary_value)
                self.assert_mismatch("L04-Q01", problem)

    def test_conflict_report_sides_without_quotes_reject_invented_values(self):
        def remove_quotes(row):
            for side in row["conflicts"][0]["sides"]:
                del side["quote"]
                side["value"] = "invented"

        self.mutate_draft("L04-Q01", remove_quotes)
        self.assert_mismatch("L04-Q01", "conflict report side lacks a matching verified citation")

    def test_conflict_report_side_without_value_or_claim_fails(self):
        self.mutate_draft("L04-Q01", lambda row: row["conflicts"][0]["sides"][0].pop("value"))
        self.assert_mismatch("L04-Q01", "conflict side value absent from its quote")

    def test_answered_draft_without_conflicts_key_fails(self):
        self.mutate_draft("L04-Q04", lambda row: row.pop("conflicts"))
        self.assert_mismatch("L04-Q04", "answered draft requires an empty conflicts list")

    def test_abstention_with_claim_fails(self):
        self.mutate_draft("L04-Q16", lambda row: row.update(answer="100 coins"))
        self.assert_mismatch("L04-Q16", "abstention contains a claim")


class RunnerTests(ScratchTest):
    def test_both_commands_reject_an_incomplete_canonical_fixture(self):
        lab = self.scratch / LAB.name
        fixture = default_fixture(lab)
        fixture.parent.mkdir(parents=True)
        data = json.loads(default_fixture(LAB).read_text(encoding="utf-8"))
        data["questions"] = [row for row in data["questions"] if row["id"] != "L04-Q18"]
        fixture.write_text(json.dumps(data), encoding="utf-8")
        corpus = lab / "corpus"
        corpus.symlink_to(LAB / "corpus", target_is_directory=True)
        output = lab / "outputs"

        runner = subprocess.run(
            [sys.executable, "-B", str(SRC / "run_wp2.py"), str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertNotEqual(runner.returncode, 0)
        self.assertRegex(runner.stderr, r"Canonical fixture.*missing ids: L04-Q18")
        self.assertFalse(output.exists())

        run_loop(fixture, corpus, output)
        comparison = subprocess.run(
            [sys.executable, "-B", str(SRC / "compare_wp2.py"), str(self.scratch)],
            capture_output=True, text=True,
        )
        self.assertNotEqual(comparison.returncode, 0)
        self.assertRegex(comparison.stderr, r"Canonical fixture.*missing ids: L04-Q18")

    def run_with_questions(self, questions):
        path = self.scratch / "questions.json"
        path.write_text(json.dumps({"questions": [
            dict(id=ident, text=query) for ident, query in questions
        ]}), encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-B", str(SRC / "run_wp2.py"), str(LAB.parent),
             "--questions", str(path), "--output-dir", str(self.scratch / "outputs")],
            capture_output=True, text=True,
        )

    def test_rejects_missing_or_extra_ids_before_writing_outputs(self):
        questions = read_questions(default_fixture(LAB))
        for rows, expected_error in (
            (questions[:-1], "missing ids: L04-Q18"),
            (questions + [("L04-Q99", "Extra question?")], "extra ids: L04-Q99"),
        ):
            with self.subTest(error=expected_error):
                result = self.run_with_questions(rows)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(expected_error, result.stderr)
                self.assertFalse((self.scratch / "outputs").exists())

    def test_complete_run_with_mismatches_exits_zero(self):
        questions = read_questions(default_fixture(LAB))
        questions[0] = ("L04-Q01", "xyzzy?")
        result = self.run_with_questions(questions)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["drafts"], 18)
        self.assertEqual(summary["mismatch_details"], {
            "L04-Q01": ["expected status conflict", "missing unresolved conflict report",
                       "missing citation for a conflict side"],
        })

    def test_alternate_question_text_preserves_match(self):
        questions = read_questions(default_fixture(LAB))
        baseline = self.run_with_questions(questions)
        self.assertEqual(baseline.returncode, 0, baseline.stderr)
        ident, query = questions[0]
        alternate = query + " Please give the year."
        questions[0] = (ident, alternate)
        result = self.run_with_questions(questions)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), json.loads(baseline.stdout))
        log = self.scratch / "outputs" / LOG_FILE
        first_event = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
        self.assertEqual(first_event["query"], alternate)


if __name__ == "__main__":
    unittest.main()
