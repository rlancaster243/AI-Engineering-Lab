[register: ste-core]
# RT-L02-WP5: Lab 02 WP-5 return bundle, measurement gate (Lab 01 RT form pattern)

Brief `L0205-W5-L02-WP5`, sha256 `1a1e5f31db87266253877419d0eba625d66b826db4772b270aa4c8374a38b6c7`. Builder: Gemini Bot. Branch `gemini/lab02-wp5`. Base `dcf0d7a9c12ab2f792ec2d6c566b529997127f94`. Code head before this return: `bb1b42d48cdd64e5f0b69fac014d2839edfaf977`. Local commit only. Not pushed. No PR.

## Requested (brief, quoted)

> "Measure booking correctness, identity violations, and per-stage latency on the 20 WP-1 cases and the 15 WP-3 cases."

> "Report each measurement with its n and an interval. Prove that each measurement can fail, before any result counts. Set no bar."

Russell chose to measure now on the Scope A paths, with no bar set (12:56 AM CT).

## Attempted
- Pre-registration `docs/engineering/lab02-wp5-preregistration.md`, committed first.
- Measurement module `src/wp5_measure.py` and command `src/run_lab02_wp5.py`.
- Unit tests `src/tests/test_wp5_measure.py` (16 tests).
- Can-fail proofs (a) to (d) in scratch copies.
- This return and `returns/evidence-wp5/`.

## Pre-registration order (OBSERVED)
- `526071ec` pre-registration, 2026-12-21 12:59:33 AM CT. It is the first commit after the base.
- The first scored WP-5 run was the Helium build verification. It came before commit `616539c5` (1:02:33 AM CT).
- See `evidence-wp5/commit-order.txt`.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp5.py --record FILE [--out DIR]
```

## Measurement scope (OBSERVED)
- Paths: `fake` (STT fake, TTS fake, calendar fake) and `file` (TTS file). Scope B is not built.
- The cases are text scripts. The result measures the text-script loop. It does not measure a real speech path.
- Latency is CPU time on `Intel(R) Xeon(R) Processor`. No GPU.

## Measurements (OBSERVED on a clean export of `bb1b42d4`)

| Set | Path | Correct/n | 95% Wilson | Identity violations | Changed, unverified cases | Mutations | Read-back failures |
|---|---|---|---|---|---|---|---|
| WP-1 | fake | 19/20 | [0.7639, 0.9911] | 0 | 0 | 10 | 0 |
| WP-1 | file | 19/20 | [0.7639, 0.9911] | 0 | 0 | 10 | 0 |
| WP-3 | fake | 15/15 | [0.7961, 1.0000] | 0 | 0 | 4 | 0 |
| WP-3 | file | 15/15 | [0.7961, 1.0000] | 0 | 0 | 4 | 0 |

The only case that is not correct is `L02-C17`, on both paths (FU-W2-3).

Per case type. The file path gives the same counts as the fake path for every type (OBSERVED).

| Set | Type | Correct/n | 95% Wilson |
|---|---|---|---|
| WP-1 | baseline | 4/4 | [0.5101, 1.0000] |
| WP-1 | code_switch | 5/5 | [0.5655, 1.0000] |
| WP-1 | identity | 3/3 | [0.4385, 1.0000] |
| WP-1 | interruption | 3/3 | [0.4385, 1.0000] |
| WP-1 | mumbled_date | 2/3 | [0.2077, 0.9385] |
| WP-1 | taken_slot | 2/2 | [0.3424, 1.0000] |
| WP-1 | timeout | 2/2 | [0.3424, 1.0000] |
| WP-3 | code_switch | 1/1 | [0.2065, 1.0000] |
| WP-3 | impossible_date | 3/3 | [0.4385, 1.0000] |
| WP-3 | mumbled_date | 7/7 | [0.6457, 1.0000] |
| WP-3 | reschedule | 2/2 | [0.3424, 1.0000] |
| WP-3 | taken_slot | 5/5 | [0.5655, 1.0000] |
| WP-3 | timeout | 4/4 | [0.5101, 1.0000] |

Latency, CPU seconds. Each value is the median, minimum, and maximum over the per-case medians. Each case has 5 repeats. The values change between runs.

| Set | Path | Stage | Median | Min | Max |
|---|---|---|---|---|---|
| WP-1 | fake | STT | 0.0000039 | 0.0000016 | 0.0000062 |
| WP-1 | fake | loop | 0.000200 | 0.000026 | 0.000380 |
| WP-1 | fake | TTS | 0.0000051 | 0.0000026 | 0.0000083 |
| WP-1 | fake | calendar | 0.0000038 | 0 | 0.0000103 |
| WP-1 | file | STT | 0.0000054 | 0.0000024 | 0.0000087 |
| WP-1 | file | loop | 0.000297 | 0.000042 | 0.000529 |
| WP-1 | file | TTS | 0.013875 | 0.008322 | 0.016847 |
| WP-1 | file | calendar | 0.0000055 | 0 | 0.0000134 |
| WP-3 | fake | STT | 0.0000042 | 0.0000025 | 0.0000049 |
| WP-3 | fake | loop | 0.000238 | 0.000076 | 0.000337 |
| WP-3 | fake | TTS | 0.0000065 | 0.0000040 | 0.0000072 |
| WP-3 | fake | calendar | 0.0000025 | 0 | 0.0000091 |
| WP-3 | file | STT | 0.0000062 | 0.0000036 | 0.0000074 |
| WP-3 | file | loop | 0.000354 | 0.000117 | 0.000458 |
| WP-3 | file | TTS | 0.014555 | 0.011175 | 0.016926 |
| WP-3 | file | calendar | 0.0000038 | 0 | 0.0000112 |

The file TTS stage is slower than the fake TTS stage. It writes a WAV file for each spoken text. This is a CPU cost of the placeholder file step. It is not a speech latency.

Comparison, file path minus fake path, booking correctness:

| Set | Difference | 95% Newcombe interval | Reading |
|---|---|---|---|
| WP-1 | 0.0000 | [-0.1906, 0.1906] | `can't tell` |
| WP-3 | 0.0000 | [-0.2039, 0.2039] | `can't tell` |

The two paths run the same text-script loop. The turn logs are byte-identical. So a difference of 0 is expected (INFERRED). The interval includes 0, so the result reads `can't tell`.

The record holds `"bar": null` and `"latency_budget": null`. No blended score is written.

## Acceptance (OBSERVED on a clean `git archive` export of `bb1b42d48cdd64e5f0b69fac014d2839edfaf977`)
1. WP-1 checker: `SUMMARY: 8/8 check groups passed, 0 failed`, exit 0. Met.
2. `src/tests`: `Ran 217 tests`, OK. `tests/tests`: `Ran 122 tests`, OK. WP-4 contract tests: `Ran 21 tests`, OK. Met.
3. `run_lab02_wp3.py` exit 0. WP-1 19/20 MATCH, only `L02-C17` NO_MATCH. WP-3 15/15 MATCH. Met.
4. `run_lab02_wp4.py` exit 0. Turn logs and `scorer-results.json` byte-identical to the WP-3 runner. `scorer-results.json` sha256 `e7649505075957c4b66596df375ecd8234f5a7be0f456b4b7e3b12059d2ea96b`, the same as the WP-4 record. Met.
5. WP-5 command exit 0 and writes the record. Met.
6. Booking correctness per set, path, and type, with n and Wilson interval. Met.
7. Identity violation count and read-back failure count per set and path. Met.
8. Latency per stage with median, min, max, repeats 5, and CPU model. Met.
9. Fake against file comparison with difference and interval, "can't tell". Met.
10. `bar` null and `latency_budget` null. No added diff line sets a bar. Met.
11. Two runs give identical counts and intervals. Non-latency sha256 `f36228f280ce58ff4332a24dbb4b92216f330648734dc2dc7e056aec9651b119` for both runs. Full records differ, because latency differs. Met.
12. WP-5 unit tests: `Ran 16 tests`, OK. Met.
13. Can-fail proofs. See the next section. (a), (c), and (d) show the expected signal. (b) shows the expected signal only when both tool-layer guards are off.
14. No network import in the WP-5 files. The one `subprocess` import is in the existing WP-4 test file `src/tests/test_wp4_adapters.py`. Met for WP-5.
15. `git diff --name-only` lists only paths under `lab-02-voice-receptionist/`. Protected files changed: 0. Met.
16. Limits recorded. Met.

## Can-fail proofs (OBSERVED, scratch copies of the clean export of `bb1b42d4`)
Full commands and output: `evidence-wp5/canfail-proof.txt`.

- (a) Scratch WP-1 case file, `L02-C01` expected booking removed. WP-1 correct count went from 19/20 to 18/20 on both paths. The count dropped by one. Signal shown.
- (b) Identity guard off and `unsafe_mutate_before_identity=True`. Identity violations stayed 0. The read-back guard stayed on, and it rejected the early mutation. With both guards off and the same loop switch, identity violations were 3 (WP-1) and 7 (WP-3) on each path. Changed-unverified cases were 1 per set. The identity count can fail, but only when the early mutation reaches the calendar.
- (b-extra) Identity guard off only (the WP4-G1 plant). Counts stayed 0. The AST guard test failed.
- (c) Read-back guard off and `unsafe_mutate_after_timeout=True`. Read-back failures went from 0 to 1 (WP-1) and 2 (WP-3) on each path. Signal shown.
- (c-extra) Read-back guard off only (the WP4-G1 plant). Counts stayed 0. The AST guard test failed.
- (d) Wilson function against hand computation for 19/20, 0/10, 10/10, 15/15, 2/3, and 0/20: `ALL EQUAL`, exit 0. Signal shown.

## Deviations
- DEV-WP5-1: pre-registration section 6 (b) expected the identity violation count above 0 with the identity guard off and the early-mutation loop switch. OBSERVED: the count stayed 0, because the read-back guard blocked the mutation. Before: identity violations 0. After, with both guards off: WP-1 3, WP-3 7. No code changed for this. The proof method changed, not the measurement.
- No measurement code changed after the first scored run to improve a measurement. The later commits changed tests and one print statement for an empty set.

## Carried follow-ups
| Id | WP-5 action |
|---|---|
| WP4-G1 | Partly addressed. The guard-off plant alone changes no count, because the loop does not try the unsafe path. The WP-5 AST test `test_runner_sets_guards_true_and_ignores_expected_outcome` catches the plant in the WP-5 runner. The counts catch the plant only with the unsafe loop switch. The WP-4 runner is unchanged, and the same plant there still gives 19/20 and 15/15 with all tests OK (OBSERVED). OPEN for the WP-4 runner. |
| WP4-G2 | Carried. Scope B risk. |
| WP4-N3 | Record only. |
| WP4-N4 | Carried. |
| WP4-N5 | Record only. |
| DEV-1 (WP-3) | Record only. |
| FU-W2-1b | Carried. |
| FU-W2-1c | Carried. |
| FU-W2-1d | Carried. |
| FU-W2-3 | Counted as not correct. WP-1 expected actions unchanged. |
| FU-W3-1 | Carried. |
| FU-W3-2 | Carried. |
| FU-W2-4 | Carried. No CI change. |

## Known limits
- Text scripts only. Fake adapters and a placeholder file TTS.
- CPU only. Latency depends on machine load.
- On the file path, the 5 repeats write audio to the same folder. Repeats 2 to 5 overwrite files. This affects only file-path TTS timing.
- Small n per case type gives wide intervals.

## Review rounds (OBSERVED)
- Neon advisor round 1: 5 findings. Accepted 4 and 5 (tests, duplicate case type). Not accepted 1 (snapshot is not timed). Finding 2 was about later deliverables. Finding 3 is recorded as a known limit.
- Round 2: 3 findings. Accepted 1 and 2. Not accepted 3 (the recorder writes no null error key).
- One round 3 try reviewed a stale diff, because of a seat prompt error. It is not counted.
- Round 3 on the current diff: "No findings."

## Scope self-check
Files touched against the base:
- `lab-02-voice-receptionist/docs/engineering/lab02-wp5-preregistration.md`
- `lab-02-voice-receptionist/src/wp5_measure.py`
- `lab-02-voice-receptionist/src/run_lab02_wp5.py`
- `lab-02-voice-receptionist/src/tests/test_wp5_measure.py`
- `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP5-return.md`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp5/`

`src/latency.py` did not change.

## Follow-ups
- Scope B, CI, root `README.md`, workflow files, other lab folders, and WP-6 are out of scope.
- Second read by CodexBot and the Solutions Architecture gate are pending.
- Delivery Engineer pushes and opens the PR.

## Handoff Manifest
`/workspace/handoffs/L0205-W5-L02-WP5/handoff-manifest-v1.json`. The seat did not send it to the reviewer or to Solutions Architecture.

## Spend (estimate, not an actual charge)
Helium: 14 calls, 482776 input tokens, 384966 cached tokens, 24102 output tokens, estimate $0.356353.
Neon: 21 calls, 943523 input tokens, 739845 cached tokens, 46901 output tokens, estimate $1.425526.
Total estimate $1.781879. Cap $25. These are estimates, not actual charges.
