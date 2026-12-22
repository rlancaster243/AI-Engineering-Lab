[register: ste-core]
# RT-9: Lab 03 layout adapter follow-up return bundle (TPL-16 shell, copied from RT-8)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat built the F1 note, the F2 fix, the F3 fix, and the new tests. The seat did not build Scope B or LAY-7. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L03-LAYOUTS-FU)
"Close the three MINOR follow-ups from the PR 42 gate in one small packet. Record the F1 LAY-5 leading zero group reading in an appended note in the Lab 03 README.md. Record it in RT-9 too. Make LAY-3 and LAY-5 flag a conflicting duplicate label and route human-review (F2). Make LAY-3 flag a line item after an inserted label line in the table and route human-review (F3). Add the new tests in one new test file. Keep every committed fixture, output, and earlier test unchanged. Set no bar. Pick no routing threshold."
Brief sha256 d4864efbc54d1af9a3b05f9b5996359c96adbecc7cfd044b433c66fd1ddb7b75 matched before the start (CONFIRMED).
Base: main at decf057797390f1067b5d189bb0c8e7b81cbdd59. Branch: gemini/lab03-layouts-fu. Worktree: /workspace/swarm/wt/gemini/lab03-layouts-fu.

## Attempted
| Item | Where |
|---|---|
| Packet plan, first commit after the base (deliverable 1) | docs/engineering/lab03-layouts-fu-plan-2026-12-21.md |
| F2 and F3 changes (deliverable 2) | src/layout_adapter.py |
| New stdlib tests (deliverable 3) | tests/test_layouts_fu.py |
| Appended F1 note (deliverable 4) | README.md, 4 added lines, 0 removed lines |
| Can-fail proofs in scratch copies (deliverable 5) | this file, section "Can-fail proofs" |
| This return file (deliverable 6) | docs/engineering/returns/RT-9-lab03-layouts-fu-return.md |
| Evidence files | docs/engineering/returns/evidence-layouts-fu/ |
| Handoff Manifest (deliverable 7) | /workspace/handoffs/L03-LAYOUTS-FU/ |

All paths in the table are relative to lab-03-invoice-processing/, except the manifest path.

## Packet plan timing
- Plan commit 7a27459fccc97e340c79cfbce476fda94cbdbdfd, 2026-12-21 9:37:58 PM CT. Its parent is the base decf0577. It adds only the plan (CONFIRMED by git show).
- The first build commit ea3f3a54 came after the plan commit (CONFIRMED by git log).
- The plan records the base probe results, the F2 choice, and the F3 label coverage (CONFIRMED by read).

## Commits on gemini/lab03-layouts-fu (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| 7a27459fccc97e340c79cfbce476fda94cbdbdfd | 9:37:58 PM | Lab 03 layouts follow-up: packet plan for F1 note, F2 duplicate labels, F3 item after label line, and tests |
| ea3f3a547901ec1025480b9bcbc10405857ab0ef | 9:39:38 PM | Lab 03 layouts follow-up: helium build of F2 duplicate labels, F3 item after label line, F1 README note, and tests |
| 9fc94001e4a2fdf78cb85e6e43e92fb7b706f9fa | 9:43:36 PM | Lab 03 layouts follow-up: advisor round 1 fixes, direct layout assertion and edge tests |

The branch is local. The seat did not push it. No PR is open for it.

## Scope self-check: files touched
git diff --name-status decf0577 9fc94001 (CONFIRMED):
- M lab-03-invoice-processing/README.md (4 added lines, 0 removed lines, appended at the end)
- A lab-03-invoice-processing/docs/engineering/lab03-layouts-fu-plan-2026-12-21.md
- M lab-03-invoice-processing/src/layout_adapter.py (29 added lines, 3 removed lines)
- A lab-03-invoice-processing/tests/test_layouts_fu.py
- This return and its evidence files come in the next commit.

No protected file changed. The sha256 check covers 899 files on the base. It finds 0 different files (CONFIRMED, evidence protected-sha256.txt). This covers .github/, the root README.md, and the other lab folders. It also covers the WP-1 corpus, the earlier tests, RT-1 to RT-8, fixtures/layouts/, fixtures/manifest.json, outputs/, and each other existing src/ file.

## F1 reading (acceptance 18)
The appended README.md note and this section record the same reading.
- _clean_money turns "$0,018.90" into "18.90". It keeps "$0018.90" as "0018.90" (OBSERVED on the base and the head).
- The L03-LAYOUTS packet plan line 23 says that the adapter keeps the digits as printed. That reading gives 0018.90 (CONFIRMED by read).
- Brief L03-LAYOUTS item 9 asks for the WP-1 record format. The layout ground truth records 18.90 (CONFIRMED by read).
- The PA gate accepts 18.90 as format normalization (CONFIRMED by read of the gate).
- The code does not change. The _clean_money source lines are equal on the base and the head, 16 lines each (CONFIRMED).
- The head gives "$0,018.90" -> "18.90", "$0,112.00" -> "112.00", and "$0018.90" -> "0018.90", the same as the base (OBSERVED).

## F2 and F3 design
- F2 choice: LAY-3 and LAY-5 flag each repeat of a canonical WP-1 label, with the same value or a different value. This is the LAY-2 and LAY-4 behavior. The new helper _duplicate_label_entries adds {"field": ..., "reason": "duplicate label"} for the second and each later line of a label. It reads the stripped line start.
- F3: in _normalize_lay3, when the table stops at a WP-1 label line other than "Subtotal:", the check reads the following lines up to "Subtotal:". Each non-empty line there that does not start with a WP-1 label adds {"field": "line_items", "reason": "line item after label line"}.
- F3 label coverage: the canonical WP-1 labels "Invoice ID:", "Vendor ID:", "Vendor:", "Invoice Date:", "Currency:", "Line Items:", "Tax:", and "Total:". This includes "Currency: XXX".
- The normalized lines do not change. So each committed fixture keeps its record.
- LAY-1, src/extractor.py, LAY-2, LAY-4, LAY-6, and _clean_money stay unchanged.

## F2 and F3 probe results (acceptance 11, 12)
The probes use scratch text. Script: evidence-layouts-fu/probes_fu.py. Full logs: evidence-layouts-fu/acceptance-9fc94001.txt.

| Probe | Base decf0577 | Head 9fc94001 |
|---|---|---|
| F2 LAY-3 + "Total: 999.99" | LAY-3, pass, keeps 145.88 | LAY-3, human-review, "duplicate label" |
| F2 LAY-3 + "Vendor ID: V-999" | LAY-3, pass, keeps V-003 | LAY-3, human-review, "duplicate label" |
| F2 LAY-5 + "Total: 999.99" | LAY-5, pass, keeps 186.24 | LAY-5, human-review, "duplicate label" |
| F2 LAY-5 + "Vendor ID: V-999" | LAY-5, pass, keeps V-005 | LAY-5, human-review, "duplicate label" |
| F2 LAY-3, LAY-5 + same "Total:" line | pass | human-review, "duplicate label" |
| F2 LAY-1 + "Total: 999.99" or "Vendor ID: V-999" | LAY-1, pass | LAY-1, pass |
| F2 LAY-2, LAY-4 + either line | human-review, "duplicate label" | human-review, "duplicate label" |
| F2 LAY-6 + either line | human-review, conflict entry | human-review, conflict entry |
| F3 extra item only | 4 items, fail | 4 items, fail |
| F3 "Currency: XXX" + extra item | 3 items, pass | 3 items, human-review |
| F3 "Currency: USD", "Vendor: Other Co.", "Invoice ID: INV-999", "Vendor ID: V-999", "Invoice Date: 2030-01-01" + extra item | 3 items, pass | 3 items, human-review |
| F3 "Total: 999.99" or "Tax: 1.00" + extra item | 3 items, fail | 3 items, human-review |
| F3 "Line Items:" + extra item | unknown, human-review | unknown, human-review |
| F3 lowercase "currency: XXX" or synonym "Sub-total: 1.00" + extra item | unknown, human-review | unknown, human-review |

Each F2 probe on LAY-3 and LAY-5 routes human-review on the head. Each F2 probe on LAY-1 keeps route pass. The F3 probe routes human-review, not pass (OBSERVED).
Each F2 probe still detects LAY-3 or LAY-5 (OBSERVED).

Edge probes on the head (evidence-layouts-fu/edges_fu.py): indented duplicates, mid-text duplicates, and CRLF endings route human-review on LAY-3 and LAY-5. An inserted "Currency: XXX" with no item after it routes human-review through the duplicate entry. None of the edge probes routes pass on the head (OBSERVED).

## Can-fail proofs (acceptance 13, scratch copies)
Script: evidence-layouts-fu/canfail_fu.sh. Log: evidence-layouts-fu/canfail-9fc94001.txt.
- (a) RED: the seat put the base src/layout_adapter.py from decf0577 (sha256 8e639fd2...7995) in a scratch copy of the head 9fc94001, with the head tests.
  - Command: python3 -B probes_fu.py lab-03-invoice-processing. The F2 probes on LAY-3 and LAY-5 route pass. The F3 "Currency: XXX" probe routes pass.
  - Command: python3 -B -m unittest -v lab-03-invoice-processing/tests/test_layouts_fu.py. Result: Ran 16 tests, FAILED (failures=9), exit 1. RED.
  - Command: python3 -B -m unittest discover -s lab-03-invoice-processing/tests. Result: Ran 186 tests, FAILED (failures=9), exit 1.
  - The earlier test_layouts.py stays OK with 16 tests on the base adapter.
- (b) GREEN: the head 9fc94001, unmodified.
  - The same probes route human-review.
  - test_layouts_fu: Ran 16 tests, OK, exit 0. GREEN.
  - discover: Ran 186 tests, OK, exit 0.

## Acceptance on a clean export of 9fc94001 (self-check)
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker | exit 0, "Summary: invoices=32 problems=0" (OBSERVED) |
| 2 | WP-2 and WP-3 | extracted.json 133d4dba...c17fa and routed.json 36f55069...1079c8 byte-identical to base. run_validation pass=24 fail=8 human-review=0 (OBSERVED) |
| 3 | WP-4 | run_wp4.py and compare_wp4.py exit 0. wp4-result.json byte-identical, sha256 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b (OBSERVED) |
| 4 | WP-5 and FU signals | measure_wp5.py exit 0, wp5-measurement.json byte-identical 8f4adc13...a080. measure_fu_signals.py exit 0, output 5a28e722...b712 equal to base (OBSERVED) |
| 5 | Tests | WP-1 20, WP-2 44, WP-3 24, WP-4 31, WP-5 10, WP-6 17, FU 8, layouts 16, layouts follow-up 16, all OK. discover Ran 186 tests OK, from the root and from the lab folder. Base discover 170 (OBSERVED) |
| 6 | Runner and compare | run_layouts.py and compare_layouts.py exit 0. --strict-exit exits 0. layouts-result.json af0a0ca2...f960, equal to the committed file (OBSERVED) |
| 7 | Packet plan first | 7a27459f is the first commit after the base. It adds only the plan (CONFIRMED) |
| 8 | Protected files | 899 files checked, 0 different. See the scope self-check (CONFIRMED) |
| 9 | README | 4 added lines, 0 removed lines. The first 135 lines equal the base (CONFIRMED) |
| 10 | _clean_money | source lines equal the base. Same results for the three inputs (CONFIRMED) |
| 11 | F2 probes | see the probe table (OBSERVED) |
| 12 | F3 probe | human-review (OBSERVED) |
| 13 | Can-fail | (a) RED, (b) GREEN (OBSERVED) |
| 14 | No ground truth read, no network | An audit hook logged the files that the adapter, validator, router, and runner opened, with the probes. No ground truth file is in the list. 0 socket events. No network import in layout_adapter.py or test_layouts_fu.py. The runner, the compare, and discover exit 0 under unshare -rn (OBSERVED) |
| 15 | No bar or threshold | One added line names these words: the plan line "This plan sets no bar, floor, threshold, or routing threshold." No line sets one (OBSERVED) |
| 16 | CI on the PR head | PENDING Delivery Engineer. The branch is not pushed, so CI cannot run |
| 17 | .github/workflows/ci.yml | unchanged, sha256 b270aba220c433ff85255db1b14680e40f363492d5ba6319bd4aa12084fe8b83 (CONFIRMED) |
| 18 | F1 reading | in the appended README.md note and in this return (CONFIRMED) |
| 19 | Limits | see "Limits" |

The final head includes this return. The seat reruns these checks on a clean export of the final head and records the result in the handoff.

## CI and the new tests
The new tests are in tests/test_layouts_fu.py. The lab-03-checks step "python3 -B -m unittest discover -s lab-03-invoice-processing/tests -v" finds test_layouts_fu.py by name. The local verbose discover lists 16 test_layouts_fu lines. So the new tests run in CI with no workflow edit (INFERRED from the workflow text and local discover). CI itself is pending (acceptance 16).

## Limits (acceptance 19)
- The probes use scratch text. They change no committed fixture.
- The committed fixtures hold no duplicate label and no inserted label line.
- Text layouts only. The fake OCR path returns text as written.
- Synthetic data only.
- Lowercase labels and synonyms change detection to LAY-2 or unknown at the base. Those paths already route human-review. The F3 check does not change them.
- LAY-6 ignores an indented conflicting label (F4). This packet does not change LAY-6.

## Deviations
- None in scope. The seat made no hand edit to the Helium output.

## Carried follow-ups
| Id | This packet |
|---|---|
| F1 | In scope. Doc note appended to README.md and recorded here. No code change. HELD for the gate. |
| F2 | In scope. LAY-3 and LAY-5 flag each repeated label. HELD for the gate. |
| F3 | In scope. LAY-3 flags an item after an inserted label line. HELD for the gate. |
| F2 on LAY-1 | Not in scope. LAY-1 keeps the base WP-1 behavior and routes pass. Carried. |
| F4 | Not in scope. Carried. |
| F5 | Not in scope. Carried. |
| F6 | Not in scope. Carried. |
| LAY-7, Scope B | Not in scope. The Scope B plan is a separate track. Carried. |
| NIT OverflowError, NIT path collision, WP4-DEV-1, WP4-DEV-2, WP4-INFO-3, FU-L03-W2-1 | Record only. Carried. |

## Advisor review
gemini-4-neon, 2 passes. Log: evidence-layouts-fu/advisor-reviews.txt.
- Pass 1 on ea3f3a54: verdict Approve, 1 NIT and 1 LOW, both on the new test file. The NIT is a redundant assertion. The LOW asks for edge tests. Helium fixed both in 9fc94001.
- Pass 2 on 9fc94001: verdict Approve, no findings.

## Not attempted / UNTESTED
Scope B. LAY-7. Real OCR. CI on a PR head. Combined layouts.

## Follow-ups
- Acceptance 16: Delivery Engineer pushes gemini/lab03-layouts-fu, opens the PR, and records the CI checks on the PR head.
- The gate checks the F2 choice to flag each repeat.

## Spend
The lane spend cap is $25. The harness estimate is in the handoff. It is an estimate, not an actual charge.

## Verdict
HELD for the second reader and the gate. Not blocked.
