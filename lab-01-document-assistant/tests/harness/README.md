# WP-1 test-set harness

`verify_test_set.py` is a Python 3 standard-library-only, read-only data check for
`tests/test-set.json` and `tests/corpus/pg43-chapters-1-5.txt`. It never writes a file.

## Usage

```sh
python3 lab-01-document-assistant/tests/harness/verify_test_set.py [REPO_LAB_DIR] [RAW_PG43_PATH]
```

- `REPO_LAB_DIR` is optional; the default is the `lab-01-document-assistant` folder two
  levels above the script.
- `RAW_PG43_PATH` is optional. If given, the script re-applies the cleaning rules (CRLF to
  LF; cut after the first START marker line; cut before the first END marker line; strip;
  collapse 3+ newlines to 2), checks the cleaned-text sha256, and checks that the excerpt
  equals cleaned lines `cleaned_text_line_start..cleaned_text_line_end` plus a final newline.
- Output is one `PASS`/`FAIL` line per check followed by `FAILS: n`. Exit code is 1 if any
  check fails, else 0.

Checks: passage text equals its corpus lines joined with `\n`, is one blank-line-delimited
paragraph, occurs exactly once, and matches the nearest preceding chapter heading and its
1-based paragraph number; corpus sha256 and word count match `corpus.excerpt`; counts are
20/16/4 and agree with the file; ids and question strings are unique; answerable questions
have a gold passage and unanswerable ones have `gold_passage: null`; absence terms
(case-insensitive) and regexes have zero corpus matches.

## Last run

Command: `python3 lab-01-document-assistant/tests/harness/verify_test_set.py`

```text
PASS chapter headings: 5 expected headings, ordered, alone, blank-surrounded
PASS corpus sha256 equals corpus.excerpt.sha256
PASS corpus word count equals corpus.excerpt.words
PASS counts: total 20 in questions and file
PASS counts: answerable 16 in questions and file
PASS counts: unanswerable 4 in questions and file
PASS question ids are unique
PASS question strings are unique
PASS every answerable question has a gold_passage
PASS every unanswerable question has gold_passage null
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
PASS Q17 absence term 'Gabriel': 0 case-insensitive matches
PASS Q18 near_miss_passage lines 617-652: verbatim, one paragraph, unique, chapter, paragraph
PASS Q18 absence regex '\\b1[5-9][0-9]{2}\\b': 0 matches
PASS Q19 near_miss_passage lines 776-799: verbatim, one paragraph, unique, chapter, paragraph
PASS Q19 absence term 'potion': 0 case-insensitive matches
PASS Q19 absence term 'powder': 0 case-insensitive matches
PASS Q19 absence term 'draught': 0 case-insensitive matches
PASS Q19 absence term 'tincture': 0 case-insensitive matches
PASS Q19 absence term 'transform': 0 case-insensitive matches
PASS Q20 near_miss_passage lines 267-277: verbatim, one paragraph, unique, chapter, paragraph
PASS Q20 absence term 'Hastie': 0 case-insensitive matches
FAILS: 0
```

Exit code: 0.

## Findings

No BLOCKER, MAJOR, or MINOR findings; all checks pass on the current files.
- NIT (coverage): the optional `RAW_PG43_PATH` branch was not exercised end-to-end in the
  recorded run because no raw Gutenberg #43 file is present in the worktree and network
  access is out of scope. `clean_raw` was sanity-checked in memory on a synthetic CRLF
  sample and cut both markers and collapsed 3+ newlines to 2.
