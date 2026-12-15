# WP-1 test-set harness

`verify_test_set.py` is a Python 3 standard-library-only, read-only data check for
`tests/test-set.json` and `tests/corpus/pg43-chapters-1-5.txt`. It never writes a file.

## Usage

Default mode (excerpt checks only), from the repository root:

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py
```

Default mode, from inside the `lab-01-document-assistant` folder:

```sh
python3 tests/harness/verify_test_set.py
```

Both commands default `REPO_LAB_DIR` to the `lab-01-document-assistant` folder (two
directories above the script's `tests/harness` folder), so no path argument is needed.

Raw mode (excerpt plus raw/cleaned-corpus checks) needs a local copy of the upstream
Project Gutenberg #43 file from <https://www.gutenberg.org/cache/epub/43/pg43.txt>; that
file is not stored in this repository. Pass the lab folder and the path to the downloaded
raw file.

From the repository root:

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py \
  lab-01-document-assistant /path/to/pg43.txt
```

From inside the `lab-01-document-assistant` folder:

```sh
python3 tests/harness/verify_test_set.py . /path/to/pg43.txt
```

Replace `/path/to/pg43.txt` with the path to the downloaded raw file; an absolute path or
a path relative to the current working directory works in either form.

- `REPO_LAB_DIR` is optional; the default is the `lab-01-document-assistant` folder two
  levels above the script, so both default-mode commands above work without a path
  argument. Relative `REPO_LAB_DIR` arguments are resolved against the current working
  directory; if that path does not exist, the script tries the repository root (three
  levels above the harness folder). An absolute path also works.
- `RAW_PG43_PATH` is optional and, if relative, is resolved against the current working
  directory. If given, the script re-applies the cleaning rules (CRLF to LF; cut after the
  first START marker line; cut before the first END marker line; strip; collapse 3+
  newlines to 2; START/END markers with optional `THE ` or `THIS ` are accepted), then
  checks the raw file's sha256 and byte count against `corpus.raw_sha256` and
  `corpus.raw_bytes`, the cleaned-text sha256 against `corpus.cleaned_text_sha256`, the
  cleaned line and word counts against `corpus.cleaned_text_lines` and
  `corpus.cleaned_text_words`, and that the excerpt equals cleaned lines
  `cleaned_text_line_start..cleaned_text_line_end` plus a final newline.
- Output is one `PASS`/`FAIL` line per check followed by `FAILS: n`. Exit code is 0 if
  every check passes, 1 if any check fails (including unreadable or invalid input files),
  and 2 if too many command-line arguments are given.

Checks: chapter headings are the 5 expected headings, ordered, alone, and blank-surrounded;
corpus sha256 and word count match `corpus.excerpt`; counts are 20/16/4 and agree with the
file; every question is a JSON object with a boolean `answerable` field; every id is a
`Qdd` string, ids are unique and are exactly `Q01..Q20` in order; the `answerable` flags
are true for Q01..Q16 and false for Q17..Q20; every question string is a non-empty string
and question strings are unique; answerable questions have a `gold_passage` object and
unanswerable ones have `gold_passage: null`, a `near_miss_passage` object, JSON arrays for
`absence_terms` and `absence_regex`, and at least one non-empty absence term or regex;
absence terms and regexes are valid non-empty strings with zero case-insensitive corpus
matches; each passage is a JSON object whose text equals its corpus lines joined with `\n`,
is one blank-line-delimited paragraph, occurs exactly once, and matches the nearest
preceding chapter heading and its 1-based paragraph number. Integer fields (`chapter`,
`paragraph_in_chapter`, line numbers, counts, recorded word/line/byte counts) must be JSON
integers, not booleans or floats. Malformed values and unreadable or invalid UTF-8/JSON
input files produce `FAIL` lines with exit code 1 rather than tracebacks.

## Last run

The last run of this revision used the commands above. From the repository root,
`python3 lab-01-document-assistant/tests/harness/verify_test_set.py` exited 0 with
`FAILS: 0`; the same result is produced from inside `lab-01-document-assistant` by
`python3 tests/harness/verify_test_set.py`. Raw mode was also run end-to-end against the
real Gutenberg #43 file using both documented raw-mode command forms and exited 0 with
`FAILS: 0`.

The full PASS transcript and PASS count are not embedded here because the PASS count
changes when `tests/test-set.json` changes. Recorded runs are kept, relative to the
`lab-01-document-assistant` folder, in
`docs/engineering/returns/evidence/harness-output.txt` (default mode) and
`docs/engineering/returns/evidence/harness-output-with-raw.txt` (raw mode).

## Findings

All checks pass on the current files (`FAILS: 0`). The earlier review gaps (unchecked
empty absence lists, optional `near_miss_passage`, null/blank id and question uniqueness
false-passes, non-dict passage tracebacks, unchecked id sequence/answerable split,
unvalidated absence container types, boolean/float integer fields, uncaught unreadable-input
errors, and unverified raw/cleaned corpus fields) are covered by the checks above.

- Coverage gap (default mode): without `RAW_PG43_PATH` the script can verify only the
  excerpt fields it can compute directly from the excerpt file (`corpus.excerpt.sha256`
  and `corpus.excerpt.words`). The recorded `corpus.raw_sha256`, `corpus.raw_bytes`,
  `corpus.cleaned_text_sha256`, `corpus.cleaned_text_words`, and
  `corpus.cleaned_text_lines` are not cross-checked in default mode; all of them are
  checked when `RAW_PG43_PATH` is supplied.
- Raw-mode checks: the raw Gutenberg #43 file is not stored in this repository, so the six
  raw/cleaned checks (raw sha256, raw byte count, cleaned-text sha256, cleaned line count,
  cleaned word count, and excerpt equals cleaned lines) run only when `RAW_PG43_PATH` is
  supplied. Raw mode was run end-to-end against the upstream file; its recorded output is
  `docs/engineering/returns/evidence/harness-output-with-raw.txt`. The pinned upstream
  `clean.py` source was not available here for a line-by-line comparison of `clean_raw`,
  so the cleaning reimplementation is checked only against the recorded hashes, counts,
  and excerpt.
- Coverage gap (non-exhaustive absence checks): the absence checks only validate the
  terms and regexes listed in `tests/test-set.json`. They are not exhaustive: Q19 does not
  list `liquid`/`dose` (both have 0 matches today) and Q18 uses the broad
  `\b1[5-9][0-9]{2}\b` (0 matches). Those fields are in `tests/test-set.json`, outside the
  harness-owned path, so they were not changed here.
