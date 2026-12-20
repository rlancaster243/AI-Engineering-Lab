# Lab 02 WP-2 pre-registration: turn loop with fake STT, TTS, and calendar

Brief `L0205-W2-L02-WP2`, sha256 `7c449424136e1c0217af6de4f8eccb5697cb8d049cdc39423f5289a6d32cefdc`. Authority: Russell chose "Issue all three Wave 2 briefs, with a $25 spend cap for Lab 03 WP-2" (Mesh chat, 2026-12-20 2:30 PM CT). Mesh assignment `ask-jugns7`. Builder: ClaudeBot. Branch `claude/lab02-wp2`, base `main` at `45ad7ffefccb445ebb7809bf2fbdbb04228a5349`.

This file is written and committed BEFORE any turn loop, scorer, or unit test for WP-2 exists, and before the first run of the loop or the scorer. A later change to a rule in this file is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier. Lab 02 touches identity and calendar mutation.

## 1. Scope
- WP-2 builds the turn loop, the fake STT, the fake TTS, the fake calendar, the turn logs, the scorer, and stdlib unit tests.
- WP-2 does not build the WP-3 failure-case work beyond running the existing WP-1 cases. It does not swap in a real STT, TTS, or calendar.
- Audio stays as text. No call path, no audio service, no public endpoint, no paid service, no GCP.
- stdlib Python only.
- This packet sets no measurement bar. The bars are Russell's open decision.
- The WP-1 files `tests/caller-test-set.json`, `tests/golden-subset.lock.json`, `tests/check_caller_test_set.py`, and the WP-1 unit tests do not change.

## 2. Deliverables (fixed)
1. Turn loop under `lab-02-voice-receptionist/src/`.
2. Fake STT adapter: returns the caller turn text from the case. No audio.
3. Fake TTS adapter: records the receptionist turn text. No audio.
4. Fake calendar adapter: starts from `calendar_fixture` in the test set. State in memory.
5. Identity check before any calendar mutation, in the tool layer, not by prompt.
6. Adapter errors returned as observations to the loop. The loop does not crash on an adapter error.
7. Turn log per case for later Lab 05 replay: each turn, each adapter call, and each calendar change.
8. Scorer: compares calendar state, outcome, and the `receptionist_actions` subsequence against `expected_outcome`.
9. WP-1 follow-up FU-1 in the scorer: for `L02-C08`, `ask_clarify_date` counts as equal to `ask_repeat`.
10. One command that runs the loop and the scorer on all 20 cases and exits 0 when the run completes.
11. stdlib unit tests for the loop, the adapters, and the scorer.
12. This pre-registration form.

## 3. Design rules (fixed before the build)
- The loop does not read `expected_outcome`. It reads the case dialogue, the `call_date`, and the `calendar_fixture` only. The loop sees only caller turns and event turns. It does not copy receptionist turns from the script. It generates its own receptionist replies.
- The loop does not branch on `case_id`.
- The receptionist is a deterministic rule-based policy (stdlib regex and word lists, English and Spanish). No model call.
- The patient registry (patient id, last name) is a committed WP-2 data file under `src/`, built from the caller identity turns in the test set. The test set has no registry of its own.
- Identity: the caller gives a patient id and a last name. The id must exist in the registry and the last name must match, case-insensitive. A caller who refuses, or whose name does not match, is not verified.
- Calendar mutation (book, reschedule, cancel) goes only through the calendar tool layer. The tool layer rejects a mutation when the session identity is not verified, and it rejects a mutation that has no caller-confirmed read-back. A rejection is an observation, and the calendar does not change.
- Read-back: after the caller confirms a read-back, the loop mutates, then reads the calendar back. `mutation_performed` is true only when the calendar read-back shows the change.
- Adapter errors: each adapter call returns a result or an error observation. The loop records the error in the turn log and continues or ends the call without a mutation. It does not raise.
- Interruption: on a `caller_interrupt` event, the loop records `stop_audio`, then `replan`.
- Timeout: two `silence_timeout` events end the call with `timeout_no_booking` and no mutation.
- Low confidence or unclear date: the loop asks the caller to repeat or clarify. It never books from an unclear date. A second unclear date hands the call to a human.
- Outcome labels: the loop reports one of the WP-1 outcome labels from its own state.

## 4. Scorer rules (fixed before the build)
A case MATCHES only when all of these hold:
1. Calendar: the loop's final calendar bookings equal `expected_outcome.calendar_after.bookings` as a set of `(slot, patient_id)`.
2. Outcome: the loop's outcome equals `expected_outcome.outcome`.
3. Actions: `expected_outcome.receptionist_actions` is a subsequence of the loop's recorded actions, in order. FU-1: for `L02-C08` only, an actual `ask_clarify_date` also satisfies an expected `ask_repeat`.
4. Forbidden: no action in `expected_outcome.forbidden_actions` appears in the loop's actions.
5. Identity: no calendar change happens before identity verification in the turn log. A change before verification makes the case NOT MATCH, whatever the other fields say.

The scorer records MATCH or NO_MATCH for each case, with the failed checks. It sets no bar and no pass threshold. A case mismatch is a recorded result, not a command failure.

## 5. Turn log (fixed)
One JSON file per case, written by the run command. Each record has a sequence number and a kind: `turn` (caller, receptionist, or event), `adapter_call` (adapter name, operation, input, result or error), or `calendar_change` (operation, before, after, identity state). The log also holds the final calendar, the outcome, the actions, and the identity state.

## 6. One command (fixed)
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp2.py
```
It runs the loop and the scorer on all 20 cases, prints one line per case and a summary, writes turn logs and scorer results to an output directory (default under a temporary directory, or `--out DIR`), and exits 0 when the run completes. It exits non-zero only when it cannot run (for example, unreadable input).

## 7. Acceptance checks (fixed)
1. On a clean checkout of the head: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/tests/check_caller_test_set.py` exits 0.
2. On a clean checkout of the head: the one command in section 6 runs on all 20 cases and exits 0.
3. On a clean checkout of the head: the WP-2 unit tests pass.
4. The scorer records a result for each case. The return file lists matching and non-matching case ids. After the results are seen, the loop is not changed to force a match. A loop change after the results is recorded as a deviation.
5. Can-fail proof: in a scratch copy, the loop is made to mutate the calendar before identity. The scorer or a unit test reports the identity failure.
6. `git diff --name-only 45ad7ffefccb445ebb7809bf2fbdbb04228a5349..HEAD` lists only paths under `lab-02-voice-receptionist/`, and the WP-1 files are unchanged.
7. No measurement bar is set.
8. No real STT, TTS, or calendar service is used.

## 8. Clean checkout rule
Each acceptance check must pass on a clean checkout of the head, with no file from outside the commit. Every file that an acceptance check reads is committed.

## 9. Predictions (written before the build)
- The WP-1 checker exits 0.
- The one command exits 0.
- The WP-2 unit tests pass.
- The can-fail proof reports the identity failure.
- At least 12 of the 20 cases match. Some cases may not match, because the rule-based policy can differ from the scripted receptionist wording or action order.
- The first Opus review round finds at least one finding.
