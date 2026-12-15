"""Tests for retriever/vector_check.py, written from lab01-wp4-contract.md only.

Standard library only. No network.
"""

import math
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
_RETRIEVER_DIR = _LAB_DIR / "retriever"
if str(_RETRIEVER_DIR) not in sys.path:
    sys.path.insert(0, str(_RETRIEVER_DIR))

import vector_check  # noqa: E402  (import after sys.path setup)


def _reference_cosine(a, b):
    dot = math.fsum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(math.fsum(x * x for x in a))
    norm_b = math.sqrt(math.fsum(y * y for y in b))
    return dot / (norm_a * norm_b)


def _rotated_pair(target_cosine):
    """Two unit 2-D vectors whose cosine is target_cosine."""
    a = [1.0, 0.0]
    angle = math.acos(target_cosine)
    b = [math.cos(angle), math.sin(angle)]
    return a, b


class CosineTests(unittest.TestCase):
    def test_cosine_basic_values(self):
        self.assertAlmostEqual(vector_check.cosine([1.0, 0.0], [1.0, 0.0]), 1.0)
        self.assertAlmostEqual(vector_check.cosine([1.0, 0.0], [0.0, 1.0]), 0.0)
        self.assertAlmostEqual(vector_check.cosine([1.0, 0.0], [-1.0, 0.0]), -1.0)
        self.assertAlmostEqual(vector_check.cosine([3.0, 4.0], [6.0, 8.0]), 1.0)
        self.assertAlmostEqual(
            vector_check.cosine([1.0, 2.0], [3.0, 4.0]),
            11.0 / (math.sqrt(5.0) * 5.0),
        )

    def test_cosine_unequal_length_raises_value_error(self):
        with self.assertRaises(ValueError):
            vector_check.cosine([1.0, 0.0], [1.0, 0.0, 0.0])

    def test_cosine_zero_norm_raises_value_error(self):
        for a, b in (
            ([0.0, 0.0], [1.0, 0.0]),
            ([1.0, 0.0], [0.0, 0.0]),
            ([0.0, 0.0], [0.0, 0.0]),
        ):
            with self.subTest(a=a, b=b):
                with self.assertRaises(ValueError):
                    vector_check.cosine(a, b)


class MinCosineTests(unittest.TestCase):
    def test_empty_pairs_returns_sentinel(self):
        self.assertEqual(vector_check.min_cosine([]), (1.0, -1))

    def test_smallest_cosine_and_its_index(self):
        pairs = [
            ([1.0, 0.0], [1.0, 0.0]),
            ([1.0, 0.0], [0.0, 1.0]),
            ([1.0, 0.0], [1.0, 1.0]),
        ]
        value, index = vector_check.min_cosine(pairs)
        self.assertEqual(index, 1)
        self.assertAlmostEqual(value, 0.0)

        pairs = [
            ([1.0, 0.0], [1.0, 0.0]),
            ([1.0, 0.0], [-1.0, 0.0]),
            ([1.0, 0.0], [0.5, 0.5]),
        ]
        value, index = vector_check.min_cosine(pairs)
        self.assertEqual(index, 1)
        self.assertAlmostEqual(value, -1.0)

    def test_min_cosine_matches_reference_cosine(self):
        pairs = [
            ([2.0, 1.0], [1.0, 3.0]),
            ([4.0, 0.0], [5.0, 0.0]),
            ([0.0, 2.0], [1.0, 1.0]),
        ]
        value, index = vector_check.min_cosine(pairs)
        expected = [
            _reference_cosine(a, b) for a, b in pairs
        ]
        self.assertEqual(index, min(range(len(expected)), key=expected.__getitem__))
        self.assertAlmostEqual(value, expected[index])


class CheckPairsTests(unittest.TestCase):
    def test_tolerance_constant(self):
        self.assertEqual(vector_check.COSINE_MIN, 0.99999)

    def test_empty_and_all_good_pairs_have_no_problems(self):
        self.assertEqual(vector_check.check_pairs([]), [])
        pairs = [
            ([1.0, 0.0], [1.0, 0.0]),
            ([1.0, 0.0], [2.0, 0.0]),
            ([1.0, 0.0], [0.999999, math.sqrt(1.0 - 0.999999 ** 2)]),
        ]
        self.assertEqual(vector_check.check_pairs(pairs), [])

    def test_bad_pair_is_reported(self):
        pairs = [
            ([1.0, 0.0], [1.0, 0.0]),
            ([1.0, 0.0], [0.0, 1.0]),
            ([1.0, 0.0], [1.0, 0.0]),
        ]
        problems = vector_check.check_pairs(pairs)
        self.assertEqual(len(problems), 1)
        self.assertIsInstance(problems[0], str)
        self.assertTrue(problems[0])

    def test_all_bad_pairs_are_reported(self):
        pairs = [
            ([1.0, 0.0], [0.0, 1.0]),
            ([1.0, 0.0], [0.0, -1.0]),
        ]
        problems = vector_check.check_pairs(pairs)
        self.assertEqual(len(problems), 2)

    def test_custom_tolerance_is_used(self):
        pair = ([1.0, 0.0], [0.6, 0.8])
        self.assertAlmostEqual(vector_check.cosine(*pair), 0.6)
        self.assertEqual(vector_check.check_pairs([pair], tol=0.5), [])
        self.assertEqual(len(vector_check.check_pairs([pair], tol=0.7)), 1)

    def test_accepts_equal_direction_not_byte_identity(self):
        # CF-7: comparison is by cosine, never byte or equality.
        pairs = [([1.0, 0.0, 0.0], [7.0, 0.0, 0.0])]
        self.assertEqual(vector_check.check_pairs(pairs), [])

    def test_tolerance_boundary_just_above_and_just_below(self):
        above_target = 0.99999 + 1e-6
        below_target = 0.99999 - 1e-6
        above_a, above_b = _rotated_pair(above_target)
        below_a, below_b = _rotated_pair(below_target)
        above_cos = vector_check.cosine(above_a, above_b)
        below_cos = vector_check.cosine(below_a, below_b)
        # Make sure the constructed vectors really straddle the threshold.
        self.assertGreater(above_cos, vector_check.COSINE_MIN)
        self.assertLess(below_cos, vector_check.COSINE_MIN)

        self.assertEqual(
            vector_check.check_pairs([(above_a, above_b)]), []
        )
        problems = vector_check.check_pairs([(below_a, below_b)])
        self.assertEqual(len(problems), 1)
        self.assertTrue(problems[0])

    def test_tolerance_boundary_with_exact_rotated_angles(self):
        above_angle = math.acos(0.99999) * 0.99
        below_angle = math.acos(0.99999) * 1.01
        above_pair = (
            [1.0, 0.0],
            [math.cos(above_angle), math.sin(above_angle)],
        )
        below_pair = (
            [1.0, 0.0],
            [math.cos(below_angle), math.sin(below_angle)],
        )
        self.assertGreater(
            vector_check.cosine(*above_pair), vector_check.COSINE_MIN
        )
        self.assertLess(
            vector_check.cosine(*below_pair), vector_check.COSINE_MIN
        )
        self.assertEqual(vector_check.check_pairs([above_pair]), [])
        self.assertEqual(len(vector_check.check_pairs([below_pair])), 1)


if __name__ == "__main__":
    unittest.main()
