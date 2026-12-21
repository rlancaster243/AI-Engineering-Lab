[register: ste-core]
# RT-4: Lab 03 WP-4 return bundle, Scope A (TPL-16 shell, copied from Lab 01 and RT-3)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat built Scope A only. The seat did not build Scope B, WP-5 or WP-6. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W4-L03-WP4)
"Build the Lab 03 WP-4 real dependency swap. Replace the fake OCR with a real OCR path or a structured-output path." The brief then says: "This brief issues Scope A only."
"Scope A, adapter layer first. Build this before the dependency pick."
Brief sha256 0f215c51cb854413797ad9f1dd7c0b8397b0158213ae70b90648aeda69b9b5d9 matched before the start (CONFIRMED).
Plan sha256 44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2 matched (CONFIRMED). The plan was read as data.
Base: main at 0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1. Branch: gemini/lab03-wp4. Worktree: /workspace/swarm/wt/gemini/lab03-wp4.
Setup note: the plain git fetch origin in the clone failed with "could not read Username". The seat ran git fetch origin again with the gh credential helper for that one command, and did not change the git config. After that, the base existed (OBSERVED).

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, first commit after the base (deliverable 1) | docs/engineering/wp4-preregistration.md |
| OCR adapter interface and result schema, fake OCR implements it, errors return a reason (deliverable 2) | src/ocr_adapter.py |
| Adapter selector, default fake_ocr, env LAB03_OCR_ADAPTER, flag --adapter (deliverable 3) | src/ocr_adapter.py, src/run_wp4.py |
| Contract tests for each OCR adapter (deliverable 4) | tests/ocr_contract.py, tests/test_wp4_ocr.py |
| Image fixture step, stdlib PNG, sha256 manifest (deliverable 5, Scope A) | src/render_fixtures.py, fixtures/manifest.json, .gitignore |
| WP3-DEV-1: scan test scans every src/*.py file with an allow list (deliverable 8) | tests/test_wp2_pipeline.py |
| Comparison script, counts only (deliverable 9) | tests/compare_wp4.py |
| One command: selected OCR path, extraction, validation, routing (deliverable 10) | src/run_wp4.py |
| WP-4 result | outputs/wp4-result.json |
| Unit tests (deliverable 11) | tests/test_wp4_ocr.py |
| README section for WP-4 | README.md |
| This return file | docs/engineering/returns/RT-4-lab03-wp4-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Scope B items skipped
- Deliverable 5, "Scope B: local images of the 32 invoices, or PDF files, as the input of the real path." Skipped. The Scope A manifest and renderer exist. The images are fixtures, not the input of a real path.
- Deliverable 6, "Scope B: the picked OCR or structured-output adapter behind the interface." Skipped. No real adapter is added.
- Acceptance 7, "Scope B only: the return lists the field, validation, and route counts for the real path." Skipped. There is no real path.
- The Scope B full swap in "Build scope". Skipped.
- The dependency pick stays OPEN for Russell (OPEN).

## Other skipped item
- Deliverable 7, FU-L03-W2-2 other invoice layouts: "only if the issued brief allows it". The issued brief does not allow it. Skipped. The WP-1 corpus is unchanged.

## Pre-registration timing
- Pre-registration commit: 37cf26685835653f77956e780ea716ea2ffba3a2, committed 2026-12-20 11:56:49 PM CT. Its parent is the base 0d5ae22f (CONFIRMED by git log). It changes only docs/engineering/wp4-preregistration.md (CONFIRMED by git diff).
- The first build run (gemini-4-helium) started at 11:57:08 PM CT (OBSERVED, seat log).
- The first fixture manifest fixtures/manifest.json was written at 11:58:53 PM CT. The first WP-4 result outputs/wp4-result.json was written at 11:58:57 PM CT (OBSERVED, file birth times). This is the first scored run.
- The pre-registration file did not change after 37cf2668 (CONFIRMED by git diff).

## Commits on gemini/lab03-wp4
| Commit | Time (CT) | Content |
|---|---|---|
| 37cf2668 | 2026-12-20 11:56:49 PM | Pre-registration |
| 46e09e53 | 2026-12-21 12:00:58 AM | Adapter layer, selector, fixture renderer and manifest, contract tests, WP-4 command, comparison, unit tests, WP3-DEV-1 scan |
| 62156c1e | 2026-12-21 12:08:20 AM | Review fixes from advisor pass 1 |
| ceeda58a | 2026-12-21 12:14:37 AM | Review fixes from advisor pass 2 |
| e896c363 | 2026-12-21 12:19:14 AM | Review fixes from advisor pass 3 (tests only) |
| ebc0882 | 2026-12-21 12:22:10 AM | README section for WP-4 |
| (this commit) | see git log | This return file |

## Observed (OBSERVED, run on the shared box, 2026-12-21 CT, on a clean export)
Clean export: git archive ebc0882 | tar -x -C /workspace/swarm/wt/gemini/lab03-wp4-seat/scratch-clean-ebc0882, before this return file. The export has no fixtures/images/ directory. The final clean export of the head that includes this return file is recorded in the Handoff Manifest and in the report to Mesh. No acceptance check reads this return file.

~~~
== A1 WP-1 checker ==
$ python3 lab-03-invoice-processing/tests/check_corpus.py
Summary: invoices=32 problems=0
exit=0
$ python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py
Ran 20 tests in 0.917s
OK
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

== A3 WP-3 validation with the fake OCR ==
$ python3 lab-03-invoice-processing/src/run_validation.py
validation: invoices=32 pass=24 fail=8 human-review=0 cases=8
exit=0
regenerated routed.json equals committed: yes
$ python3 lab-03-invoice-processing/tests/compare_validation.py
invoices=32 validation_match=32 route_match=32 failure_list_match=32
mismatch_invoice_ids: none
cases=8 case_match=8
mismatch_case_ids: none
exit=0
$ python3 -m unittest lab-03-invoice-processing/tests/test_wp3_validation.py
Ran 24 tests in 0.009s
OK
exit=0

== A4 WP-4 command ==
$ python3 lab-03-invoice-processing/src/run_wp4.py
wp4: adapter=fake_ocr invoices=32 pass=24 fail=8 human-review=0 ocr_errors=0
exit=0
regenerated wp4-result.json equals committed: yes
adapter recorded: fake_ocr {'fake_ocr': 32} scope A
wp4 records equal extracted.json records: True
wp4 routed equal routed.json invoices: True

== A5 every routed record names route, field, reason ==
wp4 routed records checked=32 records_missing_route_field_or_reason=0 ids=none

== A6 contract tests and WP-4 unit tests ==
$ python3 -m unittest lab-03-invoice-processing/tests/test_wp4_ocr.py
Ran 31 tests in 3.556s
OK
exit=0

== fixture manifest check ==
$ python3 lab-03-invoice-processing/src/render_fixtures.py --check
fixtures: images=32 match=32 mismatch_ids: none
fixtures: two_renders_identical=yes
exit=0

== WP-4 comparison ==
$ python3 lab-03-invoice-processing/tests/compare_wp4.py
wp4 compare: adapter=fake_ocr invoices=32
field invoice_id: match=32 of 32
field vendor_id: match=32 of 32
field vendor_name: match=32 of 32
field invoice_date: match=32 of 32
field currency: match=32 of 32
field line_items: match=32 of 32
field subtotal: match=32 of 32
field tax: match=32 of 32
field total: match=32 of 32
all_fields_match=32 of 32
validation_match=32 route_match=32 failure_list_match=32
ocr_errors=0
mismatch_invoice_ids: none
exit=0

== A11 two runs of the WP-4 command ==
run1 exit=0
run2 exit=0
two runs byte-identical: yes
sha256 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b for both runs and the committed outputs/wp4-result.json

== selector, unknown adapter ==
$ python3 lab-03-invoice-processing/src/run_wp4.py --adapter no_such_adapter --out /tmp/l03wp4-unknown.json
error: unknown adapter 'no_such_adapter'
exit=2

== all unit tests ==
$ python3 -m unittest discover -s lab-03-invoice-processing/tests
Ran 119 tests in 4.557s
OK
exit=0
~~~

## Counts for each OCR path
| Path | Adapter | All fields match | Validation match | Route match | Failure-list match | OCR errors | Label |
|---|---|---|---|---|---|---|---|
| Fake OCR through the WP-4 adapter | fake_ocr | 32 of 32 | 32 of 32 | 32 of 32 | 32 of 32 | 0 | OBSERVED |
| Real OCR or structured output | none | not run | not run | not run | not run | not run | Scope B, skipped |

Route counts for the fake OCR path: pass 24, fail 8, human-review 0 (OBSERVED).
Invoice ids with a mismatch: none (OBSERVED).
The predictions in the pre-registration held (OBSERVED).
The comparison sets no bar. These counts are not a pass rate claim against a bar.

## Can-fail proof (acceptance 8) and WP3-DEV-1 proof (acceptance 9)
Scratch copy: git archive e896c36 | tar -x -C /workspace/swarm/wt/gemini/lab03-wp4-seat/scratch-canfail.
~~~
== baseline ==
wp4: adapter=fake_ocr invoices=32 pass=24 fail=8 human-review=0 ocr_errors=0
all_fields_match=32 of 32
validation_match=32 route_match=32 failure_list_match=32
mismatch_invoice_ids: none

== C1 damaged OCR: fake_ocr_adapter changes the INV-001 total line 'Total: 97.20' to 'Total: 91.20' ==
$ python3 src/run_wp4.py
wp4: adapter=fake_ocr invoices=32 pass=23 fail=9 human-review=0 ocr_errors=0
exit=0
$ python3 tests/compare_wp4.py
field total: match=31 of 32
all_fields_match=31 of 32
validation_match=31 route_match=31 failure_list_match=31
mismatch_invoice_ids: INV-001
exit=0
INV-001 routed: fail, 'wrong_total: total 91.20 != subtotal 97.20 + tax 0.00'
$ python3 -m unittest tests/test_wp4_ocr.py
FAIL: test_compare_wp4_counts_and_input_errors
FAIL: test_run_wp4_record_kind_adapter
Ran 31 tests
FAILED (failures=2)
exit=1

== C2 WP3-DEV-1: new src/helper_probe.py names the vendor registry ==
$ cat src/helper_probe.py
REGISTRY = "corpus/vendor-registry.json"
$ python3 -m unittest tests/test_wp2_pipeline.py
FAIL: test_all_src_files_do_not_read_reference_files
AssertionError: ... found vendor-registry in helper_probe.py
Ran 44 tests
FAILED (failures=1)
exit=1

== C3 WP3-DEV-1: new src/helper_probe2.py names the date range ==
$ python3 -m unittest tests/test_wp2_pipeline.py
FAIL: test_all_src_files_do_not_read_reference_files
AssertionError: ... found date-range in helper_probe2.py
Ran 44 tests
FAILED (failures=1)
exit=1

== C4 fixture manifest: change one image sha in a scratch manifest ==
$ python3 src/render_fixtures.py --check
fixtures: images=32 match=31 mismatch_ids: INV-005
exit=1
~~~
The validator routes the damaged INV-001 to fail with wrong_total. The comparison script reports INV-001. Two WP-4 unit tests fail. The scan test fails on a new helper that names the registry or the date range. The comparison script exits 0 on a mismatch by design, because a mismatch is a recorded result (OBSERVED).

## Files unchanged (acceptance 10)
~~~
$ git diff --name-only 0d5ae22f HEAD
lab-03-invoice-processing/.gitignore
lab-03-invoice-processing/README.md
lab-03-invoice-processing/docs/engineering/wp4-preregistration.md
lab-03-invoice-processing/fixtures/manifest.json
lab-03-invoice-processing/outputs/wp4-result.json
lab-03-invoice-processing/src/ocr_adapter.py
lab-03-invoice-processing/src/render_fixtures.py
lab-03-invoice-processing/src/run_wp4.py
lab-03-invoice-processing/tests/compare_wp4.py
lab-03-invoice-processing/tests/ocr_contract.py
lab-03-invoice-processing/tests/test_wp2_pipeline.py
lab-03-invoice-processing/tests/test_wp4_ocr.py
~~~
The list above is before this return file. This return file adds docs/engineering/returns/RT-4-lab03-wp4-return.md.
No protected path changed (CONFIRMED, protected-path diff count 0). The protected paths include the WP-1 corpus, corpus/generate_corpus.py, tests/ground-truth.json and the golden subset files.
They also include tests/check_corpus.py, the WP-1 unit tests, the WP-2 and WP-3 return files, outputs/extracted.json and outputs/routed.json.
They also include the WP-2 and WP-3 source files, other lab folders, the root README.md and .github/.

## Acceptance summary
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker exits 0 on a clean export | OBSERVED, exit 0 |
| 2 | WP-2 pipeline, schema check, comparison, WP-2 unit tests pass. extracted.json byte-identical | OBSERVED, exit 0 |
| 3 | run_validation.py exits 0. routed.json byte-identical. Comparison 32 of 32 and 8 of 8 | OBSERVED, exit 0 |
| 4 | One WP-4 command runs the selected OCR path on 32 invoices and exits 0 | OBSERVED, exit 0, adapter fake_ocr |
| 5 | Each routed record names a route, a field and a reason | OBSERVED, 32 of 32 |
| 6 | Contract tests pass for each shipped adapter (fake_ocr) | OBSERVED, 31 of 31 WP-4 tests |
| 7 | Scope B only | Skipped |
| 8 | Can-fail proof | OBSERVED, INV-001 reported, unit tests exit 1 |
| 9 | WP3-DEV-1 proof | OBSERVED, scan test exit 1 on a new helper |
| 10 | Rules 16 and 17 files unchanged | CONFIRMED |
| 11 | Two runs byte-identical | OBSERVED, yes |
| 12 | No measurement bar or routing threshold | CONFIRMED by review of the diff |
| 13 | No dependency that the brief does not name | CONFIRMED, stdlib imports only |

Clean checkout rule: outputs/wp4-result.json and fixtures/manifest.json are committed. The fixture images are untracked. No acceptance check reads the images. render_fixtures.py --check renders them again in a temporary directory (CONFIRMED, the clean export has no fixtures/images/).

## Packages, model weights and image files
- Packages installed: none. Model weights downloaded: none.
- Render tool: src/render_fixtures.py, stdlib Python (zlib, struct, hashlib). Settings: built-in 5x7 bitmap font, scale 2, 1 pixel glyph spacing, 20 pixel margin, line height 18 pixels, 8-bit grayscale PNG, white background, black text.
- Image files: fixtures/images/INV-001.png to INV-032.png, 32 files, 82,361 bytes in total, untracked. Their sha256 values are in fixtures/manifest.json (sha256 7c85d303cc07d7be3fdd4ab430fab50b42da19e2c949194718f8ecc80380afc1). The manifest image sha256 values match the rendered files, 32 of 32 (CONFIRMED).
- Pillow 13.0.0 is installed on the box, but the packet does not use it.

## Review passes
- Seat review of the Helium build: run_wp4.py found the registry and the date range by scanning corpus JSON keys, to avoid the scan test. The seat had Helium name the two files directly and add run_wp4.py to the allow list. The seat also had Helium add adapter-name and confidence checks. Fixed in 46e09e53.
- Neon advisor pass 1 (gemini-4-neon), on 46e09e53: 2 MEDIUM, 4 LOW.
  - MEDIUM, compare_wp4 counted a human-review route as a validation match for an invoice labeled fail: CONFIRMED by reading the code. Fixed.
  - MEDIUM, a record-kind result without invoice_id, or with a non-JSON value, could break the output or the comparison: CONFIRMED by reading the code. Fixed.
  - LOW, CRLF text differed from src/fake_ocr.py: CONFIRMED. Fixed.
  - LOW, the contract JSON check allowed NaN: CONFIRMED. Fixed.
  - LOW, compare_wp4 treated 2.0 as equal to 2: CONFIRMED. Fixed.
  - LOW, test gaps: CONFIRMED. Tests added.
- Neon advisor pass 2, on 62156c1e: pass 1 fixes confirmed. 1 MEDIUM, 2 LOW new.
  - MEDIUM, a record-kind result with currency null and an empty missing list routed to pass: CONFIRMED by probe. Fixed.
  - LOW, ok results with contract-violating field combinations were not OCR errors: CONFIRMED. Fixed.
  - LOW, contract input_kind was not checked, and image mode skipped unreadable bytes: CONFIRMED. Fixed.
- Neon advisor pass 3, on ceeda58a: pass 2 fixes confirmed. 1 MEDIUM, 1 LOW new, both in tests.
  - MEDIUM, the null-currency regression test used an invalid record, so it did not isolate the defect: CONFIRMED by reading the test. Fixed.
  - LOW, image-mode contract files used .txt names, and one test had a stale name: CONFIRMED. Fixed.
- Neon advisor pass 4, on e896c363: pass 3 fixes confirmed. No new findings (OBSERVED).
- The seat checked each advisor finding against the files before it accepted the finding.

## Carried follow-ups
| Id | WP-4 scope? | What WP-4 did |
|---|---|---|
| WP3-DEV-1 | Yes, deliverable 8 | Done. The scan test scans every src/*.py file. Allow list for vendor-registry and date-range: validator.py, run_validation.py, run_wp4.py. Proof C2 and C3 show that a new helper fails the test. |
| FU-L03-W2-2 | Partly | Real OCR output is Scope B and waits for the pick. Other layouts were not allowed by the issued brief. Carried. |
| FU-L03-W2-1 | Record only | The WP-4 ledger row uses meter_bucket api_usd_est and labels the estimate as an estimate. |
| FU-L03-W2-4 | No | Carried. WP-4 did not edit .github/. |

## Deviations
- WP4-DEV-1 (carries WP3-DEV-1): tests/test_wp2_pipeline.py, test_all_src_files_do_not_read_reference_files, now scans every src/*.py file with an allow list. The allow list adds run_wp4.py, which reads the registry and the date range by design, like run_validation.py. The pre-registration named only validator.py and run_validation.py. The change makes the test stricter.
- WP4-DEV-2: the pre-registration names the interface function read_invoice(path). The code exposes fake_ocr_adapter(path) through select_adapter(name). The behavior is the same.
- No WP-2 or WP-3 code changed, except the WP3-DEV-1 test above.

## Scope self-check
Files written in the repo, all under lab-03-invoice-processing/:
.gitignore (fixtures/images/ added), README.md (WP-4 section added), docs/engineering/wp4-preregistration.md, docs/engineering/returns/RT-4-lab03-wp4-return.md, fixtures/manifest.json, outputs/wp4-result.json, src/ocr_adapter.py, src/render_fixtures.py, src/run_wp4.py, tests/compare_wp4.py, tests/ocr_contract.py, tests/test_wp2_pipeline.py (WP3-DEV-1), tests/test_wp4_ocr.py.
Untracked, not committed: fixtures/images/*.png (32 files).
Files outside the repo: the seat folder /workspace/swarm/wt/gemini/lab03-wp4-seat/, the budget log /workspace/swarm/wt/gemini/logs/lab03-wp4.budget.jsonl, the Handoff Manifest under /workspace/handoffs/L0205-W4-L03-WP4/, and one ledger row.
Nothing was pushed. No PR was opened. No work went to HermesBot.

## Class B decisions (one line each, with default)
- Interface function name: fake_ocr_adapter through select_adapter. Default in the pre-registration: read_invoice.
- Fixture render: stdlib PNG with a built-in bitmap font, not Pillow. Keeps rule 7 stdlib only.
- Unknown adapter: the command exits 2 and writes nothing.
- Adapter error on one invoice: empty record with the reason, routed to human-review.
- Output path: outputs/wp4-result.json, committed, because the comparison reads it.

## Verified
The checks are self-checks. The corpus has a fixed layout. The fixture images come from that layout. The results do not show behavior on real OCR output or on other layouts.

## Not attempted / UNTESTED
- Scope B: a real OCR or structured-output adapter.
- Other invoice layouts.
- Any measurement bar or routing threshold. These are Russell's open decision.
- CI on the head. The branch is not pushed. Delivery Engineer pushes.

## Follow-ups
- CodexBot second-reader review of the Handoff Manifest.
- Delivery Engineer push and PR, when Mesh directs it. The 2-PR cap applies across the three WP-4 lanes.
- Solutions Architecture gate on a clean export of the head.
- Russell: the dependency pick for Scope B, and whether rule 7 allows a third-party package.
- FU-L03-W2-2 and FU-L03-W2-4 stay open.
- CI, the root README.md, workflow files, other lab folders, and WP-5 or WP-6 work are out of scope.

## Spend
See the Handoff Manifest and the cost-ledger row. All cost figures are estimates, not actual charges.

## Verdict
HELD, pending the CodexBot second read and the Solutions Architecture gate.
