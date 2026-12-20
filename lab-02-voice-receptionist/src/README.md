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
