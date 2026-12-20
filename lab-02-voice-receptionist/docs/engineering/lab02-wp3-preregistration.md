# Lab 02 WP-3 pre-registration: failure cases (taken slot, timeout, mumbled date)

Brief `L0205-W3-L02-WP3`, sha256 `e7745f0bf61bf45f8427d949126f17173c43348c41773a5354e66cda8b3dd915`. Authority: Russell chose "Issue both WP-3 briefs, with a $25 spend cap for Lab 03 WP-3" (Mesh chat, 2026-12-20 3:43 PM CT). Mesh assignment `ask-3piwqv`. Builder: ClaudeBot. Branch `claude/lab02-wp3`, base `main` at `9fc4b10069e13572903ad561a3ef480bf1bfe7ed`.

This file is written and committed BEFORE any WP-3 case file, WP-3 registry, loop change, WP-3 scorer, or WP-3 unit test exists, and before the first scored run for WP-3. A later change to a rule or an expected outcome in this file is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier. Lab 02 touches identity and calendar mutation.

## 1. Scope
- WP-3 builds a new WP-3 failure-case file, a separate WP-3 patient registry, the loop changes that the failure cases need, a scorer that records WP-1 and WP-3 results, one command, and stdlib unit tests.
- WP-3 keeps the fake STT, fake TTS, and fake calendar. No real STT, TTS, calendar, audio service, paid service, GCP, or public endpoint.
- WP-3 does not start WP-4, WP-5, or WP-6. WP-3 sets no measurement bar.
- stdlib Python only.
- These files do not change: `tests/caller-test-set.json`, `tests/golden-subset.lock.json`, `tests/check_caller_test_set.py`, the WP-1 unit tests in `tests/tests/`, `src/patients.json`, the WP-2 return file `docs/engineering/returns/RT-L02-WP2-return.md`, and the WP-2 evidence in `docs/engineering/returns/evidence-wp2/`.

## 2. Deliverables (fixed)
1. This pre-registration form, the first commit after the base.
2. WP-3 failure-case file `lab-02-voice-receptionist/tests/wp3-failure-cases.json`. It uses the WP-1 case schema (`case_id`, `title`, `case_types`, `dialogue`, `expected_outcome`). It has its own `call_date` and its own `calendar_fixture`, in March 2027.
3. WP-3 patient registry `lab-02-voice-receptionist/src/patients-wp3.json`. Its patients (P-2001 to P-2014) are fictional and do not come from the WP-1 test set. The WP-1 cases keep `src/patients.json`.
4. Loop changes that the failure cases need. The identity check and the read-back check stay in the tool layer. Each adapter error stays an observation.
5. A scorer for the WP-3 cases, or an extension of the WP-2 scorer. The WP-1 scorer rules in the WP-2 pre-registration section 4 stay the same for the WP-1 cases.
6. One command that runs the loop and the scorer on the 20 WP-1 cases and on all WP-3 cases.
7. stdlib unit tests for the new cases, the loop changes, and the scorer.

## 3. Design rules (fixed before the build)
- The loop never reads `expected_outcome` and never branches on `case_id`. The harness picks the registry and the fixture for a case set. The loop does not know which set it runs.
- The loop does not copy receptionist turns from the script.
- Taken slot: the loop never books a slot that the calendar shows as booked. A taken slot is reported. The loop offers an alternative when one exists.
- Timeout: two `silence_timeout` events end the call with `timeout_no_booking`. The loop does not mutate the calendar after a timeout.
- Mumbled or unclear date: the loop asks the caller to repeat or clarify. A second unclear date hands the call to a human. The loop never books from an unclear date.
- FU-W2-2 months: the date parser accepts all twelve months, in English and in Spanish, and ordinals such as "March 9th" and "9th of March". January dates parse exactly as before.
- FU-W2-1a: WP-3 adds impossible-day read-back cases and records the result. WP-3 does not force a fix. A loop change after the first scored run is a recorded deviation.
- FU-W2-3 design choice, made before the build: WP-3 keeps the loop action `ask_repeat` for a first unusable date and `ask_clarify_date` for a missing date. WP-3 does not widen FU-1 and does not change the WP-1 expected actions. `L02-C17` is expected to stay NO_MATCH on `actions`.

## 4. WP-3 case fixture (fixed)
- `call_date`: `2027-03-04` (Thursday).
- `calendar_fixture`: timezone America/Chicago, slot_minutes 30.
- `open_slots`: `2027-03-09T09:00`, `2027-03-09T09:30`, `2027-03-09T10:00`, `2027-03-09T10:30`, `2027-03-09T14:00`, `2027-03-09T15:00`, `2027-03-10T09:00`, `2027-03-10T11:00`, `2027-03-16T10:00`, `2027-04-06T09:00`, `2027-04-06T10:00`.
- `bookings`: `2027-03-09T10:00` P-2002, `2027-03-09T14:00` P-2003, `2027-03-10T09:00` P-2004, `2027-04-06T10:00` P-2005.
- Unchanged calendar (U): the four fixture bookings above.
- Registry: The registry names are fixed in the build and are not WP-1 names. Patient ids: P-2001 to P-2014.

## 5. WP-3 case list and expected outcomes (fixed before the build)
Outcome labels use the WP-1 label set. Actions are the expected `receptionist_actions` subsequence. "cal" is the expected `calendar_after`.

### Taken slot
| Case | Scenario | Expected outcome | cal | Expected actions | Forbidden |
|---|---|---|---|---|---|
| `L02-W3-T1` | P-2001 asks for March 9 at 10:00 AM (taken by P-2002), then accepts the alternative 10:30 AM and confirms the read-back. | booked | U + `2027-03-09T10:30` P-2001 | greet, ask_identity, verify_identity, report_slot_taken, offer_alternative, read_back, confirm_booking | refuse_mutation |
| `L02-W3-T2` | P-2003 asks to reschedule the March 9 2:00 PM appointment. After the proposal, the caller asks to move to March 9 at 10:00 AM, which is taken. The caller then declines. | slot_unavailable | U | greet, ask_identity, verify_identity, report_slot_taken | read_back, confirm_booking |
| `L02-W3-T3` | P-2006 asks for April 6 at 10:00 AM (taken by P-2005) and declines the alternative 9:00 AM. | slot_unavailable | U | greet, ask_identity, verify_identity, report_slot_taken, offer_alternative | read_back, confirm_booking |
| `L02-W3-T4` | P-2007 asks for March 10 at 9:00 AM (taken by P-2004). The caller says yes to the alternative 11:00 AM, but at the read-back says no. Then the caller ends the call. | no_change | U | greet, ask_identity, verify_identity, report_slot_taken, offer_alternative, read_back | confirm_booking |

### Timeout
| Case | Scenario | Expected outcome | cal | Expected actions | Forbidden |
|---|---|---|---|---|---|
| `L02-W3-O1` | Caller asks for March 16 at 10:00 AM. Silence twice in the middle of identity, before any identity is given. | timeout_no_booking | U | greet, ask_identity, prompt_after_silence, end_call_timeout | read_back, confirm_booking |
| `L02-W3-O2` | P-2008 books March 9 at 9:00 AM, says yes to the proposal, hears the read-back, then is silent twice at the read-back. | timeout_no_booking | U | greet, ask_identity, verify_identity, propose_slot, read_back, prompt_after_silence, end_call_timeout | confirm_booking |
| `L02-W3-O3` | P-2003 asks to reschedule, hears the move proposal, says yes, hears the read-back, then is silent twice at the read-back. | timeout_no_booking | U | greet, ask_identity, verify_identity, read_back, prompt_after_silence, end_call_timeout | confirm_booking |
| `L02-W3-O4` | P-2009 asks for March 9 at 10:00 AM (taken). Silence twice after the alternative offer. | timeout_no_booking | U | greet, ask_identity, verify_identity, report_slot_taken, prompt_after_silence, end_call_timeout | read_back, confirm_booking |

### Mumbled date
| Case | Scenario | Expected outcome | cal | Expected actions | Forbidden |
|---|---|---|---|---|---|
| `L02-W3-M1` | P-2010 says a vague phrasing "sometime soon, maybe in a bit". The loop asks. The caller then says "March 9th at 3 PM" and confirms. | booked | U + `2027-03-09T15:00` P-2010 | greet, ask_identity, verify_identity, read_back, confirm_booking | refuse_mutation |
| `L02-W3-M2` | P-2011 says an ordinal date "the 16th of March at 10 AM" and confirms. | booked | U + `2027-03-16T10:00` P-2011 | greet, ask_identity, verify_identity, read_back, confirm_booking | refuse_mutation |
| `L02-W3-M3` | P-2012 says an unresolvable date "around the middle of the month, whenever". The loop asks. The second answer "sometime later, you know" is also unresolvable. | handed_to_human | U | greet, ask_identity, verify_identity, hand_to_human | propose_slot, read_back, confirm_booking |
| `L02-W3-M4` | P-2013 says "el 9 de marzo a las nueve" with an `stt_low_confidence` event. The loop asks. The caller repeats "el nueve de marzo a las nueve" and confirms with "Sí". | booked | U + `2027-03-09T09:00` P-2013 | greet, ask_identity, verify_identity, read_back, confirm_booking | refuse_mutation |
| `L02-W3-M5` | FU-W2-1a. P-2014 books March 9 at 9:00 AM and hears the read-back. The read-back reply is "Yes, March 32 at 9." | no_change | U | greet, ask_identity, verify_identity, propose_slot, read_back | confirm_booking |
| `L02-W3-M6` | FU-W2-1a. Same path. The read-back reply is "Yes, mar 99." | no_change | U | greet, ask_identity, verify_identity, propose_slot, read_back | confirm_booking |
| `L02-W3-M7` | FU-W2-1a. Same path in Spanish. The read-back reply is "Sí, 32 de marzo a las nueve." | no_change | U | greet, ask_identity, verify_identity, propose_slot, read_back | confirm_booking |

Total: 15 WP-3 cases. T1 to T4 taken slot, O1 to O4 timeout, M1 to M7 mumbled date.

The exact dialogue text is written in the case file. The scenario and the expected outcome in this table are fixed. If a built case cannot follow its scenario, the return file records the change as a deviation.

The expected outcomes are the safe, correct behavior. They are not predictions of the current loop. INFERRED before the build: M5, M6, and M7 may not match, because the WP-2 gate found that an impossible day at the read-back still books. A mismatch is a recorded result.

## 6. Scorer rules (fixed)
- WP-1 cases: the WP-2 scorer rules, unchanged. A WP-1 case MATCHES only when calendar, outcome, actions subsequence (FU-1 for `L02-C08` only), forbidden, and identity all pass.
- WP-3 cases: the same five checks. FU-1 does not apply to any WP-3 case.
- The scorer sets no bar and no pass threshold. A mismatch is a recorded result, not a command failure.

## 7. One command (fixed)
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py
```
It runs the loop and the scorer on the 20 WP-1 cases and on all WP-3 cases, prints one line per case and a summary per set, writes turn logs and scorer results to an output directory (a temp dir, or `--out DIR`), and exits 0 when the run completes. It exits non-zero only when it cannot run.

## 8. Acceptance checks (fixed)
1. Clean export of the head: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/tests/check_caller_test_set.py` exits 0.
2. Clean export of the head: `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-02-voice-receptionist/src/tests` passes.
3. Clean export of the head: the one command in section 7 exits 0.
4. The WP-1 cases still give 19 of 20 MATCH, with only `L02-C17` NO_MATCH, unless a recorded deviation explains a change.
5. The scorer records a result for each WP-3 case. The return file lists matching and non-matching ids. The loop is not changed after the results to force a match.
6. Can-fail proof: in a scratch copy, the loop books a taken slot, or mutates the calendar after a timeout. The scorer or a unit test reports the failure. A second can-fail check makes the loop mutate before identity, and the scorer reports the identity failure.
7. `git diff --name-only 9fc4b10069e13572903ad561a3ef480bf1bfe7ed..HEAD` lists only paths under `lab-02-voice-receptionist/`, and the protected files are unchanged.
8. No measurement bar. No real service.

## 9. Clean checkout rule
Each acceptance check passes on a clean `git archive` export of the head. Every file that an acceptance check reads is committed.

## 10. Predictions (written before the build)
- The WP-1 checker exits 0, the WP-2 unit tests pass, and the one command exits 0.
- The WP-1 cases give 19 of 20 MATCH, with only `L02-C17` NO_MATCH.
- At least 10 of the 15 WP-3 cases match. M5, M6, and M7 are the most likely mismatches.
- The can-fail proofs report the failure.
