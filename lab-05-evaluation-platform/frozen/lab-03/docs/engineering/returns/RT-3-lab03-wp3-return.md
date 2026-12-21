[register: ste-core]
# RT-3: Lab 03 WP-3 return bundle (TPL-16 shell, copied from Lab 01 and RT-2)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat did not start WP-4, WP-5 or WP-6. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W3-L03-WP3)
"Build the Lab 03 validation and router failure cases on the merged WP-2 extraction pipeline. Keep the fake OCR. Do not swap in a real OCR service. Do not start WP-4, WP-5, or WP-6."
Brief sha256 0ce0dd8f20cf9dd304d35e85913a36fb8ce2e7887d4ab6b919fb96428d7cbec5 matched before the start (CONFIRMED).
Plan sha256 44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2 matched (CONFIRMED).
Base: main at 9fc4b10069e13572903ad561a3ef480bf1bfe7ed. Branch: gemini/lab03-wp3. Worktree: /workspace/swarm/wt/gemini/lab03-wp3.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, first commit after the base (deliverable 1) | docs/engineering/wp3-preregistration.md |
| Validator, rules V0 to V5, missing or unparseable field fails with a reason (deliverables 2-4) | src/validator.py |
| Router, pass / fail / human-review, field and reason on every record (deliverables 5-6) | src/router.py |
| Failure cases FC-01 to FC-08 in a new file (deliverable 7) | cases/wp3-failure-cases.json |
| One command for the 32 invoices and the cases (deliverable 9) | src/run_validation.py |
| Routed records | outputs/routed.json |
| Comparison script, counts only (deliverable 8) | tests/compare_validation.py |
| Unit tests (deliverable 10) | tests/test_wp3_validation.py |
| WP-2 isolation test scoped to the WP-2 source files (deviation WP3-DEV-1) | tests/test_wp2_pipeline.py |
| README section for WP-3 | README.md |
| This return file | docs/engineering/returns/RT-3-lab03-wp3-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Pre-registration timing
- Pre-registration commit: 2879230eae304d33ca4c0fa650286953a1429cb7, committed 2026-12-20 3:45:07 PM CT. Its parent is the base 9fc4b100 (CONFIRMED by git log). It changes only docs/engineering/wp3-preregistration.md (CONFIRMED by git diff).
- The first build prompt was written at 3:45:19 PM CT. Build run 1 (gemini-4-helium) ended at 3:46:16 PM CT and wrote no file. Build run 2 started at 3:46:23 PM CT (OBSERVED, file mtimes).
- The first routed output outputs/routed.json was written at 3:47:50 PM CT, inside build run 2 (OBSERVED, file birth time). This is the first scored run.
- The pre-registration file did not change after 2879230e (CONFIRMED by git diff).

## Commits on gemini/lab03-wp3
| Commit | Time (CT) | Content |
|---|---|---|
| 2879230e | 3:45:07 PM | Pre-registration |
| 21ca7e57 | 3:49:15 PM | Validator, router, cases, one command, comparison, unit tests, README section, WP-2 test scope |
| b2634a0e | 3:52:50 PM | Review fixes from advisor pass 1 |
| 0c330c8c | 3:56:46 PM | Review fixes from advisor pass 2 |
| (this commit) | see git log | This return file |

## Observed (OBSERVED, run on the shared box, 2026-12-20 CT, on a clean export)
Clean export: git archive 0c330c8c592e2d6beafe9485e95b605d2921d4e4 | tar -x -C /workspace/swarm/wt/gemini/lab03-wp3-seat/scratch-clean-pre, before this return file. The final clean export of the head that includes this return file is recorded in the Handoff Manifest and in the report to Mesh. The return file is not read by any acceptance check.

~~~
== A1 WP-1 checker ==
$ python3 lab-03-invoice-processing/tests/check_corpus.py
Summary: invoices=32 problems=0
exit=0

== A2 WP-2 pipeline, schema check, comparison and unit tests ==
$ python3 lab-03-invoice-processing/src/run_pipeline.py
pipeline: invoices=32 records=32 missing_fields=0
exit=0
regenerated extracted.json equals committed: yes
$ python3 lab-03-invoice-processing/tests/check_extracted.py
Summary: records=32 problems=0
exit=0
$ python3 lab-03-invoice-processing/tests/compare_extracted.py
records_all_fields_match=32 of 32
exit=0
$ python3 -m unittest lab-03-invoice-processing/tests/test_wp2_pipeline.py
Ran 44 tests in 0.016s
OK
exit=0
$ python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py
Ran 20 tests in 0.880s
OK
exit=0

== A3 one command: validation and routing ==
$ python3 lab-03-invoice-processing/src/run_validation.py
validation: invoices=32 pass=24 fail=8 human-review=0 cases=8
exit=0
regenerated routed.json equals committed: yes

== A4 every routed record names route, field, reason ==
routed records checked=40 invoices=32 cases=8 records_missing_route_field_or_reason=0 ids=none
exit=0

== A5 comparison script ==
$ python3 lab-03-invoice-processing/tests/compare_validation.py
invoices=32 validation_match=32 route_match=32 failure_list_match=32
mismatch_invoice_ids: none
cases=8 case_match=8
mismatch_case_ids: none
exit=0

== A6 WP-3 unit tests ==
$ python3 -m unittest lab-03-invoice-processing/tests/test_wp3_validation.py
Ran 24 tests in 0.010s
OK
exit=0
~~~

## Validation and routing counts (acceptance 5)
| Count | Value | Of |
|---|---|---|
| Invoices routed pass | 24 | 32 |
| Invoices routed fail | 8 | 32 |
| Invoices routed human-review | 0 | 32 |
| Validation result matches expected_validation | 32 | 32 |
| Route matches expected_validation | 32 | 32 |
| Failure list matches expected_failures | 32 | 32 |
| New cases match their labels | 8 | 8 |

Invoice ids with a mismatch: none (OBSERVED).
The 8 labeled invoices route to fail with the labeled type (OBSERVED). INV-025 and INV-026 are wrong_total. INV-027 and INV-028 are date_out_of_range. INV-029 and INV-030 are unknown_vendor. INV-031 and INV-032 are tax_mismatch.
The new cases: FC-01 wrong_total, FC-02 date_out_of_range, FC-03 unknown_vendor and FC-04 tax_mismatch route to fail. FC-05 missing total, FC-06 unparseable date, FC-07 missing line amount and FC-08 missing subtotal with a date out of range route to human-review (OBSERVED).
The comparison sets no bar. These counts are not a pass rate claim against a bar.
The validator and the router rules did not change to force a match. The review fixes after the first scored run did not change outputs/routed.json, which is byte-identical across 21ca7e57, b2634a0e and 0c330c8c (CONFIRMED by cmp).

## Can-fail proof (acceptance 7)
Scratch copy: git archive 0c330c8c | tar -x -C /workspace/swarm/wt/gemini/lab03-wp3-seat/scratch-canfail. The seat disabled the total rule. It added "return []" as the first line of check_total in src/validator.py.
~~~
== baseline ==
validation: invoices=32 pass=24 fail=8 human-review=0 cases=8
invoices=32 validation_match=32 route_match=32 failure_list_match=32
mismatch_invoice_ids: none

== total rule disabled ==
$ python3 lab-03-invoice-processing/src/run_validation.py
validation: invoices=32 pass=26 fail=6 human-review=0 cases=8
exit=0
$ python3 lab-03-invoice-processing/tests/compare_validation.py
invoices=32 validation_match=30 route_match=30 failure_list_match=30
mismatch_invoice_ids: INV-025, INV-026
cases=8 case_match=7
mismatch_case_ids: FC-01
exit=0
INV-025 pass []
INV-026 pass []

$ python3 -m unittest lab-03-invoice-processing/tests/test_wp3_validation.py
AssertionError: Lists differ: [] != [('total', 'wrong_total')]
Ran 24 tests in 0.010s
FAILED (failures=1)
exit=1
~~~
The comparison script reports INV-025 and INV-026 as mismatches. The unit test test_v2_wrong_total fails. The comparison script exits 0 on a mismatch by design, because a mismatch is a recorded result (OBSERVED).

## WP-1 files unchanged (acceptance 8)
~~~
$ git diff --name-only 9fc4b100 HEAD
lab-03-invoice-processing/README.md
lab-03-invoice-processing/cases/wp3-failure-cases.json
lab-03-invoice-processing/docs/engineering/wp3-preregistration.md
lab-03-invoice-processing/outputs/routed.json
lab-03-invoice-processing/src/router.py
lab-03-invoice-processing/src/run_validation.py
lab-03-invoice-processing/src/validator.py
lab-03-invoice-processing/tests/compare_validation.py
lab-03-invoice-processing/tests/test_wp2_pipeline.py
lab-03-invoice-processing/tests/test_wp3_validation.py
~~~
The list above is before this return file. This return file adds docs/engineering/returns/RT-3-lab03-wp3-return.md.
No protected path changed (CONFIRMED, protected-path diff is empty). The protected paths are the WP-1 corpus, tests/ground-truth.json, the golden subset files, tests/check_corpus.py and tests/test_check_corpus.py. They also include the WP-2 return file, other lab folders, the root README.md and .github/.

## Acceptance summary
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker exits 0 on a clean export | OBSERVED, exit 0 |
| 2 | WP-2 pipeline, schema check and WP-2 unit tests pass | OBSERVED, exit 0. WP-2 unit tests 44 of 44 after deviation WP3-DEV-1 |
| 3 | One command runs validation and routing on 32 invoices and exits 0 | OBSERVED, exit 0, 32 invoices and 8 cases |
| 4 | Each routed record names a route, a field and a reason | OBSERVED, 40 of 40 |
| 5 | Comparison records counts and mismatch ids | OBSERVED, 32 of 32, no mismatch ids |
| 6 | WP-3 unit tests pass | OBSERVED, 24 of 24 |
| 7 | Can-fail proof | OBSERVED, INV-025 and INV-026 reported, unit test exit 1 |
| 8 | WP-1 files unchanged | CONFIRMED |
| 9 | No measurement bar or routing threshold | CONFIRMED by review of the diff |
| 10 | No real OCR service | CONFIRMED, src/ imports stdlib only |

Clean checkout rule: outputs/routed.json and cases/wp3-failure-cases.json are committed. The acceptance checks read only committed files (CONFIRMED).

## Review passes
- Seat review 1 of the Helium output: the rules matched the pre-registration. One WP-2 unit test failed, because it scans every src/*.py file for the vendor registry name. See WP3-DEV-1.
- Neon advisor review 1 (gemini-4-neon): 3 MEDIUM, 3 LOW.
  - MEDIUM, V5 tax rule ran when the vendor name did not match the registry name: CONFIRMED by reading the code and the WP-1 checker. Fixed.
  - MEDIUM, comparison script treated a missing failures list as empty, ignored duplicate ids, and could crash on malformed input: CONFIRMED by reading the code. Fixed.
  - MEDIUM, unit test coverage gaps: CONFIRMED. The seat added 12 tests.
  - LOW, oversized money or quantity could crash Decimal rounding: CONFIRMED by reading the code. Fixed with bounds and wide precision.
  - LOW, dead guard in the quantity check: CONFIRMED. Fixed.
  - LOW, the scoped WP-2 test could skip a missing WP-2 file: CONFIRMED. Fixed.
- Neon advisor review 2 (gemini-4-neon): pass 1 fixes correct. 1 MEDIUM, 2 LOW new.
  - MEDIUM, the multiplication ran outside the wide precision: CONFIRMED by reading the code. Fixed.
  - LOW, load_registry accepted a huge-exponent or negative tax rate and duplicate vendor ids. A rate "1e100" crashed the tax rule: CONFIRMED by probe. Fixed.
  - LOW, one test did not check the field order within one rule: CONFIRMED. Fixed.
- Neon advisor review 3 (gemini-4-neon): pass 2 fixes correct. No new findings (OBSERVED).

## Carried follow-ups
| Id | WP-3 scope? | What WP-3 did |
|---|---|---|
| FU-L03-W2-1 | No | WP-3 did not change old ledger rows. The WP-3 ledger row labels the estimate as an estimate. |
| FU-L03-W2-2 | No | Carried. WP-3 did not add other layouts. |
| FU-L03-W2-3 | Yes | WP-3 builds the arithmetic and business validation in src/validator.py. tests/check_extracted.py is unchanged and stays a structure check. |
| FU-L03-W2-4 | No | Carried. WP-3 did not edit .github/. Delivery Engineer adds CI in a separate packet. |

## Deviations
- WP3-DEV-1: the WP-2 unit test test_all_src_files_do_not_read_reference_files in tests/test_wp2_pipeline.py scanned every src/*.py file. It failed on the WP-3 files. The WP-3 validator reads the vendor registry and the date range by design. The seat limited the test to the three WP-2 source files: extractor.py, fake_ocr.py and run_pipeline.py. The test still fails if a WP-2 file names a reference file or if a WP-2 file is missing. WP-2 behavior did not change (CONFIRMED, extracted.json unchanged).

## Scope self-check
Files written in the repo, all under lab-03-invoice-processing/:
README.md (WP-3 section added), cases/wp3-failure-cases.json, docs/engineering/wp3-preregistration.md, docs/engineering/returns/RT-3-lab03-wp3-return.md, outputs/routed.json, src/router.py, src/run_validation.py, src/validator.py, tests/compare_validation.py, tests/test_wp2_pipeline.py (WP3-DEV-1), tests/test_wp3_validation.py.
Nothing was pushed. No PR was opened. No work went to HermesBot.

## Class B decisions (one line each, with default)
- Total rule: total equals subtotal plus tax, exact Decimal equality. Line arithmetic is a separate finding line_arithmetic.
- Human-review rule: a missing or unparseable field routes to human-review. No numeric threshold.
- Case format: new extracted-style records in cases/wp3-failure-cases.json, not new invoice text files.
- Output path: outputs/routed.json, committed, because the comparison reads it.

## Verified
The checks are self-checks. The corpus has a fixed layout. The results do not show behavior on other layouts or on real OCR output.

## Not attempted / UNTESTED
- Other invoice layouts and real OCR output.
- Any measurement bar or routing threshold. These are Russell's open decision.
- CI on the head. The branch is not pushed. Delivery Engineer pushes.

## Follow-ups
- CodexBot second-reader review of the Handoff Manifest.
- Delivery Engineer push and PR, when Mesh directs it.
- Solutions Architecture gate on a clean export of the head.
- FU-L03-W2-1, FU-L03-W2-2 and FU-L03-W2-4 stay open.

## Spend
See the final report and the cost-ledger row. All cost figures are estimates, not actual charges.
