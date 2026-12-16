"""Tests for candidates/lexical.py (I1), written from pre-registration 3b.

Standard library only.  Every expected BM25 number is worked out by hand in
the comments and written as an explicit formula with concrete numbers in the
test, independent of the implementation under test.
"""

import hashlib
import math
import sys
import unittest
from pathlib import Path

_CANDIDATES_DIR = Path(__file__).resolve().parents[1]
if str(_CANDIDATES_DIR) not in sys.path:
    sys.path.insert(0, str(_CANDIDATES_DIR))

import lexical  # noqa: E402  (import after sys.path setup)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _record(record_id, text):
    """Minimal record with the three fields the contract says to use."""
    return {"id": record_id, "text": text, "text_sha256": _sha(text)}


class TestBm25Tokenize(unittest.TestCase):
    """Tokenizer cases from section 3b."""

    def test_straight_apostrophe_deleted(self):
        # "Utterson's" -> lower "utterson's" -> delete ' -> "uttersons"
        self.assertEqual(
            lexical.bm25_tokenize("Utterson's house"),
            ["uttersons", "house"],
        )
        self.assertEqual(
            lexical.bm25_tokenize("O'Brien's"),
            ["obriens"],
        )

    def test_curly_single_quotes_and_backtick_deleted(self):
        # U+2019 (right single quote), U+2018 (left single quote), U+0060.
        self.assertEqual(lexical.bm25_tokenize("don\u2019t"), ["dont"])
        self.assertEqual(lexical.bm25_tokenize("it\u2018s"), ["its"])
        self.assertEqual(lexical.bm25_tokenize("`quoted`"), ["quoted"])
        self.assertEqual(
            lexical.bm25_tokenize("He said \u2018don\u2019t\u2019 backtick`"),
            ["he", "said", "dont", "backtick"],
        )

    def test_accents_and_combining_marks_dropped(self):
        # NFKD decomposes é, ï, é and leaves combining marks; those are
        # dropped, so accented letters become their base letters.
        self.assertEqual(
            lexical.bm25_tokenize("Caf\u00e9 na\u00efve r\u00e9sum\u00e9"),
            ["cafe", "naive", "resume"],
        )
        # Decomposed input (e + U+0301) behaves the same.
        self.assertEqual(lexical.bm25_tokenize("E\u0301COLE"), ["ecole"])
        self.assertEqual(lexical.bm25_tokenize("FA\u00c7ADE"), ["facade"])

    def test_lowercase_and_punctuation_split(self):
        self.assertEqual(
            lexical.bm25_tokenize("State-of-the-Art, foo_bar!"),
            ["state", "of", "the", "art", "foo", "bar"],
        )
        self.assertEqual(
            lexical.bm25_tokenize("Why?  Because: yes."),
            ["why", "because", "yes"],
        )

    def test_digits_kept_as_alnum_runs(self):
        self.assertEqual(
            lexical.bm25_tokenize("Chapter 3, verse 2b, 42."),
            ["chapter", "3", "verse", "2b", "42"],
        )
        self.assertEqual(lexical.bm25_tokenize("007"), ["007"])

    def test_nfkd_compatibility_decomposition(self):
        # U+FB01 LATIN SMALL LIGATURE FI -> "fi"; U+00BD VULGAR FRACTION ONE
        # HALF -> "1" U+2044 "2", so findall yields "1" and "2" (U+2044 is
        # not in [a-z0-9]).
        self.assertEqual(lexical.bm25_tokenize("\ufb01le \u00bd"), ["file", "1", "2"])

    def test_empty_and_no_alnum(self):
        self.assertEqual(lexical.bm25_tokenize(""), [])
        self.assertEqual(lexical.bm25_tokenize("--- ... \u2014"), [])

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            lexical.bm25_tokenize(None)
        with self.assertRaises(TypeError):
            lexical.bm25_tokenize(123)


class TestBm25HandComputed(unittest.TestCase):
    """Tiny hand-computed corpora with exact expected BM25 values."""

    def setUp(self):
        # Corpus A, N = 2:
        #   d1 "apple banana apple": dl=3, tf(apple)=2, tf(banana)=1
        #   d2 "banana cherry":      dl=2, tf(banana)=1, tf(cherry)=1
        # avgdl = (3 + 2) / 2 = 2.5
        # df(apple)=1, df(banana)=2, df(cherry)=1
        # idf(apple)  = ln(1 + (2-1+0.5)/(1+0.5)) = ln(2)
        # idf(banana) = ln(1 + (2-2+0.5)/(2+0.5)) = ln(1.2)
        # idf(cherry) = ln(2)
        self.records = [
            _record("d1", "apple banana apple"),
            _record("d2", "banana cherry"),
        ]
        self.index = lexical.Bm25Index(self.records)
        self.retriever = lexical.Bm25Retriever(self.records)

    def _idf_apple(self):
        return math.log(1.0 + (2 - 1 + 0.5) / (1 + 0.5))

    def _idf_banana(self):
        return math.log(1.0 + (2 - 2 + 0.5) / (2 + 0.5))

    def _apple_d1(self):
        # tf=2, dl=3, avgdl=2.5, idf=ln(2)
        # denominator = 2 + 1.2 * (1 - 0.75 + 0.75 * 3 / 2.5)
        #             = 2 + 1.2 * (0.25 + 0.9) = 2 + 1.38 = 3.38
        # numerator   = ln(2) * 2 * (1.2 + 1) = 4.4 * ln(2)
        # score       = 4.4 * ln(2) / 3.38 = 0.902321773509988
        return (
            self._idf_apple() * 2 * (1.2 + 1)
            / (2 + 1.2 * (1 - 0.75 + 0.75 * 3 / 2.5))
        )

    def _banana_d1(self):
        # tf=1, dl=3: denominator = 1 + 1.2 * 1.15 = 2.38
        # score = ln(1.2) * 1 * 2.2 / 2.38 = 0.16853253149021016
        return (
            self._idf_banana() * 1 * (1.2 + 1)
            / (1 + 1.2 * (1 - 0.75 + 0.75 * 3 / 2.5))
        )

    def _banana_d2(self):
        # tf=1, dl=2, avgdl=2.5: dl/avgdl=0.8
        # denominator = 1 + 1.2 * (0.25 + 0.6) = 1 + 1.02 = 2.02
        # score = ln(1.2) * 1 * 2.2 / 2.02 = 0.198568...
        return (
            self._idf_banana() * 1 * (1.2 + 1)
            / (1 + 1.2 * (1 - 0.75 + 0.75 * 2 / 2.5))
        )

    def test_index_attributes(self):
        self.assertEqual(self.index.n_docs, 2)
        self.assertEqual(self.index.avgdl, 2.5)

    def test_single_token_scores_and_zero_score_omitted(self):
        # d2 has tf(apple)=0, so its BM25 score is 0 and it has no rank.
        scores = self.index.scores("apple")
        self.assertEqual(scores, {"d1": self._apple_d1()})
        self.assertAlmostEqual(scores["d1"], 0.902321773509988, places=12)
        self.assertNotIn("d2", scores)

        # Query "cherry" matches d2 only.
        idf_cherry = self._idf_apple()  # df(cherry)=1, N=2 -> ln(2)
        expected_cherry_d2 = (
            idf_cherry * 1 * (1.2 + 1)
            / (1 + 1.2 * (1 - 0.75 + 0.75 * 2 / 2.5))
        )
        self.assertEqual(
            self.index.scores("cherry"), {"d2": expected_cherry_d2}
        )

        # Query "banana" matches both chunks with different scores.
        self.assertEqual(
            self.index.scores("banana"),
            {"d1": self._banana_d1(), "d2": self._banana_d2()},
        )

    def test_query_token_multiplicity_and_fsum_order(self):
        # Query "apple banana apple": occurrences apple, banana, apple.
        # d1 = fsum([v_apple, v_banana, v_apple]) (the duplicate adds).
        # d2 = fsum([0.0, v_banana, 0.0]) because d2 has no apple.
        expected_d1 = math.fsum(
            [self._apple_d1(), self._banana_d1(), self._apple_d1()]
        )
        expected_d2 = math.fsum([0.0, self._banana_d2(), 0.0])
        self.assertEqual(
            self.index.scores("apple banana apple"),
            {"d1": expected_d1, "d2": expected_d2},
        )
        # The duplicate really adds: the result is strictly larger than a
        # query with one apple and one banana.
        once = self.index.scores("apple banana")
        self.assertGreater(
            self.index.scores("apple banana apple")["d1"], once["d1"]
        )

    def test_token_in_no_chunk_contributes_zero(self):
        # "zzz" appears in no chunk: contributes 0, not an idf term.
        expected_d1 = math.fsum(
            [self._apple_d1(), 0.0, self._apple_d1()]
        )
        self.assertEqual(
            self.index.scores("apple zzz apple"),
            {"d1": expected_d1},
        )
        # A query whose only token is absent has no positive score at all.
        self.assertEqual(self.index.scores("zzz"), {})

    def test_no_positive_chunk_returns_empty_everywhere(self):
        self.assertEqual(self.index.scores("zzz"), {})
        self.assertEqual(self.retriever.raw_scores("zzz"), {})
        self.assertEqual(self.retriever.retrieve("zzz"), [])

    def test_retrieve_hit_dict_and_rounding(self):
        hits = self.retriever.retrieve("apple")
        expected_raw = self._apple_d1()
        self.assertEqual(len(hits), 1)
        self.assertEqual(
            set(hits[0].keys()),
            {"rank", "id", "score", "text_sha256", "text"},
        )
        self.assertEqual(hits[0]["rank"], 1)
        self.assertEqual(hits[0]["id"], "d1")
        self.assertEqual(
            hits[0]["score"], float(format(expected_raw, ".9g"))
        )
        self.assertEqual(hits[0]["text_sha256"], _sha("apple banana apple"))
        self.assertEqual(hits[0]["text"], "apple banana apple")

    def test_retrieve_k_larger_than_positive_chunks(self):
        # Only d1 has a positive score, so even k=50 returns one hit.
        hits = self.retriever.retrieve("apple", k=50)
        self.assertEqual([hit["id"] for hit in hits], ["d1"])
        self.assertEqual([hit["rank"] for hit in hits], [1])

    def test_retrieve_orders_by_raw_score_descending(self):
        # d2 (dl=2) scores higher than d1 (dl=3) for "banana":
        # 0.198568... vs 0.168532..., so d2 is rank 1 and d1 rank 2.
        hits = self.retriever.retrieve("banana", k=10)
        self.assertEqual([hit["id"] for hit in hits], ["d2", "d1"])
        self.assertEqual([hit["rank"] for hit in hits], [1, 2])
        self.assertGreater(self._banana_d2(), self._banana_d1())
        self.assertEqual(
            hits[0]["score"],
            float(format(self._banana_d2(), ".9g")),
        )
        self.assertEqual(
            hits[1]["score"],
            float(format(self._banana_d1(), ".9g")),
        )

    def test_raw_scores_returns_a_fresh_dict(self):
        scores = self.retriever.raw_scores("apple")
        self.assertEqual(scores, self.index.scores("apple"))
        scores["injected"] = 1.0
        self.assertEqual(
            self.retriever.raw_scores("apple"),
            {"d1": self._apple_d1()},
        )

    def test_retrieve_degenerate_arguments(self):
        self.assertEqual(self.retriever.retrieve("apple", k=0), [])
        self.assertEqual(self.retriever.retrieve("apple", k=-3), [])
        self.assertEqual(self.retriever.retrieve(""), [])
        with self.assertRaises(TypeError):
            self.retriever.retrieve("apple", k=True)
        with self.assertRaises(TypeError):
            self.retriever.retrieve("apple", k="4")
        with self.assertRaises(TypeError):
            self.retriever.retrieve(None)
        with self.assertRaises(TypeError):
            self.retriever.raw_scores(None)

    def test_accented_chunk_text_reaches_tokenizer(self):
        # The index uses bm25_tokenize on the chunk too: "Café" -> "cafe".
        retriever = lexical.Bm25Retriever([_record("d1", "Caf\u00e9")])
        hits = retriever.retrieve("cafe")
        self.assertEqual([hit["id"] for hit in hits], ["d1"])


class TestBm25TiesAndCorpusShape(unittest.TestCase):
    """Tie ordering, N from all given records, zero-score chunks, empty."""

    def test_tie_scores_break_by_chunk_id_ascending(self):
        # N = 3 records given (including the zero-score chunk-c):
        #   chunk-b "alpha": dl=1, tf(alpha)=1
        #   chunk-a "alpha": dl=1, tf(alpha)=1
        #   chunk-c "beta":  dl=1, tf(alpha)=0
        # avgdl = 3/3 = 1.0
        # df(alpha) = 2 -> idf = ln(1 + (3-2+0.5)/(2+0.5)) = ln(1.6)
        # dl/avgdl = 1 -> denominator = 1 + 1.2*(1-0.75+0.75*1) = 2.2
        # numerator = idf * 1 * 2.2 -> both scores equal.
        records = [
            _record("chunk-b", "alpha"),
            _record("chunk-a", "alpha"),
            _record("chunk-c", "beta"),
        ]
        index = lexical.Bm25Index(records)
        retriever = lexical.Bm25Retriever(records)
        self.assertEqual(index.n_docs, 3)
        self.assertEqual(index.avgdl, 1.0)

        idf = math.log(1.0 + (3 - 2 + 0.5) / (2 + 0.5))
        expected = (
            idf * 1 * (1.2 + 1)
            / (1 + 1.2 * (1 - 0.75 + 0.75 * 1 / 1.0))
        )
        self.assertEqual(
            index.scores("alpha"),
            {"chunk-b": expected, "chunk-a": expected},
        )

        # Equal raw scores sort by id ascending, despite record order b, a.
        hits = retriever.retrieve("alpha", k=10)
        self.assertEqual([hit["id"] for hit in hits], ["chunk-a", "chunk-b"])
        self.assertEqual([hit["rank"] for hit in hits], [1, 2])
        self.assertEqual(hits[0]["score"], hits[1]["score"])
        self.assertEqual(
            hits[0]["score"], float(format(expected, ".9g"))
        )
        # chunk-c has score 0 and no BM25 rank.
        self.assertNotIn("chunk-c", index.scores("alpha"))
        self.assertNotIn("chunk-c", [hit["id"] for hit in hits])

        # k=1 keeps the first hit in tie order.
        one = retriever.retrieve("alpha", k=1)
        self.assertEqual([hit["id"] for hit in one], ["chunk-a"])

    def test_empty_record_list(self):
        index = lexical.Bm25Index([])
        self.assertEqual(index.n_docs, 0)
        self.assertEqual(index.avgdl, 0.0)
        self.assertEqual(index.scores("apple"), {})

        retriever = lexical.Bm25Retriever([])
        self.assertEqual(retriever.raw_scores("apple"), {})
        self.assertEqual(retriever.retrieve("apple"), [])

    def test_record_validation(self):
        with self.assertRaises(TypeError):
            lexical.Bm25Index([object()])
        with self.assertRaises(ValueError):
            lexical.Bm25Index([{"id": "d1", "text": "a"}])
        with self.assertRaises(TypeError):
            lexical.Bm25Index(
                [{"id": "d1", "text": 7, "text_sha256": "abc"}]
            )
        with self.assertRaises(ValueError):
            lexical.Bm25Index(
                [_record("d1", "a"), _record("d1", "b")]
            )
        with self.assertRaises(TypeError):
            lexical.Bm25Index(123)


if __name__ == "__main__":
    unittest.main()
