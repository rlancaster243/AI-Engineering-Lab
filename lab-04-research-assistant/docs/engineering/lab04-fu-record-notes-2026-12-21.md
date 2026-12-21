[register: ste-core]
# Lab 04 follow-up record notes

Date: 2026-12-21. Packet: L0205-W7-L04-FU.

## Scratch-flags order

The seat edited `TestScratchInputFlags` in `tests/wp5/test_wp5.py` in commit `f7179e17` (7:47:05 AM CT).
The seat reported the open point later in `mesh-report-v3-seat.md`.
Amendment 2 item 6 says to stop and report another earlier assertion that L04-1 makes wrong.
The gate read the edit as inside amendment 1 item 1.
The edit needs no revert.
Rating: MINOR, 3 yellow.

Sources:
- WP-6 second read `/workspace/labs-02-05/review/L04-WP6-claude-second-read-report.md` finding 1.
- PA WP-6 gate `/workspace/pa-l04-wp6/gate.md` finding 1.
- DE WP-6 verdict `/workspace/debug-examiner/L04-WP6-verdict.md` finding 1.

## L04-6

The `complete` definition changed after the build scored run.
The pre-fix code counts `complete` over all items.
The head code counts only expected-present items.
The change came after the build scored run to `/tmp` and before the record commit `6f904580`.
The WP-5 return lists the advisor fix.
The WP-5 return does not call the fix a deviation.
The pre-fix script on the head export gives the same record `ed5418b8`.

Sources:
- PA WP-5 gate `/workspace/pa-l04-wp5/gate.md` line 32.
- DE WP-5 verdict `/workspace/debug-examiner/L04-WP5-verdict.md` line 28.

## L04-7

The WP-3 scorer counts `found` as the complete conflicts among expected-present ids.
The head `complete` counts the same set.
The record shows baseline `found` 3 and `complete` 3.
The record shows cases `found` 0 and `complete` 0.
No number is wrong.
A reader can think that the two fields measure different things.

Sources:
- PA WP-5 gate `/workspace/pa-l04-wp5/gate.md` line 33.
- DE WP-5 verdict `/workspace/debug-examiner/L04-WP5-verdict.md` line 29.
