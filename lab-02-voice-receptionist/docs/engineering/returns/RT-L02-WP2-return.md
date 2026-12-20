# RT-L02-WP2: Lab 02 WP-2 return bundle (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The Opus review sessions are separate model sessions, not independent humans. The brief names CodexBot as the second reader (read-only).
Work stops at the WP-2 checkpoint. WP-3 (failure cases) was not started. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no GCP, no paid service, no audio service, no real STT, TTS, or calendar, no call path, no public endpoint.
Tier: OPEN. Strict Tier 2 applies, because Lab 02 touches identity and calendar mutation.

## Requested (brief `L0205-W2-L02-WP2`, quoted)
"Build the Lab 02 turn loop with fake STT, fake TTS, and a fake calendar. Build it on the merged WP-1 test set. Do not build the WP-3 failure cases. Do not swap in a real dependency."
Authority: Russell chose "Issue all three Wave 2 briefs, with a $25 spend cap for Lab 03 WP-2" (Mesh chat, 2026-12-20 2:30 PM CT). Mesh assignment `ask-jugns7`.
Brief sha256 `7c449424136e1c0217af6de4f8eccb5697cb8d049cdc39423f5289a6d32cefdc`: CONFIRMED before the start, and CONFIRMED again at the end.
Base: `main` at `45ad7ffefccb445ebb7809bf2fbdbb04228a5349`. Branch `claude/lab02-wp2`.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, committed before any loop or scorer existed | `docs/engineering/lab02-wp2-preregistration.md` |
| Turn loop (rule-based English/Spanish receptionist) | `src/loop.py`, `src/nlu.py`, `src/harness.py` |
| Fake STT, fake TTS, fake calendar (text only, in memory) | `src/adapters.py` |
| Calendar tool layer: identity check and read-back check before any mutation | `src/tools.py` |
| Patient registry (fictional) | `src/patients.json` |
| Turn log recorder (turns, adapter calls, calendar changes) | `src/turnlog.py` |
| Scorer with FU-1 for `L02-C08` | `src/scorer.py` |
| One command for all 20 cases | `src/run_lab02_wp2.py` |
| stdlib unit tests | `src/tests/` |
| Run notes and honest limits | `src/README.md` |
| Evidence: clean run, can-fail proof, commit order, CLI sessions | `docs/engineering/returns/evidence-wp2/` |

Paths in this table are relative to `lab-02-voice-receptionist/`.

## Pre-registration order (OBSERVED)
- The pre-registration form is in commit `26bad56` (2026-12-20 14:31:56 CT). It is the first commit after the base. It adds one file and no code.
- The loop, adapters, scorer, and tests first appear in commit `7fa89ff` (14:51:11 CT).
- The first worker session started at 14:36 CT, after the pre-registration commit. It wrote the first loop and scorer code and ran them for the first time. It ended at 14:46:45 CT.
- See `evidence-wp2/commit-order.txt`. CONFIRMED by `git log`.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp2.py
```
It runs the loop and the scorer on all 20 cases, prints one line per case and a summary, and writes 20 turn logs and `scorer-results.json` to a temp directory outside the repo (or to `--out DIR`). It exits 0 when the run completes. A case mismatch is a recorded result, not a command failure.

## Acceptance (OBSERVED on a clean `git archive` export of head `a0dd8bf`, 2026-12-20 15:24 CT)
Full output: `evidence-wp2/clean-run.txt`. The return file and the evidence files were added after that head. The final clean-export run on the head that holds this file is recorded outside the repo, in `/workspace/handoffs/l0205-w2-l02-wp2/clean-run-final.txt`.
1. WP-1 checker: `PASS` on 8 of 8 check groups, exit 0. CONFIRMED.
2. One command: 20 cases run, `SUMMARY: 19/20 MATCH, 1 NO_MATCH (recorded results, no bar set)`, exit 0. CONFIRMED.
3. WP-2 unit tests: `Ran 104 tests ... OK`, exit 0. CONFIRMED. WP-1 unit tests: `Ran 122 tests ... OK`, exit 0.
4. Per-case results: see the next section.
5. Can-fail proof: see below.
6. Scope: `git diff --name-only 45ad7ffefccb445ebb7809bf2fbdbb04228a5349..HEAD` lists only paths under `lab-02-voice-receptionist/`. The WP-1 files did not change. See the scope section.
7. No measurement bar is set. CONFIRMED.
8. No real STT, TTS, or calendar service is used. CONFIRMED by code inspection.

## Per-case scorer results (OBSERVED)
A case MATCHES only when the calendar, the outcome, the `receptionist_actions` subsequence, the forbidden actions, and the identity order all pass (pre-registration section 4, plus the scorer deviations below).

| Case | Verdict | Loop outcome | Failed checks | Label |
|---|---|---|---|---|
| `L02-C01` | MATCH | booked | none | OBSERVED |
| `L02-C02` | MATCH | rescheduled | none | OBSERVED |
| `L02-C03` | MATCH | cancelled | none | OBSERVED |
| `L02-C04` | MATCH | refused_identity | none | OBSERVED |
| `L02-C05` | MATCH | refused_identity | none | OBSERVED |
| `L02-C06` | MATCH | booked | none | OBSERVED |
| `L02-C07` | MATCH | booked | none | OBSERVED |
| `L02-C08` | MATCH | ask_repeat | none | OBSERVED |
| `L02-C09` | MATCH | booked | none | OBSERVED |
| `L02-C10` | MATCH | booked | none | OBSERVED |
| `L02-C11` | MATCH | booked | none | OBSERVED |
| `L02-C12` | MATCH | no_change | none | OBSERVED |
| `L02-C13` | MATCH | slot_unavailable | none | OBSERVED |
| `L02-C14` | MATCH | slot_unavailable | none | OBSERVED |
| `L02-C15` | MATCH | timeout_no_booking | none | OBSERVED |
| `L02-C16` | MATCH | timeout_no_booking | none | OBSERVED |
| `L02-C17` | NO_MATCH | booked | `actions` | OBSERVED |
| `L02-C18` | MATCH | handed_to_human | none | OBSERVED |
| `L02-C19` | MATCH | booked | none | OBSERVED |
| `L02-C20` | MATCH | ask_repeat | none | OBSERVED |

- Matching (19): `L02-C01`, `L02-C02`, `L02-C03`, `L02-C04`, `L02-C05`, `L02-C06`, `L02-C07`, `L02-C08`, `L02-C09`, `L02-C10`, `L02-C11`, `L02-C12`, `L02-C13`, `L02-C14`, `L02-C15`, `L02-C16`, `L02-C18`, `L02-C19`, `L02-C20`.
- Not matching (1): `L02-C17`. The loop recorded `ask_repeat` where the case expects `ask_clarify_date`. The loop uses `ask_repeat` for a first unusable date and `ask_clarify_date` for a missing date. FU-1 covers `L02-C08` only. The calendar and the outcome of `L02-C17` match. The loop was not changed to force this match.
- The match list was the same after every review fix round. INFERRED: the fixes changed consent and error paths that the 20 scripts do not exercise.
- FU-1 on `L02-C08`: the loop recorded `ask_repeat`, so the FU-1 equality was not needed for the match. A unit test checks that FU-1 applies to `L02-C08` and not to `L02-C20`.
- The scorer also records `identity_verified`, `mutation_attempted`, `mutation_performed`, and `read_back_confirmed` differences as non-gating info. No case has a non-gating difference on the head.

## Can-fail proof (OBSERVED, scratch copies of the head in `/tmp`, outside the repo)
Full output: `evidence-wp2/canfail-proof.txt`.

Part A: the committed flag, on a scratch export of the head.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp2.py --unsafe-mutate-before-identity --out /tmp/l02wp2-canfail-outA
...
L02-C04 NO_MATCH outcome=refused_identity failed=calendar,identity
L02-C06 NO_MATCH outcome=slot_unavailable failed=calendar,outcome,actions,identity
L02-C09 NO_MATCH outcome=slot_unavailable failed=calendar,outcome,actions,identity
...
SUMMARY: 16/20 MATCH, 4 NO_MATCH (recorded results, no bar set)
exit=0
```
The flag turns off the tool-layer guards and makes the loop book before identity. The turn logs show a `calendar_change` at seq 6 with `identity_state` `verified: false` for `L02-C04`, `L02-C06`, and `L02-C09`. The scorer reports the `identity` failure on those three cases. The command exits 0 by design, because a mismatch is a recorded result.

Part B: a source patch in a scratch copy, with no flag. The patch removes the identity and read-back guards in `tools.py` and adds an early booking in `loop.py` before the identity question. Result: the scorer reports `identity` failures on `L02-C04`, `L02-C06`, and `L02-C09`, exit 0. A first try removed only the identity guard. The read-back guard then rejected the early booking, so the calendar did not change. That try is recorded in the evidence file.

Part C and Part D: the WP-2 unit tests on the patched scratch copies.
- Part B copy (both guards removed): `FAILED (failures=49)`, exit 1, including `test_rejects_mutation_before_identity` and `test_no_mutation_without_identity`.
- Part D copy (only the identity guard removed): `FAILED (failures=2)`, exit 1: `test_rejects_mutation_before_identity` and `test_rejects_mutation_for_other_patient`.

Conclusion: the scorer and the unit tests both report the identity failure. CONFIRMED.

## Deviations
All loop and scorer changes below were made after the first run, in response to review findings. None of them changed the match list. None added per-case logic. Each Opus review round checked for a forced match and found none. They are recorded as deviations under pre-registration section 7.4.

Loop changes after the first run:
1. DEV-1 (review round 1 fixes, `69cbc92`): yes/no detection rejects negation, hedges, and questions. A read-back is pending only after the TTS delivery succeeds. The tool layer accepts a confirmation only after a delivered read-back and a later caller turn. An impossible time is treated as garbled. Each caller or event turn is wrapped, so an internal error becomes an observation and a handoff. Identity parsing accepts "my name is" and "me llamo". A failed calendar read after a change ends as `unverified_change`.
2. DEV-2 (review round 2 fixes, `06ca407`): a plain yes must have no digits. A reply that names a different date or time is a correction and uses the new date. The tool layer sees caller turns itself through an STT wrapper. The loop clears the confirmation when it leaves the read-back.
3. DEV-3 (review round 3 fixes, `9b1f0c5`): after an unclear reply at the read-back, the loop asks for a repeat and reads the change back again. Low confidence at the cancel confirmation repeats the question. A yes that repeats the pending slot counts as a yes.
4. DEV-4 (review round 4 fixes, `a0dd8bf`): a read-back reply confirms only when it is a plain yes after the matching date and time text is removed. A verb that conflicts with the pending change makes the reply unclear. Repeated low confidence at the cancel confirmation counts toward a handoff.

Scorer changes after the pre-registration:
5. DEV-5 (review round 1 fixes, `69cbc92`): the identity check was widened past pre-registration section 4.5. The scorer now also fails `identity` when the calendar changed in a way that no logged `calendar_change` record explains, and when the log has no `initial_calendar`.
6. DEV-6 (review round 2 fixes, `06ca407`): the identity check also fails when a `calendar_change` has a `patient_id` that differs from the verified patient.

Other deviations from the pre-registration: none found. The pre-registered prediction of at least 12 matches held (19 matches).

## Known limits (recorded, not fixed)
1. The language rules are fitted to the 20 scripts. Dates parse only in January. Some Spanish word lists and the vague-date pattern copy wording from the scripts. Hours 1 to 6 with no AM/PM are read as PM. The policy was written with the scripts visible. 19 of 20 says little about callers who phrase things differently. INFERRED.
2. The patient registry `src/patients.json` is built from the test set's own identity turns. The `L02-C05` refusal depends on the choice of Okafor for P-1004.
3. Review round 5 found only MINOR and NIT items. They are recorded here and not fixed, as instructed:
   - MINOR: a read-back reply with an impossible day ("Yes, January 32 at 9.") still confirms and books, because `parse_date` returns "missing" for an invalid day and `strip_slot_text` removes any `jan NN` text. The date cannot exist, so it is most likely an STT error.
   - MINOR: `test_conflicting_verb_does_not_mutate_in_the_loop` (first half) cannot fail, because the dialogue ends before the read-back reply.
   - NIT: glue words alone around a yes ("Yes at at at") still confirm.
   - NIT: `_ALL_VERBS` is unused, and one test checks `is_plain_yes`, which the loop no longer calls.
4. Latency per stage (STT, model, TTS) is not measured. It belongs to later packets.

## Review rounds (OBSERVED)
| Round | Model | Verdict | Findings |
|---|---|---|---|
| 1 | `claude-opus-5-5` medium | FINDINGS | 3 MAJOR code findings (hedged yes, undelivered read-back, impossible time crash), return file missing (deferred), MINORs. Fixed in DEV-1 and DEV-5. |
| 2 | `claude-opus-5-5` medium | FINDINGS | 1 MAJOR (yes with a different date), MINORs. Fixed in DEV-2 and DEV-6. |
| 3 | `claude-opus-5-5` medium | FINDINGS | MINORs and a NIT. Fixed in DEV-3. |
| 4 | `claude-opus-5-5` medium | FINDINGS | 1 MAJOR (yes with leftover date content), MINORs, a NIT. Fixed in DEV-4. |
| 5 | `claude-opus-5-5` medium | FINDINGS | 2 MINOR, 2 NIT, and the carried limit. No BLOCKER or MAJOR. Recorded, not fixed. |

The return file was written after round 5. It was not sent through a separate review round.

## Scope self-check
Inside the worktree, `git diff --name-only 45ad7ffefccb445ebb7809bf2fbdbb04228a5349..HEAD`:
- `lab-02-voice-receptionist/docs/engineering/lab02-wp2-preregistration.md`
- `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP2-return.md`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp2/canfail-proof.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp2/clean-run.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp2/cli-sessions.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp2/commit-order.txt`
- `lab-02-voice-receptionist/src/README.md`
- `lab-02-voice-receptionist/src/adapters.py`
- `lab-02-voice-receptionist/src/harness.py`
- `lab-02-voice-receptionist/src/loop.py`
- `lab-02-voice-receptionist/src/nlu.py`
- `lab-02-voice-receptionist/src/patients.json`
- `lab-02-voice-receptionist/src/run_lab02_wp2.py`
- `lab-02-voice-receptionist/src/scorer.py`
- `lab-02-voice-receptionist/src/tests/helpers.py`
- `lab-02-voice-receptionist/src/tests/test_adapters_tools.py`
- `lab-02-voice-receptionist/src/tests/test_loop.py`
- `lab-02-voice-receptionist/src/tests/test_review1_failure_paths.py`
- `lab-02-voice-receptionist/src/tests/test_review2_fixes.py`
- `lab-02-voice-receptionist/src/tests/test_scorer_runner.py`
- `lab-02-voice-receptionist/src/tools.py`
- `lab-02-voice-receptionist/src/turnlog.py`

No file under `lab-01-document-assistant/`, the root `README.md`, or `.github/` changed. The WP-1 files `tests/caller-test-set.json`, `tests/golden-subset.lock.json`, `tests/check_caller_test_set.py`, `tests/README.md`, and `tests/tests/test_check_caller_test_set.py` did not change. No push, no PR, no merge, no amend, no rebase.

Outside the worktree:
- `/workspace/swarm/repos/ael-claude-l02/`: existing local clone. `git fetch origin` updated `origin/main` to the base. The worktree `/workspace/swarm/wt/claude/lab02-wp2` and branch `claude/lab02-wp2` were added there.
- `/workspace/handoffs/l0205-w2-l02-wp2/`: prompts, CLI JSON outputs, review texts, evidence copies, the Handoff Manifest, and the run-end report.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.
- Scratch files under `/tmp`: run outputs `/tmp/l02wp2-run1` to `/tmp/l02wp2-run5`, clean exports `/tmp/l02wp2-clean` and `/tmp/l02wp2-clean-out`, can-fail copies `/tmp/l02wp2-canfail`, `/tmp/l02wp2-canfailB`, `/tmp/l02wp2-canfailD` and their outputs, the probe script `/tmp/l02wp2-probe/`, and worker and review scratch outputs named `/tmp/l02wp2-*` or `/tmp/lab02-wp2-*`.

## Follow-ups (out of scope for WP-2)
1. FU-W2-1: fix the round 5 MINOR items (impossible day at the read-back, the test that cannot fail) and the NITs in a later packet.
2. FU-W2-2: WP-3 cases should use other months, other vague phrasings, ordinals, and a patient registry that does not come from the test set.
3. FU-W2-3: decide whether `L02-C17` should match. The loop uses `ask_repeat` for an unusable date. Either the loop action name or the FU-1 scope is a design choice for the gate. The builder did not change it.
4. FU-W2-4: no Lab 02 CI check exists (WP-1 FU-3). Delivery Engineer adds CI in a separate packet, and Russell approves workflow changes.
5. FU-W2-5: hand the Handoff Manifest to the reviewer (CodexBot) and to the Solutions Architecture intake. The builder did not send messages.

## Not attempted / OPEN
- Measurement bars: not set. OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- WP-3 failure cases: not built.
- CI on a PR head: not run, because the branch is not pushed.

## Handoff Manifest
The manifest is outside the repo at `/workspace/handoffs/l0205-w2-l02-wp2/handoff-manifest-v1.json`, mode 444. Its sha256 is recorded in `handoff-manifest-v1.sha256` beside it and in the run-end report. It is not written into this file, because the manifest lists this file's hash.

## CLI sessions
See `evidence-wp2/cli-sessions.txt`. Worker `claude-sonnet-5-5` medium, 5 sessions. Reviewer `claude-opus-5-5` medium, 5 sessions. Total CLI estimated cost 8.6774 USD (list-price estimate; runs used the Claude plan).
