"""Tests for eval/harness.py, written from lab01-wp4-contract.md only.

Standard library only. No network. Every fake retriever is deterministic.
"""

import ast
import copy
import hashlib
import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_EVAL_DIR = _LAB_DIR / "eval"
if str(_EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(_EVAL_DIR))

import harness  # noqa: E402  (import after sys.path setup)

HARNESS_PATH = _EVAL_DIR / "harness.py"
TEST_SET_PATH = _LAB_DIR / "tests" / "test-set.json"


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_gold(text, index=1):
    return {
        "text": text,
        "chapter": 1,
        "paragraph_in_chapter": index,
        "line_start": index,
        "line_end": index,
    }


def make_test_set(n_answerable=16, n_unanswerable=4):
    questions = []
    gold_texts = {}
    for i in range(1, n_answerable + 1):
        qid = f"Q{i:02d}"
        gtext = f"Gold passage text for {qid}"
        questions.append(
            {
                "id": qid,
                "answerable": True,
                "question": f"Question {i}?",
                "gold_passage": make_gold(gtext, i),
            }
        )
        gold_texts[qid] = gtext
    for j in range(1, n_unanswerable + 1):
        qid = f"Q{n_answerable + j:02d}"
        questions.append(
            {
                "id": qid,
                "answerable": False,
                "question": f"Unanswerable {j}?",
                "gold_passage": None,
            }
        )
    return {"test_set_id": "stub-ts", "questions": questions}, gold_texts


def corpus_hashes_for(gold_texts, extra=0):
    hashes = [_sha(text) for text in gold_texts.values()]
    hashes.extend(_sha(f"extra corpus chunk {i}") for i in range(extra))
    return hashes


def make_hit(hit_id, score, text=None, line_start=1, line_end=2, include_text=True):
    if text is None:
        text = f"text for {hit_id}"
    hit = {
        "id": hit_id,
        "score": score,
        "text_sha256": _sha(text),
        "line_start": line_start,
        "line_end": line_end,
    }
    if include_text:
        hit["text"] = text
    return hit


def build_rankings(test_set, gold_texts, gold_ranks=None, total=24, include_text=True):
    """Build a valid ranking per question text.

    gold_ranks maps answerable qid -> 1-based rank at which the gold passage is
    placed (default rank 1). Positions beyond the placed gold are fillers.
    """
    gold_ranks = dict(gold_ranks or {})
    max_rank = max([r for r in gold_ranks.values() if isinstance(r, int)] or [1])
    total = max(total, max_rank)
    rankings = {}
    for question in test_set["questions"]:
        qid = question["id"]
        qtext = question["question"]
        items = []
        gold_rank = gold_ranks.get(qid, 1) if question["answerable"] else None
        for pos in range(1, total + 1):
            score = round(1.0 - (pos - 1) * 0.01, 6)
            if gold_rank is not None and pos == gold_rank:
                hit_id = f"gold-{qid}"
                text = gold_texts[qid]
            else:
                hit_id = f"filler-{qid}-{pos:03d}"
                text = f"filler text {qid} position {pos}"
            items.append(
                make_hit(
                    hit_id,
                    score,
                    text=text,
                    line_start=pos,
                    line_end=pos,
                    include_text=include_text,
                )
            )
        rankings[qtext] = items
    return rankings


class StubRetriever:
    """A valid harness-visible retriever backed by fixed per-question lists."""

    def __init__(self, rankings):
        self.rankings = rankings
        self.calls = []

    def retrieve(self, question, k):
        self.calls.append((question, k))
        items = self.rankings.get(question, [])
        sliced = items[: max(0, k)]
        results = []
        for rank, item in enumerate(sliced, 1):
            hit = dict(item)
            hit["rank"] = rank
            results.append(hit)
        return results


class WrappedRetriever:
    def __init__(self, inner, mutate):
        self.inner = inner
        self.mutate = mutate

    def retrieve(self, question, k):
        return self.mutate(question, k, self.inner.retrieve(question, k))


def evaluate_case(gold_ranks=None, meta=None, include_text=True, total=24):
    test_set, gold_texts = make_test_set()
    rankings = build_rankings(
        test_set, gold_texts, gold_ranks=gold_ranks, total=total,
        include_text=include_text,
    )
    hashes = corpus_hashes_for(gold_texts, extra=2)
    results = harness.evaluate(
        test_set, StubRetriever(rankings), hashes, meta=meta
    )
    return test_set, gold_texts, hashes, rankings, results


def question_entries(results):
    return {entry["id"]: entry for entry in results["questions"]}


class HarnessConstantsAndLoadingTests(unittest.TestCase):
    def test_contract_constants(self):
        self.assertEqual(harness.K, 4)
        self.assertEqual(harness.DISPLAY_K, 20)
        self.assertEqual(harness.BAR_HITS, 12)
        self.assertEqual(harness.BAR_OF, 16)
        self.assertEqual(harness.RESULTS_FORMAT, "lab01-wp4-results/1")
        self.assertTrue(issubclass(harness.HarnessError, Exception))

    def test_load_test_set_from_repo(self):
        test_set = harness.load_test_set(str(TEST_SET_PATH))
        self.assertEqual(test_set["test_set_id"], "lab01-ts-2")
        self.assertEqual(len(test_set["questions"]), 20)
        answerable = [q for q in test_set["questions"] if q["answerable"]]
        self.assertEqual(len(answerable), 16)

    def test_gold_hash_is_sha256_of_utf8_bytes(self):
        passage = {"text": "caf\u00e9 \u2014 na\u00efve"}
        expected = hashlib.sha256(
            "caf\u00e9 \u2014 na\u00efve".encode("utf-8")
        ).hexdigest()
        self.assertEqual(harness.gold_hash(passage), expected)

    def test_dump_and_load_results_round_trip(self):
        value = {"b": 1, "a": "caf\u00e9", "nested": {"z": 2, "a": [1, 2]}}
        text = harness.dump_results(value)
        self.assertEqual(
            text,
            json.dumps(
                value, indent=1, sort_keys=True, ensure_ascii=False
            )
            + "\n",
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.json"
            path.write_text(text, encoding="utf-8")
            self.assertEqual(harness.load_results(str(path)), value)


class HarnessEvaluateTests(unittest.TestCase):
    def test_result_envelope_and_meta(self):
        meta = {"test_set_sha256": "abc", "k": 4}
        test_set, gold_texts, hashes, rankings, results = evaluate_case(meta=meta)
        self.assertEqual(results["format"], harness.RESULTS_FORMAT)
        self.assertEqual(results["meta"], meta)
        self.assertEqual(results["test_set_id"], "stub-ts")
        self.assertEqual(results["k"], 4)
        self.assertEqual(results["display_k"], 20)
        self.assertEqual(results["bar"], {"hits": 12, "of": 16})
        self.assertEqual(
            [q["id"] for q in results["questions"]],
            [q["id"] for q in test_set["questions"]],
        )
        self.assertEqual(harness.check_consistent(results), [])

    def test_default_meta_is_empty_dict(self):
        _, _, _, _, results = evaluate_case()
        self.assertEqual(results["meta"], {})

    def test_hit_is_defined_on_first_k_only(self):
        gold_ranks = {"Q01": 4, "Q02": 5}
        _, _, _, _, results = evaluate_case(gold_ranks=gold_ranks)
        entries = question_entries(results)
        q1 = entries["Q01"]
        self.assertTrue(q1["hit"])
        self.assertEqual(q1["gold_rank"], 4)
        self.assertEqual(q1["gold_rank_display"], 4)
        self.assertAlmostEqual(q1["rr"], 0.25)
        q2 = entries["Q02"]
        self.assertFalse(q2["hit"])
        self.assertIsNone(q2["gold_rank"])
        self.assertEqual(q2["gold_rank_display"], 5)
        self.assertEqual(q2["rr"], 0.0)
        # default other questions are gold at rank 1
        self.assertTrue(entries["Q03"]["hit"])
        self.assertEqual(entries["Q03"]["gold_rank"], 1)

    def test_matching_is_by_text_hash_not_chunk_id(self):
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts)
        # Rename the gold hit's chunk id from the id the builder used; the
        # text and text_sha256 are unchanged. Renaming must not turn a hit
        # into a miss, and a gold-looking id with another text must not hit.
        rankings["Question 1?"][0]["id"] = "renamed:99:999"
        rankings["Question 2?"][0]["id"] = "gold-Q02"
        rankings["Question 2?"][0]["text"] = "not the gold text"
        rankings["Question 2?"][0]["text_sha256"] = _sha("not the gold text")
        hashes = corpus_hashes_for(gold_texts)
        results = harness.evaluate(test_set, StubRetriever(rankings), hashes)
        entries = question_entries(results)
        self.assertTrue(entries["Q01"]["hit"])
        self.assertEqual(entries["Q01"]["gold_rank"], 1)
        self.assertFalse(entries["Q02"]["hit"])
        self.assertIsNone(entries["Q02"]["gold_rank"])

    def test_gold_hash_zero_or_two_times_in_corpus_raises(self):
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts)
        base_hashes = corpus_hashes_for(gold_texts)
        gold_hash = _sha(gold_texts["Q01"])

        missing_one = [h for h in base_hashes if h != gold_hash]
        with self.assertRaises(harness.HarnessError) as ctx:
            harness.evaluate(test_set, StubRetriever(rankings), missing_one)
        message = str(ctx.exception)
        self.assertIn("Q01", message)
        self.assertIn("0", message)

        duplicated = list(base_hashes) + [gold_hash]
        with self.assertRaises(harness.HarnessError) as ctx:
            harness.evaluate(test_set, StubRetriever(rankings), duplicated)
        message = str(ctx.exception)
        self.assertIn("Q01", message)
        self.assertIn("2", message)

    def test_unanswerable_questions_are_not_scored(self):
        _, _, _, _, results = evaluate_case(gold_ranks={"Q01": 5})
        entries = question_entries(results)
        for qid in ("Q17", "Q18", "Q19", "Q20"):
            entry = entries[qid]
            self.assertFalse(entry["answerable"])
            self.assertIsNone(entry["gold"])
            self.assertIsNone(entry["hit"])
            self.assertIsNone(entry["gold_rank"])
            self.assertIsNone(entry["gold_rank_display"])
            self.assertEqual(entry["rr"], 0.0)
            self.assertEqual(len(entry["ranking"]), 20)
            self.assertEqual(
                [item["rank"] for item in entry["ranking"]],
                list(range(1, 21)),
            )
        self.assertEqual(
            results["tally"]["answerable"], 16
        )
        self.assertEqual(results["tally"]["hits"], 15)
        self.assertEqual(
            set(results["tally"]["per_question"]),
            {f"Q{i:02d}" for i in range(1, 17)},
        )

    def test_unanswerable_question_with_non_null_gold_passage_raises(self):
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts)
        hashes = corpus_hashes_for(gold_texts)
        target = next(
            question
            for question in test_set["questions"]
            if not question["answerable"]
        )
        target["gold_passage"] = make_gold(
            gold_texts["Q01"], 1
        )
        with self.assertRaises(harness.HarnessError) as ctx:
            harness.evaluate(test_set, StubRetriever(rankings), hashes)
        self.assertIn(target["id"], str(ctx.exception))

    def test_mrr_formula_on_hand_computed_case(self):
        ranks = {f"Q{i:02d}": i for i in range(1, 17)}
        _, _, _, _, results = evaluate_case(gold_ranks=ranks)
        entries = question_entries(results)
        expected_hits = 4
        expected_rr_sum = 1.0 + 1.0 / 2 + 1.0 / 3 + 1.0 / 4
        expected_mrr = float(f"{expected_rr_sum / 16:.9g}")
        expected_info_sum = sum(1.0 / i for i in range(1, 17))
        expected_info = float(f"{expected_info_sum / 16:.9g}")
        tally = results["tally"]
        self.assertEqual(tally["hits"], expected_hits)
        self.assertEqual(tally["hit_rate_at_k"], float(f"{4 / 16:.9g}"))
        self.assertEqual(tally["mrr_at_k"], expected_mrr)
        self.assertEqual(
            tally["mrr_within_display_k_informational"], expected_info
        )
        for i in range(1, 17):
            qid = f"Q{i:02d}"
            entry = entries[qid]
            if i <= 4:
                self.assertTrue(entry["hit"])
                self.assertEqual(entry["gold_rank"], i)
                self.assertEqual(entry["gold_rank_display"], i)
                self.assertAlmostEqual(entry["rr"], 1.0 / i)
            else:
                self.assertFalse(entry["hit"])
                self.assertIsNone(entry["gold_rank"])
                self.assertEqual(entry["gold_rank_display"], i)
                self.assertEqual(entry["rr"], 0.0)

    def test_mrr_rounding_uses_9_significant_digits_not_decimal_places(self):
        # Only Q01 has the gold chunk in top-k, at rank 3. The mean RR is
        # (1/3)/16 = 0.020833333333..., below 0.1: float(f"{x:.9g}") is
        # 0.0208333333 while round(x, 9) would be 0.020833333.
        gold_ranks = {"Q01": 3}
        gold_ranks.update({f"Q{i:02d}": 5 for i in range(2, 17)})
        _, _, _, _, results = evaluate_case(gold_ranks=gold_ranks)
        raw = (1.0 / 3.0) / 16.0
        expected = float(f"{raw:.9g}")
        self.assertLess(raw, 0.1)
        self.assertNotEqual(expected, round(raw, 9))
        tally = results["tally"]
        self.assertEqual(tally["hits"], 1)
        self.assertEqual(tally["mrr_at_k"], expected)
        self.assertEqual(tally["mrr_at_k"], 0.0208333333)
        informational_raw = ((1.0 / 3.0) + 15.0 * (1.0 / 5.0)) / 16.0
        self.assertEqual(
            tally["mrr_within_display_k_informational"],
            float(f"{informational_raw:.9g}"),
        )
        self.assertEqual(harness.check_consistent(results), [])
        self.assertEqual(harness.retally(results)["tally"], tally)

    def test_bar_boundary_11_fails_and_12_passes(self):
        for hits in (11, 12):
            with self.subTest(hits=hits):
                gold_ranks = {}
                for i in range(1, 17):
                    gold_ranks[f"Q{i:02d}"] = 1 if i <= hits else 5
                _, _, _, _, results = evaluate_case(gold_ranks=gold_ranks)
                tally = results["tally"]
                self.assertEqual(tally["hits"], hits)
                self.assertEqual(tally["bar_hits"], 12)
                self.assertEqual(tally["bar_of"], 16)
                expected = "PASS" if hits >= 12 else "FAIL"
                self.assertEqual(tally["verdict"], expected)
                self.assertEqual(
                    sum(1 for v in tally["per_question"].values() if v), hits
                )
                self.assertIn(
                    f"VERDICT: {expected}", harness.render_tally(results)
                )

    def test_answerable_count_not_16_raises(self):
        for n_answerable in (15, 17):
            with self.subTest(n_answerable=n_answerable):
                test_set, gold_texts = make_test_set(
                    n_answerable=n_answerable, n_unanswerable=4
                )
                rankings = build_rankings(test_set, gold_texts)
                hashes = corpus_hashes_for(gold_texts)
                with self.assertRaises(harness.HarnessError) as ctx:
                    harness.evaluate(
                        test_set, StubRetriever(rankings), hashes
                    )
                message = str(ctx.exception)
                self.assertIn("16", message)
                self.assertIn("answerable", message.lower())

    def test_hits_without_text_field_are_accepted(self):
        _, _, _, _, results = evaluate_case(include_text=False)
        self.assertEqual(results["tally"]["hits"], 16)
        self.assertEqual(harness.check_consistent(results), [])


class InvalidRetrieverTests(unittest.TestCase):
    def _assert_invalid(self, mutate, label):
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts)
        hashes = corpus_hashes_for(gold_texts)
        retriever = WrappedRetriever(StubRetriever(rankings), mutate)
        with self.subTest(label=label):
            with self.assertRaises(harness.HarnessError):
                harness.evaluate(test_set, retriever, hashes)

    def test_too_many_hits_raises(self):
        def mutate(_question, k, results):
            if k == 4:
                extra = dict(results[0])
                extra["id"] = "extra-hit"
                extra["text"] = "extra text"
                extra["text_sha256"] = _sha("extra text")
                extra["rank"] = 5
                extra["score"] = results[-1]["score"] - 0.01
                return list(results) + [extra]
            return results

        self._assert_invalid(mutate, "too_many_for_k")

        def mutate_display(_question, _k, results):
            extra = dict(results[0])
            extra["id"] = "extra-hit-display"
            extra["text"] = "extra display text"
            extra["text_sha256"] = _sha("extra display text")
            extra["rank"] = len(results) + 1
            extra["score"] = results[-1]["score"] - 0.01
            return list(results) + [extra]

        self._assert_invalid(mutate_display, "too_many_for_display")

    def test_bad_ranks_raise(self):
        def bad_first_rank(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["rank"] = 0
            return out

        def repeated_rank(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[1]["rank"] = 1
            return out

        def gap_rank(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[-1]["rank"] = 99
            return out

        for mutate, label in (
            (bad_first_rank, "rank_zero"),
            (repeated_rank, "rank_repeated"),
            (gap_rank, "rank_gap"),
        ):
            self._assert_invalid(mutate, label)

    def test_duplicate_ids_in_ranking_raise(self):
        def mutate(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[1]["id"] = out[0]["id"]
            return out

        self._assert_invalid(mutate, "duplicate_ids")

    def test_duplicate_text_hashes_in_ranking_raise(self):
        def mutate(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[1]["text"] = out[0]["text"]
            out[1]["text_sha256"] = out[0]["text_sha256"]
            return out

        self._assert_invalid(mutate, "duplicate_text_sha256")

    def test_score_order_and_nonfinite_scores_raise(self):
        def out_of_order(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["score"] = 0.25
            out[1]["score"] = 0.75
            return out

        def nan_score(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["score"] = float("nan")
            return out

        def inf_score(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["score"] = float("inf")
            return out

        for mutate, label in (
            (out_of_order, "ascending_scores"),
            (nan_score, "nan_score"),
            (inf_score, "inf_score"),
        ):
            self._assert_invalid(mutate, label)

    def test_text_hash_mismatch_raises(self):
        def mutate(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["text"] = "a text that does not match the stored hash"
            return out

        self._assert_invalid(mutate, "text_hash_mismatch")

    def test_k_and_display_k_mismatch_raises(self):
        def changed_id(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["id"] = "a-different-id"
            return out

        def changed_score(_question, k, results):
            if k != 4:
                return results
            out = [dict(hit) for hit in results]
            out[0]["score"] = out[0]["score"] - 0.005
            return out

        self._assert_invalid(changed_id, "changed_id")
        self._assert_invalid(changed_score, "changed_score")

    def test_non_list_or_non_dict_results_raise(self):
        def returns_none(_question, _k, _results):
            return None

        self._assert_invalid(returns_none, "none_result")
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts)
        hashes = corpus_hashes_for(gold_texts)

        def bad_items(_question, k, results):
            if k != 4:
                return results
            return ["not a dict"] + list(results[1:])

        with self.assertRaises(harness.HarnessError):
            harness.evaluate(
                test_set,
                WrappedRetriever(StubRetriever(rankings), bad_items),
                hashes,
            )


class RetallyAndConsistencyTests(unittest.TestCase):
    def _fresh_case(self):
        _, _, _, _, results = evaluate_case(
            gold_ranks={"Q01": 4, "Q02": 5, "Q03": 2}
        )
        return results

    def test_retally_and_check_consistent_clean_results(self):
        results = self._fresh_case()
        self.assertEqual(harness.check_consistent(results), [])
        recomputed = harness.retally(results)
        self.assertEqual(harness.check_consistent(recomputed), [])
        self.assertEqual(recomputed["tally"], results["tally"])

    def test_tampered_hit_flag_is_reported_and_fixed_by_retally(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        q1 = tampered["questions"][0]
        q1["hit"] = not q1["hit"]
        problems = harness.check_consistent(tampered)
        self.assertTrue(problems)
        self.assertTrue(
            any(isinstance(p, str) and p for p in problems),
            msg=f"problems must be strings: {problems!r}",
        )
        recomputed = harness.retally(tampered)
        self.assertEqual(
            recomputed["questions"][0]["hit"],
            results["questions"][0]["hit"],
        )
        self.assertEqual(recomputed["tally"], results["tally"])
        self.assertEqual(harness.check_consistent(recomputed), [])

    def test_tampered_rank_is_reported(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        tampered["questions"][0]["ranking"][0]["rank"] = 7
        self.assertTrue(harness.check_consistent(tampered))

    def test_swapped_ranking_entries_are_reported_against_stored_fields(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        entry = next(
            q for q in tampered["questions"] if q.get("gold_rank") == 1
        )
        ranking = entry["ranking"]
        ranking[0], ranking[1] = ranking[1], ranking[0]
        ranking[0]["rank"] = 1
        ranking[1]["rank"] = 2
        self.assertTrue(harness.check_consistent(tampered))
        recomputed = harness.retally(tampered)
        self.assertEqual(harness.check_consistent(recomputed), [])

    def test_tampered_rr_is_reported(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        tampered["questions"][0]["rr"] = 0.123
        self.assertTrue(harness.check_consistent(tampered))

    def test_tampered_tally_is_reported(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        tampered["tally"]["hits"] = 16
        tampered["tally"]["verdict"] = "PASS"
        self.assertTrue(harness.check_consistent(tampered))
        recomputed = harness.retally(tampered)
        self.assertEqual(recomputed["tally"], results["tally"])
        self.assertEqual(harness.check_consistent(recomputed), [])

    def test_tampered_format_is_reported(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        tampered["format"] = "lab01-wp4-results/2"
        self.assertTrue(harness.check_consistent(tampered))

    def test_duplicate_ids_in_stored_ranking_are_reported(self):
        results = self._fresh_case()
        tampered = copy.deepcopy(results)
        ranking = tampered["questions"][0]["ranking"]
        ranking[1]["id"] = ranking[0]["id"]
        self.assertTrue(harness.check_consistent(tampered))

    def test_retally_works_on_results_loaded_from_json(self):
        results = self._fresh_case()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.json"
            path.write_text(harness.dump_results(results), encoding="utf-8")
            loaded = harness.load_results(str(path))
        tampered = copy.deepcopy(loaded)
        tampered["questions"][0]["hit"] = not tampered["questions"][0]["hit"]
        recomputed = harness.retally(tampered)
        self.assertEqual(recomputed["tally"], results["tally"])
        self.assertEqual(harness.check_consistent(recomputed), [])


class CompareResultsTests(unittest.TestCase):
    def _pair(self):
        _, _, _, _, committed = evaluate_case(gold_ranks={"Q02": 5})
        fresh = copy.deepcopy(committed)
        return committed, fresh

    def test_identical_results_have_no_differences(self):
        committed, fresh = self._pair()
        self.assertEqual(harness.compare_results(committed, fresh), [])

    def test_changed_top_k_id_order_is_reported(self):
        committed, fresh = self._pair()
        fresh["questions"][0]["ranking"][0]["id"] = "changed-id"
        differences = harness.compare_results(committed, fresh)
        self.assertTrue(differences)

    def test_score_change_above_and_below_tolerance(self):
        committed, fresh = self._pair()
        original = fresh["questions"][0]["ranking"][0]["score"]
        fresh["questions"][0]["ranking"][0]["score"] = original + 5e-5
        self.assertEqual(harness.compare_results(committed, fresh), [])

        fresh["questions"][0]["ranking"][0]["score"] = original + 5e-4
        self.assertTrue(harness.compare_results(committed, fresh))

        fresh["questions"][0]["ranking"][0]["score"] = original + 5e-4
        self.assertEqual(
            harness.compare_results(committed, fresh, score_tol=1e-3), []
        )

    def test_score_difference_at_exactly_score_tol_is_not_a_difference(self):
        committed, fresh = self._pair()
        score_tol = 1e-4
        committed["questions"][0]["ranking"][0]["score"] = 0.0
        fresh["questions"][0]["ranking"][0]["score"] = score_tol
        difference = abs(
            fresh["questions"][0]["ranking"][0]["score"]
            - committed["questions"][0]["ranking"][0]["score"]
        )
        self.assertEqual(difference, score_tol)
        self.assertEqual(
            harness.compare_results(
                committed, fresh, score_tol=score_tol
            ),
            [],
        )
        self.assertEqual(harness.compare_results(committed, fresh), [])
        fresh["questions"][0]["ranking"][0]["score"] = math.nextafter(
            score_tol, math.inf
        )
        self.assertTrue(
            harness.compare_results(committed, fresh, score_tol=score_tol)
        )

    def test_score_change_beyond_first_k_is_not_compared(self):
        committed, fresh = self._pair()
        fresh["questions"][0]["ranking"][4]["score"] += 0.5
        self.assertEqual(harness.compare_results(committed, fresh), [])

    def test_different_hit_is_reported(self):
        committed, fresh = self._pair()
        fresh["questions"][0]["hit"] = False
        self.assertTrue(harness.compare_results(committed, fresh))

    def test_different_verdict_is_reported(self):
        committed, fresh = self._pair()
        fresh["tally"]["verdict"] = "FAIL"
        fresh["tally"]["hits"] = 0
        self.assertTrue(harness.compare_results(committed, fresh))

    def test_different_question_order_or_ids_is_reported(self):
        committed, fresh = self._pair()
        fresh["questions"][0], fresh["questions"][1] = (
            fresh["questions"][1],
            fresh["questions"][0],
        )
        self.assertTrue(harness.compare_results(committed, fresh))

        committed, fresh = self._pair()
        fresh["questions"][0]["id"] = "Q99"
        self.assertTrue(harness.compare_results(committed, fresh))

    def test_differing_meta_keys_are_reported(self):
        committed, fresh = self._pair()
        keys = (
            "test_set_sha256",
            "store_records_sha256",
            "embedder_weights_sha256",
        )
        committed["meta"] = {key: "same" for key in keys}
        fresh["meta"] = {key: "same" for key in keys}
        self.assertEqual(harness.compare_results(committed, fresh), [])
        for key in keys:
            with self.subTest(key=key):
                committed["meta"] = {k: "same" for k in keys}
                fresh["meta"] = {k: "same" for k in keys}
                fresh["meta"][key] = "different"
                self.assertTrue(harness.compare_results(committed, fresh))

    def test_meta_key_present_in_only_one_is_ignored(self):
        committed, fresh = self._pair()
        committed["meta"] = {"test_set_sha256": "same"}
        fresh["meta"] = {"test_set_sha256": "same", "store_records_sha256": "x"}
        self.assertEqual(harness.compare_results(committed, fresh), [])


class ShuffledRankingTests(unittest.TestCase):
    def test_shuffled_ranking_list_is_valid_and_deterministic(self):
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts, total=120)
        inner = StubRetriever(rankings)
        question = test_set["questions"][0]["question"]
        shuffled = harness.ShuffledRanking(inner, seed=20261215)

        full = shuffled.retrieve(question, 1000)
        self.assertEqual(len(full), 120)
        self.assertEqual([hit["rank"] for hit in full], list(range(1, 121)))
        scores = [hit["score"] for hit in full]
        self.assertEqual(scores, sorted(scores, reverse=True))
        inner_full = inner.retrieve(question, 1000)
        self.assertEqual(
            sorted(hit["id"] for hit in full),
            sorted(hit["id"] for hit in inner_full),
        )
        self.assertEqual(
            sorted((hit["score"] for hit in full), reverse=True),
            sorted((hit["score"] for hit in inner_full), reverse=True),
        )
        again = shuffled.retrieve(question, 1000)
        self.assertEqual(
            [hit["id"] for hit in full], [hit["id"] for hit in again]
        )
        first_four = shuffled.retrieve(question, 4)
        self.assertEqual(len(first_four), 4)
        self.assertEqual(first_four, full[:4])

    def test_shuffled_ranking_makes_harness_fail(self):
        test_set, gold_texts = make_test_set()
        rankings = build_rankings(test_set, gold_texts, total=120)
        hashes = corpus_hashes_for(gold_texts)
        broken = harness.ShuffledRanking(
            StubRetriever(rankings), seed=20261215
        )
        results = harness.evaluate(test_set, broken, hashes)
        self.assertLess(results["tally"]["hits"], 12)
        self.assertEqual(results["tally"]["verdict"], "FAIL")
        self.assertIn("VERDICT: FAIL", harness.render_tally(results))


class RenderTallyTests(unittest.TestCase):
    def test_render_tally_text_for_pass_and_fail(self):
        for hits in (12, 11):
            with self.subTest(hits=hits):
                gold_ranks = {
                    f"Q{i:02d}": (1 if i <= hits else 5)
                    for i in range(1, 17)
                }
                _, _, _, _, results = evaluate_case(gold_ranks=gold_ranks)
                text = harness.render_tally(results)
                self.assertTrue(text.endswith("\n"))
                lines = text.splitlines()
                self.assertTrue(lines[0].strip())
                self.assertIn(results["test_set_id"], text)
                self.assertIn("gold chunk matched by text sha256", text)
                self.assertIn("HIT = gold chunk in top-k", text)
                self.assertIn("MRR@k", text)
                self.assertIn("wp4-measurement-protocol.md", text)
                self.assertIn(f"hits: {hits}/16", text)
                self.assertRegex(text, r"hit_rate@4:\s*" + (
                    "0.75" if hits == 12 else "0.6875"
                ))
                expected_mrr = float(f"{hits / 16:.9g}")
                self.assertIn(str(expected_mrr), text)
                self.assertIn("bar: at least 12 of 16", text)
                verdict = "PASS" if hits >= 12 else "FAIL"
                self.assertIn(f"VERDICT: {verdict}", text)
                self.assertIn("informational", text.lower())
                for i in range(1, 17):
                    qid = f"Q{i:02d}"
                    qlines = [line for line in lines if qid in line]
                    self.assertTrue(qlines, msg=f"no line for {qid}")
                    status = "HIT" if i <= hits else "MISS"
                    status_lines = [line for line in qlines if status in line]
                    self.assertTrue(
                        status_lines,
                        msg=f"no {status} line for {qid}: {qlines!r}",
                    )
                    line = status_lines[0]
                    if i <= hits:
                        self.assertIn("1", line)
                    else:
                        self.assertIn("-", line)
                        self.assertIn("5", line)
                for qid in ("Q17", "Q18", "Q19", "Q20"):
                    self.assertTrue(
                        any(
                            qid in line and "not scored" in line
                            for line in lines
                        ),
                        msg=f"{qid} is not listed as not scored",
                    )
                self.assertEqual(text, harness.render_tally(results))


class HarnessCliTests(unittest.TestCase):
    def _run(self, args, cwd=None):
        return subprocess.run(
            [sys.executable, "-B", str(HARNESS_PATH), *args],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=cwd,
        )

    def test_retally_exit_0_consistent_whatever_verdict(self):
        for hits in (16, 11):
            with self.subTest(hits=hits):
                gold_ranks = {
                    f"Q{i:02d}": (1 if i <= hits else 5)
                    for i in range(1, 17)
                }
                _, _, _, _, results = evaluate_case(gold_ranks=gold_ranks)
                with tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "results.json"
                    path.write_text(
                        harness.dump_results(results), encoding="utf-8"
                    )
                    proc = self._run(["retally", str(path)])
                self.assertEqual(
                    proc.returncode,
                    0,
                    msg=f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
                )
                self.assertEqual(proc.stdout, harness.render_tally(results))

    def test_retally_exit_3_inconsistent_prints_problems_first(self):
        _, _, _, _, results = evaluate_case(gold_ranks={"Q02": 5})
        tampered = copy.deepcopy(results)
        tampered["format"] = "wrong-format"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.json"
            path.write_text(
                harness.dump_results(tampered), encoding="utf-8"
            )
            proc = self._run(["retally", str(path)])
        self.assertEqual(proc.returncode, 3, msg=proc.stdout + proc.stderr)
        combined = proc.stdout + proc.stderr
        self.assertIn("VERDICT", combined)
        self.assertTrue(
            "format" in combined.lower() or "problem" in combined.lower()
        )

    def test_retally_exit_2_for_missing_file_or_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "does-not-exist.json")
            proc = self._run(["retally", missing])
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)
        proc = self._run([])
        self.assertEqual(proc.returncode, 2)
        proc = self._run(["unknown-command"])
        self.assertEqual(proc.returncode, 2)


_DYNAMIC_IMPORT_NAMES = ("__import__", "import_module")


def find_dynamic_import_calls(source):
    """Return every dynamic-import call/import form found in source text.

    Any call to ``__import__`` or ``import_module`` is rejected regardless of
    its argument form (positional, keyword ``name=``, non-constant), and
    whether it is reached as a bare Name, an Attribute, via
    ``from importlib import import_module`` or via
    ``getattr(module, "import_module")``.
    """
    tree = ast.parse(source)
    violations = []

    def import_call_name(func):
        if isinstance(func, ast.Name) and func.id in _DYNAMIC_IMPORT_NAMES:
            return func.id
        if (
            isinstance(func, ast.Attribute)
            and func.attr in _DYNAMIC_IMPORT_NAMES
        ):
            return func.attr
        return None

    def getattr_call_name(call):
        func = call.func
        is_getattr = (
            isinstance(func, ast.Name) and func.id == "getattr"
        ) or (
            isinstance(func, ast.Attribute) and func.attr == "getattr"
        )
        if not is_getattr:
            return None
        arguments = list(call.args[1:]) + [
            keyword.value for keyword in call.keywords
        ]
        for argument in arguments:
            for node in ast.walk(argument):
                if (
                    isinstance(node, ast.Constant)
                    and isinstance(node.value, str)
                    and node.value in _DYNAMIC_IMPORT_NAMES
                ):
                    return node.value
        return None

    for node in ast.walk(tree):
        line = getattr(node, "lineno", "?")
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in _DYNAMIC_IMPORT_NAMES:
                    violations.append(
                        f"line {line}: imports {alias.name!r} from "
                        f"{node.module!r}"
                    )
        elif isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in _DYNAMIC_IMPORT_NAMES:
                    violations.append(
                        f"line {line}: imports {alias.name!r}"
                    )
        elif isinstance(node, ast.Call):
            name = import_call_name(node.func)
            if name is not None:
                violations.append(
                    f"line {line}: call to {name} via {ast.dump(node.func)}"
                )
                continue
            getattr_name = getattr_call_name(node)
            if getattr_name is not None:
                violations.append(
                    f"line {line}: getattr reaching {getattr_name!r} "
                    f"via {ast.dump(node)}"
                )
    return violations


class HarnessIndependenceTests(unittest.TestCase):
    def test_harness_imports_only_stdlib_and_no_repo_modules(self):
        source = HARNESS_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source)
        forbidden = {
            "retriever",
            "store",
            "embedder",
            "chunker",
            "ingest",
            "vector_check",
            "run_measurement",
        }
        allowed_stdlib = set(sys.stdlib_module_names)
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(
                    node.level,
                    0,
                    msg="harness must not use relative imports",
                )
                imports.append(node.module or "")
        self.assertTrue(imports, msg="expected the harness to import stdlib")
        for name in imports:
            root = name.split(".")[0]
            with self.subTest(module=name):
                self.assertNotIn(root, forbidden)
                self.assertIn(
                    root,
                    allowed_stdlib,
                    msg=f"harness imports a module outside the standard library: {name}",
                )
                self.assertNotIn(
                    root,
                    {"lab-01-document-assistant"},
                )

    def test_harness_rejects_every_dynamic_import_call_form(self):
        source = HARNESS_PATH.read_text(encoding="utf-8")
        violations = find_dynamic_import_calls(source)
        self.assertEqual(
            violations,
            [],
            msg="harness must not call __import__ or import_module in any "
            f"form; found: {violations!r}",
        )

    def test_dynamic_import_audit_detects_each_import_form(self):
        forms = [
            ("non_constant_name", 'module = "retriever"\n__import__(module)\n'),
            ("keyword_name", '__import__(name="retriever")\n'),
            (
                "attribute_non_constant",
                'import importlib\nimportlib.import_module(module)\n',
            ),
            (
                "attribute_keyword_name",
                'import importlib\nimportlib.import_module(name="retriever")\n',
            ),
            (
                "from_importlib_import_module",
                "from importlib import import_module\n"
                'import_module("retriever")\n',
            ),
            (
                "getattr_import_module",
                'import importlib\ngetattr(importlib, "import_module")("retriever")\n',
            ),
            (
                "builtins_dunder_import",
                'import builtins\nbuiltins.__import__("retriever")\n',
            ),
        ]
        for label, snippet in forms:
            with self.subTest(form=label):
                self.assertTrue(
                    find_dynamic_import_calls(snippet),
                    msg=f"audit missed dynamic import form {label}: {snippet!r}",
                )

    def test_harness_runtime_import_audit_blocks_repo_modules(self):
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
import harness
after = sorted(
    name for name in sys.modules if name.split(".")[0] in forbidden
)
print(json.dumps({{"attempts": attempts, "before": before, "after": after}}))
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
            msg=f"runtime import audit subprocess failed: "
            f"stdout={proc.stdout!r} stderr={proc.stderr!r}",
        )
        output = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(
            output["attempts"],
            [],
            msg="harness attempted to import a forbidden repo module "
            "(including via importlib): "
            f"{output['attempts']!r}",
        )
        self.assertEqual(
            output["before"],
            [],
            msg="forbidden module already loaded before importing harness: "
            f"{output['before']!r}",
        )
        self.assertEqual(
            output["after"],
            [],
            msg="forbidden repo module appears in sys.modules after importing "
            f"harness: {output['after']!r}",
        )


if __name__ == "__main__":
    unittest.main()
