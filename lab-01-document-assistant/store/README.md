# WP-3 store and ingest

A store turns the chunker's records into vectors and writes them to a
file-backed store that can be read back without searching or ranking anything.
The binding specification is
`docs/engineering/lab01-wp3-contract.md`. `store.py` and `ingest.py` use only
the Python 3 standard library; the model runtime (`onnxruntime`, `tokenizers`,
`numpy`) is imported lazily by `embedder.LocalOnnxEmbedder`.

## Files in the store directory

A store is a directory with exactly two files:

- `records.jsonl` -- one JSON object per line, UTF-8, newline-terminated,
  written with `json.dumps(record, sort_keys=True, ensure_ascii=False)`. Records
  are in the order the chunker emitted them (files in the order given, then
  chunk order). `manifest.json` is written last; a directory without
  `manifest.json` is not a store.
- `manifest.json` -- UTF-8 JSON with `indent=2, sort_keys=True, ensure_ascii=False`
  and a final newline.

### Record format

Each record keeps every key of the chunker record unchanged:
`id`, `source_id`, `source`, `section` (`number`, `title`), `ordinal`,
`line_start`, `line_end`, `text`, `text_sha256`, `word_count` (there is no
`page` key; DEV-10), plus:

- `tokens`: integer token count for the chunk text, `1 <= tokens <= max_tokens`.
- `vector`: list of exactly `vector_dim` finite floats, L2 norm 1 within 1e-4
  after the JSON round trip. Every component must be exactly a Python `float`
  (`type(x) is float`); bools, integers, NaN and infinity are not valid vector
  values.

### Manifest format

`manifest.json` contains:

| key | value |
|---|---|
| `format` | `"lab01-store/1"` |
| `write_complete` | `true` (written only after `records.jsonl` is complete) |
| `record_count` | number of records in `records.jsonl` |
| `records_sha256` | SHA-256 of the bytes of `records.jsonl` |
| `vector_dim` | integer vector dimension |
| `embedder` | the embedder's `info()` object (`model_id`, `revision`, `dim`, `max_tokens`, `pooling`, `normalized`, `weights_sha256`, `tokenizer_sha256`) |
| `max_tokens_observed` | maximum `tokens` over the stored records |
| `source_ids` | sorted list of distinct `source_id` values in the store |
| `failed_inputs` | list of `{"path", "reason"}` objects for inputs that could not be read, in input order |

There are no timestamps, host names or output path in either file; input
paths are stored exactly as given on the command line (the record `source`
and `failed_inputs[].path`) and may be absolute. The same inputs given by the
same relative paths with the same model therefore produce byte-identical
files.

`write_store` validates every record before writing anything. It refuses with
`StoreError`, before writing or renaming anything, when:

- the record list is empty, or any record is invalid (including a string that
  cannot be encoded as UTF-8, such as a lone surrogate from a non-UTF-8 POSIX
  file name or a JSON `\ud800` escape);
- two records have the same `id`, or the same (`source_id`,
  `section.number`, `ordinal`);
- `out_dir` is empty or whitespace, contains a NUL character, is `.` or `..`
  (or ends in a path component `.` or `..`), or is a filesystem root;
- the parent directory of `out_dir` does not exist;
- the basename of `out_dir` is longer than 255 bytes in its filesystem
  encoding (refused up front with `StoreError` saying the basename is longer
  than 255 bytes);
- `out_dir` already exists as a file, a symlink, or a directory that is
  neither empty nor a complete store (a directory containing `manifest.json`
  whose `format` is `"lab01-store/1"`).

An existing empty directory or an existing complete store may be replaced; a
non-store directory and everything in it is never touched. No pre-existing
path is ever deleted except `out_dir` itself when it is empty or a store.
`write_store` writes the new store into a fresh sibling temporary directory
created with `tempfile.mkdtemp` and a `.<shortened name>.tmp-` prefix
(`records.jsonl` first, `manifest.json` last). To replace an existing store it
creates a fresh holder directory next to `out_dir` the same way with an `.old-`
prefix, renames the old store into the holder, renames the new directory into
`out_dir`, and removes the holder with `shutil.rmtree(..., ignore_errors=True)`.
The `<shortened name>` is the basename cut at a character boundary by encoded
bytes, not characters, so that the whole component (prefix plus the 8 random
characters `mkdtemp` appends) is at most 255 bytes: at most 241 encoded bytes
of the name are kept. Any valid basename of at most 255 bytes therefore works,
including 255-byte basenames and multibyte names such as 61 copies of a
4-byte character; basenames over 255 bytes are refused up front with
`StoreError`. If installing the new directory fails, the old store is renamed
back out of the holder and `StoreError` is raised, so the previous store is
intact. Once the new directory is in place the new store is kept; a failure or
partial failure to remove the holder (for example a read-only subdirectory in
the old store) is not an error and leaves a harmless `.<shortened name>.old-*`
directory behind. This is not atomic against concurrent readers: a reader may
fail transiently between the renames. What is guaranteed: a directory without
`manifest.json` is never presented as a store, and when a write fails the
temporary directory created by that call is removed and any existing store is
left untouched.
`read_store` raises `StoreError` if either file is missing, is not valid UTF-8
or JSON, `format` is wrong, `write_complete` is not true, `record_count` or
`records_sha256` disagrees with `records.jsonl`, or a line is not a JSON
object.

## How to run ingest on the Mesh computer

The model files (`model.onnx`, `tokenizer.json`) live outside the repo; the
model runtime lives in the venv. Run from the repo root so the record `source`
path is repo-relative, matching the committed store:

```
/workspace/ai-eng-lab-models/venv313/bin/python \
  lab-01-document-assistant/store/ingest.py \
  --model-dir /workspace/ai-eng-lab-models/jina-v2-small-en \
  --out lab-01-document-assistant/store/output/pg43-chapters-1-5.store \
  lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt
```

CLI form:

```
python3 store/ingest.py --model-dir DIR --out STORE_DIR [--source-id ID] FILE...
```

- At least one `FILE` is required.
- `--source-id ID` overrides the default file-stem source id and is valid only
  with exactly one `FILE`.
- Duplicate source ids are a usage error.
- The default source id is the file stem. Input paths are stored exactly as
  given on the command line: the record `source` and `failed_inputs[].path`
  keep the given path unchanged, and they may be absolute (so the same relative
  paths give byte-identical files).
- `ingest.py` adds `../chunker` and `../embedder` relative to its own location
  to `sys.path`. The stock `python3` can run store reads and chunking, but the
  real `LocalOnnxEmbedder` needs the venv Python where `onnxruntime`,
  `tokenizers` and `numpy` are installed. No network is used.

The pipeline is: corpus files -> `chunker.chunk_file` -> `check_token_limits`
on all chunks -> `embedder.embed` for each chunk in order -> `write_store`.
Unreadable files or bad UTF-8 are logged as `ERROR <path>: <reason>`, recorded
in `failed_inputs`, and skipped (the exit code becomes 1 while the other files
are stored). An input path whose handling raises `UnicodeEncodeError` or
`ValueError` (for example a lone surrogate or NUL passed through the Python
API) is treated the same way; if the path is not encodable as UTF-8 it is
escaped with `backslashreplace` in the `ERROR` line and in `failed_inputs`.
`SKIP` and `DROP` diagnostic lines use the same format as `chunker.py`. If
`write_store` raises `StoreError` or `OSError`, ingest logs
`ERROR: store not written: <reason>`, writes nothing, leaves any existing
store untouched, and returns exit code 5 (the SUMMARY line then has
`stored=0`). Each run ends with:

```
SUMMARY: files=<n> chunks=<n> stored=<n> max_tokens=<n> dropped=<n> errors=<n>
```

### Byte-identical rebuilds

Rebuilding from the same inputs in the same order with the same embedder
produces byte-identical `records.jsonl` and `manifest.json`. There are no
timestamps, host names or output path in either file; input paths are stored
exactly as given and may be absolute, so byte-identical rebuilds assume the
same input path strings (for example the same relative paths from the same
working directory). Records are written with `sort_keys=True`, and the
embedder is deterministic. Re-running ingest replaces the previous store
whole; there is no incremental patch.

### Exit codes

| code | meaning |
|---|---|
| `0` | all chunks embedded and stored; no unreadable input and no dropped chunk |
| `1` | partial store (some input unreadable or some chunk dropped; the store holds the rest and lists `failed_inputs`), or nothing to store (no chunks at all, no store written) |
| `2` | usage error (bad or missing options, missing `--model-dir` or `--out`, no FILE, `--source-id` with more than one FILE, or duplicate source ids) |
| `3` | model unavailable (ES-3: `LocalOnnxEmbedder` raised `ModelUnavailableError`); no store is written and any existing store is left untouched |
| `4` | a chunk exceeds the embedder's token limit (`TokenLimitError`); no store is written and any existing store is left untouched |
| `5` | the store could not be written (`StoreError` or `OSError` from `write_store`, including the refusal rules above and text or paths that cannot be encoded as UTF-8); nothing is written and any existing store is left untouched |

Exit codes are 0, 1, 2, 3, 4 and 5. Exit code 4 is a loud failure: nothing is
ever truncated, shortened or split to fit the token limit.

## What this folder does NOT do

- No retrieval, search, ranking, query embedding path, or generation -- those
  belong to WP-4 and later. There is no retrieval function in WP-3.
- No chunking rules, re-chunking, id changes or splitting of paragraphs; it
  calls `chunker.chunk_file` and uses its records as emitted.
- No truncation of over-limit text; an over-limit chunk fails with code 4.
- No incremental updates, patching or migration; the store is rebuilt whole
  from the corpus.
- No model download or network access; `embedder/fetch_model.py` is the model
  fetcher (run manually, or by the conditional `real-model-check` CI job).
- No page numbers (DEV-10): provenance is source, section, paragraph ordinal
  and line range.
- No secrets, environment credentials or auth files are read or written.
