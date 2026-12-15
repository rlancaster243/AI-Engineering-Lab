#!/usr/bin/env python3
"""Ingest corpus files into the Lab 01 file-backed vector store (WP-3).

Implements docs/engineering/lab01-wp3-contract.md:
corpus files -> chunker.chunk_file -> check_token_limits -> embedder.embed
-> write_store. Python 3 standard library only; the model runtime is loaded
lazily by LocalOnnxEmbedder.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from typing import Any, Callable, Iterable

_HERE = os.path.dirname(os.path.abspath(__file__))
_LAB_DIR = os.path.dirname(_HERE)
for _subdir in ("chunker", "embedder"):
    _subpath = os.path.join(_LAB_DIR, _subdir)
    if _subpath not in sys.path:
        sys.path.insert(0, _subpath)

import chunker  # noqa: E402  (import after sys.path setup)
from embedder import (  # noqa: E402
    LocalOnnxEmbedder,
    ModelUnavailableError,
    TokenLimitError,
    check_token_limits,
)
from store import StoreError, write_store  # noqa: E402


USAGE = (
    "usage: python3 lab-01-document-assistant/store/ingest.py "
    "--model-dir DIR --out STORE_DIR [--source-id ID] FILE [FILE ...]"
)


@dataclass
class IngestResult:
    code: int
    chunks: int
    stored: int
    max_tokens: int
    failed_inputs: list
    dropped: int
    skipped_paragraphs: int


def _default_source_id(path: str) -> str:
    normalized = path.replace("\\", "/")
    name = normalized.rsplit("/", 1)[-1]
    return os.path.splitext(name)[0]


def _default_log(message: str) -> None:
    print(message, file=sys.stderr)


def _escape_unencodable(value: str) -> str:
    """Escape a string with backslashreplace if it is not valid UTF-8."""
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return value.encode("utf-8", errors="backslashreplace").decode("utf-8")
    return value


def _source_ids_for(paths: list[str], source_id: str | None) -> list[str]:
    if source_id is not None:
        return [source_id]
    return [_default_source_id(path) for path in paths]


def _duplicate_source_id(source_ids: list[str]) -> str | None:
    seen: set[str] = set()
    for source_id in source_ids:
        if source_id in seen:
            return source_id
        seen.add(source_id)
    return None


def ingest(
    paths: Iterable[str],
    out_dir: str,
    embedder: Any,
    source_id: str | None = None,
    log: Callable[[str], None] | None = None,
) -> IngestResult:
    """Chunk, check token limits, embed and write a complete store.

    Returns code 5 (and writes nothing) if write_store raises StoreError or
    OSError; an existing store is left untouched in that case.
    """
    if log is None:
        log = _default_log

    path_list = [os.fspath(path) for path in paths]

    if source_id is not None and len(path_list) != 1:
        log("error: --source-id is allowed only with exactly one FILE")
        return IngestResult(2, 0, 0, 0, [], 0, 0)

    if source_id is not None:
        source_ids = [source_id]
    else:
        source_ids = [_default_source_id(path) for path in path_list]

    duplicate = _duplicate_source_id(source_ids)
    if duplicate is not None:
        log(f"error: duplicate source_id: {duplicate}")
        return IngestResult(2, 0, 0, 0, [], 0, 0)

    all_chunks: list[dict] = []
    failed_inputs: list[dict] = []
    dropped_count = 0
    skipped_count = 0

    for path, path_source_id in zip(path_list, source_ids):
        source_name = path
        try:
            chunks, skipped, dropped = chunker.chunk_file(
                path, source_name=source_name, source_id=path_source_id
            )
        except (
            OSError,
            UnicodeDecodeError,
            UnicodeEncodeError,
            ValueError,
        ) as exc:
            reason = _escape_unencodable(str(exc))
            display_path = _escape_unencodable(path)
            log(f"ERROR {display_path}: {reason}")
            failed_inputs.append({"path": display_path, "reason": reason})
            continue

        for line_start, line_end in skipped:
            skipped_count += 1
            log(
                f"SKIP {source_name} lines {line_start}-{line_end}: "
                "no section"
            )
        for drop_id, problems in dropped:
            dropped_count += 1
            log(f"DROP {drop_id}: {'; '.join(problems)}")
        all_chunks.extend(chunks)

    def finish(code: int, stored: int, max_tokens: int) -> IngestResult:
        log(
            f"SUMMARY: files={len(path_list)} chunks={len(all_chunks)} "
            f"stored={stored} max_tokens={max_tokens} "
            f"dropped={dropped_count} errors={len(failed_inputs)}"
        )
        return IngestResult(
            code=code,
            chunks=len(all_chunks),
            stored=stored,
            max_tokens=max_tokens,
            failed_inputs=failed_inputs,
            dropped=dropped_count,
            skipped_paragraphs=skipped_count,
        )

    if not all_chunks:
        log("ERROR: no chunks to store")
        return finish(1, 0, 0)

    try:
        counts = check_token_limits(all_chunks, embedder)
    except TokenLimitError as exc:
        log(str(exc))
        return finish(4, 0, 0)
    except ModelUnavailableError as exc:
        log(f"ERROR: model unavailable: {exc}")
        return finish(3, 0, 0)

    records: list[dict] = []
    try:
        for index, chunk in enumerate(all_chunks):
            vector = embedder.embed(chunk["text"])
            record = dict(chunk)
            record["tokens"] = counts[index]
            record["vector"] = vector
            records.append(record)
        embedder_info = embedder.info()
    except ModelUnavailableError as exc:
        log(f"ERROR: model unavailable: {exc}")
        return finish(3, 0, 0)
    except TokenLimitError as exc:
        log(str(exc))
        return finish(4, 0, 0)

    try:
        manifest = write_store(
            out_dir, records, embedder_info, failed_inputs=failed_inputs
        )
    except (StoreError, OSError, UnicodeEncodeError) as exc:
        log(f"ERROR: store not written: {exc}")
        return finish(5, 0, 0)
    stored = len(records)
    max_tokens = manifest["max_tokens_observed"]
    code = 0 if not failed_inputs and dropped_count == 0 else 1
    return finish(code, stored, max_tokens)


def _usage_error(message: str) -> int:
    print(USAGE, file=sys.stderr)
    print(f"error: {message}", file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    """Command-line entry point; returns the process exit status."""
    if argv is None:
        argv = sys.argv[1:]

    model_dir: str | None = None
    out_path: str | None = None
    explicit_source_id: str | None = None
    files: list[str] = []

    index = 0
    total_args = len(argv)
    while index < total_args:
        arg = argv[index]
        if arg == "--":
            files.extend(argv[index + 1 :])
            break
        if arg == "--model-dir" or arg.startswith("--model-dir="):
            if arg.startswith("--model-dir="):
                model_dir = arg[len("--model-dir=") :]
            else:
                index += 1
                if index >= total_args:
                    return _usage_error("--model-dir requires a DIR")
                model_dir = argv[index]
        elif arg == "--out" or arg.startswith("--out="):
            if arg.startswith("--out="):
                out_path = arg[len("--out=") :]
            else:
                index += 1
                if index >= total_args:
                    return _usage_error("--out requires a PATH")
                out_path = argv[index]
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

    if model_dir is None:
        return _usage_error("--model-dir is required")
    if out_path is None:
        return _usage_error("--out is required")
    if not files:
        return _usage_error("no input FILE given")
    if explicit_source_id is not None and len(files) != 1:
        return _usage_error(
            "--source-id is allowed only with exactly one FILE"
        )

    source_ids = _source_ids_for(files, explicit_source_id)
    duplicate = _duplicate_source_id(source_ids)
    if duplicate is not None:
        return _usage_error(f"duplicate source_id: {duplicate}")

    try:
        embedder = LocalOnnxEmbedder(model_dir)
    except ModelUnavailableError as exc:
        print(f"ERROR: model unavailable: {exc}", file=sys.stderr)
        return 3

    result = ingest(
        files,
        out_path,
        embedder,
        source_id=explicit_source_id,
    )
    return result.code


if __name__ == "__main__":
    sys.exit(main())
