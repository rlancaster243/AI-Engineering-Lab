# RT-1 — WP-1 return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check. dsh review sessions are separate model sessions, not independent humans.
Work stopped at the WP-1 checkpoint. WP-2 was not started. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED.

## Requested (quoted from WP-1, field 7)
"20 questions, each with a known answer and its gold passage, over ~20 named pages." Observation: read the test-set files; count questions and gold passages; check each gold passage exists in the named pages. Environment: local. Expected: 20/20 questions with a gold passage. Also: A-1 test.
Corpus identity changed after the brief (DEV-1); the work was split into a swarm (DEV-3); the runtime moved to the Mesh computer (DEV-4); the plan's A-1 question does not fit the corpus (DEV-5, proposal only).
Rework round 1 (this revision): the gate verdict on PR #1 @ 27cf4f2 (REWORK, Mesh and Debug Examiner, 8:50 AM CT Dec 15) found Q17, Q19, Q20 of the first draft answered later in the book (Q17 and Q19 also famous trivia). They were replaced; the absence checks now run against the whole cleaned book, which is committed.

## Attempted
| Item | Owner | Where |
|---|---|---|
| Corpus: Gutenberg #43 chapters 1-5, cleaned, 9,436 words | w00 | `tests/corpus/pg43-chapters-1-5.txt`, `tests/README.md` |
| Corpus: the whole cleaned book, 25,631 words (rework) | w00 | `tests/corpus/pg43-cleaned-full.txt` |
| 20-question test set: 16 answerable + 4 unanswerable | w00 | `tests/test-set.json` |
| A-1 | w00 | `tests/a1-record.md` — NOT RUN |
| Plan records, verbatim, 7 files | w00 | `docs/engineering/` |
| Deviations; partition | w00 | `docs/engineering/deviations.md`, `lab01-wp1-partition.md` |
| Data-check harness, with the full-book checks added in the rework | w01 | `tests/harness/` |
| Answerable-question audits (Q01-Q07, Q08-Q11, Q12-Q16) | w02, w03, w04 | `tests/audit/ch*-audit.md` |
| Unanswerable-question audit of the first draft of Q17-Q20 (excerpt only; superseded by the rework) | w05 | `tests/audit/unanswerable-audit.md` |
| Full-book absence audits of the replacement Q17, Q19, Q20 (rework) | w07, w08, w09 | `tests/audit/q17-poole-absence-audit.md`, `q19-newcomen-absence-audit.md`, `q20-guest-absence-audit.md` |
| CI workflow (approved by Russell, card t134s470, 9:02 AM CT Dec 15; DEV-6) | w00 | `.github/workflows/ci.yml` |
| A-1 record code-claim audit | w06 | `tests/audit/a1-record-audit.md` |

## Observed (OBSERVED, run on the shared box, 2026-12-15 CT)
- Plan file sha256 matched `52e749f6ec1b5897ad8a91f7b718aff2aaa318be156e973a9161248da09d0a86` before any work. All 7 embedded plan files matched the sha256 and byte sizes listed in the plan's manifest message (the manifest itself is not in this repo); the values are recorded in `evidence/plan-files-sha256.txt` (`sha256sum -c` form) and `evidence/plan-files-sizes.txt`.
- Catalog repo checked out at `5284a72478394b3eab9bf4b75eaa34336592e2cd` (also the tip of main when read). Gutenberg #43 is in it ("The Strange Case of Dr. Jekyll and Mr. Hyde").
- One download of `https://www.gutenberg.org/cache/epub/43/pg43.txt`: HTTP 200, 163,495 bytes, sha256 `b43448a88391591f9cf82b25553df00faf47a2752a873185fcdd1156eebdb990`.
- Cleaned-text sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a` (25,631 words). Excerpt = chapters 1-5, sha256 `7158663d6805d590bf520e1a83e226374b0a6cb4cc9b4252069e74c1eb20d6e0`, 9,436 words.
- The whole cleaned book is committed as `tests/corpus/pg43-cleaned-full.txt` (141,045 bytes, 25,631 words, 2,523 lines), sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a`, equal to the cleaned-text sha256; the excerpt is lines 27-984 of it.
- In-repo harness (w01), run by the integrator on the integrated tree from the repo root with `python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant`: `evidence/harness-output.txt` = 102 PASS, 0 FAIL (exit 0); with the raw download as a second argument, `evidence/harness-output-with-raw.txt` = 109 PASS, 0 FAIL (adds raw/cleaned hash, byte, word, line checks and the re-derived cleaned text = the committed full book). The script is stdlib-only and exits 1 on any failure; w01 also showed in-memory that it fails on tampered data.
- A second, separate cross-check script (integrator's, kept on the box at `/workspace/swarm/wt/deepseek/ai-eng-lab-wp1-tools/verify_gold.py`, sha256 `70bcf3ce1cfa04d6ea41b8e64167ca09d8fb458bfc8176c4fee64aae6b2cf423`, not committed; its surname check is independently written): 176 PASS, 0 FAIL, output in `evidence/verify-output.txt`. Both scripts agree: all 16 gold passages and 4 near-miss passages equal their excerpt lines verbatim, occur once in the excerpt and once in the full cleaned book, are one blank-line-delimited paragraph, and carry the right chapter and paragraph number; every absence check found 0 matches in the full book.
- Absence evidence for the replacement questions, from the full cleaned book (independent counts by w07, w08, w09 and the integrator): Q17 'Poole' occurs 61 times, always as 'Poole' with no given name; the only bare capitalized words before it are 'But' and 'Here'. Q19 'Newcomen' occurs once ('This is Inspector Newcomen of Scotland Yard'). Q20 'Guest' occurs 9 times as a surname (8 in chapter 5, 1 in chapter 6), only as 'Mr. Guest' or 'Guest'; no bare capitalized word precedes it. Q18's year regex (a 15xx-19xx year) matches 0 times in the whole book; the only year given is '18—' (four times).

## Counts
Total 20. Answerable 16 (gold passage each). Unanswerable 4 (Q17 Poole's first name; Q18 year of the Carew murder; Q19 Inspector Newcomen's first name; Q20 Mr. Guest's first name), each with a near-miss passage and absence checks over the whole book. Q18 is unchanged; Q17, Q19, Q20 replace the first draft's Utterson's first name, the substance Jekyll takes, and Lanyon's first name (answered later in the book).

## Swarm review results (dsh; sessions in the log below)
- Integrator head, review 1 (an earlier head, before the swarm): NOT CLEAN, 1 MAJOR (Q13 had a second valid answer in chapter 5) and 5 MINOR/NIT. Fixed by rewording Q12/Q13 and correcting this record.
- Worker branches, first review: w01 CLEAN (5 MINOR, 2 NIT), w02 CLEAN (7 MINOR, 1 NIT), w03 CLEAN (2 MINOR, 1 NIT), w04 CLEAN (3 NIT), w05 CLEAN (1 MINOR, 2 NIT), w06 NOT CLEAN (1 MAJOR: the audit misread a1-record.md line 15).
- w01 and w06 were fixed by their own dsh sessions on their own paths; re-review of both: CLEAN. A review of the integrated head (review-3) was CLEAN with 5 MINOR + 2 NIT; w01 was fixed again for the harness items (second round, merged), the integrator fixed the README status line and the audit-snapshot note. Open at that point: w01 3 MINOR + 2 NIT (ID sequence not asserted, absence field types not validated, unreadable input gives a traceback, README example command wrong from inside the lab folder, bool/float accepted as int); w06 4 NIT.
- w02-w05 MINOR/NIT items were not fixed (quote-line and search-list inaccuracies inside the audit prose; conclusions unchanged). They are listed in the PR body.
- Integrator applied audit suggestions to the test set: Q01 and Q10 wording, wider absence checks on Q17, Q19, Q20, two reference notes; and corrected `a1-record.md` (two location code paths, full chunk text reaches the prompt, no chapter key).
- Review verdicts with session ids are in `dsh-session-log.md` (section "Review verdicts"). The last review of the final head is in the PR body and the final report.

## Rework round 1 (after the gate verdict on PR #1 @ 27cf4f2)
- Replaced Q17, Q19, Q20 (above); committed the full cleaned book with its sha256; added the full-book absence checks to the harness (w01); full-book absence audits by w07, w08, w09 (each 0 BLOCKER, 0 MAJOR: 3, 1 and 2 findings covering the limits of the surname check, which only looks at the word before the surname, question scope and wording, and a stale-harness-snapshot note; the audits' own searches found no given name for Poole, Newcomen or Guest anywhere in the book).
- DEV-1 now cites the corpus change as Russell's words relayed by Mesh; DEV-4 (runtime on the Mesh computer) and DEV-5 (A-1 question swap, proposal only) are new. A-1 (NOT RUN) and DEV-3 are unchanged.
- No force-push and no rebase of pushed history; the rework is new commits on the same branch.
- Review verdicts: the verdict of the review of the pushed head 27cf4f2, the aborted review-7 (no report) and the session ids are in `dsh-session-log.md`; the verdicts of the reviews of the final rework head are in the PR body and the final report, because they run after this file is committed.

## Class B decisions (one line each, with default)
- Question wording: plain, one fact each; default taken.
- File layout in `tests/`: `corpus/`, `test-set.json`, `a1-record.md`, `harness/`, `audit/`; default taken.
- Which unanswerable questions: four, each lexically near the corpus but not answered by it anywhere in the book; default taken.
- Unanswerable count: the plan gives none. Chosen 4 of 20 (so 16 answerable).

## Not a class B decision
- Corpus book and excerpt: corpus identity is ER-1 (class E, owner Russell). Mesh's brief told the implementer to pick the book from the pinned catalog; the pick (Gutenberg #43, chapters 1-5: short, named chapters, about 9k words) is the implementer's and is unconfirmed by Russell. No default applies. See DEV-1.

## Verified
Nothing here is independently verified. The data checks are self-checks of verbatim quoting, hashes and counts. They do not show the questions are good, that each gold passage is the only supporting one (the audits and reviews looked for second passages and found none that changed a gold, except the Q13 case fixed above), or that retrieval will find them.

## Not attempted / UNTESTED
- A-1 (see `tests/a1-record.md`): UNTESTED.
- Whether each reference answer is the only reasonable answer: UNTESTED beyond the audits.
- Whether 16 answerable questions suit the ER-3 "15 of 20" bar: not decided here.
- Anything in WP-2 to WP-8.
- CI: one workflow, `.github/workflows/ci.yml`, was added after Russell's approval (DEV-6). Whether its check run is green on the final head is in the final report, not in this file (it cannot be known before the push).

## Issues for the owner (escalation candidates; no default chosen, nothing recorded as answered)
1. WP-1 field 7 says "20/20 questions with a gold passage"; the plan's cover message (`lab01-plan-from-muse.txt` line 26, not one of the seven plan records) says "20 questions + gold passages incl. unanswerable". An unanswerable question has no gold passage. This return counts 16 + 4.
2. The retrieval bar "15 of 20" (ER-3, `00-state.md`; PO-1 in `04-design-and-proofs.md` carries no number) is set while 4 of the 20 questions cannot be hits. Whether the denominator is 16 or 20 (or the set grows to 24) is open for WP-4.
3. The plan's corpus statements still name BRAIN (DEV-1). The plan's A-1 question (refund policy) fits no Gutenberg text; DEV-5 proposes Q05 as the replacement, and A-1 is still NOT RUN.
4. DEV-1 records Russell's own words relayed by Mesh; the plan records themselves are not revised. DEV-3 (harness script versus "no code") needs Russell's reading. DEV-5 (the A-1 replacement question) needs his approval.
5. CI: the workflow is approved and added (DEV-6); nothing is open.

## Local log LD-1
- Corpus changed mid-run; a BRAIN-based draft was deleted before any commit or push. Two of the integrator's own dsh review runs were cut short or superseded (review-2 was aborted when a cell was interrupted). Nothing else deviated.

## dsh session log
See `dsh-session-log.md` in this folder (every worker and review session, with model and effort from the request header, steps, runtime, tokens, inferred USD). It covers the sessions up to the last review run before the final commit; any later review session is listed in the PR body and the final report.

## Decisions after the gate (added with WP-2)
PR #1 was merged at head 648577b (merge commit 5a5ef6b). Russell's three decisions, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026: (a) A-1 live run waived, stub result stands (DEV-7); (b) DEV-3 confirmed, the checker script stays (DEV-8); (c) the WP-4 retrieval pass bar is 12 of 16 answerable questions, 75% (DEV-9). They close issues 2 and 4 above (the denominator and DEV-3). The sentences above that call A-1 or DEV-3 unconfirmed describe the state at the WP-1 gate.
