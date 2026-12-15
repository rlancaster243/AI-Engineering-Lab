# WP-1 test set

Corpus: Project Gutenberg #43, *The Strange Case of Dr. Jekyll and Mr. Hyde* (Robert Louis Stevenson), chapters 1-5
as the answerable-question excerpt (9,436 words, about 19 pages at 500 words a page), and the whole cleaned book (25,631 words) as the scope of the absence checks. Public domain in the U.S. Pinned catalog:
`rlancaster243/gutenberg-ngram-vs-transformer` @ `5284a72478394b3eab9bf4b75eaa34336592e2cd`, `data/book_catalog.json`.

| Field | Value |
|---|---|
| Source URL | https://www.gutenberg.org/cache/epub/43/pg43.txt (one file, fetched once) |
| Raw sha256 | `b43448a88391591f9cf82b25553df00faf47a2752a873185fcdd1156eebdb990` |
| Cleaned-text sha256 | `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a` |
| Full cleaned book | `corpus/pg43-cleaned-full.txt`, 141,045 bytes, 25,631 words, 2,523 lines, sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a` (equals the cleaned-text sha256; no trailing newline) |
| Excerpt | cleaned-text lines 27-984 = chapters 1-5 (STORY OF THE DOOR ... INCIDENT OF THE LETTER) |
| Excerpt sha256 | `7158663d6805d590bf520e1a83e226374b0a6cb4cc9b4252069e74c1eb20d6e0` |

Cleaning: the start/end markers and rules of `gutenberg_experiment/data/clean.py` at the pinned commit, re-implemented
in a throwaway script (that repo's code was not run): CRLF to LF, cut at the START and END markers, strip, collapse runs of
3 or more newlines to 2. The title block and contents list remain at the top of the cleaned text; the excerpt starts
at the chapter 1 heading.

Files
- `corpus/pg43-chapters-1-5.txt` — the excerpt, the content authority for the answerable questions. Never edited by the build.
- `corpus/pg43-cleaned-full.txt` — the whole cleaned book (public domain), committed so the full-book absence checks can run without a download (CI included). The excerpt is lines 27-984 of it.
- `test-set.json` — 20 questions: 16 answerable (each with one gold passage) and 4 unanswerable (no gold passage;
  each has a near-miss passage and absence checks over the whole book: Q17, Q19 and Q20 ask for the first name of Poole, Inspector Newcomen and Mr. Guest, which the book never gives; Q18 asks for the year of the Carew murder, which it gives only as '18—'). Gold text is verbatim, with the original hard line wraps.
- `a1-record.md` — test A-1, recorded as NOT RUN with the reason; the live run is waived (DEV-7).
- `harness/` — `verify_test_set.py`, a stdlib-only, read-only data check of the test set against the excerpt and the full book (worker w01), with its README. WP-4b adds an optional `--heldout PATH` mode that also checks the held-out set.
- `test-set-heldout.json` — WP-4b: 30 further answerable questions (H01 to H30; schema as above plus `gold_chunk_id`), written from the excerpt only and kept apart from `test-set.json`, which is untouched. How they were written, what each writer could see, the audits and the selection: `heldout/README.md`.
- `heldout/` — WP-4b: the writer and audit rules, the paragraph lister, the drafts, the audit reports and the build script for `test-set-heldout.json`.
- `audit/` — eight worker audit reports (ambiguity of each answerable question by chapter; `unanswerable-audit.md`, superseded, which audited the first draft of Q17-Q20 against the excerpt only, before the gate found those questions answered later in the book; full-book absence audits of the replacement Q17, Q19 and Q20; and the A-1 record's code claims). They are findings, not part of the test set. Each is a snapshot taken against the test set and `a1-record.md` as they stood when the worker ran (before the integrator applied the audit suggestions); quotes and 'defect' rows may no longer match the current files.

Citation unit: book + chapter. A gold passage is one blank-line-delimited paragraph of the excerpt, given as
chapter number, chapter title, paragraph number in the chapter, and 1-based line range in the excerpt file.
To check one by hand: `sed -n '<line_start>,<line_end>p' tests/corpus/pg43-chapters-1-5.txt` and compare with `text`.

Defects are fixed in the test set, never by adjusting scores later. The test set is DRAFT until Russell confirms it.
