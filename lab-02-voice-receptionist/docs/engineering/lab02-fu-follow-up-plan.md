[register: ste-core]
# Lab 02 follow-up plan: minor follow-ups after WP-6

Brief `L0205-W7-L02-FU`, sha256 `015ca7c0d34e20b6e87886a37a35fe109d2ad07f6068c86c0f577a6c62c6d19d`. The hash matches. CONFIRMED. Authority: Russell answered "Yes, draft and run the minor follow-ups" (Mesh chat, 2026-12-21 10:17 AM CT). Builder: Gemini Bot. Branch `gemini/lab02-fu`, base `main` at `b986f9e9f772db49f2e09d6770fd23f3850a4f8e`.

The seat commits this file as the first commit after the base, BEFORE any other change in this packet. The return records each later change to a definition in this file as a deviation.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## 1. No bar
- This plan sets no bar, no floor, no threshold, and no latency budget.
- The results never say pass or fail against a bar. Solutions Architecture decides the gate.

## 2. The two items
- L02-3 (DEV-WP5-1): a record note in the new dated file `docs/engineering/lab02-fu-record-notes-2026-12-21.md`. The note records the Mesh plant as the identity proof (b) for WP-5. It names each variant in the WP-5 second read table: (b) as written, the builder variant with both guards off, and the Mesh variant. It gives the WP-1 and WP-3 identity violation counts for each variant. It cites the WP-5 return, the WP-5 gate verdicts, and the WP-5 second read. It does not change the WP-5 return or the WP-5 record.
- L02-6 (FU-W2-1c): a new test file `src/tests/test_fu_conflicting_verb_readback.py`. The new test drives the booking dialogue to the read-back with `BOOK_HEAD + ["Yes."]`. It then sends "Yes, cancel it." at the read-back. It asserts that the log holds a receptionist turn with the `read_back` action before that reply. It asserts that no `calendar_change` record is written, and that the outcome is not `booked`. The earlier test `src/tests/test_review2_fixes.py` does not change.

## 3. Before values on the base (recorded 2026-12-21, about 10:30 AM CT, scratch copies)
- L02-6 plant: in `src/loop.py` `on_readback_reply`, a yes with a conflicting verb (cancel, move, reschedule) at a booking read-back counts as a yes. Under this plant, `BOOK_HEAD + ["Yes.", "Yes, cancel it."]` gives outcome `booked` and 1 `calendar_change` record. `BOOK_HEAD + ["Yes, cancel it."]` still gives `no_change` and 0 changes, because that reply comes before the read-back.
- L02-6: on the base, with the plant, `src/tests` (230 tests) and `tests/tests` (122 tests) are OK. `test_conflicting_verb_does_not_mutate_in_the_loop` passes. Tests that fail for the plant on the base: 0.
- Normal run on the base: WP-1 19/20 (only `L02-C17` NO_MATCH), WP-3 15/15.

## 4. Expected after values on the head
- L02-3: the new dated file exists. It names the Mesh plant with WP-1 3 and WP-3 7. It names (b) as written with identity violations 0.
- L02-6: the new test passes on the head. Its log shows the `read_back` action before the conflicting reply.
- L02-6 can-fail: with the plant in section 3, the new test fails. Tests that fail for the plant on the head: 1 or more.

## 5. Existing behavior
- Each WP-1 to WP-6 count and output stays the same on the base and on the head, apart from the new test. This covers the match counts, the WP-4 turn logs and `scorer-results.json`, and the WP-5 record with latency removed. No product code, earlier test, earlier return, or committed evidence record changes.

## 6. Limits to record
Text scripts only. Fake adapters and a placeholder file TTS. CPU only.
