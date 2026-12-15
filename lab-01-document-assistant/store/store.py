#!/usr/bin/env python3
"""File-backed vector store for Lab 01 (WP-3).

Implements the store and manifest format in
docs/engineering/lab01-wp3-contract.md. Python 3 standard library only.
A store is a directory with two files: records.jsonl and manifest.json
(written last). There is no retrieval, search or ranking code here.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import tempfile
from typing import Any, Iterable

STORE_FORMAT = "lab01-store/1"

_CHUNKER_KEYS = (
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

_RECORD_KEYS = _CHUNKER_KEYS + ("tokens", "vector")


class StoreError(Exception):
    """Raised when a store cannot be written or read as a valid store."""


def _is_int(value: Any) -> bool:
    """True for integers, but not for booleans (bool is an int subclass)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_utf8_encodable(value: str) -> bool:
    """True when value can be encoded as UTF-8 (no lone surrogates)."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _collect_utf8_problems(value: Any, path: str, problems: list[str]) -> None:
    """Report every string in a record that cannot be encoded as UTF-8."""
    if isinstance(value, str):
        if not _is_utf8_encodable(value):
            problems.append(f"{path} is not encodable as UTF-8")
    elif isinstance(value, dict):
        for key, item in value.items():
            if isinstance(key, str) and not _is_utf8_encodable(key):
                problems.append(f"{path} has a key that is not encodable as UTF-8")
                child_path = f"{path}.<?>"
            else:
                child_path = f"{path}.{key}"
            _collect_utf8_problems(item, child_path, problems)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _collect_utf8_problems(item, f"{path}[{index}]", problems)


def dumps_record(record: dict) -> str:
    """Return the JSON text of one record without a trailing newline."""
    return json.dumps(record, sort_keys=True, ensure_ascii=False)


def validate_record(record: dict, dim: int, max_tokens: int) -> list[str]:
    """Return the problems with a record; an empty list means it is valid."""
    if not isinstance(record, dict):
        return ["record is not an object"]
    problems: list[str] = []
    _collect_utf8_problems(record, "record", problems)

    for key in _RECORD_KEYS:
        if key not in record:
            problems.append(f"missing key: {key}")

    string_keys = ("id", "source_id", "source", "text", "text_sha256")
    for key in string_keys:
        if key in record and not isinstance(record[key], str):
            problems.append(f"{key} must be a string")

    int_keys = ("ordinal", "line_start", "line_end", "word_count", "tokens")
    for key in int_keys:
        if key in record and not _is_int(record[key]):
            problems.append(f"{key} must be an integer (not bool)")

    section_number = None
    if "section" in record:
        section = record["section"]
        if not isinstance(section, dict):
            problems.append("section must be an object")
        else:
            if "number" not in section:
                problems.append("missing key: section.number")
            elif not _is_int(section["number"]):
                problems.append("section.number must be an integer (not bool)")
            else:
                section_number = section["number"]
                if section_number < 1:
                    problems.append("section.number must be >= 1")

            if "title" not in section:
                problems.append("missing key: section.title")
            elif not isinstance(section["title"], str):
                problems.append("section.title must be a string")
            elif section["title"].strip() == "":
                problems.append("section.title must be non-empty")

    for key in ("source_id", "source", "text"):
        if (
            key in record
            and isinstance(record[key], str)
            and record[key].strip() == ""
        ):
            problems.append(f"{key} must be non-empty")

    ordinal = record.get("ordinal")
    if "ordinal" in record and _is_int(ordinal):
        if ordinal < 1:
            problems.append("ordinal must be >= 1")
    else:
        ordinal = None

    line_start = record.get("line_start")
    line_end = record.get("line_end")
    start_ok = "line_start" in record and _is_int(line_start)
    end_ok = "line_end" in record and _is_int(line_end)
    if start_ok and line_start < 1:
        problems.append("line_start must be >= 1")
    if end_ok and line_end < 1:
        problems.append("line_end must be >= 1")
    if start_ok and end_ok and line_start > line_end:
        problems.append("line_start is greater than line_end")

    text = record.get("text")
    if isinstance(text, str):
        if _is_utf8_encodable(text):
            expected_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if (
                "text_sha256" in record
                and isinstance(record.get("text_sha256"), str)
                and record["text_sha256"] != expected_hash
            ):
                problems.append("text_sha256 does not match text")

        word_count = record.get("word_count")
        if "word_count" in record and _is_int(word_count):
            expected_words = len(text.split())
            if word_count != expected_words:
                problems.append(
                    f"word_count is {word_count}, expected {expected_words}"
                )

    source_id = record.get("source_id")
    if not isinstance(source_id, str):
        source_id = None
    id_ordinal = record.get("ordinal")
    if not _is_int(id_ordinal):
        id_ordinal = None
    if (
        "id" in record
        and isinstance(record.get("id"), str)
        and source_id is not None
        and section_number is not None
        and id_ordinal is not None
    ):
        expected_id = f"{source_id}:{section_number:02d}:{id_ordinal:03d}"
        if record["id"] != expected_id:
            problems.append(f"id does not match expected {expected_id!r}")

    tokens = record.get("tokens")
    if "tokens" in record and _is_int(tokens):
        if not _is_int(max_tokens) or tokens < 1 or tokens > max_tokens:
            problems.append(f"tokens must be in 1..{max_tokens}")

    if "vector" in record:
        vector = record["vector"]
        if not isinstance(vector, list):
            problems.append("vector must be a list")
        else:
            if not _is_int(dim) or len(vector) != dim:
                problems.append(f"vector must have length {dim}")
            floats: list[float] = []
            values_ok = True
            for value in vector:
                if type(value) is not float:
                    problems.append(
                        "vector entries must be floats (not bool or int)"
                    )
                    values_ok = False
                    break
                if not math.isfinite(value):
                    problems.append("vector entries must be finite floats")
                    values_ok = False
                    break
                floats.append(value)
            if values_ok and len(vector) > 0:
                norm = math.hypot(*floats)
                if not math.isfinite(norm) or abs(norm - 1.0) > 1e-4:
                    problems.append(
                        f"vector norm {norm!r} is not within 1e-4 of 1"
                    )
            elif values_ok and len(vector) == 0:
                problems.append("vector norm 0.0 is not within 1e-4 of 1")

    return problems


def _normalize_failed_inputs(failed_inputs: Iterable[Any]) -> list[dict]:
    normalized: list[dict] = []
    for item in failed_inputs:
        if isinstance(item, dict):
            path = item.get("path")
            reason = item.get("reason")
        elif isinstance(item, (tuple, list)) and len(item) == 2:
            path, reason = item
        else:
            raise StoreError(
                "failed_inputs entries must be objects with path and reason"
            )
        if not isinstance(path, str) or not isinstance(reason, str):
            raise StoreError(
                "failed_inputs path and reason must both be strings"
            )
        if not _is_utf8_encodable(path):
            raise StoreError(
                "failed_inputs path is not encodable as UTF-8"
            )
        if not _is_utf8_encodable(reason):
            raise StoreError(
                "failed_inputs reason is not encodable as UTF-8"
            )
        normalized.append({"path": path, "reason": reason})
    return normalized


def _is_complete_store(directory: str) -> bool:
    """True when directory has manifest.json whose format is our store format."""
    manifest_path = os.path.join(directory, "manifest.json")
    try:
        if not os.path.isfile(manifest_path):
            return False
        with open(manifest_path, "rb") as handle:
            manifest_bytes = handle.read()
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return False
    return isinstance(manifest, dict) and manifest.get("format") == STORE_FORMAT


def _mkdtemp_prefix(name: str, suffix: str) -> str:
    """Return a mkdtemp prefix that fits in a 255-byte path component.

    The suffix is ".tmp-" or ".old-"; mkdtemp appends 8 random characters.
    The name is shortened by encoded bytes at a character boundary.
    """
    max_name_bytes = 255 - 8 - 1 - len(suffix)
    encoded = os.fsencode(name)
    if len(encoded) <= max_name_bytes:
        return f".{name}{suffix}"
    parts: list[str] = []
    used = 0
    for char in name:
        char_bytes = len(os.fsencode(char))
        if used + char_bytes > max_name_bytes:
            break
        parts.append(char)
        used += char_bytes
    return f".{''.join(parts)}{suffix}"


def _validate_out_dir(out_dir: Any) -> tuple[str, str, str]:
    """Check out_dir may be written without destroying anything else."""
    try:
        raw = os.fspath(out_dir)
    except TypeError as exc:
        raise StoreError(f"invalid store directory: {out_dir!r}") from exc
    if isinstance(raw, bytes):
        try:
            raw = os.fsdecode(raw)
        except UnicodeDecodeError as exc:
            raise StoreError(f"invalid store directory: {out_dir!r}") from exc
    if not isinstance(raw, str):
        raise StoreError(f"invalid store directory: {out_dir!r}")
    if "\x00" in raw:
        raise StoreError(
            f"store directory contains a NUL character: {out_dir!r}"
        )
    if raw.strip() == "":
        raise StoreError("store directory must not be empty or whitespace")

    if os.altsep:
        components = raw.replace(os.altsep, os.sep).split(os.sep)
    else:
        components = raw.split(os.sep)
    while components and components[-1] == "":
        components.pop()
    if components and components[-1] in (".", ".."):
        raise StoreError(f"invalid store directory: {out_dir!r}")

    out_path = os.path.abspath(raw)
    parent = os.path.dirname(out_path)
    name = os.path.basename(out_path)
    if not name or parent == out_path:
        raise StoreError(f"invalid store directory: {out_dir!r}")
    try:
        name_bytes = os.fsencode(name)
    except UnicodeEncodeError as exc:
        raise StoreError(
            f"store directory basename is not encodable: {out_dir!r}"
        ) from exc
    if len(name_bytes) > 255:
        raise StoreError(
            f"store directory basename is longer than 255 bytes "
            f"({len(name_bytes)} bytes): {name!r}"
        )
    if not os.path.isdir(parent):
        raise StoreError(
            f"store parent directory does not exist or is not a directory: "
            f"{parent}"
        )

    if os.path.lexists(out_path):
        if os.path.islink(out_path):
            raise StoreError(f"refusing to replace symlink: {out_path}")
        if not os.path.isdir(out_path):
            raise StoreError(
                f"refusing to replace non-directory: {out_path}"
            )
        try:
            entries = os.listdir(out_path)
        except OSError as exc:
            raise StoreError(
                f"cannot inspect store directory {out_path}: {exc}"
            ) from exc
        if entries and not _is_complete_store(out_path):
            raise StoreError(
                f"refusing to replace non-store directory: {out_path}"
            )
    return out_path, parent, name


def write_store(
    out_dir: str,
    records: Iterable[dict],
    embedder_info: dict,
    failed_inputs: Iterable[Any] = (),
) -> dict:
    """Validate records, write a complete new store and return its manifest.

    Refuses with StoreError before writing or renaming anything when out_dir
    is empty or whitespace, contains a NUL character, is '.', '..' (or ends in
    such a component), a filesystem root, whose parent does not exist, whose
    basename is longer than 255 bytes, or when it exists as a file, symlink,
    or a directory that is neither empty nor a complete store (contains
    manifest.json with format "lab01-store/1"). It also refuses an empty record
    list, invalid records (including strings that cannot be encoded as UTF-8),
    and duplicate record ids or (source_id, section.number, ordinal) keys. An
    existing empty directory or complete store may be replaced.

    The new store is written in a fresh sibling temporary directory created
    with tempfile.mkdtemp using a ".<name>.tmp-" prefix (the name is shortened
    by encoded bytes at a character boundary so the component stays within
    255 bytes including the 8 random characters) with records.jsonl first and
    manifest.json last. To replace an existing store, a fresh holder directory
    created with tempfile.mkdtemp using a ".<name>.old-" prefix the same way is
    used: the old store is renamed into it, the new directory is renamed into
    place, and the holder is removed with shutil.rmtree(..., ignore_errors=True).
    A failure to remove the holder after the new store is installed is not an
    error and leaves a harmless .<name>.old-* directory behind. If installing
    the new directory fails, the old store is renamed back out of the holder
    and StoreError is raised. No pre-existing path is ever deleted except
    out_dir itself when it is empty or a store. This is not atomic against
    concurrent readers: a reader may fail transiently between the renames.
    Guaranteed: a directory without manifest.json is never presented as a
    store, and an existing store is left untouched when a write fails.
    """
    out_path, parent, name = _validate_out_dir(out_dir)

    records_list = list(records)
    if not records_list:
        raise StoreError("refusing to write a store with no records")

    if not isinstance(embedder_info, dict):
        raise StoreError("embedder_info must be an object")
    dim = embedder_info.get("dim")
    max_tokens = embedder_info.get("max_tokens")
    if not _is_int(dim) or dim < 1:
        raise StoreError("embedder_info.dim must be a positive integer")
    if not _is_int(max_tokens) or max_tokens < 1:
        raise StoreError("embedder_info.max_tokens must be a positive integer")

    bad_records: list[str] = []
    for index, record in enumerate(records_list):
        problems = validate_record(record, dim, max_tokens)
        if problems:
            record_id = record.get("id") if isinstance(record, dict) else "?"
            bad_records.append(
                f"record {index} ({record_id!r}): {'; '.join(problems)}"
            )
    if bad_records:
        raise StoreError("invalid record(s): " + " | ".join(bad_records))

    seen_ids: set[str] = set()
    seen_keys: set[tuple[str, int, int]] = set()
    for record in records_list:
        record_id = record["id"]
        if record_id in seen_ids:
            raise StoreError(f"duplicate record id: {record_id!r}")
        seen_ids.add(record_id)
        key = (
            record["source_id"],
            record["section"]["number"],
            record["ordinal"],
        )
        if key in seen_keys:
            raise StoreError(
                "duplicate record (source_id, section.number, ordinal): "
                f"{key!r}"
            )
        seen_keys.add(key)

    normalized_failed = _normalize_failed_inputs(failed_inputs)

    try:
        records_text = "".join(
            dumps_record(record) + "\n" for record in records_list
        )
        records_bytes = records_text.encode("utf-8")

        manifest = {
            "format": STORE_FORMAT,
            "write_complete": True,
            "record_count": len(records_list),
            "records_sha256": hashlib.sha256(records_bytes).hexdigest(),
            "vector_dim": dim,
            "embedder": json.loads(json.dumps(embedder_info)),
            "max_tokens_observed": max(r["tokens"] for r in records_list),
            "source_ids": sorted({r["source_id"] for r in records_list}),
            "failed_inputs": normalized_failed,
        }
        manifest_text = (
            json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False)
            + "\n"
        )
        manifest_bytes = manifest_text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise StoreError(
            f"store content is not encodable as UTF-8: {exc}"
        ) from exc

    temp_dir: str | None = None
    holder_dir: str | None = None
    old_inside: str | None = None
    moved_old = False
    installed = False

    try:
        try:
            temp_dir = tempfile.mkdtemp(
                prefix=_mkdtemp_prefix(name, ".tmp-"), dir=parent
            )
        except OSError as exc:
            raise StoreError(
                f"cannot create temporary directory in {parent}: {exc}"
            ) from exc
        try:
            with open(
                os.path.join(temp_dir, "records.jsonl"), "wb"
            ) as handle:
                handle.write(records_bytes)
            with open(
                os.path.join(temp_dir, "manifest.json"), "wb"
            ) as handle:
                handle.write(manifest_bytes)
        except OSError as exc:
            raise StoreError(
                f"cannot write temporary store {temp_dir}: {exc}"
            ) from exc

        if os.path.lexists(out_path):
            try:
                holder_dir = tempfile.mkdtemp(
                    prefix=_mkdtemp_prefix(name, ".old-"), dir=parent
                )
            except OSError as exc:
                raise StoreError(
                    f"cannot create holder directory in {parent}: {exc}"
                ) from exc
            old_inside = os.path.join(holder_dir, "old")
            try:
                os.rename(out_path, old_inside)
            except OSError as exc:
                raise StoreError(
                    f"cannot move existing store aside: {exc}"
                ) from exc
            moved_old = True

        try:
            os.rename(temp_dir, out_path)
        except OSError as exc:
            restore_error: OSError | None = None
            if moved_old and old_inside is not None:
                try:
                    os.rename(old_inside, out_path)
                    moved_old = False
                except OSError as rollback_exc:
                    restore_error = rollback_exc
            detail = f"cannot install new store at {out_path}: {exc}"
            if restore_error is not None:
                detail += (
                    f"; also failed to restore the previous store: "
                    f"{restore_error}"
                )
            raise StoreError(detail) from exc

        installed = True
        temp_dir = None
        if moved_old and holder_dir is not None:
            try:
                shutil.rmtree(holder_dir, ignore_errors=True)
            except Exception:
                pass
            holder_dir = None
            moved_old = False
        return manifest
    except BaseException:
        if not installed:
            if moved_old and old_inside is not None:
                if not os.path.lexists(out_path):
                    try:
                        os.rename(old_inside, out_path)
                        moved_old = False
                    except OSError:
                        pass
            if temp_dir is not None:
                try:
                    shutil.rmtree(temp_dir, ignore_errors=True)
                except Exception:
                    pass
            if holder_dir is not None and not moved_old:
                try:
                    shutil.rmtree(holder_dir, ignore_errors=True)
                except Exception:
                    pass
        raise


def read_store(store_dir: str) -> tuple[dict, list[dict]]:
    """Read and validate a store; raise StoreError if it is not a full store."""
    store_path = os.fspath(store_dir)
    if not os.path.isdir(store_path):
        raise StoreError(f"store directory not found: {store_dir}")

    manifest_path = os.path.join(store_path, "manifest.json")
    records_path = os.path.join(store_path, "records.jsonl")
    if not os.path.isfile(manifest_path):
        raise StoreError(f"missing manifest.json: {manifest_path}")
    if not os.path.isfile(records_path):
        raise StoreError(f"missing records.jsonl: {records_path}")

    try:
        with open(manifest_path, "rb") as handle:
            manifest_bytes = handle.read()
    except OSError as exc:
        raise StoreError(f"cannot read manifest.json: {exc}") from exc
    try:
        manifest_text = manifest_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StoreError(f"manifest.json is not valid UTF-8: {exc}") from exc
    try:
        manifest = json.loads(manifest_text)
    except (json.JSONDecodeError, ValueError) as exc:
        raise StoreError(f"manifest.json is not valid JSON: {exc}") from exc
    if not isinstance(manifest, dict):
        raise StoreError("manifest.json is not a JSON object")

    if manifest.get("format") != STORE_FORMAT:
        raise StoreError(
            f"manifest.json format is {manifest.get('format')!r}, "
            f"expected {STORE_FORMAT!r}"
        )
    if manifest.get("write_complete") is not True:
        raise StoreError("manifest.json write_complete is not true")

    try:
        with open(records_path, "rb") as handle:
            records_bytes = handle.read()
    except OSError as exc:
        raise StoreError(f"cannot read records.jsonl: {exc}") from exc

    actual_sha = hashlib.sha256(records_bytes).hexdigest()
    if manifest.get("records_sha256") != actual_sha:
        raise StoreError("manifest.json records_sha256 does not match file")

    try:
        records_text = records_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise StoreError(f"records.jsonl is not valid UTF-8: {exc}") from exc

    lines = records_text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    record_count = manifest.get("record_count")
    if not _is_int(record_count) or record_count != len(lines):
        raise StoreError(
            f"manifest.json record_count {record_count!r} differs from "
            f"{len(lines)} line(s) in records.jsonl"
        )

    records: list[dict] = []
    for line_number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except (json.JSONDecodeError, ValueError) as exc:
            raise StoreError(
                f"records.jsonl line {line_number} is not valid JSON: {exc}"
            ) from exc
        if not isinstance(record, dict):
            raise StoreError(
                f"records.jsonl line {line_number} is not a JSON object"
            )
        records.append(record)

    return manifest, records
