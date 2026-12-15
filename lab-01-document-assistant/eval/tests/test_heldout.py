"""Tests for eval/heldout.py, written from lab01-wp4b-contract.md.

Standard library only. No network. The real model is never loaded.
"""

import ast
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
for _subdir in ("eval", "retriever", "store", "embedder", "chunker"):
    _path = str(_LAB_DIR / _subdir)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import harness  # noqa: E402  (import after sys.path setup)

HELDOUT_PATH = _LAB_DIR / "eval" / "heldout.py"
RESULTS_FORMAT = "lab01-wp4b-setresults/1"


def _sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _round9(value):
    return float(f"{value:.9g}")


def require_heldout(test_case):
    if not HELDOUT_PATH.is_file():
        test_case.fail(
            f"IMPLEMENTATION MISSING: {HELDOUT_PATH} does not exist yet "
            "(w13 owns eval/heldout.py)"
        )
    try:
        import heldout
    except Exception as exc:  # noqa: BLE001 - report clearly
        test_case.fail(f"cannot import eval/heldout.py: {exc}")
    return heldout


class FakeRetriever:
    """Retriever returning pre-built responses keyed by exact question text."""

    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def retrieve(self, question, k):
        self.calls.append((question, k))
        if question not in self.responses:
            raise AssertionError(
                f"unexpected retrieval for question {question!r}"
            )
        response = self.responses[question]
        if callable(response):
            return response(question, k)
        if isinstance(response, list):
            return copy.deepcopy(response)
        return response


def make_hit(rank, hit_id, score, text_sha256, **extra):
    hit = {
        "rank": rank,
        "id": hit_id,
        "score": score,
        "text_sha256": text_sha256,
    }
    hit.update(extra)
    return hit


BASIC_TEXTS = {
    "Q1": "gold alpha",
    "Q2": "gold beta",
    "Q3": "gold gamma",
    "Q4": "gold delta",
}


def basic_case():
    hashes = {
        key: _sha256_text(text) for key, text in BASIC_TEXTS.items()
    }
    other_hashes = {
        f"other{i}": _sha256_text(f"other chunk {i}") for i in range(1, 30)
    }
    questions = [
        {
            "id": "Q1",
            "answerable": True,
            "question": "Question one?",
            "gold_passage": {
                "chapter": 1,
                "paragraph_in_chapter": 2,
                "line_start": 10,
                "line_end": 12,
                "text": BASIC_TEXTS["Q1"],
            },
        },
        {
            "id": "Q2",
            "answerable": True,
            "question": "Question two?",
            "gold_passage": {
                "chapter": 2,
                "paragraph_in_chapter": 3,
                "line_start": 20,
                "line_end": 22,
                "text": BASIC_TEXTS["Q2"],
            },
            "gold_chunk_id": "chunk:002",
        },
        {
            "id": "Q3",
            "answerable": True,
            "question": "Question three?",
            "gold_passage": {
                "chapter": 3,
                "paragraph_in_chapter": 4,
                "line_start": 30,
                "line_end": 32,
                "text": BASIC_TEXTS["Q3"],
            },
        },
        {
            "id": "Q4",
            "answerable": True,
            "question": "Question four?",
            "gold_passage": {
                "chapter": 4,
                "paragraph_in_chapter": 5,
                "line_start": 40,
                "line_end": 42,
                "text": BASIC_TEXTS["Q4"],
            },
            "gold_chunk_id": "chunk:004",
        },
    ]
    test_set = {"test_set_id": "set-basic", "questions": questions}
    corpus_hashes = list(hashes.values()) + list(other_hashes.values())

    def other(name):
        return other_hashes[name]

    responses = {
        "Question one?": [
            make_hit(1, "q1:a", 0.9, other("other1")),
            make_hit(
                2, "q1:b", 0.8, hashes["Q1"], own_score=0.85
            ),
            make_hit(3, "q1:c", 0.7, other("other2")),
            make_hit(4, "q1:d", 0.6, other("other3")),
            make_hit(5, "q1:e", 0.5, other("other4")),
        ],
        "Question two?": [
            make_hit(1, "q2:a", 0.9, other("other5")),
            make_hit(2, "q2:b", 0.8, other("other6")),
            make_hit(3, "q2:c", 0.7, other("other7")),
            make_hit(4, "q2:d", 0.6, other("other8")),
            make_hit(5, "q2:e", 0.5, hashes["Q2"]),
        ],
        "Question three?": [
            make_hit(1, "q3:a", 0.9, other("other9")),
            make_hit(2, "q3:b", 0.8, other("other10")),
            make_hit(3, "q3:c", 0.7, other("other11")),
            make_hit(4, "q3:d", 0.6, other("other12")),
            make_hit(5, "q3:e", 0.5, other("other13")),
        ],
        "Question four?": [
            make_hit(1, "q4:a", 0.95, hashes["Q4"]),
            make_hit(2, "q4:b", 0.8, other("other14")),
            make_hit(3, "q4:c", 0.7, other("other15")),
            make_hit(4, "q4:d", 0.6, other("other16")),
            make_hit(5, "q4:e", 0.5, other("other17")),
        ],
    }
    return {
        "test_set": test_set,
        "corpus_hashes": corpus_hashes,
        "responses": responses,
        "hashes": hashes,
        "other_hashes": other_hashes,
    }


class HeldoutInfoBarTests(unittest.TestCase):
    def test_results_format_constant(self):
        heldout = require_heldout(self)
        self.assertEqual(heldout.RESULTS_FORMAT, RESULTS_FORMAT)

    def test_info_bar_values(self):
        heldout = require_heldout(self)
        expected = {0: 0, 1: 1, 4: 3, 16: 12, 30: 23, 100: 75}
        for n, value in expected.items():
            with self.subTest(n=n):
                self.assertEqual(heldout.info_bar(n), value)
                self.assertEqual(heldout.info_bar(n), (3 * n + 3) // 4)
                self.assertGreaterEqual(heldout.info_bar(n), 0.75 * n)
                self.assertLess(heldout.info_bar(n) - 1, 0.75 * n)


class HeldoutEvaluateSetTests(unittest.TestCase):
    def setUp(self):
        self.heldout = require_heldout(self)

    def test_evaluate_set_basic_shape_values_and_calls(self):
        case = basic_case()
        retriever_obj = FakeRetriever(case["responses"])
        meta = {"note": "meta object", "embedder": "fake"}
        results = self.heldout.evaluate_set(
            case["test_set"],
            retriever_obj,
            case["corpus_hashes"],
            k=4,
            display_k=5,
            meta=meta,
        )
        self.assertEqual(results["format"], RESULTS_FORMAT)
        self.assertEqual(results["meta"], meta)
        self.assertEqual(results["k"], 4)
        self.assertEqual(results["display_k"], 5)
        self.assertEqual(results["test_set_id"], "set-basic")
        self.assertEqual(
            retriever_obj.calls,
            [
                ("Question one?", 5),
                ("Question two?", 5),
                ("Question three?", 5),
                ("Question four?", 5),
            ],
        )
        questions = results["questions"]
        self.assertEqual([q["id"] for q in questions], ["Q1", "Q2", "Q3", "Q4"])

        q1, q2, q3, q4 = questions
        self.assertEqual(q1["question"], "Question one?")
        self.assertEqual(
            q1["gold"],
            {
                "text_sha256": case["hashes"]["Q1"],
                "chapter": 1,
                "paragraph_in_chapter": 2,
                "line_start": 10,
                "line_end": 12,
                "chunk_id": None,
            },
        )
        self.assertEqual(q2["gold"]["chunk_id"], "chunk:002")
        self.assertEqual(q3["gold"]["chunk_id"], None)
        self.assertEqual(q4["gold"]["chunk_id"], "chunk:004")

        self.assertEqual(q1["gold_rank"], 2)
        self.assertEqual(q1["gold_rank_display"], 2)
        self.assertIs(q1["hit"], True)
        self.assertEqual(q1["rr"], 0.5)

        # Gold at rank 5 is inside display_k but outside k=4.
        self.assertIsNone(q2["gold_rank"])
        self.assertEqual(q2["gold_rank_display"], 5)
        self.assertIs(q2["hit"], False)
        self.assertEqual(q2["rr"], 0.0)

        self.assertIsNone(q3["gold_rank"])
        self.assertIsNone(q3["gold_rank_display"])
        self.assertIs(q3["hit"], False)
        self.assertEqual(q3["rr"], 0.0)

        self.assertEqual(q4["gold_rank"], 1)
        self.assertEqual(q4["gold_rank_display"], 1)
        self.assertIs(q4["hit"], True)
        self.assertEqual(q4["rr"], 1.0)

        for question in questions:
            self.assertEqual(len(question["ranking"]), 5)
            self.assertEqual(
                [entry["rank"] for entry in question["ranking"]],
                [1, 2, 3, 4, 5],
            )
            for entry in question["ranking"]:
                for key in ("rank", "id", "score", "text_sha256"):
                    self.assertIn(key, entry)
        # own_score is carried through only when the hit had one.
        self.assertEqual(q1["ranking"][1]["own_score"], 0.85)
        self.assertEqual(q1["ranking"][1]["id"], "q1:b")
        self.assertEqual(q1["ranking"][1]["score"], 0.8)
        self.assertEqual(q1["ranking"][1]["text_sha256"], case["hashes"]["Q1"])
        self.assertIsNone(q1["ranking"][0].get("own_score"))
        self.assertIsNone(q4["ranking"][0].get("own_score"))

        expected_tally = {
            "n": 4,
            "hits": 2,
            "hit_rate": _round9(2 / 4),
            "mrr": _round9((0.5 + 0.0 + 0.0 + 1.0) / 4),
            "mrr_display": _round9((0.5 + 0.2 + 0.0 + 1.0) / 4),
            "info_bar": 3,
            "info_verdict": "BELOW",
        }
        self.assertEqual(results["tally"], expected_tally)
        self.assertEqual(results["tally"]["hit_rate"], 0.5)
        self.assertEqual(results["tally"]["mrr"], 0.375)
        self.assertEqual(results["tally"]["mrr_display"], 0.425)

    def test_default_k_and_display_k(self):
        question = {
            "id": "D1",
            "answerable": True,
            "question": "Default question?",
            "gold_passage": {
                "chapter": 1,
                "paragraph_in_chapter": 1,
                "line_start": 1,
                "line_end": 2,
                "text": "default gold",
            },
        }
        gold_hash = _sha256_text("default gold")
        other_hash = _sha256_text("default other")
        test_set = {"test_set_id": "default-set", "questions": [question]}
        retriever_obj = FakeRetriever(
            {
                "Default question?": [
                    make_hit(1, "d:a", 0.9, gold_hash),
                    make_hit(2, "d:b", 0.8, other_hash),
                ]
            }
        )
        results = self.heldout.evaluate_set(
            test_set, retriever_obj, [gold_hash, other_hash]
        )
        self.assertEqual(results["k"], 4)
        self.assertEqual(results["display_k"], 20)
        self.assertEqual(results["meta"], {})
        self.assertEqual(retriever_obj.calls, [("Default question?", 20)])
        self.assertEqual(results["questions"][0]["gold_rank"], 1)
        self.assertEqual(results["tally"]["info_bar"], 1)
        self.assertEqual(results["tally"]["info_verdict"], "AT OR ABOVE")

    def test_info_verdict_boundary_at_or_above(self):
        gold_texts = {f"Q{i}": f"gold {i}" for i in range(1, 5)}
        questions = []
        for i in range(1, 5):
            questions.append(
                {
                    "id": f"Q{i}",
                    "answerable": True,
                    "question": f"Boundary question {i}?",
                    "gold_passage": {
                        "chapter": i,
                        "paragraph_in_chapter": i,
                        "line_start": i,
                        "line_end": i + 1,
                        "text": gold_texts[f"Q{i}"],
                    },
                }
            )
        corpus = [_sha256_text(t) for t in gold_texts.values()]
        other_hash = _sha256_text("boundary other")
        responses = {}
        for i in range(1, 5):
            gold_hash = _sha256_text(gold_texts[f"Q{i}"])
            if i <= 3:
                ranking = [make_hit(1, f"b{i}:a", 0.9, gold_hash)]
            else:
                ranking = [make_hit(1, f"b{i}:a", 0.9, other_hash)]
            responses[f"Boundary question {i}?"] = ranking
        results = self.heldout.evaluate_set(
            {"test_set_id": "boundary", "questions": questions},
            FakeRetriever(responses),
            corpus + [other_hash],
            display_k=4,
        )
        tally = results["tally"]
        self.assertEqual(tally["n"], 4)
        self.assertEqual(tally["hits"], 3)
        self.assertEqual(tally["info_bar"], 3)
        self.assertEqual(tally["info_verdict"], "AT OR ABOVE")
        self.assertEqual(tally["hit_rate"], 0.75)
        self.assertEqual(tally["mrr"], 0.75)
        self.assertEqual(tally["mrr_display"], 0.75)

    def test_evaluate_set_accepts_tuple_and_list_corpus_hashes(self):
        case = basic_case()
        tuple_results = self.heldout.evaluate_set(
            case["test_set"],
            FakeRetriever(case["responses"]),
            tuple(case["corpus_hashes"]),
            display_k=5,
        )
        list_results = self.heldout.evaluate_set(
            case["test_set"],
            FakeRetriever(case["responses"]),
            list(case["corpus_hashes"]),
            display_k=5,
        )
        self.assertEqual(tuple_results, list_results)

    def test_test_set_validation_errors(self):
        heldout = self.heldout
        valid_question = {
            "id": "Q1",
            "answerable": True,
            "question": "Valid?",
            "gold_passage": {
                "chapter": 1,
                "paragraph_in_chapter": 1,
                "line_start": 1,
                "line_end": 2,
                "text": "valid gold",
            },
        }
        gold_hash = _sha256_text("valid gold")
        good_retriever = FakeRetriever(
            {"Valid?": [make_hit(1, "a", 0.9, gold_hash)]}
        )
        bad_sets = [
            ("not_dict", []),
            ("questions_missing", {}),
            ("questions_not_list", {"questions": "nope"}),
            ("question_not_object", {"questions": ["nope"]}),
            (
                "unanswerable",
                {
                    "questions": [
                        {
                            "id": "Q1",
                            "answerable": False,
                            "question": "Unanswerable?",
                            "gold_passage": None,
                        }
                    ]
                },
            ),
            (
                "missing_gold_passage",
                {
                    "questions": [
                        {
                            "id": "Q1",
                            "answerable": True,
                            "question": "No gold?",
                            "gold_passage": None,
                        }
                    ]
                },
            ),
            (
                "gold_passage_not_dict",
                {
                    "questions": [
                        {
                            "id": "Q1",
                            "answerable": True,
                            "question": "Bad gold?",
                            "gold_passage": "not an object",
                        }
                    ]
                },
            ),
            (
                "gold_text_not_string",
                {
                    "questions": [
                        {
                            "id": "Q1",
                            "answerable": True,
                            "question": "Bad gold text?",
                            "gold_passage": {
                                "chapter": 1,
                                "paragraph_in_chapter": 1,
                                "line_start": 1,
                                "line_end": 2,
                                "text": 123,
                            },
                        }
                    ]
                },
            ),
        ]
        for label, test_set in bad_sets:
            with self.subTest(case=label):
                with self.assertRaises(harness.HarnessError):
                    heldout.evaluate_set(
                        test_set,
                        FakeRetriever({"Valid?": [make_hit(1, "a", 0.9, gold_hash)]}),
                        [gold_hash],
                        display_k=4,
                    )
        with self.subTest(case="gold_hash_not_in_corpus"):
            with self.assertRaises(harness.HarnessError):
                heldout.evaluate_set(
                    {"test_set_id": "x", "questions": [valid_question]},
                    good_retriever,
                    [_sha256_text("some other text")],
                    display_k=4,
                )

    def test_retriever_output_validation_errors_name_question_id(self):
        heldout = self.heldout
        gold_text = "validation gold"
        gold_hash = _sha256_text(gold_text)
        other_hash = _sha256_text("validation other")
        test_set = {
            "test_set_id": "validation",
            "questions": [
                {
                    "id": "QX",
                    "answerable": True,
                    "question": "Validation question?",
                    "gold_passage": {
                        "chapter": 1,
                        "paragraph_in_chapter": 1,
                        "line_start": 1,
                        "line_end": 2,
                        "text": gold_text,
                    },
                }
            ],
        }
        good_hit = make_hit(1, "ok:1", 0.9, gold_hash)
        bad_responses = [
            ("not_a_list", {"rank": 1}),
            (
                "too_many_entries",
                [
                    make_hit(1, "m:1", 0.9, gold_hash),
                    make_hit(2, "m:2", 0.8, other_hash),
                    make_hit(3, "m:3", 0.7, other_hash),
                ],
            ),
            (
                "duplicate_ids",
                [
                    make_hit(1, "dup", 0.9, gold_hash),
                    make_hit(2, "dup", 0.8, other_hash),
                ],
            ),
            (
                "ranks_not_in_order",
                [
                    make_hit(1, "r:1", 0.9, gold_hash),
                    make_hit(3, "r:2", 0.8, other_hash),
                ],
            ),
            (
                "ranks_start_at_two",
                [
                    make_hit(2, "r:1", 0.9, gold_hash),
                    make_hit(1, "r:2", 0.8, other_hash),
                ],
            ),
            (
                "scores_increasing",
                [
                    make_hit(1, "s:1", 0.5, gold_hash),
                    make_hit(2, "s:2", 0.6, other_hash),
                ],
            ),
            (
                "id_not_string",
                [make_hit(1, 123, 0.9, gold_hash)],
            ),
            (
                "hash_missing",
                [{"rank": 1, "id": "h:1", "score": 0.9}],
            ),
            (
                "hash_not_string",
                [make_hit(1, "h:1", 0.9, 123)],
            ),
            ("hit_not_object", ["not an object"]),
        ]
        for label, response in bad_responses:
            with self.subTest(case=label):
                retriever_obj = FakeRetriever({"Validation question?": response})
                with self.assertRaises(harness.HarnessError) as ctx:
                    heldout.evaluate_set(
                        test_set,
                        retriever_obj,
                        [gold_hash, other_hash],
                        k=2,
                        display_k=2,
                    )
                self.assertIn("QX", str(ctx.exception))
        with self.subTest(case="valid_control"):
            results = heldout.evaluate_set(
                test_set,
                FakeRetriever({"Validation question?": [good_hit]}),
                [gold_hash, other_hash],
                k=2,
                display_k=2,
            )
            self.assertEqual(results["questions"][0]["gold_rank"], 1)


class HeldoutRetallyAndCheckTests(unittest.TestCase):
    def setUp(self):
        self.heldout = require_heldout(self)
        self.case = basic_case()
        self.results = self.heldout.evaluate_set(
            self.case["test_set"],
            FakeRetriever(self.case["responses"]),
            self.case["corpus_hashes"],
            k=4,
            display_k=5,
            meta={"note": "meta"},
        )

    def assert_problem(self, results, label):
        problems = self.heldout.check_set_consistent(results)
        self.assertIsInstance(problems, list, msg=label)
        self.assertTrue(problems, msg=f"no problem reported for {label}")
        for problem in problems:
            self.assertIsInstance(problem, str)

    def test_retally_set_ignores_stale_tally(self):
        self.assertEqual(self.heldout.retally_set(self.results), self.results["tally"])
        tampered = copy.deepcopy(self.results)
        tampered["tally"] = {"hits": 999, "verdict": "BOGUS"}
        self.assertEqual(
            self.heldout.retally_set(tampered), self.results["tally"]
        )
        missing_tally = copy.deepcopy(self.results)
        del missing_tally["tally"]
        self.assertEqual(
            self.heldout.retally_set(missing_tally), self.results["tally"]
        )

    def test_check_set_consistent_valid_results_is_empty(self):
        self.assertEqual(
            self.heldout.check_set_consistent(self.results), []
        )

    def test_check_set_consistent_detects_gold_rank_and_hit(self):
        tampered = copy.deepcopy(self.results)
        tampered["questions"][0]["gold_rank"] = 1
        self.assert_problem(tampered, "tampered gold_rank")

        tampered = copy.deepcopy(self.results)
        tampered["questions"][0]["hit"] = False
        self.assert_problem(tampered, "tampered hit")

        tampered = copy.deepcopy(self.results)
        tampered["questions"][0]["gold_rank"] = None
        tampered["questions"][0]["hit"] = False
        tampered["questions"][0]["rr"] = 0.0
        self.assert_problem(tampered, "gold_rank/hit vs ranking")

    def test_check_set_consistent_detects_rr_and_tally(self):
        tampered = copy.deepcopy(self.results)
        tampered["questions"][0]["rr"] = 0.25
        self.assert_problem(tampered, "tampered rr")

        tampered = copy.deepcopy(self.results)
        tampered["tally"]["hits"] = 3
        self.assert_problem(tampered, "tampered tally hits")

        tampered = copy.deepcopy(self.results)
        tampered["tally"]["mrr"] = 0.123
        self.assert_problem(tampered, "tampered tally mrr")

        tampered = copy.deepcopy(self.results)
        tampered["tally"]["info_bar"] = 4
        self.assert_problem(tampered, "tampered tally info_bar")

    def test_check_set_consistent_detects_duplicate_question_ids(self):
        tampered = copy.deepcopy(self.results)
        tampered["questions"][1]["id"] = tampered["questions"][0]["id"]
        self.assert_problem(tampered, "duplicate question ids")

    def test_check_set_consistent_detects_k_and_display_k(self):
        tampered = copy.deepcopy(self.results)
        tampered["k"] = 1
        self.assert_problem(tampered, "k smaller than a stored gold_rank")

        tampered = copy.deepcopy(self.results)
        tampered["k"] = 0
        self.assert_problem(tampered, "k=0")

        tampered = copy.deepcopy(self.results)
        tampered["k"] = "4"
        self.assert_problem(tampered, "k not an int")

        tampered = copy.deepcopy(self.results)
        tampered["display_k"] = 3
        self.assert_problem(tampered, "display_k < k")

        tampered = copy.deepcopy(self.results)
        tampered["display_k"] = "5"
        self.assert_problem(tampered, "display_k not an int")



class HeldoutRenderAndCompareTests(unittest.TestCase):
    def setUp(self):
        self.heldout = require_heldout(self)
        self.case = basic_case()
        self.results = self.heldout.evaluate_set(
            self.case["test_set"],
            FakeRetriever(self.case["responses"]),
            self.case["corpus_hashes"],
            k=4,
            display_k=5,
        )

    def test_render_set_tally_header_lines_and_determinism(self):
        heldout = self.heldout
        text = heldout.render_set_tally(self.results, "unit set label")
        self.assertIsInstance(text, str)
        self.assertIn("unit set label", text)
        self.assertIn("set-basic", text)
        self.assertIn("0.5", text)
        self.assertIn("0.375", text)
        self.assertIn("0.425", text)
        self.assertIn("BELOW", text)
        self.assertEqual(text, heldout.render_set_tally(self.results, "unit set label"))
        other_text = heldout.render_set_tally(self.results, "another label")
        self.assertIn("another label", other_text)
        self.assertNotEqual(text, other_text)
        lines = text.splitlines()
        for qid, expected_status, expected_tokens in (
            ("Q1", "HIT", ["2"]),
            ("Q2", "MISS", ["5"]),
            ("Q3", "MISS", []),
            ("Q4", "HIT", ["1"]),
        ):
            with self.subTest(qid=qid):
                matching = [line for line in lines if qid in line]
                self.assertEqual(
                    len(matching), 1,
                    msg=f"expected exactly one line for {qid}, got {matching!r}",
                )
                line = matching[0].upper()
                self.assertIn(expected_status, line)
                if expected_status == "MISS":
                    self.assertNotIn("HIT", line)
                for token in expected_tokens:
                    self.assertIn(token, line)

    def test_render_set_tally_at_or_above_word(self):
        heldout = self.heldout
        gold_texts = [f"above gold {i}" for i in range(1, 5)]
        questions = []
        responses = {}
        for i, gold in enumerate(gold_texts, 1):
            questions.append(
                {
                    "id": f"A{i}",
                    "answerable": True,
                    "question": f"Above question {i}?",
                    "gold_passage": {
                        "chapter": 1,
                        "paragraph_in_chapter": i,
                        "line_start": i,
                        "line_end": i + 1,
                        "text": gold,
                    },
                }
            )
            responses[f"Above question {i}?"] = [
                make_hit(1, f"a{i}:x", 0.9, _sha256_text(gold))
            ]
        results = heldout.evaluate_set(
            {"test_set_id": "above-set", "questions": questions},
            FakeRetriever(responses),
            [_sha256_text(t) for t in gold_texts],
        )
        self.assertEqual(results["tally"]["info_verdict"], "AT OR ABOVE")
        text = heldout.render_set_tally(results, "above label")
        self.assertIn("AT OR ABOVE", text)
        self.assertIn("above-set", text)

    def test_compare_set_results_identical_and_tolerance(self):
        heldout = self.heldout
        fresh = copy.deepcopy(self.results)
        self.assertEqual(heldout.compare_set_results(self.results, fresh), [])

        within = copy.deepcopy(self.results)
        within["questions"][0]["ranking"][0]["score"] += 5e-5
        problems = heldout.compare_set_results(self.results, within)
        self.assertEqual(
            problems, [], msg=f"5e-5 within default 1e-4: {problems!r}"
        )

        beyond = copy.deepcopy(self.results)
        beyond["questions"][0]["ranking"][0]["score"] += 2e-4
        problems = heldout.compare_set_results(self.results, beyond)
        self.assertIsInstance(problems, list)
        self.assertTrue(problems)
        self.assertTrue(all(isinstance(p, str) for p in problems))

    def test_compare_set_results_tolerance_boundary(self):
        heldout = self.heldout
        committed = copy.deepcopy(self.results)
        fresh = copy.deepcopy(self.results)
        committed["questions"][0]["ranking"][0]["score"] = 0.5
        fresh["questions"][0]["ranking"][0]["score"] = 0.75
        self.assertEqual(
            heldout.compare_set_results(
                committed, fresh, score_tol=0.25
            ),
            [],
        )
        fresh["questions"][0]["ranking"][0]["score"] = 0.7500001
        problems = heldout.compare_set_results(
            committed, fresh, score_tol=0.25
        )
        self.assertTrue(problems)

    def test_compare_set_results_detects_each_difference(self):
        heldout = self.heldout
        tampered_cases = []

        missing = copy.deepcopy(self.results)
        missing["questions"].pop()
        tampered_cases.append(("missing question", missing))

        extra = copy.deepcopy(self.results)
        extra["questions"].append(
            copy.deepcopy(extra["questions"][0])
        )
        extra["questions"][-1]["id"] = "Q5"
        tampered_cases.append(("extra question id", extra))

        changed_id = copy.deepcopy(self.results)
        changed_id["questions"][0]["id"] = "Q1-changed"
        tampered_cases.append(("changed question id", changed_id))

        changed_rank = copy.deepcopy(self.results)
        changed_rank["questions"][0]["gold_rank"] = 1
        tampered_cases.append(("gold_rank", changed_rank))

        changed_display = copy.deepcopy(self.results)
        changed_display["questions"][1]["gold_rank_display"] = 4
        tampered_cases.append(("gold_rank_display", changed_display))

        changed_hit = copy.deepcopy(self.results)
        changed_hit["questions"][0]["hit"] = False
        tampered_cases.append(("hit", changed_hit))

        changed_ranking_id = copy.deepcopy(self.results)
        changed_ranking_id["questions"][0]["ranking"][0]["id"] = "changed:id"
        tampered_cases.append(("ranking id", changed_ranking_id))

        truncated = copy.deepcopy(self.results)
        truncated["questions"][0]["ranking"].pop(0)
        tampered_cases.append(("ranking length", truncated))

        for label, fresh in tampered_cases:
            with self.subTest(diff=label):
                problems = heldout.compare_set_results(self.results, fresh)
                self.assertIsInstance(problems, list)
                self.assertTrue(
                    problems, msg=f"compare_set_results missed {label}"
                )
                self.assertTrue(all(isinstance(p, str) for p in problems))


_DYNAMIC_IMPORT_NAMES = ("__import__", "import_module")


def find_dynamic_import_calls(source):
    tree = ast.parse(source)
    violations = []

    def import_call_name(func):
        if isinstance(func, ast.Name) and func.id in _DYNAMIC_IMPORT_NAMES:
            return func.id
        if isinstance(func, ast.Attribute) and func.attr in _DYNAMIC_IMPORT_NAMES:
            return func.attr
        return None

    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in _DYNAMIC_IMPORT_NAMES:
                    violations.append(f"line {line}: from-import {alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in _DYNAMIC_IMPORT_NAMES:
                    violations.append(f"line {line}: import {alias.name}")
        elif isinstance(node, ast.Call):
            name = import_call_name(node.func)
            if name is not None:
                violations.append(f"line {line}: call to {name}")
    return violations


class HeldoutIndependenceTests(unittest.TestCase):
    def setUp(self):
        require_heldout(self)
        self.source = HELDOUT_PATH.read_text(encoding="utf-8")

    def test_imports_only_stdlib_and_harness(self):
        tree = ast.parse(self.source)
        forbidden = {
            "retriever",
            "store",
            "embedder",
            "chunker",
            "ingest",
            "vector_check",
            "run_measurement",
            "run_window_measurement",
        }
        allowed_stdlib = set(sys.stdlib_module_names)
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(
                    node.level, 0, msg="heldout must not use relative imports"
                )
                imports.append(node.module or "")
        self.assertTrue(imports, msg="expected heldout to import stdlib/harness")
        roots = {name.split(".")[0] for name in imports}
        self.assertIn("harness", roots, msg="heldout must import harness")
        for name in imports:
            root = name.split(".")[0]
            with self.subTest(module=name):
                self.assertNotIn(root, forbidden)
                self.assertTrue(
                    root in allowed_stdlib or root == "harness",
                    msg=f"heldout imports a module outside stdlib+harness: {name}",
                )

    def test_rejects_every_dynamic_import_call_form(self):
        violations = find_dynamic_import_calls(self.source)
        self.assertEqual(violations, [], msg=f"dynamic imports found: {violations!r}")
        self.assertTrue(
            find_dynamic_import_calls('__import__("retriever")\n')
        )
        self.assertTrue(
            find_dynamic_import_calls(
                'import importlib\nimportlib.import_module("retriever")\n'
            )
        )

    def test_uses_only_allowed_harness_public_names(self):
        tree = ast.parse(self.source)
        harness_aliases = {"harness"}
        allowed = {"gold_hash", "HarnessError"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "harness":
                        harness_aliases.add(alias.asname or "harness")
            elif isinstance(node, ast.ImportFrom):
                if node.module == "harness":
                    for alias in node.names:
                        self.assertNotEqual(
                            alias.name, "*", msg="heldout must not star-import harness"
                        )
                        self.assertTrue(
                            alias.name in allowed
                            or alias.name.isupper(),
                            msg=f"heldout imports non-public harness name "
                            f"{alias.name!r}",
                        )
            elif isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name) and node.value.id in harness_aliases:
                    attr = node.attr
                    self.assertTrue(
                        attr in allowed or attr.isupper(),
                        msg=f"heldout uses non-public harness attribute "
                        f"{attr!r}",
                    )

    def test_runtime_import_audit_blocks_repo_modules(self):
        forbidden = ("retriever", "store", "embedder", "chunker")
        search_paths = [
            str(_LAB_DIR / "eval"),
            str(_LAB_DIR / "retriever"),
            str(_LAB_DIR / "store"),
            str(_LAB_DIR / "embedder"),
            str(_LAB_DIR / "chunker"),
        ]
        script = f"""
import json
import sys

for path in {search_paths!r}:
    if path not in sys.path:
        sys.path.insert(0, path)

forbidden = set({list(forbidden)!r})
attempts = []

class AuditFinder:
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in forbidden:
            attempts.append(fullname)
        return None

sys.meta_path.insert(0, AuditFinder())
before = sorted(
    name for name in sys.modules if name.split(".")[0] in forbidden
)
import heldout
after = sorted(
    name for name in sys.modules if name.split(".")[0] in forbidden
)
print(json.dumps({{
    "attempts": attempts,
    "before": before,
    "after": after,
    "format": heldout.RESULTS_FORMAT,
    "has_info_bar": callable(getattr(heldout, "info_bar", None)),
    "has_evaluate_set": callable(getattr(heldout, "evaluate_set", None)),
    "has_retally_set": callable(getattr(heldout, "retally_set", None)),
    "has_check_set_consistent": callable(
        getattr(heldout, "check_set_consistent", None)
    ),
    "has_render_set_tally": callable(getattr(heldout, "render_set_tally", None)),
    "has_compare_set_results": callable(
        getattr(heldout, "compare_set_results", None)
    ),
}}))
"""
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, "-B", "-c", script],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=tmp,
            )
        self.assertEqual(
            proc.returncode,
            0,
            msg=f"runtime import audit failed: stdout={proc.stdout!r} "
            f"stderr={proc.stderr!r}",
        )
        output = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(output["attempts"], [])
        self.assertEqual(output["before"], [])
        self.assertEqual(output["after"], [])
        self.assertEqual(output["format"], RESULTS_FORMAT)
        for key in (
            "has_info_bar",
            "has_evaluate_set",
            "has_retally_set",
            "has_check_set_consistent",
            "has_render_set_tally",
            "has_compare_set_results",
        ):
            self.assertTrue(output[key], msg=f"missing API: {key}")


if __name__ == "__main__":
    unittest.main()
