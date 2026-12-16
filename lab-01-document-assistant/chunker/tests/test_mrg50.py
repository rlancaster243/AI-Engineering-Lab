"""Tests for chunker/mrg50.py (WP-2b pre-registration section 2, rule MRG-50).

Synthetic fixtures only; no run of the rule on the real corpus and no scoring.
"""
import hashlib
import sys
import unittest
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_LAB_DIR / "chunker"))

import chunker  # noqa: E402
import mrg50  # noqa: E402


def make_corpus(sections):
    """sections: list of (title, [paragraph word counts]). Returns text."""
    parts = []
    counter = 0
    for title, paragraphs in sections:
        parts.append(title)
        for words in paragraphs:
            counter += 1
            words_list = [f"w{counter}x{i}" for i in range(words)]
            if words > 1:
                half = words // 2
                parts.append(" ".join(words_list[:half]) + "\n" + " ".join(words_list[half:]))
            else:
                parts.append(words_list[0])
    return "\n\n".join(parts) + "\n"


def run(text, min_words=mrg50.MIN_WORDS):
    chunks, _skipped, dropped = chunker.chunk_text(text, "src.txt", "src")
    assert not dropped
    lines = chunker.split_lines(text)
    return chunks, mrg50.build_units(chunks, lines, min_words)


class MinWordsTests(unittest.TestCase):
    def test_parameter_is_fixed_at_50(self):
        self.assertEqual(mrg50.MIN_WORDS, 50)

    def test_short_paragraphs_merge_until_at_least_50(self):
        chunks, (units, equal) = run(make_corpus([("ONE", [20, 20, 20, 60, 10])]))
        self.assertTrue(equal)
        self.assertEqual([u["member_ordinals"] for u in units], [[1, 2, 3], [4], [5]])
        self.assertEqual([u["word_count"] for u in units], [60, 60, 10])

    def test_long_paragraph_is_its_own_unit_and_units_have_no_maximum(self):
        _, (units, _) = run(make_corpus([("ONE", [200, 49, 300])]))
        self.assertEqual([u["member_ordinals"] for u in units], [[1], [2, 3]])
        self.assertEqual(units[1]["word_count"], 349)

    def test_exactly_50_closes_the_unit(self):
        _, (units, _) = run(make_corpus([("ONE", [50, 50, 49, 1])]))
        self.assertEqual([u["member_ordinals"] for u in units], [[1], [2], [3, 4]])

    def test_end_of_section_remainder_stays_short(self):
        _, (units, _) = run(make_corpus([("ONE", [60, 10]), ("TWO", [5, 70])]))
        self.assertEqual([u["member_ordinals"] for u in units], [[1], [2], [1, 2]])
        self.assertEqual(units[1]["word_count"], 10)

    def test_units_never_cross_sections(self):
        _, (units, _) = run(make_corpus([("ONE", [10]), ("TWO", [10, 10])]))
        self.assertEqual([(u["section"]["number"], u["member_ordinals"]) for u in units],
                         [(1, [1]), (2, [1, 2])])

    def test_empty_section_gives_no_units(self):
        text = "ONE\n\nTWO\n\n" + "a b c d\ne f\n"
        chunks, (units, _) = run(text)
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0]["section"]["number"], 2)


class RecordTests(unittest.TestCase):
    def test_every_paragraph_in_exactly_one_unit_in_order(self):
        chunks, (units, _) = run(make_corpus([("ONE", [3, 70, 4, 4, 4, 90, 1]), ("TWO", [10, 45, 2])]))
        flattened = [(u["section"]["number"], o) for u in units for o in u["member_ordinals"]]
        self.assertEqual(flattened, [(c["section"]["number"], c["ordinal"]) for c in chunks])

    def test_text_is_source_line_slice_and_equals_blank_line_join(self):
        text = make_corpus([("ONE", [20, 20, 20])])
        chunks, (units, equal) = run(text)
        lines = chunker.split_lines(text)
        unit = units[0]
        self.assertEqual(unit["text"], "\n".join(lines[unit["line_start"] - 1 : unit["line_end"]]))
        self.assertEqual(unit["text"], "\n\n".join(c["text"] for c in chunks))
        self.assertTrue(equal)

    def test_join_mismatch_is_reported(self):
        text = "ONE\n\na b c\n\n\nd e f\n"
        _, (units, equal) = run(text)
        self.assertEqual(len(units), 1)
        self.assertFalse(equal)
        self.assertEqual(units[0]["text"], "a b c\n\n\nd e f")

    def test_ids_line_ranges_hash_and_word_count(self):
        chunks, (units, _) = run(make_corpus([("ONE", [20, 30, 70]), ("TWO", [60])]))
        self.assertEqual([u["id"] for u in units], ["src:01:001", "src:01:002", "src:02:001"])
        self.assertEqual([u["ordinal"] for u in units], [1, 2, 1])
        first = units[0]
        self.assertEqual(first["line_start"], chunks[0]["line_start"])
        self.assertEqual(first["line_end"], chunks[1]["line_end"])
        self.assertEqual(first["text_sha256"], hashlib.sha256(first["text"].encode("utf-8")).hexdigest())
        self.assertEqual(first["word_count"], len(first["text"].split()))
        for unit in units:
            self.assertEqual(chunker.validate_chunk(unit), [])

    def test_unmerged_unit_text_is_byte_identical_to_the_chunk(self):
        chunks, (units, _) = run(make_corpus([("ONE", [80, 90])]))
        self.assertEqual([u["text"] for u in units], [c["text"] for c in chunks])

    def test_noncontiguous_section_is_refused(self):
        chunks, _ = run(make_corpus([("ONE", [10]), ("TWO", [10])]))
        with self.assertRaises(mrg50.MergeError):
            mrg50.group_units([chunks[0], chunks[1], chunks[0]])


class CliTests(unittest.TestCase):
    def test_usage_error(self):
        self.assertEqual(mrg50.main([]), 2)
        self.assertEqual(mrg50.main(["--out", "x"]), 2)


if __name__ == "__main__":
    unittest.main()
