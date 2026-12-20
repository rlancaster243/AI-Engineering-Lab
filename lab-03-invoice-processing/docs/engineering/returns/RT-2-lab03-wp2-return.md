[register: ste-core]
# RT-2: Lab 03 WP-2 return bundle (TPL-16 shell, copied from Lab 01 and RT-1)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat did not start WP-3. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W2-L03-WP2)
"Build the Lab 03 extraction pipeline with fake OCR. Build it on the merged WP-1 corpus. Do not build the WP-3 validation and router failure cases. Do not swap in a real OCR service."
Brief sha256 c76580b946b70c1a74ab841d41da72695b0571579f48b57889ef938a5beb12ce matched before the start (CONFIRMED).
Plan sha256 44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2 matched (CONFIRMED).
Base: main at 45ad7ffefccb445ebb7809bf2fbdbb04228a5349. Branch: gemini/lab03-wp2. Worktree: /workspace/swarm/wt/gemini/lab03-wp2.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, committed before the first pipeline run | docs/engineering/wp2-preregistration.md |
| Fake OCR adapter (deliverable 1) | src/fake_ocr.py |
| Extractor, printed values, missing with reason (deliverables 2-5) | src/extractor.py |
| Pipeline command for all 32 invoices (deliverable 7) | src/run_pipeline.py |
| Extracted records | outputs/extracted.json |
| Schema check for the extracted records (acceptance 3) | tests/check_extracted.py |
| Comparison script, counts only (deliverable 8) | tests/compare_extracted.py |
| Unit tests (deliverable 9) | tests/test_wp2_pipeline.py |
| README section for WP-2 | README.md |
| This return file | docs/engineering/returns/RT-2-lab03-wp2-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Pre-registration timing
- Pre-registration commit: 2d5a3a4ee52b86963e32e7c77043898c99bfadb0, committed 2026-12-20 2:32:09 PM CT.
- At that commit, lab-03-invoice-processing/ had no src/ folder and no outputs/ folder (CONFIRMED by git ls-tree).
- The first build prompt was written at 2:32:37 PM CT. The first Helium build response ended at 2:34:29 PM CT (OBSERVED, file mtimes). The first pipeline run happened inside that build.
- The pre-registration file sha256 at 2d5a3a4e is bffc2a11db74b8d52d8e9726ed75d400656f3976896eb126dc05f3196cc04ca9. The file did not change later (CONFIRMED by git diff).

## Observed (OBSERVED, run on the shared box, 2026-12-20 CT, on a clean export)
Clean export: git archive 2ca55578f18381edf5a62c37b26ad61bb91bfbf2 | tar -x -C /workspace/swarm/wt/gemini/lab03-wp2-seat/scratch-clean-2ca55578. The export has no .git folder.

~~~
== A1 WP-1 checker ==
$ python3 lab-03-invoice-processing/tests/check_corpus.py
Summary: invoices=32 problems=0
exit=0

== A2 pipeline on all 32 invoices ==
$ python3 lab-03-invoice-processing/src/run_pipeline.py
pipeline: invoices=32 records=32 missing_fields=0
exit=0
records written: 32
regenerated output equals committed output: yes

== A3 schema check ==
$ python3 lab-03-invoice-processing/tests/check_extracted.py
Summary: records=32 problems=0
exit=0

== A4 unit tests ==
$ python3 -m unittest lab-03-invoice-processing/tests/test_wp2_pipeline.py
Ran 44 tests in 0.016s
OK
exit=0
$ python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py
Ran 20 tests in 0.954s
OK
exit=0

== A5 comparison ==
$ python3 lab-03-invoice-processing/tests/compare_extracted.py
field vendor_id: match=32 mismatch=0 of 32
field vendor_name: match=32 mismatch=0 of 32
field invoice_date: match=32 mismatch=0 of 32
field currency: match=32 mismatch=0 of 32
field line_items: match=32 mismatch=0 of 32
field subtotal: match=32 mismatch=0 of 32
field tax: match=32 mismatch=0 of 32
field total: match=32 mismatch=0 of 32
vendor (vendor_id and vendor_name): match=32 mismatch=0 of 32
records_all_fields_match=32 of 32
mismatch_invoice_ids: none
extracted_ids_not_in_ground_truth: count=0 ids=none
extracted_records_without_invoice_id: count=0
exit=0
~~~

The return file commit comes after 2ca55578. The final report names the head after the return commit and gives the acceptance rerun on that head.

## Field match counts (acceptance 5)
| Field | Match | Mismatch | Of |
|---|---|---|---|
| vendor_id | 32 | 0 | 32 |
| vendor_name | 32 | 0 | 32 |
| invoice_date | 32 | 0 | 32 |
| currency | 32 | 0 | 32 |
| line_items | 32 | 0 | 32 |
| subtotal | 32 | 0 | 32 |
| tax | 32 | 0 | 32 |
| total | 32 | 0 | 32 |

Invoice ids with a field mismatch: none (OBSERVED).
The 8 labeled WP-1 failure cases (INV-025 to INV-032) match too, because the extractor records the printed values and does not correct them (OBSERVED).
The comparison sets no bar. These counts are not a pass rate claim against a bar.

## Can-fail proof (acceptance 6)
Scratch copy: /workspace/swarm/wt/gemini/lab03-wp2-seat/scratch-canfail, a git archive export of 2ca55578 outside the repo.
~~~
$ python3 lab-03-invoice-processing/tests/check_extracted.py   # before change
Summary: records=32 problems=0
exit=0
change: remove required field 'total' from record INV-005 in outputs/extracted.json
INV-005 total before: 186.24
$ python3 lab-03-invoice-processing/tests/check_extracted.py   # after change
FAIL INV-005 missing record keys: ['total']
Summary: records=32 problems=1
exit=1

variant: set INV-012 total to null with no missing entry
FAIL INV-012 null field 'total' has no matching entry in missing
Summary: records=32 problems=1
exit=1

variant: remove record INV-020 (31 records)
FAIL - expected 32 records, got 31
Summary: records=31 problems=1
exit=1

comparison can-fail variant: INV-003 total 145.88 -> 999.99 in extracted output
field total: match=31 mismatch=1 of 32
records_all_fields_match=31 of 32
mismatch INV-003 total
mismatch_invoice_ids: INV-003
exit=0
~~~
The schema check can fail (OBSERVED). The comparison script can count a mismatch (OBSERVED).

## WP-1 files unchanged (acceptance 7)
~~~
$ git diff --name-only 45ad7ffe 2ca55578f18381edf5a62c37b26ad61bb91bfbf2
lab-03-invoice-processing/README.md
lab-03-invoice-processing/docs/engineering/wp2-preregistration.md
lab-03-invoice-processing/outputs/extracted.json
lab-03-invoice-processing/src/extractor.py
lab-03-invoice-processing/src/fake_ocr.py
lab-03-invoice-processing/src/run_pipeline.py
lab-03-invoice-processing/tests/check_extracted.py
lab-03-invoice-processing/tests/compare_extracted.py
lab-03-invoice-processing/tests/test_wp2_pipeline.py
~~~
No change to the WP-1 corpus, tests/ground-truth.json, tests/golden-subset.json, tests/golden-subset.sha256, tests/check_corpus.py or tests/test_check_corpus.py (CONFIRMED, wp1_and_protected_changes=0).
No change to lab-01-document-assistant/, the root README.md or .github/ (CONFIRMED).

## Acceptance summary
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker exits 0 on a clean export | OBSERVED, exit 0 |
| 2 | Pipeline runs on 32 invoices and exits 0 | OBSERVED, exit 0, 32 records |
| 3 | Each extracted record passes the schema check | OBSERVED, exit 0 |
| 4 | WP-2 unit tests pass | OBSERVED, 44 of 44. WP-1 unit tests 20 of 20 |
| 5 | Comparison records field match counts | OBSERVED, 32 of 32 per field, no mismatch ids |
| 6 | Can-fail proof | OBSERVED, exit 1 after the removal |
| 7 | WP-1 files unchanged | CONFIRMED |
| 8 | No measurement bar or routing threshold | CONFIRMED by review of the diff |
| 9 | No real OCR service | CONFIRMED, src/ imports stdlib only |

Clean checkout rule: outputs/extracted.json is committed. The acceptance checks read only committed files (CONFIRMED).

## Review passes
- Seat review 1 of the Helium output: the code matched the pre-registration. Probes found schema gaps that the Neon review also found.
- Neon advisor review 1 (gemini-4-neon): VERDICT NOT CLEAN. 1 MAJOR, 5 MINOR, 1 NIT.
  - MAJOR, empty line_items list passed the schema check: CONFIRMED by probe. Fixed.
  - MINOR, money regex accepted Unicode digits: CONFIRMED by probe. Fixed in the extractor and the schema check.
  - MINOR, whitespace-only strings passed: CONFIRMED by probe. Fixed.
  - MINOR, comparison ignored extra extracted ids and duplicate ground-truth ids: CONFIRMED by probe. Fixed.
  - MINOR, README.md change: REJECTED. Brief rule 16 does not list the lab README. The change only adds a WP-2 section.
  - MINOR, unit test gaps: fixed. The seat added 15 tests.
  - NIT, private helper import: fixed.
- Neon advisor review 2 (gemini-4-neon): findings 1-4, 6 and 7 FIXED. Finding 5 REJECTED-ACCEPTED. VERDICT CLEAN. 3 new NITs.
  - NIT, date regex used \d: fixed with [0-9]. No behavior change, because date.fromisoformat already rejected Unicode digits.
  - NIT, whitespace-only fallback invoice id: fixed.
  - NIT, duplicate ground-truth validation: fixed.
  - The seat added 2 tests.
- Seat review 3 ran after the fixes. All checks pass on the clean export. The review found nothing new (OBSERVED).

## Deviations
- WP2-DEV-1: the seat changed src/extractor.py after the first comparison run. These changes are review fixes. The money regex and the date regex now use ASCII digits. The seat renamed the helper to empty_record. A whitespace-only fallback invoice id is now missing. The changes do not force a match. outputs/extracted.json is byte-identical before and after the changes, sha256 133d4dba839c4994715791a7dd676f51e0e96e9a6700f282933e1bd5b91c17fa (CONFIRMED).
- WP2-DEV-2: the pre-registration did not name tests/check_extracted.py as a separate deliverable. It is the schema check for acceptance 3. It is a structure check, not WP-3 validation.

## Scope self-check
Files written in the repo, all under lab-03-invoice-processing/:
README.md (WP-2 section added), docs/engineering/wp2-preregistration.md, docs/engineering/returns/RT-2-lab03-wp2-return.md, outputs/extracted.json, src/extractor.py, src/fake_ocr.py, src/run_pipeline.py, tests/check_extracted.py, tests/compare_extracted.py, tests/test_wp2_pipeline.py.
Nothing was pushed. No PR was opened.

## Class B decisions (one line each, with default)
- Record schema: the printed ground-truth fields plus a "missing" list. file, file_sha256, tax_rate, expected_validation and expected_failures are not printed, so the record does not hold them.
- Output path: outputs/extracted.json, committed, because acceptance 3 reads it.
- Comparison fields: vendor_id, vendor_name, invoice_date, currency, line_items, subtotal, tax, total. Exact equality.

## Verified
The checks are self-checks. The corpus has a fixed layout, so a full match on 32 invoices does not show that the extractor handles other layouts.

## Not attempted / UNTESTED
- WP-3 validation and router failure cases.
- Any real OCR service.
- Any measurement bar or routing threshold. These are Russell's open decision.
- CI on the head. The branch is not pushed. Delivery Engineer pushes.

## Follow-ups
- CodexBot second-reader review of the Handoff Manifest.
- Delivery Engineer push and PR, when Mesh directs it.
- Solutions Architecture gate on a clean export of the head.

## Spend
See the final report and the cost-ledger row. All cost figures are estimates, not actual charges.
