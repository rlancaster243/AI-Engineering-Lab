# RT-1 — WP-1 return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check.
Work stopped at the WP-1 checkpoint. WP-2 was not started. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED.

## Requested (quoted from WP-1, field 7)
"20 questions, each with a known answer and its gold passage, over ~20 named pages." Observation: read the test-set files; count questions and gold passages; check each gold passage exists in the named pages. Environment: local. Expected: 20/20 questions with a gold passage. Also: A-1 test.
Corpus identity changed after the brief; see DEV-1 in `deviations.md`.

## Attempted
| Item | Where |
|---|---|
| Corpus: Gutenberg #43 chapters 1-5, cleaned, 9,436 words | `tests/corpus/pg43-chapters-1-5.txt`, `tests/README.md` |
| 20-question test set: 16 answerable + 4 unanswerable | `tests/test-set.json` |
| A-1 | `tests/a1-record.md` — NOT RUN |
| Plan records, verbatim, 7 files | `docs/engineering/` |
| Deviations | `docs/engineering/deviations.md` |

## Observed (OBSERVED, run on the shared box, 2026-12-15 CT)
- Plan file sha256 matched `52e749f6…a0a86` before any work. All 7 embedded plan files matched their manifest sha256 and sizes.
- Catalog repo checked out at `5284a72478394b3eab9bf4b75eaa34336592e2cd` (also the tip of main when read). Gutenberg #43 is in it ("The Strange Case of Dr. Jekyll and Mr. Hyde").
- One download of `https://www.gutenberg.org/cache/epub/43/pg43.txt`: HTTP 200, 163,495 bytes, sha256 `b43448a8…eb990`.
- Cleaned-text sha256 `f4f2ec3d…852a` (25,631 words). Excerpt = chapters 1-5, sha256 `7158663d…d6e0`, 9,436 words.
- A data-check script (kept outside the repo; the plan says WP-1 has no code) re-downloaded nothing, re-cleaned the saved raw file, and compared every passage. Result: 159 checks, 0 failures (full output: `evidence/verify-output.txt`; script sha256 `6a07d26b371aea88f87e5c65f2f1684c47e4c4846e4de8d3f58eb8717773f8ab`, kept on the box at `/workspace/swarm/wt/deepseek/ai-eng-lab-wp1-tools/verify_gold.py`, not committed because WP-1 has no code):
  raw and cleaned hashes match the recorded values; the committed excerpt equals cleaned lines 27-984; all 16 gold passages and 4 near-miss passages equal their excerpt lines verbatim, occur exactly once in the excerpt and once in the full cleaned book, are exactly one blank-line-delimited paragraph, and carry the correct chapter and paragraph number; absence checks for the 4 unanswerable questions found 0 matches in the excerpt.

## Counts
Total 20. Answerable 16 (gold passage each). Unanswerable 4 (Q17 Utterson's first name; Q18 year of the Carew murder; Q19 the substance Jekyll takes; Q20 Lanyon's first name), each with a near-miss passage and absence checks (terms for Q17, Q19, Q20; a year regex for Q18).

## Class B decisions (one line each, with default)
- Question wording: plain, one fact each; default taken. 
- File layout in `tests/`: `corpus/`, `test-set.json`, `a1-record.md`; default taken.
- Which unanswerable questions: four, each lexically near the corpus but not answered by it; default taken.
- Unanswerable count: the plan gives none. Chosen 4 of 20 (so 16 answerable).

## Not a class B decision
- Corpus book and excerpt: corpus identity is ER-1 (class E, owner Russell). Mesh's brief told the implementer to pick the book from the pinned catalog; the pick (Gutenberg #43, chapters 1-5: short, named chapters, about 9k words) is the implementer's and is unconfirmed by Russell. No default applies. See DEV-1.

## Verified
Nothing here is independently verified. The data check above is a self-check of verbatim quoting and counts. It does not show the questions are good, the gold passages are the only supporting ones, or that retrieval will find them.
Review passes by dsh (a separate model session, not an independent human) are listed in the dsh session log below once they are recorded.

## Not attempted / UNTESTED
- A-1 (see `tests/a1-record.md`): UNTESTED.
- Whether each reference answer is the only reasonable answer: UNTESTED.
- Whether 16 answerable questions suit PO-1's "15 of 20" bar: not decided here.
- Anything in WP-2 to WP-8.
- CI: the repo has no CI and no workflow was created or edited. No check has run, so no check is green.

## Issues for the owner (escalation candidates; no default chosen, nothing recorded as answered)
1. WP-1 field 7 says "20/20 questions with a gold passage"; the plan summary says "20 questions + gold passages incl. unanswerable". An unanswerable question has no gold passage. This return counts 16 + 4.
2. PO-1 says "15 of 20" while 4 of the 20 questions cannot be hits. Whether the denominator is 16 or 20 (or the set grows to 24) is open for WP-4.
3. The plan's corpus statements still name BRAIN (DEV-1). The plan's A-1 question (refund policy) fits no Gutenberg text.
4. DEV-1 rests on a relayed message, not a record revision.

## Local log LD-1
- Corpus changed mid-run; a BRAIN-based draft was deleted before any commit or push. Nothing else deviated.

## dsh session log
(filled in by the final commit)
