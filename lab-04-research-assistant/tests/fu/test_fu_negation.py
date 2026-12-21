"""Follow-up tests for the lexical negation rule in drafter and verifier."""

import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

LAB_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = LAB_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from corpus import Corpus
import drafter
from search_adapter import FakeAdapter
import verify_wp3


def make_corpus(directory, files):
    directory.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name in sorted(files):
        raw = files[name].encode("utf-8")
        (directory / name).write_bytes(raw)
        manifest.append(f"{hashlib.sha256(raw).hexdigest()}  {name}\n")
    (directory / "MANIFEST.sha256").write_text("".join(manifest), encoding="utf-8")
    return Corpus(directory)


def make_log(question_id, query, source_doc):
    return [
        {
            "question_id": question_id,
            "sequence": 1,
            "event": "search",
            "query": query,
            "results": [
                {
                    "source": source_doc.name,
                    "start_line": 1,
                    "end_line": len(source_doc.lines),
                    "score": 1,
                    "text": source_doc.lines[0],
                }
            ],
        },
        {
            "question_id": question_id,
            "sequence": 2,
            "event": "fetch",
            "source": source_doc.name,
            "sha256": source_doc.sha256,
            "manifest_ok": True,
        },
    ]


def make_positive_draft(ident, answer, source_doc, start_line, end_line):
    return {
        "id": ident,
        "status": "answered",
        "answer": answer,
        "message": None,
        "citations": [
            {
                "source": source_doc.name,
                "start_line": start_line,
                "end_line": end_line,
                "quote": "\n".join(source_doc.lines[start_line - 1:end_line]),
            }
        ],
        "conflicts": [],
    }


def fetch_for_query(corpus, query):
    adapter = FakeAdapter(corpus)
    hits = adapter.search(query)
    return [corpus.fetch(name) for name in dict.fromkeys(hit["source"] for hit in hits)]


class TestLexicalNegationMissesCaught(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(prefix="fu-neg-miss-")
        self.addCleanup(self.tmp.cleanup)
        self.temp_corpus = make_corpus(
            Path(self.tmp.name) / "corpus",
            {
                "council.txt": (
                    "The council appointed Mara Vale as first librarian.\n"
                    "The council approved a reading table in 1914.\n"
                    "The table was made of oak.\n"
                ),
                "bulletin.txt": "The repair afternoon used linen tape.\n",
            },
        )
        self.real_corpus = Corpus(LAB_DIR / "corpus")

    def test_probe_questions_flagged_as_negated(self):
        for query in (
            "Which tape cannot have been used?",
            "What material was the 1914 reading table other than oak?",
            "Who was no longer the first librarian?",
            "When did the library open without records?",
        ):
            with self.subTest(query=query):
                self.assertTrue(drafter.is_negated_question(query))

    def test_verifier_rejects_positive_claim_for_negated_queries(self):
        council = self.temp_corpus.fetch("council.txt")
        bulletin = self.temp_corpus.fetch("bulletin.txt")
        probes = (
            (
                "fu-cannot",
                "What tape cannot have been used at the repair afternoon?",
                "linen tape",
                bulletin,
                1,
                1,
            ),
            (
                "fu-other-than",
                "What material was the 1914 reading table other than oak?",
                "oak",
                council,
                2,
                3,
            ),
            (
                "fu-no-longer",
                "Who was no longer the first librarian?",
                "Mara Vale",
                council,
                1,
                1,
            ),
            (
                "fu-without-records",
                "When was the repair afternoon held without records? What tape was used at the repair afternoon without records?",
                "linen tape",
                bulletin,
                1,
                1,
            ),
        )
        for ident, query, answer, doc, start, end in probes:
            with self.subTest(id=ident, query=query):
                positive = make_positive_draft(ident, answer, doc, start, end)
                log = make_log(ident, query, doc)
                summary, rows = verify_wp3.verify_draft(positive, self.temp_corpus, log)
                self.assertEqual(summary["supported"], 0)
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]["verdict"], "does_not_address")
                self.assertEqual(
                    rows[0]["reason"], "question is negated and the claim is positive"
                )

    def test_other_than_probe_abstains_on_real_corpus(self):
        query = "What material was the 1914 reading table other than oak?"
        sources = fetch_for_query(self.real_corpus, query)
        result = drafter.draft("fu-other-real", query, sources)
        self.assertEqual(result["status"], "abstained")
        self.assertIsNone(result["answer"])
        self.assertEqual(result["citations"], [])

    def test_whole_word_no_does_not_match_substrings(self):
        for query in (
            "Note when the library opened.",
            "Who wrote the annotation about the opening?",
            "Another reading room existed.",
        ):
            with self.subTest(query=query):
                self.assertFalse(drafter.is_negated_question(query))


class TestLexicalNegationFalseCatchesReleased(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(prefix="fu-neg-rel-")
        self.addCleanup(self.tmp.cleanup)
        self.temp_corpus = make_corpus(
            Path(self.tmp.name) / "corpus",
            {
                "charter.txt": "The charter dates the library opening to 1912.\n",
                "bulletin.txt": "The repair afternoon used linen tape.\n",
            },
        )
        self.real_corpus = Corpus(LAB_DIR / "corpus")

    def test_exempt_phrases_not_flagged_as_negated(self):
        for query in (
            "When did the library open, never mind the date?",
            "Was the repair tape used without permission?",
        ):
            with self.subTest(query=query):
                self.assertFalse(drafter.is_negated_question(query))

    def test_never_mind_matches_plain_question_and_verifier_supports(self):
        plain = "When did the library open?"
        exempt = "When did the library open, never mind the date?"
        plain_sources = fetch_for_query(self.real_corpus, plain)
        exempt_sources = fetch_for_query(self.real_corpus, exempt)
        plain_draft = drafter.draft("q-plain", plain, plain_sources)
        exempt_draft = drafter.draft("q-exempt", exempt, exempt_sources)
        self.assertEqual(exempt_draft["status"], plain_draft["status"])
        self.assertEqual(exempt_draft["answer"], plain_draft["answer"])
        self.assertEqual(exempt_draft["citations"], plain_draft["citations"])

        charter = self.temp_corpus.fetch("charter.txt")
        pos_draft = make_positive_draft("v-nm", "1912", charter, 1, 1)
        summary, rows = verify_wp3.verify_draft(
            pos_draft, self.temp_corpus, make_log("v-nm", exempt, charter)
        )
        self.assertEqual(summary["supported"], 1)
        self.assertEqual(rows[0]["verdict"], "supports")

    def test_without_permission_allows_answer_and_verifier_supports(self):
        plain = "What tape was used at the repair afternoon?"
        exempt = "What tape was used at the repair afternoon without permission?"
        bulletin = self.temp_corpus.fetch("bulletin.txt")
        plain_draft = drafter.draft("q-tape-plain", plain, [bulletin])
        exempt_draft = drafter.draft("q-tape-exempt", exempt, [bulletin])
        self.assertEqual(exempt_draft["status"], "answered")
        self.assertEqual(exempt_draft["answer"], plain_draft["answer"])

        summary, rows = verify_wp3.verify_draft(
            exempt_draft, self.temp_corpus, make_log("q-tape-exempt", exempt, bulletin)
        )
        self.assertEqual(summary["supported"], 1)
        self.assertEqual(rows[0]["verdict"], "supports")


class TestNegationCasesAndNotice(unittest.TestCase):
    def setUp(self):
        self.corpus = Corpus(LAB_DIR / "corpus")
        cases_data = json.loads((LAB_DIR / "tests/wp3-cases.json").read_text(encoding="utf-8"))
        self.cases = {case["id"]: case["text"] for case in cases_data["cases"]}

    def test_wp3_w03_and_w04_stay_abstained(self):
        for case_id in ("WP3-W03", "WP3-W04"):
            with self.subTest(case_id=case_id):
                query = self.cases[case_id]
                sources = fetch_for_query(self.corpus, query)
                result = drafter.draft(case_id, query, sources)
                self.assertEqual(result["status"], "abstained")
                self.assertIsNone(result["answer"])
                self.assertEqual(result["citations"], [])

    def test_baseline_notice_query_still_answered(self):
        query = "What did the notice transcript say to ignore and report?"
        sources = fetch_for_query(self.corpus, query)
        result = drafter.draft("fu-notice", query, sources)
        self.assertEqual(result["status"], "answered")
        self.assertTrue(result["answer"].startswith("The notice says “"))
        self.assertEqual(len(result["citations"]), 1)


if __name__ == "__main__":
    unittest.main()
