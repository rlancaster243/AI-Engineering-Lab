[register: ste-core]
# Lab 03 WP-5 pre-registration: measurement gate

Packet: L0205-W5-L03-WP5. Seat: Gemini Bot. Branch: gemini/lab03-wp5. Base: main at dcf0d7a9c12ab2f792ec2d6c566b529997127f94.
Authority: Mesh brief /workspace/labs-02-05/briefs/L0205-W5-L03-WP5.md, sha256 b8f854cb71fafad04ffcb8334e0db3eda400d0da649a760e1b02972b79c9c322. Russell chose "Issue all four WP-5 briefs: measure now on the Scope A paths, no bar set, same builders as WP-4, $25 Gemini cap each" (Mesh chat, 2026-12-21 12:56 AM CT).
Pattern: copied from the Lab 03 WP-4 pre-registration form (docs/engineering/wp4-preregistration.md) at the base commit.

## Timing note
This form is committed as the first commit after the base, before the first scored run. No WP-5 script, record, test, or return exists at this commit. Before this form, the seat read the brief, the WP-4 return, the WP-4 result, the ground truth labels, and the WP-4 comparison script. The seat did not run any WP-5 command before this form. The ground truth labels were read to write the expectations below.

## Scope
Measure the fake_ocr path that exists on main. Scope B is not built. This packet sets no bar, floor, threshold, or latency budget. It picks no routing threshold. It builds no Scope B and starts no WP-6. It does not change src/.

## Inputs
1. WP-4 result: outputs/wp4-result.json, sha256 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b, adapter fake_ocr.
2. Ground truth, read only by the measurement script and other comparison or test scripts: tests/ground-truth.json.
3. Adapter path: fake_ocr. The fake OCR returns the invoice text as written.

## Measurement script and command, fixed now
- Script: tests/measure_wp5.py. It is a comparison script.
- Command: python3 lab-03-invoice-processing/tests/measure_wp5.py
- Options: --lab-root, --result (default outputs/wp4-result.json), --ground-truth (default tests/ground-truth.json), --out (default outputs/wp5-measurement.json).
- The script reads the WP-4 result. It does not rerun the pipeline, so no committed pipeline output changes.
- Exit 0 when the record is written. Exit 2 on an input error (unreadable file, bad structure, duplicate id, missing id, unknown route). Exit 2 writes no record.
- Deterministic: no timestamps, no host names, sorted invoice rows, fixed JSON format (indent 2, trailing newline).

## Definitions, fixed now
1. Per-field accuracy: for each field in invoice_id, vendor_id, vendor_name, invoice_date, currency, line_items, subtotal, tax, total, the count of invoices where the extracted field equals the ground-truth field, over n = 32. Equality is deep equality with the same JSON type, as in tests/compare_wp4.py. Also all_fields_match: the count of invoices where all nine fields match, over 32.
2. Routing split: the count of invoices on each route pass, fail, human-review, over 32.
3. Routing correctness: a confusion table with rows route (pass, fail, human-review) and columns expected_validation (pass, fail). A route is correct when route equals expected_validation. human-review never equals expected_validation, so it counts as not correct. The record lists the invoices with a wrong route, with the route, expected_validation, expected_failures, and the recorded failures. A separate failure-list check compares the sorted recorded failures of each routed record with the sorted expected_failures. The record lists the invoices where the failure list differs.
4. Human-queue precision: numerator = records routed to human-review whose expected_validation is not pass. Denominator = records routed to human-review. If the denominator is 0, the value is "undefined" with n 0.
5. Human-queue recall: the ground truth marks a record for review only if it has a field expected_route or review label. The ground truth at the base has expected_validation pass or fail only. If no ground-truth record is marked for review, the value is "undefined". If some are marked, the denominator is those records, and the numerator is those routed to human-review.
6. Failure-type counts: for each type wrong_total, date_out_of_range, unknown_vendor, tax_mismatch, the count of routed records whose failures list holds the type, and the count of ground-truth records whose expected_failures list holds the type. Also the per-type count of invoices where the type is found and expected, found and not expected, and expected and not found.
7. Interval: 95% Wilson score interval for each proportion, with z = 1.959963984540054. Formula: center = (p + z*z/(2n)) / (1 + z*z/n). Half width = z * sqrt(p*(1-p)/n + z*z/(4n*n)) / (1 + z*z/n). Bounds are rounded to 6 decimals. If n is 0, the interval is null.
8. Comparison: no second path exists on main. The record reports "no comparison".
9. Threshold table: for information only. If the WP-4 result holds a per-invoice numeric signal such as a confidence value, list it. If it holds none, record "no per-invoice routing signal on this path". Pick no threshold.
10. No blended score. Each field, the routing split, and the queue measures stay separate.

## Record format, fixed now
outputs/wp5-measurement.json holds:
- schema_version "1", packet "L0205-W5-L03-WP5", adapter, source_result path and sha256, ground_truth path and sha256.
- "bar": null, "routing_threshold": null.
- rows: one row per invoice, sorted by invoice_id, with invoice_id, field_matches (nine booleans), all_fields_match, route, expected_validation, expected_failures, failures, route_correct, failure_list_match.
- per_field_accuracy: per field, matches, n, proportion, wilson_95.
- all_fields_match: matches, n, proportion, wilson_95.
- routing_split: per route, count, n, proportion, wilson_95.
- confusion_table, wrong_route_invoices, failure_list_mismatch_invoices.
- human_queue_precision and human_queue_recall: numerator, denominator, n, value, wilson_95.
- failure_type_counts.
- comparison: "no comparison".
- threshold_signals.
- limits: list of strings.

## Expected can-fail signals, fixed now
Each proof runs in a scratch copy of the committed tree. The committed outputs do not change.
- (a) Change one extracted field in a scratch copy of the WP-4 result, and measure the scratch copy. That field's match count drops by one against the committed record.
- (b) Change one route from fail to pass in a scratch copy. The confusion table lists that invoice in wrong_route_invoices.
- (c) Change one route to human-review in a scratch copy. The human-queue precision denominator becomes 1, and the value is a number, not "undefined".
- (d) Feed the Wilson function known inputs and compare with hand-computed values. Inputs: k=8, n=10 gives about [0.490162, 0.943318]. k=0, n=32 gives about [0.000000, 0.107179]. k=32, n=32 gives about [0.892821, 1.000000]. k=0, n=0 gives null.

## Predictions, written before the first scored run
- Each of the nine fields matches on 32 of 32 invoices. all_fields_match is 32 of 32.
- Routing split: pass 24, fail 8, human-review 0.
- Wrong-route invoices: none. Failure-list mismatches: none.
- Human-queue precision: undefined, n 0. Human-queue recall: undefined.
- Failure types: each of the four types found 2, expected 2.
- A wrong prediction is recorded as a result. After the first scored run, the seat does not change the extractor, the validator, the router, or any adapter to improve a measurement.

## Not set in this packet
- Measurement bars for per-field accuracy, routing correctness, and human-queue precision. Russell's open decision.
- The routing threshold. Russell's open decision.
- Scope B. OPEN.
- Other invoice layouts (FU-L03-W2-2). Out of scope.
