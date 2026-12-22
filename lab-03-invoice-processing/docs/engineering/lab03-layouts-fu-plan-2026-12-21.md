[register: ste-core]
# Lab 03 layout adapter follow-up packet plan (L03-LAYOUTS-FU)

Packet: L03-LAYOUTS-FU. Seat: Gemini Bot. Branch: gemini/lab03-layouts-fu. Base: main at decf057797390f1067b5d189bb0c8e7b81cbdd59, the merge of PR 42.
Authority: Mesh brief /workspace/labs-02-05/briefs/L03-LAYOUTS-FU.md, sha256 d4864efbc54d1af9a3b05f9b5996359c96adbecc7cfd044b433c66fd1ddb7b75. Russell chose to bundle the three Lab 03 MINOR follow-ups (Mesh chat, 2026-12-21 9:31 PM CT, t2306u card).
Timing: this plan is the first commit after the base. No adapter change, test, README note, or return exists at this commit.
This plan sets no bar, floor, threshold, or routing threshold. It picks no threshold.

## Items
| Id | Item | Kind | Planned change |
|---|---|---|---|
| F1 | LAY-5 leading zero group reading | Note | Append a short note at the end of lab-03-invoice-processing/README.md. Record the same reading in RT-9. No code change. _clean_money stays unchanged. |
| F2 | A conflicting duplicate label routes pass on LAY-3 and LAY-5 | Code | In src/layout_adapter.py, LAY-3 and LAY-5 add a missing entry with reason "duplicate label" when a WP-1 label repeats. The unchanged validator and router then route human-review. |
| F3 | LAY-3 drops a printed item after an inserted label line | Code | In src/layout_adapter.py, LAY-3 adds a missing entry for a line item that comes after a label line inside the table, before Subtotal:. The result routes human-review. |
| T | Tests | Tests | New file tests/test_layouts_fu.py. No earlier test changes. |

## Base probe results (OBSERVED, scratch text on a clean export of decf0577)
The probes use layout_adapter.adapt, validator.validate_record, and router.route_record. They change no committed fixture.

| Probe | Scratch change | Base result |
|---|---|---|
| F2 LAY-3 Total: | Append "Total: 999.99" to LAY-3-INV-003 | Keeps 145.88, route pass |
| F2 LAY-3 Vendor ID: | Append "Vendor ID: V-999" to LAY-3-INV-003 | Keeps V-003, route pass |
| F2 LAY-5 Total: | Append "Total: 999.99" to LAY-5-INV-005 | Keeps 186.24, route pass |
| F2 LAY-5 Vendor ID: | Append "Vendor ID: V-999" to LAY-5-INV-005 | Keeps V-005, route pass |
| F2 LAY-3, LAY-5 same value | Append the same "Total:" line again | Route pass |
| F2 LAY-1 | Append "Total: 999.99", "Vendor ID: V-999", or the same "Total:" line to LAY-1-INV-001 | Route pass (base WP-1 behavior) |
| F2 LAY-2, LAY-4 | Append "Total: 999.99", "Vendor ID: V-999", or the same "Total:" line | "duplicate label", route human-review |
| F2 LAY-6 | Append "Total: 999.99" or "Vendor ID: V-999" to LAY-6-INV-006 | Conflict entry, route human-review |
| F2 LAY-6 same value | Append the same "Total:" line again | Route pass (LAY-6 flags a conflict only) |
| F3 extra item only | Insert "4   Extra item   1   30.00   30.00" before "Subtotal:" in LAY-3-INV-003 | 4 items, route fail |
| F3 label and extra item | Insert "Currency: XXX" and then the extra item before "Subtotal:" | 3 items, route pass |
| F3 other labels | Insert "Currency: USD", "Vendor: Other Co.", "Invoice ID: INV-999", "Vendor ID: V-999", or "Invoice Date: 2030-01-01", then the extra item | 3 items, route pass |
| F3 trailer labels | Insert "Total: 999.99" or "Tax: 1.00", then the extra item | 3 items, route fail |
| F3 Line Items: | Insert "Line Items:", then the extra item | Layout unknown, route human-review |
| F1 _clean_money | "$0,018.90", "$0,112.00", "$0018.90" | "18.90", "112.00", "0018.90" |

These results agree with the base table in the brief (OBSERVED).

## F1 reading (recorded, not changed)
_clean_money turns "$0,018.90" into "18.90". It keeps "$0018.90" as "0018.90". Packet plan line 23 of L03-LAYOUTS says that the adapter keeps the digits as printed, which gives 0018.90. Brief L03-LAYOUTS item 9 asks for the WP-1 record format. The layout ground truth records 18.90. The PA gate accepts 18.90 as format normalization. This packet records that reading and does not change the code.

## F2 duplicate choice
Choice: flag each repeat of a WP-1 label in LAY-3 and LAY-5, with the same value or with a different value. This is the LAY-2 and LAY-4 behavior. The reason is "duplicate label".
- The check reads the normalized lines of LAY-3 and LAY-5. A line counts for a label when its stripped text starts with that canonical WP-1 label.
- The second and each later line of the same label add one entry {"field": <field>, "reason": "duplicate label"}.
- LAY-1 and src/extractor.py stay unchanged. LAY-2, LAY-4, and LAY-6 stay unchanged.
- Risk: a duplicate label can change the detected layout. Each F2 probe must still detect LAY-3 or LAY-5, or route human-review. It must not route pass.

## F3 label coverage
- The table in LAY-3 ends at the first line whose stripped text starts with a WP-1 label (_WP1_PREFIXES, the canonical labels "Invoice ID:", "Vendor ID:", "Vendor:", "Invoice Date:", "Currency:", "Line Items:", "Subtotal:", "Tax:", "Total:").
- The check covers each of those canonical label lines. This includes "Currency: XXX".
- After that stop line, the check reads the following lines up to the first line whose stripped text starts with "Subtotal:". Each non-empty line in that range that does not start with a WP-1 label is a line item after an inserted label line. It adds one entry {"field": "line_items", "reason": "line item after label line"}.
- When the stop line is "Subtotal:" itself, the range is empty. So the committed LAY-3 fixtures keep their record and route.
- A lowercase label or a synonym, for example "currency: XXX", does not stop the table at the base. It changes detection to LAY-2, and the route is human-review at the base. The check does not change that path.
- The result must not route pass. The plan prefers human-review.

## Tests (tests/test_layouts_fu.py)
- F2: the appended "Total: 999.99" and "Vendor ID: V-999" on LAY-3 and on LAY-5 route human-review. The same append on LAY-1 keeps route pass.
- F3: "Currency: XXX" and then the extra item before "Subtotal:" in LAY-3-INV-003 routes human-review, not pass.
- Non-regression: all 26 committed layout fixtures keep their layout id, record, and route from outputs/layouts-result.json. LAY-2 and LAY-4 still flag a duplicate label.
- The tests write only to temporary folders.

## Files
- New: this plan, tests/test_layouts_fu.py, docs/engineering/returns/RT-9-lab03-layouts-fu-return.md with its evidence files.
- Edited: src/layout_adapter.py (F2 and F3 only), README.md in the lab folder (appended F1 note only).
- Protected: .github/, the root README.md, other lab folders, the WP-1 corpus, earlier tests, RT-1 to RT-8, fixtures/layouts/, fixtures/manifest.json, outputs/, and each other existing src/ file.
