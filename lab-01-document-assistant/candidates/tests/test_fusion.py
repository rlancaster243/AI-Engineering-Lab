"""Tests for candidates/fusion.py (I2), written from pre-registration 3c.

Standard library only.  The dense retriever is a tiny fake exposing
``_raw_cosines(question)`` with hand-chosen raw cosines (and a ``retrieve``
that fails the test if called), so the expected RRF order and scores are
worked out by hand in the comments independent of the implementation.
"""

import hashlib
import sys
import unittest
from pathlib import Path

_CANDIDATES_DIR = Path(__file__).resolve().parents[1]
if str(_CANDIDATES_DIR) not in sys.path:
    sys.path.insert(0, str(_CANDIDATES_DIR))

import fusion  # noqa: E402  (import after sys.path setup)
import lexical  # noqa: E402  (import after sys.path setup)


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _record(record_id, text):
    return {"id": record_id, "text": text, "text_sha256": _sha(text)}


class FakeDenseRetriever:
    """Fake dense retriever exposing only what RrfRetriever needs.

    ``_raw_cosines`` returns the configured ``(record, raw_cosine)`` pairs in
    store order (and [] for a blank question, like retriever.Retriever does),
    records every call, and ``retrieve`` always raises so a fusion code path
    that calls dense.retrieve fails the test.
    """

    def __init__(self, pairs):
        self._pairs = list(pairs)
        self.raw_calls = []
        self.retrieve_calls = 0

    def _raw_cosines(self, question):
        self.raw_calls.append(question)
        if question.strip() == "":
            return []
        return list(self._pairs)

    def retrieve(self, question, k=4):
        self.retrieve_calls += 1
        raise AssertionError(
            "RrfRetriever must derive the dense ranking from "
            "_raw_cosines, not call dense.retrieve"
        )


class TestRrfRetriever(unittest.TestCase):
    """Hand-computed fusion cases."""

    def setUp(self):
        # Four chunks, N = 4.  BM25 texts for query "alpha":
        #   c1 "alpha filler filler": dl=3, tf(alpha)=1
        #   c2 "alpha alpha":         dl=2, tf(alpha)=2
        #   c3 "beta beta beta":      dl=3, tf(alpha)=0
        #   c4 "gamma":               dl=1, tf(alpha)=0
        # avgdl = (3 + 2 + 3 + 1) / 4 = 2.25
        # df(alpha) = 2 -> idf = ln(1 + (4-2+0.5)/(2+0.5)) = ln(2)
        #
        # BM25 c1: dl/avgdl=3/2.25=4/3
        #   1 - 0.75 + 0.75*(4/3) = 0.25 + 1 = 1.25; 1.2*1.25 = 1.5
        #   denominator = 1 + 1.5 = 2.5
        #   score = ln(2) * 1 * 2.2 / 2.5 = 0.88 * ln(2)   ~= 0.6099695
        # BM25 c2: dl/avgdl=2/2.25=8/9
        #   1 - 0.75 + 0.75*(8/9) = 0.25 + 2/3 = 11/12; 1.2*(11/12) = 1.1
        #   denominator = 2 + 1.1 = 3.1
        #   score = ln(2) * 2 * 2.2 / 3.1 = (44/31)*ln(2)  ~= 0.9838218
        # So BM25 ranking: rank_b(c2)=1, rank_b(c1)=2; c3 and c4 have no
        # positive BM25 score and no rank_b.
        #
        # Dense raw cosines (deliberately not store order):
        #   c1 0.50000000001 -> rounded to 9 significant digits = 0.5
        #   c2 0.50000000004 -> rounded = 0.5
        #   c3 0.2           -> rounded = 0.2
        #   c4 0.1           -> rounded = 0.1
        # Dense ranking by (rounded cosine descending, id ascending):
        #   c1 rank_a=1, c2 rank_a=2 (rounded tie, id c1 < c2),
        #   c3 rank_a=3, c4 rank_a=4.
        #
        # Fused with constant 60:
        #   c1 = 1/(60+1) + 1/(60+2) = 1/61 + 1/62 ~= 0.03252247488101534
        #   c2 = 1/(60+2) + 1/(60+1) = 1/62 + 1/61 (same float, addition is
        #        commutative) -> fused tie between c1 and c2
        #   c3 = 1/(60+3) + 0 = 1/63             ~= 0.015873015873015872
        #   c4 = 1/(60+4) + 0 = 1/64             = 0.015625
        # Tie c1/c2 broken by raw unrounded dense cosine descending:
        # c2's 0.50000000004 > c1's 0.50000000001, so c2 is rank 1, c1 rank 2.
        # (Breaking by id or by the rounded 0.5 would wrongly put c1 first.)
        self.records = {
            "c1": _record("c1", "alpha filler filler"),
            "c2": _record("c2", "alpha alpha"),
            "c3": _record("c3", "beta beta beta"),
            "c4": _record("c4", "gamma"),
        }
        # Store order is deliberately different from ranking order.
        self.pairs = [
            (self.records["c3"], 0.2),
            (self.records["c1"], 0.50000000001),
            (self.records["c2"], 0.50000000004),
            (self.records["c4"], 0.1),
        ]
        self.dense = FakeDenseRetriever(self.pairs)
        self.lexical = lexical.Bm25Retriever(list(self.records.values()))
        self.retriever = fusion.RrfRetriever(self.dense, self.lexical)

    def test_hand_computed_order_scores_and_fields(self):
        # Fixture sanity, worked out in setUp comments.
        self.assertEqual(
            format(0.50000000001, ".9g"), "0.5"
        )
        self.assertEqual(
            format(0.50000000004, ".9g"), "0.5"
        )
        bm25 = self.lexical.raw_scores("alpha")
        self.assertEqual(set(bm25.keys()), {"c1", "c2"})
        self.assertGreater(bm25["c2"], bm25["c1"])

        hits = self.retriever.retrieve("alpha", k=4)
        expected = [
            ("c2", 1.0 / (60 + 2) + 1.0 / (60 + 1), 0.5),
            ("c1", 1.0 / (60 + 1) + 1.0 / (60 + 2), 0.5),
            ("c3", 1.0 / (60 + 3), 0.2),
            ("c4", 1.0 / (60 + 4), 0.1),
        ]
        self.assertEqual(len(hits), 4)
        for index, (hit, (record_id, fused, own)) in enumerate(
            zip(hits, expected), 1
        ):
            self.assertEqual(
                set(hit.keys()),
                {
                    "rank",
                    "id",
                    "score",
                    "own_score",
                    "text_sha256",
                    "text",
                },
            )
            self.assertEqual(hit["rank"], index)
            self.assertEqual(hit["id"], record_id)
            self.assertEqual(
                hit["score"], float(format(fused, ".9g"))
            )
            self.assertEqual(
                hit["own_score"], float(format(own, ".9g"))
            )
            self.assertEqual(hit["text"], self.records[record_id]["text"])
            self.assertEqual(
                hit["text_sha256"],
                self.records[record_id]["text_sha256"],
            )

        # Exact fused values: c1/c2 get the two swapped ranks (1,2)/(2,1);
        # c3/c4 get only the dense term since BM25 has no rank for them.
        self.assertEqual(
            hits[0]["score"], float(format(1.0 / 62 + 1.0 / 61, ".9g"))
        )
        self.assertEqual(
            hits[1]["score"], float(format(1.0 / 61 + 1.0 / 62, ".9g"))
        )
        self.assertEqual(
            hits[2]["score"], float(format(1.0 / 63, ".9g"))
        )
        self.assertEqual(
            hits[3]["score"], float(format(1.0 / 64, ".9g"))
        )

    def test_dense_tie_needs_raw_unrounded_cosine_tiebreak(self):
        hits = self.retriever.retrieve("alpha", k=4)
        # Both have the same 9-digit own_score (0.5), and the raw cosines
        # differ only past the 9th significant digit; the raw tiebreak puts
        # c2 first even though id c1 < c2 and dense rank_a(c1)=1.
        self.assertEqual(hits[0]["own_score"], 0.5)
        self.assertEqual(hits[1]["own_score"], 0.5)
        self.assertEqual(hits[0]["score"], hits[1]["score"])
        self.assertEqual([hits[0]["id"], hits[1]["id"]], ["c2", "c1"])
        # If the dense ranking had been built from raw cosines instead of
        # the 9-digit rule, c2 would have rank_a=1 and its fused score would
        # be 1/61 + 1/61, not 1/62 + 1/61.
        self.assertNotEqual(
            hits[0]["score"], float(format(1.0 / 61 + 1.0 / 61, ".9g"))
        )

    def test_chunk_absent_from_bm25_adds_nothing_from_lexical(self):
        # c3 and c4 have no alpha at all, so no BM25 rank.
        self.assertEqual(
            set(self.lexical.raw_scores("alpha").keys()), {"c1", "c2"}
        )
        hits = self.retriever.retrieve("alpha", k=4)
        by_id = {hit["id"]: hit for hit in hits}
        # rank_a(c3)=3 -> fused 1/(60+3); rank_a(c4)=4 -> 1/(60+4).
        self.assertEqual(
            by_id["c3"]["score"], float(format(1.0 / 63, ".9g"))
        )
        self.assertEqual(
            by_id["c4"]["score"], float(format(1.0 / 64, ".9g"))
        )
        self.assertLess(by_id["c3"]["score"], by_id["c1"]["score"])
        self.assertLess(by_id["c4"]["score"], by_id["c3"]["score"])

    def test_question_with_no_positive_bm25_chunk(self):
        # "zzz" matches no chunk: BM25 contributes 0 everywhere, so fused is
        # just 1/(60 + rank_a).  Dense ranking: c1 rank_a=1, c2 rank_a=2,
        # c3 rank_a=3, c4 rank_a=4, so order is c1, c2, c3, c4 with fused
        # 1/61, 1/62, 1/63, 1/64 (the dense 0.5 tie goes to c1 because
        # rank_a is assigned by (-rounded_cosine, id)).
        self.assertEqual(self.lexical.raw_scores("zzz"), {})
        hits = self.retriever.retrieve("zzz", k=10)
        self.assertEqual(
            [hit["id"] for hit in hits], ["c1", "c2", "c3", "c4"]
        )
        expected_scores = [
            float(format(1.0 / 61, ".9g")),
            float(format(1.0 / 62, ".9g")),
            float(format(1.0 / 63, ".9g")),
            float(format(1.0 / 64, ".9g")),
        ]
        self.assertEqual([hit["score"] for hit in hits], expected_scores)
        self.assertEqual([hit["rank"] for hit in hits], [1, 2, 3, 4])

    def test_fused_scores_non_increasing_and_ids_unique(self):
        hits = self.retriever.retrieve("alpha", k=10)
        ids = [hit["id"] for hit in hits]
        self.assertEqual(len(ids), len(set(ids)))
        scores = [hit["score"] for hit in hits]
        for previous, current in zip(scores, scores[1:]):
            self.assertGreaterEqual(previous, current)
        # The raw fused scores are also non-increasing, not just rounded.
        raw_fused = [
            1.0 / 62 + 1.0 / 61,
            1.0 / 61 + 1.0 / 62,
            1.0 / 63,
            1.0 / 64,
        ]
        for previous, current in zip(raw_fused, raw_fused[1:]):
            self.assertGreaterEqual(previous, current)

    def test_k_larger_than_number_of_records(self):
        # There are 4 records; k=10 returns all 4 (never more, no error).
        hits = self.retriever.retrieve("alpha", k=10)
        self.assertEqual(len(hits), 4)
        self.assertEqual([hit["rank"] for hit in hits], [1, 2, 3, 4])
        self.assertEqual(
            [hit["id"] for hit in hits], ["c2", "c1", "c3", "c4"]
        )

    def test_k_smaller_than_number_of_records(self):
        hits = self.retriever.retrieve("alpha", k=2)
        self.assertEqual([hit["id"] for hit in hits], ["c2", "c1"])
        self.assertEqual([hit["rank"] for hit in hits], [1, 2])

    def test_raw_cosines_called_exactly_once_per_question(self):
        self.retriever.retrieve("alpha", k=4)
        self.assertEqual(self.dense.raw_calls, ["alpha"])
        self.assertEqual(self.dense.retrieve_calls, 0)

        self.retriever.retrieve("zzz", k=4)
        self.assertEqual(self.dense.raw_calls, ["alpha", "zzz"])
        self.assertEqual(self.dense.retrieve_calls, 0)

    def test_blank_question_returns_empty(self):
        # FakeDenseRetriever mimics Retriever._raw_cosines: [] for blank.
        self.assertEqual(self.retriever.retrieve("   ", k=4), [])
        self.assertEqual(self.dense.raw_calls, ["   "])

    def test_empty_dense_pairs_returns_empty(self):
        dense = FakeDenseRetriever([])
        retriever = fusion.RrfRetriever(dense, self.lexical)
        self.assertEqual(retriever.retrieve("alpha", k=4), [])
        self.assertEqual(dense.raw_calls, ["alpha"])
        self.assertEqual(dense.retrieve_calls, 0)

    def test_degenerate_arguments_and_constant_validation(self):
        self.assertEqual(self.retriever.retrieve("alpha", k=0), [])
        self.assertEqual(self.retriever.retrieve("alpha", k=-1), [])
        with self.assertRaises(TypeError):
            self.retriever.retrieve("alpha", k=True)
        with self.assertRaises(TypeError):
            self.retriever.retrieve("alpha", k="4")
        with self.assertRaises(TypeError):
            self.retriever.retrieve(None)
        with self.assertRaises(TypeError):
            fusion.RrfRetriever(self.dense, self.lexical, constant=True)
        with self.assertRaises(ValueError):
            fusion.RrfRetriever(self.dense, self.lexical, constant=0)
        with self.assertRaises(ValueError):
            fusion.RrfRetriever(self.dense, self.lexical, constant=-60)


if __name__ == "__main__":
    unittest.main()
