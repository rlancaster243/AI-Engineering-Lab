"""Independent PO-4 provenance oracle for WP-2 chunk output.

This module re-implements the chunk-record checks and sequence rules from
docs/engineering/lab01-wp2-chunker-contract.md. It deliberately does not
import chunker.py, so it can disagree with the chunker and act as an oracle.

Usage:
    python3 lab-01-document-assistant/chunker/provenance_scan.py FILE [FILE ...]
"""

from __future__ import annotations

import hashlib
import json
import sys
from typing import Iterable

REQUIRED_RECORD_KEYS = (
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

USAGE = "usage: provenance_scan.py FILE [FILE ...]"


def _is_int(value: object) -> bool:
    """True for integers, but not for booleans (bool is an int subclass)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _int_problem(field: str, value: object) -> str:
    if isinstance(value, bool):
        return f"{field} must be an integer, not bool"
    return f"{field} must be an integer"


def _check_record(record: dict) -> list[str]:
    """Return the per-record rule-6 problems for one JSON object."""
    problems: list[str] = []

    for key in REQUIRED_RECORD_KEYS:
        if key not in record:
            problems.append(f"missing key '{key}'")

    rec_id = record.get("id")
    id_ok = False
    if "id" in record:
        if not isinstance(rec_id, str):
            problems.append("id must be a string")
        else:
            id_ok = True

    source_id = record.get("source_id")
    source_id_ok = False
    if "source_id" in record:
        if not isinstance(source_id, str):
            problems.append("source_id must be a string")
        elif source_id.strip() == "":
            problems.append("source_id must not be empty")
        else:
            source_id_ok = True

    source = record.get("source")
    if "source" in record:
        if not isinstance(source, str):
            problems.append("source must be a string")
        elif source.strip() == "":
            problems.append("source must not be empty")

    number = None
    number_ok = False
    if "section" in record:
        section = record["section"]
        if not isinstance(section, dict):
            problems.append("section must be an object")
        else:
            if "number" not in section:
                problems.append("missing key 'section.number'")
            else:
                number = section["number"]
                if not _is_int(number):
                    problems.append(_int_problem("section.number", number))
                elif number < 1:
                    problems.append(f"section.number must be >= 1, got {number}")
                else:
                    number_ok = True
            if "title" not in section:
                problems.append("missing key 'section.title'")
            else:
                title = section["title"]
                if not isinstance(title, str):
                    problems.append("section.title must be a string")
                elif title.strip() == "":
                    problems.append("section.title must not be empty")

    ordinal = record.get("ordinal")
    ordinal_ok = False
    if "ordinal" in record:
        if not _is_int(ordinal):
            problems.append(_int_problem("ordinal", ordinal))
        elif ordinal < 1:
            problems.append(f"ordinal must be >= 1, got {ordinal}")
        else:
            ordinal_ok = True

    line_start = record.get("line_start")
    line_start_ok = False
    if "line_start" in record:
        if not _is_int(line_start):
            problems.append(_int_problem("line_start", line_start))
        elif line_start < 1:
            problems.append(f"line_start must be >= 1, got {line_start}")
        else:
            line_start_ok = True

    line_end = record.get("line_end")
    line_end_ok = False
    if "line_end" in record:
        if not _is_int(line_end):
            problems.append(_int_problem("line_end", line_end))
        elif line_end < 1:
            problems.append(f"line_end must be >= 1, got {line_end}")
        else:
            line_end_ok = True

    if line_start_ok and line_end_ok and line_start > line_end:
        problems.append(
            f"line_start ({line_start}) must be <= line_end ({line_end})"
        )

    text = record.get("text")
    text_is_str = False
    if "text" in record:
        if not isinstance(text, str):
            problems.append("text must be a string")
        else:
            text_is_str = True
            if text.strip() == "":
                problems.append("text must not be empty")

    if "text_sha256" in record:
        digest = record["text_sha256"]
        if not isinstance(digest, str):
            problems.append("text_sha256 must be a string")
        elif text_is_str:
            expected_digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if digest != expected_digest:
                problems.append("text_sha256 does not match sha256(text)")

    if "word_count" in record:
        word_count = record["word_count"]
        if not _is_int(word_count):
            problems.append(_int_problem("word_count", word_count))
        elif text_is_str:
            expected_words = len(text.split())
            if word_count != expected_words:
                problems.append(
                    f"word_count is {word_count}, expected {expected_words}"
                )

    if id_ok and source_id_ok and number_ok and ordinal_ok:
        expected_id = f"{source_id}:{number:02d}:{ordinal:03d}"
        if rec_id != expected_id:
            problems.append(
                f"id '{rec_id}' does not match formula (expected '{expected_id}')"
            )

    return problems


def scan_lines(lines: Iterable[str]) -> tuple[int, list[tuple[int, str]]]:
    """Scan JSONL lines and return (record count, [(line number, problem)])."""
    records = 0
    problems: list[tuple[int, str]] = []

    seen_ids: dict[str, int] = {}
    last_section: dict[str, int] = {}
    expected_ordinal: dict[tuple[str, int], int] = {}

    for lineno, raw in enumerate(lines, start=1):
        if raw.strip() == "":
            problems.append((lineno, "blank line"))
            continue

        records += 1

        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as exc:
            problems.append((lineno, f"invalid JSON: {exc.msg}"))
            continue

        if not isinstance(obj, dict):
            problems.append((lineno, "not a JSON object"))
            continue

        for problem in _check_record(obj):
            problems.append((lineno, problem))

        rec_id = obj.get("id")
        if isinstance(rec_id, str) and rec_id != "":
            if rec_id in seen_ids:
                problems.append(
                    (
                        lineno,
                        f"duplicate id '{rec_id}' (first seen at line {seen_ids[rec_id]})",
                    )
                )
            else:
                seen_ids[rec_id] = lineno

        source_id = obj.get("source_id")
        source_id_valid = isinstance(source_id, str) and source_id.strip() != ""

        section = obj.get("section")
        number = section.get("number") if isinstance(section, dict) else None
        number_valid = _is_int(number) and number >= 1

        ordinal = obj.get("ordinal")
        ordinal_valid = _is_int(ordinal) and ordinal >= 1

        if source_id_valid and number_valid:
            previous = last_section.get(source_id)
            if previous is None:
                if number != 1:
                    problems.append(
                        (
                            lineno,
                            f"section numbers for source_id '{source_id}' must start "
                            f"at 1, got {number}",
                        )
                    )
            elif number < previous:
                problems.append(
                    (
                        lineno,
                        f"section number {number} for source_id '{source_id}' goes "
                        f"backwards after {previous}",
                    )
                )
            elif number > previous + 1:
                problems.append(
                    (
                        lineno,
                        f"section number gap for source_id '{source_id}': got {number} "
                        f"after {previous}",
                    )
                )
            if previous is None or number > previous:
                last_section[source_id] = number

        if source_id_valid and number_valid and ordinal_valid:
            key = (source_id, number)
            expected = expected_ordinal.get(key, 1)
            if ordinal != expected:
                if ordinal < expected:
                    problems.append(
                        (
                            lineno,
                            f"ordinal {ordinal} in section {number} for source_id "
                            f"'{source_id}' repeats or goes out of order "
                            f"(expected {expected})",
                        )
                    )
                else:
                    problems.append(
                        (
                            lineno,
                            f"ordinal gap in section {number} for source_id "
                            f"'{source_id}': got {ordinal}, expected {expected}",
                        )
                    )
            expected_ordinal[key] = max(expected, ordinal + 1)

    if records == 0:
        problems.append((0, "empty input: no records"))

    return records, problems


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns the process exit status."""
    if argv is None:
        argv = sys.argv[1:]
    files = list(argv)
    if not files:
        print(USAGE, file=sys.stderr)
        return 2

    scanned: list[tuple[str, int, list[tuple[int, str]]]] = []
    for path in files:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                lines = handle.readlines()
        except (OSError, UnicodeDecodeError) as exc:
            print(f"ERROR {path}: {exc}", file=sys.stderr)
            return 2
        records, problems = scan_lines(lines)
        scanned.append((path, records, problems))

    total_records = 0
    total_problems = 0
    for path, records, problems in scanned:
        for lineno, problem in problems:
            print(f"FAIL {path}:{lineno} {problem}")
        total_records += records
        total_problems += len(problems)

    print(f"SUMMARY: {total_records} chunks, {total_problems} provenance problems")
    return 0 if total_problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
