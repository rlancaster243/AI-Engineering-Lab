"""Unit tests for provenance_scan.py, the independent PO-4 oracle.

These tests use synthetic JSONL strings and temporary files only; they never
read chunker.py, the generated chunk output, or the corpus.
"""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CHUNKER_DIR = Path(__file__).resolve().parent.parent
if str(CHUNKER_DIR) not in sys.path:
    sys.path.insert(0, str(CHUNKER_DIR))

import provenance_scan  # noqa: E402

SCANNER_PATH = CHUNKER_DIR / "provenance_scan.py"

SOURCE_ID = "doc-a"
SOURCE = "corpus/doc-a.txt"


def make_chunk(
    source_id=SOURCE_ID,
    source=SOURCE,
    number=1,
    title="CHAPTER I",
    ordinal=1,
    line_start=10,
    line_end=11,
    text="Alpha beta\ngamma delta",
):
    """Build one valid synthetic chunk with a matching id, hash and word count."""
    return {
        "id": f"{source_id}:{number:02d}:{ordinal:03d}",
        "source_id": source_id,
        "source": source,
        "section": {"number": number, "title": title},
        "ordinal": ordinal,
        "line_start": line_start,
        "line_end": line_end,
        "text": text,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "word_count": len(text.split()),
    }


def jsonl_lines(*entries):
    """Turn dict/list entries into JSON text and keep string entries verbatim."""
    lines = []
    for entry in entries:
        if isinstance(entry, (dict, list)):
            lines.append(json.dumps(entry, ensure_ascii=False))
        else:
            lines.append(entry)
    return lines


def jsonl_text(*entries):
    return "\n".join(jsonl_lines(*entries)) + "\n"


class ScannerTestCase(unittest.TestCase):
    def assert_problem_at(self, problems, line, fragment):
        matches = [
            (ln, msg)
            for ln, msg in problems
            if ln == line and fragment.lower() in msg.lower()
        ]
        self.assertTrue(
            matches,
            f"expected a problem at line {line} containing {fragment!r}; "
            f"got {problems!r}",
        )

    def assert_cases(self, cases):
        self.assertTrue(cases, "test case table must not be empty")
        return cases

    def assert_single_problem(self, chunk, line, fragment):
        records, problems = provenance_scan.scan_lines(jsonl_lines(chunk))
        self.assertEqual(records, 1)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, line, fragment)
        return problems


class ScanLinesValidTests(ScannerTestCase):
    def test_valid_two_section_file_has_zero_problems(self):
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1, line_start=1, line_end=1, text="One."),
            make_chunk(number=1, ordinal=2, line_start=3, line_end=4, text="Two two."),
            make_chunk(number=2, ordinal=1, line_start=6, line_end=6, text="Three."),
            make_chunk(number=2, ordinal=2, line_start=8, line_end=9, text="Four four."),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 4)
        self.assertEqual(problems, [])

    def test_extra_keys_are_allowed(self):
        chunk = make_chunk()
        chunk["extra_record_key"] = {"anything": [1, 2, 3]}
        chunk["section"]["extra_section_key"] = "allowed"
        records, problems = provenance_scan.scan_lines(jsonl_lines(chunk))
        self.assertEqual(records, 1)
        self.assertEqual(problems, [])

    def test_page_key_may_be_present_or_absent(self):
        with_page = make_chunk(ordinal=1)
        with_page["page"] = 7
        without_page = make_chunk(ordinal=2)
        self.assertIn("page", with_page)
        self.assertNotIn("page", without_page)
        records, problems = provenance_scan.scan_lines(
            jsonl_lines(with_page, without_page)
        )
        self.assertEqual(records, 2)
        self.assertEqual(problems, [])

    def test_sequences_are_tracked_per_source_id(self):
        lines = jsonl_lines(
            make_chunk(source_id="a", number=1, ordinal=1),
            make_chunk(source_id="b", number=1, ordinal=1),
            make_chunk(source_id="a", number=2, ordinal=1),
            make_chunk(source_id="b", number=1, ordinal=2),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 4)
        self.assertEqual(problems, [])


class LineDefectTests(ScannerTestCase):
    def test_blank_lines_are_problems_at_their_line_numbers(self):
        lines = jsonl_lines(
            "",
            make_chunk(ordinal=1),
            "   \t",
            make_chunk(ordinal=2),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 2)
        self.assertEqual([ln for ln, _ in problems], [1, 3])
        for _, message in problems:
            self.assertIn("blank", message.lower())

    def test_non_json_line_is_a_problem(self):
        lines = jsonl_lines(
            make_chunk(ordinal=1),
            "this is not json",
            make_chunk(ordinal=2),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 3)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, 2, "json")

    def test_json_array_is_not_a_record_object(self):
        lines = jsonl_lines(make_chunk(ordinal=1), [1, 2, 3], make_chunk(ordinal=2))
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 3)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, 2, "object")

    def test_empty_input_reports_problem_at_line_zero(self):
        records, problems = provenance_scan.scan_lines([])
        self.assertEqual(records, 0)
        self.assertEqual(len(problems), 1, problems)
        line, message = problems[0]
        self.assertEqual(line, 0)
        self.assertIn("empty", message.lower())

    def test_blank_lines_only_input_reports_zero_records_too(self):
        records, problems = provenance_scan.scan_lines(["", "   "])
        self.assertEqual(records, 0)
        positive_lines = [ln for ln, _ in problems if ln > 0]
        self.assertEqual(positive_lines, [1, 2])
        self.assertIn(0, [ln for ln, _ in problems])


class RecordDefectTests(ScannerTestCase):
    def test_missing_each_record_key_in_turn(self):
        keys = (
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
        for key in self.assert_cases(keys):
            with self.subTest(key=key):
                chunk = make_chunk()
                del chunk[key]
                records, problems = provenance_scan.scan_lines(jsonl_lines(chunk))
                self.assertEqual(records, 1)
                self.assertEqual(len(problems), 1, problems)
                line, message = problems[0]
                self.assertEqual(line, 1)
                self.assertIn("missing", message.lower())
                self.assertIn(key, message)

    def test_missing_each_section_key_in_turn(self):
        cases = ("number", "title")
        for subkey in self.assert_cases(cases):
            with self.subTest(subkey=subkey):
                chunk = make_chunk()
                del chunk["section"][subkey]
                records, problems = provenance_scan.scan_lines(jsonl_lines(chunk))
                self.assertEqual(records, 1)
                self.assertEqual(len(problems), 1, problems)
                line, message = problems[0]
                self.assertEqual(line, 1)
                self.assertIn("missing", message.lower())
                self.assertIn(subkey, message)

    def test_wrong_types(self):
        cases = (
            ("id", lambda c: c.__setitem__("id", 123), "id"),
            ("source_id", lambda c: c.__setitem__("source_id", 123), "source_id"),
            ("source", lambda c: c.__setitem__("source", ["x"]), "source"),
            ("section", lambda c: c.__setitem__("section", "not an object"), "section"),
            (
                "section.number",
                lambda c: c["section"].__setitem__("number", "1"),
                "number",
            ),
            (
                "section.title",
                lambda c: c["section"].__setitem__("title", 42),
                "title",
            ),
            ("ordinal", lambda c: c.__setitem__("ordinal", "1"), "ordinal"),
            ("line_start", lambda c: c.__setitem__("line_start", "1"), "line_start"),
            ("line_end", lambda c: c.__setitem__("line_end", None), "line_end"),
            ("text", lambda c: c.__setitem__("text", 123), "text"),
            ("text_sha256", lambda c: c.__setitem__("text_sha256", 123), "text_sha256"),
            ("word_count", lambda c: c.__setitem__("word_count", "3"), "word_count"),
        )
        for label, mutate, fragment in self.assert_cases(cases):
            with self.subTest(field=label):
                chunk = make_chunk()
                mutate(chunk)
                problems = self.assert_single_problem(chunk, 1, fragment)
                self.assertNotIn("bool", problems[0][1].lower())

    def test_bool_is_rejected_where_int_is_required(self):
        cases = (
            (
                "section.number",
                lambda c: c["section"].__setitem__("number", True),
                "section.number",
            ),
            ("ordinal", lambda c: c.__setitem__("ordinal", True), "ordinal"),
            ("line_start", lambda c: c.__setitem__("line_start", True), "line_start"),
            ("line_end", lambda c: c.__setitem__("line_end", True), "line_end"),
            ("word_count", lambda c: c.__setitem__("word_count", True), "word_count"),
        )
        for label, mutate, fragment in self.assert_cases(cases):
            with self.subTest(field=label):
                if label == "word_count":
                    chunk = make_chunk(text="word")
                elif label == "line_end":
                    chunk = make_chunk(line_start=1, line_end=1)
                else:
                    chunk = make_chunk()
                mutate(chunk)
                problems = self.assert_single_problem(chunk, 1, fragment)
                self.assertIn("bool", problems[0][1].lower())

    def test_empty_required_strings(self):
        cases = (
            ("source_id", lambda c: c.__setitem__("source_id", ""), "source_id"),
            ("source", lambda c: c.__setitem__("source", ""), "source"),
            ("title", lambda c: c["section"].__setitem__("title", ""), "title"),
        )
        for label, mutate, fragment in self.assert_cases(cases):
            with self.subTest(field=label):
                chunk = make_chunk()
                mutate(chunk)
                problems = self.assert_single_problem(chunk, 1, fragment)
                self.assertIn("empty", problems[0][1].lower())

        chunk = make_chunk()
        chunk["text"] = ""
        chunk["text_sha256"] = hashlib.sha256(b"").hexdigest()
        chunk["word_count"] = 0
        problems = self.assert_single_problem(chunk, 1, "text")
        self.assertIn("empty", problems[0][1].lower())

    def test_whitespace_only_required_strings(self):
        cases = (
            ("source_id", lambda c: c.__setitem__("source_id", "   "), "source_id"),
            ("source", lambda c: c.__setitem__("source", " \t "), "source"),
            ("title", lambda c: c["section"].__setitem__("title", "   "), "title"),
            ("text", lambda c: c.__setitem__("text", "  \n\t "), "text"),
        )
        for label, mutate, fragment in self.assert_cases(cases):
            with self.subTest(field=label):
                chunk = make_chunk()
                mutate(chunk)
                if label == "text":
                    chunk["text_sha256"] = hashlib.sha256(
                        chunk["text"].encode("utf-8")
                    ).hexdigest()
                    chunk["word_count"] = len(chunk["text"].split())
                problems = self.assert_single_problem(chunk, 1, fragment)
                self.assertIn("empty", problems[0][1].lower())

    def test_section_number_zero(self):
        problems = self.assert_single_problem(
            make_chunk(number=0), 1, "section.number"
        )
        self.assertIn(">= 1", problems[0][1])

    def test_ordinal_zero(self):
        problems = self.assert_single_problem(make_chunk(ordinal=0), 1, "ordinal")
        self.assertIn(">= 1", problems[0][1])

    def test_line_numbers_must_be_at_least_one(self):
        self.assert_single_problem(make_chunk(line_start=0, line_end=5), 1, "line_start")
        self.assert_single_problem(make_chunk(line_start=1, line_end=0), 1, "line_end")

    def test_line_start_after_line_end(self):
        problems = self.assert_single_problem(
            make_chunk(line_start=20, line_end=10), 1, "line_start"
        )
        self.assertIn("<= line_end", problems[0][1])

    def test_bad_text_sha256(self):
        chunk = make_chunk()
        chunk["text_sha256"] = "0" * 64
        self.assert_single_problem(chunk, 1, "text_sha256")

    def test_uppercase_text_sha256_is_rejected(self):
        chunk = make_chunk()
        original = chunk["text_sha256"]
        self.assertNotEqual(original.upper(), original)
        chunk["text_sha256"] = original.upper()
        self.assert_single_problem(chunk, 1, "text_sha256")

    def test_bad_word_count(self):
        chunk = make_chunk()
        chunk["word_count"] += 1
        self.assert_single_problem(chunk, 1, "word_count")

    def test_id_not_matching_formula(self):
        chunk = make_chunk()
        chunk["id"] = "doc-a:01:999"
        problems = self.assert_single_problem(chunk, 1, "formula")
        self.assertIn("id", problems[0][1])


class CrossRecordDefectTests(ScannerTestCase):
    def test_duplicate_id_and_repeated_ordinal_reported_on_second_record(self):
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1, text="One."),
            make_chunk(number=1, ordinal=1, text="Two."),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 2)
        self.assertTrue(problems)
        self.assertFalse([ln for ln, _ in problems if ln == 1])
        self.assert_problem_at(problems, 2, "duplicate id")
        self.assert_problem_at(problems, 2, "ordinal")

    def test_first_section_number_may_be_greater_than_one(self):
        lines = jsonl_lines(
            make_chunk(number=2, ordinal=1),
            make_chunk(number=2, ordinal=2),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 2)
        self.assertEqual(problems, [])

    def test_section_number_gap_is_allowed(self):
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1),
            make_chunk(number=3, ordinal=1),
            make_chunk(number=3, ordinal=2),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 3)
        self.assertEqual(problems, [])

    def test_section_numbers_going_backwards(self):
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1),
            make_chunk(number=2, ordinal=1),
            make_chunk(number=1, ordinal=2),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 3)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, 3, "backwards")

    def test_section_numbers_going_back_from_three_to_two(self):
        lines = jsonl_lines(
            make_chunk(number=3, ordinal=1),
            make_chunk(number=2, ordinal=1),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 2)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, 2, "backwards")

    def test_ordinal_gap(self):
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1),
            make_chunk(number=1, ordinal=3),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 2)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, 2, "ordinal")

    def test_ordinal_must_start_at_one(self):
        records, problems = provenance_scan.scan_lines(
            jsonl_lines(make_chunk(number=1, ordinal=2))
        )
        self.assertEqual(records, 1)
        self.assertEqual(len(problems), 1, problems)
        self.assert_problem_at(problems, 1, "ordinal")

    def test_resync_after_gap_and_out_of_order(self):
        # Clarification 6: four values 1, 4, 2, 3 resynchronize on each
        # record just seen. Line 2 is a gap (expected 2, got 4), line 3 is
        # out of order (expected 5, got 2), and line 4 (ordinal 3 after the
        # resync to 3) is fine.
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1, text="One."),
            make_chunk(number=1, ordinal=4, text="Two."),
            make_chunk(number=1, ordinal=2, text="Three."),
            make_chunk(number=1, ordinal=3, text="Four."),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 4)
        self.assertEqual([ln for ln, _ in problems], [2, 3], problems)
        self.assert_problem_at(problems, 2, "gap")
        self.assert_problem_at(problems, 3, "ordinal")

    def test_repeat_resyncs_on_the_repeated_ordinal(self):
        # Clarification 6: 1, 2, 2, 3 reports the repeat on line 3 (along
        # with the duplicate id the repeated ordinal entails); the scanner
        # then expects 3, so line 4 is fine.
        lines = jsonl_lines(
            make_chunk(number=1, ordinal=1, text="One."),
            make_chunk(number=1, ordinal=2, text="Two."),
            make_chunk(number=1, ordinal=2, text="Three."),
            make_chunk(number=1, ordinal=3, text="Four."),
        )
        records, problems = provenance_scan.scan_lines(lines)
        self.assertEqual(records, 4)
        self.assertEqual([ln for ln, _ in problems], [3, 3], problems)
        self.assert_problem_at(problems, 3, "ordinal")
        self.assert_problem_at(problems, 3, "duplicate id")
        self.assertFalse([ln for ln, _ in problems if ln != 3])


class MainCliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SCANNER_PATH), *[str(a) for a in args]],
            capture_output=True,
            text=True,
            check=False,
        )

    def test_valid_file_exit_zero_and_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "valid.jsonl"
            path.write_text(
                jsonl_text(
                    make_chunk(number=1, ordinal=1, text="One."),
                    make_chunk(number=2, ordinal=1, text="Two."),
                ),
                encoding="utf-8",
            )
            result = self.run_cli(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("FAIL ", result.stdout)
            self.assertEqual(
                result.stdout.strip(),
                "SUMMARY: 2 chunks, 0 provenance problems",
            )

    def test_bad_file_exit_one_with_fail_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            first = make_chunk(number=1, ordinal=1, text="One.")
            second = make_chunk(number=1, ordinal=2, text="Two.")
            second["word_count"] += 1
            third = make_chunk(number=1, ordinal=3, text="Three.")
            third["text_sha256"] = "0" * 64
            path.write_text(jsonl_text(first, second, third), encoding="utf-8")

            result = self.run_cli(path)
            self.assertEqual(result.returncode, 1, result.stderr)
            lines = result.stdout.splitlines()
            self.assertGreaterEqual(len(lines), 3, result.stdout)
            fail_lines = [line for line in lines if line.startswith("FAIL ")]
            self.assertEqual(len(fail_lines), 2, result.stdout)
            self.assertTrue(fail_lines[0].startswith(f"FAIL {path}:2 "))
            self.assertTrue(fail_lines[1].startswith(f"FAIL {path}:3 "))
            self.assertEqual(
                lines[-1],
                "SUMMARY: 3 chunks, 2 provenance problems",
            )

    def test_no_arguments_exit_two(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 2)
        self.assertIn("usage", result.stderr.lower())

    def test_missing_file_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.jsonl"
            result = self.run_cli(missing)
            self.assertEqual(result.returncode, 2)
            self.assertIn(str(missing), result.stderr)

    def test_invalid_utf8_file_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "binary.jsonl"
            path.write_bytes(b"\xff\xfe\n")
            result = self.run_cli(path)
            self.assertEqual(result.returncode, 2)
            self.assertTrue(result.stderr.strip())

    def test_multiple_files_are_aggregated_in_one_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            path_a = Path(tmp) / "a.jsonl"
            path_b = Path(tmp) / "b.jsonl"
            path_a.write_text(
                jsonl_text(make_chunk(source_id="a", number=1, ordinal=1)),
                encoding="utf-8",
            )
            path_b.write_text(
                jsonl_text(
                    make_chunk(source_id="b", number=1, ordinal=1),
                    make_chunk(source_id="b", number=2, ordinal=1),
                ),
                encoding="utf-8",
            )
            result = self.run_cli(path_a, path_b)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                result.stdout.strip(),
                "SUMMARY: 3 chunks, 0 provenance problems",
            )


if __name__ == "__main__":
    unittest.main()
