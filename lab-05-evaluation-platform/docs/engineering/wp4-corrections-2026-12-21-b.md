[register: ste-core]
# Lab 05 WP-4: corrections, 2026-12-21 (b)

This is a new file. It does not edit any earlier WP-4 file. It records review round 5 findings. Label: OBSERVED.

1. **MINOR, citation.** `grader-contract-amendment-2026-12-20-wp4.md` item 5 cites "(4.1, last bullet)" for the judged-row rule. In `grader-contract.md` section 4.1, the judged-row rule is the second of three bullets. The last bullet is about `per_dimension_counts`. Read the citation as "4.1, second bullet".
2. **NIT, date.** `wp4-preregistration-amendment-2026-12-20-c.md` has 2026-12-20 in its name and title. It was first committed in `80047a1` on 2026-12-21 at 00:01 CT.
3. **NIT, proof (b) script.** `src/canfail_lab05_wp4.py` copies the lab into scratch for proof (b), but runs the worktree command against the scratch register. The run is read-only. The error filter `"agent" not in e` also matches the text `agent_reference`. Neither point changes the result of proof (b) with this plant. Recorded, not changed.
4. **NIT, `human_n`.** `wp4-human-label-format.md` item 3 says `human_n` is the number of item lines. The harness counts only items that both the judge and the human reviewer labelled. The two counts are equal while the judge file covers all 19 items.
