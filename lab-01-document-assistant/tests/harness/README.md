# WP-1 test-set harness

`verify_test_set.py` is a Python 3 standard-library-only, read-only data check for
`tests/test-set.json` and `tests/corpus/pg43-chapters-1-5.txt`. It never writes a file.

## Usage

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]
```

- `REPO_LAB_DIR` is optional; the default is the `lab-01-document-assistant` folder two
  levels above the script. Relative arguments are resolved against the current working
  directory; if that path does not exist, the script tries the repository root (three
  levels above the harness folder). The command above therefore works from the repository
  root or from inside the lab folder, and an absolute path also works.
- `RAW_PG43_PATH` is optional and, if relative, is resolved against the current working
  directory. If given, the script re-applies the cleaning rules (CRLF to LF; cut after the
  first START marker line; cut before the first END marker line; strip; collapse 3+
  newlines to 2), then checks the raw file's sha256 and byte count against
  `corpus.raw_sha256` and `corpus.raw_bytes`, the cleaned-text sha256 against
  `corpus.cleaned_text_sha256`, the cleaned line and word counts against
  `corpus.cleaned_text_lines` and `corpus.cleaned_text_words`, and that the excerpt equals
  cleaned lines `cleaned_text_line_start..cleaned_text_line_end` plus a final newline.
- Output is one `PASS`/`FAIL` line per check followed by `FAILS: n`. Exit code is 1 if any
  check fails, else 0.

Checks: chapter headings are the 5 expected headings, ordered, alone, and blank-surrounded;
corpus sha256 and word count match `corpus.excerpt`; counts are 20/16/4 and agree with the
file; every question is a JSON object with a boolean `answerable` field; every id is a
`Qdd` string and ids are unique; every question string is a non-empty string and question
strings are unique; answerable questions have a `gold_passage` object and unanswerable
ones have `gold_passage: null`, a `near_miss_passage` object, and at least one non-empty
absence term or regex; absence terms (case-insensitive) and regexes are valid non-empty
strings with zero corpus matches; each passage is a JSON object whose text equals its
corpus lines joined with `\n`, is one blank-line-delimited paragraph, occurs exactly once,
and matches the nearest preceding chapter heading and its 1-based paragraph number.
Malformed values produce `FAIL` lines rather than tracebacks.

## Last run

Command: `python3 lab-01-document-assistant/tests/harness/verify_test_set.py`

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
PASS Q17 has at least one non-empty absence term or regex
PASS Q17 absence term 'Gabriel': 0 case-insensitive matches
PASS Q18 near_miss_passage lines 617-652: verbatim, one paragraph, unique, chapter, paragraph
PASS Q18 has at least one non-empty absence term or regex
PASS Q18 absence regex '\\b1[5-9][0-9]{2}\\b': 0 matches
PASS Q19 near_miss_passage lines 776-799: verbatim, one paragraph, unique, chapter, paragraph
PASS Q19 has at least one non-empty absence term or regex
PASS Q19 absence term 'potion': 0 case-insensitive matches
PASS Q19 absence term 'powder': 0 case-insensitive matches
PASS Q19 absence term 'draught': 0 case-insensitive matches
PASS Q19 absence term 'tincture': 0 case-insensitive matches
PASS Q19 absence term 'transform': 0 case-insensitive matches
PASS Q20 near_miss_passage lines 267-277: verbatim, one paragraph, unique, chapter, paragraph
PASS Q20 has at least one non-empty absence term or regex
PASS Q20 absence term 'Hastie': 0 case-insensitive matches
FAILS: 0
```

Exit code: 0.

## Findings

All checks pass on the current files (`FAILS: 0`). The earlier review gaps (unchecked
empty absence lists, optional `near_miss_passage`, null/blank id and question uniqueness
false-passes, non-dict passage tracebacks, and unverified raw/cleaned corpus fields) are
covered by the checks above.

- Coverage gap (default mode): without `RAW_PG43_PATH` the script can verify only the
  excerpt fields it can compute directly from the excerpt file (`corpus.excerpt.sha256`
  and `corpus.excerpt.words`). The recorded `corpus.raw_sha256`, `corpus.raw_bytes`,
  `corpus.cleaned_text_sha256`, `corpus.cleaned_text_words`, and
  `corpus.cleaned_text_lines` are not cross-checked in default mode; all of them are
  checked when `RAW_PG43_PATH` is supplied.
- Coverage gap (raw branch): no raw Project Gutenberg #43 file is present in the worktree
  and network access is out of scope, so the optional `RAW_PG43_PATH` branch was not
  exercised end-to-end in the recorded run. `clean_raw` was sanity-checked in memory on a
  synthetic CRLF/marker sample (it cut both markers and collapsed 3+ newlines to 2), and
  the raw/cleaned hash and count checks were exercised in memory against synthetic raw
  bytes, but the real Gutenberg file's marker variant and cleaning match to the pinned
  upstream `clean.py`, and the recorded raw/cleaned hashes, remain unverified.
