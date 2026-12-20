# Lab 02 WP-1: scripted caller test set

Text scripts only. No call path, no audio service, no endpoint. Rules come from
`../docs/engineering/lab02-wp1-preregistration.md`.

## Files

- `caller-test-set.json`: scripted caller cases (text), a fictional clinic calendar fixture, and the ground truth (`expected_outcome`, with `calendar_after`) for each case.
- `golden-subset.lock.json`: the locked golden subset (`locked`, `case_ids`, `sha256`).
- `check_caller_test_set.py`: stdlib checker for schema, coverage, the ground-truth invariants, the failure-case rules, and the golden lock.
- `tests/test_check_caller_test_set.py`: stdlib unit tests, including can-fail tests. They use temp directories and never change the committed files.

## Run the checker

```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/tests/check_caller_test_set.py
```

Optional: `--test-set PATH` and `--lock PATH`. Defaults are relative to the script, so any cwd works.
It prints one `PASS` or `FAIL` line per check group and a summary.
Exit 0: all pass. Exit 1: a check failed. Exit 2: unreadable or invalid JSON.

## Run the unit tests

```
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-02-voice-receptionist/tests/tests -v
```

## Golden hash rule

Take the cases whose `case_id` is in the lock's `case_ids`, sort them by `case_id`, and serialize with
`json.dumps(cases, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`. Encode as UTF-8 and take the sha256.
A change to a golden case, a missing golden case, or `locked` not true fails the checker.

## Schema notes

- `call_date` (top level, required): a real `YYYY-MM-DD` date. It is `2027-01-07`, a Thursday, so a relative date such as "next Tuesday" resolves to `2027-01-12`.
- `calendar_fixture.open_slots` lists every bookable slot of the clinic calendar, including slots that are already booked. Free slots are `open_slots` minus the booked slots.
- `mutation_attempted`: the caller asked for a calendar change (book, move, or cancel) during the call. A caller who asks about a specific slot to book has attempted a mutation, even when the slot is taken and nothing changes. `mutation_performed` is true only when the change was read back and confirmed, and then `mutation_attempted` must be true too.
- `confirmed_change` (required in every `expected_outcome`): `null` when `mutation_performed` is false. When it is true, it records what the receptionist read back and the caller confirmed, and its `kind` equals the `outcome`:
  - booked: `{"kind": "booked", "slot": "<slot>", "patient_id": "<id>"}`
  - rescheduled: `{"kind": "rescheduled", "from_slot": "<slot>", "slot": "<new slot>", "patient_id": "<id>"}`
  - cancelled: `{"kind": "cancelled", "slot": "<slot>", "patient_id": "<id>"}`

  The difference between `calendar_after` and the fixture bookings must equal exactly that change. A cancel removes exactly one booking. A reschedule removes one booking and adds one for the same patient, in a slot that is open and not booked in the fixture.
- Dialogue turn fields `lang` and `langs`. On a mixed turn, `lang` is the language the turn starts in, and `langs` (optional, list from `en`, `es`) lists every language in the turn. A turn's languages are its `lang` plus its `langs`. Every mixed turn, caller or receptionist, carries `langs`. A reviewer checks this by hand. The checker does not. A `code_switch` case needs two different languages across caller turns and at least one caller turn that contains Spanish.
- `audio_state` (optional, receptionist turns): `playing` means the turn's audio was being played when the next event happened. `stopped` on the first reply after a `caller_interrupt` means the earlier playback was cut. For every `caller_interrupt` event, the receptionist turn right before the event must be `playing`, and the first receptionist turn after it must be `stopped`.
- `receptionist_actions`: an ordered list of the actions the receptionist performs, in dialogue order. It is a required subsequence for scoring, not an exact transcript: a run may do more, but must do these in this order. Tagging: a turn that offers one slot is `propose_slot`; `offer_slots` is only for a list of two or more slots. `identity_verified: true` requires `verify_identity` in the list. `verify_identity` means the identity check was run, whatever its result (L02-C05 runs it and fails). `offer_alternative` names an alternative after a taken slot, for one slot or more. `ask_clarify_date` asks which date the caller means. `ask_repeat` asks the caller to say an unclear turn again.
- `mutation_attempted` must also be true when `outcome` is `slot_unavailable` or `refused_identity`, or when a `code_switch` case ends in `ask_repeat`. The caller asked to book, move or cancel in these cases. A question that only asks whether a slot is free is not a mutation request. For other cases, the meaning of `mutation_attempted` is a data convention that a reviewer checks by hand.
- `confirmed_change` is tied to the dialogue: its `patient_id` appears in at least one receptionist turn, and the day of the month of `confirmed_change.slot` appears in the last receptionist read-back turn (the last receptionist turn that contains "To confirm" or "Para confirmar"). The day may be a plain number (not part of a time) or its English or Spanish word, for example 12, twelve, doce. The same read-back turn must also contain the 12-hour `H:MM` time of `confirmed_change.slot` (for example `2:30` for 14:30). The time must carry the matching part of day right after it: `AM` or `de la mañana` before noon, `PM` or `de la tarde` after noon. No other form is accepted. For a reschedule, the read-back must have the form `from <old slot> to <new slot>` (or Spanish `(de|del|desde) <old slot> a|al|hasta <new slot>`, where the separator is the last `hasta`, else the last `al`, or else the last `a` that is followed by `las`, `la`, `el`, or a digit). The checker splits it at `to` (or the Spanish separator above). It checks the old day, old time and old part of day in the `from` part. It checks the new day, new time and new part of day in the `to` part.
- A `bookings` list with duplicate entries is rejected, in the fixture and in every `calendar_after`.
- Turn numbers must be integers (not floats or booleans). Slot ids must be real dates and times.
- `receptionist_actions` and `forbidden_actions` must not share an action. A `refused_identity` outcome needs `identity_verified` false and `refuse_mutation` in `receptionist_actions`.
- Any case whose dialogue has a `caller_interrupt` event must show `stop_audio` before `replan`, tagged `interruption` or not.
- The 12..24 case count is a pre-registered prediction. The checker prints a `NOTE` line and does not fail on it.
- `expected_outcome` may carry an optional `requested_slot` (slot id). A `taken_slot` case needs it, so the checker can confirm the requested slot is booked in the fixture.

## Measurement bar

No measurement bar is set here. The bars are Russell's open decision.
