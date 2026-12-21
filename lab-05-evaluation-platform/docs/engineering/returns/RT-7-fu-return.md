[register: ste-core]
# RT-7 - Lab 05 follow-up return (minor follow-ups after WP-6)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no model call, no LLM judge call.

## Requested (Mesh assignment ask-nelunu; brief L0205-W7-L05-FU)
Build the Lab 05 minor follow-up packet. Item 1 adds the new test `src/tests/test_fu_probe_pin.py`. Item 2 writes two record notes in one new dated file. Item 3 (L05-3) tightens the human writer backstop in `src/calibration.py`, with new tests in `src/tests/test_fu_backstop.py`. Branch `claude/lab05-fu`, base `main` at `b986f9e9f772db49f2e09d6770fd23f3850a4f8e`. Brief sha256 `c366b70843395be9e67212e471ded7b80fe433a87ff2c950b309e0a9a9c7b2b9`, checked before the start. The hash matched (CONFIRMED). Commit only. No push, no PR, no comment.

## Result (OBSERVED)
- Follow-up plan: `docs/engineering/fu-followup-plan.md`, commit `1dea673`, the first commit after the base.
- Item 1: new `src/tests/test_fu_probe_pin.py` (9 tests). It compares the fresh WP-3 probe rows with `canfail_on_head.cases` of the committed WP-6 record, field by field, for `detected`, `observed_signal`, and `label`. It fails on an extra top-level key and on reordered probe rows.
- Item 2: new `docs/engineering/lab05-fu-record-notes-2026-12-21.md`. It holds the WP-2 output change note and the stale fresh WP-3 method text note.
- Item 3: `src/calibration.py` is changed. The backstop normalizes the name first, then applies deny rules R0, R0s, R1 to R4, and R6 to R8. New `src/tests/test_fu_backstop.py` (55 tests) uses scratch registers only.
- Proof script: new `src/canfail_lab05_fu.py`. Its output is `docs/engineering/returns/evidence/fu-canfail-proofs.txt`. The base backstop copy is `docs/engineering/fu-base-versions/calibration.py.base`, sha256 `50afb352ae027dd65094698235d6bc1ed606a87400cb599ce2db9d1c35f198ac`, a byte copy of the base file.
- Unchanged: `src/tests/test_canfail.py`, `src/tests/test_wp6_record_probes.py`, every earlier test, `src/canfail_suite.py`, `docs/engineering/wp4-label-register.json`, and the `human_reviewers` allowlist (still empty).

## Attempted
The worker (`claude-sonnet-5-5`, medium) wrote the plan, the build, and the review fixes. The operator made the worktree, restored the frozen files, and made every commit with git, so no commit has a trailer. The read-only reviewer (`claude-opus-5-5`, medium) ran five rounds.

## Commit order (OBSERVED, git log)
1. `1dea67399a78ff00a3859e3fc61a80672d3f45fd` follow-up plan (first commit after the base)
2. `6f42ea54152259b33b1077384e980d37e6c2c776` probe pin test, record notes, L05-3 backstop, can-fail proofs (see Deviations 1)
3. `ed3ce6722ccf064c1c09e726895bb10919303bdf` untrack the 18 ingest copies again
4. `0395e40d3638e61bb7ef6f67526940895095953a` review 1 fixes
5. `d722669841675486262dcd2c069c957d64029be9` review 2 fixes
6. `5b132444fa0d461c32510d90ffffe877b6629152` review 3 fixes
7. `d979973ecf4bb8e521aad0e62122d671a898bbea` review 4 fixes
8. the return commit, which adds only this file. The final head is named in the Handoff Manifest.

## Restore steps (OBSERVED)
1. Amendment 1: from `lab-05-evaluation-platform/`, restore each of the 7 missing frozen Lab 01 files with `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`.
2. Ingest (definition 6): from `lab-05-evaluation-platform/`, for each line of `frozen/lab-0N/MANIFEST.sha256`, run `git show b986f9e9f772db49f2e09d6770fd23f3850a4f8e:<source path> > frozen/lab-0N/<frozen path>`. The same 18 copies come from the WP-6 base `c9e108b` (OBSERVED, same sha256 values).
3. On a `git archive` export, run both restores in a repository that holds the commits. Then copy the files into the export at the same frozen paths.
4. On the clean export, before the restores, `check_frozen.py` exits 1 (7 missing) and `check_frozen_ingest.py` exits 1 (18 missing). After the restores, both exit 0.

## Before and after per item (OBSERVED, clean export after the restores)
| Item | Before (base `b986f9e`) | After (head) |
|---|---|---|
| Test edit pin: mutations that the pair `test_canfail.py` + `test_wp6_record_probes.py` fails | 1 of 4 (only mutation 4, reordered probe rows) | 1 of 4 (the pair is unchanged) |
| Test edit pin: mutations that the pair plus `test_fu_probe_pin.py` fails | not built | 4 of 4 |
| L05-3: set A names (22 WP-4 example names and spellings) that pass the backstop on a scratch `human_reviewers` list | 21 of 22 | 0 of 22 |
| L05-3: set B names (7 extra names) that pass | 3 of 7 | 0 of 7 |
| L05-3: ordinary human-name controls that pass | 14 of 14 | 14 of 14 (and every later control list) |
| Unit tests | 248 OK | 312 OK (2 skipped on the export, both because no repository holds the base commit) |

The four mutations are:
- (1) a committed CF-FU4 `label` set to INFERRED in the WP-6 record
- (2) a fresh probe `observed_signal` with a suffix
- (3) an extra top-level key in the fresh record
- (4) reordered probe rows The brief expected the pair to miss all four. The measure shows that the pair already catches mutation 4, through the case id list check in `test_two_runs_are_byte_identical_and_exit_zero` (OBSERVED). The new test also catches mutation 4 by itself.

## Acceptance (OBSERVED on a clean git archive export of the head, after both restore steps)
| # | Check | Result |
|---|---|---|
| 1 | `frozen/check_frozen.py`, `frozen/check_frozen_ingest.py` | `OK: 86 listed files, 0 problem(s)` and `OK: 18 listed files in 3 labs, 0 problem(s)`, exit 0 each |
| 2 | WP-2, WP-3, WP-4, WP-5 commands | exit 0 each. Committed WP-3 record `f9effa35...dc4e`, WP-4 record `0d0a471d...b094`, and WP-5 record `ce9fbfc2...ead6` unchanged (same git blob at base and head). The WP-4 rerun is byte-identical to its committed record. |
| 3 | Unit tests | 312 OK, 2 skipped on the export. Base: 248 OK. Each module passes when run alone. |
| 4 | WP-6 command | exit 0. Its record equals the committed WP-6 record `d6e9362d5afb40636d938cffdb577365effb9a0a611502c73c020a68ae453230`. Two runs are byte-identical. |
| 5 | Test edit pin | the new test passes on the head. Mutations failed: pair 1 of 4, pair plus new test 4 of 4. |
| 6 | Record-note file | exists. It holds both notes. |
| 7 | L05-3 | each WP-4 example name on a scratch `human_reviewers` list is rejected. The committed register gives no errors, `human_reviewers` is empty, and no human file is accepted. |
| 8 | L05-3 before and after | set A names that pass: 21 of 22 on the base, 0 of 22 on the head. |
| 9 | Can-fail proofs (a) and (b) | both red as expected, in scratch copies. See below. |
| 10 | Rules 16, 18, 19 | no protected file changed. No earlier test changed. See scope self-check. |
| 11 | No bar, no human label | no added line sets a bar, a floor, a threshold, or an agreement-rate floor. No added line writes a human label. The DEV-9 bar phrase does not appear in the diff (0 matches). |
| 12 | Limits and OPEN items | recorded below. |

## Can-fail proofs (OBSERVED, clean export, scratch copies only; `python3 -B src/canfail_lab05_fu.py`, exit 0)
```
counts: the pair fails 1 of 4 mutations; the pair plus the new test fails 4 of 4

(a) remove the new pin logic (probe_pin_problems returns [] and the two direct live tests do nothing)
mutation 1, 2, 3: live pin tests that failed: none; the pair passes -> the mutation PASSES again
mutation 4: the pair fails (test_two_runs_are_byte_identical_and_exit_zero) -> still caught by the pair
the in-memory mutation tests of the pin file fail with the logic removed
expected: with the logic removed the live pin tests pass for every mutation -> RED as expected

(b) restore the base backstop (calibration.py from the committed base copy)
head: test_fu_backstop -> Ran 55 tests OK; set A names that pass: 0 of 22
base: test_fu_backstop -> FAILED; set A names that pass: 21 of 22
base: test_calibration -> Ran 69 tests OK
expected: the WP-4 example names pass again on the base backstop -> RED as expected
```
The full output is in `docs/engineering/returns/evidence/fu-canfail-proofs.txt`. In proof (b), some base failures are errors only because the base module has no `agent_rule`, `_tokens`, or `_simp`. The output lists those apart from the tests with a FAIL line.

## Review rounds (read-only `claude-opus-5-5`, medium)
- Round 1, head `ed3ce67`: 1 MAJOR, 3 MINOR, 1 NIT, and the known ingest commit item. The MAJOR: Hangul filler characters and some look-alike letters passed. MINOR: role words with digits or a plural passed. MINOR: some human names were newly rejected. MINOR: the plan text differs from the code. Commit `0395e40` fixed the code findings.
- Round 2, head `0395e40`: 2 MAJOR, 2 MINOR, 1 NIT, and the known item. MAJOR: the round 1 fix let "Manus AI" and some spaced "Bot" names pass again. MAJOR: more look-alike letters passed. MINOR: role words with a suffix passed. Commit `d722669` fixed them.
- Round 3, head `d722669`: 0 MAJOR, 3 MINOR, 2 NIT, and the known item. MINOR: keyboard look-alikes ("Examlner", "CIaude", "E-x-a-m-i-n-e-r") passed. MINOR: a family word plus s or x passed. Commit `5b13244` fixed them.
- Round 4, head `5b13244`: 0 MAJOR, 3 MINOR, 2 NIT, and the known item. MINOR: the keyboard rule rejected "Fabie", "Liama", and "Clau De". MINOR: full-width and variant bar forms passed. Commit `d979973` fixed them.
- Round 5, head `d979973`: 0 MAJOR, 2 MINOR, 4 NIT, and the known item. One MINOR is new: the round 4 fix re-opened "Liama3", "Liamabot", "Fabiebot", and similar forms. The other MINOR is the plan mismatch, to record here. The backstop kept trading new gaps for new false positives. After round 5, the remaining forms are recorded as limits below, not fixed in more code.
- NIT items recorded, not fixed: the tests that pin open gaps (see Limits). The `is_agent_seat` docstring says "A family word plus s or x is rejected (R4)", which is not true for the ambiguous family words and "Llamas". The same docstring says i and l count as one letter, which is not true for fable and llama without a marker. One assertion in `test_fu_backstop.py` (`self.assertIsNone(cal._keyboard_rule(...) and None)`) can never fail. Some bar-like characters still pass (U+0964, U+FE33, U+FE31, U+2016).

## Dated amendments to the follow-up plan (2026-12-21)
The plan `docs/engineering/fu-followup-plan.md` is not edited (rule 18). The rules as built differ from the plan in these places:
1. The plan names rules R0 to R6. The code has R0, R0s, R1 to R4, and R6 to R8. R0s is R0 applied to the normalized form. R7 is the wildcard step for mixed-script words. R8 is the keyboard look-alike form. There is no separate R5. The camel-case split feeds R2.
2. Plan section 6.2 item 7 says "1 -> i or l". The code maps 1 to i and, in a second form, 1 to l.
3. Plan R3 says that a name must not hold manus, bard, mistral, or perplexity as a token. As built, the backstop rejects these words only as the whole name. It also rejects them with a suffix, or beside a digit or a bot, ai, or agent signal. So "Manus O'Riordan" and "Alexander Bard" pass.
4. Plan section 6.7 says that a spaced "Bot" form is caught. As built, a spaced "Bot" beside an unlisted plain word passes (see Limits).
5. The plan lists the Manus, Mistral, and Bard human names as rejected. As built, they pass when they are one word among others.
6. R8 has special cases that the plan does not name. For fable and llama, the l/i swap applies only with a marker. "Claude" is joined across pieces only when it is spelled out.

## Agreement (reported separately, no blended score)
- Human agreement: OPEN, `human_n` 0. No human label was written. No agent label counts as a human label.
- Agent agreement: this packet did not recompute it. The WP-4 record reports 19/19 as an agent-agreement proxy.
- Judged rows: 0.

## Limits
- L05-3 is narrowed, not fully closed. The backstop is a form filter. The real gate stays the `human_reviewers` allowlist, which Russell owns and which is empty.
- "<unlisted word> Bot" passes, for example "Zed Bot" and "Jarvis Bot". A stricter rule would reject "Ben Bot" and "Gerrit Bot", which are real Dutch names. A given-name list would be a list of human writers, and brief item 4 says to stop in that case. Reviews 3, 4, and 5 rate this an acceptable recorded limit.
- Agent-like look-alikes that pass after round 5: "Liama3", "Liama2", "Liama-3", "Ilama3", "Ilama 3", "Liama 3.1", "Liamabot", "Liama Bot", "Liama AI", "Liamax", "Fabiebot", "Fabie bot", "Fabie AI", "Fabie2", "Iiama". The bare words "Fabie", "Liama", and "Ilama" pass on purpose, because a person can hold them. "FABIE" also passes.
- Other forms that pass: "Llamas" and "Llamasbot" (the surname Llamas is exempt). Short split forms such as "Gem Ini", "Son Net", and "Gro K". "Clau De" and "Cla Udes". A word with more than three non-Latin letters. A name made wholly of look-alike non-Latin letters. Keyboard swaps beyond the handled set, for example "vv" for "w".
- Human-holdable names that the rule rejects (`LIMIT_REJECTED` in the test file): "Ai", "Ian Examiner", "Ana Agent", "Mary Copilot", "Claude Monet", "Kai Bot", "Bard", "Manus", "Bot", "Gemini Rodriguez", "Grøk Smith" (with ø, U+00F8). Also "Llamax", and "Clau-De" as a spelled-out form.
- Limit pins: `test_spaced_bot_with_an_unlisted_word_passes`, `test_wildcard_reads_at_most_three_non_latin_letters_in_a_word`, and "Zed Bot" in `CONTROLS_R2` assert that a known gap stays open. A later packet that closes such a gap must replace these pins in a new test file (rule 19).
- Test edit pin: the in-memory mutation tests use a stand-in fresh record. The stand-in starts from the committed WP-3 rows. It takes the probe fields from the WP-6 record. The live tests use the real fresh record.

## Deviations
1. Ingest copies tracked by mistake. The build commit `6f42ea5` added the 18 untracked ingest copies, because the operator used `git add -A`. That commit adds 10,982 lines, over the 7,500-line figure of rule 8. Commit `ed3ce67` removed them from the tree again with `git rm --cached`. No amend was used. The diff from the base to the head does not contain them. The blobs stay in the branch history of `6f42ea5`. A squash merge would keep them out of `main` history. That is Mesh's call.
2. Mutation 4 is caught by the pair already. See the before and after table.
3. Proof (a) also turns off the two direct live pin tests, not only `probe_pin_problems`. Those tests would otherwise still catch mutations 1 and 2.
4. The run was interrupted at about 11:15 AM CT while the review 3 fix run was active. The fix run finished on its own, and the work continued from its result. No work was lost.

## Carried follow-ups
| Id | This packet |
|---|---|
| Test edit pin | Done. New test. |
| WP-2 output change | Done. Record note. |
| Stale method text | Done. Record note. `src/canfail_suite.py` unchanged. |
| L05-3 WP4-BACKSTOP | Done, with the limits above. |
| Full-suite `abstain_correct` | Carried. OPEN. |
| L05-1 limits | Carried. OPEN. |
| DEV-W4-1 | Carried. This packet writes no judged row. |
| Group membership check | Carried. |
| `wilson()` clamp note | Carried. |
| WP-6 NITs | Carried. |
| FU-L05-6 | Carried. Russell decides DEV-9. The DEV-9 bar phrase is not written in the diff. |
| Human review | Carried. OPEN with `human_n` 0. |
| FU-L05-8 | Carried. No CI change. There is no PR and no CI for this packet yet. |

## Scope self-check (every file touched, base to head)
- `lab-05-evaluation-platform/docs/engineering/fu-base-versions/calibration.py.base` (new)
- `lab-05-evaluation-platform/docs/engineering/fu-followup-plan.md` (new)
- `lab-05-evaluation-platform/docs/engineering/lab05-fu-record-notes-2026-12-21.md` (new)
- `lab-05-evaluation-platform/docs/engineering/returns/evidence/fu-canfail-proofs.txt` (new)
- `lab-05-evaluation-platform/docs/engineering/returns/RT-7-fu-return.md` (new, this file)
- `lab-05-evaluation-platform/src/calibration.py` (modified, L05-3)
- `lab-05-evaluation-platform/src/canfail_lab05_fu.py` (new)
- `lab-05-evaluation-platform/src/tests/test_fu_backstop.py` (new)
- `lab-05-evaluation-platform/src/tests/test_fu_probe_pin.py` (new)
- Untracked, restored copies (not committed): the 7 frozen Lab 01 files and the 18 ingest copies.

## Follow-ups (out of scope or OPEN)
- The L05-3 limits above stay OPEN for a later packet.
- The full-suite `abstain_correct` stays OPEN. The L05-1 limits stay OPEN.
- Human review stays OPEN with `human_n` 0. The catch-rate bar stays OPEN. Tier confirmation stays OPEN.

## Handoff
The immutable Handoff Manifest is `/workspace/handoffs/L0205-W7-L05-FU/handoff-manifest-v1.json`, with `handoff-manifest-v1.sha256`. The builder does not send it. Mesh routes it to the reviewer and to the Solutions Architecture intake.
