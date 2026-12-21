[register: ste-core]
# RT-4 - Lab 05 WP-4 return bundle (judge calibration slice)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no model call, no network. Times are CT.

## Requested (Mesh assignment ask-ewflhv; brief L0205-W4-L05-WP4)
Build the Lab 05 WP-4 judge calibration slice. Name the subjective dimension that a rule cannot score. Build a calibration harness that compares judge labels with human-reviewed labels. No human-reviewed label exists, so the human agreement is OPEN. Branch `claude/lab05-wp4`, base `main` at `0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1`. Brief sha256 `e33b2516bcb935d8ab3d571274ff4f9102ae9370ab5c400a43b613166e999752`. Local commits only. No push.

## Result (OBSERVED)
- Pre-registration: `docs/engineering/wp4-preregistration.md`. It is the first commit after the base (`6e2812f`, 2026-12-20 23:43:08 CT). It holds only that file. It names the inputs, the judge source, the agreement definitions, and the expected can-fail signals. It sets no threshold.
- Dated contract amendment, new file: `docs/engineering/grader-contract-amendment-2026-12-20-wp4.md`. It names `semantic_grounding` as the judged dimension. It gives the reason the rule `grounding` check cannot decide it (Q05, Q05-c2 `script_pass` true but `READER_UNSUPPORTED`). It records that the rule `grounding` score stays a rule score.
- Label register: `docs/engineering/wp4-label-register.json`. It lists both Layer B label files with path, sha256, writer, and writer kind `agent`. It records that no human label file exists. `human_reviewers` is empty.
- Harness: `src/calibration.py`. Human packet generator: `src/human_packet.py`.
- One command: `src/run_lab05_wp4.py`.
- Calibration record: `docs/engineering/returns/evidence/wp4-calibration-record.json` (`l05-calibration/1`, sha256 `0d0a471d9220f2702fb793cab6075bb3a6b3672f61a50d3b6fe8e96bfb8ab094`). It holds 19 item rows. It writes no judged row and no blended score.
- Human review packet for Russell: `docs/engineering/wp4-human-review-packet.md`. The returned human file format is in `docs/engineering/wp4-human-label-format.md`.
- Unit tests: `src/tests/test_calibration.py` (69 WP-4 tests).
- Can-fail proofs: `src/canfail_lab05_wp4.py`.
- Dated pre-registration amendments, new files: `wp4-preregistration-amendment-2026-12-20.md`, `-b.md`, and `-c.md`. Dated corrections, new files: `wp4-corrections-2026-12-21.md`, `-b.md`, and `-c.md`.

## Attempted
The worker (`claude-sonnet-5-5`, medium) wrote the pre-registration, the build, and the review fixes. The operator made the worktree, restored the frozen files, ran the read-only review loop (`claude-opus-5-5`, medium), wrote the round 5 corrections file, ran the clean-export checks, and wrote this return. The base `0d5ae22` was not in the local clone. A plain `git fetch` failed for credentials. A read-only `git fetch origin main` with the `gh` credential helper brought the base in. Nothing was pushed.

## Judge source (OBSERVED)
- The judge is the recorded agent file `frozen/lab-01/checker/output/wp6/claudebot-reviewer-labels.txt` (sha256 `078aefadf2e9a1ab716dbe29651bf782fdf1a9a49089f7bdaa95deee5e1009d4`). Writer: ClaudeBot reviewer seat. Writer kind: `agent`. Judge id: `recorded-agent-claudebot-reviewer-wp6`. No model call runs.
- The agent reference is `frozen/lab-01/checker/output/wp6/examiner-labels.txt` (sha256 `7e8fe2385abaeb19b2d57eb1865042e5111fbe53e03cc7225159efdd4bda0407`). Writer: Debug Examiner. Writer kind: `agent`.
- Independence: the judge file is one of the two agent reader files. The judge against its own file is not independent, and the record marks `judge_self_agreement` with `independent: false`. `agent_agreement` compares the two different agent readers. It restates the known inter-reader agreement of the same two Lab 01 WP-6 readers. It is not a new rater, and it is not a human agreement.
- A live model judge is a later choice for Russell. It needs a named model and a spend cap.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp4.py --out DIR
```
It runs the manifest pin and `frozen/check_frozen.py` first. It refuses (exit 1, writes nothing) unless both pass. It writes `DIR/wp4-calibration-record.json`. Exit 0 ok, 1 refused or failed, 2 usage.

## Restore step (amendment 1; FU-L05-1, FU-L05-7) (OBSERVED)
A clean `git archive` export of the head lacks the 7 untracked frozen files. Before the restore, `check_frozen.py` reported `FAIL: 86 listed files, 7 problem(s)` and exited 1. The restore ran from `lab-05-evaluation-platform/` in the export. For each missing file it ran `git -C /workspace/swarm/wt/claude/lab05-wp4 show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`. The restored files:
- `checker/output/wp6/mapping-descriptive.json`
- `checker/output/wp6/mapping-generate.json`
- `docs/engineering/returns/dsh-session-log.md`
- `docs/engineering/returns/evidence/wp4-live-model-output.txt`
- `docs/engineering/returns/evidence/wp4-unittest-output.txt`
- `wp8/output/rank.A6.jsonl`
- `wp8/output/unchanged-proof.txt`

After the restore, `check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0. The script is `/workspace/lab05-wp4-notes/clean-run.sh`.

## Acceptance (OBSERVED on a clean git archive export of b0e7474, after the restore step)
| # | Check | Result |
|---|---|---|
| 1 | `python3 -B frozen/check_frozen.py` | exit 0, `OK: 86 listed files, 0 problem(s)` |
| 2 | WP-2 command | exit 0. The 5 output sha256 values equal the WP-2 return values: `b26a84a8...efc6`, `1569d3e9...e81`, `1fd632e6...487`, `d9e81cf3...3dd`, `4daf978d...872` |
| 3 | WP-3 command | exit 0. Record sha256 `f9effa35598d1652f40d1548eb78db14f4c699350eef750305ade981d837dc4e`, equal to the committed record |
| 4 | WP-2 and WP-3 unit tests | 68 WP-2 tests OK, 32 WP-3 tests OK, 100 total |
| 5 | WP-4 command | exit 0. It wrote `wp4-calibration-record.json` |
| 6 | Human and agent agreement | `human_agreement` `OPEN`, `human_n` 0. `agent_agreement` 19/19, n 19, labelled "agent-agreement proxy; not a human agreement" |
| 7 | Judged rows | 0 judged rows written. The harness checks judged rows in its own code |
| 8 | Two WP-4 runs | byte-identical, sha256 `0d0a471d9220f2702fb793cab6075bb3a6b3672f61a50d3b6fe8e96bfb8ab094`, equal to the committed record |
| 9 | WP-4 unit tests | 69 tests OK. All tests together: 169 OK |
| 10 | Can-fail proofs | (a), (b), (c), (d) each went red as expected. Script exit 0 |
| 11 | `frozen/lab-01/` unchanged | see below |
| 12 | Protected files | see scope self-check |
| 13 | Human review packet | 19 items, 19 empty `Human label:` fields, 0 filled. The question, claim, and passage blocks equal the frozen packet. The only label words are in the instruction line, which names the two words a reviewer may write. No agent label appears |
| 14 | No bar | no measurement bar, catch-rate bar, or agreement-rate floor. The 12 of 16 bar is not restated |
| 15 | No model call | no model call, no LLM judge call, no paid service |

## Calibration results (OBSERVED)
- `human_agreement`: `OPEN`, `human_n` 0. OPEN. No human-reviewed label exists. The builder wrote no human label.
- `agent_agreement`: 19 of 19, `n` 19. OBSERVED. It is an agent-agreement proxy, not a human agreement.
- `judge_self_agreement`: 19 of 19, `n` 19, `independent: false`. OBSERVED.
- The two agreements are reported separately. There is no blended score.

## Can-fail proofs (OBSERVED, clean export of b0e7474, scratch copies only)
- (a) A judged row without `agreement_rate`: `check_judged_rows` returned `missing agreement_rate`. A row with `human_n` 0 that presents the agent proxy as a human agreement was also rejected. Went red.
- (b) A register with a human entry whose writer is Debug Examiner, with a valid path and the writer on `human_reviewers`: the register check rejected it, and `run_lab05_wp4.py --register <scratch register>` exited 1 and wrote no record. Went red.
- (c) `I001` changed to UNSUPPORTED in the judge file of a scratch frozen copy: `agent_agreement` went from 19/19 to 18/19, and only `I001` disagreed. The proof runs the harness directly, because an edited manifest fails the command pin. Went red.
- (d) One byte changed in the scratch copy of `layer-b-packet.md`: `check_frozen.py` exited 1, and the WP-4 command exited 1 with `REFUSING TO RUN` and wrote no record. Went red.

## Acceptance 11: frozen files unchanged (OBSERVED, worktree, after the runs)
`git status --porcelain -- lab-05-evaluation-platform/frozen/lab-01` printed nothing.
`git status --porcelain --ignored -- lab-05-evaluation-platform/frozen/lab-01` listed only the 7 restored files as `!!`.

## Commit order (OBSERVED, git log)
```
6e2812f 2026-12-20 23:43:08 -0600 Lab 05 WP-4: pre-registration (judge calibration slice)
469fd81 2026-12-20 23:46:41 -0600 Lab 05 WP-4: judge calibration harness, label register, calibration record, human review packet, command, tests, can-fail proofs, amendment
56aa56c 2026-12-20 23:52:11 -0600 Lab 05 WP-4: review round 1 fixes
286dd60 2026-12-20 23:56:28 -0600 Lab 05 WP-4: review round 2 fixes
80047a1 2026-12-21 00:01:33 -0600 Lab 05 WP-4: review round 3 fixes
fff2d72 2026-12-21 00:05:27 -0600 Lab 05 WP-4: review round 4 fixes
394cfd9 2026-12-21 00:09:08 -0600 Lab 05 WP-4: record review round 5 findings
b0e7474 2026-12-21 00:12:45 -0600 Lab 05 WP-4: review round 6 fixes
```
This return is the next commit.

## Review rounds (read-only claude-opus-5-5, medium)
1. Round 1 (on `469fd81`): 2 MAJOR, 2 MINOR, 1 NIT. A human file could never be read through the manifest reader. The agent-name check accepted model ids as human writers. The human file format was not defined. The amendment header overstated. Fixed in `56aa56c`.
2. Round 2 (on `56aa56c`): 1 MAJOR, 3 MINOR, 1 NIT. The round 1 strict judged-row check rejected a row with `human_n` 0, against brief deliverable 7. The check missed some bad rows. The name filter blocked real human names. The pre-registration amendment had two false claims. Fixed in `286dd60`.
3. Round 3 (on `286dd60`): 4 MINOR, 2 NIT. Judge and reference could name the same file. Malformed input crashed the checks. An empty human file gave a false gap text. Amendment b misdescribed the token list. Fixed in `80047a1`.
4. Round 4 (on `80047a1`): 1 MINOR, 3 NIT. The README missed amendment c. Fixed and recorded in `fff2d72`.
5. Round 5 (on `fff2d72`): 1 MINOR, 3 NIT. A wrong contract citation. Recorded in `394cfd9`.
6. Round 6 (on `394cfd9`): 2 MINOR. The judge role was not tied to the pre-registered judge file. Some Mesh seats passed as human writers. Fixed in `b0e7474`.
7. Round 7 (on `b0e7474`): VERDICT CLEAN. No new finding.

Leftover recorded NIT items: the date in the name of amendment c, the proof (b) scratch copy and filter text, and the `human_n` wording in the format file. Each is recorded in `wp4-corrections-2026-12-21-b.md`.

## Deviations
- DEV-W4-1: round 1 made the judged-row check reject every row with `human_n` 0. Brief deliverable 7 says such a row records the human agreement as OPEN. Round 2 restored the brief reading. Amendment b of the pre-registration records this. The tension with contract 3.3 and 4.1 is HELD for Mesh and Solutions Architecture.
- DEV-W4-2: proof (c) runs the harness directly, not through the one command, because an edited manifest fails the manifest pin.
- DEV-W4-3: the pre-registration says the restore step found all 7 untracked frozen files already present. The operator restored them in the new worktree before the worker started. OBSERVED.
- Process note: the base was fetched read-only with the `gh` credential helper, as the plain fetch failed for credentials.

## Carried follow-ups
| Id | WP-4 action |
|---|---|
| DEV-W3-4 | Recorded only. The WP-3 suite is not changed. |
| FU-L05-WP3-N1 | Carried. |
| FU-L05-WP3-N2 | Carried. |
| FU-L05-WP3-N3 | Carried. |
| FU-L05-WP3-N4 | Carried. The WP-3 amendment is not edited. |
| FU-L05-WP3-N5 | Recorded only. The WP-4 pre-registration says the brief records Russell's issue choice, and the builder did not check the Mesh chat. |
| FU-L05-WP3-G1 | Carried. The grader gaps CF-FU3, CF-FU4, and CF-FU6 stay OPEN. |
| FU-L05-WP2-1 | Recorded only. The WP-4 amendment states exactly what it adds and does not say "Amends nothing". |
| FU-L05-WP2-2 | Carried. The partial `abstain_correct` scorer is not built. |
| FU-L05-WP2-3 | Carried. |
| FU-L05-WP2-4 | Carried. |
| FU-L05-WP2-5 | Carried. |
| FU-L05-WP2-6 | Carried. |
| FU-L05-WP2-7 | Carried. |
| FU-L05-WP2-8 | Carried. |
| FU-L05-WP2-9 | Carried. |
| FU-L05-1 | Used the restore step as a run rule. `.gitignore` not changed. |
| FU-L05-2 | Carried. |
| FU-L05-3 | Carried. No file added to the frozen set. |
| FU-L05-4 | Addressed in part. The WP-4 amendment names `semantic_grounding` as the judged dimension. The rule scorer is not changed. |
| FU-L05-5 | Carried. WP-4 makes no quality claim. The Layer B items are a calibration set, not an independent test set. |
| FU-L05-6 | Carried. DEV-9 is Russell's open decision. No bar is set. |
| FU-L05-7 | Used `lab-05-evaluation-platform/` as the restore directory. |
| FU-L05-8 | Carried. No CI change. |

## Scope self-check
`git diff --name-only 0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1` on `b0e7474`:
```
lab-05-evaluation-platform/docs/engineering/grader-contract-amendment-2026-12-20-wp4.md
lab-05-evaluation-platform/docs/engineering/returns/evidence/wp4-calibration-record.json
lab-05-evaluation-platform/docs/engineering/wp4-corrections-2026-12-21-b.md
lab-05-evaluation-platform/docs/engineering/wp4-corrections-2026-12-21-c.md
lab-05-evaluation-platform/docs/engineering/wp4-corrections-2026-12-21.md
lab-05-evaluation-platform/docs/engineering/wp4-human-label-format.md
lab-05-evaluation-platform/docs/engineering/wp4-human-review-packet.md
lab-05-evaluation-platform/docs/engineering/wp4-label-register.json
lab-05-evaluation-platform/docs/engineering/wp4-preregistration-amendment-2026-12-20-b.md
lab-05-evaluation-platform/docs/engineering/wp4-preregistration-amendment-2026-12-20-c.md
lab-05-evaluation-platform/docs/engineering/wp4-preregistration-amendment-2026-12-20.md
lab-05-evaluation-platform/docs/engineering/wp4-preregistration.md
lab-05-evaluation-platform/src/README.md
lab-05-evaluation-platform/src/calibration.py
lab-05-evaluation-platform/src/canfail_lab05_wp4.py
lab-05-evaluation-platform/src/human_packet.py
lab-05-evaluation-platform/src/run_lab05_wp4.py
lab-05-evaluation-platform/src/tests/test_calibration.py
```
This return file adds `lab-05-evaluation-platform/docs/engineering/returns/RT-4-wp4-return.md`. All paths are under `lab-05-evaluation-platform/`. The added lines before this return are 2,388.

Outside the repo: worktree metadata in `/workspace/swarm/repos/ael-claude-l02`, notes, scripts, and CLI logs in `/workspace/lab05-wp4-notes/` and `/workspace/handoffs/l0205-w4-l05-wp4/`, scratch exports under `/tmp/l05wp4-*`, handoff files in `/workspace/handoffs/l0205-w4-l05-wp4/`, and one row in `/workspace/telemetry/cost-ledger.jsonl`.
Not changed: `grader-contract.md`, `frozen/check_frozen.py`, `frozen/lab-01/MANIFEST.sha256`, every frozen file, `.gitignore`, `.gitattributes`, the WP-1, WP-2, and WP-3 returns, amendments, and pre-registrations, the scorers, `diff.py`, `validate.py`, `run_lab05_wp2.py`, `run_lab05_wp3.py`, other lab folders, root `README.md`, `.github/`. `lab-01-document-assistant/` was read only through `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path>` in the restore step.

## Follow-ups (out of scope or OPEN)
1. OPEN: human review of the 19 Layer B items. Russell decides who reviews them and when. The packet is ready, with empty label fields.
2. OPEN: a live model judge, its model, and its spend cap.
3. OPEN: measurement bars, DEV-9, and any agreement-rate floor.
4. OPEN: more than one human reviewer file. The register accepts one human file.
5. HELD: the judged-row tension between brief deliverable 7 and contract 3.3 and 4.1.
6. OPEN: tier confirmation.
7. CodexBot second read, push, PR, and CI are other seats' work.

## Handoff
The Handoff Manifest (mode 444) with its sha256, and the run-end report, are written after the final commit. They are in `/workspace/handoffs/l0205-w4-l05-wp4/`. Mesh routes the manifest.
