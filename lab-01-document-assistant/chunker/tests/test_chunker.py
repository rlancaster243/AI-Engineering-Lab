"""Contract tests for lab-01-document-assistant/chunker/chunker.py (WP-2).

Written from docs/engineering/lab01-wp2-chunker-contract.md only, without
reading the chunker implementation.
"""
import sys
from pathlib import Path

_LAB_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(_LAB_DIR / "chunker"))

import chunker  # noqa: E402  (import after sys.path setup)

import contextlib
import hashlib
import io
import json
import re
import subprocess
import tempfile
import unittest
from unittest import mock

LAB_DIR = _LAB_DIR
REPO_ROOT = LAB_DIR.parent
CHUNKER_DIR = LAB_DIR / "chunker"
EXCERPT_PATH = LAB_DIR / "tests" / "corpus" / "pg43-chapters-1-5.txt"
FULL_BOOK_PATH = LAB_DIR / "tests" / "corpus" / "pg43-cleaned-full.txt"
TEST_SET_PATH = LAB_DIR / "tests" / "test-set.json"
COMMITTED_OUTPUT = CHUNKER_DIR / "output" / "pg43-chapters-1-5.chunks.jsonl"

EXCERPT_SOURCE_NAME = "lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt"
FULL_BOOK_SOURCE_NAME = "lab-01-document-assistant/tests/corpus/pg43-cleaned-full.txt"

REQUIRED_KEYS = (
    "id",
    "source_id",
    "source",
    "section",
    "ordinal",
    "line_start",
    "line_end",
    "text",
    "text_sha256",
    "word_count",
)

EXCERPT_TITLES = [
    "STORY OF THE DOOR",
    "SEARCH FOR MR. HYDE",
    "DR. JEKYLL WAS QUITE AT EASE",
    "THE CAREW MURDER CASE",
    "INCIDENT OF THE LETTER",
]

FULL_BOOK_TITLES = EXCERPT_TITLES + [
    "INCIDENT OF DR. LANYON",
    "INCIDENT AT THE WINDOW",
    "THE LAST NIGHT",
    "DR. LANYON’S NARRATIVE",
    "HENRY JEKYLL’S FULL STATEMENT OF THE CASE",
]

SYNTHETIC_LINES = [
    "Title Block",                # 1
    "",                           # 2
    "Contents",                   # 3
    "",                           # 4
    "  FIRST SECTION",            # 5 (leading space: not a heading)
    "",                           # 6
    "FIRST SECTION",              # 7 heading, section 1
    "",                           # 8
    "First paragraph line one",   # 9
    "still first paragraph.",     # 10
    "",                           # 11
    "Second paragraph “quoted”",  # 12
    "with a hard wrap.",          # 13
    "",                           # 14
    "SECOND SECTION",             # 15 heading, section 2
    "",                           # 16
    "Only paragraph here",        # 17
    "spans two lines.",           # 18
]
SYNTHETIC_TEXT = "\n".join(SYNTHETIC_LINES) + "\n"

CLI_SAMPLE_TEXT = (
    "Front matter title\n"
    "\n"
    "Contents\n"
    "\n"
    "FIRST CHAPTER\n"
    "\n"
    "Alpha paragraph “quoted”.\n"
    "\n"
    "Beta paragraph line one\n"
    "with a hard wrap.\n"
    "\n"
    "SECOND CHAPTER\n"
    "\n"
    "Gamma paragraph.\n"
)

GOOD_ONE_TEXT = (
    "GOOD ONE CHAPTER\n"
    "\n"
    "First good paragraph.\n"
    "\n"
    "Second good paragraph.\n"
)

GOOD_TWO_TEXT = (
    "GOOD TWO CHAPTER\n"
    "\n"
    "Only good two paragraph.\n"
)


def _sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _make_valid_chunk():
    text = "One"
    return {
        "id": "src:01:001",
        "source_id": "src",
        "source": "corpus/src.txt",
        "section": {"number": 1, "title": "A TITLE"},
        "ordinal": 1,
        "line_start": 1,
        "line_end": 3,
        "text": text,
        "text_sha256": _sha256(text),
        "word_count": len(text.split()),
    }


def _independent_block_count(text):
    """Count blank-line-delimited blocks without using chunker."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if normalized.endswith("\n"):
        lines = lines[:-1]
    count = 0
    previous_was_blank = True
    for line in lines:
        blank = line.strip() == ""
        if not blank and previous_was_blank:
            count += 1
        previous_was_blank = blank
    return count


def _parse_jsonl(blob):
    if isinstance(blob, bytes):
        blob = blob.decode("utf-8")
    records = []
    for line_number, line in enumerate(blob.splitlines(), 1):
        if not line.strip():
            raise AssertionError(f"JSONL line {line_number} is blank")
        record = json.loads(line)
        if not isinstance(record, dict):
            raise AssertionError(
                f"JSONL line {line_number} is not a JSON object: {type(record).__name__}"
            )
        keys = list(record.keys())
        if keys != sorted(keys):
            raise AssertionError(
                f"JSONL line {line_number} keys are not sorted: {keys!r}"
            )
        section = record.get("section")
        if isinstance(section, dict):
            section_keys = list(section.keys())
            if section_keys != sorted(section_keys):
                raise AssertionError(
                    f"JSONL line {line_number} section keys are not sorted: "
                    f"{section_keys!r}"
                )
        records.append(record)
    return records


def _run_cli(args, cwd=None):
    command = [sys.executable, "-B", str(CHUNKER_DIR / "chunker.py")] + list(args)
    return subprocess.run(
        command,
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _make_show_text():
    parts = []
    for section_index, section_word in enumerate(("ONE", "TWO", "THREE"), 1):
        parts.append(f"SHOW SECTION {section_word}")
        parts.append("")
        for paragraph_index in range(1, 5):
            parts.append(f"Section {section_index} paragraph {paragraph_index}.")
            parts.append("")
    return "\n".join(parts).rstrip("\n") + "\n"


class SplitLinesTests(unittest.TestCase):
    def test_crlf_lone_cr_and_trailing_newline_are_normalized(self):
        got = chunker.split_lines("alpha\r\nbeta\rgamma\r\n")
        self.assertEqual(
            got,
            ["alpha", "beta", "gamma"],
            msg="CRLF and lone CR must convert to LF and the trailing newline "
                "must be dropped",
        )

    def test_no_trailing_newline_keeps_all_lines(self):
        got = chunker.split_lines("one\ntwo")
        self.assertEqual(
            got,
            ["one", "two"],
            msg="text without a trailing newline must split into its lines as-is",
        )

    def test_only_one_trailing_empty_element_is_dropped(self):
        got = chunker.split_lines("one\ntwo\n\n")
        self.assertEqual(
            got,
            ["one", "two", ""],
            msg="when the text ends with a newline, exactly one empty trailing "
                "element must be dropped",
        )


class FindParagraphsTests(unittest.TestCase):
    def test_returns_1_based_inclusive_line_ranges(self):
        lines = [
            "",
            "first line",
            "continues",
            "",
            "",
            "second one line",
            "third start",
            "third end",
        ]
        got = chunker.find_paragraphs(lines)
        self.assertEqual(
            got,
            [(2, 3), (6, 8)],
            msg="paragraphs must be maximal runs of non-blank lines with "
                "1-based inclusive start and end line numbers: lines 6-8 are "
                "one run because consecutive non-blank lines are never split",
        )

    def test_whitespace_only_lines_are_blank_and_one_line_paragraphs_work(self):
        lines = ["one", "   ", "\ttab", "two", " \t ", "three"]
        got = chunker.find_paragraphs(lines)
        self.assertEqual(
            got,
            [(1, 1), (3, 4), (6, 6)],
            msg="a line is blank when line.strip() == ''; lines 3-4 are one "
                "run because they are consecutive non-blank lines, while lines "
                "1 and 6 are one-line runs reported as (n, n)",
        )

    def test_empty_or_all_blank_input_has_no_paragraphs(self):
        self.assertEqual(
            chunker.find_paragraphs([]),
            [],
            msg="an empty line list has no paragraphs",
        )
        self.assertEqual(
            chunker.find_paragraphs(["", "   ", "\t"]),
            [],
            msg="a line list with only blank/whitespace lines has no paragraphs",
        )


class IsHeadingTests(unittest.TestCase):
    def test_accepts_the_example_headings(self):
        for heading in ("STORY OF THE DOOR", "DR. LANYON’S NARRATIVE"):
            with self.subTest(heading=heading):
                self.assertTrue(
                    chunker.is_heading(heading),
                    msg=f"{heading!r} must be a heading under rule 3",
                )

    def test_rejects_lowercase_leading_space_trailing_period_and_digits(self):
        cases = [
            ("Contents", "contains lowercase letters"),
            (" STORY OF THE DOOR", "has leading whitespace"),
            ("STORY of THE DOOR", "contains a lowercase letter"),
            ("HASTIE LANYON.", "ends with a period"),
            ("CHAPTER 1", "contains a digit"),
        ]
        for line, reason in cases:
            with self.subTest(line=line):
                self.assertFalse(
                    chunker.is_heading(line),
                    msg=f"{line!r} must not be a heading because it {reason}",
                )

    def test_rejects_too_few_letters_and_disallowed_punctuation(self):
        cases = [
            ("A B", "contains fewer than 3 letters"),
            ("STORY: THE DOOR", "contains a colon, which is not allowed"),
        ]
        for line, reason in cases:
            with self.subTest(line=line):
                self.assertFalse(
                    chunker.is_heading(line),
                    msg=f"{line!r} must not be a heading because it {reason}",
                )


class ChunkTextSyntheticTests(unittest.TestCase):
    def _chunk_synthetic(self):
        return chunker.chunk_text(SYNTHETIC_TEXT, "tests/synthetic.txt", "syn")

    def test_front_matter_before_first_heading_is_skipped_and_reported(self):
        chunks, skipped, dropped = self._chunk_synthetic()
        self.assertEqual(
            skipped,
            [(1, 1), (3, 3), (5, 5)],
            msg="all paragraphs before the first heading must be reported as "
                "skipped (line_start, line_end) pairs",
        )
        self.assertEqual(dropped, [], msg="no valid chunk should be dropped")
        self.assertEqual(
            len(chunks),
            3,
            msg="only paragraphs after the first heading become chunks",
        )
        for chunk in chunks:
            self.assertGreater(
                chunk["line_start"],
                7,
                msg="no chunk may come from front matter before heading line 7",
            )

    def test_ids_fields_hash_words_and_verbatim_text_are_exact(self):
        chunks, _skipped, dropped = self._chunk_synthetic()
        self.assertEqual(dropped, [], msg="no valid chunk should be dropped")
        expected = [
            (
                "syn:01:001",
                1,
                "FIRST SECTION",
                1,
                9,
                10,
                "First paragraph line one\nstill first paragraph.",
                7,
            ),
            (
                "syn:01:002",
                1,
                "FIRST SECTION",
                2,
                12,
                13,
                "Second paragraph “quoted”\nwith a hard wrap.",
                7,
            ),
            (
                "syn:02:001",
                2,
                "SECOND SECTION",
                1,
                17,
                18,
                "Only paragraph here\nspans two lines.",
                6,
            ),
        ]
        self.assertEqual(
            len(chunks),
            len(expected),
            msg=f"expected {len(expected)} synthetic chunks, got {len(chunks)}",
        )
        for chunk, exp in zip(chunks, expected):
            (
                exp_id,
                exp_number,
                exp_title,
                exp_ordinal,
                exp_start,
                exp_end,
                exp_text,
                exp_words,
            ) = exp
            with self.subTest(chunk_id=exp_id):
                self.assertEqual(
                    chunk["id"],
                    exp_id,
                    msg="id must be '{source_id}:{number:02d}:{ordinal:03d}'",
                )
                self.assertEqual(
                    chunk["source_id"], "syn", msg="source_id must be passed through"
                )
                self.assertEqual(
                    chunk["source"],
                    "tests/synthetic.txt",
                    msg="source must equal source_name",
                )
                self.assertEqual(
                    chunk["section"],
                    {"number": exp_number, "title": exp_title},
                    msg="section must hold the 1-based heading order and stripped title",
                )
                self.assertEqual(
                    chunk["ordinal"],
                    exp_ordinal,
                    msg="ordinal must be the paragraph position within its section",
                )
                self.assertEqual(
                    (chunk["line_start"], chunk["line_end"]),
                    (exp_start, exp_end),
                    msg="line numbers must be 1-based inclusive source lines",
                )
                self.assertEqual(
                    chunk["text"],
                    exp_text,
                    msg="text must be the paragraph lines joined with \\n, verbatim "
                        "with hard wraps kept and no trailing newline",
                )
                self.assertEqual(
                    chunk["text_sha256"],
                    _sha256(exp_text),
                    msg="text_sha256 must be lowercase hex sha256 of UTF-8 text",
                )
                self.assertEqual(
                    chunk["word_count"],
                    exp_words,
                    msg="word_count must equal len(text.split())",
                )
                self.assertEqual(
                    chunk["word_count"],
                    len(chunk["text"].split()),
                    msg="word_count must equal len(text.split())",
                )

    def test_headings_are_not_chunks_and_ordinals_restart_per_section(self):
        chunks, _skipped, _dropped = self._chunk_synthetic()
        self.assertEqual(
            [(c["section"]["number"], c["ordinal"]) for c in chunks],
            [(1, 1), (1, 2), (2, 1)],
            msg="ordinals must restart at 1 in each section",
        )
        texts = [c["text"] for c in chunks]
        self.assertNotIn(
            "FIRST SECTION", texts, msg="a heading must not be emitted as a chunk"
        )
        self.assertNotIn(
            "SECOND SECTION", texts, msg="a heading must not be emitted as a chunk"
        )

    def test_paragraphs_are_never_split_or_merged(self):
        chunks, _skipped, _dropped = self._chunk_synthetic()
        self.assertEqual(
            [c["text"] for c in chunks],
            [
                "First paragraph line one\nstill first paragraph.",
                "Second paragraph “quoted”\nwith a hard wrap.",
                "Only paragraph here\nspans two lines.",
            ],
            msg="each non-heading paragraph must be exactly one chunk, never split "
                "or merged with another paragraph",
        )

    def test_records_have_no_page_key_and_all_chunks_validate(self):
        chunks, _skipped, _dropped = self._chunk_synthetic()
        self.assertTrue(
            chunks,
            msg="the synthetic sample must produce chunks so the checks below "
                "are not vacuous",
        )
        for chunk in chunks:
            with self.subTest(chunk_id=chunk.get("id")):
                self.assertNotIn(
                    "page", chunk, msg="chunk records must not have a 'page' key"
                )
                missing = [key for key in REQUIRED_KEYS if key not in chunk]
                self.assertEqual(
                    missing,
                    [],
                    msg=f"chunk is missing required keys: {missing!r}",
                )
                problems = chunker.validate_chunk(chunk)
                self.assertEqual(
                    problems,
                    [],
                    msg=f"emitted chunk {chunk.get('id')} must validate: {problems!r}",
                )


class Round2ClarificationTests(unittest.TestCase):
    def test_split_lines_removes_one_leading_bom(self):
        got = chunker.split_lines("\ufeffalpha\nbeta\n")
        self.assertEqual(
            got,
            ["alpha", "beta"],
            msg="one leading U+FEFF at the very start of the text must be "
                "removed before line 1 is formed",
        )

    def test_split_lines_keeps_bom_in_the_middle_of_a_line(self):
        got = chunker.split_lines("alpha\ufeffbeta\n\ufeffgamma\n")
        self.assertEqual(
            got,
            ["alpha\ufeffbeta", "\ufeffgamma"],
            msg="a U+FEFF that is not at the very start of the text is ordinary "
                "text and must be kept, including in the middle of a line",
        )

    def test_chunk_text_recognises_first_heading_after_leading_bom(self):
        text = "\ufeffFIRST HEADING\n\nBody paragraph.\n"
        chunks, skipped, dropped = chunker.chunk_text(text, "bom.txt", "bom")
        self.assertEqual(
            skipped,
            [],
            msg="a leading BOM must be removed so line 1 is the first heading, "
                "not skipped front matter",
        )
        self.assertEqual(
            dropped, [], msg="the valid paragraph must not be dropped"
        )
        self.assertEqual(
            len(chunks),
            1,
            msg="the paragraph after the BOM-prefixed heading must be chunked "
                "as section 1",
        )
        chunk = chunks[0]
        self.assertEqual(
            chunk["id"],
            "bom:01:001",
            msg="the first heading must be recognised as section 1 ordinal 1",
        )
        self.assertEqual(
            chunk["section"],
            {"number": 1, "title": "FIRST HEADING"},
            msg="a leading BOM must not stop the first heading being recognised",
        )
        self.assertEqual(
            (chunk["line_start"], chunk["line_end"]),
            (3, 3),
            msg="line numbers must count line 1 as the BOM-stripped heading line",
        )
        self.assertEqual(
            chunk["text"], "Body paragraph.", msg="paragraph text must be verbatim"
        )

    def test_chunk_text_keeps_bom_inside_paragraph_text(self):
        text = "FIRST HEADING\n\nAlpha\ufeffBeta paragraph.\n"
        chunks, skipped, dropped = chunker.chunk_text(text, "bom.txt", "bom")
        self.assertEqual(skipped, [], msg="there is no front matter in this sample")
        self.assertEqual(dropped, [], msg="the valid paragraph must not be dropped")
        self.assertEqual(
            len(chunks), 1, msg="the sample must yield exactly one chunk"
        )
        self.assertEqual(
            chunks[0]["text"],
            "Alpha\ufeffBeta paragraph.",
            msg="a BOM in the middle of a line is ordinary text and must be kept "
                "verbatim in the chunk text",
        )
        self.assertEqual(
            chunks[0]["text_sha256"],
            _sha256("Alpha\ufeffBeta paragraph."),
            msg="text_sha256 must hash the BOM-containing text as-is",
        )

    def test_is_heading_rejects_trailing_space_after_trailing_period(self):
        self.assertFalse(
            chunker.is_heading("HASTIE LANYON. "),
            msg="rule 3(d) is tested with trailing whitespace removed, so "
                "'HASTIE LANYON. ' ends with a period and is not a heading",
        )
        self.assertFalse(
            chunker.is_heading("HASTIE LANYON.  "),
            msg="'HASTIE LANYON.  ' with multiple trailing spaces is still not "
                "a heading",
        )

    def test_heading_with_trailing_spaces_is_recognised_and_title_is_stripped(self):
        self.assertTrue(
            chunker.is_heading("STORY OF THE DOOR  "),
            msg="trailing spaces are removed before rule 3, so "
                "'STORY OF THE DOOR  ' is a heading",
        )
        text = "STORY OF THE DOOR  \n\nBody paragraph.\n"
        chunks, skipped, dropped = chunker.chunk_text(text, "heading.txt", "h")
        self.assertEqual(
            skipped,
            [],
            msg="the heading with trailing spaces must be recognised, not skipped",
        )
        self.assertEqual(dropped, [], msg="the valid paragraph must not be dropped")
        self.assertEqual(
            len(chunks),
            1,
            msg="the paragraph after the heading must become one chunk",
        )
        chunk = chunks[0]
        self.assertEqual(
            chunk["section"],
            {"number": 1, "title": "STORY OF THE DOOR"},
            msg="section.title must be the heading text with surrounding "
                "whitespace removed",
        )
        self.assertEqual(
            chunk["id"],
            "h:01:001",
            msg="the heading with trailing spaces must start section 1",
        )
        self.assertEqual(
            chunk["text"],
            "Body paragraph.",
            msg="the heading line with trailing spaces must not be emitted as a chunk",
        )

    def test_two_consecutive_headings_make_first_section_empty(self):
        text = (
            "FIRST HEADING\n"
            "\n"
            "SECOND HEADING\n"
            "\n"
            "Paragraph after two headings.\n"
        )
        chunks, skipped, dropped = chunker.chunk_text(text, "two.txt", "two")
        self.assertEqual(
            skipped,
            [],
            msg="both lines are headings; nothing here is skipped front matter",
        )
        self.assertEqual(
            dropped,
            [],
            msg="the paragraph after the second heading must not be dropped",
        )
        self.assertEqual(
            len(chunks),
            1,
            msg="the empty first section must produce no chunks and the "
                "paragraph after the second heading must produce one",
        )
        chunk = chunks[0]
        self.assertEqual(
            chunk["id"],
            "two:02:001",
            msg="section numbering must still count the empty first section, so "
                "the next paragraph is section 2 ordinal 1 (id ending :02:001)",
        )
        self.assertTrue(
            chunk["id"].endswith(":02:001"),
            msg="chunk id must end with :02:001",
        )
        self.assertEqual(
            chunk["section"],
            {"number": 2, "title": "SECOND HEADING"},
            msg="the paragraph after two consecutive headings belongs to "
                "section 2 (the second heading)",
        )
        self.assertEqual(
            chunk["ordinal"],
            1,
            msg="the ordinal restarts at 1 in the empty section's successor",
        )
        self.assertEqual(
            (chunk["line_start"], chunk["line_end"]),
            (5, 5),
            msg="the paragraph is the one-line paragraph on line 5",
        )
        self.assertEqual(
            chunk["text"],
            "Paragraph after two headings.",
            msg="the paragraph text must be verbatim",
        )


class ValidateChunkTests(unittest.TestCase):
    def test_accepts_the_valid_base_chunk(self):
        problems = chunker.validate_chunk(_make_valid_chunk())
        self.assertIsInstance(
            problems, list, msg="validate_chunk must return a list of problem strings"
        )
        self.assertEqual(
            problems, [], msg="a valid chunk must produce no validation problems"
        )

    def test_rejects_each_missing_top_level_key(self):
        for key in REQUIRED_KEYS:
            with self.subTest(missing_key=key):
                chunk = _make_valid_chunk()
                del chunk[key]
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    isinstance(problems, list) and problems,
                    msg=f"a chunk missing key {key!r} must be rejected",
                )
                self.assertTrue(
                    all(isinstance(p, str) and p for p in problems),
                    msg=f"problems for missing {key!r} must be non-empty strings: "
                        f"{problems!r}",
                )

    def test_rejects_missing_section_keys(self):
        for key in ("number", "title"):
            with self.subTest(missing_section_key=key):
                chunk = _make_valid_chunk()
                del chunk["section"][key]
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems,
                    msg=f"a chunk whose section is missing {key!r} must be rejected",
                )

    def test_rejects_wrong_types(self):
        top_level_cases = [
            ("id", 123),
            ("source_id", 123),
            ("source", 123),
            ("section", "STORY OF THE DOOR"),
            ("ordinal", "1"),
            ("line_start", "1"),
            ("line_end", "3"),
            ("text", 123),
            ("text_sha256", 123),
            ("word_count", "1"),
        ]
        for key, bad_value in top_level_cases:
            with self.subTest(key=key):
                chunk = _make_valid_chunk()
                chunk[key] = bad_value
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems,
                    msg=f"{key!r} of type {type(bad_value).__name__} must be rejected",
                )
        for key, bad_value in (("number", "1"), ("title", 123)):
            with self.subTest(section_key=key):
                chunk = _make_valid_chunk()
                chunk["section"][key] = bad_value
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems,
                    msg=f"section.{key!r} of type {type(bad_value).__name__} "
                        f"must be rejected",
                )

    def test_rejects_bool_where_an_int_is_required(self):
        fields = ("number", "ordinal", "line_start", "line_end", "word_count")
        for field in fields:
            with self.subTest(field=field):
                chunk = _make_valid_chunk()
                if field == "number":
                    chunk["section"]["number"] = True
                else:
                    chunk[field] = True
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems,
                    msg=f"bool True in {field!r} must be rejected even though "
                        f"isinstance(True, int) is True",
                )

    def test_rejects_empty_source_source_id_title_and_text(self):
        chunks = []

        chunk = _make_valid_chunk()
        chunk["source"] = ""
        chunks.append(("empty source", chunk))

        chunk = _make_valid_chunk()
        chunk["source_id"] = ""
        chunk["id"] = ":01:001"
        chunks.append(("empty source_id", chunk))

        chunk = _make_valid_chunk()
        chunk["section"]["title"] = ""
        chunks.append(("empty section.title", chunk))

        chunk = _make_valid_chunk()
        chunk["text"] = ""
        chunk["text_sha256"] = _sha256("")
        chunk["word_count"] = 0
        chunks.append(("empty text", chunk))

        for name, chunk in chunks:
            with self.subTest(case=name):
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems, msg=f"a chunk with {name} must be rejected"
                )

    def test_rejects_whitespace_only_source_source_id_title_and_text(self):
        cases = []
        for value in ("   ", "\t", " \t "):
            chunk = _make_valid_chunk()
            chunk["source"] = value
            cases.append((f"source={value!r}", chunk))

            chunk = _make_valid_chunk()
            chunk["source_id"] = value
            chunk["id"] = f"{value}:01:001"
            cases.append((f"source_id={value!r}", chunk))

            chunk = _make_valid_chunk()
            chunk["section"]["title"] = value
            cases.append((f"section.title={value!r}", chunk))

            chunk = _make_valid_chunk()
            chunk["text"] = value
            chunk["text_sha256"] = _sha256(value)
            chunk["word_count"] = len(value.split())
            cases.append((f"text={value!r}", chunk))

        for name, chunk in cases:
            with self.subTest(case=name):
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems,
                    msg=f"a chunk with whitespace-only {name} must be rejected "
                        f"because empty means value.strip() == ''",
                )

    def test_rejects_bad_text_sha256(self):
        chunk = _make_valid_chunk()
        chunk["text_sha256"] = "0" * 64
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="a wrong sha256 digest must be rejected",
        )

        chunk = _make_valid_chunk()
        chunk["text_sha256"] = chunk["text_sha256"].upper()
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="text_sha256 must be lowercase hex; an uppercase digest must be rejected",
        )

        chunk = _make_valid_chunk()
        chunk["text_sha256"] = ""
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="an empty text_sha256 must be rejected",
        )

    def test_rejects_bad_id(self):
        bad_ids = [
            "",
            "src:1:001",
            "src:01:1",
            "src:01:0002",
            "src:00:001",
            "other:01:001",
        ]
        for bad_id in bad_ids:
            with self.subTest(bad_id=bad_id):
                chunk = _make_valid_chunk()
                chunk["id"] = bad_id
                problems = chunker.validate_chunk(chunk)
                self.assertTrue(
                    problems,
                    msg=f"id {bad_id!r} does not equal the formula "
                        f"'src:01:001' and must be rejected",
                )

    def test_rejects_invalid_line_range_numbers_and_ordinals(self):
        chunk = _make_valid_chunk()
        chunk["line_start"] = 3
        chunk["line_end"] = 2
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="line_start > line_end must be rejected",
        )

        chunk = _make_valid_chunk()
        chunk["line_start"] = 0
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="line_start < 1 must be rejected",
        )

        chunk = _make_valid_chunk()
        chunk["line_end"] = 0
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="line_end < 1 must be rejected",
        )

        chunk = _make_valid_chunk()
        chunk["section"]["number"] = 0
        chunk["id"] = "src:00:001"
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="section.number < 1 must be rejected",
        )

        chunk = _make_valid_chunk()
        chunk["ordinal"] = 0
        chunk["id"] = "src:01:000"
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="ordinal < 1 must be rejected",
        )

    def test_rejects_wrong_word_count(self):
        chunk = _make_valid_chunk()
        chunk["word_count"] = 2
        self.assertTrue(
            chunker.validate_chunk(chunk),
            msg="word_count different from len(text.split()) must be rejected",
        )

    def test_chunk_text_drops_and_reports_a_chunk_with_empty_source_name(self):
        text = (
            "STORY OF THE DOOR\n"
            "\n"
            "Alice paragraph one.\n"
            "\n"
            "Bob paragraph two.\n"
        )
        chunks, skipped, dropped = chunker.chunk_text(text, "", "src")
        self.assertEqual(
            chunks,
            [],
            msg="chunks with an empty source_name must not be emitted",
        )
        self.assertEqual(
            skipped, [], msg="there is no front matter before the first heading"
        )
        self.assertEqual(
            len(dropped),
            2,
            msg="each dropped chunk must be reported as (id or '?', problems)",
        )
        for entry in dropped:
            with self.subTest(entry=entry):
                self.assertEqual(
                    len(entry), 2, msg="a dropped entry must be (id or '?', problems)"
                )
                dropped_id, problems = entry
                self.assertIn(
                    dropped_id,
                    {"?", "src:01:001", "src:01:002"},
                    msg="dropped id must be the chunk id or '?'",
                )
                self.assertIsInstance(
                    problems, list, msg="dropped problems must be a list of strings"
                )
                self.assertTrue(
                    problems and all(isinstance(p, str) and p for p in problems),
                    msg="dropped problems must be non-empty strings",
                )

    def test_chunk_text_drops_and_reports_chunks_with_whitespace_source_name(self):
        text = (
            "STORY OF THE DOOR\n"
            "\n"
            "Alice paragraph one.\n"
            "\n"
            "Bob paragraph two.\n"
        )
        chunks, skipped, dropped = chunker.chunk_text(text, "   ", "src")
        self.assertEqual(
            chunks,
            [],
            msg="chunks with a whitespace-only source_name must not be emitted",
        )
        self.assertEqual(
            skipped, [], msg="there is no front matter before the first heading"
        )
        self.assertEqual(
            len(dropped),
            2,
            msg="every chunk with a whitespace-only source_name must be dropped",
        )
        self.assertEqual(
            {dropped_id for dropped_id, _problems in dropped},
            {"src:01:001", "src:01:002"},
            msg="dropped entries must keep the non-empty chunk id",
        )
        for entry in dropped:
            with self.subTest(entry=entry):
                self.assertEqual(
                    len(entry), 2, msg="a dropped entry must be (id or '?', problems)"
                )
                _dropped_id, problems = entry
                self.assertIsInstance(
                    problems, list, msg="dropped problems must be a list of strings"
                )
                self.assertTrue(
                    problems and all(isinstance(p, str) and p for p in problems),
                    msg="dropped problems must be non-empty strings",
                )


class CorpusExcerptTests(unittest.TestCase):
    def _chunk_excerpt(self):
        text = EXCERPT_PATH.read_text(encoding="utf-8")
        chunks, skipped, dropped = chunker.chunk_text(
            text, EXCERPT_SOURCE_NAME, "pg43-chapters-1-5"
        )
        return text, chunks, skipped, dropped

    def test_chunk_count_equals_blocks_minus_five_headings(self):
        text, chunks, skipped, dropped = self._chunk_excerpt()
        blocks = _independent_block_count(text)
        self.assertEqual(
            dropped, [], msg="no chunk of the committed excerpt may be dropped"
        )
        self.assertEqual(
            skipped,
            [],
            msg="the excerpt starts at the chapter 1 heading, so it has no front matter",
        )
        self.assertEqual(
            len(chunks),
            blocks - 5,
            msg=f"chunk count must equal the {blocks} blank-line-delimited "
                f"blocks minus the 5 headings = {blocks - 5}; got {len(chunks)}",
        )
        self.assertTrue(
            chunks,
            msg="the excerpt must produce chunks so the per-chunk checks below "
                "are not vacuous",
        )
        for chunk in chunks:
            self.assertEqual(
                chunk["source"],
                EXCERPT_SOURCE_NAME,
                msg="every excerpt chunk must carry the required source name",
            )
            self.assertEqual(
                chunk["source_id"],
                "pg43-chapters-1-5",
                msg="every excerpt chunk must carry source_id pg43-chapters-1-5",
            )

    def test_all_five_headings_are_found_in_order_with_right_titles(self):
        _text, chunks, _skipped, _dropped = self._chunk_excerpt()
        ordered_sections = []
        for chunk in chunks:
            key = (chunk["section"]["number"], chunk["section"]["title"])
            if not ordered_sections or ordered_sections[-1] != key:
                ordered_sections.append(key)
        expected = list(enumerate(EXCERPT_TITLES, 1))
        self.assertEqual(
            ordered_sections,
            expected,
            msg="sections must be numbered 1..5 in file order with the exact "
                "heading titles",
        )

    def test_every_gold_and_near_miss_passage_matches_exactly_one_chunk(self):
        _text, chunks, _skipped, _dropped = self._chunk_excerpt()
        test_set = json.loads(TEST_SET_PATH.read_text(encoding="utf-8"))
        questions = test_set["questions"]
        self.assertTrue(questions, msg="test set must contain questions")
        checked = 0
        for question in questions:
            qid = question.get("id", "?")
            if question.get("answerable"):
                passage = question.get("gold_passage")
                passage_key = "gold_passage"
            else:
                passage = question.get("near_miss_passage")
                passage_key = "near_miss_passage"
            with self.subTest(question=qid, passage=passage_key):
                self.assertIsInstance(
                    passage,
                    dict,
                    msg=f"{qid}: missing {passage_key} object in test-set.json",
                )
                matches = [c for c in chunks if c["text"] == passage["text"]]
                self.assertEqual(
                    len(matches),
                    1,
                    msg=f"{qid}: {passage_key} text must equal exactly one "
                        f"chunk's text; matched {len(matches)}",
                )
                chunk = matches[0]
                self.assertEqual(
                    chunk["section"]["number"],
                    passage["chapter"],
                    msg=f"{qid}: section.number must equal chapter",
                )
                self.assertEqual(
                    chunk["section"]["title"],
                    passage["chapter_title"],
                    msg=f"{qid}: section.title must equal chapter_title",
                )
                self.assertEqual(
                    chunk["ordinal"],
                    passage["paragraph_in_chapter"],
                    msg=f"{qid}: ordinal must equal paragraph_in_chapter",
                )
                self.assertEqual(
                    chunk["line_start"],
                    passage["line_start"],
                    msg=f"{qid}: line_start must match the passage",
                )
                self.assertEqual(
                    chunk["line_end"],
                    passage["line_end"],
                    msg=f"{qid}: line_end must match the passage",
                )
                checked += 1
        self.assertEqual(
            checked,
            len(questions),
            msg="every test-set question must have one checked passage",
        )

    def test_chunk_ids_are_unique(self):
        _text, chunks, _skipped, _dropped = self._chunk_excerpt()
        ids = [c["id"] for c in chunks]
        self.assertTrue(ids, msg="the excerpt must produce chunks")
        duplicates = sorted({item for item in ids if ids.count(item) > 1})
        self.assertEqual(
            len(ids),
            len(set(ids)),
            msg=f"chunk ids must be unique; duplicates: {duplicates!r}",
        )

    def test_every_chunk_validates(self):
        _text, chunks, _skipped, _dropped = self._chunk_excerpt()
        self.assertTrue(chunks, msg="the excerpt must produce chunks")
        for chunk in chunks:
            problems = chunker.validate_chunk(chunk)
            self.assertEqual(
                problems,
                [],
                msg=f"chunk {chunk.get('id')} must validate; problems: {problems!r}",
            )

    def test_two_runs_give_identical_results(self):
        text = EXCERPT_PATH.read_text(encoding="utf-8")
        first = chunker.chunk_text(text, EXCERPT_SOURCE_NAME, "pg43-chapters-1-5")
        second = chunker.chunk_text(text, EXCERPT_SOURCE_NAME, "pg43-chapters-1-5")
        self.assertTrue(
            first[0],
            msg="the excerpt must produce chunks so the equality check is not "
                "vacuous on two empty results",
        )
        self.assertEqual(
            first,
            second,
            msg="chunking the same text twice must give identical results",
        )


class FullBookTests(unittest.TestCase):
    def _chunk_full_book(self):
        text = FULL_BOOK_PATH.read_text(encoding="utf-8")
        chunks, skipped, dropped = chunker.chunk_text(
            text, FULL_BOOK_SOURCE_NAME, "pg43-cleaned-full"
        )
        return text, chunks, skipped, dropped

    def test_front_matter_skipped_and_ten_sections(self):
        _text, chunks, skipped, dropped = self._chunk_full_book()
        self.assertEqual(
            dropped, [], msg="no chunk of the committed full book may be dropped"
        )
        expected_skipped = [(line, line) for line in range(1, 26, 2)]
        self.assertEqual(
            skipped,
            expected_skipped,
            msg="front matter before the first heading must be reported as skipped "
                "paragraphs",
        )
        ordered_sections = []
        for chunk in chunks:
            key = (chunk["section"]["number"], chunk["section"]["title"])
            if not ordered_sections or ordered_sections[-1] != key:
                ordered_sections.append(key)
        expected_sections = list(enumerate(FULL_BOOK_TITLES, 1))
        self.assertEqual(
            ordered_sections,
            expected_sections,
            msg="the full book must yield sections 1..10 in order with the exact "
                "heading titles",
        )

    def test_sections_1_to_5_match_excerpt_chunks(self):
        full_text = FULL_BOOK_PATH.read_text(encoding="utf-8")
        excerpt_text = EXCERPT_PATH.read_text(encoding="utf-8")
        excerpt_chunks, _es, _ed = chunker.chunk_text(
            excerpt_text, EXCERPT_SOURCE_NAME, "pg43-chapters-1-5"
        )
        full_chunks, _fs, _fd = chunker.chunk_text(
            full_text, FULL_BOOK_SOURCE_NAME, "pg43-cleaned-full"
        )
        full_first_five = [
            chunk for chunk in full_chunks if chunk["section"]["number"] <= 5
        ]
        self.assertTrue(
            excerpt_chunks,
            msg="the excerpt must produce chunks so the comparison is not "
                "vacuous on two empty lists",
        )
        self.assertTrue(
            full_first_five,
            msg="the full book's first five sections must produce chunks so the "
                "comparison is not vacuous",
        )

        def triple(chunk):
            return chunk["text"], chunk["section"], chunk["ordinal"]

        self.assertEqual(
            [triple(chunk) for chunk in full_first_five],
            [triple(chunk) for chunk in excerpt_chunks],
            msg="for sections 1-5, the full book's text, section and ordinal "
                "must equal those from the excerpt",
        )
        self.assertEqual(
            len(full_first_five),
            len(excerpt_chunks),
            msg="sections 1-5 of the full book must have the same chunk count as "
                "the excerpt",
        )

    def test_hastie_lanyon_line_is_a_chunk_not_a_heading(self):
        self.assertFalse(
            chunker.is_heading("HASTIE LANYON."),
            msg="'HASTIE LANYON.' ends with a period, so it is not a heading",
        )
        _text, chunks, _skipped, _dropped = self._chunk_full_book()
        matches = [chunk for chunk in chunks if chunk["text"] == "HASTIE LANYON."]
        self.assertEqual(
            len(matches),
            1,
            msg="the line 'HASTIE LANYON.' must appear as exactly one chunk",
        )
        chunk = matches[0]
        self.assertEqual(
            chunk["section"]["number"],
            9,
            msg="'HASTIE LANYON.' belongs to section 9 (DR. LANYON’S NARRATIVE)",
        )
        self.assertEqual(
            chunk["section"]["title"],
            "DR. LANYON’S NARRATIVE",
            msg="'HASTIE LANYON.' must stay in the DR. LANYON’S NARRATIVE section",
        )
        self.assertEqual(
            (chunk["line_start"], chunk["line_end"]),
            (1935, 1935),
            msg="'HASTIE LANYON.' is the one-line paragraph on line 1935",
        )
        self.assertNotIn(
            "HASTIE LANYON.",
            [c["section"]["title"] for c in chunks],
            msg="'HASTIE LANYON.' must not start a section",
        )


class FileErrorTests(unittest.TestCase):
    def test_chunk_file_missing_path_raises_oserror(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist.txt"
            with self.assertRaises(
                OSError,
                msg=f"chunk_file({str(missing)!r}) must raise OSError",
            ):
                chunker.chunk_file(str(missing))

    def test_chunk_file_non_utf8_raises_unicodedecodeerror(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad_path = Path(tmp) / "bad-encoding.txt"
            bad_path.write_bytes(b"\xff\xfe\x00not valid utf-8 \x80")
            with self.assertRaises(
                UnicodeDecodeError,
                msg=f"chunk_file({str(bad_path)!r}) must raise UnicodeDecodeError "
                    f"on non-UTF-8 bytes",
            ):
                chunker.chunk_file(str(bad_path))

    def test_chunk_file_defaults_source_name_and_source_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "file-stem.txt"
            path.write_text(
                "STORY TITLE\n\nOne paragraph here.\n", encoding="utf-8"
            )
            chunks, skipped, dropped = chunker.chunk_file(str(path))
            self.assertEqual(skipped, [], msg="no front matter in this sample")
            self.assertEqual(dropped, [], msg="no valid chunk should be dropped")
            self.assertEqual(
                len(chunks), 1, msg="the sample must yield one chunk"
            )
            self.assertEqual(
                chunks[0]["source_id"],
                "file-stem",
                msg="chunk_file default source_id is the file stem",
            )
            self.assertEqual(
                chunks[0]["source"],
                str(path).replace("\\", "/"),
                msg="chunk_file default source_name is the path with \\ replaced by /",
            )


class CliTests(unittest.TestCase):
    def _write_cli_sample(self, directory):
        path = directory / "cli-sample.txt"
        path.write_text(CLI_SAMPLE_TEXT, encoding="utf-8")
        return path

    def test_out_writes_sorted_jsonl_equal_to_api_with_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self._write_cli_sample(tmp_path)
            out_path = tmp_path / "out.jsonl"
            proc = _run_cli(
                ["--out", str(out_path), "cli-sample.txt"], cwd=tmp_path
            )
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"CLI with --out must exit 0; stderr={proc.stderr!r}",
            )
            self.assertTrue(
                out_path.is_file(), msg="--out must write the JSONL file"
            )
            raw = out_path.read_bytes()
            self.assertNotIn(
                b"\r", raw, msg="the JSONL file must use LF line endings"
            )
            text = raw.decode("utf-8")
            self.assertIn(
                "“quoted”",
                text,
                msg="JSONL must be UTF-8 with ensure_ascii=False (raw non-ASCII text)",
            )
            expected_chunks, expected_skipped, expected_dropped = chunker.chunk_text(
                CLI_SAMPLE_TEXT, "cli-sample.txt", "cli-sample"
            )
            self.assertTrue(
                expected_chunks,
                msg="the CLI sample must produce chunks so the JSONL record "
                    "comparison is not vacuous",
            )
            self.assertEqual(
                expected_dropped,
                [],
                msg="the CLI sample is expected to have no dropped chunks",
            )
            records = _parse_jsonl(text)
            self.assertEqual(
                records,
                expected_chunks,
                msg="JSONL records must equal the API chunk_text records",
            )
            stderr_lines = proc.stderr.splitlines()
            expected_skip_lines = [
                f"SKIP cli-sample.txt lines {start}-{end}: no section"
                for start, end in expected_skipped
            ]
            actual_skip_lines = [
                line for line in stderr_lines if line.startswith("SKIP ")
            ]
            self.assertEqual(
                actual_skip_lines,
                expected_skip_lines,
                msg="each skipped front-matter paragraph must be reported on stderr",
            )
            expected_summary = (
                f"SUMMARY: files=1 chunks={len(expected_chunks)} "
                f"skipped={len(expected_skipped)} dropped={len(expected_dropped)} "
                f"errors=0"
            )
            self.assertTrue(
                stderr_lines, msg="the CLI must print a SUMMARY line on stderr"
            )
            self.assertEqual(
                stderr_lines[-1],
                expected_summary,
                msg="the last stderr line must be the exact SUMMARY line",
            )

    def test_out_two_runs_are_byte_identical_and_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self._write_cli_sample(tmp_path)
            out_path = tmp_path / "out.jsonl"
            sentinel = (
                b"PRE-EXISTING SENTINEL CONTENT - MUST BE OVERWRITTEN\n"
                b"\x00\x01\xffnot jsonl\n"
            )
            out_path.write_bytes(sentinel)
            first_proc = _run_cli(
                ["--out", str(out_path), "cli-sample.txt"], cwd=tmp_path
            )
            self.assertEqual(
                first_proc.returncode,
                0,
                msg=f"first CLI run failed: stderr={first_proc.stderr!r}",
            )
            first_bytes = out_path.read_bytes()
            self.assertTrue(
                first_bytes, msg="the written JSONL file must not be empty"
            )
            self.assertNotIn(
                b"PRE-EXISTING SENTINEL CONTENT",
                first_bytes,
                msg="the sentinel bytes pre-filled in --out must be gone after "
                    "the first run, proving the existing file was overwritten",
            )
            self.assertNotEqual(
                first_bytes,
                sentinel,
                msg="--out must be overwritten, not left with the sentinel content",
            )
            out_path.write_bytes(sentinel)
            second_proc = _run_cli(
                ["--out", str(out_path), "cli-sample.txt"], cwd=tmp_path
            )
            self.assertEqual(
                second_proc.returncode,
                0,
                msg=f"second CLI run failed: stderr={second_proc.stderr!r}",
            )
            second_bytes = out_path.read_bytes()
            self.assertNotIn(
                b"PRE-EXISTING SENTINEL CONTENT",
                second_bytes,
                msg="the sentinel bytes pre-filled in --out must be gone after "
                    "the second run, proving the existing file was overwritten",
            )
            self.assertEqual(
                second_bytes,
                first_bytes,
                msg="two runs on unchanged input must give byte-identical output "
                    "and overwrite an existing --out file",
            )

    def test_show_5_prints_five_rendered_chunks_without_writing_jsonl(self):
        show_text = _make_show_text()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "show-input.txt").write_text(show_text, encoding="utf-8")
            before = sorted(path.name for path in tmp_path.iterdir())
            proc = _run_cli(["--show", "5", "show-input.txt"], cwd=tmp_path)
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"--show 5 must exit 0; stderr={proc.stderr!r}",
            )
            after = sorted(path.name for path in tmp_path.iterdir())
            self.assertEqual(
                after,
                before,
                msg="--show without --out must not write any file (no JSONL)",
            )
            chunks, skipped, dropped = chunker.chunk_text(
                show_text, "show-input.txt", "show-input"
            )
            self.assertEqual(skipped, [], msg="the show sample has no front matter")
            self.assertEqual(dropped, [], msg="the show sample has no dropped chunks")
            self.assertEqual(
                len(chunks),
                12,
                msg=f"the show sample is expected to yield 12 chunks, got {len(chunks)}",
            )
            expected_selected = [
                chunks[index * len(chunks) // 5] for index in range(5)
            ]
            blocks = proc.stdout.rstrip("\n").split("\n\n")
            self.assertEqual(
                len(blocks),
                5,
                msg=f"--show 5 must print 5 chunks; stdout={proc.stdout!r}",
            )
            for index, (block, chunk) in enumerate(
                zip(blocks, expected_selected)
            ):
                expected_first_line = (
                    f"--- chunk {chunk['id']} | source: {chunk['source']} | "
                    f"section: {chunk['section']['number']} "
                    f"{chunk['section']['title']} | paragraph {chunk['ordinal']} | "
                    f"lines {chunk['line_start']}-{chunk['line_end']} | "
                    f"{chunk['word_count']} words"
                )
                expected_block = expected_first_line + "\n" + chunk["text"]
                self.assertEqual(
                    block,
                    expected_block,
                    msg=f"rendered chunk {index} must use the exact render_chunk "
                        f"format and selection index i*len(chunks)//5",
                )
            stderr_lines = proc.stderr.splitlines()
            self.assertTrue(
                stderr_lines, msg="successful --show parse must print a SUMMARY line"
            )
            expected_summary = (
                f"SUMMARY: files=1 chunks={len(chunks)} skipped=0 dropped=0 errors=0"
            )
            self.assertEqual(
                stderr_lines[-1],
                expected_summary,
                msg="the last stderr line of a successful parse must be SUMMARY",
            )

    def test_missing_input_file_among_good_ones_logs_error_and_continues(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "good-one.txt").write_text(
                GOOD_ONE_TEXT, encoding="utf-8"
            )
            (tmp_path / "good-two.txt").write_text(
                GOOD_TWO_TEXT, encoding="utf-8"
            )
            out_path = tmp_path / "out.jsonl"
            proc = _run_cli(
                [
                    "--out",
                    str(out_path),
                    "good-one.txt",
                    "missing-file.txt",
                    "good-two.txt",
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                1,
                msg=f"a missing input file must make exit status 1; "
                    f"stderr={proc.stderr!r}",
            )
            stderr_lines = proc.stderr.splitlines()
            error_lines = [
                line for line in stderr_lines if line.startswith("ERROR ")
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"expected one ERROR line on stderr, got {error_lines!r}",
            )
            self.assertTrue(
                error_lines[0].startswith("ERROR missing-file.txt:"),
                msg=f"expected 'ERROR missing-file.txt: <reason>', "
                    f"got {error_lines[0]!r}",
            )
            self.assertTrue(
                error_lines[0][len("ERROR missing-file.txt:"):].strip(),
                msg="the ERROR line must include a reason",
            )
            expected_one, _s1, _d1 = chunker.chunk_text(
                GOOD_ONE_TEXT, "good-one.txt", "good-one"
            )
            expected_two, _s2, _d2 = chunker.chunk_text(
                GOOD_TWO_TEXT, "good-two.txt", "good-two"
            )
            self.assertTrue(
                expected_one,
                msg="good-one.txt must produce chunks so the records comparison "
                    "is not vacuous",
            )
            self.assertTrue(
                expected_two,
                msg="good-two.txt must produce chunks so the records comparison "
                    "is not vacuous",
            )
            self.assertTrue(
                out_path.is_file(),
                msg="the good files' chunks must still be written to --out",
            )
            records = _parse_jsonl(out_path.read_bytes())
            self.assertEqual(
                records,
                expected_one + expected_two,
                msg="the good files' chunks must still be written despite the "
                    "missing input error",
            )
            self.assertTrue(
                stderr_lines,
                msg="the CLI must print a SUMMARY line on stderr",
            )
            summary_match = re.fullmatch(
                r"SUMMARY: files=(\d+) chunks=(\d+) skipped=(\d+) "
                r"dropped=(\d+) errors=(\d+)",
                stderr_lines[-1],
            )
            self.assertIsNotNone(
                summary_match,
                msg=f"last stderr line must be SUMMARY, got {stderr_lines[-1]!r}",
            )
            self.assertEqual(
                int(summary_match.group(1)),
                3,
                msg="SUMMARY files must count all input files including the "
                    "unreadable one",
            )
            self.assertEqual(
                int(summary_match.group(2)),
                len(expected_one) + len(expected_two),
                msg="SUMMARY chunks must count the good files' chunks",
            )
            self.assertEqual(
                int(summary_match.group(3)),
                0,
                msg="SUMMARY skipped must be 0 for these files with no front matter",
            )
            self.assertEqual(
                int(summary_match.group(4)),
                0,
                msg="SUMMARY dropped must be 0 for this run",
            )
            self.assertEqual(
                int(summary_match.group(5)),
                1,
                msg="SUMMARY errors must be 1 for the missing input file",
            )

    def test_duplicate_source_id_two_files_exit_2_and_write_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "d1").mkdir()
            (tmp_path / "d2").mkdir()
            (tmp_path / "d1" / "dupe.txt").write_text(
                GOOD_ONE_TEXT, encoding="utf-8"
            )
            (tmp_path / "d2" / "dupe.txt").write_text(
                GOOD_TWO_TEXT, encoding="utf-8"
            )
            out_path = tmp_path / "out.jsonl"
            proc = _run_cli(
                ["--out", str(out_path), "d1/dupe.txt", "d2/dupe.txt"],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"two files with the same source_id are a usage error (exit 2); "
                    f"stderr={proc.stderr!r}",
            )
            self.assertFalse(
                out_path.exists(),
                msg="a duplicate-source_id usage error must write nothing to --out",
            )
            self.assertEqual(
                proc.stdout,
                "",
                msg="a duplicate-source_id usage error must print no JSONL to stdout",
            )
            self.assertTrue(
                proc.stderr.strip(),
                msg="a usage error must print a usage message on stderr",
            )

    def test_no_arguments_exit_2_with_usage(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            before = sorted(path.name for path in tmp_path.iterdir())
            proc = _run_cli([], cwd=tmp_path)
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"no arguments must be a usage error (exit 2); "
                    f"stderr={proc.stderr!r}",
            )
            self.assertTrue(
                proc.stderr.strip(),
                msg="no arguments must print a usage message on stderr",
            )
            self.assertEqual(
                proc.stdout,
                "",
                msg="no arguments must write nothing to stdout",
            )
            after = sorted(path.name for path in tmp_path.iterdir())
            self.assertEqual(
                after,
                before,
                msg="no arguments must write nothing to the filesystem",
            )

    def test_source_id_with_two_files_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "one.txt").write_text(GOOD_ONE_TEXT, encoding="utf-8")
            (tmp_path / "two.txt").write_text(GOOD_TWO_TEXT, encoding="utf-8")
            out_path = tmp_path / "out.jsonl"
            proc = _run_cli(
                [
                    "--out",
                    str(out_path),
                    "--source-id",
                    "custom",
                    "one.txt",
                    "two.txt",
                ],
                cwd=tmp_path,
            )
            self.assertEqual(
                proc.returncode,
                2,
                msg=f"--source-id with two files is a usage error (exit 2); "
                    f"stderr={proc.stderr!r}",
            )
            self.assertFalse(
                out_path.exists(),
                msg="--source-id with two files must write nothing",
            )
            self.assertEqual(
                proc.stdout,
                "",
                msg="--source-id with two files must print nothing to stdout",
            )
            self.assertTrue(
                proc.stderr.strip(),
                msg="--source-id with two files must print a usage message on stderr",
            )

    def test_show_larger_than_chunk_count_prints_every_chunk_once_in_order(self):
        show_text = _make_show_text()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "show-input.txt").write_text(show_text, encoding="utf-8")
            proc = _run_cli(["--show", "100", "show-input.txt"], cwd=tmp_path)
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"--show 100 must exit 0; stderr={proc.stderr!r}",
            )
            chunks, skipped, dropped = chunker.chunk_text(
                show_text, "show-input.txt", "show-input"
            )
            self.assertEqual(skipped, [], msg="the show sample has no front matter")
            self.assertEqual(dropped, [], msg="the show sample has no dropped chunks")
            self.assertEqual(
                len(chunks),
                12,
                msg=f"the show sample is expected to yield 12 chunks, got {len(chunks)}",
            )
            blocks = proc.stdout.rstrip("\n").split("\n\n")
            self.assertEqual(
                len(blocks),
                len(chunks),
                msg="--show N with N greater than the chunk count must print "
                    "exactly one block per chunk",
            )
            expected_blocks = []
            for chunk in chunks:
                header = (
                    f"--- chunk {chunk['id']} | source: {chunk['source']} | "
                    f"section: {chunk['section']['number']} "
                    f"{chunk['section']['title']} | paragraph {chunk['ordinal']} | "
                    f"lines {chunk['line_start']}-{chunk['line_end']} | "
                    f"{chunk['word_count']} words"
                )
                expected_blocks.append(header + "\n" + chunk["text"])
            self.assertEqual(
                blocks,
                expected_blocks,
                msg="--show N with N greater than the chunk count must print every "
                    "chunk once, in order",
            )
            stderr_lines = proc.stderr.splitlines()
            expected_summary = (
                f"SUMMARY: files=1 chunks={len(chunks)} skipped=0 dropped=0 errors=0"
            )
            self.assertTrue(
                stderr_lines, msg="successful --show parse must print a SUMMARY line"
            )
            self.assertEqual(
                stderr_lines[-1],
                expected_summary,
                msg="the last stderr line of a successful parse must be SUMMARY",
            )

    def test_cli_whitespace_source_id_drops_every_chunk_with_formatted_drop_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "drop-sample.txt").write_text(
                GOOD_ONE_TEXT, encoding="utf-8"
            )
            proc = _run_cli(
                ["--source-id", "   ", "drop-sample.txt"], cwd=tmp_path
            )
            self.assertEqual(
                proc.returncode,
                1,
                msg=f"dropped chunks must make exit status 1; stderr={proc.stderr!r}",
            )
            self.assertEqual(
                proc.stdout,
                "",
                msg="when every chunk is dropped nothing may be printed as JSONL",
            )
            expected_chunks, expected_skipped, expected_dropped = chunker.chunk_text(
                GOOD_ONE_TEXT, "drop-sample.txt", "   "
            )
            self.assertEqual(
                expected_chunks,
                [],
                msg="a whitespace-only source_id must cause every chunk to drop",
            )
            self.assertEqual(
                expected_skipped,
                [],
                msg="there is no front matter before the first heading",
            )
            self.assertEqual(
                len(expected_dropped),
                2,
                msg="both chunks must be reported as dropped",
            )
            stderr_lines = proc.stderr.splitlines()
            drop_lines = [
                line for line in stderr_lines if line.startswith("DROP ")
            ]
            expected_drop_lines = [
                f"DROP {drop_id}: {'; '.join(problems)}"
                for drop_id, problems in expected_dropped
            ]
            self.assertEqual(
                drop_lines,
                expected_drop_lines,
                msg="DROP lines must be 'DROP <id or ?>: <problems>' with "
                    "problems joined by '; '",
            )
            for drop_line, (drop_id, problems) in zip(
                drop_lines, expected_dropped
            ):
                with self.subTest(drop_line=drop_line):
                    self.assertTrue(
                        drop_id == "?" or (isinstance(drop_id, str) and drop_id),
                        msg="a dropped id must be a non-empty string or '?'",
                    )
                    self.assertTrue(
                        problems
                        and all(isinstance(p, str) and p for p in problems),
                        msg="dropped problems must be non-empty strings",
                    )
            expected_summary = (
                f"SUMMARY: files=1 chunks=0 skipped=0 "
                f"dropped={len(expected_dropped)} errors=0"
            )
            self.assertTrue(
                stderr_lines, msg="the CLI must print a SUMMARY line on stderr"
            )
            self.assertEqual(
                stderr_lines[-1],
                expected_summary,
                msg="the last stderr line must be the SUMMARY line counting drops",
            )

    def test_drop_line_format_joins_problems_with_semicolon_and_uses_question_mark(self):
        captured_stderr = io.StringIO()
        captured_stdout = io.StringIO()
        with mock.patch.object(
            chunker,
            "chunk_file",
            return_value=(
                [],
                [],
                [("?", ["first problem", "second problem"])],
            ),
        ):
            with contextlib.redirect_stderr(
                captured_stderr
            ), contextlib.redirect_stdout(captured_stdout):
                status = chunker.main(["sample.txt"])
        self.assertEqual(
            status, 1, msg="a dropped chunk must make the CLI return exit status 1"
        )
        self.assertEqual(
            captured_stdout.getvalue(),
            "",
            msg="when there are no valid chunks nothing may be written to stdout",
        )
        self.assertEqual(
            captured_stderr.getvalue().splitlines(),
            [
                "DROP ?: first problem; second problem",
                "SUMMARY: files=1 chunks=0 skipped=0 dropped=1 errors=0",
            ],
            msg="a non-string/empty id must be printed as '?' and problems must be "
                "joined with '; '",
        )

    def test_summary_counts_full_book_skips_and_unreadable_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            out_path = tmp_path / "full.jsonl"
            proc = _run_cli(
                [
                    "--out",
                    str(out_path),
                    FULL_BOOK_SOURCE_NAME,
                    "missing-full-book.txt",
                ],
                cwd=REPO_ROOT,
            )
            self.assertEqual(
                proc.returncode,
                1,
                msg=f"an unreadable input file must make exit status 1; "
                    f"stderr={proc.stderr!r}",
            )
            full_text = FULL_BOOK_PATH.read_text(encoding="utf-8")
            expected_chunks, expected_skipped, expected_dropped = chunker.chunk_text(
                full_text, FULL_BOOK_SOURCE_NAME, "pg43-cleaned-full"
            )
            self.assertTrue(
                expected_chunks,
                msg="the full book must produce chunks so the SUMMARY check is "
                    "not vacuous",
            )
            self.assertEqual(
                expected_dropped,
                [],
                msg="no chunk of the committed full book may be dropped",
            )
            self.assertTrue(
                expected_skipped,
                msg="the full book has front-matter paragraphs that must be skipped",
            )
            stderr_lines = proc.stderr.splitlines()
            skip_lines = [
                line for line in stderr_lines if line.startswith("SKIP ")
            ]
            self.assertEqual(
                len(skip_lines),
                len(expected_skipped),
                msg="there must be one SKIP line per skipped paragraph",
            )
            error_lines = [
                line for line in stderr_lines if line.startswith("ERROR ")
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"expected one ERROR line for the unreadable file, got "
                    f"{error_lines!r}",
            )
            self.assertTrue(
                error_lines[0].startswith("ERROR missing-full-book.txt:"),
                msg=f"expected 'ERROR missing-full-book.txt: <reason>', got "
                    f"{error_lines[0]!r}",
            )
            expected_summary = (
                f"SUMMARY: files=2 chunks={len(expected_chunks)} "
                f"skipped={len(skip_lines)} dropped=0 errors=1"
            )
            self.assertEqual(
                stderr_lines[-1],
                expected_summary,
                msg="SUMMARY files must count all input files (including the "
                    "unreadable one), skipped must equal the number of SKIP lines "
                    "(skipped paragraphs), and errors must count unreadable files",
            )

    def test_out_into_missing_parent_directory_prints_error_and_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self._write_cli_sample(tmp_path)
            out_path = tmp_path / "missing-parent" / "out.jsonl"
            proc = _run_cli(
                ["--out", str(out_path), "cli-sample.txt"], cwd=tmp_path
            )
            self.assertEqual(
                proc.returncode,
                1,
                msg=f"failure to write --out must exit 1; stderr={proc.stderr!r}",
            )
            self.assertFalse(
                out_path.exists(),
                msg="--out into a missing parent directory must not create the file",
            )
            self.assertFalse(
                out_path.parent.exists(),
                msg="the CLI must not create missing parent directories of --out",
            )
            self.assertEqual(
                proc.stdout,
                "",
                msg="--out mode must not print JSONL to stdout",
            )
            stderr_lines = proc.stderr.splitlines()
            error_lines = [
                line for line in stderr_lines if line.startswith("ERROR ")
            ]
            self.assertEqual(
                len(error_lines),
                1,
                msg=f"expected one ERROR line for the failed --out write, got "
                    f"{error_lines!r}",
            )
            expected_prefix = f"ERROR {out_path}:"
            self.assertTrue(
                error_lines[0].startswith(expected_prefix),
                msg=f"expected '{expected_prefix} <reason>', got {error_lines[0]!r}",
            )
            self.assertTrue(
                error_lines[0][len(expected_prefix):].strip(),
                msg="the ERROR line must include a reason",
            )
            expected_chunks, expected_skipped, expected_dropped = chunker.chunk_text(
                CLI_SAMPLE_TEXT, "cli-sample.txt", "cli-sample"
            )
            self.assertTrue(
                expected_chunks,
                msg="the CLI sample must produce chunks so the SUMMARY check is "
                    "not vacuous",
            )
            expected_summary = (
                f"SUMMARY: files=1 chunks={len(expected_chunks)} "
                f"skipped={len(expected_skipped)} dropped={len(expected_dropped)} "
                f"errors=0"
            )
            self.assertTrue(
                stderr_lines, msg="the CLI must print a SUMMARY line on stderr"
            )
            self.assertEqual(
                stderr_lines[-1],
                expected_summary,
                msg="a failed --out write must not change the SUMMARY counts",
            )


class CommittedOutputTests(unittest.TestCase):
    def test_committed_output_equals_cli_regeneration(self):
        self.assertTrue(
            COMMITTED_OUTPUT.is_file(),
            msg=f"committed output file is missing: {COMMITTED_OUTPUT}",
        )
        with tempfile.TemporaryDirectory() as tmp:
            regenerated = Path(tmp) / "pg43-chapters-1-5.chunks.jsonl"
            proc = _run_cli(
                ["--out", str(regenerated), EXCERPT_SOURCE_NAME],
                cwd=REPO_ROOT,
            )
            self.assertEqual(
                proc.returncode,
                0,
                msg=f"CLI regeneration of the committed output failed: "
                    f"stderr={proc.stderr!r}",
            )
            self.assertTrue(
                regenerated.is_file(),
                msg="CLI regeneration did not create the --out file",
            )
            committed_bytes = COMMITTED_OUTPUT.read_bytes()
            regenerated_bytes = regenerated.read_bytes()
            self.assertTrue(
                committed_bytes,
                msg="the committed output must not be empty so the byte "
                    "comparison is not vacuous",
            )
            self.assertTrue(
                regenerated_bytes,
                msg="the regenerated output must not be empty so the byte "
                    "comparison is not vacuous",
            )
            self.assertEqual(
                regenerated_bytes,
                committed_bytes,
                msg="regenerated JSONL must be byte-identical to the committed "
                    "output lab-01-document-assistant/chunker/output/"
                    "pg43-chapters-1-5.chunks.jsonl",
            )


if __name__ == "__main__":
    unittest.main()
