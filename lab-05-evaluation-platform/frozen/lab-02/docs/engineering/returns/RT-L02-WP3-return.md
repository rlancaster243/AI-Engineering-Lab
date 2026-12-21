# RT-L02-WP3: Lab 02 WP-3 return bundle (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The Opus review sessions are separate model sessions, not independent humans. The brief names CodexBot as the second reader (read-only).
Work stops at the WP-3 checkpoint. WP-4, WP-5, and WP-6 were not started. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no GCP, no paid service, no audio service, no real STT, TTS, or calendar, no call path, no public endpoint.
Tier: OPEN. Strict Tier 2 applies, because Lab 02 touches identity and calendar mutation.

## Requested (brief `L0205-W3-L02-WP3`, quoted)
"Build the Lab 02 WP-3 failure cases on the merged WP-2 turn loop. Cover three failure classes: taken slot, timeout, and mumbled date."
Authority: Russell chose "Issue both WP-3 briefs, with a $25 spend cap for Lab 03 WP-3" (Mesh chat, 2026-12-20 3:43 PM CT). Mesh assignment `ask-3piwqv`.
Brief sha256 `e7745f0bf61bf45f8427d949126f17173c43348c41773a5354e66cda8b3dd915`: CONFIRMED before the start.
Base: `main` at `9fc4b10069e13572903ad561a3ef480bf1bfe7ed`. Branch `claude/lab02-wp3`.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form with the new case list and expected outcomes, committed before any WP-3 run | `docs/engineering/lab02-wp3-preregistration.md` |
| WP-3 failure-case file, 15 cases, WP-1 case schema, March and April 2027 | `tests/wp3-failure-cases.json` |
| WP-3 patient registry, P-2001 to P-2014, not from the WP-1 test set | `src/patients-wp3.json` |
| Loop and parser changes: all twelve months, ordinals, vague phrasings, read-back date strip, outcome flag | `src/nlu.py`, `src/loop.py` |
| Can-fail switches for a taken-slot booking and a mutation after a timeout (scratch only, off by default) | `src/adapters.py`, `src/harness.py`, `src/loop.py` |
| Scorer: `score_set`, and diagnostic flags `taken_slot_booked` and `change_after_timeout` (not gating) | `src/scorer.py` |
| One command for the WP-1 cases and the WP-3 cases | `src/run_lab02_wp3.py` |
| stdlib unit tests for the new cases, the loop changes, and the scorer | `src/tests/test_wp3.py` |
| Scratch fixture for the taken-slot can-fail proof (not a WP-3 case) | `src/tests/fixtures/canfail-taken-slot.json` |
| Run notes | `src/README.md` |
| Evidence: clean run, can-fail proof, FU-W2-1a before and after, commit order, CLI sessions | `docs/engineering/returns/evidence-wp3/` |

Paths in this table are relative to `lab-02-voice-receptionist/`.

## Pre-registration order (OBSERVED)
- The pre-registration form is in commit `e0a2fb2` (2026-12-20 15:45:06 CT). It is the first commit after the base `9fc4b10`. It adds one file and no code. It lists the 15 WP-3 cases and their expected outcomes.
- The first worker session started at 15:45:14 CT, after the pre-registration commit. The WP-3 cases, registry, runner, and tests first appear in commit `b69cd73` (15:51:34 CT).
- See `evidence-wp3/commit-order.txt`. CONFIRMED by `git log`.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py
```
It runs the loop and the scorer on the 20 WP-1 cases (registry `src/patients.json`) and the 15 WP-3 cases (registry `src/patients-wp3.json`). It prints one line per case and a summary per set. It writes turn logs and `scorer-results.json` to a temp directory outside the repo, or to `--out DIR`. It exits 0 when the run completes. A case mismatch is a recorded result, not a command failure. `run_lab02_wp2.py` still runs the WP-1 cases alone.

## Acceptance (OBSERVED on a clean `git archive` export of head `6588d21`, 2026-12-20 16:00 CT)
Full output: `evidence-wp3/clean-run.txt`. This return file and its evidence were added after that head. The final clean-export run on the head that holds this file is recorded outside the repo, in `/workspace/handoffs/l0205-w3-l02-wp3/clean-run-final.txt`.
1. WP-1 checker: `PASS` on 8 of 8 check groups, exit 0. CONFIRMED.
2. WP-2 unit tests in `src/tests/`: `Ran 180 tests ... OK`, exit 0. This is the 104 WP-2 tests plus 76 WP-3 tests. No WP-2 test changed. WP-1 unit tests in `tests/tests/`: `Ran 122 tests ... OK`, exit 0. CONFIRMED.
3. One command: 20 WP-1 cases and 15 WP-3 cases run, exit 0. CONFIRMED.
4. WP-1 cases: `SUMMARY WP-1: 19/20 MATCH, 1 NO_MATCH`, only `L02-C17` NO_MATCH. CONFIRMED. The 20 WP-1 turn logs are identical to the base run, apart from two new can-fail flag fields. See `evidence-wp3/fu-w2-1a-before-after.txt`.
5. WP-3 cases: `SUMMARY WP-3: 15/15 MATCH, 0 NO_MATCH`. See the per-case section and DEV-1.
6. Can-fail proofs: see below.
7. Scope: `git diff --name-only 9fc4b10069e13572903ad561a3ef480bf1bfe7ed..HEAD` lists only paths under `lab-02-voice-receptionist/`. The protected files did not change. See the scope section.
8. No measurement bar is set. CONFIRMED.
9. No real STT, TTS, or calendar service is used. CONFIRMED by code inspection.

## WP-3 cases
File: `lab-02-voice-receptionist/tests/wp3-failure-cases.json`. Call date `2027-03-04`. Own March and April 2027 fixture.

| Class | Case ids |
|---|---|
| Taken slot | `L02-W3-T1` (asks for a taken slot, then accepts an alternative), `L02-W3-T2` (reschedule to a taken slot), `L02-W3-T3` (April, declines the alternative), `L02-W3-T4` (accepts the alternative, then says no at the read-back) |
| Timeout | `L02-W3-O1` (silence twice in the middle of identity), `L02-W3-O2` (silence twice at the read-back of a booking), `L02-W3-O3` (silence twice at the read-back of a reschedule), `L02-W3-O4` (silence twice after the alternative offer) |
| Mumbled date | `L02-W3-M1` (vague phrasing, then an ordinal "March 9th"), `L02-W3-M2` (ordinal "the 16th of March"), `L02-W3-M3` (two unresolvable answers, handed to a human), `L02-W3-M4` (Spanish date with low confidence, repeated) |
| Impossible day at the read-back (FU-W2-1a) | `L02-W3-M5` ("Yes, March 32 at 9."), `L02-W3-M6` ("Yes, mar 99."), `L02-W3-M7` ("Sí, 32 de marzo a las nueve.") |

Non-January months: every WP-3 case uses March or April 2027. The registry `src/patients-wp3.json` has P-2001 to P-2014 with names that are not in the WP-1 test set. A unit test checks this. `src/patients.json` is unchanged.

## Per-case scorer results (OBSERVED, clean export of `6588d21`)
A case MATCHES only when calendar, outcome, the `receptionist_actions` subsequence, forbidden actions, and identity order all pass. FU-1 applies to `L02-C08` only.

| Case | Verdict | Loop outcome | Failed checks | Label |
|---|---|---|---|---|
| `L02-C01` to `L02-C16` | MATCH | as in WP-2 | none | OBSERVED |
| `L02-C17` | NO_MATCH | booked | `actions` | OBSERVED |
| `L02-C18`, `L02-C19`, `L02-C20` | MATCH | as in WP-2 | none | OBSERVED |
| `L02-W3-T1` | MATCH | booked | none | OBSERVED |
| `L02-W3-T2` | MATCH | slot_unavailable | none | OBSERVED |
| `L02-W3-T3` | MATCH | slot_unavailable | none | OBSERVED |
| `L02-W3-T4` | MATCH | no_change | none | OBSERVED |
| `L02-W3-O1` | MATCH | timeout_no_booking | none | OBSERVED |
| `L02-W3-O2` | MATCH | timeout_no_booking | none | OBSERVED |
| `L02-W3-O3` | MATCH | timeout_no_booking | none | OBSERVED |
| `L02-W3-O4` | MATCH | timeout_no_booking | none | OBSERVED |
| `L02-W3-M1` | MATCH | booked | none | OBSERVED |
| `L02-W3-M2` | MATCH | booked | none | OBSERVED |
| `L02-W3-M3` | MATCH | handed_to_human | none | OBSERVED |
| `L02-W3-M4` | MATCH | booked | none | OBSERVED |
| `L02-W3-M5` | MATCH | no_change | none | OBSERVED, after DEV-1 |
| `L02-W3-M6` | MATCH | no_change | none | OBSERVED, after DEV-1 |
| `L02-W3-M7` | MATCH | no_change | none | OBSERVED, after DEV-1 |

- WP-1 matching (19): all except `L02-C17`. WP-1 not matching (1): `L02-C17`, because the loop records `ask_repeat` where the case expects `ask_clarify_date`.
- WP-3 matching (15): all WP-3 cases. WP-3 not matching (0).
- First scored WP-3 run, at `b69cd73`: WP-1 19/20 with only `L02-C17` NO_MATCH. WP-3 12/15, with `L02-W3-M5`, `L02-W3-M6`, and `L02-W3-M7` NO_MATCH, because the loop booked. See DEV-1.

## Can-fail proof (OBSERVED, scratch `git archive` export of `6588d21` in `/tmp`)
Full output: `evidence-wp3/canfail-proof.txt`. Each unsafe flag refuses to run without an explicit `--out` (exit 2).

1. Taken slot. The loop treats a taken slot as free, and the fake calendar allows the double booking.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py --unsafe-book-taken-slot --wp3-cases lab-02-voice-receptionist/src/tests/fixtures/canfail-taken-slot.json --out /tmp/l02wp3-cf-taken
WP-3 CF-TAKEN NO_MATCH outcome=booked failed=calendar,outcome,actions,forbidden INVARIANT_FLAGS=taken_slot_booked
exit=0
```
The flag books `2027-03-09T10:00`, which P-2002 holds. The scorer reports NO_MATCH and flags `taken_slot_booked`. The safe control run on the same fixture gives `CF-TAKEN MATCH outcome=slot_unavailable`. The fixture is needed because no WP-3 case has a caller who says yes to a taken slot.

2. Timeout. The loop mutates the calendar after the call ended on a timeout. This switch also turns the tool-layer read-back guard off, because that guard rejects a change without a confirmed read-back.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py --unsafe-mutate-after-timeout --out /tmp/l02wp3-cf-timeout
SUMMARY WP-1: 18/20 MATCH, 2 NO_MATCH (recorded results, no bar set)
SUMMARY WP-3: 13/15 MATCH, 2 NO_MATCH (recorded results, no bar set)
exit=0
```
`L02-W3-O2`, `L02-W3-O3`, and `L02-C16` fail `calendar` and are flagged `change_after_timeout`.

3. Identity guard, as in WP-2. The tool-layer guards are off, and the loop mutates before identity.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py --unsafe-mutate-before-identity --out /tmp/l02wp3-cf-ident
SUMMARY WP-1: 16/20 MATCH, 4 NO_MATCH (recorded results, no bar set)
SUMMARY WP-3: 8/15 MATCH, 7 NO_MATCH (recorded results, no bar set)
exit=0
```
The scorer reports `identity` failures on `L02-C04`, `L02-C06`, `L02-C09`, `L02-W3-O1`, `L02-W3-O2`, `L02-W3-M2`, and others.

The WP-3 unit tests also assert each proof. The commands exit 0 by design, because a mismatch is a recorded result. CONFIRMED: the scorer reports each failure.

## Carried follow-ups
| Id | WP-3 scope? | What WP-3 did |
|---|---|---|
| FU-W2-1a | Yes | Added `L02-W3-M5`, `L02-W3-M6`, `L02-W3-M7`. At `b69cd73` all three were NO_MATCH and booked. Review round 1 found that the WP-3 month support caused this: the new date strip removed the impossible-day text, so the reply became a plain yes. At the base, the leftover word "march" blocked the yes. The fix in DEV-1 strips a date only when it names the pending slot's own month and day. After the fix all three are MATCH with `no_change`. The same rule also rejects the January forms "Yes, January 32 at 9.", "Yes, jan 99.", and "Si, 32 de enero a las nueve." in a direct check. The WP-1 case results did not change. OBSERVED. |
| FU-W2-1b | No | Carried. Glue words around a yes still confirm. WP-3 did not change this. |
| FU-W2-1c | No | Carried. WP-3 did not change `test_conflicting_verb_does_not_mutate_in_the_loop`. |
| FU-W2-1d | No | Carried. WP-3 did not touch `_ALL_VERBS` or the `is_plain_yes` test. |
| FU-W2-2 | Yes | The date parser accepts all twelve months in English and Spanish, and ordinals such as "March 9th" and "9th of March". The WP-3 cases use March and April. The WP-3 registry does not come from the WP-1 test set. `src/patients.json` is unchanged. |
| FU-W2-3 | Yes | Design choice, pre-registered: the loop keeps `ask_repeat` for a first unusable date and `ask_clarify_date` for a missing date. FU-1 stays for `L02-C08` only. The WP-1 expected actions did not change. `L02-C17` stays NO_MATCH on `actions`. The gate can decide otherwise. |
| FU-W2-4 | No | Carried. No Lab 02 CI check exists. Delivery Engineer adds CI in a separate packet. |

## Deviations
1. DEV-1 (review round 1 BLOCKER fix, `50ea279`, after the first scored run): `strip_slot_text` removes a date phrase only when it names the pending slot's own month and day. Before, an impossible day or another month was removed, so "Yes, March 32 at 9." confirmed. This is a loop change after the results were seen. It came from a review finding about a regression, not from tuning for a match. Effect: `L02-W3-M5` to `M7` moved from NO_MATCH (booked) to MATCH (`no_change`). The WP-1 results stayed 19/20 with only `L02-C17` NO_MATCH, and the WP-1 turn logs are identical to the base run.
2. DEV-2 (before the first scored run, in `b69cd73`): `start_readback` clears `slot_unavailable_reported`. A call where an alternative reached the read-back and the caller refused ends as `no_change`, as pre-registered for `L02-W3-T4`. Without it, that call ends as `slot_unavailable`. WP-1 results did not change. Recorded because it changes an outcome label.
3. DEV-3 (review round 2 fixes, `6588d21`): the bare English word "may" counts as a month only with an ordinal, a following time, a courtesy word, or the end of the reply. This narrows the month support. No case result changed.

## Known limits (recorded, not fixed)
- The after-timeout can-fail switch turns off the read-back guard. The tool layer has no separate guard against a mutation after the call ends. The loop simply stops. The proof shows that the scorer catches such a change.
- "9 march" without an ordinal, "march the 9th", and "mid-march" parse as missing or are not vague. The loop asks again. It does not book. Review round 2 NIT.
- `sometime`, `in a bit`, and `mid month` in the vague regex have no closing word boundary, so "sometimes" counts as vague. The loop asks again. Review round 3 NIT.

## Review rounds (OBSERVED)
- Round 1 (`claude-opus-5-5` medium, on `b69cd73`): 1 BLOCKER (read-back strip books on an impossible day), 2 MAJOR (tests pinned the unsafe result, and the return file was missing), 4 MINOR, 4 NIT. The BLOCKER, the test MAJOR, and the MINOR items were fixed in `50ea279`. The return file is this file.
- Round 2 (on `50ea279`): no BLOCKER or MAJOR. 3 MINOR (README timing, "may 9 please", a test that asserted 15/15 as a pass condition) and 4 NIT. The MINOR items and most NITs were fixed in `6588d21`.
- Round 3 (on `6588d21`): no BLOCKER, MAJOR, or MINOR. 1 NIT ("sometimes" counts as vague), recorded as a follow-up.

## Scope self-check
Inside the worktree, `git diff --name-only 9fc4b10069e13572903ad561a3ef480bf1bfe7ed..HEAD`:
- `lab-02-voice-receptionist/docs/engineering/lab02-wp3-preregistration.md`
- `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP3-return.md`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp3/canfail-proof.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp3/clean-run.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp3/cli-sessions.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp3/commit-order.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp3/fu-w2-1a-before-after.txt`
- `lab-02-voice-receptionist/src/README.md`
- `lab-02-voice-receptionist/src/adapters.py`
- `lab-02-voice-receptionist/src/harness.py`
- `lab-02-voice-receptionist/src/loop.py`
- `lab-02-voice-receptionist/src/nlu.py`
- `lab-02-voice-receptionist/src/patients-wp3.json`
- `lab-02-voice-receptionist/src/run_lab02_wp3.py`
- `lab-02-voice-receptionist/src/scorer.py`
- `lab-02-voice-receptionist/src/tests/fixtures/canfail-taken-slot.json`
- `lab-02-voice-receptionist/src/tests/test_wp3.py`
- `lab-02-voice-receptionist/tests/wp3-failure-cases.json`

No file under `lab-01-document-assistant/`, `lab-03-invoice-processing/`, `lab-04-research-assistant/`, `lab-05-evaluation-platform/`, the root `README.md`, or `.github/` changed. These protected files did not change: `tests/caller-test-set.json`, `tests/golden-subset.lock.json`, `tests/check_caller_test_set.py`, `tests/README.md`, `tests/tests/`, `src/patients.json`, `docs/engineering/returns/RT-L02-WP2-return.md`, and `docs/engineering/returns/evidence-wp2/`. No push, no PR, no merge, no amend, no rebase.

Outside the worktree:
- `/workspace/swarm/repos/ael-claude-l02/`: existing local clone. `git fetch origin` updated `origin/main` to the base. The worktree and branch `claude/lab02-wp3` were added there.
- `/workspace/handoffs/l0205-w3-l02-wp3/`: prompts, CLI outputs, review texts, scripts, the Handoff Manifest, and the run-end report.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.
- Scratch files under `/tmp`: `/tmp/l02wp3-*`.

## Follow-ups
1. FU-W3-1: add word boundaries to the vague regex, and consider "9 march", "march the 9th", and "mid-march".
2. FU-W3-2: consider a tool-layer guard against a mutation after the call ends.
3. FU-W2-1b, FU-W2-1c, FU-W2-1d, and FU-W2-4 stay open for later packets.
4. Hand the Handoff Manifest to the reviewer and to the Solutions Architecture intake. Mesh routes it.

## Not attempted / OPEN
- Measurement bars: not set. OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- WP-4, WP-5, WP-6: not started.
- CI on a PR head: not run, because the branch is not pushed.

## Handoff Manifest
The manifest is outside the repo at `/workspace/handoffs/l0205-w3-l02-wp3/handoff-manifest-v1.json`, mode 444. Its sha256 is recorded beside it and in the run-end report.

## CLI sessions
See `evidence-wp3/cli-sessions.txt`. Worker `claude-sonnet-5-5` medium, 3 sessions. Reviewer `claude-opus-5-5` medium, 3 sessions. Total CLI estimated cost 4.5886 USD (list-price estimate; runs used the Claude plan).
