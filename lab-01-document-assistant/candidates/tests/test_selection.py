"""Tests for candidates/selection.py (WP-4c pre-registration section 4).

Standard library only. No model, no network, no candidate modules.
"""

import sys
import unittest
from fractions import Fraction
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_CANDIDATES_DIR = _LAB_DIR / "candidates"
if str(_CANDIDATES_DIR) not in sys.path:
    sys.path.insert(0, str(_CANDIDATES_DIR))

import selection  # noqa: E402


def entry(status="RAN", hits=None, ranks=None):
    if status == "NOT_RUN":
        return {"status": status}
    if hits is None:
        hits = sum(1 for rank in ranks if rank is not None)
    return {"status": status, "hits": hits, "ranks": list(ranks)}


def mrr_fraction(ranks):
    return Fraction(sum(Fraction(1, r) for r in ranks if r is not None), len(ranks))


class SelectionTests(unittest.TestCase):
    def test_hits_rule_prefers_more_hits_even_with_lower_mrr(self):
        tally = {
            "a": entry(ranks=[1, 1, None, None]),       # 2 hits, MRR 1/4
            "b": entry(ranks=[4, 4, 4, None]),          # 3 hits, MRR 3/16
            "c": entry(ranks=[None, None, None, None]),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "b")
        self.assertEqual(result["rule"], "hits")

    def test_hits_tie_mrr_decides_with_exact_fraction(self):
        # b and c both have 2 hits; b has the higher exact MRR (3/8 vs 1/4).
        tally = {
            "a": entry(ranks=[None, None, 4, None]),    # 1 hit
            "b": entry(ranks=[1, 2, None, None]),       # MRR (1+1/2)/4 = 3/8
            "c": entry(ranks=[2, 2, None, None]),       # MRR (1/2+1/2)/4 = 1/4
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "b")
        self.assertEqual(result["rule"], "mrr")
        rows = {row["candidate"]: row for row in result["table"]}
        self.assertEqual(rows["b"]["mrr_fraction"], "3/8")
        self.assertEqual(rows["b"]["mrr"], float(f"{3 / 8:.9g}"))
        self.assertEqual(rows["c"]["mrr_fraction"], "1/4")

    def test_exact_fraction_is_19_48_and_order_tie_goes_to_b(self):
        # Both have 3 hits and the same exact MRR: (1 + 1/3 + 1/4) / 4.
        ranks_b = [1, 3, 4, None]
        ranks_c = [4, 1, 3, None]
        expected = mrr_fraction(ranks_b)
        self.assertEqual(expected, Fraction(19, 48))
        self.assertEqual(mrr_fraction(ranks_c), expected)
        tally = {
            "a": entry(ranks=[2, None, None, None]),
            "b": entry(ranks=ranks_b),
            "c": entry(ranks=ranks_c),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "b")
        self.assertEqual(result["rule"], "order")
        rows = {row["candidate"]: row for row in result["table"]}
        self.assertEqual(rows["b"]["mrr_fraction"], "19/48")
        self.assertEqual(rows["c"]["mrr_fraction"], "19/48")
        self.assertEqual(rows["b"]["mrr"], float(f"{float(expected):.9g}"))

    def test_order_tie_between_b_and_c_wins_b(self):
        ranks = [1, None, None, None]
        tally = {
            "a": entry(ranks=[None, None, None, None]),
            "b": entry(ranks=ranks),
            "c": entry(ranks=ranks),
            "d1": entry(status="NOT_RUN"),
            "d2": entry(status="NOT_RUN"),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "b")
        self.assertEqual(result["rule"], "order")

    def test_baseline_wins_on_equal_hits_and_equal_exact_mrr(self):
        # b's rank order differs but exact MRR is identical to a's.
        tally = {
            "a": entry(ranks=[1, 4, None, None]),
            "b": entry(ranks=[4, 1, None, None]),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "a")
        self.assertEqual(result["rule"], "baseline")
        self.assertEqual(result["table"][0]["mrr_fraction"], "5/16")
        self.assertEqual(result["table"][1]["mrr_fraction"], "5/16")

    def test_baseline_wins_with_more_hits_and_with_higher_mrr(self):
        more_hits = {
            "a": entry(ranks=[1, 1, 1, None]),
            "b": entry(ranks=[1, 1, None, None]),
        }
        result = selection.select_winner(more_hits)
        self.assertEqual(result["winner"], "a")
        self.assertEqual(result["rule"], "baseline")

        higher_mrr = {
            "a": entry(ranks=[1, 2, None, None]),
            "b": entry(ranks=[2, 2, None, None]),
        }
        result = selection.select_winner(higher_mrr)
        self.assertEqual(result["winner"], "a")
        self.assertEqual(result["rule"], "baseline")

    def test_baseline_does_not_win_when_another_is_strictly_better(self):
        # Strictly more hits.
        tally = {
            "a": entry(ranks=[1, None, None, None]),
            "b": entry(ranks=[3, 3, None, None]),
        }
        self.assertEqual(
            (selection.select_winner(tally)["winner"],
             selection.select_winner(tally)["rule"]),
            ("b", "hits"),
        )
        # Equal hits, strictly higher MRR than the baseline.
        tally = {
            "a": entry(ranks=[2, 2, None, None]),   # 1/4
            "c": entry(ranks=[1, 2, None, None]),   # 3/8
        }
        result = selection.select_winner(tally)
        self.assertEqual((result["winner"], result["rule"]), ("c", "mrr"))

    def test_baseline_loses_to_strictly_higher_mrr_non_baseline_tie(self):
        # b and c tie on hits; b beats c on exact MRR even without the baseline.
        tally = {
            "a": entry(ranks=[None, None, None, None]),
            "b": entry(ranks=[1, 1, None, None]),
            "c": entry(ranks=[1, 2, None, None]),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "b")
        self.assertEqual(result["rule"], "mrr")

    def test_not_run_candidates_are_excluded_even_with_huge_scores(self):
        all_ones = [1] * 46
        tally = {
            "a": entry(ranks=[1, None] + [None] * 44),
            "b": entry(ranks=[1, 1, 1] + [None] * 43),
            "c": entry(ranks=[2, 2] + [None] * 44),
            "d1": entry(status="NOT_RUN"),
            "d2": {"status": "NOT_RUN", "hits": 46, "ranks": all_ones},
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "b")
        self.assertEqual(result["rule"], "hits")
        rows = {row["candidate"]: row for row in result["table"]}
        self.assertIsNone(rows["d1"]["hits"])
        self.assertIsNone(rows["d2"]["hits"])
        self.assertIsNone(rows["d2"]["mrr"])
        self.assertIsNone(rows["d2"]["mrr_fraction"])
        self.assertEqual(rows["d2"]["status"], "NOT_RUN")

    def test_d1_and_d2_both_not_run_selects_among_a_b_c(self):
        tally = {
            "a": entry(ranks=[1] * 4),
            "b": entry(ranks=[1] * 3 + [None]),
            "c": entry(ranks=[1] * 5),
            "d1": entry(status="NOT_RUN"),
            "d2": entry(status="NOT_RUN"),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "c")
        self.assertEqual(result["rule"], "hits")
        self.assertEqual(
            [row["candidate"] for row in result["table"]],
            ["a", "b", "c", "d1", "d2"],
        )
        # c has 5 hits over 5 ranks, MRR exactly 1.
        rows = {row["candidate"]: row for row in result["table"]}
        self.assertEqual(rows["c"]["hits"], 5)
        self.assertEqual(rows["c"]["mrr_fraction"], "1")
        self.assertEqual(rows["c"]["mrr"], 1.0)

    def test_mrr_is_averaged_over_all_questions_with_46_ranks(self):
        ranks = [1] * 10 + [2] * 10 + [3] * 10 + [4] * 10 + [None] * 6
        expected = Fraction(0)
        for rank in ranks:
            if rank is not None:
                expected += Fraction(1, rank)
        expected /= len(ranks)  # 46
        tally = {
            "a": entry(ranks=ranks),
            "b": entry(ranks=[1] + [None] * 45),
        }
        result = selection.select_winner(tally)
        self.assertEqual(result["winner"], "a")
        rows = {row["candidate"]: row for row in result["table"]}
        self.assertEqual(rows["a"]["mrr_fraction"], str(expected))
        self.assertEqual(rows["a"]["mrr"], float(f"{float(expected):.9g}"))

    def test_invalid_inputs_raise_selection_error(self):
        with self.assertRaises(selection.SelectionError):
            selection.select_winner({})
        with self.assertRaises(selection.SelectionError):
            selection.select_winner({"z": entry(ranks=[1])})
        with self.assertRaises(selection.SelectionError):
            selection.select_winner(
                {"a": entry(status="NOT_RUN"), "b": entry(status="NOT_RUN")}
            )
        with self.assertRaises(selection.SelectionError):
            selection.select_winner({"a": entry(ranks=[5])})
        with self.assertRaises(selection.SelectionError):
            selection.select_winner({"a": entry(ranks=[0])})
        with self.assertRaises(selection.SelectionError):
            selection.select_winner(
                {"a": {"status": "MAYBE", "hits": 1, "ranks": [1]}}
            )
        with self.assertRaises(selection.SelectionError):
            selection.select_winner(
                {"a": {"status": "RAN", "hits": -1, "ranks": []}}
            )


if __name__ == "__main__":
    unittest.main()
