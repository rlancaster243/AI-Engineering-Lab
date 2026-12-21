[register: ste-core]
# RT-6: Lab 03 WP-6 return bundle, hardening pick-two (TPL-16 shell, copied from RT-5)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat built picks L03-1 and L03-2 only. The seat did not build Scope B. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W6-L03-WP6)
"Build the Lab 03 WP-6 hardening packet. Build the two picks that Russell chose. L03-1 closes the source-scan holes for names built from parts and for helpers in subfolders. L03-2 closes the signal-detector holes for nested signals and for some numeric signals. For each pick, report the before and after value of the relevant count or test. Prove that each pick can fail when the fix is removed or the defect is planted. Keep the committed WP-5 record unchanged. Set no bar and pick no routing threshold. Do not build Scope B."
Brief sha256 6ac97e187256c28aa8dae881cffb1bb7a75bc167729878067ac16a3771884ee2 matched before the start (CONFIRMED).
All input hashes in the brief matched (CONFIRMED). They are: plan 44adec29, options draft 679e242a, WP-5 brief b8f854cb, WP-4 second read 7af5b951. Also WP-5 second read ed30efc7, gate f788eba3, debug examiner e9903e80. Also the WP-5 record 8f4adc13 and the RT-5 return 3090a2bc.
Base: main at c9e108bc20bfd83a5a5761248265b3b7c836916f. Branch: gemini/lab03-wp6. Worktree: /workspace/swarm/wt/gemini/lab03-wp6.

## Attempted
| Item | Where |
|---|---|
| Hardening plan, first commit after the base (deliverable 1) | docs/engineering/wp6-hardening-plan.md |
| L03-1 new scan, in a new test file (deliverable 2) | tests/test_wp6_hardening.py, function scan_src |
| L03-2 new detector, in a new WP-6 file (deliverable 3) | tests/wp6_signals.py |
| Stdlib unit tests (deliverable 4) | tests/test_wp6_hardening.py |
| Before and after tables (deliverable 5) | this file |
| Can-fail proofs in scratch copies (deliverable 6) | this file, section "Can-fail proofs" |
| This return file (deliverable 7) | docs/engineering/returns/RT-6-lab03-wp6-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Hardening plan timing
- Plan commit f06fa3177f2123e3c0b4d69690fd645e5250afce, 2026-12-21 7:28:35 AM CT. Its parent is the base c9e108bc. It adds only the plan (CONFIRMED by git show).
- The first code commit e1c7d462 came after the plan commit (CONFIRMED by git log).
- The plan did not change later (CONFIRMED by git diff).

## Commits on gemini/lab03-wp6 (before this return)
| Commit | Time (CT) | Content |
|---|---|---|
| f06fa317 | 7:28:35 AM | hardening plan |
| e1c7d462 | 7:31:59 AM | L03-1 scan, L03-2 detector, unit tests |
| af7f51ef | 7:45:16 AM | advisor round 1 fixes |
| f07da819 | 8:03:47 AM | advisor round 2 NIT fix |

Local commits only. Nothing is pushed. No PR is open.

## Scope self-check: files touched
git diff --name-status against the base, before this return:
- A lab-03-invoice-processing/docs/engineering/wp6-hardening-plan.md
- A lab-03-invoice-processing/tests/test_wp6_hardening.py
- A lab-03-invoice-processing/tests/wp6_signals.py
This return adds A lab-03-invoice-processing/docs/engineering/returns/RT-6-lab03-wp6-return.md.
No earlier file changed. No src/ file changed. No earlier test changed. tests/measure_wp5.py did not change. outputs/wp5-measurement.json did not change (CONFIRMED by git diff).

## L03-1: source scan
The new scan scan_src walks src/ and each subfolder with rglob("*.py"). It checks the raw text for the literal words. It parses each file with ast and folds constant string expressions, then checks the folded strings. Folded forms: + concatenation and chains, adjacent literals, chr() with a constant, SEP.join of constants, % formatting, str.format, constant f-strings, and string multiplication. The words stay ground-truth, ground_truth, vendor-registry, and date-range. The allow list stays validator.py, run_validation.py, and run_wp4.py, each directly in src/. No file is added to the allow list. The three earlier scans did not change.
The scan reads source text only. It does not read the ground truth.

### L03-1 before and after (OBSERVED on scratch copies of the base and of f07da819)
| Plant | File | Content | Base: earlier scans | Head: new scan |
|---|---|---|---|---|
| P1 | src/helper_p1.py | "corpus/vendor-" + "registry.json" | pass (not caught) | caught |
| P2 | src/helper_p2.py | "corpus/vendor" + chr(45) + "registry.json" | pass (not caught) | caught |
| P3 | src/helper_p3.py | "tests/ground-" + "truth.json" | pass (not caught) | caught |
| P4 | src/sub/helper_p4.py | "tests/ground-truth.json" | pass (not caught) | caught |
| P5 | src/sub/helper_p5.py | "tests/ground_" + "truth.json" | pass (not caught) | caught |
| P6 (extra) | src/helper_p6.py | "-".join(["ground", "truth"]) | pass (not caught) | caught |
| P7 (extra) | src/helper_p7.py | "tests/ground-" "truth.json" | pass (not caught) | caught |
| P8 (extra) | src/sub/helper_p8.py | "corpus/date-range.json" | pass (not caught) | caught |

Count caught, brief plants P1 to P5: base 0 of 5, head 5 of 5. All plants P1 to P8: base 0 of 8, head 8 of 8. Delta: +5 of 5 brief plants, +8 of 8 plants.
On the head, the three earlier scans still pass with each plant. They are unchanged, so the new scan is the only guard for these plants.
The new scan gives no finding on the committed src/ tree (CONFIRMED by test_committed_src_is_clean).

### Forms the new scan catches
Literal words in the raw text. Names built from constant parts by the folded forms above. Helpers in any subfolder of src/. A subfolder file with an allow-list name, such as src/sub/run_wp4.py, is not exempt.
### Forms the new scan does not catch (limits)
A name built at run time from variables, for example A = "ground", then B = "-truth", then A + B (OBSERVED: passes). A join, % format, or format call with a variable part. Encoded names, such as base64 or bytes decoded at run time. A computed chr value. A dynamic import or a directory listing. The scan is a text guard, not a read guard.

## L03-2: signal detector
The new detector detect_threshold_signals_wp6 is in tests/wp6_signals.py. It walks each record and routed item, including lists and nested objects, to any depth. It names each signal by its path, for example records[0].scores[0]. A signal is a finite JSON number that is not a bool. The command python3 lab-03-invoice-processing/tests/wp6_signals.py prints the result. It reads only outputs/wp4-result.json. It writes no file.

### L03-2 rule for numeric values in compared record fields
A finite number in a compared record field is a signal only when its JSON type differs from the committed type of that field path. Committed types: line_items[].line_no int, line_items[].quantity int, line_items[].unit_price str, line_items[].amount str, subtotal str, tax str, total str, and the string id, name, date, and currency fields. A numeric records[i].total or records[i].quantity is listed. An integer line_items quantity or line_no is not listed. A string amount is never listed, because a string is not a number.
Reason: a compared field holds invoice content. Its committed type is the normal form of that content. A number in a field that normally holds a string is an unusual value, and it is listed for information. The rule does not list the committed invoice amounts or quantities. The rule is a type check. It is not a threshold. The gate reviews this rule.
Note: the plan reason sentence also says that a string in a field that normally holds an integer "is listed". The detector lists finite numbers only. A string in such a field is not listed. See WP6-DEV-2.

### L03-2 before and after (OBSERVED on scratch copies of the committed outputs/wp4-result.json)
| Input | Base: old detector in measure_wp5.py | Head: new detector in wp6_signals.py |
|---|---|---|
| Committed inputs | {"status": "no per-invoice routing signal on this path"} | {"status": "no per-invoice routing signal on this path"} |
| Nested plants: records[0].scores = [0.5], records[1].meta = {"score": 0.7}, routed[2].details = {"signals": [0.3]} | lists 0 of 3 | lists 3 of 3: records[0].scores[0], records[1].meta.score, routed[2].details.signals[0] |
| Numeric compared fields: records[3].total = 97.2, records[4].quantity = 5 | lists 0 of 2 | lists 2 of 2: records[3].total, records[4].quantity |

Nested signals listed: base 0 of 3, head 3 of 3. Delta: +3 of 3.
threshold_signals on the committed inputs: base "no per-invoice routing signal on this path", head the same, from the new detector and from the unchanged WP-5 command. No deviation is needed for the record.
On the planted numeric compared fields, the rule lists both values. On the committed inputs, the rule lists none.

## Can-fail proofs (acceptance 12, scratch copies of f07da819)
(a) Remove the recursive walk: scan_src(src, recursive=False).
Command: python3 plants.py scan <scratch head lab> <work> False True
Result: P4 and P5 pass again (not caught). P8 also passes again. Count caught: 3 of 5 brief plants, 5 of 8 plants (OBSERVED).
(b) Remove the built-name check: scan_src(src, built_names=False).
Command: python3 plants.py scan <scratch head lab> <work> True False
Result: P1, P2, P3, and P5 pass again. P6 and P7 also pass again. P4 and P8 stay caught by the literal check. Count caught: 1 of 5 brief plants, 2 of 8 plants (OBSERVED).
(c) Remove the nested walk: detect_threshold_signals_wp6(records, routed, nested=False).
Command: python3 plants.py detect <scratch head lab>
Result: the three nested plants are not listed again. nested=False gives {"status": "no per-invoice routing signal on this path"} (OBSERVED).
Control: the full new scan catches 5 of 5 brief plants and 8 of 8 plants. The full new detector lists 3 of 3 nested plants.
The unit tests test_can_fail_non_recursive, test_can_fail_without_built_names, and test_nested_false_does_not_list_nested_plants pass on the clean export (CONFIRMED).
The seat scripts plants.py, acceptance.sh, and canfail.sh are in the seat folder /workspace/swarm/wt/gemini/lab03-wp6-seat. They are not committed.

## Acceptance on a clean export of f07da819 (self-check)
The export is git archive f07da819. No fixture image is in the export, and no check reads one.
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker | exit 0, "Summary: invoices=32 problems=0" (CONFIRMED) |
| 2 | WP-2 and WP-3 runs | extracted.json and routed.json byte-identical. run_validation: pass=24 fail=8 human-review=0 (CONFIRMED) |
| 3 | run_wp4.py and compare_wp4.py | exit 0. wp4-result.json byte-identical, sha256 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b. 32 of 32 (CONFIRMED) |
| 4 | earlier tests and new tests | test_check_corpus 20, test_wp2_pipeline 44, test_wp3_validation 24, test_wp4_ocr 31, test_wp5_measurement 10, test_wp6_hardening 17, all OK. discover: 146 tests, OK (CONFIRMED) |
| 5 | WP-5 command | exit 0. Record byte-identical, sha256 8f4adc138d0d023a872ee293743144488b02652588a47e3844b3b1993049a080 (CONFIRMED) |
| 6 | L03-1 top-level built-name plants P1, P2, P3 | new scan fails for each. Base old scans pass for each (CONFIRMED) |
| 7 | L03-1 subfolder plants P4, P5 | new scan fails for both. Base old scans pass for both (CONFIRMED) |
| 8 | L03-1 before and after | 0 of 5 to 5 of 5 brief plants (CONFIRMED) |
| 9 | L03-2 nested plants | new detector lists 3 of 3 by path. Base lists 0 of 3 (CONFIRMED) |
| 10 | L03-2 before and after, threshold_signals | 0 of 3 to 3 of 3. threshold_signals unchanged on the committed inputs (CONFIRMED) |
| 11 | L03-2 compared-field rule | rule stated above. Planted input lists records[3].total and records[4].quantity. Committed inputs list none (CONFIRMED) |
| 12 | can-fail (a), (b), (c) | each removal makes the plant pass or the signal disappear again (CONFIRMED) |
| 13 | ground-truth reads | grep for ground-truth or ground_truth in src/ finds none, 9 files. wp6_signals.py does not name the ground truth. The scan reads source text only (CONFIRMED) |
| 14 | rules 16 and 17 files | 0 protected paths changed. git diff --name-status lists only the new files (CONFIRMED) |
| 15 | no bar, floor, threshold, or routing threshold | the added lines with these words are prohibitions, field names threshold_signals, "routing_threshold": None, and the ast.FloorDiv operator. No value is set (OBSERVED) |
| 16 | limits | recorded below (CONFIRMED) |

Added lines: 689 before this return. Largest changed file: 20,126 bytes.

## Limits (acceptance 16)
- fake_ocr path. The fake OCR returns the invoice text as written.
- One fixed invoice layout (FU-L03-W2-2).
- The scan is a text guard, not a read guard. It does not catch every way to build a name.
- Scope B is not built.
- No bar and no routing threshold are set.

## Deviations
- WP6-DEV-1: the hardening plan says to change _detect_threshold_signals in tests/measure_wp5.py. The first Helium build did that. The change made the earlier test test_wp5_measurement.test_detect_threshold_signals_finite_and_skips_compare_fields fail, because it expects the old flat names and the old skip of numeric total. Rule 18 forbids an edit to that test. The seat restored measure_wp5.py unchanged and put the new detector in the new file tests/wp6_signals.py, which deliverable 3 allows. Before: measure_wp5.py changed, WP-5 test FAILED (failures=1). After: measure_wp5.py unchanged, all 146 tests OK (CONFIRMED). The plan is not edited.
- WP6-DEV-2: the plan reason sentence says that a string in a compared field that normally holds an integer "is listed". The detector lists finite numbers only. A string quantity is not listed (OBSERVED). This matches the plan sentence "A string amount is never listed, because a string is not a number".
- Process note: the box restarted at about 7:34 AM CT. Two later commits, the advisor round 1 fixes and a NIT fix, and some seat logs were lost. The seat redid the advisor round 1 fixes with Helium and reran the advisor rounds. The lost commits are not in the branch history. The budget log kept the spend of the lost runs.

## Possible workaround, for the reviewer
The new scan lives in a new test file, and the earlier scans stay as they were. So a plant still passes the three earlier scans on the head. The new scan catches it only when test_wp6_hardening.py runs. The brief allows a new test file (pick definition 2). A reviewer can ask whether the earlier scans should also be extended. The seat did not extend them, to keep rule 18 simple.

## Carried follow-ups
| Id | WP-6 action |
|---|---|
| WP4-INFO-2 | Pick L03-1. Addressed by the new scan. The earlier scans stay unchanged. HELD for the gate. |
| Signal detector limits | Pick L03-2. Addressed by the new detector in wp6_signals.py. The WP-5 detector in measure_wp5.py stays unchanged. HELD for the gate. |
| Can-fail timing | Optional note. The WP-5 can-fail proofs ran after the first scored record. In WP-6, the can-fail signals were written in the plan before the code. |
| Not-blind limit | Optional note. The WP-5 seat read the ground-truth labels before it wrote its predictions. |
| FU-L03-W2-2 | Not in scope. Open, carried. Recorded as a limit. |
| WP4-DEV-1 | Record only. The allow list adds run_wp4.py. The new scan keeps that allow list. |
| WP4-DEV-2 | Record only. No change. |
| WP4-INFO-3 | Record only. No change. |
| FU-L03-W2-1 | Record only. The ledger row uses meter_bucket api_usd_est. Each figure is an estimate. |
| FU-L03-W2-4 | Not in scope. CI does not run the Lab 03 checks. No .github/ edit. |

## Advisor review
gemini-4-neon, 3 passes on the final history. Pass 1 on e1c7d462: 1 HIGH, 2 MEDIUM, 3 LOW, and 1 LOW deviation note. The seat fixed the 6 code findings. Pass 2 on af7f51ef: 1 NIT, fixed. Pass 3 on f07da819: NO NEW FINDINGS. The harness has no effort setting, so Neon ran at default effort.

## Not attempted / UNTESTED
Scope B. Other invoice layouts. Real OCR. CI.

## Follow-ups
- The gate reviews the L03-2 compared-field rule.
- The gate decides whether WP4-INFO-2 is closed while the earlier scans stay unchanged.
- OPEN for Russell: the WP-6 spend cap, the measurement bars, the routing threshold, the Scope B pick, and the tier.

## Spend
Estimate before this return: $1.885104 of the $25 cap. gemini-4-helium 40 calls, gemini-4-neon 20 calls. This is an estimate, not an actual charge. The figures include the lost runs after the box restart.

## Verdict
HELD, pending the CodexBot second read and the Solutions Architecture gate.
