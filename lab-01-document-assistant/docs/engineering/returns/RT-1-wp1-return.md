# RT-1 — WP-1 return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check. dsh review sessions are separate model sessions, not independent humans.
Work stopped at the WP-1 checkpoint. WP-2 was not started. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED.

## Requested (quoted from WP-1, field 7)
"20 questions, each with a known answer and its gold passage, over ~20 named pages." Observation: read the test-set files; count questions and gold passages; check each gold passage exists in the named pages. Environment: local. Expected: 20/20 questions with a gold passage. Also: A-1 test.
Corpus identity changed after the brief (DEV-1); the work was split into a swarm (DEV-3).

## Attempted
| Item | Owner | Where |
|---|---|---|
| Corpus: Gutenberg #43 chapters 1-5, cleaned, 9,436 words | w00 | `tests/corpus/pg43-chapters-1-5.txt`, `tests/README.md` |
| 20-question test set: 16 answerable + 4 unanswerable | w00 | `tests/test-set.json` |
| A-1 | w00 | `tests/a1-record.md` — NOT RUN |
| Plan records, verbatim, 7 files | w00 | `docs/engineering/` |
| Deviations; partition | w00 | `docs/engineering/deviations.md`, `lab01-wp1-partition.md` |
| Data-check harness | w01 | `tests/harness/` |
| Answerable-question audits (Q01-Q07, Q08-Q11, Q12-Q16) | w02, w03, w04 | `tests/audit/ch*-audit.md` |
| Unanswerable-question audit (Q17-Q20) | w05 | `tests/audit/unanswerable-audit.md` |
| A-1 record code-claim audit | w06 | `tests/audit/a1-record-audit.md` |

## Observed (OBSERVED, run on the shared box, 2026-12-15 CT)
- Plan file sha256 matched `52e749f6ec1b5897ad8a91f7b718aff2aaa318be156e973a9161248da09d0a86` before any work. All 7 embedded plan files matched the sha256 and byte sizes listed in the plan's manifest message (the manifest itself is not in this repo); the values are recorded in `evidence/plan-files-sha256.txt` (`sha256sum -c` form) and `evidence/plan-files-sizes.txt`.
- Catalog repo checked out at `5284a72478394b3eab9bf4b75eaa34336592e2cd` (also the tip of main when read). Gutenberg #43 is in it ("The Strange Case of Dr. Jekyll and Mr. Hyde").
- One download of `https://www.gutenberg.org/cache/epub/43/pg43.txt`: HTTP 200, 163,495 bytes, sha256 `b43448a88391591f9cf82b25553df00faf47a2752a873185fcdd1156eebdb990`.
- Cleaned-text sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a` (25,631 words). Excerpt = chapters 1-5, sha256 `7158663d6805d590bf520e1a83e226374b0a6cb4cc9b4252069e74c1eb20d6e0`, 9,436 words.
- In-repo harness (w01), run by the integrator on the integrated tree: `evidence/harness-output.txt` = 68 PASS, FAILS: 0; with the raw download as second argument, `evidence/harness-output-with-raw.txt` = 74 PASS, FAILS: 0 (adds raw/cleaned hash, byte, word, line checks and excerpt = cleaned lines 27-984). These are the final, hardened script (second w01 round).
- A second, separate cross-check script (integrator's, kept on the box at `/workspace/swarm/wt/deepseek/ai-eng-lab-wp1-tools/verify_gold.py`, sha256 `6a07d26b371aea88f87e5c65f2f1684c47e4c4846e4de8d3f58eb8717773f8ab`, not committed): 170 PASS, 0 FAIL, output in `evidence/verify-output.txt`. Both scripts agree: all 16 gold passages and 4 near-miss passages equal their excerpt lines verbatim, occur once in the excerpt and once in the full cleaned book, are one blank-line-delimited paragraph, and carry the right chapter and paragraph number; every absence check found 0 matches.

## Counts
Total 20. Answerable 16 (gold passage each). Unanswerable 4 (Q17 Utterson's first name; Q18 year of the Carew murder; Q19 the substance Jekyll takes; Q20 Lanyon's first name), each with a near-miss passage and absence checks.

## Swarm review results (dsh; sessions in the log below)
- Integrator head, review 1 (an earlier head, before the swarm): NOT CLEAN, 1 MAJOR (Q13 had a second valid answer in chapter 5) and 5 MINOR/NIT. Fixed by rewording Q12/Q13 and correcting this record.
- Worker branches, first review: w01 CLEAN (5 MINOR, 2 NIT), w02 CLEAN (7 MINOR, 1 NIT), w03 CLEAN (2 MINOR, 1 NIT), w04 CLEAN (3 NIT), w05 CLEAN (1 MINOR, 2 NIT), w06 NOT CLEAN (1 MAJOR: the audit misread a1-record.md line 15).
- w01 and w06 were fixed by their own dsh sessions on their own paths; re-review of both: CLEAN. A review of the integrated head (review-3) was CLEAN with 5 MINOR + 2 NIT; w01 was fixed again for the harness items (second round, merged), the integrator fixed the README status line and the audit-snapshot note. Open at that point: w01 3 MINOR + 2 NIT (ID sequence not asserted, absence field types not validated, unreadable input gives a traceback, README example command wrong from inside the lab folder, bool/float accepted as int); w06 4 NIT.
- w02-w05 MINOR/NIT items were not fixed (quote-line and search-list inaccuracies inside the audit prose; conclusions unchanged). They are listed in the PR body.
- Integrator applied audit suggestions to the test set: Q01 and Q10 wording, wider absence checks on Q17, Q19, Q20, two reference notes; and corrected `a1-record.md` (two location code paths, full chunk text reaches the prompt, no chapter key).
- Review verdicts with session ids are in `dsh-session-log.md` (section "Review verdicts"). The last review of the final head is in the PR body and the final report.

## Class B decisions (one line each, with default)
- Question wording: plain, one fact each; default taken.
- File layout in `tests/`: `corpus/`, `test-set.json`, `a1-record.md`, `harness/`, `audit/`; default taken.
- Which unanswerable questions: four, each lexically near the corpus but not answered by it; default taken.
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
- CI: the repo has no CI and no workflow was created or edited. No check has run, so no check is green.

## Issues for the owner (escalation candidates; no default chosen, nothing recorded as answered)
1. WP-1 field 7 says "20/20 questions with a gold passage"; the plan's cover message (`lab01-plan-from-muse.txt` line 26, not one of the seven plan records) says "20 questions + gold passages incl. unanswerable". An unanswerable question has no gold passage. This return counts 16 + 4.
2. The retrieval bar "15 of 20" (ER-3, `00-state.md`; PO-1 in `04-design-and-proofs.md` carries no number) is set while 4 of the 20 questions cannot be hits. Whether the denominator is 16 or 20 (or the set grows to 24) is open for WP-4.
3. The plan's corpus statements still name BRAIN (DEV-1). The plan's A-1 question (refund policy) fits no Gutenberg text.
4. DEV-1 rests on a relayed message, not a record revision. DEV-3 (harness script versus "no code") also needs Russell's reading.

## Local log LD-1
- Corpus changed mid-run; a BRAIN-based draft was deleted before any commit or push. Two of the integrator's own dsh review runs were cut short or superseded (review-2 was aborted when a cell was interrupted). Nothing else deviated.

## dsh session log
See `dsh-session-log.md` in this folder (every worker and review session, with model and effort from the request header, steps, runtime, tokens, inferred USD). It covers the sessions up to the last review run before the final commit; any later review session is listed in the PR body and the final report.
