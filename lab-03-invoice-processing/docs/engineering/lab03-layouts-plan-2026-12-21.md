[register: ste-core]
# Lab 03 other invoice layouts packet plan (L03-LAYOUTS, FU-L03-W2-2)

Packet: L03-LAYOUTS. Seat: Gemini Bot. Branch: `gemini/lab03-layouts`. Base: `main` at `b594efc828daa3353224145b888b480e1d67e72a`.
Authority: Mesh brief `/workspace/labs-02-05/briefs/L03-LAYOUTS.md`, sha256 `211302b36f7ee54e94535242431a86ecdad527ecafc45e55c451d6506628b170`. Russell approved the issue (Mesh chat, 2026-12-21 5:32 PM CT).
Plan: `/workspace/labs-02-05/plan/lab03-other-layouts-plan.md`, sha256 `724dc7950ce8e80cf01c8587c69080504d10ad3423e04ac1a0a64844cae8db5d`.
Timing: this plan is the first commit after the base. No layout fixture, adapter, runner, compare script, test, output, README section, or return exists at this commit.
This plan sets no bar, floor, threshold, or routing threshold. It picks no threshold.

## Layouts and planned fixture counts
| Id | Layout | Planned fixtures | Labeled failure |
|---|---|---|---|
| LAY-1 | Header fields in a different order. Control case. | 4 | 1 (`wrong_total`) |
| LAY-2 | Label synonyms and lowercase labels | 4 | 1 (`date_out_of_range`) |
| LAY-3 | Space-aligned table with a column header row, no `Line Items:` | 4 | 1 (`unknown_vendor`) |
| LAY-4 | Two columns: header pairs on one line, totals on one line | 4 | 1 (`tax_mismatch`) |
| LAY-5 | Other value formats: date `MM/DD/YYYY`, money with `$` or thousands commas | 4 | 1 (`wrong_total`) |
| LAY-6 | Multi-page: repeated header, page footer, "continued" line | 4 | 1 (`date_out_of_range`) |
| UNK | Unknown layout, expected route `human-review` | 2 | none planned |
Total planned: 26 fixtures. The unknown-layout count is 2.

Each fixture reuses the printed data of one WP-1 invoice. The ground truth names the source invoice id. The labeled failure keeps its printed values as printed, with the failure in the printed values.
All WP-1 money values are below `1000.00` (CONFIRMED by read of `tests/ground-truth.json`). So a LAY-5 fixture can print a thousands comma only with a leading zero group, for example `0,097.20`. The plan allows this form. The adapter removes the comma and keeps the digits as printed.

## Current behavior of `src/extractor.py` on each layout (OBSERVED, scratch probe of `INV-001` variants on the base `b594efc8`)
| Variant | Fields read | Missing | Route today |
|---|---|---|---|
| WP-1 template | all | none | `pass` |
| LAY-1 header order changed | all | none | `pass` |
| LAY-2 synonyms (`Invoice No:`, `Vendor No:`, `Supplier:`, `Date:`, `currency:`, `Items:`, `Sub-total:`, `Amount Due:`) | `tax` only | `invoice_id`, `vendor_id`, `vendor_name`, `invoice_date`, `currency`, `line_items`, `subtotal`, `total` | `human-review` |
| LAY-3 space-aligned table | header and totals | `line_items` | `human-review` |
| LAY-4 two columns | `currency`, line items | `vendor_id`, `invoice_date`, `subtotal`, `tax`, `total`. `invoice_id` gets the wrong value `"INV-001             Vendor ID: V-001"`. `vendor_name` gets the wrong value `"Alderbrook Paperworks Ltd.Invoice Date: 2026-01-05"`. | `human-review` |
| LAY-5 `01/05/2026` and `$` money | ids, vendor, `currency`, line numbers, quantities, unit prices | `invoice_date`, line amounts, `subtotal`, `tax`, `total` | `human-review` |
| LAY-6 multi-page | header and totals, first line item | false line items for the "continued" line, the page footer, and the repeated header | `human-review` |
| UNK free-form bill | none | all fields | `human-review` |

## Design
1. Fixtures go in `fixtures/layouts/`, with `ground-truth.json` and `manifest.json`. Each ground truth entry records the layout id, the source invoice id, the printed values as printed, the same values in the WP-1 record format, and the expected route.
2. `src/layout_adapter.py` is the one new `src/` file. `adapt(text)` returns `(layout_id, record)`. The layout id is `WP-1`, `LAY-1` to `LAY-6`, or `unknown`.
3. The adapter detects a layout by its printed form only. It never reads a file name.
4. The adapter can call `src/extractor.py` for the WP-1 template and LAY-1. It writes values in the WP-1 record format. It does not recompute or correct a value.
5. For an unknown layout, the adapter adds a `missing` entry with reason `unknown layout`. The unchanged validator counts any extra `missing` entry as a missing field (CONFIRMED by read of `src/validator.py`). The unchanged router sends a missing field to `human-review`.
6. `tests/run_layouts.py` reads each fixture through `src/fake_ocr.py`, calls the adapter, runs the validator and router, and writes `outputs/layouts-result.json` or the `--out` path.
7. `tests/compare_layouts.py` compares records and routes with `fixtures/layouts/ground-truth.json`. It gives counts for each layout and each field, and route counts, with n.
8. `tests/test_layouts.py` holds the new tests. The tests write only to temporary folders.
9. A new README section at the end of `lab-03-invoice-processing/README.md` names the new files.
10. The return is `docs/engineering/returns/RT-8-lab03-layouts-return.md`.

## Can-fail proofs (scratch copies)
- (a) Change one byte of a layout fixture. The manifest check or a new test fails.
- (b) Change one expected value in a scratch copy of the layout ground truth. The compare check fails.
- (c) Make the adapter treat an unknown layout as known. A new test fails.

## Limits to record
Text layouts only. The fake OCR path. Synthetic data only. 3 to 4 fixtures for each layout. No LAY-7 baseline.
