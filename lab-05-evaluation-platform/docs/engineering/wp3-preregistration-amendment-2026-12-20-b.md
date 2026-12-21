[register: ste-core]
# Lab 05 WP-3 pre-registration amendment b, 2026-12-20

- **Status:** dated amendment. It is a new file. It does not edit `docs/engineering/wp3-preregistration.md` or `docs/engineering/wp3-preregistration-amendment-2026-12-20.md`.
- **Amends:** amendment `wp3-preregistration-amendment-2026-12-20.md`, section 1 item 3, and the row checks for CF-CTRL and the evidence cases.
- **Brief:** `L0205-W3-L05-WP3`, sha256 `58b93f2cf9543b2daf24bc7eb682477dd65ae7961159bde4984dfdbf4fed6380`.
- **Source:** read-only review rounds 6 and 7 (`claude-opus-5-5`, medium).

## 1. Outcomes of a case that does not match

Amendment a, section 1 item 3, gives every unmatched case the outcome `grader_gap`. Rule 19 defines a grader gap as a planted regression that does not go red. A control that goes red is a false alarm. A CF-FROZEN case that does not refuse is a broken refusal guard. A validator exception is an error.

New outcomes:
1. `detected`: the case matched its expected signal.
2. `grader_gap`: an unmatched planted regression case. These are CF-EV-RH, CF-EV-GR, CF-EV-CV, CF-REC-BLEND, CF-REC-NOPQ, CF-REC-MISSPAIR, CF-REC-BASE, and the probes CF-FU3, CF-FU4, CF-FU6.
3. `control_red`: an unmatched CF-CTRL.
4. `guard_failed`: an unmatched CF-FROZEN.
5. `rejected_other_reason`: a probe record that the validator rejected, but not for the reason that the follow-up is about.
6. `error`: a row whose validator call raised an exception. The exception stays in the observed signal.

`not_matched_case_ids` lists every row whose outcome is not `detected`. `gap_case_ids` lists only the `grader_gap` and `rejected_other_reason` rows. The command prints `GRADER GAP <case id>` for each gap. It prints `NOT MATCHED <case id> (<outcome>)` for each other not-matched row. The exit code rule of amendment a does not change.

## 2. Stricter row checks

1. CF-CTRL also requires that no row for a pair in a diff's own baseline is other than `unchanged`. It requires that each diff has one row for every pair in the union of the baseline pairs.
2. Each evidence case also requires that the planted pair is the only row that is not `unchanged` across both diffs, and that each diff has one row for every pair in the union.
3. A pair that is in the other baseline only is `added` by design. The check does not count such an `added` row as a change.
