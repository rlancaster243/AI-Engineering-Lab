[register: ste-core]
# RT-5 - Lab 05 WP-5 return bundle (measurement)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no model call, no LLM judge call.

## Requested (Mesh assignment ask-ws6t3i; brief L0205-W5-L05-WP5)
Build the Lab 05 WP-5 measurement. Measure how many seeded regressions the grader catches. Use the WP-3 can-fail suite as the seed set. Define and compute a novelty score for each seeded case. Report the catch count with its `n` and a 95% Wilson interval. Report the human agreement as OPEN with `human_n` 0. Write no judged row. Set no bar. Branch `claude/lab05-wp5`, base `main` at `dcf0d7a9c12ab2f792ec2d6c566b529997127f94`. Brief sha256 `e58791e9b221dd16d7d7e9910712e3eb7ed2f377741895c9834522d93e30ac8f`, checked before the start; the hash matched. Commit only. No push, no PR, no comment.

## Result (OBSERVED)
- Pre-registration: `docs/engineering/wp5-preregistration.md`. It is the first commit after the base (`8ec1c4f`, 2026-12-21 01:00:12 CT). It holds only that file. It names the seed set, the catch definition, the novelty score definition and its relation to arXiv:2612.29384, the Wilson interval method, the expected can-fail signals, and the hand-computed Wilson values. It sets no bar.
- Measurement: `src/measurement.py`. It reruns the WP-3 suite (`canfail_suite.run`) and builds the measurement record.
- One command: `src/run_lab05_wp5.py`.
- Measurement record: `docs/engineering/returns/evidence/wp5-measurement-record.json` (`l05-measurement/1`, sha256 `ce9fbfc2f32de5a190cb04afe1c8f8a190f51d484a6a5ab17c7bad43ec30ead6`). It holds 12 case rows. It writes no judged row, no human label, and no blended score.
- Unit tests: `src/tests/test_measurement.py` (23 WP-5 tests).
- Can-fail proofs: `src/canfail_lab05_wp5.py`.
- No new seed was added. The seed set is the WP-3 suite only.

## Attempted
The worker (`claude-sonnet-5-5`, medium) wrote the pre-registration and the build. The operator made the worktree, fetched the base read-only, restored the frozen files, ran the read-only review (`claude-opus-5-5`, medium), ran the clean-export checks, and wrote this return.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp5.py --out DIR
```
It runs the manifest pin and `frozen/check_frozen.py` first. It refuses (exit 1, writes nothing) unless both pass. It reruns the WP-3 suite and writes `DIR/wp5-measurement-record.json`. It runs from any working directory. It is deterministic. Exit 0 ok, 1 refused or failed, 2 usage.

## Restore step (amendment 1; FU-L05-1, FU-L05-7) (OBSERVED)
A clean `git archive` export of the head lacks the 7 untracked frozen files. Before the restore, `check_frozen.py` reported `FAIL: 86 listed files, 7 problem(s)` and exited 1. The restore ran from `lab-05-evaluation-platform/` in the export. For each missing file it ran `git -C /workspace/swarm/wt/claude/lab05-wp5 show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`. The source path is the second column of the manifest line. The 7 files:
- `checker/output/wp6/mapping-descriptive.json`
- `checker/output/wp6/mapping-generate.json`
- `docs/engineering/returns/dsh-session-log.md`
- `docs/engineering/returns/evidence/wp4-live-model-output.txt`
- `docs/engineering/returns/evidence/wp4-unittest-output.txt`
- `wp8/output/rank.A6.jsonl`
- `wp8/output/unchanged-proof.txt`

After the restore, `check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0.

## Measurement results (OBSERVED, clean export, after the restore)
| Group | caught/n | 95% Wilson interval | Not caught |
|---|---|---|---|
| required | 8/8 | [0.675592, 1.000000] | none |
| probes | 0/3 | [0.000000, 0.561497] | `CF-FU3`, `CF-FU4`, `CF-FU6` |

- Control `CF-CTRL`: 0 false alarms. The control outcome is `detected` (it stayed green). OBSERVED.
- The three probes stay grader gaps and count as not caught. They are not fixed (rule 19). OPEN as grader gaps.
- The intervals are wide because `n` is 8 and 3. A catch count is not a rate bar.
- New-seed comparison: not applicable. No new seed was added.
- Limit: the measurement is not blind. The builder knew the committed WP-3 record before this measurement. The seeds are not independent of the grader. INFERRED limit, recorded in the pre-registration.
- DEV-W3-4 carries over: the WP-3 evidence cases score scratch copies through the scorer modules, not through the WP-2 command. The catch count inherits this limit.

### Novelty per case (OBSERVED)
| Case | Group | caught | novelty |
|---|---|---|---|
| `CF-CTRL` | control | n/a | 0.454545 |
| `CF-EV-RH` | required | true | 0.333333 |
| `CF-EV-GR` | required | true | 0.142857 |
| `CF-EV-CV` | required | true | 0.121212 |
| `CF-REC-BLEND` | required | true | 0.307692 |
| `CF-REC-NOPQ` | required | true | 0.000000 |
| `CF-REC-MISSPAIR` | required | true | 0.235294 |
| `CF-REC-BASE` | required | true | 0.320000 |
| `CF-FROZEN` | required | true | 0.500000 |
| `CF-FU3` | probe | false | 0.312500 |
| `CF-FU4` | probe | false | 0.210526 |
| `CF-FU6` | probe | false | 0.222222 |

Novelty definition (pre-registration section 4): for each of the 12 cases, `F(c)` is the set of distinct case-folded word tokens (maximal runs of `[a-z0-9_]`) in the case fields `group`, `planted_change`, and `expected_signal` of the WP-3 case table. `novelty(c) = |F(c) minus the union of F(o) over all other cases o| / |F(c)|`, rounded to 6 decimals. No novelty threshold is set.

Relation to arXiv:2612.29384: the paper "Self-Induced Livelock in LLM Agent Harnesses" (v1, 17 Dec 2026) defines novelty for a progress monitor: a tool result counts as progress only if the call identifier is new and previously unseen lines supply enough new text, and a write counts if the combination of tool and arguments is new to the session. The WP-5 score borrows only the idea of "previously unseen" content. WP-5 does not follow the paper, because the paper defines no novelty score for seeded regression cases. The score is the builder's own definition.

## Agreement (OBSERVED, reported separately, no blended score)
- `human_agreement`: `OPEN`, `human_n` 0. OPEN. No human-reviewed label exists. The builder wrote no human label. No agent label counts as a human label.
- `agent_agreement`: WP-5 does not recompute it. The WP-4 record `docs/engineering/returns/evidence/wp4-calibration-record.json` (sha256 `0d0a471d9220f2702fb793cab6075bb3a6b3672f61a50d3b6fe8e96bfb8ab094`, unchanged) reports 19 of 19 as an agent-agreement proxy. It is not a human agreement.
- `judged_rows`: `[]`. No judged row is written. DEV-W4-1 stays HELD.
- `catch_rate_bar`: `null`.

## Acceptance (OBSERVED on a clean git archive export of 0ae852b, after the restore step)
The return commit adds only this file, which no check reads. The clean export is rerun on the final head after this commit, and the run-end report records that rerun.
| # | Check | Result |
|---|---|---|
| 1 | `python3 -B frozen/check_frozen.py` | exit 0, `OK: 86 listed files, 0 problem(s)` |
| 2 | WP-2 command | exit 0. The 5 output sha256 values equal the WP-2 return values: `b26a84a8...efc6`, `1569d3e9...e81`, `1fd632e6...487`, `d9e81cf3...3dd`, `4daf978d...872` |
| 3 | WP-3 command | exit 0. Record sha256 `f9effa35598d1652f40d1548eb78db14f4c699350eef750305ade981d837dc4e`, equal to the committed record |
| 4 | WP-4 command | exit 0. Record sha256 `0d0a471d9220f2702fb793cab6075bb3a6b3672f61a50d3b6fe8e96bfb8ab094`, equal to the committed record |
| 5 | Unit tests | 169 earlier tests OK (10 + 2 + 6 + 18 + 32 + 32 + 69, run per module with `unittest discover -s src/tests -p '<module>.py'`). 23 WP-5 tests OK. All tests together: 192 OK |
| 6 | WP-5 command | exit 0. It wrote `wp5-measurement-record.json` |
| 7 | Catch counts | required 8/8, `n` 8, Wilson [0.675592, 1.000000]. Probes 0/3, `n` 3, Wilson [0.000000, 0.561497]. Control: 0 false alarms |
| 8 | Novelty | one novelty score per case (table above). The definition and its relation to the paper are in the section above |
| 9 | Human agreement | `OPEN`, `human_n` 0. No agent label is called human. `judged_rows` is `[]` |
| 10 | No bar | `"catch_rate_bar": null`. No line in the diff sets a bar, a floor, or a threshold. The 12 of 16 bar is not restated |
| 11 | Two WP-5 runs | byte-identical, sha256 `ce9fbfc2f32de5a190cb04afe1c8f8a190f51d484a6a5ab17c7bad43ec30ead6`, equal to the committed record |
| 12 | Can-fail proofs | (a), (b), (c), (d) each went red as expected. Script exit 0 |
| 13 | `frozen/lab-01/` unchanged | see below |
| 14 | Protected files | see scope self-check |
| 15 | No model call | no model call, no LLM judge call, no paid service |

## Can-fail proofs (OBSERVED, clean export of 0ae852b, scratch copies only)
Command: `PYTHONDONTWRITEBYTECODE=1 python3 -B src/canfail_lab05_wp5.py`, run from `lab-05-evaluation-platform/` in the export.
- Base run, no plant: exit 0; required 8/8; probes 0/3; control false_alarms 0, detected true.
- (a) Planted: in the scratch copy's `src/canfail_suite.py`, `CF-EV-RH` is forced to `detected` false. Output: exit 0; required 7/8; not caught (required): `['CF-EV-RH']`. The count dropped by one. Went red.
- (b) Planted: in the scratch copy's `src/canfail_suite.py`, the control plants the `CF-EV-RH` change (Q01 `gold_rank` null) in its scratch evidence. Output: exit 0; control false_alarms 1, detected false; control outcome `control_red`. Went red.
- (c) Planted: one byte changed in the scratch copy of `frozen/lab-01/checker/output/wp6/mapping-generate.json`. `python3 -B frozen/check_frozen.py` exited 1 with `MISMATCH checker/output/wp6/mapping-generate.json`. `python3 -B src/run_lab05_wp5.py --out <scratch out>` exited 1 with `REFUSING TO RUN: check_frozen.py exit 1 (need 0)`; record written: False. Went red.
- (d) `measurement.wilson(8, 8)` gave `{'low': 0.675592, 'high': 1.0}`; hand-computed [0.6756, 1.0000]. `measurement.wilson(0, 3)` gave `{'low': 0.0, 'high': 0.561497}`; hand-computed [0.0000, 0.5615]. Both match to 4 decimals. The hand values are in the pre-registration, written before the code existed.
- Script exit 0.

## Acceptance 13: frozen files unchanged (OBSERVED, worktree, after the runs)
`git status --porcelain -- lab-05-evaluation-platform/frozen/lab-01` printed nothing.
`git status --porcelain --ignored -- lab-05-evaluation-platform/frozen/lab-01` listed only the 7 restored files as `!!`.

## Commit order (OBSERVED, git log)
```
8ec1c4f 2026-12-21 01:00:12 -0600 Lab 05 WP-5: pre-registration (measurement)
0ae852b 2026-12-21 01:02:09 -0600 Lab 05 WP-5: measurement (WP-3 seed set, catch counts, Wilson intervals, novelty)
```
This return is the next commit.

## Review rounds (read-only claude-opus-5-5, medium)
1. Round 1 (on `0ae852b`): 0 BLOCKER, 0 MAJOR, 0 MINOR, 2 NIT. The review loop stops on nits, so no fix commit followed.
   - NIT 1: `wilson()` clamps the interval to [0, 1], but the written interval method does not say so. No effect on the numbers: the raw values round to the same 6 decimals.
   - NIT 2: `PROBE_IDS` is defined and not used, and no assertion ties the groups to the pre-registered seed lists. The groups are correct on this head.

## Deviations
- DEV-W5-1: the pre-registration says the restore step found all 7 untracked frozen files already present. The operator restored them in the new worktree before the worker started. OBSERVED. Same as DEV-W4-3.
- Process note: the base was fetched read-only with the `gh` credential helper, as the plain fetch failed for credentials.

## Carried follow-ups
| Id | WP-5 action |
|---|---|
| DEV-W4-1 | Carried, HELD. WP-5 writes no judged row. |
| WP4-BACKSTOP | Carried. WP-5 reads no human file. |
| WP4-NIT-SUBSTR | Carried. |
| WP4-NIT-WORD | Carried. |
| DEV-W3-4 | Recorded only. The catch count inherits this limit (see Measurement results). |
| FU-L05-WP3-N1 to N5 | Carried. |
| FU-L05-WP3-G1 | Reported. CF-FU3, CF-FU4, and CF-FU6 count as not caught in the probe group (0/3). Not fixed. They stay OPEN. |
| FU-L05-WP2-2 | Carried. The partial `abstain_correct` scorer is not built. |
| FU-L05-WP2-3 to 9 | Carried. |
| FU-L05-1 | Used the restore step as a run rule. `.gitignore` not changed. |
| FU-L05-2 | Carried. |
| FU-L05-3 | Carried. No file added to the frozen set. |
| FU-L05-5 | Carried. WP-5 makes no quality claim. |
| FU-L05-6 | Carried. DEV-9 is Russell's open decision. No bar is set, and the 12 of 16 bar is not restated. |
| FU-L05-7 | Used `lab-05-evaluation-platform/` as the restore directory. |
| FU-L05-8 | Carried. No CI change. |

## Scope self-check
`git diff --name-status dcf0d7a9c12ab2f792ec2d6c566b529997127f94 0ae852b`:
```
A	lab-05-evaluation-platform/docs/engineering/returns/evidence/wp5-measurement-record.json
A	lab-05-evaluation-platform/docs/engineering/wp5-preregistration.md
M	lab-05-evaluation-platform/src/README.md
A	lab-05-evaluation-platform/src/canfail_lab05_wp5.py
A	lab-05-evaluation-platform/src/measurement.py
A	lab-05-evaluation-platform/src/run_lab05_wp5.py
A	lab-05-evaluation-platform/src/tests/test_measurement.py
```
This return file adds `lab-05-evaluation-platform/docs/engineering/returns/RT-5-wp5-return.md`. All paths are under `lab-05-evaluation-platform/`. The added lines before this return are 955.

Outside the repo: the worktree metadata in `/workspace/swarm/repos/ael-claude-l02`, scripts and CLI logs in `/workspace/handoffs/l0205-w5-l05-wp5/`, scratch exports under `/tmp/l05wp5-*`, the handoff files in `/workspace/handoffs/l0205-w5-l05-wp5/`, and one ledger row in `/workspace/telemetry/cost-ledger.jsonl`.

Not changed: `grader-contract.md`, `frozen/check_frozen.py`, `frozen/lab-01/MANIFEST.sha256`, every frozen file, `.gitignore`, `.gitattributes`, the WP-1 to WP-4 returns, amendments, corrections, and pre-registrations, the scorers, `diff.py`, `validate.py`, `canfail_suite.py`, `run_lab05_wp2.py`, `run_lab05_wp3.py`, `run_lab05_wp4.py`, the earlier tests, other lab folders, the root `README.md`, and `.github/`.

## Follow-ups (out of scope or OPEN)
1. OPEN: the WP-5 catch-rate bar for seeded regressions. Russell's decision.
2. OPEN: any novelty threshold.
3. OPEN: human review of the 19 Layer B items. The human agreement stays OPEN with `human_n` 0.
4. OPEN: the three grader gaps CF-FU3, CF-FU4, and CF-FU6.
5. HELD: DEV-W4-1, the judged-row tension.
6. OPEN: tier confirmation.
7. WP-6: hardening and the Labs 02 to 04 evidence ingest. Not started.
8. The two review NIT items above. Carried.
9. CodexBot second read, push, PR, and CI are other seats' work.

## Handoff
The Handoff Manifest (mode 444) with its sha256, and the run-end report, are written after the final commit. They are in `/workspace/handoffs/l0205-w5-l05-wp5/`. Mesh routes the manifest.
