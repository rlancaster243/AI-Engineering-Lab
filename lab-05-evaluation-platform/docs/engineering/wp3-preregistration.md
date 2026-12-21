[register: ste-core]
# Lab 05 WP-3 pre-registration: can-fail suite (planted regressions must go red)

- **Status:** pre-registration for Lab 05 WP-3. This file is the first commit after the base. It is committed before the first scored run of this packet. A later change is a dated amendment in a new file. This file is not edited after this commit.
- **Authority:** brief `L0205-W3-L05-WP3` (`/workspace/labs-02-05/briefs/L0205-W3-L05-WP3.md`, sha256 `58b93f2cf9543b2daf24bc7eb682477dd65ae7961159bde4984dfdbf4fed6380`, checked before the start). Mesh issued the brief. Russell's approval is [REPORTED] by the parent agent and is not checked again by the builder.
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-wp3`, base `main` at `171ac901c7b3aa9d7a34617737198d47d411960e`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **What ran before this commit:** read-only inspection and the restore step only. The operator read the brief, the WP-2 return, the WP-2 pre-registration, the WP-2 amendment, the WP-2 source, `frozen/check_frozen.py`, the manifest, the frozen WP-8 can-fail pattern, and the structure of the WP-6 mapping files. The operator restored the 7 untracked frozen files in the new worktree with the restore step from amendment 1. Then `python3 -B frozen/check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0. The operator ran the WP-2 scorers in memory once to list which questions score `hit` or `pass`. No planted case ran. No can-fail suite exists yet.

## 1. Rules

1. The suite copies the frozen evidence and the WP-2 records into a scratch directory. It plants each change only in the scratch copy.
2. The suite never writes to `frozen/lab-01/` in the worktree or in the export.
3. The restore step runs from `lab-05-evaluation-platform/` before each check. Then `check_frozen.py` must exit 0.
4. The suite does not change a scorer, the diff, or the validator to make a planted case go red (brief rule 19). A planted case that does not go red is a recorded grader gap.
5. No numeric threshold, no measurement bar, no catch-rate bar. The catch rate is WP-5.
6. No LLM judge, no paid service, no network.
7. The can-fail record holds one row per case. It holds no blended score.
8. WP-3 does not build the partial `abstain_correct` scorer.

## 2. Planted cases and expected signals (registered before the first scored run)

Each case has an expected signal. A case is `DETECTED` when the observed signal matches the expected signal. The case ids are fixed here. The worker may add a case. The worker may not remove a case or change an expected signal without a dated amendment.

| Case id | Group | Planted change (scratch copy) | Expected signal |
|---|---|---|---|
| CF-CTRL | control | none | The diff has no `regressed` row. The case is green. |
| CF-EV-RH | subject evidence | In `wp8/output/rank.opt1.jsonl`, set `gold_rank` to null for Q01, which is a `retrieval_hit` hit. | The diff of the scratch run against baseline `lab01-wp8-retrieval-best-arm` shows `regressed` for (Q01, `retrieval_hit`). |
| CF-EV-GR | subject evidence | In a WP-6 mapping file, set `script_pass` to false for one claim of Q02, which is a `grounding` pass and is not a vacuous pass. | The diff of the scratch run against baseline `lab01-wp6-generator-grounding` shows `regressed` for (Q02, `grounding`). |
| CF-EV-CV | subject evidence | In a WP-6 mapping file, make one citation invalid for one claim of Q01, which is a `citation_valid` pass with checked citations. | The diff of the scratch run against baseline `lab01-wp6-generator-grounding` shows `regressed` for (Q01, `citation_valid`). |
| CF-REC-BLEND | records | Add a top-level blended score key to a run record. | The validator rejects the record. |
| CF-REC-NOPQ | records | Remove `per_question` from a diff record. | The validator rejects the record. |
| CF-REC-MISSPAIR | records | Remove one `per_question` row from a diff record. | The validator rejects the record. |
| CF-REC-BASE | records | Change one byte of the baseline record that a diff names. | The validator rejects the diff. |
| CF-FROZEN | frozen file | Change one byte of a restored frozen file in a scratch copy of the lab, after the restore. | The can-fail command refuses to run with a non-zero exit and writes no record. |
| CF-FU3 | records (FU-L05-WP2-3) | Put an integer under a neutral key in a detail map, for example `"note": 75` in `detail.fail_statuses`. | Record whether the validator rejects it. A miss is a grader gap. |
| CF-FU4 | subject evidence (FU-L05-WP2-4) | Change the unchecked citation id of F01, which passes `citation_valid` with `citations_checked` 0, to an id that does not exist. | Record whether the diff shows `regressed` for (F01, `citation_valid`). A miss is a grader gap. |
| CF-FU6 | records (FU-L05-WP2-6) | Set `test_set.id` to another id and write a wrong `test_set.sha256`. | Record whether the validator rejects it. A miss is a grader gap. |

Notes:
- The WP-2 command pins the manifest sha256 and checks each evidence hash. A planted evidence change in a scratch copy breaks that hash. So the suite may score a scratch copy through the scorer modules and the diff module directly. The suite records how it does this. The suite does not change the WP-2 command.
- The CF-FROZEN case uses the one command of WP-3, which runs the restore check first.

## 3. Can-fail proof of the suite itself

In a scratch copy, disable one detection. For example, make the diff report `unchanged` for a planted miss. The suite must then report that case as not detected, and the command must exit non-zero. The return records the command and the output.

## 4. Exit codes of the can-fail command

- Exit 0: the restore check passed, each required case in deliverables 3 to 6 matched its expected signal, and the record is written.
- Exit non-zero: the restore check failed, or a required case did not match its expected signal.
- A grader gap in a follow-up probe (CF-FU3, CF-FU4, CF-FU6) is recorded with a label. The brief does not require these probes to go red.
