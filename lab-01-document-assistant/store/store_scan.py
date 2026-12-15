"""Independent PO-4 provenance oracle for the WP-3 file-backed store.

This module re-implements the store checks from
docs/engineering/lab01-wp3-contract.md. It deliberately imports only the
standard library and never imports store.py, embedder.py, chunker.py or
ingest.py, so it can disagree with the store writer and act as an oracle.

Usage:
    python3 lab-01-document-assistant/store/store_scan.py STORE_DIR \
        [--expect-chunks CHUNKS.jsonl]
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

STORE_FORMAT = "lab01-store/1"
MANIFEST_FILENAME = "manifest.json"
RECORDS_FILENAME = "records.jsonl"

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
    "tokens",
    "vector",
)

EXPECTED_CHUNK_FIELDS = (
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

USAGE = "usage: store_scan.py STORE_DIR [--expect-chunks CHUNKS.jsonl]"


def _is_int(value: object) -> bool:
    """True for integers, but not for booleans (bool is an int subclass)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _int_problem(field: str, value: object) -> str:
    if isinstance(value, bool):
        return f"{field} must be an integer, not bool"
    return f"{field} must be an integer"


def _split_jsonl_lines(data: bytes) -> list[bytes]:
    """Split JSONL bytes into logical lines; a final newline is not a line."""
    if data == b"":
        return []
    parts = data.split(b"\n")
    if parts and parts[-1] == b"":
        parts.pop()
    return parts


def _can_encode_utf8(value: str) -> bool:
    """True when value has no lone surrogate and can be encoded as UTF-8."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _safe_text(value: str) -> str:
    """Escape any lone surrogate so the returned string is valid UTF-8."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return value.encode("utf-8", "backslashreplace").decode("utf-8")
    return value


def _unencodable_paths(value: object, path: str = "") -> list[str]:
    """Return dotted paths of all strings under value that fail UTF-8 encoding."""
    if isinstance(value, str):
        return [] if _can_encode_utf8(value) else [path or "<value>"]
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            key_text = _safe_text(key) if isinstance(key, str) else str(key)
            child = f"{path}.{key_text}" if path else key_text
            if isinstance(key, str) and not _can_encode_utf8(key):
                found.append(child)
            found.extend(_unencodable_paths(item, child))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(_unencodable_paths(item, f"{path}[{index}]"))
    return found


def _check_record(
    record: dict, vector_dim: int | None, max_tokens: int | None
) -> list[str]:
    """Return the per-record problems for one JSON object."""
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
            if not _can_encode_utf8(rec_id):
                problems.append(
                    "id cannot be encoded as UTF-8 (lone surrogate)"
                )

    source_id = record.get("source_id")
    source_id_ok = False
    if "source_id" in record:
        if not isinstance(source_id, str):
            problems.append("source_id must be a string")
        elif source_id.strip() == "":
            problems.append("source_id must not be empty")
        else:
            source_id_ok = True
            if not _can_encode_utf8(source_id):
                problems.append(
                    "source_id cannot be encoded as UTF-8 (lone surrogate)"
                )

    source = record.get("source")
    if "source" in record:
        if not isinstance(source, str):
            problems.append("source must be a string")
        elif source.strip() == "":
            problems.append("source must not be empty")
        elif not _can_encode_utf8(source):
            problems.append(
                "source cannot be encoded as UTF-8 (lone surrogate)"
            )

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
                elif not _can_encode_utf8(title):
                    problems.append(
                        "section.title cannot be encoded as UTF-8 "
                        "(lone surrogate)"
                    )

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
    text_utf8_ok = False
    if "text" in record:
        if not isinstance(text, str):
            problems.append("text must be a string")
        else:
            text_is_str = True
            if text.strip() == "":
                problems.append("text must not be empty")
            if not _can_encode_utf8(text):
                problems.append(
                    "text cannot be encoded as UTF-8 (lone surrogate)"
                )
            else:
                text_utf8_ok = True

    if "text_sha256" in record:
        digest = record["text_sha256"]
        if not isinstance(digest, str):
            problems.append("text_sha256 must be a string")
        elif not _can_encode_utf8(digest):
            problems.append(
                "text_sha256 cannot be encoded as UTF-8 (lone surrogate)"
            )
        elif text_is_str and text_utf8_ok:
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

    if "tokens" in record:
        tokens = record["tokens"]
        if not _is_int(tokens):
            problems.append(_int_problem("tokens", tokens))
        elif tokens < 1:
            problems.append(f"tokens must be >= 1, got {tokens}")
        elif max_tokens is not None and tokens > max_tokens:
            problems.append(
                f"tokens {tokens} exceeds embedder.max_tokens {max_tokens}"
            )

    if "vector" in record:
        vector = record["vector"]
        if not isinstance(vector, list):
            problems.append("vector must be a list")
        else:
            if vector_dim is not None and len(vector) != vector_dim:
                problems.append(
                    f"vector must have {vector_dim} components, got {len(vector)}"
                )
            components_ok = True
            for index, value in enumerate(vector):
                if isinstance(value, bool):
                    problems.append(
                        f"vector[{index}] must be a float, not bool"
                    )
                    components_ok = False
                elif not isinstance(value, float):
                    problems.append(f"vector[{index}] must be a float")
                    components_ok = False
                elif not math.isfinite(value):
                    problems.append(f"vector[{index}] must be finite")
                    components_ok = False
            if components_ok:
                if all(value == 0.0 for value in vector):
                    problems.append("vector is all zero")
                else:
                    scale = max(abs(value) for value in vector)
                    norm = scale * math.sqrt(
                        math.fsum((value / scale) ** 2 for value in vector)
                    )
                    if not math.isfinite(norm) or abs(norm - 1.0) > 1e-4:
                        problems.append(
                            f"vector norm {norm!r} is not within 1e-4 of 1"
                        )

    return problems


def _check_manifest_fields(
    manifest: dict,
) -> tuple[list[tuple[int, str]], dict[str, Any]]:
    """Check the manifest fields that do not depend on the records file."""
    problems: list[tuple[int, str]] = []
    info: dict[str, Any] = {
        "record_count": None,
        "records_sha256": None,
        "vector_dim": None,
        "embedder_dim": None,
        "max_tokens": None,
        "max_tokens_observed": None,
    }

    if "format" not in manifest:
        problems.append((0, "manifest is missing key 'format'"))
    elif manifest["format"] != STORE_FORMAT:
        problems.append(
            (
                0,
                f"manifest format must be '{STORE_FORMAT}', "
                f"got {manifest['format']!r}",
            )
        )

    if "write_complete" not in manifest:
        problems.append((0, "manifest is missing key 'write_complete'"))
    elif manifest["write_complete"] is not True:
        problems.append(
            (
                0,
                "manifest write_complete must be true, "
                f"got {manifest['write_complete']!r}",
            )
        )

    if "record_count" not in manifest:
        problems.append((0, "manifest is missing key 'record_count'"))
    elif not _is_int(manifest["record_count"]):
        problems.append(
            (0, _int_problem("manifest record_count", manifest["record_count"]))
        )
    else:
        info["record_count"] = manifest["record_count"]

    if "records_sha256" not in manifest:
        problems.append((0, "manifest is missing key 'records_sha256'"))
    elif not isinstance(manifest["records_sha256"], str):
        problems.append((0, "manifest records_sha256 must be a string"))
    else:
        info["records_sha256"] = manifest["records_sha256"]

    if "vector_dim" not in manifest:
        problems.append((0, "manifest is missing key 'vector_dim'"))
    elif not _is_int(manifest["vector_dim"]):
        problems.append(
            (0, _int_problem("manifest vector_dim", manifest["vector_dim"]))
        )
    else:
        info["vector_dim"] = manifest["vector_dim"]

    if "embedder" not in manifest:
        problems.append((0, "manifest is missing key 'embedder'"))
    elif not isinstance(manifest["embedder"], dict):
        problems.append((0, "manifest embedder must be an object"))
    else:
        embedder = manifest["embedder"]
        if "dim" not in embedder:
            problems.append((0, "manifest is missing key 'embedder.dim'"))
        elif not _is_int(embedder["dim"]):
            problems.append((0, _int_problem("embedder.dim", embedder["dim"])))
        else:
            info["embedder_dim"] = embedder["dim"]
        if "max_tokens" not in embedder:
            problems.append((0, "manifest is missing key 'embedder.max_tokens'"))
        elif not _is_int(embedder["max_tokens"]):
            problems.append(
                (0, _int_problem("embedder.max_tokens", embedder["max_tokens"]))
            )
        else:
            info["max_tokens"] = embedder["max_tokens"]

    if (
        info["vector_dim"] is not None
        and info["embedder_dim"] is not None
        and info["vector_dim"] != info["embedder_dim"]
    ):
        problems.append(
            (
                0,
                f"manifest vector_dim ({info['vector_dim']}) does not equal "
                f"embedder.dim ({info['embedder_dim']})",
            )
        )

    if "max_tokens_observed" not in manifest:
        problems.append((0, "manifest is missing key 'max_tokens_observed'"))
    elif not _is_int(manifest["max_tokens_observed"]):
        problems.append(
            (
                0,
                _int_problem(
                    "manifest max_tokens_observed",
                    manifest["max_tokens_observed"],
                ),
            )
        )
    else:
        info["max_tokens_observed"] = manifest["max_tokens_observed"]

    return problems, info


def _parse_expect_chunks(
    data: bytes,
) -> tuple[list[object | None], list[tuple[int, str]]]:
    """Parse a chunker JSONL file; bad lines become None entries and problems."""
    entries: list[object | None] = []
    problems: list[tuple[int, str]] = []
    for lineno, raw in enumerate(_split_jsonl_lines(data), start=1):
        if raw.strip() == b"":
            problems.append((0, f"expect-chunks line {lineno}: blank line"))
            entries.append(None)
            continue
        try:
            line_text = raw.decode("utf-8")
        except UnicodeDecodeError:
            problems.append((0, f"expect-chunks line {lineno}: invalid UTF-8"))
            entries.append(None)
            continue
        try:
            obj = json.loads(line_text)
        except json.JSONDecodeError as exc:
            problems.append(
                (0, f"expect-chunks line {lineno}: invalid JSON: {exc.msg}")
            )
            entries.append(None)
            continue
        if not isinstance(obj, dict):
            problems.append(
                (0, f"expect-chunks line {lineno}: not a JSON object")
            )
            entries.append(None)
            continue
        entries.append(obj)
    return entries, problems


def _json_equal(left: object, right: object) -> bool:
    """Type-sensitive JSON value equality (bool is not int, 1 is not 1.0)."""
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        if left.keys() != right.keys():
            return False
        return all(_json_equal(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(
            _json_equal(a, b) for a, b in zip(left, right)
        )
    return left == right


def scan_store(
    store_dir: str | Path, expect_chunks_path: str | Path | None = None
) -> tuple[int, list[str]]:
    """Scan one store directory; return (record count, problem strings).

    Each problem string is formatted as ``"<line>: <text>"`` where the line is
    the 1-based records.jsonl line, or 0 for manifest/global/problems in the
    expected-chunks file.
    """
    store_path = Path(store_dir)
    problems: list[tuple[int, str]] = []

    manifest = None
    manifest_info: dict[str, Any] = {
        "record_count": None,
        "records_sha256": None,
        "vector_dim": None,
        "embedder_dim": None,
        "max_tokens": None,
        "max_tokens_observed": None,
    }

    manifest_path = store_path / MANIFEST_FILENAME
    try:
        manifest_bytes = manifest_path.read_bytes()
    except FileNotFoundError:
        problems.append((0, f"{MANIFEST_FILENAME} is missing"))
    except OSError as exc:
        problems.append((0, f"{MANIFEST_FILENAME} cannot be read: {exc}"))
    else:
        try:
            manifest_text = manifest_bytes.decode("utf-8")
            parsed_manifest = json.loads(manifest_text)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            problems.append(
                (0, f"{MANIFEST_FILENAME} is not valid JSON: {exc}")
            )
        else:
            if not isinstance(parsed_manifest, dict):
                problems.append(
                    (0, f"{MANIFEST_FILENAME} is not a JSON object")
                )
            else:
                manifest = parsed_manifest
                for bad_path in _unencodable_paths(manifest):
                    problems.append(
                        (
                            0,
                            f"manifest field '{bad_path}' cannot be encoded "
                            "as UTF-8 (lone surrogate)",
                        )
                    )
                manifest_problems, manifest_info = _check_manifest_fields(
                    manifest
                )
                problems.extend(manifest_problems)

    vector_dim = manifest_info["vector_dim"]
    max_tokens = manifest_info["max_tokens"]

    record_count = 0
    records_available = False
    records_sha_actual = None
    parsed_records: list[object | None] = []
    parsed_record_lines: list[int] = []
    found_source_ids: set[str] = set()
    max_tokens_seen: int | None = None

    records_path = store_path / RECORDS_FILENAME
    try:
        records_bytes = records_path.read_bytes()
    except FileNotFoundError:
        problems.append((0, f"{RECORDS_FILENAME} is missing"))
    except OSError as exc:
        problems.append((0, f"{RECORDS_FILENAME} cannot be read: {exc}"))
    else:
        records_available = True
        records_sha_actual = hashlib.sha256(records_bytes).hexdigest()

        seen_ids: dict[str, int] = {}
        last_section: dict[str, int] = {}
        expected_ordinal: dict[tuple[str, int], int] = {}

        for line_no, raw_line in enumerate(
            _split_jsonl_lines(records_bytes), start=1
        ):
            if raw_line.strip() == b"":
                problems.append((line_no, "blank line"))
                continue

            record_count += 1
            try:
                line_text = raw_line.decode("utf-8")
            except UnicodeDecodeError:
                problems.append((line_no, "invalid UTF-8"))
                parsed_records.append(None)
                parsed_record_lines.append(line_no)
                continue
            try:
                obj = json.loads(line_text)
            except json.JSONDecodeError as exc:
                problems.append((line_no, f"invalid JSON: {exc.msg}"))
                parsed_records.append(None)
                parsed_record_lines.append(line_no)
                continue
            if not isinstance(obj, dict):
                problems.append((line_no, "not a JSON object"))
                parsed_records.append(None)
                parsed_record_lines.append(line_no)
                continue

            parsed_records.append(obj)
            parsed_record_lines.append(line_no)

            for message in _check_record(obj, vector_dim, max_tokens):
                problems.append((line_no, message))

            rec_id = obj.get("id")
            if isinstance(rec_id, str) and rec_id != "":
                if rec_id in seen_ids:
                    problems.append(
                        (
                            line_no,
                            f"duplicate id '{rec_id}' "
                            f"(first seen at line {seen_ids[rec_id]})",
                        )
                    )
                else:
                    seen_ids[rec_id] = line_no

            source_id = obj.get("source_id")
            source_id_valid = (
                isinstance(source_id, str) and source_id.strip() != ""
            )
            if source_id_valid:
                found_source_ids.add(source_id)

            section = obj.get("section")
            number = section.get("number") if isinstance(section, dict) else None
            number_valid = _is_int(number) and number >= 1

            ordinal = obj.get("ordinal")
            ordinal_valid = _is_int(ordinal) and ordinal >= 1

            if source_id_valid and number_valid:
                previous = last_section.get(source_id)
                if previous is not None and number < previous:
                    problems.append(
                        (
                            line_no,
                            f"section number {number} for source_id "
                            f"'{source_id}' goes backwards after {previous}",
                        )
                    )
                # Clarification 6: never lower the section number after a
                # sequence problem.
                if previous is None or number > previous:
                    last_section[source_id] = number

            if source_id_valid and number_valid and ordinal_valid:
                key = (source_id, number)
                expected = expected_ordinal.get(key, 1)
                if ordinal != expected:
                    if ordinal < expected:
                        problems.append(
                            (
                                line_no,
                                f"ordinal {ordinal} in section {number} for "
                                f"source_id '{source_id}' repeats or goes out "
                                f"of order (expected {expected})",
                            )
                        )
                    else:
                        problems.append(
                            (
                                line_no,
                                f"ordinal gap in section {number} for "
                                f"source_id '{source_id}': got {ordinal}, "
                                f"expected {expected}",
                            )
                        )
                # Clarification 6: resynchronize on the record just seen, so
                # the next expected ordinal is always the one after it.
                expected_ordinal[key] = ordinal + 1

            tokens = obj.get("tokens")
            if _is_int(tokens):
                if max_tokens_seen is None or tokens > max_tokens_seen:
                    max_tokens_seen = tokens

        if record_count == 0:
            problems.append(
                (0, f"{RECORDS_FILENAME} is empty: no records")
            )

    if manifest is not None:
        if records_available:
            if manifest_info["records_sha256"] is not None:
                if manifest_info["records_sha256"] != records_sha_actual:
                    problems.append(
                        (
                            0,
                            "manifest records_sha256 does not equal sha256 of "
                            f"{RECORDS_FILENAME} "
                            f"(expected {records_sha_actual}, "
                            f"got {manifest_info['records_sha256']})",
                        )
                    )

            if manifest_info["record_count"] is not None:
                if manifest_info["record_count"] != record_count:
                    problems.append(
                        (
                            0,
                            f"manifest record_count is "
                            f"{manifest_info['record_count']}, but "
                            f"{RECORDS_FILENAME} has {record_count} records",
                        )
                    )

            if manifest_info["max_tokens_observed"] is not None:
                if max_tokens_seen is not None:
                    if manifest_info["max_tokens_observed"] != max_tokens_seen:
                        problems.append(
                            (
                                0,
                                "manifest max_tokens_observed is "
                                f"{manifest_info['max_tokens_observed']}, "
                                "expected "
                                f"{max_tokens_seen} (max of record tokens)",
                            )
                        )
                elif record_count > 0:
                    problems.append(
                        (
                            0,
                            "manifest max_tokens_observed cannot match "
                            "records: no record has an integer tokens value",
                        )
                    )

            if "source_ids" in manifest:
                manifest_source_ids = manifest["source_ids"]
                if not isinstance(manifest_source_ids, list):
                    problems.append(
                        (0, "manifest source_ids must be a list")
                    )
                else:
                    expected_source_ids = sorted(found_source_ids)
                    if manifest_source_ids != expected_source_ids:
                        problems.append(
                            (
                                0,
                                "manifest source_ids "
                                f"{manifest_source_ids!r} do not equal the "
                                f"sorted set found {expected_source_ids!r}",
                            )
                        )
            else:
                problems.append((0, "manifest is missing key 'source_ids'"))
        else:
            if "source_ids" in manifest:
                if not isinstance(manifest["source_ids"], list):
                    problems.append(
                        (0, "manifest source_ids must be a list")
                    )
            else:
                problems.append((0, "manifest is missing key 'source_ids'"))

        if (
            manifest_info["max_tokens_observed"] is not None
            and manifest_info["max_tokens"] is not None
            and manifest_info["max_tokens_observed"] > manifest_info["max_tokens"]
        ):
            problems.append(
                (
                    0,
                    "manifest max_tokens_observed "
                    f"{manifest_info['max_tokens_observed']} exceeds "
                    f"embedder.max_tokens {manifest_info['max_tokens']}",
                )
            )

    if expect_chunks_path is not None:
        expect_entries: list[object | None] | None = None
        try:
            expect_bytes = Path(expect_chunks_path).read_bytes()
        except OSError as exc:
            problems.append(
                (0, f"expected chunks file cannot be read: {exc}")
            )
        else:
            try:
                expect_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                problems.append(
                    (0, f"expected chunks file is not valid UTF-8: {exc}")
                )
            else:
                expect_entries, expect_problems = _parse_expect_chunks(
                    expect_bytes
                )
                problems.extend(expect_problems)

        if expect_entries is not None:
            if len(expect_entries) != record_count:
                problems.append(
                    (
                        0,
                        f"expected {len(expect_entries)} chunks but store has "
                        f"{record_count} records",
                    )
                )
            for index in range(
                min(len(expect_entries), len(parsed_records))
            ):
                expected = expect_entries[index]
                actual = parsed_records[index]
                if not isinstance(actual, dict) or not isinstance(expected, dict):
                    continue
                line_no = parsed_record_lines[index]
                for field in EXPECTED_CHUNK_FIELDS:
                    if field not in expected:
                        problems.append(
                            (
                                line_no,
                                f"record {index + 1} field '{field}' cannot "
                                f"match expected chunk {index + 1}: expected "
                                "key is missing",
                            )
                        )
                    elif field not in actual or not _json_equal(
                        actual[field], expected[field]
                    ):
                        problems.append(
                            (
                                line_no,
                                f"record {index + 1} field '{field}' does not "
                                f"match expected chunk {index + 1}",
                            )
                        )

    problems.sort(key=lambda item: item[0])
    return record_count, [
        _safe_text(f"{line}: {text}") for line, text in problems
    ]


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns the process exit status."""
    if argv is None:
        argv = sys.argv[1:]
    args = list(argv)
    store_dir: str | None = None
    expect_path: str | None = None
    expect_seen = False

    index = 0
    while index < len(args):
        token = args[index]
        if token == "--expect-chunks":
            if expect_seen or index + 1 >= len(args):
                print(USAGE, file=sys.stderr)
                return 2
            expect_path = args[index + 1]
            expect_seen = True
            index += 2
        elif token.startswith("-") and token != "-":
            print(USAGE, file=sys.stderr)
            return 2
        else:
            if store_dir is not None:
                print(USAGE, file=sys.stderr)
                return 2
            store_dir = token
            index += 1

    if store_dir is None:
        print(USAGE, file=sys.stderr)
        return 2

    if expect_path is not None:
        try:
            expect_bytes = Path(expect_path).read_bytes()
            expect_bytes.decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            print(_safe_text(f"ERROR {expect_path}: {exc}"), file=sys.stderr)
            return 2

    record_count, problems = scan_store(store_dir, expect_path)
    for problem in problems:
        print(f"PROBLEM {problem}")
    print(
        f"SUMMARY: {record_count} records, {len(problems)} provenance problems"
    )
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
