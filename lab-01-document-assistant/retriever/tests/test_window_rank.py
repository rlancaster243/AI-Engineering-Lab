"""Tests for the WM-1 neighbor-window retriever, written from lab01-wp4b-contract.md.

Standard library only. No network. The real model is never loaded: the
embedder here is a tiny deterministic fake that returns fixed vectors.
"""

import copy
import hashlib
import math
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("retriever", "store", "embedder"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import retriever  # noqa: E402  (import after sys.path setup)

BASE_HIT_KEYS = {
    "rank",
    "id",
    "score",
    "text_sha256",
    "section",
    "ordinal",
    "line_start",
    "line_end",
    "text",
}
WINDOW_HIT_KEYS = BASE_HIT_KEYS | {"own_score", "window_ids"}


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _round9(value):
    return float(f"{value:.9g}")


class FakeEmbedder:
    """Deterministic embedder: exact text lookup or a single fixed vector."""

    def __init__(self, fixed=None, default=None):
        self.fixed = dict(fixed or {})
        self.default = default
        self.calls = []

    def embed(self, text):
        self.calls.append(text)
        if text in self.fixed:
            return list(self.fixed[text])
        if self.default is not None:
            return list(self.default)
        raise AssertionError(f"unexpected embedding request for {text!r}")


def make_record(
    record_id,
    vector,
    text,
    section_number=1,
    section_title="Section One",
    ordinal=1,
    line_start=10,
    line_end=20,
    source_id="source",
):
    return {
        "id": record_id,
        "source_id": source_id,
        "source": source_id + ".txt",
        "section": {"number": section_number, "title": section_title},
        "ordinal": ordinal,
        "line_start": line_start,
        "line_end": line_end,
        "text": text,
        "text_sha256": _sha256_text(text),
        "word_count": len(text.split()),
        "tokens": len(text.split()),
        "vector": list(vector),
    }


def store_one_records():
    """Records covering section edges, a one-chunk section and an ordinal gap.

    Section 1 ("One"): ordinal 1 (cos 1), ordinal 2 (cos 0), ordinal 3 (cos -1)
    Section 2 ("Two"): ordinal 1 only (cos 1)
    Section 3 ("Three"): ordinals 1 (cos 1), 3 (cos 0), 4 (cos 0)
    The records are deliberately not in ordinal/section order.
    """
    return [
        make_record(
            "s1:001", [1.0, 0.0], "A",
            section_number=1, section_title="One", ordinal=1,
            line_start=1, line_end=2,
        ),
        make_record(
            "s3:003", [0.0, 1.0], "F",
            section_number=3, section_title="Three", ordinal=3,
            line_start=13, line_end=14,
        ),
        make_record(
            "s2:001", [1.0, 0.0], "D",
            section_number=2, section_title="Two", ordinal=1,
            line_start=7, line_end=8,
        ),
        make_record(
            "s1:003", [-1.0, 0.0], "C",
            section_number=1, section_title="One", ordinal=3,
            line_start=5, line_end=6,
        ),
        make_record(
            "s3:001", [1.0, 0.0], "E",
            section_number=3, section_title="Three", ordinal=1,
            line_start=9, line_end=10,
        ),
        make_record(
            "s1:002", [0.0, 1.0], "B",
            section_number=1, section_title="One", ordinal=2,
            line_start=3, line_end=4,
        ),
        make_record(
            "s3:004", [0.0, 1.0], "G",
            section_number=3, section_title="Three", ordinal=4,
            line_start=15, line_end=16,
        ),
    ]


def expected_base_hits(records):
    """Frozen expected base-class hits for store_one_records with query [1, 0]."""
    by_id = {record["id"]: record for record in records}
    order = [
        ("s1:001", 1.0),
        ("s2:001", 1.0),
        ("s3:001", 1.0),
        ("s1:002", 0.0),
        ("s3:003", 0.0),
        ("s3:004", 0.0),
        ("s1:003", -1.0),
    ]
    hits = []
    for rank, (record_id, score) in enumerate(order, 1):
        record = by_id[record_id]
        hits.append(
            {
                "rank": rank,
                "id": record_id,
                "score": score,
                "text_sha256": record["text_sha256"],
                "section": {
                    "number": record["section"]["number"],
                    "title": record["section"]["title"],
                },
                "ordinal": record["ordinal"],
                "line_start": record["line_start"],
                "line_end": record["line_end"],
                "text": record["text"],
            }
        )
    return hits


class WindowMeanRankingTests(unittest.TestCase):
    def _window_retriever(self, records=None):
        if records is None:
            records = store_one_records()
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        return retriever.WindowMeanRetriever(records, embedder)

    def test_module_constant_wm_window_is_one(self):
        self.assertEqual(retriever.WM_WINDOW, 1)

    def test_hits_have_exactly_the_documented_keys(self):
        wm_retriever = self._window_retriever()
        hits = wm_retriever.retrieve("q", 10)
        self.assertEqual(len(hits), 7)
        for hit in hits:
            with self.subTest(hit=hit["id"]):
                self.assertEqual(set(hit.keys()), WINDOW_HIT_KEYS)
                self.assertIsInstance(hit["window_ids"], list)
                for item in hit["window_ids"]:
                    self.assertIsInstance(item, str)
        base_retriever = retriever.Retriever(
            store_one_records(), FakeEmbedder(fixed={"q": [1.0, 0.0]})
        )
        for hit in base_retriever.retrieve("q", 10):
            with self.subTest(base_hit=hit["id"]):
                self.assertEqual(set(hit.keys()), BASE_HIT_KEYS)

    def test_window_scores_order_edges_one_chunk_section_and_gap(self):
        wm_retriever = self._window_retriever()
        hits = wm_retriever.retrieve("q", 10)
        expected_order = [
            "s2:001",
            "s3:001",
            "s1:001",
            "s1:002",
            "s3:003",
            "s3:004",
            "s1:003",
        ]
        self.assertEqual([hit["id"] for hit in hits], expected_order)
        expected_scores = {
            "s2:001": 1.0,
            "s3:001": 1.0,
            "s1:001": 0.5,
            "s1:002": 0.0,
            "s3:003": 0.0,
            "s3:004": 0.0,
            "s1:003": -0.5,
        }
        expected_own = {
            "s2:001": 1.0,
            "s3:001": 1.0,
            "s1:001": 1.0,
            "s1:002": 0.0,
            "s3:003": 0.0,
            "s3:004": 0.0,
            "s1:003": -1.0,
        }
        expected_windows = {
            "s1:001": ["s1:001", "s1:002"],
            "s1:002": ["s1:001", "s1:002", "s1:003"],
            "s1:003": ["s1:002", "s1:003"],
            "s2:001": ["s2:001"],
            "s3:001": ["s3:001"],
            "s3:003": ["s3:003", "s3:004"],
            "s3:004": ["s3:003", "s3:004"],
        }
        for rank, hit in enumerate(hits, 1):
            with self.subTest(hit=hit["id"]):
                self.assertEqual(hit["rank"], rank)
                self.assertEqual(hit["score"], expected_scores[hit["id"]])
                self.assertEqual(hit["own_score"], expected_own[hit["id"]])
                self.assertEqual(hit["window_ids"], expected_windows[hit["id"]])
                self.assertEqual(
                    hit["section"],
                    next(
                        record["section"]
                        for record in store_one_records()
                        if record["id"] == hit["id"]
                    ),
                )

    def test_same_ordinal_in_different_sections_never_mixes(self):
        wm_retriever = self._window_retriever()
        hits = {hit["id"]: hit for hit in wm_retriever.retrieve("q", 10)}
        # s2:001 and s3:001 both have ordinal 1 but are in different sections.
        self.assertEqual(hits["s2:001"]["window_ids"], ["s2:001"])
        self.assertEqual(hits["s3:001"]["window_ids"], ["s3:001"])
        self.assertNotIn("s2:001", hits["s3:003"]["window_ids"])
        self.assertNotIn("s3:001", hits["s1:001"]["window_ids"])

    def test_ordinal_gap_is_not_a_neighbour(self):
        wm_retriever = self._window_retriever()
        hits = {hit["id"]: hit for hit in wm_retriever.retrieve("q", 10)}
        # Section 3 has ordinals 1, 3, 4: 1 is not adjacent to 3.
        self.assertEqual(hits["s3:001"]["window_ids"], ["s3:001"])
        self.assertEqual(hits["s3:001"]["score"], 1.0)
        self.assertEqual(hits["s3:003"]["window_ids"], ["s3:003", "s3:004"])
        self.assertEqual(hits["s3:004"]["window_ids"], ["s3:003", "s3:004"])
        self.assertEqual(hits["s3:003"]["score"], 0.0)
        self.assertEqual(hits["s3:004"]["score"], 0.0)

    def test_tie_broken_by_own_raw_cosine_then_id(self):
        records = [
            make_record(
                "r:0", [1.0, 0.0], "R0",
                section_number=1, section_title="One", ordinal=1,
                line_start=1, line_end=2,
            ),
            make_record(
                "r:z", [1.0, 0.0], "RZ",
                section_number=1, section_title="One", ordinal=4,
                line_start=7, line_end=8,
            ),
            make_record(
                "r:m", [0.0, 1.0], "RM",
                section_number=1, section_title="One", ordinal=2,
                line_start=3, line_end=4,
            ),
            make_record(
                "r:a", [-1.0, 0.0], "RA",
                section_number=1, section_title="One", ordinal=3,
                line_start=5, line_end=6,
            ),
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        hits = wm_retriever.retrieve("q", 10)
        # Windows: r:0+r:m -> 0.5; r:m has own 0; r:z has merged 0 and own 1;
        # r:a has merged 0 and own -1.  Among merged-0 hits the own cosine
        # order is r:z (1), r:m (0), r:a (-1), the reverse of id order.
        self.assertEqual(
            [hit["id"] for hit in hits], ["r:0", "r:z", "r:m", "r:a"]
        )
        self.assertEqual([hit["score"] for hit in hits], [0.5, 0.0, 0.0, 0.0])
        self.assertEqual(
            [hit["own_score"] for hit in hits], [1.0, 1.0, 0.0, -1.0]
        )

    def test_equal_merged_and_own_cosine_broken_by_id_ascending(self):
        records = [
            make_record(
                "id:b", [1.0, 0.0], "B",
                section_number=1, section_title="One", ordinal=1,
                line_start=1, line_end=2,
            ),
            make_record(
                "id:a", [1.0, 0.0], "A",
                section_number=2, section_title="Two", ordinal=1,
                line_start=3, line_end=4,
            ),
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        hits = wm_retriever.retrieve("q", 10)
        self.assertEqual([hit["id"] for hit in hits], ["id:a", "id:b"])
        self.assertEqual([hit["score"] for hit in hits], [1.0, 1.0])

    def test_sorting_uses_unrounded_raw_cosines(self):
        # Two one-chunk sections whose own cosines round to the same 9
        # significant digits but are slightly different unrounded.
        vector_a = [1.0, 1.0]
        vector_b = [1.0, 1.0 + 1e-10]
        raw_a = 1.0 / math.sqrt(2.0)
        raw_b = 1.0 / math.sqrt(1.0 + (1.0 + 1e-10) ** 2)
        self.assertEqual(_round9(raw_a), _round9(raw_b))
        self.assertGreater(raw_a, raw_b)
        records = [
            make_record(
                "t:b", vector_a, "TA",
                section_number=1, section_title="One", ordinal=1,
                line_start=1, line_end=2,
            ),
            make_record(
                "t:a", vector_b, "TB",
                section_number=2, section_title="Two", ordinal=1,
                line_start=3, line_end=4,
            ),
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        hits = wm_retriever.retrieve("q", 10)
        # The base class would tie on the rounded score and put t:a first by
        # id; WM-1 sorts on the unrounded raw cosine, so t:b comes first.
        self.assertEqual([hit["id"] for hit in hits], ["t:b", "t:a"])
        self.assertEqual(hits[0]["score"], hits[1]["score"])
        # The rounded own_score is identical; only the raw ordering differs.
        self.assertEqual(hits[0]["own_score"], hits[1]["own_score"])
        raw = wm_retriever._raw_cosines("q")
        self.assertEqual([item[0]["id"] for item in raw], ["t:b", "t:a"])
        self.assertGreater(raw[0][1], raw[1][1])

    def test_score_is_merged_value_and_own_score_is_own_cosine(self):
        records = [
            make_record(
                "u:001", [1.0, 1.0], "U1",
                section_number=1, section_title="One", ordinal=1,
                line_start=1, line_end=2,
            ),
            make_record(
                "u:002", [1.0, 0.0], "U2",
                section_number=1, section_title="One", ordinal=2,
                line_start=3, line_end=4,
            ),
            make_record(
                "u:003", [0.0, 1.0], "U3",
                section_number=1, section_title="One", ordinal=3,
                line_start=5, line_end=6,
            ),
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        hits = {hit["id"]: hit for hit in wm_retriever.retrieve("q", 10)}
        own1 = 1.0 / math.sqrt(2.0)
        own2 = 1.0
        own3 = 0.0
        expected = {
            "u:001": (math.fsum([own1, own2]) / 2.0, own1),
            "u:002": (math.fsum([own1, own2, own3]) / 3.0, own2),
            "u:003": (math.fsum([own2, own3]) / 2.0, own3),
        }
        for record_id, (merged, own) in expected.items():
            with self.subTest(record=record_id):
                hit = hits[record_id]
                self.assertEqual(hit["score"], _round9(merged))
                self.assertEqual(hit["own_score"], _round9(own))
                self.assertNotEqual(hit["score"], hit["own_score"])

    def test_scores_round_to_9_significant_digits_not_decimal_places(self):
        records = [
            make_record(
                "v:001", [1.0, 12.0], "V",
                section_number=1, section_title="One", ordinal=1,
                line_start=1, line_end=2,
            )
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        hit = wm_retriever.retrieve("q", 1)[0]
        raw = 1.0 / math.sqrt(1.0 + 144.0)
        expected = float(f"{raw:.9g}")
        self.assertLess(raw, 0.1)
        self.assertNotEqual(expected, round(raw, 9))
        self.assertEqual(hit["score"], expected)
        self.assertEqual(hit["score"], 0.0830454799)
        self.assertEqual(hit["own_score"], expected)

    def test_prefix_property(self):
        records = [
            make_record(
                f"p:01:{i:03d}",
                [math.cos(i * 0.3), math.sin(i * 0.3)],
                f"P{i}",
                section_number=1, section_title="One",
                ordinal=i, line_start=i, line_end=i,
            )
            for i in range(1, 7)
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        full = wm_retriever.retrieve("q", 8)
        self.assertEqual(len(full), 6)
        for k in (0, 1, 2, 3, 4, 5, 6, 8):
            with self.subTest(k=k):
                self.assertEqual(wm_retriever.retrieve("q", k), full[:k])

    def test_k_edge_cases(self):
        records = store_one_records()
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        self.assertEqual(wm_retriever.retrieve("q", 0), [])
        self.assertEqual(wm_retriever.retrieve("q", -1), [])
        self.assertEqual(wm_retriever.retrieve("q", -100), [])
        larger = wm_retriever.retrieve("q", 100)
        self.assertEqual(len(larger), len(records))
        self.assertEqual(
            [hit["rank"] for hit in larger],
            list(range(1, len(records) + 1)),
        )
        for bad_k in (True, False, 1.5, "4", None, [4]):
            with self.subTest(bad_k=bad_k):
                with self.assertRaises(retriever.RetrieverError):
                    wm_retriever.retrieve("q", bad_k)

    def test_blank_question_returns_empty_without_calling_embedder(self):
        records = store_one_records()
        for question in ("", "   ", "\n\t "):
            with self.subTest(question=question):
                embedder = FakeEmbedder(fixed={})
                wm_retriever = retriever.WindowMeanRetriever(records, embedder)
                self.assertEqual(wm_retriever.retrieve(question, 4), [])
                self.assertEqual(embedder.calls, [])
        embedder = FakeEmbedder(fixed={})
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        for bad_question in (None, 123, ["q"], {"q": "q"}):
            with self.subTest(bad_question=bad_question):
                with self.assertRaises(retriever.RetrieverError):
                    wm_retriever.retrieve(bad_question, 4)
        self.assertEqual(embedder.calls, [])

    def test_empty_store_returns_empty_for_both_classes(self):
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        for cls in (retriever.Retriever, retriever.WindowMeanRetriever):
            with self.subTest(cls=cls.__name__):
                ret_obj = cls([], embedder)
                self.assertEqual(ret_obj.retrieve("q", 4), [])
                self.assertEqual(ret_obj.retrieve("q", 0), [])
                self.assertEqual(embedder.calls, [])

    def test_base_class_retrieve_equals_frozen_expected_list(self):
        records = store_one_records()
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        base_retriever = retriever.Retriever(records, embedder)
        hits = base_retriever.retrieve("q", 10)
        self.assertEqual(hits, expected_base_hits(records))
        self.assertEqual(embedder.calls, ["q"])

    def test_no_mutation_of_records(self):
        records = store_one_records()
        snapshot = copy.deepcopy(records)
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        base_retriever = retriever.Retriever(records, embedder)
        wm_retriever = retriever.WindowMeanRetriever(records, embedder)
        base_retriever.retrieve("q", 10)
        base_retriever._raw_cosines("q")
        wm_retriever.retrieve("q", 10)
        wm_retriever._raw_cosines("q")
        self.assertEqual(records, snapshot)


class RawCosinesTests(unittest.TestCase):
    def test_raw_cosines_returns_every_record_in_store_order_unrounded(self):
        records = [
            make_record(
                "w:002", [1.0, 12.0], "W2",
                section_number=1, section_title="One", ordinal=2,
                line_start=3, line_end=4,
            ),
            make_record(
                "w:001", [1.0, 1.0], "W1",
                section_number=1, section_title="One", ordinal=1,
                line_start=1, line_end=2,
            ),
        ]
        embedder = FakeEmbedder(fixed={"q": [1.0, 0.0]})
        for cls in (retriever.Retriever, retriever.WindowMeanRetriever):
            with self.subTest(cls=cls.__name__):
                ret_obj = cls(records, embedder)
                raw = ret_obj._raw_cosines("q")
                self.assertEqual(len(raw), 2)
                self.assertEqual(
                    [item[0]["id"] for item in raw], ["w:002", "w:001"]
                )
                expected_0 = 1.0 / math.sqrt(1.0 + 144.0)
                expected_1 = 1.0 / math.sqrt(2.0)
                self.assertAlmostEqual(raw[0][1], expected_0, places=15)
                self.assertAlmostEqual(raw[1][1], expected_1, places=15)
                self.assertNotEqual(raw[0][1], _round9(expected_0))
                self.assertNotEqual(raw[1][1], _round9(expected_1))

    def test_raw_cosines_validation_errors_match_retrieve(self):
        records = store_one_records()
        for bad_question in (None, 123, ["q"]):
            embedder = FakeEmbedder(fixed={})
            ret_obj = retriever.Retriever(records, embedder)
            with self.subTest(bad_question=bad_question):
                with self.assertRaises(retriever.RetrieverError):
                    ret_obj._raw_cosines(bad_question)
                self.assertEqual(embedder.calls, [])

        short_query = FakeEmbedder(fixed={"q": [1.0]})
        ret_obj = retriever.Retriever(records, short_query)
        with self.assertRaises(retriever.RetrieverError):
            ret_obj._raw_cosines("q")

        zero_query = FakeEmbedder(fixed={"q": [0.0, 0.0]})
        ret_obj = retriever.Retriever(records, zero_query)
        with self.assertRaises(retriever.RetrieverError):
            ret_obj._raw_cosines("q")

        non_finite_query = FakeEmbedder(fixed={"q": [float("nan"), 1.0]})
        ret_obj = retriever.Retriever(records, non_finite_query)
        with self.assertRaises(retriever.RetrieverError):
            ret_obj._raw_cosines("q")


if __name__ == "__main__":
    unittest.main()
