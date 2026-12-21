[register: ste-core]
# RT-2 - Lab 05 WP-2 return bundle (rule scorers and regression diff)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no LLM judge, no network. Times are CT, Dec 20 2026.

## Requested (Mesh assignment ask-7wsvjg, 6:38 PM CT; brief L0205-W3-L05-WP2)
Build the Lab 05 rule scorers and the regression diff over the frozen Lab 01 outputs. Build one command that runs the suite. Branch `claude/lab05-wp2`, base `main` at `1db902ea2db4b01399c737270f5174a4a6fc34c5`. Brief sha256 `1cbad035be386b7a236c90ebe507ac3549603dc6e81f9d033d151be9f18866c3`. Local commits only. No push.

## Result (OBSERVED)
- Pre-registration: `docs/engineering/wp2-preregistration.md`. It is the first commit after the base (`ddafb66`, 18:39:58 CT), before any scored run.
- Scorers under `src/`: `retrieval_hit`, `grounding`, and `citation_valid`. `abstain_correct` is OPEN (see Dimension decisions).
- Baseline builder `src/baseline.py`: writes `lab01-wp8-retrieval-best-arm` and `lab01-wp6-generator-grounding` as `l05-run/1` records.
- Record writer `src/records.py`: one row per question and dimension, sorted keys, no blended score.
- Diff `src/diff.py`: `l05-diff/1` with per-dimension counts and one row per (question, dimension) pair over the union of dimensions in both records.
- Validator `src/validate.py` (library and CLI).
- One command `src/run_lab05_wp2.py`.
- Unit tests in `src/tests/` (68 tests).
- Contract amendment as a new file: `docs/engineering/grader-contract-amendment-2026-12-20-wp2.md`. `grader-contract.md` is not changed.

## Attempted
The worker (`claude-sonnet-5-5`, medium) wrote the code. The operator committed the pre-registration, committed each stage, ran the clean-export checks, and ran the read-only review loop (`claude-opus-5-5`, medium). The operator made the round 4 documentation edits and the round 5 `test_set.sha256` fix directly. Scripts and raw outputs are outside the repo in `/workspace/lab05-wp2-notes/`.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp2.py --out DIR
```
It runs from any working directory. It refuses (exit 1, writes nothing) unless `frozen/check_frozen.py` exits 0 and the manifest sha256 equals the pinned `3553589507eaf290c83865a9dc54447e45b451eed95548771c2215aa78bd5e57`. Without `--out` it writes to a new temp directory.

## Restore step (amendment 1; FU-L05-1, FU-L05-7) (OBSERVED)
A clean `git archive` export of the head lacks the 7 untracked frozen files. `check_frozen.py` then reports 7 MISSING and exits 1. The restore ran from `lab-05-evaluation-platform/` in the export. For each missing file it ran `git -C /workspace/swarm/wt/claude/lab05-wp2 show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`. The export has no `.git`, so `-C` names the repository that holds the pinned commit. The source path is the second column of the manifest line. The restored files:
- `checker/output/wp6/mapping-descriptive.json`
- `checker/output/wp6/mapping-generate.json`
- `docs/engineering/returns/dsh-session-log.md`
- `docs/engineering/returns/evidence/wp4-live-model-output.txt`
- `docs/engineering/returns/evidence/wp4-unittest-output.txt`
- `wp8/output/rank.A6.jsonl`
- `wp8/output/unchanged-proof.txt`

After the restore, `check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0.

## Acceptance (OBSERVED on a clean git archive export of 2c2377f, after the restore step)
| # | Check | Result |
|---|---|---|
| A1 | `python3 -B frozen/check_frozen.py` | `OK: 86 listed files, 0 problem(s)`, exit 0 |
| A2 | One command | exit 0. It wrote 3 run records and 2 diff records |
| A3 | Validator on all 5 records | 5 OK, exit 0. Each diff has per-dimension counts and 240 per-question rows |
| A4 | `retrieval_hit` baseline vs recorded 10 of 16 (Q01-Q16) | Q: hit 10, miss 6, n 16. Agrees. H 18 of 30 and F 17 of 30 also agree with `stats.json` |
| A5 | Two runs | byte-identical (`diff -r`), run from different working directories |
| A6 | Unit tests | 68 tests, OK, exit 0 |
| A7 | Can-fail proof | exit 1 in each case (below) |
| A8 | Protected files and scope | see Scope self-check |
| A9 | No measurement bar | No bar is set. The 12 of 16 bar is not restated |
| A10 | No LLM judge or paid service | None used |

The return file commit changes only this return file. The operator reruns A1, A2, A3, A5, A6, and A7 on a clean export of the final head after this commit. The handoff manifest records that result.

Output sha256 on the export of `2c2377f`:
- `run-lab05-wp2-lab01-frozen-best-arm.json` `b26a84a8f09c26f8abd5eb999e112d43823dbb423e36fdcb7e77916918eeefc6`
- `run-lab01-wp8-retrieval-best-arm.json` `1569d3e93d0f93737af093f3f42e597cfaa6deef7e2ae6447ce7b2e61a557e81`
- `run-lab01-wp6-generator-grounding.json` `1fd632e641876c163440483ced01b2da2c0eb030cb335cd471693aec8194e487`
- `diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp8-retrieval-best-arm.json` `d9e81cf33c0284f36ef7e02c4c3ef9f4f6e810ab54e65ec39f80bef658c253dd`
- `diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp6-generator-grounding.json` `4daf978d1cb7e6bc15b9bb181a63122c2316033e98d4b8eb8ab9c3d875013872`

## Per-dimension counts (OBSERVED, no blended score)
| Record | Dimension | Counts |
|---|---|---|
| Run `lab05-wp2-lab01-frozen-best-arm` | `retrieval_hit` | hit 45, miss 31, n 76 |
| Run `lab05-wp2-lab01-frozen-best-arm` | `grounding` | pass 56, fail 26, n 82 |
| Run `lab05-wp2-lab01-frozen-best-arm` | `citation_valid` | pass 76, fail 6, n 82 |
| Baseline `lab01-wp8-retrieval-best-arm` | `retrieval_hit` | hit 45, miss 31, n 76 |
| Baseline `lab01-wp6-generator-grounding` | `grounding` | pass 56, fail 26, n 82 |
| Baseline `lab01-wp6-generator-grounding` | `citation_valid` | pass 76, fail 6, n 82 |

Diff of the run against `lab01-wp8-retrieval-best-arm`: `retrieval_hit` unchanged 76; `grounding` added 82; `citation_valid` added 82. OBSERVED.

Diff of the run against `lab01-wp6-generator-grounding`: `grounding` unchanged 82; `citation_valid` unchanged 82; `retrieval_hit` added 76. OBSERVED.

No pair is improved, regressed, or removed. The run subject is the same frozen evidence as the baselines, so every shared pair is unchanged. The `added` rows are dimensions that only the run record holds. This is a regression baseline for later packets. It is not a quality claim.

The 6 `citation_valid` fails are F05, H04, H09, Q04, Q08, and Q09. By reason: `chunk_not_retrieved` 4, `section_mismatch` 1 (H09), `unclosed` 1 (Q04). So 2 fails are not about an id that does not exist. The meaning is INFERRED (see NIT below).

## Dimension decisions
| Dimension | Decision | Label | Reason |
|---|---|---|---|
| `retrieval_hit` | BUILT | OBSERVED | `hit` when the recorded `gold_rank` in `rank.opt1.jsonl` is not null, else `miss`. The gold ids are outside the frozen set, so the scorer uses the recorded field. |
| `grounding` (FU-L05-4) | BUILT as a script check | OBSERVED data; INFERRED that it is enough | The frozen `mapping-*.json` rows hold per-claim `script_pass` for 82 questions. `pass` when every claim has `script_pass` true. An exact refusal is a vacuous `pass`. A citation-only answer is `fail`. It is a script citation check. `mapping-descriptive.json` says "semantic grounding not judged". Known difference: Q05 scores `pass`, but its recorded `claims_supported` is 1 of 2, because Q05-c2 was cut by a reader label. `detail.recorded_claims_supported` shows it. |
| `citation_valid` | BUILT | OBSERVED data; INFERRED meaning | `pass` when no claim has an invalid citation. "Exists in the evidence set" means the question's retrieved chunk set, as the frozen check defines it. F01 and F02 cite ids with no claim, so those ids were never checked. `detail.unchecked_citations` counts them. |
| `abstain_correct` | OPEN | OPEN | It needs an `answerable` flag per question. No frozen file holds one as data. |

## Can-fail proof (OBSERVED, scratch exports of 2c2377f; script `/workspace/lab05-wp2-notes/canfail.sh`, output `canfail-final.txt`)
Proof A: one space appended to `frozen/lab-01/wp8/output/rank.opt1.jsonl` after the restore.
```text
command before change: exit=0
66cd1b6280be24f5173e2f7a4cfba15e77fbb23d38cc8bb64593da55c1a4038b  .../wp8/output/rank.opt1.jsonl
43fc973480a071fb6810380a05ba21642e637110452b9a93dcd4400fc960c6b0  .../wp8/output/rank.opt1.jsonl
MISMATCH wp8/output/rank.opt1.jsonl manifest=66cd1b62... actual=43fc9734...
FAIL: 86 listed files, 1 problem(s)
check_frozen after change: exit=1
REFUSING TO RUN: check_frozen.py exit 1 (need 0). Restore the untracked frozen files, see src/README.md.
command after change: exit=1
ls: cannot access '.../out1': No such file or directory
```
Proof B: top-level `"blended_score": 0.75` added to the run record.
```text
INVALID .../run-lab05-wp2-lab01-frozen-best-arm.json
  - blended or combined score key 'blended_score' at /
  - record: undeclared key 'blended_score'
validator: exit=1
```
Proof C: `per_question` removed from a diff, then the baseline file changed by one byte.
```text
INVALID .../diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp8-retrieval-best-arm.json
  - diff has no per_question rows
  - diff: missing key 'per_question'
validator (no per_question): exit=1
INVALID .../diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp8-retrieval-best-arm.json
  - baseline sha256 differs from baseline_sha256
validator (baseline bytes changed): exit=1
```

## Commit order (OBSERVED, git log)
1. `ddafb66` 18:39:58 - pre-registration, before any scored run.
2. `53c9836` 18:50:36 - scorers, baseline builder, records, diff, validator, one command, tests.
3. `9b92605` 18:56:31 - review round 1 fixes.
4. `5cc4e35` 19:00:50 - review round 2 fixes.
5. `7911cf5` 19:04:53 - review round 3 fixes.
6. `9b0f1f4` 19:07:12 - review round 4 documentation fixes.
7. `2c2377f` 19:09:40 - review round 5 fix.
8. This return file.

## Review rounds (read-only claude-opus-5-5, medium)
- Round 1 (on `53c9836`): 1 MAJOR, 6 MINOR, 1 NIT. All fixed in `9b92605`. MAJOR: the diff dropped dimensions that only the run had.
- Round 2 (on `9b92605`): 1 MAJOR, 3 MINOR, 4 NIT. All fixed in `5cc4e35`. MAJOR: no test reached the `check_frozen` gate.
- Round 3 (on `5cc4e35`): 3 MINOR, 1 NIT. All fixed in `7911cf5`.
- Round 4 (on `7911cf5`): 2 MINOR (documentation claims), 4 NIT. The 2 MINOR fixed in `9b0f1f4`.
- Round 5 (on `9b0f1f4`): 1 MINOR, 2 NIT. The MINOR fixed in `2c2377f` (the validator now recomputes `test_set.sha256`).
- Round 6 (on `2c2377f`): 4 NIT, no MAJOR or MINOR. The loop stopped.

Leftover NITs (recorded, not fixed):
1. A named file that is not valid JSON exits 2 and stops the validator CLI. The README lists a malformed record under exit 1.
2. The `test_set.sha256` recompute runs only for `test_set.id` `lab01-frozen-evidence-question-ids`. The amendment does not say this.
3. `citation_valid` counts `section_mismatch` and `unclosed` as fails. This is broader than the contract wording "each cited id exists".
4. A count block that leaves out a zero-count value is rejected with a misleading message.
5. From round 4: `fail_statuses` and `invalid_reasons` keys get the blended-name check, so a future status such as `FAIL_TOTAL_MISMATCH` would be rejected. The current evidence is safe.
6. From round 4 and 5: free-text fields (`subject.label`) are not name-checked. A malformed `claims_supported` becomes null in detail.
7. An integer under a neutral key inside a detail map is not detected as a blended score (OPEN, amendment item 5).

## Deviations
- DEV-W2-1: the diff covers the union of dimensions of both records. A pair only in one record is `added` or `removed`. Recorded in the dated amendment, item 3.
- DEV-W2-2: `test_set.golden_sha256` is null, and `test_set.regression_only` and `subject.evidence_sha256` are optional extra fields. Recorded in the amendment, items 1 and 2.
- DEV-W2-3: the command adds a manifest pin and the options `--frozen-root` and `--subject-rank`. The default subject is `wp8/output/rank.opt1.jsonl`.
- Process note: the first worker launch at 18:40 CT failed before it ran, because `/usr/bin/time` is not installed. The worker started at 18:44 CT, after the pre-registration commit.

## Carried follow-ups
| Id | WP-2 action |
|---|---|
| FU-L05-1 | Used the restore step as a run rule. `.gitignore` not changed. |
| FU-L05-2 | Carried. No frozen file tracked or changed. |
| FU-L05-3 | Partly. Baselines are built from frozen files only. The baseline records and WP-5 generator outputs stay outside the frozen set. OPEN. |
| FU-L05-4 | Decided: the WP-6 per-claim data is enough for a script-level `grounding` baseline (INFERRED). Semantic grounding is not judged. |
| FU-L05-5 | Carried. WP-2 makes no quality claim. The question set is regression-only. |
| FU-L05-6 | Carried. DEV-9 is Russell's open decision. No bar is set. |
| FU-L05-7 | Used `lab-05-evaluation-platform/` as the restore directory. |
| FU-L05-8 | Carried. No CI change. |

## Scope self-check
Files in the repo, all under `lab-05-evaluation-platform/`: `docs/engineering/wp2-preregistration.md`, `docs/engineering/grader-contract-amendment-2026-12-20-wp2.md`, `docs/engineering/returns/RT-2-wp2-return.md` (this file), `src/README.md`, `src/baseline.py`, `src/diff.py`, `src/dimensions.py`, `src/evidence.py`, `src/records.py`, `src/run_lab05_wp2.py`, `src/scorer_citation_valid.py`, `src/scorer_grounding.py`, `src/scorer_retrieval_hit.py`, `src/validate.py`, and `src/tests/` (`test_command.py`, `test_evidence.py`, `test_records_diff.py`, `test_scorers.py`, `test_validate.py`, `testsupport.py`).
The 7 untracked frozen copies were restored in the worktree and in scratch exports. They are not changed.
Outside the repo: the worktree metadata in `/workspace/swarm/repos/ael-claude-l02`, notes and CLI logs in `/workspace/lab05-wp2-notes/`, scratch exports under `/tmp/l05wp2-*`, handoff files in `/workspace/handoffs/l0205-w3-l05-wp2/`, and one row in `/workspace/telemetry/cost-ledger.jsonl`.
Not changed: `grader-contract.md`, `frozen/check_frozen.py`, `frozen/lab-01/MANIFEST.sha256`, every frozen file, `.gitignore`, `.gitattributes`, `lab-01-document-assistant/`, other lab folders, root `README.md`, `.github/`. `lab-01-document-assistant/` was read only through `git show 9abdd24...` of the pinned commit.

## Follow-ups (out of scope or OPEN)
1. OPEN: `abstain_correct` needs frozen `answerable` flags.
2. OPEN: the grounding baseline is not backed by the WP-5 generator outputs or `wp6-record.md`.
3. OPEN: the amendment items are HELD for the contract owner.
4. OPEN: tier confirmation, measurement bars, and DEV-9.
5. The leftover NITs above.
6. CodexBot second read, push, PR, and CI are other seats' work.

## Handoff
The Handoff Manifest (mode 444) with its sha256, and the run-end report, are written after the final commit. They are in `/workspace/handoffs/l0205-w3-l05-wp2/`. Mesh routes the manifest.
