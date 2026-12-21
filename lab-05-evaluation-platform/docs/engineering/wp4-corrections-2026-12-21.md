# WP-4 corrections and clarifications, 2026-12-21

This file records four points from review round 4. It does not edit any amendment, the pre-registration, or the calibration record.

1. **Pre-registration amendment list.** `src/README.md` section 9 now lists `wp4-preregistration-amendment-2026-12-20-c.md` with the other pre-registration amendments.

2. **Contract citation in `grader-contract-amendment-2026-12-20-wp4.md` item 3.** The item cites "(contract 3.3, last bullet)" for the rule that a judged score never replaces a rule score. That bullet is the second-to-last bullet of contract 3.3. The amendment is left as committed. This file is the correction.

3. **One human label file only.** `check_register` rejects a register that lists more than one human label file. `wp4-human-label-format.md` item 5 does not say this. The limit is one human label file. Multi-reviewer label files are OPEN for Russell: whether to support them, and how to combine reviewers, is not decided.

4. **What `agent_agreement` is.** `agent_agreement` in the calibration record is the agreement of the two Lab 01 WP-6 agent readers of the same packet. It is not a new rater and not an independent check. It has no `independent` field, and the record bytes are unchanged. `judge_self_agreement` is marked `independent: false`.
