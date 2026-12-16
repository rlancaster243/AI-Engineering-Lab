#!/usr/bin/env python3
"""MRG-50: merge short paragraph chunks into units of at least 50 words (WP-2b).

Implements the one fixed rule of docs/engineering/wp2b-preregistration.md,
section 2. Input: the WP-2 paragraph chunks produced by the unchanged
chunker/chunker.py. Per section (chapter), in document order:

1. Start a unit with the first paragraph chunk of the section.
2. While the unit has fewer than MIN_WORDS words and the section has a next
   paragraph chunk, append that chunk to the unit.
3. When the unit has at least MIN_WORDS words or the section ends, close it
   and start the next unit with the following paragraph chunk.
4. A short unit left at the end of a section stays as it is.
5. Units never cross a section boundary; paragraphs are never split, trimmed,
   dropped or duplicated. There is no maximum unit size: a paragraph of at
   least MIN_WORDS words is its own unit, and a unit may exceed MIN_WORDS by
   the size of its last appended paragraph. A section without chunks gives no
   units.

The unit text is the source-file lines from the first member's line_start to
the last member's line_end, joined by newline (authoritative). For this corpus
it equals the member texts joined by one blank line; build_units reports
whether that holds for every unit.

MIN_WORDS is fixed by the pre-registration; there is no option to change it.
Python 3 standard library only.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from typing import Iterable

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import chunker  # noqa: E402  (the unchanged WP-2 chunker)

MIN_WORDS = 50
RULE = "MRG-50"

USAGE = (
    "usage: python3 lab-01-document-assistant/chunker/mrg50.py "
    "--out PATH FILE"
)


class MergeError(ValueError):
    """The input chunks or the source lines do not allow a valid merge."""


def group_units(chunks: Iterable[dict], min_words: int = MIN_WORDS) -> list[list[dict]]:
    """Return the member lists of the units, in document order.

    chunks are WP-2 chunk dicts in document order. Grouping is by
    section.number; a section's chunks must be contiguous in the input.
    """
    groups: list[list[dict]] = []
    sections_seen: set[int] = set()
    current_section = None
    current: list[dict] = []
    current_words = 0
    for chunk in chunks:
        number = chunk["section"]["number"]
        if number != current_section:
            if current:
                groups.append(current)
            if number in sections_seen:
                raise MergeError(f"section {number} is not contiguous in the input")
            sections_seen.add(number)
            current_section = number
            current = []
            current_words = 0
        if current and current_words >= min_words:
            groups.append(current)
            current = []
            current_words = 0
        current.append(chunk)
        current_words += chunk["word_count"]
    if current:
        groups.append(current)
    return groups


def _unit_record(members: list[dict], ordinal: int, lines: list[str]) -> tuple[dict, bool]:
    first, last = members[0], members[-1]
    start, end = first["line_start"], last["line_end"]
    if start < 1 or end > len(lines) or start > end:
        raise MergeError(f"line range {start}-{end} is outside the source")
    text = "\n".join(lines[start - 1 : end])
    joined = "\n\n".join(member["text"] for member in members)
    section = {"number": first["section"]["number"], "title": first["section"]["title"]}
    record = {
        "id": f"{first['source_id']}:{section['number']:02d}:{ordinal:03d}",
        "source_id": first["source_id"],
        "source": first["source"],
        "section": section,
        "ordinal": ordinal,
        "line_start": start,
        "line_end": end,
        "text": text,
        "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "word_count": len(text.split()),
        "member_ordinals": [member["ordinal"] for member in members],
    }
    return record, text == joined


def build_units(chunks: list[dict], lines: list[str], min_words: int = MIN_WORDS) -> tuple[list[dict], bool]:
    """Merge WP-2 chunks into MRG-50 unit records.

    Returns (units, all_joins_equal); all_joins_equal says whether every
    unit text equals its member texts joined by a blank line.
    """
    units: list[dict] = []
    all_equal = True
    ordinals: dict[int, int] = {}
    for members in group_units(chunks, min_words):
        number = members[0]["section"]["number"]
        ordinals[number] = ordinals.get(number, 0) + 1
        record, equal = _unit_record(members, ordinals[number], lines)
        all_equal = all_equal and equal
        problems = chunker.validate_chunk(record)
        if problems:
            raise MergeError(f"invalid unit {record['id']}: {'; '.join(problems)}")
        units.append(record)
    return units, all_equal


def merge_file(path: str) -> tuple[list[dict], bool]:
    """Chunk path with the WP-2 chunker and merge the chunks with MRG-50."""
    chunks, _skipped, dropped = chunker.chunk_file(path)
    if dropped:
        raise MergeError(f"the WP-2 chunker dropped {len(dropped)} chunk(s)")
    with open(path, "r", encoding="utf-8", errors="strict", newline="") as handle:
        lines = chunker.split_lines(handle.read())
    return build_units(chunks, lines)


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) != 3 or argv[0] != "--out":
        print(USAGE, file=sys.stderr)
        return 2
    out_path, path = argv[1], argv[2]
    try:
        units, all_equal = merge_file(path.replace("\\", "/"))
    except (OSError, UnicodeDecodeError, MergeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        for unit in units:
            handle.write(json.dumps(unit, ensure_ascii=False, sort_keys=True) + "\n")
    words = [unit["word_count"] for unit in units]
    print(
        f"SUMMARY: rule={RULE} min_words={MIN_WORDS} units={len(units)} "
        f"short_units={sum(1 for w in words if w < MIN_WORDS)} "
        f"blank_line_join_equal={all_equal}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
