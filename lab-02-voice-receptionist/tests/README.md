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

## Schema note

`expected_outcome` may carry an optional `requested_slot` (slot id). A `taken_slot` case needs it, so the checker can confirm the requested slot is booked in the fixture.

## Measurement bar

No measurement bar is set here. The bars are Russell's open decision.
