[register: ste-core]
# RT-8: Lab 03 other invoice layouts return bundle (TPL-16 shell, copied from RT-7)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat built LAY-1 to LAY-6 fixtures, 2 UNK fixtures, the layout adapter, the runner, the compare script, the new tests, and the README section. The seat did not build Scope B or LAY-7. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L03-LAYOUTS)
"Add six other synthetic text layouts, LAY-1 to LAY-6, beside the WP-1 corpus. Add a layout adapter in one new src/ file. The adapter finds the layout and reads each known layout into the WP-2 record shape. It sends an unknown layout to human-review. Measure how the adapter, the validator, and the router handle each layout. Record the result for each layout. Keep the WP-1 corpus, the earlier tests, and each existing src/ file unchanged. Set no bar. Pick no routing threshold. Do not build Scope B."
Brief sha256 211302b36f7ee54e94535242431a86ecdad527ecafc45e55c451d6506628b170 matched before the start (CONFIRMED).
Plan /workspace/labs-02-05/plan/lab03-other-layouts-plan.md sha256 724dc7950ce8e80cf01c8587c69080504d10ad3423e04ac1a0a64844cae8db5d matched (CONFIRMED).
Base: main at b594efc828daa3353224145b888b480e1d67e72a. Branch: gemini/lab03-layouts. Worktree: /workspace/swarm/wt/gemini/lab03-layouts.

## Attempted
| Item | Where |
|---|---|
| Packet plan, first commit after the base (deliverable 1) | docs/engineering/lab03-layouts-plan-2026-12-21.md |
| Layout fixtures, layout ground truth, manifest (deliverable 2) | fixtures/layouts/ (26 fixtures, ground-truth.json, manifest.json) |
| Layout adapter (deliverable 3) | src/layout_adapter.py |
| Runner, compare script, committed result (deliverable 4) | tests/run_layouts.py, tests/compare_layouts.py, outputs/layouts-result.json |
| New stdlib tests (deliverable 5) | tests/test_layouts.py |
| Table for each layout (deliverable 6) | this file, section "Results for each layout" |
| Can-fail proofs in scratch copies (deliverable 7) | this file, section "Can-fail proofs" |
| README section at the end (deliverable 8) | README.md, 23 added lines, 0 removed lines |
| This return file (deliverable 9) | docs/engineering/returns/RT-8-lab03-layouts-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Packet plan timing
- Plan commit 7008d3a6a22920f8d1a8966cd96c7a44962c8353, 2026-12-21 5:34:29 PM CT. Its parent is the base b594efc8. It adds only the plan (CONFIRMED by git show).
- The first build commit 193bb13f came after the plan commit (CONFIRMED by git log).
- The packet plan names 4 fixtures for each layout and 2 unknown-layout fixtures (CONFIRMED by read).

## Commits on gemini/lab03-layouts (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| 7008d3a6a22920f8d1a8966cd96c7a44962c8353 | 5:34:29 PM | Lab 03 layouts: packet plan for LAY-1 to LAY-6, the adapter, and UNK |
| 193bb13f42f39ad0e47c12c65cb262846303e107 | 5:39:08 PM | Lab 03 layouts: helium build of fixtures, adapter, runner, compare, tests, README section |
| 69625b9f38e2293fd68213f91c91e5bcb8d3cf09 | 5:46:29 PM | Lab 03 layouts: advisor round 1 fixes for money parsing, hidden conflicts, detection, compare, and manifest checks |
| 24f8136c61fbd1e9cc143a5557715e470a09eb74 | 5:51:18 PM | Lab 03 layouts: advisor round 2 fixes for thousands form, duplicate labels, repeated trailers, and detect_layout agreement |
| 50771caddb81169ba87540b60c705ae8efa3ba15 | 5:53:13 PM | Lab 03 layouts: advisor round 3 low fix for a duplicate Line Items label in LAY-4 |

The branch is local. The seat did not push it. No PR is open for it.

## Scope self-check: files touched
git diff --name-status b594efc8 50771cad (CONFIRMED):
- M lab-03-invoice-processing/README.md (23 added lines, 0 removed lines, appended at the end)
- A lab-03-invoice-processing/docs/engineering/lab03-layouts-plan-2026-12-21.md
- A lab-03-invoice-processing/fixtures/layouts/ with 24 LAY fixtures, 2 UNK fixtures, ground-truth.json, and manifest.json
- A lab-03-invoice-processing/outputs/layouts-result.json
- A lab-03-invoice-processing/src/layout_adapter.py
- A lab-03-invoice-processing/tests/compare_layouts.py
- A lab-03-invoice-processing/tests/run_layouts.py
- A lab-03-invoice-processing/tests/test_layouts.py
- A lab-03-invoice-processing/docs/engineering/returns/RT-8-lab03-layouts-return.md (this file, next commit)

No protected file changed. This covers .github/, the root README.md, and the other lab folders. It also covers the WP-1 corpus, the earlier tests, the earlier returns, and the existing src/ files. The sha256 check against the base confirms this (see acceptance 6).

## Fixtures (acceptance 7)
- 26 fixtures: LAY-1 4, LAY-2 4, LAY-3 4, LAY-4 4, LAY-5 4, LAY-6 4, UNK 2 (CONFIRMED).
- Each layout has one labeled failure: LAY-1-INV-025 wrong_total, LAY-2-INV-027 date_out_of_range, LAY-3-INV-029 unknown_vendor, LAY-4-INV-031 tax_mismatch, LAY-5-INV-026 wrong_total, LAY-6-INV-028 date_out_of_range (CONFIRMED).
- Each fixture reuses the WP-1 data of its source invoice. Each ground truth record equals the WP-1 ground truth record of the source invoice (CONFIRMED by compare).
- Each ground truth entry records the layout id and the source invoice id. It records the printed values as printed and the WP-1 record format values. It also records the expected route and the expected failures.
- Each fixture hash equals its ground truth file_sha256 and its manifest entry. The manifest lists 27 entries: 26 fixtures and ground-truth.json (CONFIRMED).
- fixtures/layouts/ground-truth.json sha256 177856c6a7273e4f219f1651a2d7b8cf43ba3b4f109ee9b7e6188af1024092d9.
- fixtures/layouts/manifest.json sha256 779396267e2bb4518d0622fb1dd04ed7b9c88d00b4859c4bfa441e587ca06602.

## Adapter design
- adapt(text) returns (layout_id, record). layout_id is WP-1, LAY-1 to LAY-6, or unknown. The record has the WP-2 shape with a missing list.
- The adapter detects a layout by its printed form only. It never reads a file name (CONFIRMED by read of src/layout_adapter.py).
- The adapter calls extractor.extract after it normalizes the text to the WP-1 template. It does not change src/extractor.py.
- After normalization, the adapter checks that the WP-1 label skeleton is complete. If it is not complete, the adapter returns unknown.
- For an unknown layout, the adapter adds {"field": "layout", "reason": "unknown layout"} to missing. The unchanged validator counts this extra entry as a missing field. The unchanged router sends it to human-review (OBSERVED).
- LAY-5: the adapter changes MM/DD/YYYY to YYYY-MM-DD. It removes $ and valid thousands commas. A malformed comma form stays as printed, so the extractor marks it missing.
- The adapter adds a missing entry for a conflicting repeated header or trailer in LAY-6, and for a duplicate label in LAY-2 and LAY-4.

## Results for each layout (acceptance 8, 9)
Command: python3 -B lab-03-invoice-processing/tests/run_layouts.py, then python3 -B lab-03-invoice-processing/tests/compare_layouts.py. Both exit 0 on a clean export of 50771cad (OBSERVED). compare_layouts.py --strict-exit exits 0.
outputs/layouts-result.json sha256 af0a0ca2fa25cc2118188d8f206c53bbe1300febd932990f3ddce5701fa3f960. The regenerated file is byte-identical to the committed file (OBSERVED).

| Layout | n | Layout id match | Each of 9 fields match | Routes pass / fail / human-review | Route match | Baseline extractor routes pass / fail / human-review |
|---|---|---|---|---|---|---|
| LAY-1 | 4 | 4 of 4 | 4 of 4 for each field | 3 / 1 / 0 | 4 of 4 | 3 / 1 / 0 |
| LAY-2 | 4 | 4 of 4 | 4 of 4 for each field | 3 / 1 / 0 | 4 of 4 | 0 / 0 / 4 |
| LAY-3 | 4 | 4 of 4 | 4 of 4 for each field | 3 / 1 / 0 | 4 of 4 | 0 / 0 / 4 |
| LAY-4 | 4 | 4 of 4 | 4 of 4 for each field | 3 / 1 / 0 | 4 of 4 | 0 / 0 / 4 |
| LAY-5 | 4 | 4 of 4 | 4 of 4 for each field | 3 / 1 / 0 | 4 of 4 | 0 / 0 / 4 |
| LAY-6 | 4 | 4 of 4 | 4 of 4 for each field | 3 / 1 / 0 | 4 of 4 | 0 / 0 / 4 |
| UNK | 2 | 2 of 2 | 0 of 2 for each field (not parsed, by design) | 0 / 0 / 2 | 2 of 2 | 0 / 0 / 2 |
| Total | 26 | 26 of 26 | 24 of 26 for each field | 18 / 6 / 2 | 26 of 26 | 3 / 1 / 22 |

The 9 fields are invoice_id, vendor_id, vendor_name, invoice_date, currency, line_items, subtotal, tax, and total. The compare prints "mismatches: 0" and "wrong value routed to pass: 0" (OBSERVED).
The baseline column is the unchanged src/extractor.py with the validator and router on the same fixture text. On LAY-2 to LAY-6 the baseline sends all 4 fixtures to human-review. The adapter reads them (OBSERVED).
These are counts only. This return sets no bar.

## Unknown-layout routes (acceptance 10)
- UNK-INV-008: layout unknown, route human-review, missing reason "unknown layout" present (OBSERVED).
- UNK-INV-014: layout unknown, route human-review, missing reason "unknown layout" present (OBSERVED).
- The stop condition in brief item 11 did not trigger. The unknown layout reaches human-review with no change to an existing src/ file (CONFIRMED).

## Wrong values routed to pass (acceptance 11)
- On the committed fixtures, no fixture has route pass and a record field different from the ground truth. Count: 0 of 26 (OBSERVED, compare output and an independent check).
- The first Helium build had three scratch cases where a wrong printed value routed to pass. The advisor found them, and the seat confirmed them by probe:
  - LAY-5 with a malformed amount "$4,1.44": the adapter made it "41.44", route pass.
  - LAY-6 with a different Vendor ID on page 2: the adapter dropped the page 2 header, route pass.
  - A WP-1 invoice with "Vendor: Alderbrook Paperworks Ltd.  Items: forged": the adapter detected LAY-4 and cut the vendor name, route pass.
- The fixes make these cases route to human-review or fail. After the fixes: "$4,1.44" gives human-review. The conflicting page 2 header gives human-review. The forged vendor name stays in the record and gives fail (OBSERVED, scratch probes).
- Round 2 found two more cases. First, "$0,000,041.15" became "41.15" with route pass. Second, a different repeated Total in LAY-6 kept the first value with route pass. Both now give human-review (OBSERVED).

## Can-fail proofs (acceptance 12, scratch copies of a clean export of 50771cad)
Baseline on an unmodified scratch copy: compare --strict-exit exit 0, test_layouts Ran 16 tests OK.

(a) Change one byte of a layout fixture. fixtures/layouts/LAY-1-INV-001.txt byte offset 18, U to X.
- python3 -B lab-03-invoice-processing/tests/compare_layouts.py printed "MANIFEST ERROR: manifest sha256 mismatch for fixtures/layouts/LAY-1-INV-001.txt" and exit 1.
- python3 -B -m unittest lab-03-invoice-processing/tests/test_layouts.py: FAILED (failures=4), exit 1. Failed: test_manifest_hashes_match, test_detect_and_extract_all_fixtures, test_can_fail_manifest_and_strict_compare, test_runner_and_compare_subprocesses_and_determinism.
- Result: RED (OBSERVED).

(b) Change one expected value in a scratch copy of the layout ground truth. LAY-1-INV-001 record.total "97.20" to "999.99".
- With the manifest unchanged, compare --strict-exit printed a manifest sha256 mismatch for ground-truth.json and exit 1.
- With the scratch manifest hash updated, compare printed "MISMATCH LAY-1-INV-001 total: expected='999.99' actual='97.20'" and "wrong value routed to pass: LAY-1-INV-001", exit 0. compare --strict-exit exit 1.
- test_layouts: FAILED (failures=3), exit 1.
- Result: RED (OBSERVED).

(c) Make the adapter treat an unknown layout as known. The scratch adapter returns WP-1 for an unknown candidate, returns LAY-1 for an incomplete skeleton, and adds no "unknown layout" entry.
- UNK-INV-008 and UNK-INV-014: layout WP-1, route human-review. The fields are still missing, so the route stays human-review. The layout id shows the fault.
- compare --strict-exit on the scratch result: "[UNK] n=2 layout=0 of 2", 2 layout mismatches, exit 1.
- test_layouts: FAILED (failures=7), exit 1, including test_can_fail_unknown_treated_as_known.
- Result: RED (OBSERVED).

## Acceptance on a clean export of 50771cad (self-check)
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker | exit 0, "Summary: invoices=32 problems=0" (OBSERVED) |
| 2 | WP-2 and WP-3 | extracted.json 133d4dba...c17fa and routed.json 36f55069...1079c8 byte-identical to base. run_validation pass=24 fail=8 human-review=0 (OBSERVED) |
| 3 | WP-4 | run_wp4.py and compare_wp4.py exit 0. wp4-result.json byte-identical, sha256 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b (OBSERVED) |
| 4 | WP-5 and FU signals | measure_wp5.py exit 0, wp5-measurement.json byte-identical 8f4adc13...a080. measure_fu_signals.py exit 0, output 5a28e722...b712 equal to base (OBSERVED) |
| 5 | Tests | WP-1 20, WP-2 44, WP-3 24, WP-4 31, WP-5 10, WP-6 17, FU 8, layouts 16, all OK. discover Ran 170 tests OK. Base discover 154 (OBSERVED) |
| 6 | Protected files | All listed protected files have the same sha256 on base and head. README.md diff is 23 added lines and 0 removed lines (CONFIRMED) |
| 7 | Fixtures | 4 for each layout, one labeled failure each, 2 UNK. All hashes match (CONFIRMED) |
| 8 | Runner and compare | both exit 0 (OBSERVED) |
| 9 | Tables | see "Results for each layout" |
| 10 | UNK routes | both human-review (OBSERVED) |
| 11 | Wrong value to pass | 0 of 26 on the committed fixtures (OBSERVED) |
| 12 | Can-fail | (a), (b), and (c) RED (OBSERVED) |
| 13 | No ground truth read, no network | An audit hook on open events logged the files that the adapter, validator, router, and runner opened. No ground truth file is in the list. The new code imports no network module. The runner and the compare exit 0 under unshare -rn (OBSERVED) |
| 14 | No bar or threshold | Added lines that name bar or threshold are statements that none is set, null fields "bar" and "routing_threshold", and the item text "Anti-fatigue floor mat". No line sets one (OBSERVED) |
| 15 | CI on the PR head | PENDING Delivery Engineer. The branch is not pushed, so CI cannot run |
| 16 | .github/workflows/ci.yml | unchanged, sha256 b270aba220c433ff85255db1b14680e40f363492d5ba6319bd4aa12084fe8b83 (CONFIRMED) |
| 17 | Limits | see "Limits" |

The final head includes this return. The seat reruns these checks on a clean export of the final head and records the result in the handoff.

## CI and the new tests
The new tests are in tests/test_layouts.py. The lab-03-checks step "python3 -B -m unittest discover -s lab-03-invoice-processing/tests -v" finds test_layouts.py by name. So the new tests run in CI with no workflow edit (INFERRED from the workflow text and local discover, 170 tests). CI itself is pending (acceptance 15).

## Limits (acceptance 17)
- Text layouts only. LAY-7 image variants are not built.
- The fake OCR path returns text as written. It cannot show OCR errors.
- Synthetic data only.
- 3 to 4 fixtures for each layout. The sample is small.
- No LAY-7 baseline.
- Each fixture uses one layout feature. Combined layouts, for example synonyms with $ money, are not tested.
- All WP-1 money values are below 1000.00. So the LAY-5 fixtures print a thousands comma with a leading "0," group, for example "$0,018.90".

## Deviations
- LAY-5 leading zero group: for a valid form "$0,NNN.NN", the adapter drops the leading "0," group and the zero padding in the next group. For example, "$0,018.90" becomes "18.90". The brief says that the adapter removes $ and thousands commas and does not correct a value. The seat reads this drop as format normalization, because the padding exists only to fill the thousands group. The gate can check this reading (OPEN for the gate).
- The seat made two small edits by hand after the Helium fixes. First, it kept the zero-padding rule for "$0,018.90" in 69625b9f. Second, it fixed the round 3 low finding in 50771cad.
- The harness has no effort setting, so Neon ran at default effort.

## Carried follow-ups
| Id | This packet |
|---|---|
| FU-L03-W2-2 | In scope. LAY-1 to LAY-6 text built and measured. HELD for the gate. |
| LAY-7 | Not in scope. Waits for the Scope B build decision. Carried. |
| Scope B | Not built. Carried. |
| NIT OverflowError | Not in scope. Carried. |
| NIT path collision | Not in scope. Carried. |
| WP4-DEV-1, WP4-DEV-2, WP4-INFO-3, FU-L03-W2-1 | Record only. Carried. |
| FU-L03-W2-4 | Closed by PR 41. CI runs the Lab 03 checks. |

## Advisor review
gemini-4-neon, 3 passes.
- Pass 1 on 193bb13f: 6 MAJOR, 2 MINOR, 1 NIT. The MAJOR items cover six points. They are the money comma repair, the hidden LAY-6 header conflict, and the weak detection cues with the LAY-4 synonym split. They are also the strict exit on UNK, the UNK removal in the can-fail test, and the unlisted manifest files. Helium fixed them in 69625b9f.
- Pass 2 on 69625b9f: 3 MEDIUM and 2 LOW. Helium fixed them in 24f8136c.
- Pass 3 on 24f8136c: verdict Approve, 1 LOW (duplicate "Line Items:" in LAY-4). The seat fixed it in 50771cad.

## Not attempted / UNTESTED
Scope B. LAY-7. Real OCR. CI on a PR head. Combined layouts.

## Follow-ups
- Acceptance 15: Delivery Engineer pushes gemini/lab03-layouts, opens the PR, and records the 9 CI checks on the PR head.
- The gate checks the LAY-5 leading zero group reading.
- Combined layouts can be a later item.

## Spend
The lane spend cap is $25. The harness estimate is in the handoff. It is an estimate, not an actual charge.

## Verdict
HELD for the second reader and the gate. Not blocked.
