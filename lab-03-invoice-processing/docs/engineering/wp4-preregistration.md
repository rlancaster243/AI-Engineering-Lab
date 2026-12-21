[register: ste-core]
# Lab 03 WP-4 pre-registration: OCR adapter layer (Scope A)

Packet: L0205-W4-L03-WP4. Seat: Gemini Bot. Branch: gemini/lab03-wp4. Base: main at 0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1.
Authority: Mesh brief /workspace/labs-02-05/briefs/L0205-W4-L03-WP4.md, sha256 0f215c51cb854413797ad9f1dd7c0b8397b0158213ae70b90648aeda69b9b5d9. Russell chose "Issue all three WP-4 briefs as Scope A, with a $25 Gemini spend cap each" (Mesh chat, 2026-12-20 11:54 PM CT).
Pattern: copied from the Lab 03 WP-3 pre-registration form (docs/engineering/wp3-preregistration.md) at the base commit.
Build scope: Scope A only. Scope B is not built. No real OCR or structured-output engine is added.

## Timing note
This form is committed as the first commit after the base, before the first scored run. No WP-4 code, fixture, manifest or output exists at this commit. Before this form, the seat read the brief, the plan, and the WP-1, WP-2 and WP-3 files. The seat did not run any WP-4 command before this form.

## Objective
Build the OCR adapter layer before the dependency pick. Add one OCR adapter interface, an adapter selector, contract tests, a deterministic image fixture step with a sha256 manifest, one command that runs the selected path, and a comparison script that records counts. Keep the fake OCR as the default. Keep validation in code. Set no bar and no routing threshold. Do not start WP-5 or WP-6.

## Inputs
1. Text invoices: corpus/invoices/INV-001.txt to INV-032.txt (unchanged WP-1 corpus).
2. WP-2 pipeline: src/fake_ocr.py, src/extractor.py, src/run_pipeline.py.
3. WP-3 validator and router: src/validator.py, src/router.py, src/run_validation.py.
4. Reference data: corpus/vendor-registry.json and corpus/date-range.json.
5. Ground truth, read only by comparison scripts: tests/ground-truth.json.

## Adapter contract, fixed now
- Interface: one function read_invoice(path) that takes an invoice input path and returns one adapter result. It never raises.
- Adapter result schema, version "1": {"adapter": str, "source": str, "status": "ok" or "error", "kind": "text" or "record", "text": str or null, "record": object or null, "reason": str or null, "confidence": number or null}.
- On status "ok" with kind "text", text is a string and record is null. On status "ok" with kind "record", record is an extracted-style object and text is null.
- On any error, status is "error", text and record are null, and reason is a non-empty string. Errors include a missing file, a directory, unreadable bytes, invalid UTF-8, and an adapter exception. The adapter returns the error result. It does not crash.
- The fake OCR implements the interface in a new file src/ocr_adapter.py as adapter "fake_ocr". It reads one text file as UTF-8, the same as src/fake_ocr.py. src/fake_ocr.py is not edited.
- The confidence value is recorded only. The extractor, the validator and the router ignore it. Confidence is not validation.
- A structured record from a future adapter maps to the same record schema as the extractor output: invoice_id, vendor_id, vendor_name, invoice_date, currency, line_items, subtotal, tax, total, missing.

## Selector, fixed now
- src/ocr_adapter.py holds ADAPTERS, a name-to-adapter map. It ships only "fake_ocr" in Scope A.
- select_adapter(name) returns the adapter. An unknown name raises no crash in the command. The command writes an error result with reason "unknown adapter" for each invoice, or exits 2 before any run. The design picks exit 2 for an unknown adapter name, because the run cannot name its adapter.
- Default adapter: "fake_ocr", until Russell makes the dependency pick. The environment variable LAB03_OCR_ADAPTER can name the adapter. A command-line flag --adapter overrides it.
- Each run output records the adapter name that the run used.

## Fixture plan, fixed now
- src/render_fixtures.py renders each of the 32 text invoices to one PNG image, with stdlib Python only (zlib, struct, hashlib). It uses no third-party package and installs nothing.
- Settings, fixed: a built-in 5x7 bitmap font scaled 2x, 1 pixel spacing between glyphs, 20 pixel margin, line height 18 pixels, white background, black text. Characters outside the font map render as a hollow box.
- Output images: fixtures/images/INV-001.png to INV-032.png. They are untracked (rule 9).
- Manifest: fixtures/manifest.json, committed. It lists the render tool, its settings, and for each invoice the text file, its sha256, the image file, the image sha256, and the image width and height.
- Mode --check renders to a temporary directory and compares each image sha256 with the committed manifest. It exits 0 when all 32 agree, and 1 on a mismatch or a missing entry.
- The fixture step does not read tests/ground-truth.json.
- No acceptance check needs an untracked image to exist. The check regenerates the images in a temporary directory.

## WP-4 command, fixed now
- src/run_wp4.py runs the selected OCR path, extraction, validation and routing on all 32 invoices.
- For each invoice, the command reads the text invoice through the selected adapter. An adapter error gives an empty extracted record with the adapter reason in "missing", so the record routes to human-review with a reason.
- A text result goes to the unchanged extractor. A record result is used as the extracted record, after a schema check that fills missing keys with null and adds a "missing" entry.
- Validation uses the unchanged src/validator.py with the registry and the date range. Routing uses the unchanged src/router.py.
- Output: outputs/wp4-result.json, committed, because the comparison script reads it. Top level: schema_version "1", packet "L0205-W4-L03-WP4", scope "A", adapter, adapter_runs (count per adapter name), ocr_errors (count), records (extracted records), routed (routed records).
- The command exits 0 when it finishes. A mismatch is a recorded result. It exits 2 on an unknown adapter or an unreadable reference file.

## Comparison script, fixed now
- tests/compare_wp4.py reads outputs/wp4-result.json and tests/ground-truth.json. Only comparison scripts read the ground truth.
- It records counts only: field matches per field, invoices with all fields matching, validation matches, route matches, failure-list matches, OCR error count, and the adapter used. It lists mismatch invoice ids.
- Validation result for the ground truth: pass when expected_validation is "pass". The routed route is compared with expected_validation.
- It sets no bar, pass rate or threshold. It exits 0 when it can compare, and 2 on an input error.

## Contract tests, fixed now
- tests/ocr_contract.py holds a reusable contract suite that each OCR adapter, fake or real, must pass. tests/test_wp4_ocr.py runs it for each shipped adapter.
- Contract items: the result has the schema keys and types; a valid invoice gives status ok with the file text; a missing file gives status error with a reason and no crash; a directory gives status error; invalid UTF-8 gives status error; the call is deterministic for the same input; the adapter name in the result equals the registered name; the result is JSON-serializable.

## WP3-DEV-1, fixed now
- tests/test_wp2_pipeline.py, test_all_src_files_do_not_read_reference_files: scan every src/*.py file, not three named files. Allow list for the words vendor-registry and date-range: validator.py and run_validation.py, which read the registry and the date range by design. No file may name ground-truth or ground_truth.
- Proof: in a scratch copy, a new src/ helper file that names the vendor registry makes the test fail.

## Predictions, written before the first scored run
- With the fake OCR, the WP-4 command gives the same extracted records as outputs/extracted.json and the same routed records as the invoices in outputs/routed.json.
- Predicted counts: 32 of 32 invoices with all fields matching, validation match 32 of 32, route match 32 of 32, OCR errors 0. Route counts: pass 24, fail 8, human-review 0.
- Predicted fixture result: --check agrees on 32 of 32 images, and two renders give identical sha256 values.
- A wrong prediction is recorded as a result. The seat does not change the extractor, the validator or the router to force a match.

## Not set in this packet
- The real OCR or structured-output pick. OPEN for Scope B.
- Measurement bars and the routing threshold. Russell's open decision.
- Other invoice layouts (deliverable 7). The brief allows them only "if the issued brief allows it". The issued brief does not allow them. Skipped.
