# WP-1 test-set harness

`verify_test_set.py` is a Python 3 standard-library-only, read-only data check for
`tests/test-set.json`, the corpus excerpt `tests/corpus/pg43-chapters-1-5.txt`, and the
full cleaned book `tests/corpus/pg43-cleaned-full.txt`. It uses only the standard
library, makes no network or pip calls, and never writes a file.

## Usage

From the repository root (the directory that contains `lab-01-document-assistant/`):

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant
```

The single argument is the lab directory. The same default mode also works without an
argument from the repository root, or from inside the lab folder:

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py
python3 tests/harness/verify_test_set.py
```

Raw mode (full-book checks plus raw/cleaned-corpus checks) needs a local copy of the
upstream Project Gutenberg #43 file from
<https://www.gutenberg.org/cache/epub/43/pg43.txt>; that raw file is not stored in this
repository. Pass the lab folder and the path to the downloaded raw file:

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py \
  lab-01-document-assistant /path/to/pg43.txt
```

From inside the `lab-01-document-assistant` folder:

```sh
python3 tests/harness/verify_test_set.py . /path/to/pg43.txt
```

- `REPO_LAB_DIR` defaults to the `lab-01-document-assistant` folder two levels above the
  script's `tests/harness` folder. A relative `REPO_LAB_DIR` is resolved against the
  current working directory; if that path does not exist, the script tries the
  repository root (three levels above the harness folder). Absolute paths also work.
- `RAW_PG43_PATH` is optional and, if relative, is resolved against the current working
  directory. When given, the script re-applies the cleaning rules (CRLF to LF; cut after
  the first START marker line; cut before the first END marker line; strip; collapse 3+
  newlines to 2; START/END markers with optional `THE ` or `THIS ` are accepted), then
  checks the raw file's sha256 and byte count against `corpus.raw_sha256` and
  `corpus.raw_bytes`, the cleaned-text sha256 against `corpus.cleaned_text_sha256`, the
  cleaned line and word counts against `corpus.cleaned_text_lines` and
  `corpus.cleaned_text_words`, that the excerpt equals cleaned lines
  `cleaned_text_line_start..cleaned_text_line_end` plus a final newline, and that the
  re-derived cleaned text equals the committed `tests/corpus/pg43-cleaned-full.txt`.
  If `test-set.json` has a non-object JSON root or a non-object `corpus` field, raw-mode
  checks are skipped with a `FAIL` line instead of raising an error.

### Held-out question file

`--heldout PATH` is optional and may appear anywhere in the argument list (including
before or after the positional arguments); it is removed before the existing positional
parsing. A relative `PATH` is resolved like `REPO_LAB_DIR` (current working directory
first, then the repository root). Without `--heldout`, the script's behaviour and output
are unchanged. With it, after the existing checks, the script runs the held-out checks on
`PATH`, prints each held-out result as `heldout PASS ...` or `heldout FAIL ... -- ...`,
counts those lines in the same final `SUMMARY` line, and exits 1 on any failure.

The CI command is:

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant --heldout lab-01-document-assistant/tests/test-set-heldout.json
```

An unreadable, non-UTF-8, or invalid-JSON held-out file (or a non-object JSON root)
produces a `heldout FAIL` line rather than a traceback.

### Fresh question file

`--fresh PATH` is optional and may appear anywhere in the argument list (including before
or after the positional arguments and together with `--heldout`); it is removed before the
existing positional parsing. A relative `PATH` is resolved like `REPO_LAB_DIR` (current
working directory first, then the repository root). Without `--fresh`, the script's
behaviour and output are unchanged. With it, after the existing checks (and the held-out
checks if requested), the script runs the WP-4c fresh checks on `PATH`, prints each fresh
result as `fresh PASS ...` or `fresh FAIL ... -- ...`, counts those lines in the same
final `SUMMARY` line, and exits 1 on any failure.

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant \
  --fresh /path/to/test-set-fresh.json
```

A missing, unreadable, non-UTF-8, or invalid-JSON fresh file, or a non-object JSON root,
produces a `fresh FAIL` line rather than a traceback. The fresh file's SHA-256 is computed
over the bytes on disk and must match the line
`SHA256 (tests/test-set-fresh.json): <64 lowercase hex>` in
`docs/engineering/lab01-wp4c-fresh-set.md` (relative to `REPO_LAB_DIR`); a missing doc,
missing/malformed line, or mismatch is a `fresh FAIL`.

The tests for this mode are in `tests/harness/tests/test_verify_fresh.py` (standard
library `unittest`; synthetic fixtures in a temporary directory):

```sh
python3 -B -m unittest discover -s lab-01-document-assistant/tests/harness/tests -p 'test_verify_fresh.py'
```

## Checks

The script performs these checks and prints one `PASS`/`FAIL` line for each:

- Excerpt chapter headings are the 5 expected headings, ordered, alone, and
  blank-surrounded.
- `test-set.json` is a JSON object and its corpus metadata (`corpus`, `corpus.excerpt`,
  `corpus.full_text`) are JSON objects; excerpt sha256 and word count match
  `corpus.excerpt.sha256` and `corpus.excerpt.words`.
- `corpus.raw_bytes` is a positive JSON integer; `corpus.cleaned_text_lines` and
  `corpus.cleaned_text_words` are JSON integers (not booleans, strings, or floats)
  equal to `corpus.full_text.lines` and `corpus.full_text.words` and to the actual
  line and word counts of the committed `tests/corpus/pg43-cleaned-full.txt`.
- The full cleaned book file exists and is readable UTF-8; its sha256 equals both
  `corpus.cleaned_text_sha256` and `corpus.full_text.sha256`; its byte, word, and line
  counts equal `corpus.full_text.bytes`, `corpus.full_text.words`, and
  `corpus.full_text.lines`; and the excerpt equals full-book lines
  `corpus.excerpt.cleaned_text_line_start..corpus.excerpt.cleaned_text_line_end`
  plus one final newline (so the excerpt is a slice of the full book).
- Questions/counts/ids/answerable flags: every question is a JSON object with a boolean
  `answerable` field; counts are 20 total, 16 answerable, 4 unanswerable and agree with
  the file; every id is a `Qdd` string, unique, and exactly `Q01..Q20` in order; the
  `answerable` flags are true for Q01..Q16 and false for Q17..Q20; every question
  string is non-empty and question strings are unique.
- Structural fields: answerable questions have a `gold_passage` object; unanswerable
  questions have `gold_passage: null` and a `near_miss_passage` object.
- Every gold or near-miss passage is a JSON object whose text equals its excerpt lines
  joined with `\n`, is one blank-line-delimited paragraph, occurs exactly once in the
  excerpt, and matches the nearest preceding chapter heading and its 1-based paragraph
  number.
- Every answerable question's `gold_passage` text also occurs exactly once in the full
  cleaned book.
- Every unanswerable question has `absence_scope` equal to `"full_book"`, its
  `near_miss_passage` verifies with the same passage checks as above, and it has at
  least one non-empty absence check among `absence_terms` (list of strings),
  `absence_regex` (list of strings), and `absence_surname_check` (JSON object with a
  non-empty string `surname` and a list-of-strings
  `allowed_capitalized_preceding_words`).
- Absence checks are evaluated against the full cleaned book: `absence_terms` must have
  zero case-insensitive whole-word matches, `absence_regex` must be valid and have zero
  case-insensitive matches, and every whole-word occurrence of a surname must occur at
  least once in the full book (not vacuous) and must not be immediately preceded by a
  whitespace-delimited bare capitalized word (`^[A-Z][a-z]+$`) unless that word is in
  `allowed_capitalized_preceding_words`.
- Integer fields (`chapter`, `paragraph_in_chapter`, line numbers, counts, recorded
  word/line/byte counts, `corpus.raw_bytes`, `corpus.cleaned_text_lines`, and
  `corpus.cleaned_text_words`) must be JSON integers, not booleans, strings, or floats;
  `corpus.raw_bytes` must be positive. Malformed values and unreadable, missing, or
  invalid UTF-8/JSON input files produce `FAIL` lines with exit code 1 rather than
  tracebacks.

When `--heldout PATH` is given, the script also checks the held-out file:

- The file is readable UTF-8 JSON with a JSON-object root; its top-level keys
  (`test_set_id`, `work_packet`, `status`, `corpus`, `passage_granularity`, `counts`,
  `questions`) are present, `test_set_id` is a string, and its `corpus` object equals the
  `corpus` object in `tests/test-set.json`.
- `questions` is a JSON array of JSON objects; `counts` is a JSON object with `total`
  30, `answerable` 30, and `unanswerable` 0, equal to the actual question counts.
- Question ids are `Hdd` strings, unique, and exactly `H01..H30` in order; every
  `answerable` is `true`; every question and `reference_answer_note` is a non-empty
  string; held-out question texts are unique after lowercasing and collapsing
  whitespace; and no held-out question text equals an original `test-set.json` question
  text after the same normalization.
- Every `kind` is one of `character`, `event`, `setting`, or `dialogue`.
- Every question has a `gold_passage` object with all schema fields (`book`,
  `gutenberg_id`, `chapter`, `chapter_title`, `paragraph_in_chapter`, `file`,
  `line_start`, `line_end`, `text`); each gold passage passes the same verbatim-text,
  line-range, chapter, title, and paragraph checks as the original answerable gold
  passages (using the `check_passage` check with kind label `gold`), and its text has at
  least 25 words.
- Gold paragraphs (`chapter`, `paragraph_in_chapter` pairs) are pairwise distinct within
  the held-out file and do not match any original `tests/test-set.json` gold paragraph.
- Each `gold_chunk_id` equals
  `pg43-chapters-1-5:CC:PPP` built from the gold passage's zero-padded 2-digit chapter
  and 3-digit paragraph number; the chunk with that id in
  `lab-01-document-assistant/chunker/output/pg43-chapters-1-5.chunks.jsonl` exists and
  its `text_sha256` equals the SHA-256 of the gold text encoded as UTF-8.
- Each of chapters 1 through 5 has exactly 6 questions, and each chapter has at least 2
  different kinds.

When `--fresh PATH` is given, the script also checks the WP-4c fresh file, adapting the
held-out checks:

- The file is readable UTF-8 JSON with a JSON-object root; the top-level keys
  `test_set_id`, `work_packet`, `status`, `corpus`, `passage_granularity`, `counts`, and
  `questions` are present; `test_set_id` is `"lab01-fresh-1"`; `work_packet` is `"WP-4c"`;
  and `corpus` equals the `corpus` object in `tests/test-set.json`.
- `questions` is a JSON array of JSON objects and `counts` is a JSON object with `total`
  and `answerable` equal to the actual question counts and `unanswerable` equal to 0;
  the total number of questions is between 25 and 36 inclusive; every `answerable` is
  `true`; ids are `Fdd` strings, unique, and exactly `F01..F<nn>` in order.
- Every question and `reference_answer_note` is a non-empty string; question texts are
  unique within the fresh file after lowercasing and collapsing whitespace and differ from
  every original `tests/test-set.json` question text and every
  `tests/test-set-heldout.json` question text after the same normalization; question
  wording contains no self-reference to a passage, paragraph, excerpt, paragraph number,
  or numbered paragraph.
- Every `kind` is one of `character`, `event`, `setting`, or `dialogue`, and the whole file
  has at least 2 different kinds. There is no fixed number of questions per chapter and no
  per-chapter kind requirement; chapters present must be among 1 to 5, and a `fresh PASS`
  line reports the per-chapter question counts.
- Every `gold_passage` has all schema fields and passes the same verbatim-text, line-range,
  chapter, title, and paragraph checks as the original/held-out gold passages, has at
  least 20 words (not 25), and each question's `gold_chunk_id` equals
  `pg43-chapters-1-5:CC:PPP` built from its chapter and paragraph number; that chunk exists
  in `lab-01-document-assistant/chunker/output/pg43-chapters-1-5.chunks.jsonl` and its
  `text_sha256` equals the SHA-256 of the gold text encoded as UTF-8.
- Gold paragraphs (`chapter`, `paragraph_in_chapter` pairs) are pairwise distinct within
  the fresh file and do not overlap any gold paragraph of `tests/test-set.json` or
  `tests/test-set-heldout.json`. If `tests/test-set-heldout.json` is missing or invalid,
  that is a `fresh FAIL`.
- The bytes of the file at `PATH` hash (SHA-256) to the value on an exact line
  `SHA256 (tests/test-set-fresh.json): <64 lowercase hex>` in
  `docs/engineering/lab01-wp4c-fresh-set.md` (relative to `REPO_LAB_DIR`); a missing doc,
  missing/malformed/multiple seal line, or mismatch is a `fresh FAIL`.

The script is read-only: it never writes or modifies `tests/test-set.json` (or any other
file).

## Output and exit status

Each check prints one line beginning with `PASS` or `FAIL` (a `FAIL` line includes a
detail message). After all checks, the script prints a final summary line of the form:

```text
SUMMARY: <p> PASS, <f> FAIL
```

where `<p>` and `<f>` are the counts for that run. The script exits 0 only when every
check passes; it exits 1 if any check fails, including unreadable or invalid input files,
malformed data, or invalid command-line usage. The number of PASS lines depends on the
number of questions and checks and is not fixed in this README.
