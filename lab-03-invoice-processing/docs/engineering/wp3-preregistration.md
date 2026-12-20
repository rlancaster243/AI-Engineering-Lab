[register: ste-core]
# Lab 03 WP-3 pre-registration: validation and router failure cases

Packet: L0205-W3-L03-WP3. Seat: Gemini Bot. Branch: gemini/lab03-wp3. Base: main at 9fc4b10069e13572903ad561a3ef480bf1bfe7ed.
Authority: Mesh brief /workspace/labs-02-05/briefs/L0205-W3-L03-WP3.md, sha256 0ce0dd8f20cf9dd304d35e85913a36fb8ce2e7887d4ab6b919fb96428d7cbec5. Russell chose "Issue both WP-3 briefs, with a $25 spend cap for Lab 03 WP-3" (Mesh chat, 2026-12-20 3:43 PM CT).
Pattern: copied from the Lab 03 WP-2 pre-registration form (docs/engineering/wp2-preregistration.md) at the base commit.

## Timing note
This form is committed as the first commit after the base, before the first scored run. No WP-3 code, case file or output exists at this commit. Before this form, the seat read the brief, the WP-1 and WP-2 files, and the WP-1 check_corpus.py rule code. The seat did not run any validator or router before this form.

## Objective
Build the validation and the router failure cases on the merged WP-2 extraction pipeline. Keep the fake OCR. Do not use a real OCR service. Do not start WP-4, WP-5 or WP-6.

## Inputs
1. Records of the 32 corpus invoices: lab-03-invoice-processing/outputs/extracted.json (committed WP-2 output).
2. Reference data: corpus/vendor-registry.json and corpus/date-range.json.
3. Ground truth, read only by the comparison script: tests/ground-truth.json.
4. New failure cases: lab-03-invoice-processing/cases/wp3-failure-cases.json (new file).

## Validation rules, fixed now
The validator is lab-03-invoice-processing/src/validator.py. It reads records and the two reference files. It uses decimal.Decimal for money. It does not read tests/ground-truth.json. It does not use any confidence value. The rules live in code.
- V0 field check (runs first, for each record): each of vendor_id, vendor_name, invoice_date, line_items, subtotal, tax and total is present and not null. invoice_date is a real date in YYYY-MM-DD form. subtotal, tax, total, and each line unit_price and amount are money strings with exactly 2 decimals. Each line quantity is an integer of 1 or more. line_items is a non-empty list of objects. Any entry in the record "missing" list counts as a missing field. A field that breaks V0 gets one finding with reason missing_field (value absent or null, or listed in "missing") or unparseable_field (value present but not in the required form). The reason text names the field and the problem. After V0, a rule that needs a broken field does not run. The record does not crash the validator.
- V1 line arithmetic: each line amount equals quantity times unit price, rounded half up to cents. The subtotal equals the sum of the line amounts. A break gets reason line_arithmetic, with field line_items[n].amount or subtotal.
- V2 total rule: the total must equal the subtotal plus the tax, with exact Decimal equality. This is the same as the sum of the line amounts plus the tax when V1 holds. A break gets reason wrong_total, field total.
- V3 date rule: the invoice date is inside the range in corpus/date-range.json. The range is inclusive when "inclusive" is true. A break gets reason date_out_of_range, field invoice_date.
- V4 vendor rule: the vendor id is in corpus/vendor-registry.json, and the vendor name equals the registry name for that id. A break gets reason unknown_vendor, field vendor_id or vendor_name.
- V5 tax rule: the tax equals the subtotal times the registry tax rate for the vendor id, rounded half up to cents. V5 does not run for an unknown vendor, because no registry rate exists. A break gets reason tax_mismatch, field tax.
- Validation result: pass when the record has no finding. fail when the record has one or more findings.
- A record that is not an object gets one finding with reason unparseable_field, field record.

## Routing rules, fixed now
The router is lab-03-invoice-processing/src/router.py. It reads only the validator findings for a record. It does not read tests/ground-truth.json. It uses no confidence value and no numeric threshold.
- R1: a record with one or more missing_field or unparseable_field findings routes to human-review. A person must read the invoice, because the validator cannot check every rule.
- R2: a record with no human-review finding and one or more other findings routes to fail.
- R3: a record with no finding routes to pass.
- Every routed record has: invoice_id, route, field, reason, findings (the full list), failures (the sorted unique finding reasons).
  - For pass: field is "none" and reason is "all validation rules passed".
  - For fail or human-review: field and reason come from the first finding in rule order V0, V1, V2, V3, V4, V5, and within one rule in field order.
- No routing threshold is set. The threshold is Russell's open decision.

## Failure cases, fixed now
The file cases/wp3-failure-cases.json holds extracted-style records in the WP-2 record schema. Each case has case_id, covers, record, expected_route and expected_failures. The expected values are the case labels. They are not ground truth for the 32 invoices.
- FC-01 wrong_total: a copy of the INV-001 record with total changed.
- FC-02 date_out_of_range: a copy of a passing record with a date before 2026-01-01.
- FC-03 unknown_vendor: a copy of a passing record with a vendor id that is not in the registry.
- FC-04 tax_mismatch: a copy of a passing record with a taxed vendor and a changed tax, and the total kept equal to subtotal plus tax.
- FC-05 missing field: a copy of a passing record with total set to null and a "missing" entry for total. Expected route human-review.
- FC-06 unparseable field: a copy of a passing record with invoice_date "2026-13-40". Expected route human-review.
- FC-07 missing line amount: a copy of a passing record with line_items[1].amount removed. Expected route human-review.
- FC-08 human-review with a rule break: a copy of a passing record with subtotal null and a date out of range. Expected route human-review.
The expected_route of FC-01 to FC-04 is fail. The case ids do not reuse a corpus invoice id.

## One command, fixed now
python3 lab-03-invoice-processing/src/run_validation.py
- It reads outputs/extracted.json, cases/wp3-failure-cases.json, corpus/vendor-registry.json and corpus/date-range.json.
- It validates and routes all 32 invoices and all new failure cases.
- It writes outputs/routed.json: schema_version, packet, and two lists, invoices and cases. Each item is a routed record.
- It prints one summary line. It exits 0 when it writes the output. A validation mismatch is not a command failure. It exits non-zero only when it cannot read an input or cannot write the output.

## Comparison script, fixed now
python3 lab-03-invoice-processing/tests/compare_validation.py
- It reads outputs/routed.json and tests/ground-truth.json.
- For each of the 32 invoices, the validation result matches when route is not human-review and the result (pass or fail) equals expected_validation. The failure list matches when the sorted failures that are in the four labeled types equal the sorted expected_failures. A record routed to human-review does not match.
- It also compares each new case route and failure list with the case labels in cases/wp3-failure-cases.json.
- It records counts only: validation matches, route matches, failure-list matches, case matches, and the mismatch invoice ids and case ids. It sets no bar and no threshold. It exits 0 when it can compare. It exits non-zero only on an input error.

## Unit tests, fixed now
lab-03-invoice-processing/tests/test_wp3_validation.py, stdlib unittest. They cover each validator rule, a missing field, an unparseable field, no crash on bad input, each router route, the field and reason on every routed record, the one command, and the comparison script. A test checks that the validator and the router source do not name ground-truth.json.

## Acceptance checks, fixed now
1. On a clean export of the head: python3 lab-03-invoice-processing/tests/check_corpus.py exits 0.
2. On a clean export of the head: the WP-2 pipeline, tests/check_extracted.py and the WP-2 and WP-1 unit tests pass.
3. On a clean export of the head: python3 lab-03-invoice-processing/src/run_validation.py runs on all 32 invoices and the new cases and exits 0.
4. Each routed record names a route, a field and a reason.
5. python3 lab-03-invoice-processing/tests/compare_validation.py records the counts. The return lists the mismatch invoice ids.
6. On a clean export of the head: the WP-3 unit tests pass.
7. Can-fail proof: in a scratch copy, disable the total rule. The comparison script or a unit test reports the failure for INV-025 or INV-026.
8. git diff --name-only 9fc4b100 HEAD shows no change to the WP-1 files in rule 16 or the WP-2 return file.
9. No measurement bar and no routing threshold is set.
10. No real OCR service is used.

## Predictions, written before the first scored run
1. The one command routes 32 invoices and exits 0.
2. The 24 invoices labeled pass route to pass. The 8 labeled invoices route to fail with the labeled failure type.
3. The new cases route as their labels say.
4. A mismatch is reported as found. The validator and the router are not changed after the results to force a match. If they change, the return records a deviation.

## Not set in this packet
This packet sets no measurement bar and no routing threshold. The bars are Russell's open decision.
This packet uses no real OCR service. The WP-4 dependency picks are Russell's open decision.
