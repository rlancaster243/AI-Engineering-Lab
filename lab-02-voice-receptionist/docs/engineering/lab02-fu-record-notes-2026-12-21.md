[register: ste-core]
# Lab 02 record note: DEV-WP5-1, the Mesh plant as the identity proof (b) for WP-5

Date: 2026-12-21.

## Source
- `RT-L02-WP5-return.md` line 128 records DEV-WP5-1 (sha256 `1240e9a7abf4c06fcf98486858c215c7d597a6d1630599af46e60b58fca939d3`).
- The RT-L02-WP6 carried table states that WP-6 wrote no DEV-WP5-1 note.

## Acceptance 13 (b)
Acceptance 13 (b) of the WP-5 brief turns off the identity guard in a scratch copy and plants a case that mutates before identity. The identity violation count becomes more than 0.

## Variant counts per path
These counts are recorded from the WP-5 CodexBot second read table (CONFIRMED by CodexBot there). This packet did not rerun them.

| Variant | Scratch change | WP-1 identity violations | WP-3 identity violations |
|---|---|---|---|
| (b) as written | enforce_identity=False, unsafe_mutate_before_identity=True, read-back guard on | 0 | 0 |
| (b) builder variant | both guards off, early switch on | 3 | 7 |
| (b) Mesh variant | identity guard off, read-back guard on, early switch on, mutate sets _confirmed when it is None | 3 | 7 |

For (b) as written, 17 mutate calls are rejected with `no_confirmed_readback` per path.

## Record
The Mesh plant is the identity proof (b) for WP-5. It keeps the read-back guard flag on, so the identity count does not depend on turning the read-back guard off. It gives WP-1 3 and WP-3 7.

## Cause
At WP-5, `tools.ToolLayer.mutate` checked identity first, then the read-back. The early mutation runs before any read-back, so `_confirmed` is `None`. With the read-back guard on, mutate rejects it with `no_confirmed_readback`.

## Ratings
PA WP-5 gate, DE WP-5 verdict, and CodexBot second read rate DEV-WP5-1 MINOR, 3 yellow.

## Citations
- `RT-L02-WP5-return.md` line 128 (sha256 `1240e9a7abf4c06fcf98486858c215c7d597a6d1630599af46e60b58fca939d3`).
- PA WP-5 gate `/workspace/pa-l02-wp5/gate.md` lines 41 to 45 (sha256 `6c2414dc315d73ac29d0d5a3b725d8ad59acfe6a9b24a5572060456664aab661`).
- DE WP-5 verdict `/workspace/debug-examiner/L02-WP5-verdict.md` line 38 (sha256 `26d0e59cf23e03492b7251efe8875456733f1c536e324fd146fbcab7d7620644`).
- WP-5 CodexBot second read `/workspace/labs-02-05/review/L02-WP5-codex-second-read-report.md`, DEV-WP5-1 section (sha256 `0de38e29f4afc4a49e4d071ca9dda2f2a5e35f120b8699be2cd4265592b63bff`).

## Scope
This note does not change `RT-L02-WP5-return.md`. This note does not change `docs/engineering/returns/evidence-wp5/measurement-record.json`. No code changed. No bar is set here.
