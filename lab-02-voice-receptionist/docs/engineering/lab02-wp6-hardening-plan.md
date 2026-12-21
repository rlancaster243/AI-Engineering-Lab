[register: ste-core]
# Lab 02 WP-6 hardening plan (pre-registration)

Brief `L0205-W6-L02-WP6`, sha256 `27067608170974f771e29a7e6928c198cc25e7bc504a4dd6e6d8df36ec4e3a90`. Amendment 1 `/workspace/labs-02-05/briefs/L0205-W6-L02-WP6-amendment-1.md`, sha256 `e0eef1f3693c14e9b8d78b15674c0b8c377a208e424b2a11ed1095aba063e984`. Authority: Russell chose the two picks (Mesh chat, 2026-12-21 7:15 AM CT). Builder: Gemini Bot. Branch `gemini/lab02-wp6`, base `main` at `c9e108bc20bfd83a5a5761248265b3b7c836916f`.

This file is committed as the first commit after the base, BEFORE any WP-6 code or test change. A later change to a definition in this file is a deviation. The return records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## 1. No bar
- This plan sets no bar, no floor, no threshold, and no latency budget.
- The results never say pass or fail against a bar. Solutions Architecture decides the gate.

## 2. The two picks
- L02-1 (WP4-G1): a new test file `src/tests/test_wp6_wp4_runner_guards.py`. It reads `src/run_lab02_wp4.py` with the `ast` module. It fails when the WP-4 runner builds `ToolLayer` with `enforce_identity` or `enforce_readback` not set to the constant `True`, as a keyword or as a positional argument. It also fails when the runner builds no `ToolLayer`, or builds it through `**kwargs` or another name. The method is the WP-5 AST method, made stricter for these cases. The WP-4 runner and the WP-5 test do not change.
- L02-2 (FU-W3-2): a guard in `ToolLayer`. `ToolLayer` gets `call_ended` (False at start) and `mark_call_ended()`. `ToolLayer.mutate` rejects a change with the reason `call_ended` when `call_ended` is True. The rejection is an observation. The calendar does not change. The guard runs before the identity guard and the read-back guard. It does not read `enforce_identity` or `enforce_readback`. `loop.py` tells the tool layer: `TurnLoop.end(reason)` calls `mark_call_ended()`, and the hangup branch calls it before it breaks. `TurnLoop.run()` also calls it when the loop returns, which covers the step limit. A mutation during a call that is not ended keeps its current behavior.

## 3. Ways that a call ends (to record in the return)
- `end(reason)` with reason `done`, `timeout`, `handoff`, `refused`, `declined`, `no_appointment`, or `unverified_change`.
- A hangup item from STT. The loop breaks without `end()`.
- The step limit `MAX_STEPS`. The loop returns without `end()`.
- The guard must cover each way.

## 4. Before values on the base (recorded 2026-12-21, about 7:35 AM CT, scratch copies)
- L02-1: with `enforce_identity=False` on line 50 of `run_lab02_wp4.py`, the WP-4 command gives WP-1 19/20 and WP-3 15/15, and `src/tests` (217 tests) and `tests/tests` (122 tests) are OK. The same holds with `enforce_readback=False`. Tests that fail for the WP-4 runner plant: 0.
- L02-2: on `run_lab02_wp3.py --unsafe-mutate-after-timeout --out DIR`, the calendar changes after the call ends in 3 cases: `L02-C16`, `L02-W3-O2`, and `L02-W3-O3`. On the normal run, the count is 0.
- Normal run on the base: WP-1 19/20 (only `L02-C17` NO_MATCH), WP-3 15/15.

## 5. Expected after values on the head
- L02-1: the new test passes on the head. With each plant, the new test fails. Tests that fail for the WP-4 runner plant: 1 or more.
- L02-2: on the timeout can-fail run, the tool layer rejects each change after the call ends with reason `call_ended`. The calendar does not change after the call ends. Count of calendar changes after the call ends: 0. On the normal run, the count stays 0.
- A mutation after the call ends is rejected when `enforce_readback=False`. A new unit test shows this.

## 6. Amendment 1: the two WP-3 tests
- `test_can_fail_mutation_after_timeout_is_reported`: the three assertions for O2 and O3 (NO_MATCH, `calendar` in `failed_checks`, `change_after_timeout` true) change to the new behavior: MATCH, `calendar` not in `failed_checks`, `change_after_timeout` empty, and the log records a `calendar_tool` `mutate` rejection with error `call_ended`.
- `test_unsafe_after_timeout_run_reports_failure_via_command`: the assertion that O2 and O3 are in `no_match_ids` changes to: neither id is in `no_match_ids`, both are in the MATCH ids, and each turn log records the `call_ended` rejection.
- No other assertion in `test_wp3.py` changes. No test is deleted, skipped, or loosened. Each changed assertion is recorded as a deviation with before and after.

## 7. Expected can-fail signals (scratch copies only)
- (a) Plant `enforce_identity=False`, then `enforce_readback=False`, on line 50 of `run_lab02_wp4.py`. Expected: the new L02-1 test fails each time.
- (b) Remove the L02-2 guard, or turn it off. Rerun `--unsafe-mutate-after-timeout`. Expected: the calendar changes after the call ends again in the 3 cases. The new WP-6 test fails.
- (c) Plant a mutation after a hangup. Expected: the guard rejects it with `call_ended`.

## 8. Existing behavior
- Each WP-1 to WP-5 count and output stays the same on the base and on the head, except the two amended WP-3 tests on the timeout can-fail path. This covers the match counts, the identity violation counts, the read-back failure counts, the WP-4 turn logs, and the WP-5 record with latency removed. The committed WP-5 record does not change.

## 9. Limits to record
Text scripts only. Fake adapters and a placeholder file TTS. CPU only.
