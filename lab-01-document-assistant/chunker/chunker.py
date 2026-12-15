#!/usr/bin/env python3
"""Structure-aware paragraph chunker for Lab 01 (WP-2).

Implements lab-01-document-assistant/docs/engineering/lab01-wp2-chunker-contract.md.
Python 3 standard library only.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from typing import Any


USAGE = (
    "usage: python3 lab-01-document-assistant/chunker/chunker.py "
    "[--out PATH] [--show N] [--source-id ID] FILE [FILE ...]"
)

_RECORD_KEYS = (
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

_HEADING_PUNCTUATION = frozenset(".,'\u2019-")


def split_lines(text: str) -> list[str]:
    """Split text into lines per rule 1 (CRLF and lone CR normalized to LF).

    One leading U+FEFF BOM at the very start of the text is removed before
    lines are formed; a BOM anywhere else is ordinary text (clarification 9).
    """
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if normalized.startswith("\ufeff"):
        normalized = normalized[1:]
    lines = normalized.split("\n")
    if normalized.endswith("\n"):
        lines.pop()
    return lines


def find_paragraphs(lines: list[str]) -> list[tuple[int, int]]:
    """Return 1-based inclusive (line_start, line_end) for each paragraph."""
    paragraphs: list[tuple[int, int]] = []
    index = 0
    total = len(lines)
    while index < total:
        if lines[index].strip() == "":
            index += 1
            continue
        start = index
        while index + 1 < total and lines[index + 1].strip() != "":
            index += 1
        paragraphs.append((start + 1, index + 1))
        index += 1
    return paragraphs


def is_heading(line: str) -> bool:
    """Return True if a one-line paragraph satisfies the rule 3 heading test."""
    if line != line.lstrip():
        return False
    if sum(1 for char in line if char.isalpha()) < 3:
        return False
    if any(char.islower() for char in line):
        return False
    if line.rstrip().endswith("."):
        return False
    for char in line:
        if not (char.isalpha() or char == " " or char in _HEADING_PUNCTUATION):
            return False
    return True


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_chunk(chunk: dict) -> list[str]:
    """Return the problems with a chunk; an empty list means it is valid."""
    if not isinstance(chunk, dict):
        return ["chunk is not an object"]
    problems: list[str] = []

    for key in _RECORD_KEYS:
        if key not in chunk:
            problems.append(f"missing key: {key}")

    string_keys = ("id", "source_id", "source", "text", "text_sha256")
    for key in string_keys:
        if key in chunk:
            value = chunk[key]
            if not isinstance(value, str):
                problems.append(f"{key} must be a string")

    int_keys = ("ordinal", "line_start", "line_end", "word_count")
    for key in int_keys:
        if key in chunk:
            value = chunk[key]
            if not _is_int(value):
                problems.append(f"{key} must be an integer (not bool)")

    section = chunk.get("section")
    section_number = None
    section_title = None
    if "section" in chunk:
        if not isinstance(section, dict):
            problems.append("section must be an object")
        else:
            if "number" not in section:
                problems.append("missing key: section.number")
            else:
                section_number = section["number"]
                if not _is_int(section_number):
                    problems.append("section.number must be an integer (not bool)")
                    section_number = None
                elif section_number < 1:
                    problems.append("section.number must be >= 1")

            if "title" not in section:
                problems.append("missing key: section.title")
            else:
                section_title = section["title"]
                if not isinstance(section_title, str):
                    problems.append("section.title must be a string")
                    section_title = None
                elif section_title.strip() == "":
                    problems.append("section.title must be non-empty")

    for key in ("source_id", "source", "text"):
        if key in chunk and isinstance(chunk[key], str) and chunk[key].strip() == "":
            problems.append(f"{key} must be non-empty")

    source_id = chunk.get("source_id")
    if not isinstance(source_id, str):
        source_id = None

    ordinal = chunk.get("ordinal")
    if "ordinal" in chunk and _is_int(ordinal):
        if ordinal < 1:
            problems.append("ordinal must be >= 1")
    else:
        ordinal = None

    line_start = chunk.get("line_start")
    line_end = chunk.get("line_end")
    start_ok = "line_start" in chunk and _is_int(line_start)
    end_ok = "line_end" in chunk and _is_int(line_end)
    if start_ok and line_start < 1:
        problems.append("line_start must be >= 1")
    if end_ok and line_end < 1:
        problems.append("line_end must be >= 1")
    if start_ok and end_ok and line_start > line_end:
        problems.append("line_start is greater than line_end")

    text = chunk.get("text")
    text_ok = isinstance(text, str)
    if text_ok:
        expected_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if "text_sha256" in chunk and isinstance(chunk.get("text_sha256"), str):
            if chunk["text_sha256"] != expected_hash:
                problems.append("text_sha256 does not match text")

        word_count = chunk.get("word_count")
        if "word_count" in chunk and _is_int(word_count):
            expected_words = len(text.split())
            if word_count != expected_words:
                problems.append(
                    f"word_count is {word_count}, expected {expected_words}"
                )

    if (
        "id" in chunk
        and isinstance(chunk.get("id"), str)
        and source_id is not None
        and section_number is not None
        and ordinal is not None
    ):
        expected_id = f"{source_id}:{section_number:02d}:{ordinal:03d}"
        if chunk["id"] != expected_id:
            problems.append(f"id does not match expected {expected_id}")

    return problems


def chunk_text(
    text: str, source_name: str, source_id: str
) -> tuple[list[dict], list[tuple[int, int]], list[tuple[str, list[str]]]]:
    """Chunk one document's text into valid paragraph chunks.

    Returns (valid_chunks, skipped_front_matter_paragraphs, dropped_chunks).
    """
    lines = split_lines(text)
    paragraphs = find_paragraphs(lines)
    chunks: list[dict] = []
    skipped: list[tuple[int, int]] = []
    dropped: list[tuple[str, list[str]]] = []

    section_number: int | None = None
    section_title = ""
    ordinal = 0

    for line_start, line_end in paragraphs:
        paragraph_lines = lines[line_start - 1 : line_end]

        if len(paragraph_lines) == 1 and is_heading(paragraph_lines[0]):
            section_number = 1 if section_number is None else section_number + 1
            section_title = paragraph_lines[0].strip()
            ordinal = 0
            continue

        if section_number is None:
            skipped.append((line_start, line_end))
            continue

        ordinal += 1
        paragraph_text = "\n".join(paragraph_lines)
        chunk = {
            "id": f"{source_id}:{section_number:02d}:{ordinal:03d}",
            "source_id": source_id,
            "source": source_name,
            "section": {"number": section_number, "title": section_title},
            "ordinal": ordinal,
            "line_start": line_start,
            "line_end": line_end,
            "text": paragraph_text,
            "text_sha256": hashlib.sha256(
                paragraph_text.encode("utf-8")
            ).hexdigest(),
            "word_count": len(paragraph_text.split()),
        }
        problems = validate_chunk(chunk)
        if problems:
            drop_id = chunk.get("id")
            if not isinstance(drop_id, str) or not drop_id:
                drop_id = "?"
            dropped.append((drop_id, problems))
        else:
            chunks.append(chunk)

    return chunks, skipped, dropped


def _default_source_id(path: str) -> str:
    normalized = path.replace("\\", "/")
    name = normalized.rsplit("/", 1)[-1]
    return os.path.splitext(name)[0]


def chunk_file(
    path: str,
    source_name: str | None = None,
    source_id: str | None = None,
) -> tuple[list[dict], list[tuple[int, int]], list[tuple[str, list[str]]]]:
    """Read a file as strict UTF-8 and chunk it; raises OSError/UnicodeDecodeError."""
    if source_name is None:
        source_name = path.replace("\\", "/")
    if source_id is None:
        source_id = _default_source_id(path)
    with open(path, "r", encoding="utf-8", errors="strict", newline="") as handle:
        text = handle.read()
    return chunk_text(text, source_name, source_id)


def render_chunk(chunk: dict) -> str:
    """Render one chunk in the human-readable --show format."""
    section = chunk["section"]
    header = (
        f"--- chunk {chunk['id']} | source: {chunk['source']} | "
        f"section: {section['number']} {section['title']} | "
        f"paragraph {chunk['ordinal']} | "
        f"lines {chunk['line_start']}-{chunk['line_end']} | "
        f"{chunk['word_count']} words"
    )
    return header + "\n" + chunk["text"]


def _usage_error(message: str) -> int:
    print(USAGE, file=sys.stderr)
    print(f"error: {message}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns the process exit status."""
    if argv is None:
        argv = sys.argv[1:]

    out_path: str | None = None
    show_arg: str | None = None
    explicit_source_id: str | None = None
    files: list[str] = []

    index = 0
    total_args = len(argv)
    while index < total_args:
        arg = argv[index]
        if arg == "--":
            files.extend(argv[index + 1 :])
            break
        if arg == "--out" or arg.startswith("--out="):
            if arg.startswith("--out="):
                out_path = arg[len("--out=") :]
            else:
                index += 1
                if index >= total_args:
                    return _usage_error("--out requires a PATH")
                out_path = argv[index]
        elif arg == "--show" or arg.startswith("--show="):
            if arg.startswith("--show="):
                show_arg = arg[len("--show=") :]
            else:
                index += 1
                if index >= total_args:
                    return _usage_error("--show requires N")
                show_arg = argv[index]
        elif arg == "--source-id" or arg.startswith("--source-id="):
            if arg.startswith("--source-id="):
                explicit_source_id = arg[len("--source-id=") :]
            else:
                index += 1
                if index >= total_args:
                    return _usage_error("--source-id requires an ID")
                explicit_source_id = argv[index]
        elif arg.startswith("-") and arg != "-":
            return _usage_error(f"unknown option: {arg}")
        else:
            files.append(arg)
        index += 1

    show_count: int | None = None
    if show_arg is not None:
        try:
            show_count = int(show_arg)
        except ValueError:
            return _usage_error("--show requires an integer N >= 1")
        if show_count < 1:
            return _usage_error("--show N must be >= 1")

    if not files:
        return _usage_error("no input FILE given")

    if explicit_source_id is not None and len(files) != 1:
        return _usage_error("--source-id is allowed only with exactly one FILE")

    source_ids: list[str] = []
    for path in files:
        if explicit_source_id is not None:
            source_ids.append(explicit_source_id)
        else:
            source_ids.append(_default_source_id(path))

    seen: set[str] = set()
    for source_id in source_ids:
        if source_id in seen:
            return _usage_error(f"duplicate source_id: {source_id}")
        seen.add(source_id)

    all_chunks: list[dict] = []
    skipped_count = 0
    dropped_count = 0
    error_count = 0

    for path, source_id in zip(files, source_ids):
        source_name = path.replace("\\", "/")
        try:
            chunks, skipped, dropped = chunk_file(
                path, source_name=source_name, source_id=source_id
            )
        except (OSError, UnicodeDecodeError) as exc:
            error_count += 1
            print(f"ERROR {path}: {exc}", file=sys.stderr)
            continue

        for line_start, line_end in skipped:
            skipped_count += 1
            print(
                f"SKIP {source_name} lines {line_start}-{line_end}: no section",
                file=sys.stderr,
            )
        for drop_id, problems in dropped:
            dropped_count += 1
            print(
                f"DROP {drop_id}: {'; '.join(problems)}",
                file=sys.stderr,
            )
        all_chunks.extend(chunks)

    jsonl = "".join(
        json.dumps(chunk, ensure_ascii=False, sort_keys=True) + "\n"
        for chunk in all_chunks
    )

    output_error = False
    if out_path is not None:
        try:
            with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(jsonl)
        except OSError as exc:
            output_error = True
            print(f"ERROR {out_path}: {exc}", file=sys.stderr)
    elif show_count is None:
        sys.stdout.write(jsonl)

    if show_count is not None:
        chunk_count = len(all_chunks)
        selected_count = min(show_count, chunk_count)
        if selected_count > 0:
            selected = [
                all_chunks[i * chunk_count // selected_count]
                for i in range(selected_count)
            ]
            sys.stdout.write(
                "\n\n".join(render_chunk(chunk) for chunk in selected) + "\n"
            )

    status = 0
    if error_count > 0 or dropped_count > 0 or output_error:
        status = 1

    print(
        f"SUMMARY: files={len(files)} chunks={len(all_chunks)} "
        f"skipped={skipped_count} dropped={dropped_count} "
        f"errors={error_count}",
        file=sys.stderr,
    )
    return status


if __name__ == "__main__":
    sys.exit(main())
