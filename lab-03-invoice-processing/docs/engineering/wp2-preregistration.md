[register: ste-core]
# Lab 03 WP-2 pre-registration: extraction pipeline with fake OCR

Packet: L0205-W2-L03-WP2. Seat: Gemini Bot. Branch: gemini/lab03-wp2. Base: main at 45ad7ffefccb445ebb7809bf2fbdbb04228a5349.
Authority: Mesh brief /workspace/labs-02-05/briefs/L0205-W2-L03-WP2.md, sha256 c76580b946b70c1a74ab841d41da72695b0571579f48b57889ef938a5beb12ce. Russell chose "Issue all three Wave 2 briefs, with a $25 spend cap for Lab 03 WP-2" (Mesh chat, 2026-12-20 2:30 PM CT).
Pattern: copied from the Lab 03 WP-1 pre-registration form (docs/engineering/wp1-preregistration.md) at the base commit.

## Timing note
This form is committed before the first pipeline run. No WP-2 code exists at this commit. The seat read the WP-1 invoice layout and the ground-truth schema before this form. The seat did not run any extractor on the corpus before this form.

## Objective
Build the extraction pipeline with fake OCR on the merged WP-1 corpus. Do not build the WP-3 validation and router failure cases. Do not use a real OCR service.

## Design, fixed now
1. Fake OCR adapter: lab-03-invoice-processing/src/fake_ocr.py. It reads one invoice text file as UTF-8 and returns its text. It calls no OCR service and no network.
2. Extractor: lab-03-invoice-processing/src/extractor.py. It turns the fake OCR text into one record per invoice. It parses the fixed WP-1 layout by labels.
3. Record schema: the record uses the ground-truth invoice fields that are printed on the invoice: invoice_id, vendor_id, vendor_name, invoice_date, currency, line_items (line_no, description, quantity, unit_price, amount), subtotal, tax, total.
   - file, file_sha256, tax_rate, expected_validation and expected_failures are not printed on the invoice. The record does not hold them.
   - Money values are decimal strings with 2 decimals, as printed. Quantities and line numbers are integers, as in the ground truth.
4. Missing fields: if the extractor cannot read a field, the field value is null. The record holds a list "missing" with one entry per missing field: {"field": "<name>", "reason": "<reason>"}. A missing line item field names the line, for example "line_items[2].amount". The extractor does not crash on unreadable input.
5. Printed values: the extractor records the printed values. It does not recompute a value and does not correct a printed value to make the arithmetic agree.
6. No confidence value is recorded. Confidence is not validation.
7. Ground-truth isolation: the extractor and the adapter do not read tests/ground-truth.json. Only the comparison script reads the ground truth. The extractor does not read the vendor registry or the date range, because it records printed values and does not validate them.
8. Pipeline command: python3 lab-03-invoice-processing/src/run_pipeline.py. It runs the adapter and the extractor on all 32 invoices INV-001 to INV-032 and writes lab-03-invoice-processing/outputs/extracted.json. It exits 0 when it writes the output. It exits non-zero only when it cannot read the corpus folder or cannot write the output.
9. Schema check: python3 lab-03-invoice-processing/tests/check_extracted.py. It checks that each record in outputs/extracted.json has the record schema, that a null field has a missing entry, and that there is one record for each of the 32 invoices. It exits non-zero on any problem. It is a structure check. It is not a validation of the invoice arithmetic.
10. Comparison script: python3 lab-03-invoice-processing/tests/compare_extracted.py. It compares each extracted record with tests/ground-truth.json, field by field, for these fields: vendor_id, vendor_name, invoice_date, currency, line_items, subtotal, tax, total. A field matches when the extracted value equals the ground-truth value exactly. A missing field is a mismatch. The comparison groups vendor_id and vendor_name under "vendor", and it compares line_items as a whole list, with each line item field equal. It records counts only. It sets no bar and no threshold.
11. Unit tests: lab-03-invoice-processing/tests/test_wp2_pipeline.py, stdlib unittest. They cover the adapter, the extractor, the schema check and the comparison script.

## Validation rules and WP-3
The Lab 03 invariant says that the validation rules live in code. WP-3 builds the validation and the router. This packet does not build them. The extractor does not apply the validation rules.

## Acceptance checks, fixed now
1. On a clean export of the head: python3 lab-03-invoice-processing/tests/check_corpus.py exits 0.
2. On a clean export of the head: python3 lab-03-invoice-processing/src/run_pipeline.py runs on all 32 invoices and exits 0.
3. On a clean export of the head: python3 lab-03-invoice-processing/tests/check_extracted.py exits 0.
4. On a clean export of the head: python3 -m unittest lab-03-invoice-processing/tests/test_wp2_pipeline.py and python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py pass.
5. On a clean export of the head: python3 lab-03-invoice-processing/tests/compare_extracted.py records the field match counts. The return lists the invoice ids with a field mismatch.
6. Can-fail proof: in a scratch copy outside the repo, remove one required field from one extracted record. The schema check exits non-zero.
7. git diff --name-only 45ad7ffe HEAD shows no change to the WP-1 corpus, tests/ground-truth.json, the golden subset files, tests/check_corpus.py or the WP-1 unit tests.
8. No measurement bar and no routing threshold is set.
9. No real OCR service is used.
The clean export is git archive <head> | tar -x -C <scratch dir outside the repo>.

## Predictions, written before the first pipeline run
1. The pipeline writes 32 records and exits 0.
2. The schema check exits 0 on the pipeline output.
3. Each compared field matches on all 32 invoices, because the corpus has a fixed layout. A mismatch is reported as found. The extractor is not changed after the comparison to force a match.

## Not set in this packet
This packet sets no measurement bar and no routing threshold. The bars are Russell's open decision.
This packet uses no real OCR service. The WP-4 dependency picks are Russell's open decision.
