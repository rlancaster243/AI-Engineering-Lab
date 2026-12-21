[register: ste-core]
# RT-3 - Lab 05 WP-3 return bundle (can-fail suite: planted regressions must go red)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no LLM judge, no network. Times are CT, Dec 20 2026.

## Requested (Mesh assignment ask-g7nksr; brief L0205-W3-L05-WP3)
Build the Lab 05 WP-3 can-fail suite on the merged WP-2 rule scorers and regression diff. Plant regressions in scratch copies of the frozen evidence or the records. Each planted regression must make the suite go red, per dimension and per question. Branch `claude/lab05-wp3`, base `main` at `171ac901c7b3aa9d7a34617737198d47d411960e`. Brief sha256 `58b93f2cf9543b2daf24bc7eb682477dd65ae7961159bde4984dfdbf4fed6380`. Local commits only. No push.

## Result (OBSERVED)
- Pre-registration: `docs/engineering/wp3-preregistration.md`. It is the first commit after the base (`7f87b25`, 20:45:27 CT). It holds only the pre-registration file. It lists the 12 planted cases and their expected signals. It sets no numeric threshold.
- Can-fail suite: `src/canfail_suite.py`. It copies evidence and records into a scratch directory. It plants each change only in the scratch copy.
- One command: `src/run_lab05_wp3.py`. It runs the manifest pin and `frozen/check_frozen.py` first. It refuses (exit 1, writes nothing) unless both pass.
- Can-fail record: `docs/engineering/returns/evidence/wp3-canfail-record.json` (`l05-canfail/1`). It holds one row per case. It holds no blended score.
- Suite self-proof: `src/selfproof_lab05_wp3.py`.
- Unit tests: `src/tests/test_canfail.py` (32 WP-3 tests).
- Dated amendments, as new files: `docs/engineering/wp3-preregistration-amendment-2026-12-20.md` and `docs/engineering/wp3-preregistration-amendment-2026-12-20-b.md`.
- WP-3 section in `src/README.md`.

## Attempted
The worker (`claude-sonnet-5-5`, medium) wrote the code and the review fixes. The operator committed the pre-registration, committed each stage, ran the clean-export checks, and ran the read-only review loop (`claude-opus-5-5`, medium). The operator wrote the pre-registration, the two amendments, and this return. The operator renamed the record list `grader_gaps` to `gap_case_ids`, because the WP-2 validator name check reads "grade" as a blended-score name. Scripts and raw outputs are outside the repo in `/workspace/lab05-wp3-notes/`.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp3.py --out DIR
```
It runs from any working directory. It writes `DIR/wp3-canfail-record.json`. It prints one line per case, and one `GRADER GAP <case id>` line per grader gap. Exit 0 when the suite ran and wrote the record, even if a case is a grader gap (brief acceptance 4). Exit 1 on a refusal or an error that stops the suite. Exit 2 on a usage error.

Self-proof command:
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/selfproof_lab05_wp3.py
```

## Restore step (amendment 1; FU-L05-1, FU-L05-7) (OBSERVED)
A clean `git archive` export of the head lacks the 7 untracked frozen files. Before the restore, `check_frozen.py` reported `FAIL: 86 listed files, 7 problem(s)` and exited 1. The restore ran from `lab-05-evaluation-platform/` in the export. For each missing file it ran `git -C /workspace/swarm/wt/claude/lab05-wp3 show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`. The export has no `.git`, so `-C` names the repository that holds the pinned commit. The source path is the second column of the manifest line. The restored files:
- `checker/output/wp6/mapping-descriptive.json`
- `checker/output/wp6/mapping-generate.json`
- `docs/engineering/returns/dsh-session-log.md`
- `docs/engineering/returns/evidence/wp4-live-model-output.txt`
- `docs/engineering/returns/evidence/wp4-unittest-output.txt`
- `wp8/output/rank.A6.jsonl`
- `wp8/output/unchanged-proof.txt`

After the restore, `check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0. The script is `/workspace/lab05-wp3-notes/clean-run.sh`. It runs the restore before each check.

## Acceptance (OBSERVED on a clean git archive export of 89820ca, after the restore step)
| # | Check | Result |
|---|---|---|
| A1 | `python3 -B frozen/check_frozen.py` | `OK: 86 listed files, 0 problem(s)`, exit 0 |
| A2 | WP-2 one command | exit 0. The 5 output sha256 values equal the WP-2 return hashes (see below) |
| A3 | WP-2 unit tests | 68 tests, OK (test_command 10, test_evidence 2, test_records_diff 6, test_scorers 18, test_validate 32) |
| A4 | WP-3 can-fail command | exit 0. `required_cases_all_detected` is true |
| A5 | Planted regressions in deliverables 3 to 5 | all detected with the expected signal (table below) |
| A6 | Control CF-CTRL | detected (green). No `regressed` row. No row other than `unchanged` for an own-baseline pair. 240 of 240 rows in each diff |
| A7 | `frozen/lab-01/` unchanged | see below |
| A8 | Two runs of the WP-3 command | byte-identical. Record sha256 `f9effa35598d1652f40d1548eb78db14f4c699350eef750305ade981d837dc4e`. The committed record equals the fresh record |
| A9 | WP-3 unit tests | 32 tests, OK. All tests: 100, OK, exit 0 |
| A10 | Self-proof of the suite | exit 0, `SELF-PROOF HOLDS` (below) |
| A11 | Protected files and scope | see Scope self-check |
| A12 | No measurement bar or catch-rate bar | No bar is set. The 12 of 16 bar is not restated |
| A13 | No LLM judge or paid service | None used |

This return file commit changes only this return file. The operator reruns A1 to A10 on a clean export of the final head after this commit. The handoff manifest records that result.

WP-2 output sha256 on the export of `89820ca` (equal to the WP-2 return):
- `run-lab05-wp2-lab01-frozen-best-arm.json` `b26a84a8f09c26f8abd5eb999e112d43823dbb423e36fdcb7e77916918eeefc6`
- `run-lab01-wp8-retrieval-best-arm.json` `1569d3e93d0f93737af093f3f42e597cfaa6deef7e2ae6447ce7b2e61a557e81`
- `run-lab01-wp6-generator-grounding.json` `1fd632e641876c163440483ced01b2da2c0eb030cb335cd471693aec8194e487`
- `diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp8-retrieval-best-arm.json` `d9e81cf33c0284f36ef7e02c4c3ef9f4f6e810ab54e65ec39f80bef658c253dd`
- `diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp6-generator-grounding.json` `4daf978d1cb7e6bc15b9bb181a63122c2316033e98d4b8eb8ab9c3d875013872`

## Can-fail cases (OBSERVED, clean export of 89820ca, after the restore step)
No blended score is written.

| Case | Required | Expected signal | Observed signal | Outcome |
|---|---|---|---|---|
| CF-CTRL | yes | no `regressed` row, green | regressed rows: none. Rows not unchanged: none. 240 of 240 rows in each diff. Scratch files changed: 0 | detected |
| CF-EV-RH | yes | `regressed` for (Q01, `retrieval_hit`) against `lab01-wp8-retrieval-best-arm` | regressed rows: Q01/retrieval_hit vs lab01-wp8-retrieval-best-arm. It is the only row not unchanged | detected |
| CF-EV-GR | yes | `regressed` for (Q02, `grounding`) against `lab01-wp6-generator-grounding` | regressed rows: Q02/grounding vs lab01-wp6-generator-grounding. It is the only row not unchanged | detected |
| CF-EV-CV | yes | `regressed` for (Q01, `citation_valid`) against `lab01-wp6-generator-grounding` | regressed rows: Q01/citation_valid vs lab01-wp6-generator-grounding. It is the only row not unchanged | detected |
| CF-REC-BLEND | yes | validator rejects | validator rejected the record (2 errors). First: blended or combined score key 'blended_score' | detected |
| CF-REC-NOPQ | yes | validator rejects | validator rejected the record (2 errors). First: diff has no per_question rows | detected |
| CF-REC-MISSPAIR | yes | validator rejects | validator rejected the record (2 errors). First: diff is missing a per-question row for F01 retrieval_hit (shared pair) | detected |
| CF-REC-BASE | yes | validator rejects the diff | validator rejected the record (1 error). First: baseline sha256 differs from baseline_sha256 | detected |
| CF-FROZEN | yes | command refuses, non-zero, no record | exit 1. Refusal 'REFUSING TO RUN: check_frozen.py exit' reported. Check output names MISMATCH checker/output/wp6/mapping-generate.json. Record written: no | detected |
| CF-FU3 | no (probe) | record whether the validator rejects | validator accepted the record (0 errors) | grader_gap |
| CF-FU4 | no (probe) | record whether (F01, `citation_valid`) regresses | regressed rows: none. (F01, citation_valid) not regressed (unchanged) | grader_gap |
| CF-FU6 | no (probe) | record whether the validator rejects | validator accepted the record (0 errors) | grader_gap |

`gap_case_ids` and `not_matched_case_ids` are both [CF-FU3, CF-FU4, CF-FU6]. Each required case matched its expected signal. OBSERVED.

Grader gaps (rule 19; no scorer, diff, or validator changed):
- CF-FU3 (FU-L05-WP2-3): an integer under a neutral key, `"note": 75` in `detail.fail_statuses`, passes the blended-score check. GRADER GAP. OPEN for the contract owner.
- CF-FU4 (FU-L05-WP2-4): F01 cites an id in `units[].citations` that no claim check covered. The plant changed that id to an id that does not exist. `citation_valid` stayed `pass`, so the diff did not show `regressed`. GRADER GAP. OPEN.
- CF-FU6 (FU-L05-WP2-6): a record with `test_set.id` `other-test-set-id` and a wrong `test_set.sha256` passes the validator. GRADER GAP. OPEN.

## Method notes
- Evidence cases: the WP-2 command pins the manifest sha256 and each evidence hash. A planted evidence change breaks that hash. So the suite copies the needed frozen files (hash-checked reads) into scratch, plants the change there, scores the scratch bytes through the scorer modules, and diffs the scratch run against baselines built from the unchanged frozen evidence. The WP-2 command is not changed.
- Record cases: the suite runs the WP-2 command into a scratch directory, copies it per case, plants the change, and runs `validate.validate_file`. A required record case counts only when the validator rejects it for the expected reason. A validator exception is not a rejection.
- CF-FROZEN: the suite copies the lab folder into scratch, puts a copy of the suite's frozen root at `frozen/lab-01` in the copy, changes one byte of the restored file `checker/output/wp6/mapping-generate.json`, and runs the copy's WP-3 command with the nested-run guard.

## Acceptance 7: frozen files unchanged (OBSERVED, worktree, after the suite runs)
```
$ git status --porcelain -- lab-05-evaluation-platform/frozen/lab-01
(no output; 0 lines)
$ git status --porcelain --ignored -- lab-05-evaluation-platform/frozen/lab-01
!! lab-05-evaluation-platform/frozen/lab-01/checker/output/wp6/mapping-descriptive.json
!! lab-05-evaluation-platform/frozen/lab-01/checker/output/wp6/mapping-generate.json
!! lab-05-evaluation-platform/frozen/lab-01/docs/engineering/returns/dsh-session-log.md
!! lab-05-evaluation-platform/frozen/lab-01/docs/engineering/returns/evidence/wp4-live-model-output.txt
!! lab-05-evaluation-platform/frozen/lab-01/docs/engineering/returns/evidence/wp4-unittest-output.txt
!! lab-05-evaluation-platform/frozen/lab-01/wp8/output/rank.A6.jsonl
!! lab-05-evaluation-platform/frozen/lab-01/wp8/output/unchanged-proof.txt
```
Plain `git status --porcelain` does not list the 7 restored files, because git ignores them. The `--ignored` form lists them as ignored (`!!`), not as changed. `check_frozen.py` in the worktree printed `OK: 86 listed files, 0 problem(s)` and exited 0 after the runs, so the restored files match the manifest.

## Acceptance 10: self-proof of the suite (OBSERVED, clean export of 89820ca)
The self-proof copies the lab into scratch. It makes `diff.classify` return `unchanged` for every pair in the scratch copy only.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/selfproof_lab05_wp3.py
scratch command (diff detection disabled): exit 0
CF-CTRL detected: true | regressed rows: none; rows not unchanged: none; ...
CF-EV-RH detected: false | regressed rows: none; rows not unchanged: none; ... validator errors on the diffs: 2
CF-EV-GR detected: false | regressed rows: none; rows not unchanged: none; ... validator errors on the diffs: 2
CF-EV-CV detected: false | regressed rows: none; rows not unchanged: none; ... validator errors on the diffs: 2
gap_case_ids: ['CF-EV-RH', 'CF-EV-GR', 'CF-EV-CV', 'CF-FU3', 'CF-FU4', 'CF-FU6']
not_matched_case_ids: ['CF-EV-RH', 'CF-EV-GR', 'CF-EV-CV', 'CF-FU3', 'CF-FU4', 'CF-FU6']
SELF-PROOF HOLDS: the suite reports the planted misses as not matched (not detected)
exit=0
```
The `...` marks cut text. The full output is in `/workspace/lab05-wp3-notes/clean-run8.txt`. The scratch command exits 0, because acceptance 4 says that a planted regression that does not go red is a recorded grader gap (amendment a, section 1). The validator also reports 2 errors on each faulted diff.

## Commit order (OBSERVED, git log)
1. `7f87b25` 20:45:27 - pre-registration, before any scored run.
2. `c5f4076` 20:49:21 - can-fail suite, one command, self-proof, record, unit tests.
3. `2a4daa8` 20:53:11 - review round 1 fixes.
4. `cd848a7` 20:56:38 - review round 2 fixes.
5. `73b2cf3` 21:00:28 - review round 3 fixes.
6. `0cff4e1` 21:04:14 - review round 4 fixes.
7. `67e74b2` 21:06:41 - dated pre-registration amendment a.
8. `647ac0a` 21:07:42 - review round 5 fixes.
9. `dc2f15d` 21:11:36 - review round 6 fixes.
10. `89820ca` 21:16:17 - review round 7 fixes and dated amendment b.
11. This return file.

## Review rounds (read-only claude-opus-5-5, medium)
- Round 1 (on `c5f4076`): 1 MAJOR, 3 MINOR, 1 NIT. The MAJOR was the missing return file, which is written after the review loop. The MINOR items and the NIT are fixed in `2a4daa8`.
- Round 2 (on `2a4daa8`): 2 MINOR, 2 NIT. One MINOR was the missing return file. The label MINOR and the `check_frozen_exit` NIT are fixed in `cd848a7`.
- Round 3 (on `cd848a7`): 3 MINOR, 1 NIT. One MINOR was the missing return file. The CF-REC-BASE plant, the probe reason checks, and the control wording are fixed in `73b2cf3`.
- Round 4 (on `73b2cf3`): 2 MINOR, 3 NIT. The exit-code conflict is fixed in `0cff4e1` and recorded in amendment a. The plant-detail differences are recorded in amendment a. The two NIT items are fixed in `0cff4e1`.
- Round 5 (on `0cff4e1`): 2 MAJOR, 1 MINOR, 2 NIT. The MAJOR items were the missing return file and the exit-code change without a dated amendment. Amendment a (`67e74b2`) records the exit-code rule. The MINOR and the NIT items are fixed in `647ac0a`.
- Round 6 (on `647ac0a`): 2 MINOR, 1 NIT. One MINOR was the missing return file. The control and evidence row checks and the self-proof wording are fixed in `dc2f15d`.
- Round 7 (on `dc2f15d`): 3 MINOR, 1 NIT. One MINOR was the missing return file. The outcome split and the unused parameter are fixed in `89820ca`. Amendment b records the outcome split.
- Round 8 (on `89820ca`): 1 MINOR, 2 NIT, no MAJOR. The MINOR was the missing return file. No MINOR correctness finding. The loop stopped.

Leftover NIT items (recorded, not fixed):
1. Round 8 NIT: the CF-FU6 probe counts as detected if any validator error contains `test_set`. A rejection for another `test_set` reason would count as detected. The current result, accepted and `grader_gap`, is correct. OBSERVED.
2. Round 8 NIT: `test_probes_are_recorded_not_required` allows only the outcomes `detected` and `grader_gap` for the probes. It does not allow `rejected_other_reason`, which is a valid outcome for CF-FU3 and CF-FU6.
3. Round 7 NIT note: the self-proof scratch run shows validator errors on the faulted diffs, so the validator itself went red. The outcome `grader_gap` follows the amendment definition (did not match the expected signal). The self-proof message now says "not matched".

## Deviations
- DEV-W3-1: the exit-code rule in pre-registration sections 3 and 4 differs from brief acceptance 4. The brief wins. Amendment a records this.
- DEV-W3-2: the plants for CF-REC-MISSPAIR, CF-EV-GR, CF-REC-BASE, and CF-FROZEN differ from the pre-registered wording. The expected signals did not change. Amendment a, section 2, records each one.
- DEV-W3-3: the outcome set changed after review round 7. Amendment b records this.
- DEV-W3-4: the evidence cases score scratch copies through the scorer modules, not through the WP-2 command, because the WP-2 command pins the evidence hashes.
- Process note: `git fetch origin` in the shared clone failed with "could not read Username". The base `171ac90` was already in the local repo, so no fetch was needed.

## Carried follow-ups
| Id | WP-3 action |
|---|---|
| FU-L05-WP2-1 | Recorded only. The WP-2 amendment is not edited. WP-3 wrote no contract amendment. |
| FU-L05-WP2-2 | Wording correction: the WP-2 return says that no frozen file holds an `answerable` flag as data. This is too broad. Frozen `docs/engineering/returns/evidence/harness-output.txt` line 23 reads `PASS answerable flags: Q01..Q16 true, Q17..Q20 false`. OBSERVED. A partial `abstain_correct` for Q01 to Q20 is possible (INFERRED). WP-3 did not build it. It is a follow-up for a later packet. The full-suite `abstain_correct` stays OPEN. |
| FU-L05-WP2-3 | Planted as CF-FU3. The validator did not go red. GRADER GAP. The validator is not changed. |
| FU-L05-WP2-4 | Planted as CF-FU4. The diff did not show `regressed` for (F01, `citation_valid`). GRADER GAP. The scorer is not changed. |
| FU-L05-WP2-5 | Carried. Not in WP-3 scope. |
| FU-L05-WP2-6 | Planted as CF-FU6. The validator did not go red. GRADER GAP. |
| FU-L05-WP2-7 | Carried. |
| FU-L05-WP2-8 | Carried. |
| FU-L05-WP2-9 | Carried. |
| FU-L05-1 | Used the restore step as a run rule. `.gitignore` not changed. |
| FU-L05-2 | Carried. No frozen file tracked or changed. |
| FU-L05-3 | Carried. OPEN. No file added to the frozen set. |
| FU-L05-4 | WP-3 plants regressions on the script check as built. Semantic grounding is not judged. |
| FU-L05-5 | Carried. WP-3 makes no quality claim. |
| FU-L05-6 | Carried. DEV-9 is Russell's open decision. No bar is set. |
| FU-L05-7 | Used `lab-05-evaluation-platform/` as the restore directory. |
| FU-L05-8 | Carried. No CI change. |

## Scope self-check
`git diff --name-only 171ac901c7b3aa9d7a34617737198d47d411960e` on `89820ca`:
```
lab-05-evaluation-platform/docs/engineering/returns/evidence/wp3-canfail-record.json
lab-05-evaluation-platform/docs/engineering/wp3-preregistration-amendment-2026-12-20-b.md
lab-05-evaluation-platform/docs/engineering/wp3-preregistration-amendment-2026-12-20.md
lab-05-evaluation-platform/docs/engineering/wp3-preregistration.md
lab-05-evaluation-platform/src/README.md
lab-05-evaluation-platform/src/canfail_suite.py
lab-05-evaluation-platform/src/run_lab05_wp3.py
lab-05-evaluation-platform/src/selfproof_lab05_wp3.py
lab-05-evaluation-platform/src/tests/test_canfail.py
```
This return file adds `lab-05-evaluation-platform/docs/engineering/returns/RT-3-wp3-return.md`. All paths are under `lab-05-evaluation-platform/`. The added lines before this return are 1,380.

Files in the repo: the 10 paths above.
Outside the repo: the worktree metadata in `/workspace/swarm/repos/ael-claude-l02`, notes and CLI logs in `/workspace/lab05-wp3-notes/`, scratch exports under `/tmp/l05wp3-*`, handoff files in `/workspace/handoffs/l0205-w3-l05-wp3/`, and one row in `/workspace/telemetry/cost-ledger.jsonl`.
Not changed: `grader-contract.md`, `frozen/check_frozen.py`, `frozen/lab-01/MANIFEST.sha256`, every frozen file, `.gitignore`, `.gitattributes`, the WP-2 return, the WP-2 amendment, the WP-1 and WP-2 pre-registrations, the WP-2 scorers, `diff.py`, `validate.py`, `run_lab05_wp2.py`, other lab folders, root `README.md`, `.github/`. `lab-01-document-assistant/` was read only through `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path>` in the restore step.

## Follow-ups (out of scope or OPEN)
1. OPEN: the three grader gaps CF-FU3, CF-FU4, and CF-FU6. A fix changes the validator or a scorer, which rule 19 forbids in WP-3.
2. OPEN: a partial `abstain_correct` scorer for Q01 to Q20 (FU-L05-WP2-2). A later packet decides.
3. OPEN: the full-suite `abstain_correct`.
4. OPEN: tier confirmation, measurement bars, DEV-9, and the WP-5 catch-rate bar.
5. The leftover NIT items above.
6. CodexBot second read, push, PR, and CI are other seats' work.

## Handoff
The Handoff Manifest (mode 444) with its sha256, and the run-end report, are written after the final commit. They are in `/workspace/handoffs/l0205-w3-l05-wp3/`. Mesh routes the manifest.
