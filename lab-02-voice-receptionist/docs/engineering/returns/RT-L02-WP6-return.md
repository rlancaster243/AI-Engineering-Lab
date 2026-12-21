[register: ste-core]
# RT-L02-WP6: Lab 02 WP-6 return bundle, hardening pick-two (Lab 01 RT form pattern)

Brief `L0205-W6-L02-WP6`, sha256 `27067608170974f771e29a7e6928c198cc25e7bc504a4dd6e6d8df36ec4e3a90`. Amendment 1 `L0205-W6-L02-WP6-amendment-1.md`, sha256 `e0eef1f3693c14e9b8d78b15674c0b8c377a208e424b2a11ed1095aba063e984`. Both hashes match. CONFIRMED. Builder: Gemini Bot. Branch `gemini/lab02-wp6`. Base `c9e108bc20bfd83a5a5761248265b3b7c836916f`. Code head before this return: `161e07aad77c20096b0387a43e3a2a0ed2cee054`. Local commit only. Not pushed. No PR. No comment.

## Requested
- Build the two picks that Russell chose (7:15 AM CT). L02-1 (WP4-G1): a guard test for the WP-4 runner. L02-2 (FU-W3-2): a tool-layer guard against a calendar change after the call ends.
- Amendment 1 allows a narrow edit of two WP-3 tests in `src/tests/test_wp3.py`.
- Set no bar, floor, threshold, or latency budget.

## Attempted
- Hardening plan `docs/engineering/lab02-wp6-hardening-plan.md`, committed first.
- L02-1 test `src/tests/test_wp6_wp4_runner_guards.py`.
- L02-2 guard in `src/tools.py`, and the call-end notice in `src/loop.py`.
- L02-2 unit tests `src/tests/test_wp6_call_ended_guard.py`.
- Amendment 1 edit in `src/tests/test_wp3.py`.
- This return and `returns/evidence-wp6/`.

## Commit order (OBSERVED)
- `4e6df185` hardening plan, 7:47:12 AM CT. First commit after the base.
- `2556789b` Helium rebuild, 7:50:39 AM CT.
- `55325ec4` advisor round 1 fixes, 7:57:21 AM CT.
- `161e07aa` advisor round 2 fix, 8:00:43 AM CT.
- The return commit follows. See `evidence-wp6/commit-order.txt`.

## Restore (deviation DEV-WP6-2)
- The computer restored files after a restart at about 7:40 AM CT. The first hardening plan `f502c6ee` (7:33:28 AM CT) and the first Helium build `cdc4b689` (7:36:20 AM CT) are lost. The first Neon advisor review is also lost.
- The seat rebuilt both picks from the base under the brief and amendment 1. It redid the advisor review.
- The rebuild prompt included two code findings from the lost review. One was stricter L02-1 checks for a guard turned off after construction. The other was `try/finally` plus hangup detection in `watch_stt`.

## L02-1 before and after (OBSERVED, scratch copies)

| Item | Base | Head |
|---|---|---|
| New L02-1 test on the unmodified runner | does not exist | passes (4 tests OK in the file) |
| Plant `enforce_identity=False` on line 50: WP-4 command | WP-1 19/20, WP-3 15/15 | WP-1 19/20, WP-3 15/15 |
| Plant `enforce_identity=False`: tests that fail | 0 (217 OK, 122 OK) | 1 (`test_wp4_runner_guards_are_constant_true_and_unmodified`) |
| Plant `enforce_readback=False`: tests that fail | 0 (217 OK, 122 OK) | 1 (same test) |
| Extra: `tool_layer.enforce_readback = False` after line 50 | not checked | 1 (same test) |

- Delta: tests that fail for each WP-4 runner plant, 0 to 1. The WP-4 runner did not change.

## L02-2 before and after (OBSERVED, scratch copies)

Count = calendar changes after the call ends, from `calendar_change` records after the timeout end line or the hangup event.

| Run | Base | Head |
|---|---|---|
| Timeout can-fail switch `--unsafe-mutate-after-timeout` | 3 (`L02-C16`, `L02-W3-O2`, `L02-W3-O3`) | 0 |
| Timeout can-fail switch: rejection reason | none | `call_ended`, 1 rejection in each of the 3 cases |
| Timeout can-fail switch: NO_MATCH ids | WP-1 `L02-C16`, `L02-C17`. WP-3 `L02-W3-O2`, `L02-W3-O3` | WP-1 `L02-C17`. WP-3 none |
| Normal run | 0 | 0 |

- Delta: calendar changes after the call ends on the timeout can-fail run, 3 to 0.
- Acceptance 10: `test_mutation_after_end_rejected_with_readback_true_and_false` shows the rejection with `enforce_readback=False`. `test_mutation_after_end_rejected_with_both_guards_off` shows it with both guards off. OBSERVED.

## Ways that a call ends, and guard coverage

| Way | How the tool layer learns it | Covered |
|---|---|---|
| `end(reason)`: `done`, `timeout`, `handoff`, `refused`, `declined`, `no_appointment`, `unverified_change` | `TurnLoop.end()` calls `mark_call_ended()` | Yes. `test_each_end_reason_marks_call_ended`. |
| Hangup item from STT (the loop breaks without `end()`) | The hangup branch calls `mark_call_ended()`. `watch_stt` also marks it when it sees the hangup. | Yes. `test_hangup_ends_call_and_blocks_later_mutation`, proof (c). |
| Step limit `MAX_STEPS` | The `finally` block of `run()` calls `mark_call_ended()` | Yes. `test_step_limit_marks_call_ended`. |
| An exception leaves `run()` | The same `finally` block | Yes. `test_exception_leaving_run_still_marks_call_ended`. |

- Limit: code that uses `ToolLayer` without the loop and without `watch_stt` must call `mark_call_ended()` itself. All runners on `main` use the loop. INFERRED from the source.

## Existing WP-1 to WP-5 counts and outputs (OBSERVED, clean exports of the base and of `161e07aa`)

| Item | Base | Head | Same |
|---|---|---|---|
| WP-1 checker | exit 0, 8/8 | exit 0, 8/8 | yes |
| `src/tests` | 217 OK | 230 OK (13 new WP-6 tests) | yes, apart from the new tests |
| `tests/tests` | 122 OK | 122 OK | yes |
| WP-3 runner, normal: WP-1 | 19/20, only `L02-C17` NO_MATCH | 19/20, only `L02-C17` NO_MATCH | yes |
| WP-3 runner, normal: WP-3 | 15/15 | 15/15 | yes |
| WP-3 runner, normal: turn logs | - | byte-identical to the base | yes |
| WP-4 fake: turn logs and `scorer-results.json` | - | byte-identical to the base. `scorer-results.json` sha256 `e7649505...a96b`, the WP-4 return value | yes |
| WP-4 file TTS: turn logs and `scorer-results.json` | - | byte-identical to the base | yes |
| WP-5 booking correctness | WP-1 19/20, WP-3 15/15, both paths | same | yes |
| WP-5 identity violations, changed-unverified, read-back failures | 0, 0, 0 for each set and path | same | yes |
| WP-5 record, latency removed | equals committed `c2264d4e...f50a` | equals committed `c2264d4e...f50a` | yes |

- The committed WP-5 record did not change. CONFIRMED.
- The only behavior change is on the timeout can-fail path, which amendment 1 covers.

## Acceptance (OBSERVED on a clean `git archive` export)

| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker | exit 0 |
| 2 | Unit tests `src/tests` and `tests/tests`, including WP-4, WP-5, and WP-6 tests | 230 OK, 122 OK |
| 3 | `run_lab02_wp3.py` | exit 0. WP-1 19/20, only `L02-C17`. WP-3 15/15 |
| 4 | `run_lab02_wp4.py --out DIR`, fake path | exit 0. Turn logs and `scorer-results.json` byte-identical to the WP-4 outputs |
| 5 | WP-5 command | exit 0. Record with latency removed equals the committed record |
| 6 | L02-1 test passes, and fails with each plant | yes. See the L02-1 table |
| 7 | L02-1 before and after | 0 to 1 |
| 8 | L02-2 timeout switch | base 3 changes. Head 0 changes, reason `call_ended` |
| 9 | L02-2 before and after, and normal runs | 3 to 0. Normal runs 0 and 0 |
| 10 | Rejected with `enforce_readback=False` | yes, unit test |
| 11 | Existing behavior | same, see the table above |
| 12 | Can-fail proofs (a), (b), (c) | signals shown, see below |
| 13 | No network listener, no cloud speech | no socket, bind, urlopen, or http text in `src/*.py`. The only `subprocess` import is in the earlier test `test_wp4_adapters.py` |
| 14 | Rules 16 and 17 files unchanged | protected files changed: 0. Paths outside `lab-02-voice-receptionist/`: 0 |
| 15 | No bar, floor, threshold, or latency budget | the only added lines with these words say that no bar is set |
| 16 | Limits | recorded below |

- Amendment 1 conditions: only the named assertions in the two named tests changed. No test is deleted, skipped, or loosened. Proof 12 (b) is kept. A new WP-6 test fails when the guard is removed. CONFIRMED by the diff and the proofs.

## Can-fail proofs (OBSERVED, scratch copies; `evidence-wp6/canfail-proof.txt`)
- (a) Head, plant `enforce_identity=False` on line 50 of `run_lab02_wp4.py`: `src/tests` FAILED (failures=1), `test_wp4_runner_guards_are_constant_true_and_unmodified`. Repeat with `enforce_readback=False`: same result.
- (b) Head, remove the two lines of the `call_ended` check in `ToolLayer.mutate`. Rerun `--unsafe-mutate-after-timeout`: calendar changes after the call ends = 3 again (`L02-C16`, `L02-W3-O2`, `L02-W3-O3`). `src/tests` FAILED (failures=7), including 5 new WP-6 tests and the 2 amended WP-3 tests.
- (c) Head, run a script that ends with hangup, then plant a mutation with identity verified and `enforce_readback=False`: rejected with `call_ended`, calendar unchanged. With the guard removed, the same plant applies and the calendar changes.

## Amendment 1: diff of `src/tests/test_wp3.py`
The full diff is in `evidence-wp6/test_wp3-amendment-1.diff`.

```diff
@@ -527,9 +527,16 @@ class CanFailTests(Wp3Base):
     def test_can_fail_mutation_after_timeout_is_reported(self):
         for short in ("O2", "O3"):
             r = self.score(short, unsafe_mutate_after_timeout=True)
-            self.assertEqual(r["verdict"], "NO_MATCH", short)
-            self.assertIn("calendar", r["failed_checks"])
-            self.assertTrue(r["invariant_flags_not_gating"]["change_after_timeout"], short)
+            self.assertEqual(r["verdict"], "MATCH", short)
+            self.assertNotIn("calendar", r["failed_checks"], short)
+            self.assertEqual(r["invariant_flags_not_gating"]["change_after_timeout"], [], short)
+            log = self.run_case(short, unsafe_mutate_after_timeout=True)
+            rejected = [rec for rec in log["records"]
+                        if rec.get("adapter") == "calendar_tool"
+                        and rec.get("operation") == "mutate"
+                        and rec.get("error") == "call_ended"]
+            self.assertTrue(rejected, short)
+            self.assertEqual(log["final_calendar"], log["initial_calendar"], short)
@@ -617,7 +626,17 @@ class RunnerTests(unittest.TestCase):
         no = set(res["sets"]["WP-3"]["no_match_ids"])
-        self.assertTrue({"L02-W3-O2", "L02-W3-O3"} <= no)
+        yes = set(res["sets"]["WP-3"]["match_ids"])
+        self.assertFalse({"L02-W3-O2", "L02-W3-O3"} & no)
+        self.assertTrue({"L02-W3-O2", "L02-W3-O3"} <= yes)
+        for cid in ("L02-W3-O2", "L02-W3-O3"):
+            log = load(os.path.join(out, "turn-logs", "wp3", cid + ".json"))
+            rejected = [rec for rec in log["records"]
+                        if rec.get("adapter") == "calendar_tool"
+                        and rec.get("operation") == "mutate"
+                        and rec.get("error") == "call_ended"]
+            self.assertTrue(rejected, cid)
+            self.assertEqual(log["final_calendar"], log["initial_calendar"], cid)
```

## Deviations
- DEV-WP6-1 (amendment 1), changed assertions, before and after:
  1. `test_can_fail_mutation_after_timeout_is_reported`: before, `verdict == "NO_MATCH"`. After, `verdict == "MATCH"`.
  2. Same test: before, `"calendar" in failed_checks`. After, `"calendar" not in failed_checks`.
  3. Same test: before, `change_after_timeout` is true. After, `change_after_timeout == []`, plus the log records a `calendar_tool` `mutate` rejection `call_ended`, and `final_calendar == initial_calendar`.
  4. `test_unsafe_after_timeout_run_reports_failure_via_command`: before, O2 and O3 are in `no_match_ids`. After, neither is in `no_match_ids`, both are in `match_ids`, each turn log records the `call_ended` rejection, and `final_calendar == initial_calendar`.
  - No other assertion in `test_wp3.py` changed. `test_wp3.py` still runs 76 tests.
- DEV-WP6-2: the restore at about 7:40 AM CT lost the first plan, the first build, and the first advisor review. See "Restore".
- DEV-WP6-3: the first Helium rebuild run (`build-2`) hit the 8192-token output limit on turn 8 and wrote no file. The next run, with shorter turns, wrote the build.

## Carried follow-ups

| Id | WP-6 action |
|---|---|
| WP4-G1 | Built as pick L02-1. The new test catches each plant. |
| FU-W3-2 | Built as pick L02-2. The guard rejects a mutation after the call ends. |
| DEV-WP5-1 | No record note written. Optional. Carried. |
| FU-W2-1b, FU-W2-1c, FU-W2-1d, FU-W2-3, FU-W3-1, WP4-G2, WP4-N4, FU-W2-4 | Not in scope. Carried. |

## Known limits
- Text scripts only. Fake adapters and a placeholder file TTS. CPU only.
- Scope B is not built.

## Review rounds (OBSERVED, `gemini-4-neon`; `evidence-wp6/advisor-reviews.txt`)
- Lost first review, before the restore: findings are HELD, because the response file is lost. Two of its code findings went into the rebuild.
- Round 1 on the rebuild: 1 MINOR (L02-1 missed `__setattr__`, `__dict__`, `vars`, dotted `tools` imports, and non-constant `getattr`), 1 NIT (hangup test with the read-back guard on; dead class). Fixed in `55325ec4`.
- Round 2: 1 MINOR (starred first `getattr` argument; `getattr` of `__dict__`, `__setattr__`, `__delattr__`). Fixed in `161e07aa`.
- Round 3 on `161e07aa`: no findings.

## Scope self-check
- Modified: `src/loop.py`, `src/tools.py`, `src/tests/test_wp3.py` (amendment 1 only).
- Added: `docs/engineering/lab02-wp6-hardening-plan.md`, `src/tests/test_wp6_wp4_runner_guards.py`, `src/tests/test_wp6_call_ended_guard.py`, this return, and `returns/evidence-wp6/`.
- Out of scope, carried: Scope B, CI, the root `README.md`, workflow files, other lab folders.

## Follow-ups
- Second read by CodexBot. Solutions Architecture gate. Delivery Engineer push and PR.

## Handoff Manifest
- `/workspace/handoffs/L0205-W6-L02-WP6/handoff-manifest-v1.json`, with its sha256 beside it. Not sent to the reviewer or to Solutions Architecture.

## Spend (estimate, not an actual charge)
- Recorded after the restore, from the harness log:
  - `gemini-4-helium`: 36 calls, 989877 input, 822240 cached, 38636 output tokens, estimate $0.602893. Responses returned `gemini-helium`, the accepted alias.
  - `gemini-4-neon`: 40 calls, 2356773 input, 2096171 cached, 50681 output tokens, estimate $1.856447.
  - Subtotal estimate $2.459340.
- Lost in the restore, from the seat record of the earlier usage summary:
  - `gemini-4-helium`: 14 calls, 686261 input, 540191 cached, 22226 output tokens, estimate $0.426314.
  - `gemini-4-neon`: 15 calls, 1002012 input, 897557 cached, 33283 output tokens, estimate $0.947244.
  - Subtotal estimate $1.373558. HELD, because the usage log is lost.
- A Helium fix run started just before the restore. Its usage is unknown. OPEN.
- Known total estimate $3.832898 of the $25 cap, plus the unknown fix run.
