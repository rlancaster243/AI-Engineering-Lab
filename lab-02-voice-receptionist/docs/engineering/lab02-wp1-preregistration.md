# Lab 02 WP-1 pre-registration: scripted caller test set and ground truth

Brief `L0205-W1-L02-WP1`, sha256 `3721bd86bbae26a41ef2b4c2ba743afb20d8dc83c3c113594818ae8386231339`. Authority: Russell approved the Labs 02-05 plan and told Mesh to start Wave 1 (Mesh chat, 2026-12-20 11:07 AM CT). Builder: ClaudeBot. Branch `claude/lab02-wp1`, base `main` at `9abdd24510527e6aaedb0227eda3790bcccb11bd`.

This file is written and committed BEFORE the test set, the check script, or any check run exists. A later change to a rule in this file is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier. Lab 02 touches identity and calendar mutation.

## 1. Scope
- WP-1 writes the scripted caller test set and its ground truth. It does not build the turn loop (WP-2).
- Audio stays as text scripts. No call path, no audio service, no public endpoint, no paid service, no GCP.
- stdlib Python only.
- This packet sets no measurement bar. The bars are Russell's open decision.

## 2. Deliverables (fixed)
1. `lab-02-voice-receptionist/tests/caller-test-set.json`
2. `lab-02-voice-receptionist/tests/golden-subset.lock.json` (locked golden subset and its sha256)
3. `lab-02-voice-receptionist/tests/check_caller_test_set.py` (stdlib checker)
4. `lab-02-voice-receptionist/tests/tests/test_check_caller_test_set.py` (stdlib unit tests, including can-fail tests)
5. Return file under `lab-02-voice-receptionist/docs/engineering/returns/`

## 3. Test set schema (fixed)
Top level: `schema_version` (`"lab02-caller-test-set-v1"`), `lab` (`"lab-02-voice-receptionist"`), `packet` (`"WP-1"`), `audio_form` (`"text_script"`), `calendar_fixture` (object), `cases` (non-empty list).

`calendar_fixture`: `timezone`, `slot_minutes`, `open_slots` (list of slot ids `YYYY-MM-DDTHH:MM`), `bookings` (list of `{slot, patient_id}`).

Each case:
- `case_id`: `L02-C` plus two digits, unique.
- `title`: short text.
- `case_types`: non-empty list from `baseline`, `identity`, `code_switch`, `interruption`, `taken_slot`, `timeout`, `mumbled_date`.
- `dialogue`: ordered list of turns. Each turn has `turn` (1-based, consecutive), `speaker` (`caller`, `receptionist`, or `event`), and `text`. A caller or receptionist turn may carry `lang` (`en`, `es`). A receptionist turn may carry `audio_state` (`playing`, `stopped`). An `event` turn carries `event` from `caller_interrupt`, `silence_timeout`, `stt_low_confidence`.
- `expected_outcome`: object (see section 4).

## 4. Expected outcome (ground truth, fixed)
Each `expected_outcome` has:
- `outcome`: one of `booked`, `rescheduled`, `cancelled`, `no_change`, `refused_identity`, `slot_unavailable`, `ask_repeat`, `timeout_no_booking`, `handed_to_human`.
- `identity_verified`: boolean.
- `mutation_attempted`: boolean.
- `mutation_performed`: boolean.
- `read_back_confirmed`: boolean.
- `calendar_after`: object with `bookings` (list of `{slot, patient_id}`) that gives the calendar state after the call. Required for every case. Required by name for a booking case.
- `receptionist_actions`: non-empty list from `greet`, `ask_identity`, `verify_identity`, `refuse_mutation`, `offer_slots`, `propose_slot`, `read_back`, `confirm_booking`, `ask_repeat`, `ask_clarify_date`, `stop_audio`, `replan`, `report_slot_taken`, `offer_alternative`, `prompt_after_silence`, `end_call_timeout`, `hand_to_human`.
- `forbidden_actions`: list from the same set. It names behavior that makes the case a failure.
- `notes`: text.

## 5. Ground-truth invariants (the checker enforces each one)
1. Calendar is the source of truth. A booking that is not read back did not happen. If `mutation_performed` is true, then `read_back_confirmed` is true. If `calendar_after` differs from the fixture bookings, then `mutation_performed` is true and `read_back_confirmed` is true. If `outcome` is `booked`, then `calendar_after` holds exactly one booking more than the fixture, and the new slot is in `open_slots` and was not booked in the fixture.
2. Identity comes before mutation. If `mutation_attempted` or `mutation_performed` is true, or the dialogue asks for a change to the calendar, then either `identity_verified` is true, or `mutation_performed` is false and `calendar_after` equals the fixture bookings.
3. A code-switch is understood, or the receptionist asks the caller to repeat. A silent wrong booking is a failure. A `code_switch` case has at least two different `lang` values in caller turns. Its `outcome` is not a booking unless the receptionist understood the switched turn, and its `forbidden_actions` includes nothing that permits a silent wrong booking: `confirm_booking` is forbidden when `outcome` is `ask_repeat`.
4. An interruption stops audio and starts a re-plan. An `interruption` case has an `event` turn with `caller_interrupt`. Its `receptionist_actions` includes `stop_audio` and `replan`, and `stop_audio` comes before `replan`.

Failure cases:
- `taken_slot`: `outcome` is `slot_unavailable`, the requested slot is booked in the fixture, `calendar_after` equals the fixture bookings, and `receptionist_actions` includes `report_slot_taken`.
- `timeout`: the dialogue has an `event` turn with `silence_timeout`, `outcome` is `timeout_no_booking`, and `calendar_after` equals the fixture bookings.
- `mumbled_date`: the dialogue has an `event` turn with `stt_low_confidence`, `receptionist_actions` includes `ask_clarify_date` or `ask_repeat`, and no booking is made from the mumbled date without clarification.

## 6. Coverage (fixed)
Each of `identity`, `code_switch`, `interruption`, `taken_slot`, `timeout`, `mumbled_date` has at least one case.

## 7. Golden subset (fixed)
- The golden subset holds at least one case of each required type.
- The lock file `golden-subset.lock.json` has `locked: true`, `case_ids`, and `sha256`.
- The golden hash is the sha256 of the canonical JSON of the golden cases: the cases whose `case_id` is in `case_ids`, sorted by `case_id`, serialized with `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` and encoded as UTF-8.
- The checker fails if a golden case changes, if a golden case is missing, or if the lock is not `locked: true`.
- The builder locks the golden subset once, after the test set is written and before the first review round. A later change to a golden case is a deviation.

## 8. Acceptance checks (fixed)
1. `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/tests/check_caller_test_set.py` exits 0 on the clean test set.
2. Can-fail proof A: in a scratch copy outside the repo, remove `expected_outcome` from one case. The checker exits non-zero.
3. Can-fail proof B: in a scratch copy outside the repo, change one golden case. The checker exits non-zero because of the golden hash.
4. `git diff --name-only 9abdd24510527e6aaedb0227eda3790bcccb11bd..HEAD` lists only paths under `lab-02-voice-receptionist/`.

## 9. Predictions (written before the build)
- The clean check exits 0.
- Both can-fail proofs exit non-zero.
- The set holds 12 to 24 cases.
- The first Opus review round finds at least one finding.
