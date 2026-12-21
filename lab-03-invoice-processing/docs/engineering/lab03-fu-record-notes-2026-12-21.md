[register: ste-core]
# Lab 03 follow-up record notes (2026-12-21)

Packet: L0205-W7-L03-FU. Branch: gemini/lab03-fu.
This note records L03-3, L03-4, and WP6-DEV-2. It changes no code, no earlier plan, no earlier record, and no detector. It sets no bar, floor, threshold, or routing threshold.

## L03-3 can-fail timing

The WP-5 expected signals (a) to (d) were fixed in pre-registration commit `ac463ac5` at 12:58:54 AM CT on 2026-12-21, before any result. The first scored record is dated 12:59:49 AM CT by file birth time. The first can-fail log `canfail-1.txt` is dated 1:01:10 AM CT (mtime), and its header names head `27787040`.

Because the proofs ran after the first scored record, the WP-5 objective order "before any result counts" is not met as written. The expected signals were fixed before any result, so the proofs could not be fitted to the results.

The WP-6 plan commit `f06fa317` at 7:28:35 AM CT wrote its can-fail signals before the code.

Sources:
- PA WP-5 gate `/workspace/pa-l03-wp5/gate.md` lines 27 to 31
- DE WP-5 verdict `/workspace/debug-examiner/L03-WP5-verdict.md` lines 25 to 32
- RT-6 carried table
- `docs/engineering/returns/RT-6-lab03-wp6-return.md` section "Hardening plan timing"

## L03-4 not-blind limit

`docs/engineering/wp5-preregistration.md` line 9 says the seat read the ground-truth labels before it wrote its expectations. The WP-5 return does not state this limit. The WP-5 predictions were not blind.

Sources:
- `docs/engineering/wp5-preregistration.md` line 9
- PA WP-5 gate `/workspace/pa-l03-wp5/gate.md` line 33
- DE WP-5 verdict `/workspace/debug-examiner/L03-WP5-verdict.md` line 37
- RT-6 carried table

## WP6-DEV-2 plan sentence against the numeric-only detector

The WP-6 hardening plan reason sentence states:

> "A number in a field that normally holds a string, or a string in a field that normally holds an integer, is an unusual value. It is listed for information."

The detector (`tests/wp6_signals.py:detect_threshold_signals_wp6`) lists finite numbers only. `records[0].line_items[0].quantity = "5"` is not listed. The plan also says:

> "A string amount is never listed, because a string is not a number"

The detector follows the numeric scope. The detector and the WP-6 plan are not changed.

Sources:
- `docs/engineering/wp6-hardening-plan.md` lines 58 to 59
- RT-6 WP6-DEV-2 `docs/engineering/returns/RT-6-lab03-wp6-return.md`
- WP-6 second read F1 `/workspace/labs-02-05/review/L03-WP6-codex-second-read-report.md` line 65
- PA WP-6 gate `/workspace/pa-l03-wp6/gate.md` line 54
- DE WP-6 verdict `/workspace/debug-examiner/L03-WP6-verdict.md` line 50

## Limits

- The `fake_ocr` path returns invoice text as written, so measurements do not cover OCR errors.
- The corpus uses one fixed invoice layout.
- The scan has a text-guard limit. The scan reads source text only.
- No bar, floor, threshold, or routing threshold is set.
