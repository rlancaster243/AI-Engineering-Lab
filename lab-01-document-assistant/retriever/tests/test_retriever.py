"""Tests for retriever/retriever.py, written from lab01-wp4-contract.md only.

Standard library only. No network. The real model is never loaded: the CLI
model-unavailable test points at a missing model directory only.
"""

import contextlib
import copy
import hashlib
import io
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

_LAB_DIR = Path(__file__).resolve().parents[2]
_RETRIEVER_DIR = _LAB_DIR / "retriever"
_STORE_DIR = _LAB_DIR / "store" / "output" / "pg43-chapters-1-5.store"
for _subdir in ("retriever", "store", "embedder"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import retriever  # noqa: E402  (import after sys.path setup)

RETRIEVER_PATH = _RETRIEVER_DIR / "retriever.py"
COMMITTED_STORE_DIR = _STORE_DIR
REQUIRED_HIT_KEYS = {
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
REQUIRED_RECORD_KEYS = (
    "id",
    "text",
    "text_sha256",
    "vector",
    "section",
    "ordinal",
    "line_start",
    "line_end",
)


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _hash_unit_vector(text, dim):
    values = []
    counter = 0
    while len(values) < dim:
        digest = hashlib.sha256(
            f"{text}:{counter}".encode("utf-8")
        ).digest()
        for byte in digest:
            values.append((byte / 127.5) - 1.0)
            if len(values) == dim:
                break
        counter += 1
    norm = math.sqrt(math.fsum(v * v for v in values))
    if norm == 0.0:
        values = [1.0] + [0.0] * (dim - 1)
        norm = 1.0
    return [v / norm for v in values]


class FakeEmbedder:
    """Deterministic hash-based unit-vector embedder for unit tests."""

    def __init__(self, dim=4, fixed=None):
        self.dim = dim
        self.fixed = dict(fixed or {})
        self.calls = []

    def embed(self, text):
        self.calls.append(text)
        if text in self.fixed:
            return list(self.fixed[text])
        return _hash_unit_vector(text, self.dim)


def make_record(
    record_id,
    vector,
    text=None,
    section_number=1,
    section_title="Section One",
    ordinal=1,
    line_start=10,
    line_end=20,
    **extra
):
    if text is None:
        text = f"Text of {record_id}"
    record = {
        "id": record_id,
        "source_id": "source",
        "source": "source.txt",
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
    record.update(extra)
    return record


def basic_records():
    return [
        make_record("chunk:2", [2.0, 0.0], text="alpha", ordinal=1),
        make_record(
            "chunk:10", [1.0, 0.0], text="beta", ordinal=2,
            line_start=30, line_end=40,
        ),
        make_record("chunk:3", [0.0, 3.0], text="gamma", ordinal=3),
        make_record("chunk:4", [-1.0, 0.0], text="delta", ordinal=4),
    ]


class RetrieverRankingTests(unittest.TestCase):
    def test_ranking_order_tie_break_and_hit_shape(self):
        records = basic_records()
        embedder = FakeEmbedder(dim=2, fixed={"q": [5.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        hits = ret.retrieve("q", 4)
        self.assertEqual(
            [hit["id"] for hit in hits],
            ["chunk:10", "chunk:2", "chunk:3", "chunk:4"],
        )
        self.assertEqual(
            [hit["score"] for hit in hits],
            [1.0, 1.0, 0.0, -1.0],
        )
        self.assertEqual([hit["rank"] for hit in hits], [1, 2, 3, 4])
        hit = hits[0]
        self.assertTrue(hit["rank"] == 1)
        for key in REQUIRED_HIT_KEYS:
            self.assertIn(key, hit)
        record_10 = next(r for r in records if r["id"] == "chunk:10")
        self.assertEqual(hit["id"], record_10["id"])
        self.assertEqual(hit["text"], record_10["text"])
        self.assertEqual(hit["text_sha256"], record_10["text_sha256"])
        self.assertEqual(hit["section"], record_10["section"])
        self.assertEqual(hit["ordinal"], record_10["ordinal"])
        self.assertEqual(hit["line_start"], record_10["line_start"])
        self.assertEqual(hit["line_end"], record_10["line_end"])
        self.assertIsInstance(hit["score"], float)
        self.assertEqual(embedder.calls, ["q"])

    def test_question_is_embedded_verbatim(self):
        records = basic_records()
        question = "  What is it?  \n"
        embedder = FakeEmbedder(dim=2, fixed={question: [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        hits = ret.retrieve(question, 1)
        self.assertEqual(len(hits), 1)
        self.assertEqual(embedder.calls, [question])

    def test_scores_are_rounded_to_9_significant_digits(self):
        records = [make_record("r:01:001", [1.0, 1.0])]
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        expected = 1.0 / math.sqrt(2.0)
        hit = ret.retrieve("q", 1)[0]
        self.assertEqual(hit["score"], float(f"{expected:.9g}"))
        self.assertEqual(hit["score"], 0.707106781)

        records = [make_record("r:01:001", [1e-6, 1.0])]
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        expected = (1e-6) / math.sqrt(1.0 + 1e-12)
        hit = ret.retrieve("q", 1)[0]
        self.assertEqual(hit["score"], float(f"{expected:.9g}"))

    def test_score_below_0_1_rounds_to_9_significant_digits(self):
        # cosine 1/sqrt(1+144) = 0.0830454798537... is below 0.1.
        # float(f"{x:.9g}") is 0.0830454799; round(x, 9) would be 0.08304548.
        records = [make_record("r:01:001", [1.0, 12.0])]
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        raw = 1.0 / math.sqrt(1.0 + 144.0)
        expected = float(f"{raw:.9g}")
        self.assertLess(raw, 0.1)
        self.assertNotEqual(expected, round(raw, 9))
        hit = ret.retrieve("q", 1)[0]
        self.assertEqual(hit["score"], expected)
        self.assertEqual(hit["score"], 0.0830454799)

    def test_retrieve_k_is_a_prefix_of_larger_k(self):
        records = [
            make_record(
                f"r:01:{i:03d}",
                [math.cos(i * 0.3), math.sin(i * 0.3)],
                ordinal=i,
                text=f"record {i}",
            )
            for i in range(1, 7)
        ]
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        full = ret.retrieve("q", 8)
        self.assertEqual(len(full), 6)
        self.assertEqual([hit["rank"] for hit in full], [1, 2, 3, 4, 5, 6])
        for k in (0, 1, 2, 3, 4, 5, 6, 8):
            with self.subTest(k=k):
                self.assertEqual(ret.retrieve("q", k), full[:k])

    def test_k_edge_cases(self):
        records = basic_records()
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        self.assertEqual(ret.retrieve("q", 0), [])
        self.assertEqual(ret.retrieve("q", -1), [])
        self.assertEqual(ret.retrieve("q", -100), [])
        larger = ret.retrieve("q", 10)
        self.assertEqual(len(larger), len(records))
        self.assertEqual(
            [hit["rank"] for hit in larger],
            list(range(1, len(records) + 1)),
        )
        for bad_k in (True, False, 1.5, "4", None, [4]):
            with self.subTest(bad_k=bad_k):
                with self.assertRaises(retriever.RetrieverError):
                    ret.retrieve("q", bad_k)

    def test_blank_question_returns_empty_without_calling_embedder(self):
        records = basic_records()
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever(records, embedder)
        for blank in ("", " ", "   \t\n ", "\r\n"):
            with self.subTest(blank=blank):
                self.assertEqual(ret.retrieve(blank, 4), [])
        self.assertEqual(embedder.calls, [])

    def test_empty_store_is_allowed_and_returns_no_passages(self):
        embedder = FakeEmbedder(dim=2, fixed={"q": [1.0, 0.0]})
        ret = retriever.Retriever([], embedder)
        self.assertEqual(ret.retrieve("q", 4), [])

    def test_dimension_mismatch_zero_vector_and_nonfinite_raise(self):
        records = basic_records()
        for label, vector in (
            ("wrong_length", [1.0, 0.0, 0.0]),
            ("zero_norm", [0.0, 0.0]),
            ("nan", [float("nan"), 1.0]),
            ("inf", [float("inf"), 1.0]),
            ("negative_inf", [1.0, float("-inf")]),
        ):
            with self.subTest(label=label):
                embedder = FakeEmbedder(dim=2, fixed={"q": vector})
                ret = retriever.Retriever(records, embedder)
                with self.assertRaises(retriever.RetrieverError):
                    ret.retrieve("q", 4)


class RetrieverValidationTests(unittest.TestCase):
    def setUp(self):
        self.vector = [1.0, 0.0]

    def _valid_record(self):
        return make_record("r:01:001", self.vector)

    def test_record_not_dict_raises(self):
        for bad in (None, "record", ["record"], 42):
            embedder = FakeEmbedder(dim=2)
            with self.subTest(bad=bad):
                with self.assertRaises(retriever.RetrieverError):
                    retriever.Retriever([bad], embedder)

    def test_record_missing_required_key_raises(self):
        for key in REQUIRED_RECORD_KEYS:
            with self.subTest(key=key):
                record = self._valid_record()
                del record[key]
                with self.assertRaises(retriever.RetrieverError):
                    retriever.Retriever([record], FakeEmbedder(dim=2))

    def test_section_validation_raises(self):
        for bad_section in (
            "not a dict",
            {"title": "Missing number"},
            {"number": 1},
        ):
            record = self._valid_record()
            record["section"] = bad_section
            with self.subTest(bad_section=bad_section):
                with self.assertRaises(retriever.RetrieverError):
                    retriever.Retriever([record], FakeEmbedder(dim=2))

    def test_vectors_must_all_have_one_length(self):
        records = [
            make_record("r:01:001", [1.0, 0.0]),
            make_record("r:01:002", [1.0, 0.0, 0.0], ordinal=2),
        ]
        with self.assertRaises(retriever.RetrieverError):
            retriever.Retriever(records, FakeEmbedder(dim=2))

    def test_invalid_window_raises(self):
        records = [self._valid_record()]
        for bad_window in (-1, -5, 1.5, "1", [1]):
            with self.subTest(bad_window=bad_window):
                with self.assertRaises(retriever.RetrieverError):
                    retriever.Retriever(
                        records, FakeEmbedder(dim=2), window=bad_window
                    )
        # window=0 and positive ints are valid
        for good_window in (0, 1, 3):
            with self.subTest(good_window=good_window):
                ret = retriever.Retriever(
                    records, FakeEmbedder(dim=2), window=good_window
                )
                self.assertIsInstance(ret, retriever.Retriever)

    def test_constructor_still_rejects_negative_window(self):
        records = [self._valid_record()]
        for bad_window in (-1, -5):
            with self.subTest(bad_window=bad_window):
                with self.assertRaises(retriever.RetrieverError):
                    retriever.Retriever(
                        records, FakeEmbedder(dim=2), window=bad_window
                    )


def window_records(reverse=False):
    records = [
        make_record(
            "s1:01:001", [1.0, 0.0], text="First one",
            section_number=1, section_title="First", ordinal=1,
            line_start=1, line_end=5,
        ),
        make_record(
            "s1:01:002", [1.0, 1.0], text="First two",
            section_number=1, section_title="First", ordinal=2,
            line_start=6, line_end=10,
        ),
        make_record(
            "s1:01:003", [0.0, 1.0], text="First three",
            section_number=1, section_title="First", ordinal=3,
            line_start=11, line_end=15,
        ),
        make_record(
            "s2:02:001", [1.0, 0.0], text="Second one",
            section_number=2, section_title="Second", ordinal=1,
            line_start=1, line_end=4,
        ),
        make_record(
            "s2:02:002", [-1.0, 0.0], text="Second two",
            section_number=2, section_title="Second", ordinal=2,
            line_start=5, line_end=8,
        ),
    ]
    if reverse:
        records = list(reversed(records))
    return records


class RetrieverWindowTests(unittest.TestCase):
    def setUp(self):
        self.records = window_records()
        self.embedder = FakeEmbedder(dim=2)
        self.ret = retriever.Retriever(self.records, self.embedder, window=1)

    def _ids(self, entries):
        return [entry["id"] for entry in entries]

    def test_middle_entry_has_before_and_after_in_same_section(self):
        window = self.ret.window_for("s1:01:002")
        self.assertEqual(set(window), {"before", "after"})
        self.assertEqual(self._ids(window["before"]), ["s1:01:001"])
        self.assertEqual(self._ids(window["after"]), ["s1:01:003"])
        entry = window["before"][0]
        self.assertEqual(
            set(entry), {"id", "ordinal", "line_start", "line_end", "text"}
        )
        self.assertEqual(entry["ordinal"], 1)
        self.assertEqual(entry["line_start"], 1)
        self.assertEqual(entry["line_end"], 5)
        self.assertEqual(entry["text"], "First one")

    def test_section_edges_and_cross_section_boundaries(self):
        first = self.ret.window_for("s1:01:001")
        self.assertEqual(first["before"], [])
        self.assertEqual(self._ids(first["after"]), ["s1:01:002"])

        last = self.ret.window_for("s1:01:003")
        self.assertEqual(self._ids(last["before"]), ["s1:01:002"])
        self.assertEqual(last["after"], [])

        second_first = self.ret.window_for("s2:02:001")
        self.assertEqual(second_first["before"], [])
        self.assertEqual(self._ids(second_first["after"]), ["s2:02:002"])
        self.assertNotIn(
            "s1:01:003",
            self._ids(second_first["before"]) + self._ids(second_first["after"]),
        )

        second_last = self.ret.window_for("s2:02:002")
        self.assertEqual(self._ids(second_last["before"]), ["s2:02:001"])
        self.assertEqual(second_last["after"], [])

    def test_n_override_and_zero_window(self):
        self.assertEqual(
            self.ret.window_for("s1:01:002", 0),
            {"before": [], "after": []},
        )
        two = self.ret.window_for("s1:01:003", 2)
        self.assertEqual(self._ids(two["before"]), ["s1:01:001", "s1:01:002"])
        self.assertEqual(two["after"], [])
        middle_two = self.ret.window_for("s1:01:002", 2)
        self.assertEqual(self._ids(middle_two["before"]), ["s1:01:001"])
        self.assertEqual(self._ids(middle_two["after"]), ["s1:01:003"])

    def test_constructor_window_is_the_default(self):
        ret2 = retriever.Retriever(self.records, self.embedder, window=2)
        two = ret2.window_for("s1:01:002")
        self.assertEqual(self._ids(two["before"]), ["s1:01:001"])
        self.assertEqual(self._ids(two["after"]), ["s1:01:003"])
        zero_ret = retriever.Retriever(self.records, self.embedder, window=0)
        self.assertEqual(
            zero_ret.window_for("s1:01:002"),
            {"before": [], "after": []},
        )

    def test_window_orders_by_ordinal_even_if_records_are_unsorted(self):
        records = window_records(reverse=True)
        ret = retriever.Retriever(records, self.embedder, window=1)
        window = ret.window_for("s1:01:002")
        self.assertEqual(self._ids(window["before"]), ["s1:01:001"])
        self.assertEqual(self._ids(window["after"]), ["s1:01:003"])

    def test_window_uses_ordinal_distance_not_list_position(self):
        # Ordinals 1, 3, 4, 10 leave gaps; the window is defined by ordinal
        # distance <= n, not by taking the n neighbouring list positions.
        records = [
            make_record(
                "gap:01:010", [0.0, 1.0], text="ten",
                section_number=1, section_title="Gap", ordinal=10,
                line_start=30, line_end=30,
            ),
            make_record(
                "gap:01:001", [1.0, 0.0], text="one",
                section_number=1, section_title="Gap", ordinal=1,
                line_start=1, line_end=1,
            ),
            make_record(
                "gap:01:004", [-1.0, 0.0], text="four",
                section_number=1, section_title="Gap", ordinal=4,
                line_start=10, line_end=10,
            ),
            make_record(
                "gap:01:003", [1.0, 1.0], text="three",
                section_number=1, section_title="Gap", ordinal=3,
                line_start=5, line_end=5,
            ),
        ]
        ret = retriever.Retriever(records, self.embedder, window=1)
        one = ret.window_for("gap:01:003", 1)
        # Ordinal 1 is two ordinals before 3, so it is not in an n=1 window
        # even though it is the immediately preceding list entry.
        self.assertEqual(one["before"], [])
        self.assertEqual(self._ids(one["after"]), ["gap:01:004"])

        two = ret.window_for("gap:01:003", 2)
        self.assertEqual(self._ids(two["before"]), ["gap:01:001"])
        self.assertEqual(self._ids(two["after"]), ["gap:01:004"])

        gap_after = ret.window_for("gap:01:004", 1)
        self.assertEqual(self._ids(gap_after["before"]), ["gap:01:003"])
        self.assertEqual(gap_after["after"], [])

        isolated = ret.window_for("gap:01:010", 1)
        self.assertEqual(isolated["before"], [])
        self.assertEqual(isolated["after"], [])

    def test_unknown_id_raises(self):
        with self.assertRaises(retriever.RetrieverError):
            self.ret.window_for("does-not-exist")
        with self.assertRaises(retriever.RetrieverError):
            self.ret.window_for("does-not-exist", 0)

    def test_window_and_retrieve_never_alter_records(self):
        records = window_records()
        snapshot = copy.deepcopy(records)
        ret = retriever.Retriever(records, self.embedder, window=1)
        ret.retrieve("question", 3)
        ret.window_for("s1:01:002", 2)
        ret.window_for("s2:02:002", 0)
        self.assertEqual(records, snapshot)


class RecordedQueryTests(unittest.TestCase):
    def _items(self):
        return [
            (
                "Q1",
                "What is caf\u00e9?",
                [0.123456789123, 1.0 / 3.0, -0.5, 0.0],
            ),
            ("Q2", "  spaced question?  ", [1.0, 0.0, 0.0, 0.0]),
        ]

    def _expected_object(self, qid, question, vector):
        return {
            "id": qid,
            "question": question,
            "question_sha256": _sha256_text(question),
            "vector": [float(f"{x:.9g}") for x in vector],
        }

    def test_write_and_load_round_trip_format_and_no_temp_file(self):
        items = self._items()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "queries.jsonl"
            retriever.write_query_vectors(str(path), items)
            entries = sorted(p.name for p in Path(tmp).iterdir())
            self.assertEqual(entries, ["queries.jsonl"])
            raw = path.read_bytes()
            self.assertTrue(raw.endswith(b"\n"))
            text = raw.decode("utf-8")
            self.assertIn("caf\u00e9", text)
            lines = text.splitlines()
            self.assertEqual(len(lines), 2)
            for line, (qid, question, vector) in zip(lines, items):
                expected = self._expected_object(qid, question, vector)
                self.assertEqual(json.loads(line), expected)
                self.assertEqual(
                    line,
                    json.dumps(expected, sort_keys=True, ensure_ascii=False),
                )

            loaded = retriever.load_query_vectors(str(path))
            expected_vectors = {
                question: [float(f"{x:.9g}") for x in vector]
                for _qid, question, vector in items
            }
            self.assertEqual(loaded, expected_vectors)

            new_items = [("Q3", "New question?", [0.5, 0.5, 0.0, 0.0])]
            retriever.write_query_vectors(str(path), new_items)
            self.assertEqual(
                sorted(p.name for p in Path(tmp).iterdir()), ["queries.jsonl"]
            )
            self.assertEqual(
                retriever.load_query_vectors(str(path)),
                {"New question?": [0.5, 0.5, 0.0, 0.0]},
            )

    def test_recorded_query_embedder_returns_copies_and_raises_on_unknown(self):
        items = self._items()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "queries.jsonl"
            retriever.write_query_vectors(str(path), items)
            embedder = retriever.RecordedQueryEmbedder(str(path))
            question = "What is caf\u00e9?"
            expected = [float(f"{x:.9g}") for x in items[0][2]]
            first = embedder.embed(question)
            self.assertEqual(first, expected)
            first[0] = 999.0
            second = embedder.embed(question)
            self.assertEqual(second, expected)
            self.assertEqual(
                embedder.embed("  spaced question?  "),
                [1.0, 0.0, 0.0, 0.0],
            )
            for unknown in (
                "What is café? ",
                "What is cafe?",
                "",
                "unknown question",
            ):
                with self.subTest(unknown=unknown):
                    with self.assertRaises(retriever.RetrieverError):
                        embedder.embed(unknown)

    def _assert_load_fails(self, lines):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            with self.assertRaises(retriever.RetrieverError):
                retriever.load_query_vectors(str(path))

    def test_load_validation_failures(self):
        good = self._expected_object("Q1", "Question one?", [1.0, 0.0, 0.0, 0.0])
        good_line = json.dumps(good, sort_keys=True, ensure_ascii=False)

        self._assert_load_fails(["not json at all"])
        self._assert_load_fails([good_line, "{broken"])
        for key in ("id", "question", "question_sha256", "vector"):
            bad = dict(good)
            del bad[key]
            with self.subTest(missing_key=key):
                self._assert_load_fails(
                    [json.dumps(bad, sort_keys=True, ensure_ascii=False)]
                )
        bad_hash = dict(good)
        bad_hash["question_sha256"] = "0" * 64
        self._assert_load_fails(
            [json.dumps(bad_hash, sort_keys=True, ensure_ascii=False)]
        )
        unequal = dict(good)
        unequal["vector"] = [1.0, 0.0]
        self._assert_load_fails(
            [good_line, json.dumps(unequal, sort_keys=True, ensure_ascii=False)]
        )
        duplicate = self._expected_object(
            "Q9", "Question one?", [0.0, 1.0, 0.0, 0.0]
        )
        self._assert_load_fails(
            [
                good_line,
                json.dumps(duplicate, sort_keys=True, ensure_ascii=False),
            ]
        )
        for label, vector_text in (
            ("nan", "[NaN, 0.0, 0.0, 0.0]"),
            ("inf", "[Infinity, 0.0, 0.0, 0.0]"),
            ("neg_inf", "[-Infinity, 0.0, 0.0, 0.0]"),
            ("string_component", "[1.0, \"x\", 0.0, 0.0]"),
            ("not_list", "\"not a list\""),
        ):
            with self.subTest(label=label):
                line = (
                    '{"id": "Q1", "question": "Question one?", '
                    f'"question_sha256": "{_sha256_text("Question one?")}", '
                    f'"vector": {vector_text}}}'
                )
                self._assert_load_fails([line])


class RetrieverFromStoreTests(unittest.TestCase):
    def test_from_store_on_committed_store_is_read_only(self):
        records_path = COMMITTED_STORE_DIR / "records.jsonl"
        manifest_path = COMMITTED_STORE_DIR / "manifest.json"
        self.assertTrue(records_path.is_file())
        self.assertTrue(manifest_path.is_file())
        before = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (records_path, manifest_path)
        }
        embedder = FakeEmbedder(dim=512)
        ret = retriever.Retriever.from_store(
            str(COMMITTED_STORE_DIR), embedder
        )
        self.assertIsInstance(ret, retriever.Retriever)
        hits = ret.retrieve("probe question", 4)
        self.assertEqual(len(hits), 4)
        self.assertEqual([hit["rank"] for hit in hits], [1, 2, 3, 4])
        for hit in hits:
            for key in REQUIRED_HIT_KEYS:
                self.assertIn(key, hit)
        after = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (records_path, manifest_path)
        }
        self.assertEqual(after, before)

    def test_from_store_invalid_store_raises_retriever_error(self):
        embedder = FakeEmbedder(dim=2)
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.store"
            with self.assertRaises(retriever.RetrieverError):
                retriever.Retriever.from_store(str(missing), embedder)
            empty = Path(tmp) / "empty.store"
            empty.mkdir()
            with self.assertRaises(retriever.RetrieverError):
                retriever.Retriever.from_store(str(empty), embedder)


class RetrieverCliTests(unittest.TestCase):
    def _run(self, args, cwd=None):
        return subprocess.run(
            [sys.executable, "-B", str(RETRIEVER_PATH), *args],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=cwd,
        )

    def _call_main(self, args, embedder=None):
        out = io.StringIO()
        err = io.StringIO()
        patcher = (
            mock.patch.object(
                retriever, "LocalOnnxEmbedder", lambda _model_dir: embedder
            )
            if embedder is not None
            else contextlib.nullcontext()
        )
        with patcher, contextlib.redirect_stdout(
            out
        ), contextlib.redirect_stderr(err):
            try:
                code = retriever.main(list(args))
            except SystemExit as exc:
                code = exc.code if isinstance(exc.code, int) else 1
        return code, out.getvalue(), err.getvalue()

    def test_missing_model_dir_exits_3_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_model = str(Path(tmp) / "no-such-model-dir")
            proc = self._run(
                [
                    "--store",
                    str(COMMITTED_STORE_DIR),
                    "--model-dir",
                    missing_model,
                    "What is the question?",
                ]
            )
        self.assertEqual(
            proc.returncode,
            3,
            msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertNotIn("Traceback", proc.stdout)
        self.assertTrue(proc.stderr.strip())

    def test_invalid_store_dir_exits_1_without_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_store = str(Path(tmp) / "missing.store")
            missing_model = str(Path(tmp) / "missing-model-dir")
            proc = self._run(
                [
                    "--store",
                    missing_store,
                    "--model-dir",
                    missing_model,
                    "question",
                ]
            )
        self.assertEqual(
            proc.returncode,
            1,
            msg=f"store errors must exit 1; stdout={proc.stdout!r} "
            f"stderr={proc.stderr!r}",
        )
        self.assertNotIn("Traceback", proc.stderr)
        self.assertNotIn("Traceback", proc.stdout)

    def test_usage_error_exits_2(self):
        for args in (
            [],
            ["--store", str(COMMITTED_STORE_DIR)],
            ["--unknown-flag"],
            [
                "--store",
                str(COMMITTED_STORE_DIR),
                "--model-dir",
                "x",
                "--k",
                "not-an-int",
                "question",
            ],
        ):
            with self.subTest(args=args):
                proc = self._run(args)
                self.assertEqual(
                    proc.returncode,
                    2,
                    msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
                )
                self.assertNotIn("Traceback", proc.stderr)
                self.assertNotIn("Traceback", proc.stdout)

    def test_negative_window_exits_2_with_usage_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing_model = str(Path(tmp) / "no-such-model-dir")
            for window_args in (["--window", "-1"], ["--window=-2"]):
                with self.subTest(window_args=window_args):
                    args = [
                        "--store",
                        str(COMMITTED_STORE_DIR),
                        "--model-dir",
                        missing_model,
                        *window_args,
                        "question",
                    ]
                    proc = self._run(args)
                    self.assertEqual(
                        proc.returncode,
                        2,
                        msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
                    )
                    self.assertIn("usage:", proc.stderr.lower())
                    self.assertIn("--window", proc.stderr)
                    self.assertNotIn("Traceback", proc.stderr)
                    self.assertNotIn("Traceback", proc.stdout)
                    self.assertNotIn("store error", proc.stderr)

                    code, out, err = self._call_main(args)
                    self.assertEqual(
                        code, 2, msg=f"stdout={out!r} stderr={err!r}"
                    )
                    self.assertIn("usage:", err.lower())
                    self.assertIn("--window", err)
                    self.assertNotIn("Traceback", out + err)

    def test_window_zero_and_one_still_work(self):
        for window in (0, 1):
            with self.subTest(window=window):
                code, out, err = self._call_main(
                    [
                        "--store",
                        str(COMMITTED_STORE_DIR),
                        "--model-dir",
                        "/unused-fake-model-dir",
                        "--window",
                        str(window),
                        "probe question",
                    ],
                    embedder=FakeEmbedder(dim=512),
                )
                self.assertEqual(
                    code, 0, msg=f"stdout={out!r} stderr={err!r}"
                )
                self.assertNotIn("Traceback", out + err)
                self.assertIn("#1 score ", out)


if __name__ == "__main__":
    unittest.main()
