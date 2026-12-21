[register: ste-core]
# RT-7: Lab 03 follow-up return bundle, minor follow-ups after WP-6 (TPL-16 shell, copied from RT-6)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat built L03-3, L03-4, WP6-DEV-2, and L03-2 only. The seat did not build Scope B. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W7-L03-FU)
"Build the Lab 03 minor follow-up packet after WP-6. Write the three record notes for L03-3, L03-4, and WP6-DEV-2 in one new dated file. Add a new measurement path that runs the WP-6 detector `detect_threshold_signals_wp6` and writes its result to a new output file. Do not change the WP-5 command, the WP-5 record, or the WP-6 detector. Keep every existing count and output the same. Set no bar. Pick no routing threshold. Do not build Scope B."
Brief sha256 `f3f75694e925ac5452c16f9aab1596dfc42b99e869ddf987559cc8fcfa604cd6` matched before the start (CONFIRMED).
All input hashes in the brief matched (CONFIRMED). They are: plan `44adec29`, inventory `71fa744b`, wp4-result `31274e94`, wp5-measurement `8f4adc13`. Also RT-6 `cb3488ed`, RT-5 `3090a2bc`, WP-6 second read `66fdfb39`, PA WP-6 gate `b9e9ddc3`, DE WP-6 verdict `a6b8bd90`, and WP-6 brief `6ac97e18`.
The two WP-5 gate files have no hash in the brief. The seat read them only.
Base: main at `b986f9e9f772db49f2e09d6770fd23f3850a4f8e`. Branch: `gemini/lab03-fu`. Worktree: `/workspace/swarm/wt/gemini/lab03-fu`.

## Attempted
| Item | Where |
|---|---|
| Follow-up plan, first commit after the base (deliverable 1) | `docs/engineering/lab03-fu-plan-2026-12-21.md` |
| Record notes for L03-3, L03-4, and WP6-DEV-2 (deliverable 2) | `docs/engineering/lab03-fu-record-notes-2026-12-21.md` |
| L03-2 new measurement path (deliverable 3) | `tests/measure_fu_signals.py` |
| L03-2 new output file (deliverable 3) | `outputs/fu-signals.json`, sha256 `5a28e722efc4726a341b8f629e2af28b360bd085b0658530f327545be7e6b712` |
| New stdlib tests (deliverable 4) | `tests/test_fu_signals.py` |
| Before and after table for L03-2 (deliverable 5) | this file |
| Can-fail proofs in scratch copies (deliverable 6) | this file, section "Can-fail proofs" |
| This return file (deliverable 7) | `docs/engineering/returns/RT-7-lab03-fu-return.md` |

All paths in the table are relative to `lab-03-invoice-processing/`.

## Follow-up plan timing
- Plan commit `2d95af41aff193e6395abfe6d882212741f77155`, 2026-12-21 10:26:16 AM CT. Its parent is the base `b986f9e9`. It adds only the plan (CONFIRMED by git show).
- The first code commit `aed79478` came after the plan commit (CONFIRMED by git log).
- The plan did not change later (CONFIRMED by git diff).

## Commits on gemini/lab03-fu (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| `2d95af41aff193e6395abfe6d882212741f77155` | 10:26:16 AM | Lab 03 FU: follow-up plan for L03-3, L03-4, WP6-DEV-2, and L03-2 |
| `aed79478586a8c7910a9a1efdd00190b77b42131` | 10:27:35 AM | Lab 03 FU: record notes, new L03-2 measurement path, output, and tests |
| `58290dff0ef15490a54d8e247e7a1e70e9624b22` | 10:31:29 AM | Lab 03 FU: advisor round 1 fixes for the new tests and the record-note sources |

The branch is local. The seat did not push it. No PR is open for it.

## Scope self-check: files touched
`git diff --name-status b986f9e9 HEAD` at `58290dff`:
```
A	lab-03-invoice-processing/docs/engineering/lab03-fu-plan-2026-12-21.md
A	lab-03-invoice-processing/docs/engineering/lab03-fu-record-notes-2026-12-21.md
A	lab-03-invoice-processing/outputs/fu-signals.json
A	lab-03-invoice-processing/tests/measure_fu_signals.py
A	lab-03-invoice-processing/tests/test_fu_signals.py
```
This return adds one more new file, `docs/engineering/returns/RT-7-lab03-fu-return.md`.
Every changed file is new. No existing file changed (CONFIRMED). Protected paths changed: 0 (CONFIRMED). Paths outside `lab-03-invoice-processing/`: 0 (CONFIRMED).

## Record notes (L03-3, L03-4, WP6-DEV-2)
The new dated file `docs/engineering/lab03-fu-record-notes-2026-12-21.md` holds three notes, each with its sources (CONFIRMED on the clean export).
- L03-3: the WP-5 expected signals were fixed in `ac463ac5` at 12:58:54 AM CT, before any result. The first scored record is dated 12:59:49 AM CT. The first can-fail log is dated 1:01:10 AM CT. So the WP-5 proofs ran after the first scored record. The WP-6 plan commit `f06fa317` at 7:28:35 AM CT wrote its can-fail signals before the code.
- L03-4: `docs/engineering/wp5-preregistration.md` line 9 says that the WP-5 seat read the ground-truth labels before it wrote its expectations. The WP-5 predictions were not blind.
- WP6-DEV-2: the plan reason sentence says that a string in a compared field that normally holds an integer "is listed". The detector lists finite numbers only. `records[0].line_items[0].quantity = "5"` is not listed (OBSERVED on a scratch copy). The detector follows the numeric scope. The detector and the WP-6 plan stay unchanged.

## L03-2: new measurement path
`tests/measure_fu_signals.py` imports `detect_threshold_signals_wp6` from `tests/wp6_signals.py`. It reads `outputs/wp4-result.json` by default, or the `--result` path. It writes `outputs/fu-signals.json` by default, or the `--out` path. It refuses to write `outputs/wp5-measurement.json`. It does not import `measure_wp5`.
The output holds the packet id, the source result path and sha256, the detector result under `threshold_signals`, and `routing_threshold: null`.
Command: `python3 lab-03-invoice-processing/tests/measure_fu_signals.py`.

### L03-2 before and after (OBSERVED on scratch copies of the committed outputs/wp4-result.json)
| Case | Before: WP-5 command `tests/measure_wp5.py` | After: new path `tests/measure_fu_signals.py` | WP-6 detector |
|---|---|---|---|
| Committed inputs | "no per-invoice routing signal on this path" | "no per-invoice routing signal on this path" | same |
| Nested plants: `records[0].scores = [0.5]`, `records[1].meta = {"score": 0.7}`, `routed[2].details = {"signals": [0.3]}` | lists 0 of 3 | lists 3 of 3: `records[0].scores[0]`, `records[1].meta.score`, `routed[2].details.signals[0]` | lists 3 of 3, same paths |
| Numeric plants: `records[3].total = 97.2`, `records[4].quantity = 5` | lists 0 of 2 | lists 2 of 2: `records[3].total`, `records[4].quantity` | lists 2 of 2, same paths |

Nested plants listed on the measurement path: before 0 of 3, after 3 of 3. Delta: +3 of 3 (OBSERVED).
The WP-5 command and the WP-5 record stay unchanged. The new path is a separate file. L03-2 closes for callers of the new path. A caller that still runs the WP-5 command gets the old flat result. The seat records this as a limit.

## Can-fail proofs (acceptance 11, scratch copies of a clean export of 58290dff)
(a) Make the new path call the old flat detector. In a scratch copy, the seat changed one import line in `tests/measure_fu_signals.py`:
`from wp6_signals import detect_threshold_signals_wp6` became `from measure_wp5 import _detect_threshold_signals as detect_threshold_signals_wp6`.
Command: `python3 tests/measure_fu_signals.py --result <nested plants> --out <scratch>/fu.json`.
Result: the three nested plants are not listed again. The path wrote `{"status": "no per-invoice routing signal on this path"}`, 0 of 3 (OBSERVED).
`python3 -m unittest tests/test_fu_signals.py` on that copy: `Ran 8 tests`, `FAILED (failures=3, errors=1)` (OBSERVED).

(b) Change one byte of the new output. In a scratch copy, the seat changed byte 79 of `outputs/fu-signals.json` from `w` to `W`.
Command: `python3 -m unittest tests/test_fu_signals.py`.
Result: exit 1, `FAIL: test_committed_inputs_match_wp6_and_honor_out`, `Ran 8 tests`, `FAILED (failures=1)` (OBSERVED).
A second change, byte 1 from newline to CR, also failed the same test, exit 1, `FAILED (failures=1)` (OBSERVED).

Control: the unchanged new path lists 3 of 3 nested plants. The unchanged scratch copy gives `Ran 8 tests`, `OK` (OBSERVED).
The unit tests `test_can_fail_nested_plants_old_flat_detector_misses_them` and `test_can_fail_flipped_byte_fails_comparison` pass on the clean export (CONFIRMED).

## Acceptance on a clean export of 58290dff (self-check)
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker | exit 0, "Summary: invoices=32 problems=0" (CONFIRMED) |
| 2 | WP-2 and WP-3 runs | `extracted.json` and `routed.json` byte-identical to the base. `run_validation`: pass=24 fail=8 human-review=0 (CONFIRMED) |
| 3 | `run_wp4.py` and `compare_wp4.py` | exit 0. `wp4-result.json` sha256 `31274e94...f5ab2b`, byte-identical (CONFIRMED) |
| 4 | Tests | `test_check_corpus` 20, `test_wp2_pipeline` 44, `test_wp3_validation` 24, `test_wp4_ocr` 31, `test_wp5_measurement` 10, `test_wp6_hardening` 17, `test_fu_signals` 8, all OK. Discover: `Ran 154 tests`, `OK` (CONFIRMED) |
| 5 | WP-5 command | exit 0. `wp5-measurement.json` sha256 `8f4adc13...a080`, byte-identical (CONFIRMED) |
| 6 | Record notes | the file exists and holds the L03-3, L03-4, and WP6-DEV-2 notes, each with sources (CONFIRMED) |
| 7 | New path, committed inputs | exit 0. Result "no per-invoice routing signal on this path", equal to the WP-6 detector. `--out` gives the same bytes (CONFIRMED) |
| 8 | Nested plants | new path 3 of 3 by path. WP-5 command 0 of 3 (CONFIRMED) |
| 9 | Numeric plants | new path 2 of 2, equal to the WP-6 detector (CONFIRMED) |
| 10 | Before and after | 0 of 3 before, 3 of 3 after (OBSERVED) |
| 11 | Can-fail proofs | (a) and (b) fail as expected. See above (CONFIRMED) |
| 12 | Ground truth and network | `measure_fu_signals.py` does not name ground truth. An audit hook saw only `outputs/wp4-result.json` and the `--out` file opened, and no network event (OBSERVED) |
| 13 | Protected files | 0 changed. `git diff --name-status` lists 5 added files before this return (CONFIRMED) |
| 14 | Bar words | added lines with bar, floor, or threshold words are field names, null values, or "no bar" statements. No line sets a bar or a threshold (CONFIRMED by grep and read) |
| 15 | Limits | recorded below |

Added lines against the base before this return: 483. Largest changed file: 11,768 bytes (CONFIRMED).

## Limits (acceptance 15)
- The `fake_ocr` path returns the invoice text as written. The measurements do not cover OCR errors.
- The corpus uses one fixed invoice layout (FU-L03-W2-2).
- The scan has a text-guard limit.
- The WP-5 command still uses its old flat detector. The new path is a separate command. A caller of the WP-5 command gets the old flat result.
- The new detector keeps the carried NIT limits. A very large integer raises `OverflowError`. A key with a dot and a nested key can give one path.

## Deviations
- FU-DEV-1: acceptance 11 (b) checks the committed output file. The new test compares the regenerated output with the committed `outputs/fu-signals.json` byte for byte. So a change to the committed output fails the test. The first Helium test for this was tautological. The advisor found it, and the advisor round 1 fix replaced it.
- Seat edits: the seat fixed one semicolon in the record notes (STE lint hard error) and reworded the limits lines. The seat also made the committed-output comparison unconditional. Helium wrote the other code and notes.

## Carried follow-ups
| Id | This packet |
|---|---|
| L03-3 | In scope. Record note written. HELD for the gate. |
| L03-4 | In scope. Record note written. HELD for the gate. |
| WP6-DEV-2 | In scope. Record note written. The detector is unchanged. HELD for the gate. |
| L03-2 | In scope. New measurement path added. Before 0 of 3, after 3 of 3. HELD for the gate. |
| NIT OverflowError | Not in scope. Carried. |
| NIT path collision | Not in scope. Carried. |
| Earlier scans | Not in scope. The three earlier scans stay unchanged. Carried. |
| WP4-DEV-1, WP4-DEV-2, WP4-INFO-3, FU-L03-W2-1 | Not in scope. Record only. Carried. |
| FU-L03-W2-2 | Not in scope. One fixed invoice layout. Russell decides on other layouts. Carried. |
| FU-L03-W2-4 | Not in scope. CI does not run the Lab 03 checks. No `.github/` edit. Carried. |

## Advisor review
gemini-4-neon, 2 passes. Pass 1 on `aed79478`: 1 HIGH (tautological can-fail test), 1 MEDIUM (text compare hides a newline to CR change), 1 LOW (no unit test for can-fail (a)), and 2 NIT. The seat fixed all 5 with Helium. Pass 2 on `58290dff`: NO NEW FINDINGS. The harness has no effort setting, so Neon ran at default effort.

## Not attempted / UNTESTED
Scope B. Other invoice layouts. Real OCR. CI.

## Follow-ups
- The gate checks the Mesh reading that the new path may sit beside the WP-5 command.
- OPEN for Russell: the spend cap for this packet, the measurement bars, and the routing threshold. Also the Scope B pick, the tier, and CI.

## Spend
Estimate before this return: $1.055429 of the $25 cap. gemini-4-helium 14 calls, gemini-4-neon 21 calls. This is an estimate, not an actual charge.

## Verdict
HELD, pending the CodexBot second read and the Solutions Architecture gate.
