# Decisions recorded after the plan (rev r1 is unchanged)

The plan records in this folder (`00-state.md` to `05-...md`, `AGENTS.snippet.md`) are verbatim copies and each matches its manifest sha256, so they are not edited. Decisions made after them are listed here and in `deviations.md`. Where a decision and the plan text disagree, the decision applies.

Source of the three decisions below: Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026. Verified by Mesh in its transcript.

| Decision | Supersedes in the plan text | Where recorded |
|---|---|---|
| A-1: the live run is waived; the stub result (NOT RUN, static read only) stands | WP-1 field 7 "Also: A-1 test" (05-work-packets-and-returns.md); 02-decisions.md A-1 watch route; 01-frame-and-understand.md A-1 test at WP-1 | DEV-7; `tests/a1-record.md` |
| DEV-3: the checker script stays | WP-1 field 3 "no code" exclusion, for `tests/harness/verify_test_set.py` only | DEV-8 |
| The ER-3 retrieval pass bar for WP-4 (the bar PO-1 measures) is 12 of 16 answerable questions (75%) | "15 of 20 test questions (hit_rate@4 >= 0.75)" in ER-3 (00-state.md); PO-1 in 04-design-and-proofs.md names the metric but no number | DEV-9 |

Other recorded decisions that already apply (not new): corpus = Project Gutenberg #43 (DEV-1); runtime = the Mesh computer (DEV-4); CI workflow approved (DEV-6); passage unit = paragraph, cited by source + section heading (ER-2 option a, answered 2026-12-12).
