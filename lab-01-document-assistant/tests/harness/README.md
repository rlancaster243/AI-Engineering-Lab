# WP-1 test-set harness

`verify_test_set.py` is a Python 3 standard-library-only, read-only data check for
`tests/test-set.json` and `tests/corpus/pg43-chapters-1-5.txt`. It never writes a file.

## Usage

From the repository root:

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]
```

From inside the `lab-01-document-assistant` folder:

```sh
python3 tests/harness/verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]
```

- `REPO_LAB_DIR` is optional; the default is the `lab-01-document-assistant` folder two
  levels above the script, so both commands above work without a path argument. Relative
  `REPO_LAB_DIR` arguments are resolved against the current working directory; if that path
  does not exist, the script tries the repository root (three levels above the harness
  folder). An absolute path also works.
- `RAW_PG43_PATH` is optional and, if relative, is resolved against the current working
  directory. If given, the script re-applies the cleaning rules (CRLF to LF; cut after the
  first START marker line; cut before the first END marker line; strip; collapse 3+
  newlines to 2; START/END markers with optional `THE ` or `THIS ` are accepted), then
  checks the raw file's sha256 and byte count against `corpus.raw_sha256` and
  `corpus.raw_bytes`, the cleaned-text sha256 against `corpus.cleaned_text_sha256`, the
  cleaned line and word counts against `corpus.cleaned_text_lines` and
  `corpus.cleaned_text_words`, and that the excerpt equals cleaned lines
  `cleaned_text_line_start..cleaned_text_line_end` plus a final newline.
- Output is one `PASS`/`FAIL` line per check followed by `FAILS: n`. Exit code is 1 if any
  check fails, else 0.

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

Command (from the repository root): `python3 lab-01-document-assistant/tests/harness/verify_test_set.py`

The same output is produced from inside `lab-01-document-assistant` by
`python3 tests/harness/verify_test_set.py`.

```text
PASS chapter headings: 5 expected headings, ordered, alone, blank-surrounded
PASS corpus sha256 equals corpus.excerpt.sha256
PASS corpus word count equals corpus.excerpt.words
PASS every question is a JSON object
PASS every question answerable is true or false
PASS counts: total 20 in questions and file
PASS counts: answerable 16 in questions and file
PASS counts: unanswerable 4 in questions and file
PASS every question id is a Qdd string
PASS question ids are unique
PASS question ids are Q01..Q20 in order
PASS answerable flags: Q01..Q16 true, Q17..Q20 false
PASS every question has a non-empty string question
PASS question strings are unique
PASS every answerable question has a gold_passage object
PASS every unanswerable question has gold_passage null
PASS every unanswerable question has a near_miss_passage object
PASS Q01 gold_passage lines 3-20: verbatim, one paragraph, unique, chapter, paragraph
PASS Q02 gold_passage lines 22-38: verbatim, one paragraph, unique, chapter, paragraph
PASS Q03 gold_passage lines 53-64: verbatim, one paragraph, unique, chapter, paragraph
PASS Q04 gold_passage lines 77-139: verbatim, one paragraph, unique, chapter, paragraph
PASS Q05 gold_passage lines 143-151: verbatim, one paragraph, unique, chapter, paragraph
PASS Q06 gold_passage lines 161-168: verbatim, one paragraph, unique, chapter, paragraph
PASS Q07 gold_passage lines 195-202: verbatim, one paragraph, unique, chapter, paragraph
PASS Q08 gold_passage lines 229-257: verbatim, one paragraph, unique, chapter, paragraph
PASS Q09 gold_passage lines 290-295: verbatim, one paragraph, unique, chapter, paragraph
PASS Q10 gold_passage lines 347-351: verbatim, one paragraph, unique, chapter, paragraph
PASS Q11 gold_passage lines 372-378: verbatim, one paragraph, unique, chapter, paragraph
PASS Q12 gold_passage lines 550-557: verbatim, one paragraph, unique, chapter, paragraph
PASS Q13 gold_passage lines 583-591: verbatim, one paragraph, unique, chapter, paragraph
PASS Q14 gold_passage lines 682-685: verbatim, one paragraph, unique, chapter, paragraph
PASS Q15 gold_passage lines 723-729: verbatim, one paragraph, unique, chapter, paragraph
PASS Q16 gold_passage lines 839-845: verbatim, one paragraph, unique, chapter, paragraph
PASS Q17 near_miss_passage lines 3-20: verbatim, one paragraph, unique, chapter, paragraph
PASS Q17 absence_terms is a JSON array
PASS Q17 absence_regex is a JSON array
PASS Q17 has at least one non-empty absence term or regex
PASS Q17 absence term 'Gabriel': 0 case-insensitive matches
PASS Q18 near_miss_passage lines 617-652: verbatim, one paragraph, unique, chapter, paragraph
PASS Q18 absence_terms is a JSON array
PASS Q18 absence_regex is a JSON array
PASS Q18 has at least one non-empty absence term or regex
PASS Q18 absence regex '\\b1[5-9][0-9]{2}\\b': 0 case-insensitive matches
PASS Q19 near_miss_passage lines 776-799: verbatim, one paragraph, unique, chapter, paragraph
PASS Q19 absence_terms is a JSON array
PASS Q19 absence_regex is a JSON array
PASS Q19 has at least one non-empty absence term or regex
PASS Q19 absence term 'potion': 0 case-insensitive matches
PASS Q19 absence term 'powder': 0 case-insensitive matches
PASS Q19 absence term 'draught': 0 case-insensitive matches
PASS Q19 absence term 'tincture': 0 case-insensitive matches
PASS Q19 absence term 'transform': 0 case-insensitive matches
PASS Q20 near_miss_passage lines 267-277: verbatim, one paragraph, unique, chapter, paragraph
PASS Q20 absence_terms is a JSON array
PASS Q20 absence_regex is a JSON array
PASS Q20 has at least one non-empty absence term or regex
PASS Q20 absence term 'Hastie': 0 case-insensitive matches
FAILS: 0
```

Exit code: 0.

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
- Raw-mode run: in the integrated tree the `RAW_PG43_PATH` branch was run end-to-end
  against the real Gutenberg #43 raw file with
  `python3 tests/harness/verify_test_set.py repo/lab-01-document-assistant source/pg43.txt`;
  the recorded evidence (`docs/engineering/returns/evidence/harness-output-with-raw.txt`)
  reports 64 PASS and `FAILS: 0` (pre-revision script), verifying the raw/cleaned hashes,
  counts, and excerpt lines. That raw file and evidence file are not present in this worker
  worktree and network access is out of scope here, so raw mode was not rerun after this
  revision; the six raw-mode checks were exercised in a scratch copy with synthetic raw
  bytes. The pinned upstream `clean.py` source was not available here for a line-by-line
  comparison of `clean_raw`.
- Coverage gap (non-exhaustive absence checks): the absence checks only validate the
  terms and regexes listed in `tests/test-set.json`. They are not exhaustive: Q19 does not
  list `liquid`/`dose` (both have 0 matches today) and Q18 uses the broad
  `\b1[5-9][0-9]{2}\b` (0 matches). Those fields are in `tests/test-set.json`, outside the
  harness-owned path, so they were not changed here.
