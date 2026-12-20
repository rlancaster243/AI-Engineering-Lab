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
- Dialogue turn field `langs` (optional, list from `en`, `es`): marks a mixed-language turn. A turn's languages are its `lang` plus its `langs`. A `code_switch` case needs two different languages across caller turns and at least one caller turn that contains Spanish.
- Turn numbers must be integers (not floats or booleans). Slot ids must be real dates and times.
- `receptionist_actions` and `forbidden_actions` must not share an action. A `refused_identity` outcome needs `identity_verified` false and `refuse_mutation` in `receptionist_actions`.
- Any case whose dialogue has a `caller_interrupt` event must show `stop_audio` before `replan`, tagged `interruption` or not.
- The 12..24 case count is a pre-registered prediction. The checker prints a `NOTE` line and does not fail on it.
- `expected_outcome` may carry an optional `requested_slot` (slot id). A `taken_slot` case needs it, so the checker can confirm the requested slot is booked in the fixture.

## Measurement bar

No measurement bar is set here. The bars are Russell's open decision.
