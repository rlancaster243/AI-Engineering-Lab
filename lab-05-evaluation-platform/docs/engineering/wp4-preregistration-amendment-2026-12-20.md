[register: ste-core]
# Lab 05 WP-4 pre-registration amendment, 2026-12-20

This is a new file. It does not edit `wp4-preregistration.md`. It records two changes to the harness made after a read-only review (round 1), both before the pre-registered can-fail outcomes were affected. Label: OBSERVED.

1. **Human label file location.** The pre-registration says the harness reads the four frozen Layer B files and no other label file (section 1, line "The harness reads no other label file"). That stays true while no human label file exists. When a human file is returned, the harness reads it from `docs/engineering/human-labels/` under the lab folder, outside `frozen/lab-01/`, checked against its register sha256, because a file outside the frozen set can not be read through the manifest reader and the manifest must not change. With no human file the default run is unchanged.
2. **Human writer test.** The pre-registered check (b) rejects a human-marked file whose writer is an agent seat. The harness now uses an allowlist: a human writer counts only if listed in `human_reviewers` in the register, which is empty now. The old agent-word check stays as a second filter. Proof (b) and its expected signal are unchanged. This is stricter than the pre-registered check, not weaker.
3. **Judged rows.** Check (a) is unchanged. The judged-row check also rejects a row whose label source is not `human` or whose `human_n` is below 1 (see the WP-4 contract amendment, items 5 and 8). Proof (a) gets one extra assertion for that.
4. **Human label format.** Defined in `wp4-human-label-format.md`. No pre-registered item set a format (the pre-registration marked it OPEN).

No bar is set. No pre-registered expected signal is dropped.
