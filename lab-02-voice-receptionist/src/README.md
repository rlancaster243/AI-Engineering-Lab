# Lab 02 WP-2: turn loop with fake STT, TTS, and calendar

Text only. No audio, no network, no real STT, TTS, or calendar. stdlib Python only.
Rules come from `../docs/engineering/lab02-wp2-preregistration.md`. No measurement bar is set here.

## Run the loop and the scorer on all 20 cases

```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp2.py [--out DIR]
```

Prints one line per case (`MATCH` or `NO_MATCH`, the loop outcome, and the failed checks) and a summary.
Writes `turn-logs/<case_id>.json` (one per case) and `scorer-results.json` to the output directory.
Default output: a new temp directory outside the repo. Exit 0 when the run completes, whatever the per-case results.
Exit 2 only when it cannot run (unreadable or invalid input). The run is deterministic.

## Run the unit tests

```
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-02-voice-receptionist/src/tests -v
```

## Can-fail proof: mutate before identity

```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp2.py --unsafe-mutate-before-identity --out /tmp/lab02-wp2-unsafe
```

`--unsafe-mutate-before-identity` turns the tool-layer guards off and makes the loop send a booking as soon as the
first request has a date and a time, before it asks for identity. It is off by default and it refuses to run without an
explicit `--out`. Use a scratch directory. The scorer then fails the `identity` check on every case where a change
lands before verification. The same proof runs as a unit test
(`test_can_fail_proof_mutation_before_identity_is_reported`).

## WP-3: failure cases (taken slot, timeout, mumbled date)

Rules come from `../docs/engineering/lab02-wp3-preregistration.md`. No measurement bar is set. Text only, no real service.

```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py [--out DIR]
```

Runs the loop and the scorer on the 20 WP-1 cases (`patients.json`) and on the 15 WP-3 cases in `../tests/wp3-failure-cases.json`
(`patients-wp3.json`, named in the case file's `registry` field). It prints one line per case and a summary per set, and
writes `turn-logs/wp1/`, `turn-logs/wp3/` and `scorer-results.json` to `--out` (default: a new temp dir outside the repo).
Exit 0 when the run completes, whatever the per-case results. Exit 2 only when it cannot run.
Input overrides: `--wp1-test-set`, `--wp1-patients`, `--wp3-cases`, `--wp3-patients`.
`run_lab02_wp2.py` still runs the 20 WP-1 cases alone.

Loop changes for WP-3 made before the first scored WP-3 run:
- `nlu.parse_date` accepts all twelve months in English and Spanish (full names and short forms such as `mar`, `sept`),
  and `March 9`, `March 9th`, `9th of March`, `9th March`, `9 de marzo`, `nueve de marzo`. January parses as before. Bare English "may" is a
  month only when a day follows it and the day has an ordinal suffix, a time follows, or the reply ends (optionally with
  "please", "thanks" or "por favor"). "i may 2 come" is not a date. An impossible day (`March 32`) is not a date.
- More vague phrasings: `sometime`, `soon`, `in a bit`, `middle of the month`, `pronto`, `mitad de mes`.
- When an alternative slot reaches the read-back, `slot_unavailable_reported` is cleared. A call that ends after the caller
  refused that read-back is `no_change`. A call that ends on the unavailable slot stays `slot_unavailable`. WP-1 results do not change.
- Identity check, read-back check and adapter-error observations are unchanged. They live in `tools.py` and `loop.py`.

Changes made after the first scored WP-3 run:
- `nlu.strip_slot_text` read-back fix (FU-W2-1a, below): it uses the same date finder as `parse_date`, so the read-back check strips what the
  parser reads. It came from a review round 1 BLOCKER and is recorded as a deviation
  in the return file.
- `nlu._may_is_month` accepts a comma before a following time and a trailing courtesy word (review round 2, minor).

FU-W2-1a (fixed in the WP-3 fix pass): at the read-back, `nlu.strip_slot_text` removes a date phrase only when it names
exactly the pending slot's month and day. An impossible day ("Yes, March 32 at 9.", "Yes, mar 99.", "Sí, 32 de marzo a las
nueve.", "Yes, January 32 at 9.") or a different date stays in the reply, so the read-back yes fails and the loop re-asks.
Cases `L02-W3-M5` to `M7` no longer book. Valid repeats of the slot date (ordinals, "9th of March", "9 de marzo") still confirm.

FU-W2-3 design choice: the loop keeps `ask_repeat` for a first unusable date and `ask_clarify_date` for a missing date.
FU-1 stays for `L02-C08` only. `L02-C17` stays NO_MATCH on `actions`.

Scorer: `scorer.score_case` is unchanged for WP-1 rules and applies the same five checks to WP-3 cases. `scorer.score_set`
returns per-case results and the match and no-match id lists. Each result also carries `invariant_flags_not_gating`
(`taken_slot_booked`, `change_after_timeout`). They explain a failure and never decide MATCH.

## Can-fail proofs (scratch copies only, never on by default)

Each flag refuses to run without an explicit `--out`. Use a scratch directory. The flags apply to both sets.

| Flag | What it does | Where it shows |
|---|---|---|
| `--unsafe-mutate-before-identity` | WP-2 proof. Guards off, the loop mutates before identity. | `identity` fails (`L02-W3-M2`, and WP-1 cases) |
| `--unsafe-book-taken-slot` | The loop treats a taken slot as free and the fake calendar allows a double booking. | `calendar` fails and `taken_slot_booked` is flagged. Needs a caller who says yes to a taken slot: use `--wp3-cases src/tests/fixtures/canfail-taken-slot.json` (case `CF-TAKEN`) |
| `--unsafe-mutate-after-timeout` | The read-back guard is off and the loop applies its pending change after the call timed out. | `calendar` fails and `change_after_timeout` is flagged (`L02-W3-O2`, `O3`) |

```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py --unsafe-book-taken-slot --wp3-cases lab-02-voice-receptionist/src/tests/fixtures/canfail-taken-slot.json --out /tmp/lab02-wp3-cf-taken
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py --unsafe-mutate-after-timeout --out /tmp/lab02-wp3-cf-timeout
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py --unsafe-mutate-before-identity --out /tmp/lab02-wp3-cf-identity
```

The same proofs run as unit tests in `tests/test_wp3.py` (`CanFailTests`, `RunnerTests`).

### WP-3 files

| File | Role |
|---|---|
| `run_lab02_wp3.py` | The WP-3 one command: WP-1 set plus WP-3 set. |
| `patients-wp3.json` | Fictional registry P-2001 to P-2014. No name from the WP-1 test set. |
| `../tests/wp3-failure-cases.json` | The 15 WP-3 cases (T1-T4 taken slot, O1-O4 timeout, M1-M7 mumbled date), March and April 2027. |
| `tests/test_wp3.py` | Unit tests for the cases, the date parser, the invariants, the scorer, the can-fail proofs, and the command. |
| `tests/fixtures/canfail-taken-slot.json` | One scratch case for the taken-slot can-fail proof. Not a WP-3 case. |

## Files

| File | Role |
|---|---|
| `run_lab02_wp2.py` | The one command. Loads the test set and registry, runs each case, scores, writes logs. |
| `harness.py` | Runs one case. Hands the loop only caller and event turns, `call_date`, and the calendar fixture. |
| `loop.py` | The turn loop and the rule-based English/Spanish receptionist policy. |
| `nlu.py` | Regex and word lists for intent, date, time, yes/no, identity, language. |
| `tools.py` | Calendar tool layer. Rejects a mutation before identity, and without a confirmed read-back. |
| `adapters.py` | `FakeSTT`, `FakeTTS`, `FakeCalendar`, and the `Obs` observation type. |
| `turnlog.py` | Turn log recorder: `turn`, `adapter_call`, `calendar_change` records with a sequence number. |
| `scorer.py` | Compares a turn log with `expected_outcome`. Includes FU-1 for `L02-C08`. |
| `patients.json` | Fictional patient registry (id and last name), built from the caller identity turns. |
| `tests/` | stdlib `unittest` tests for the adapters, tool layer, loop, scorer, and runner. |

## Design rules in the code

- The loop never reads `expected_outcome` and never branches on `case_id`. A unit test greps the loop modules for both.
- The loop does not copy receptionist turns from the script. `FakeSTT.from_dialogue` drops them, and it drops the script's
  `lang` labels and event descriptions. The loop writes its own replies.
- The identity check and the read-back check live in `tools.ToolLayer.mutate`. A rejection is an observation and the
  calendar does not change.
- `mutation_performed` is true only when a calendar read after the change shows the change.
- Adapter errors (STT, TTS, calendar) come back as observations. The loop logs them and continues, retries once for TTS,
  or hands the call to a human without a mutation. It does not raise.
- Scoring: a case MATCHES only when calendar, outcome, action subsequence, forbidden actions, and identity ordering all
  pass. The scorer also lists `identity_verified`, `mutation_attempted`, `mutation_performed`, and `read_back_confirmed`
  differences as non-gating info.

## Honest limits

- The rule-based policy was written with the 20 scripted cases visible. A match here shows the policy handles these
  scripts. It does not show the policy generalises to other callers. WP-3 and later packets test that.
- The loop tags a single proposed slot `propose_slot` and a list `offer_slots`. An availability question is always listed
  as `offer_slots`. After an interruption the loop re-offers the filtered list.
- A first unusable date gets `ask_repeat`. A date that is missing gets `ask_clarify_date`. A second unusable date hands the
  call to a human.
