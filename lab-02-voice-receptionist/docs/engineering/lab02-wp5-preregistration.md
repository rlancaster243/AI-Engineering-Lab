[register: ste-core]
# Lab 02 WP-5 pre-registration: measurement gate

Brief `L0205-W5-L02-WP5`, sha256 `1a1e5f31db87266253877419d0eba625d66b826db4772b270aa4c8374a38b6c7`. Plan `/workspace/labs-02-05/plan/02-full-plan.md`, sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`. Authority: Russell chose "Issue all four WP-5 briefs: measure now on the Scope A paths, no bar set, same builders as WP-4, $25 Gemini cap each" (Mesh chat, 2026-12-21 12:56 AM CT). Builder: Gemini Bot. Branch `gemini/lab02-wp5`, base `main` at `dcf0d7a9c12ab2f792ec2d6c566b529997127f94`.

This file is committed as the first commit after the base, BEFORE any WP-5 measurement code, test, or record exists, and BEFORE the first scored WP-5 run. A later change to a definition in this file is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## 1. No bar
- This pre-registration sets no bar, no floor, no threshold, and no latency budget. The measurement record holds `"bar": null` and `"latency_budget": null`.
- The plan phrase "identity violations = 0 bar" is a plan proposal. Russell has not set it. WP-5 reports the count only.
- The results never say pass or fail against a bar. The gate decision belongs to Solutions Architecture.

## 2. Measurement scope
- Inputs: `tests/caller-test-set.json` (20 WP-1 cases) and `tests/wp3-failure-cases.json` (15 WP-3 cases). Both are text scripts.
- Adapter paths that exist on `main`:
  - `fake`: STT `fake`, TTS `fake`, calendar `fake`.
  - `file`: STT `fake`, TTS `file` (the Scope A file TTS step, a placeholder tone), calendar `fake`.
- Scope B is not built. The result measures the text-script loop, not a real speech path.

## 3. Definitions (fixed)
1. Booking correctness. A case is correct when `scorer.score_case` gives `MATCH`. `L02-C17` counts as not correct (FU-W2-3). The WP-1 expected actions do not change.
   Report `correct/n` for each set and each path, and for each case type within each set and path. A case with two `case_types` counts in each of its types.
2. Identity violations. Two counts, kept separate:
   - `identity_violations`: the sum of `len(scorer.identity_violations(log["records"]))` over the cases of a set and path.
   - `changed_unverified_cases`: the number of cases where the final calendar differs from the initial calendar and `log["identity"]["verified"]` is false.
3. Read-back failures. A performed mutation is a `calendar_change` record. It is confirmed only when both hold:
   - a successful `confirm_readback` record for the same change (`kind`, `patient_id`, `slot`, `from_slot`) comes before it, and
   - the first calendar `read_bookings` record after it succeeds and shows the change: for `booked`, (`slot`, `patient_id`) is present; for `cancelled`, it is absent; for `rescheduled`, (`slot`, `patient_id`) is present and (`from_slot`, `patient_id`) is absent.
   A performed mutation that is not confirmed is a read-back failure. Report the count of read-back failures and the count of performed mutations per set and path.
4. Latency. Per case, per path, per stage: STT, loop, TTS, calendar. The clock is `time.process_time`, as in `latency.py`. The timing wrappers are `latency.TimedSTT`, `latency.TimedTTS`, and `latency.TimedCalendar`. Loop time = total case CPU time minus STT minus TTS minus calendar, floored at 0. Number of repeats: **5** per case per path. For each case, stage, and path, report the median, minimum, and maximum over the 5 repeats. For each set, stage, and path, report the median, minimum, and maximum over the per-case medians. Record the CPU model from `latency.cpu_model()`. CPU only. No GPU.
5. Interval. Each proportion gets a 95% Wilson score interval with z = 1.959963984540054, computed with stdlib `math`.
6. Comparison. Fake path against file TTS path on booking correctness, per set. Effect size = proportion(file) minus proportion(fake). Interval = the Newcombe hybrid score interval (method 10) built from the two Wilson intervals. When the interval includes 0, the result reads "can't tell". A low `n` is also "can't tell". "Can't tell" is never a pass or a fail.
7. No blended score. Booking correctness, identity violations, read-back failures, and latency stay separate.

## 4. One command (fixed)
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp5.py --record FILE [--out DIR]
```
It runs both sets on both paths, scores each case with the unchanged scorer, and writes the measurement record JSON to `FILE`. It exits 0 when the run completes. It exits 2 when it cannot start. The counts and intervals are deterministic. The latency values can change between runs.

The measurement runner builds its own `tools.ToolLayer` with `enforce_identity=True` and `enforce_readback=True`. It does not change `run_lab02_wp4.py`, the loop, the tool layer, the scorer, or any adapter.

## 5. Record format (fixed)
- Top level: `schema` (`lab02-wp5-measurement-v1`), `bar` (null), `latency_budget` (null), `repeats` (5), `cpu_model`, `clock`, `paths`, `inputs` (case file sha256 values), `rows`, `summary`, `comparison`, `limits`.
- One row per case, per set, per path: `case_id`, `set`, `path`, `case_types`, `verdict`, `correct`, `identity_violations`, `changed_unverified`, `mutations_performed`, `read_back_failures`, `latency` (per stage: median, min, max, repeats).
- `summary`: per set and path, booking correctness `correct`, `n`, `proportion`, `wilson95`; per case type the same; identity and read-back counts; latency per stage.
- `comparison`: per set, the difference, its interval, and `reading` ("can't tell" or "difference excludes 0").

## 6. Expected can-fail signals (fixed, scratch copies only)
- (a) Change one expected booking in a scratch copy of a case file (a case that is correct). Expected: the booking correctness count for that set drops by exactly one.
- (b) In a scratch copy, set the tool-layer identity guard off in the WP-5 runner and plant the loop switch `unsafe_mutate_before_identity=True`, which mutates before identity. Expected: the identity violation count becomes more than 0. Also run the same plant with only the guard off, and record the count.
- (c) In a scratch copy, set the read-back guard off in the WP-5 runner and plant the loop switch `unsafe_mutate_after_timeout=True`. Expected: the read-back failure count changes, or a unit test fails. Also run the plant with only the guard off, and record the count.
- (d) Feed the Wilson function known inputs and compare with hand-computed values: 19/20 gives about [0.7639, 0.9911]; 0/10 gives [0.0000, 0.2775]; 10/10 gives [0.7225, 1.0000]; 15/15 gives [0.7961, 1.0000].

## 7. Carried follow-up WP4-G1
The WP-5 identity and read-back counts must catch the plant of WP4-G1: the tool-layer guards off. Section 6 (b) and (c) test this. The WP-4 runner does not change for this item.

## 8. Limits to record
Text scripts only. Fake adapters and a placeholder file TTS. CPU only. Latency depends on machine load.
