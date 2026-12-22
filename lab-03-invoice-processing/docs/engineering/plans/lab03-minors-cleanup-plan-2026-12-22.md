[register: ste-core]
# Lab 03 MINOR cleanup plan (L03-MINORS-CLEANUP), 2026-12-22

Brief: /workspace/labs-02-05/briefs/L03-MINORS-CLEANUP.md, sha256 607632e32196dc3c7569338645b250b33c9bc12662b74a78cd560b2aaf2c4c51.
Base: 3f6a391e979acf62541d1c48e1ca61a1f541724d. Branch: gemini/lab03-minors-cleanup.
This plan is the first commit after the base. It sets no bar, no floor, and no routing threshold.

## Items

| Id | File | Planned change |
|---|---|---|
| F1-A | src/gemini_client.py | Parse each ledger line with an object_pairs_hook that rejects a duplicate key in any JSON object. Raise LedgerCorruptedError. |
| CB-1 | src/gemini_client.py | Refuse a non-UTF-8 or non-JSONL ledger file with ledger_damaged and 0 calls. Do not append to that file. |
| R-A | src/run_scope_b_ocr.py | In LAY-7 mode, refuse a protected --out-dir with exit 2, 0 calls, and no file written. |
| G-A | src/render_lay7_images.py | Refuse a symlinked fixtures/images/lay7 in the default write and in --check-disk. Check the full manifest schema in --check and --check-disk. Refuse a duplicate file_name in --check. |
| K-A | tests/compare_lay7_images.py | Check each OCR text sha256 against the recorded ocr_text_sha256. Re-extract each OCR text. Exit 2 on a difference or an absent file. |
| LAY-5 | src/layout_adapter.py | In _normalize_lay5, clean the currency of a 5-field pipe item row after the first trailer label. |
| O2a, O2b, O2c | src/layout_adapter.py | In _normalize_lay3, turn a malformed LAY-3 item row after Subtotal: into a malformed pipe item. |
| N1-FU-09 | src/extractor.py | In the post-Subtotal: scan, keep a pipe row with no spaces around the pipes as a malformed item. |
| T | tests/test_minors_cleanup.py | New stdlib tests for each item and each control. |
| C1 | tests/test_n1_fu.py | Edit test_13 only, to assert fail (Mesh decision C1 option (a)). |

## Mesh decisions on C1 and C2

- C1: option (a). Update test_13 in tests/test_n1_fu.py only, to assert fail after the LAY-5 fix. Do not edit any other test in tests/test_n1_fu.py.
- C2: option (a). Refuse fixtures/images, fixtures/images/lay7, fixtures/images/scope-b, and paths inside fixtures/images/lay7. Keep the other LAY-7 run folders.

## Base probe results (clean export of 3f6a391e, unshare -rn, GEMINI_API_KEY unset)

The seat reran the Mesh probe scripts in /workspace/labs-02-05/review/om100-minors-probes/. The results agree with the brief table. OBSERVED.

| Id | Probe | Base result |
|---|---|---|
| F1-A | Duplicate estimated_usd key | ok=True, 1 mocked call. The last value wins. |
| F1-A | Duplicate other key | ok=True, 1 mocked call. |
| CB-1 | PNG bytes as the ledger | ledger_damaged=True, 0 calls. The file grows from 520 to 969 bytes. |
| CB-1 | Plain text as the ledger | ledger_damaged=True, 0 calls. The file grows from 25 to 450 bytes. |
| CB-1 | Array JSON line | ledger_damaged=True, 0 calls. The file grows. |
| CB-1 | Malformed JSON and truncated row | 0 calls. The ledger_damaged row is appended. |
| R-A | LAY-7 --out-dir fixtures/images, fixtures/images/lay7, fixtures/images/scope-b | Exit 0, 96 mocked calls, new files written. |
| R-A | LAY-7 --out-dir fixtures/images/lay7-run, lay7-safe | Exit 0, 96 mocked calls. |
| G-A | Symlinked fixtures/images/lay7 | Default write exits 0 and writes 96 PNGs to the target. --check-disk exits 0. |
| G-A | Changed variant, params, image_file, or top-level packet | --check exits 0. --check-disk exits 0. |
| G-A | Duplicate file_name | --check exits 0. --check-disk exits 1. |
| K-A | Edited OCR text file | Compare exits 0. Transcript exact 95. |
| K-A | Removed OCR text file | Compare exits 0. Transcript exact 95. |
| K-A | Changed recorded ocr_text_sha256 | Compare exits 0. Transcript exact 96. |
| K-A | Edited stored extraction | Compare exits 0. All fields 95. |
| LAY-5 | 4 \| Extra item \| 1 \| $30.00 \| $30.00 after Subtotal: on LAY-5-INV-005 | 4 items. Route human-review. |
| O2a, O2b, O2c | Malformed LAY-3 rows after Subtotal: on LAY-3-INV-003 | 3 items. Route pass. |
| N1-FU-09 | 3\|Extra item\|1\|30.00\|30.00 after Subtotal: on LAY-1, LAY-3, and WP-1 | Item dropped. Route pass. |
| Control | Valid LAY-3 space row after Subtotal: | 4 items. Route fail. |
| Control | Note Thank you for your business after Subtotal: | Base count. Route pass. |
| Control | F3_label_then_item_before_subtotal_LAY3 | 3 items. Route human-review. |

## CB-1 file rule

The client reads the ledger bytes before it refuses.
1. If the file does not exist, or it has no non-empty line, it is an empty ledger. Keep the base behavior.
2. If the bytes are not valid UTF-8, the file is not a ledger. Refuse with ledger_damaged and 0 calls. Do not append.
3. If the bytes are valid UTF-8, read each non-empty line.
   - If at least one non-empty line is a JSON object, the file is a JSONL ledger. If a later check fails, it is a damaged JSONL ledger. Append the ledger_damaged row, as on the base.
   - If no non-empty line is a JSON object, and at least one non-empty line starts with { (a truncated or malformed JSON row), the file is a damaged JSONL ledger. Append the ledger_damaged row.
   - If no non-empty line is a JSON object, and no non-empty line starts with {, the file is not JSONL. Refuse with ledger_damaged and 0 calls. Do not append.

Known conflict (OPEN for the gate): the earlier test test_damaged_ledgers_fail_closed_and_record_refusal in tests/test_lay7_images.py asserts that the ledger_damaged row is appended for invalid_utf8 and for a non-dict JSON array line. Rule 3 of the brief says not to append to a non-UTF-8 file. Rule 4 says a file is not JSONL when no non-empty line is a JSON object. Rule 18 forbids an edit to that earlier test. The seat records the result of this conflict in RT-13.

## R-A guard

In LAY-7 mode only, after the existing safe-path check, resolve --out-dir. If the resolved path is inside the lab folder, and it equals lab_root/fixtures/images, lab_root/fixtures/images/lay7, or lab_root/fixtures/images/scope-b, or it is inside lab_root/fixtures/images/lay7, print an error, exit 2, make 0 calls, and write no file. Keep the default fixtures/images/lay7-run, each earlier test out dir, the clean image set, and a path outside the lab folder.

## K-A re-extraction path

The LAY-7 runner stores extracted = extract(ocr_text, image_id) from src/extractor.py. The compare re-extracts each present OCR text with the same call, extract(ocr_text, image_id). It compares the re-extracted record with the stored extracted record by deep equality. It exits 2 on a difference.
For each item with ocr_status ok, the OCR text file must exist. Its sha256 must equal the recorded ocr_text_sha256. Else the compare exits 2.
On an intact run, the compare output stays the same as on the base, apart from new integrity fields.

## Item row rule (O2a to O2c and N1-FU-09)

Extractor, after Subtotal: a later line that is not a label line is an item row when it contains | (with or without spaces around the pipes), or when it is a 5-column space row with a positive integer first column. A line with no pipe stays as on the base.

LAY-3 adapter, after Subtotal: a later line that is not a label line is a LAY-3 item row when one of these holds:
- The line splits on runs of two or more spaces into 2 or more columns, and the first column is a positive integer (O2a).
- The line splits on runs of two or more spaces into 5 columns, and at least one column is a money value (O2b).
- The single-space tokens of the line start with a positive integer, and the last two tokens are money values (O2c).
The adapter rewrites such a malformed row as a pipe row, so the extractor records it as a malformed item. A valid 5-column row with a positive integer first column keeps its base form. The notes in the CodexBot list (Thank you for your business, Approved by: J. Doe, Notes: paid, PO 12345, Bank: 1234 5678, Ref  1  2  3  4, Discount   0.00, ---, =====) do not match these forms.

## Tests

tests/test_minors_cleanup.py covers each of the 10 items with at least one test that fails on the base and passes on the head. It covers the controls in item definition 25 and the non-regression checks in item definition 26. It writes only to temporary folders, uses a mocked transport, and makes no network call.
