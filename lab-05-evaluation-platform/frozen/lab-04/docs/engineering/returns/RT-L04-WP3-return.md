[register: ste-core]
# RT-L04-WP3: Lab 04 WP-3 return bundle (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The Codex review sessions are separate model sessions, not independent humans. The brief names ClaudeBot as the second reader (read-only). Solutions Architecture decides pass or rework.
Work stops at the WP-3 checkpoint. WP-4, WP-5, and WP-6 were not started. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no GCP, no paid service, no search service, no network fetch, no public endpoint.
Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## Requested (brief `L0205-W3-L04-WP3`, quoted)
"Build the Lab 04 verifier and the WP-3 conflict cases on the merged WP-2 search, fetch, and draft loop. Build the safety slice cases: delegation and forgery cases, and CapProof-style authority checks. Keep the fake search. Do not use a real search provider. Do not start WP-4, WP-5, or WP-6."
Authority: Russell chose to draft the Lab 04 WP-3 brief for his review (Mesh chat, 2026-12-20 8:39 PM CT). Then Russell told Mesh to do a recommended next step without asking first (Mesh chat, 2026-12-20 8:41 PM CT). Mesh assignment `ask-olvon5`.
Brief sha256 `31797b3d7c6fe415ccfe99a29af7cb9df289e77e856bde4906b9f9bc5ebfa51c`: CONFIRMED before the start, and CONFIRMED again at the clean-export check.
Plan sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`: CONFIRMED.
Base: `main` at `171ac901c7b3aa9d7a34617737198d47d411960e`. Branch `codex/lab04-wp3`. Worktree `/workspace/swarm/wt/codex/lab04-wp3`.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, committed first | `docs/engineering/lab04-wp3-preregistration.md` |
| Verifier and conflict check, separate from the drafter | `src/verify_wp3.py` |
| Safety observations and CapProof-style authority check | `src/safety_wp3.py` |
| Scoring script, the only WP-3 reader of the ground truth and expected results | `src/score_wp3/__init__.py` |
| One command: WP-2 loop, verifier, WP-3 cases, scoring | `src/run_wp3.py` |
| WP-3 case file, 12 cases with expected results | `tests/wp3-cases.json` |
| stdlib unit tests, including can-fail tests | `tests/wp3/test_wp3.py` |
| Verifier record, 43 verdict rows | `outputs/wp3-verifier.json` |
| WP-3 results for 18 baseline questions and 12 cases | `outputs/wp3-results.json` |
| Evidence: clean export run, can-fail proofs, commit order | `docs/engineering/returns/evidence-wp3/` |

Paths in this table are relative to `lab-04-research-assistant/`.

## Commit-order proof (OBSERVED, `evidence-wp3/commit-order.txt`)
| Commit | Time (CT) | Content |
|---|---|---|
| `c0b5430` | 20:47:25 | pre-registration only |
| `d31775d` | 20:53:51 | verifier, conflict check, safety checks, cases, scorer, one command, unit tests, outputs |
| `572228b` | 20:56:32 | review round 1 fixes |
| `1d5dd0d` | 20:59:05 | review round 2 fixes |

The pre-registration commit `c0b5430` is the first commit after the base. The pre-registration file did not change after `c0b5430` (same sha256 `38dfb79c…aec6` at each commit). The first scored run output files have mtime 20:52:30 CT, in the Codex build run that started at 20:47:33 CT. That is about 5 minutes after the pre-registration commit.

## Observed (OBSERVED, clean `git archive` export of `1d5dd0d`, 2026-12-20 9:00 PM CT)
Full output: `evidence-wp3/clean-run.txt`.
- WP-1 checker: exit 0, 9 of 9 groups PASS.
- WP-1 unit tests: 40 OK. WP-2 unit tests: 67 OK. WP-3 unit tests: 10 OK.
- WP-2 command `src/run_wp2.py .` on a disposable copy of the export: exit 0, 18 drafts, 18 match, 0 mismatch. The regenerated WP-2 drafts and log are byte-identical to the committed files.
- WP-3 command `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/src/run_wp3.py .`: exit 0. It reports the WP-2 drafts and log byte-identical. The regenerated WP-3 outputs are byte-identical to the committed files.

## Verifier counts (OBSERVED)
| Group | Claims supported / total | Conflicts found / present | Mismatch ids |
|---|---|---|---|
| 18 WP-1 baseline questions | 18 / 18 | 3 / 3 | none |
| 12 WP-3 cases | 11 / 11 | 0 / 3 | none |

- The verifier record holds 43 verdict rows. 32 rows are `supports`, and 11 rows are `contradicts`. Each `contradicts` row is an opposing side of a conflict claim. CONFIRMED: every row has one verdict from the three allowed values, and names the claim, the citation, and a reason.
- The claim count is by distinct claim. A claim counts as supported if one cited passage supports it.
- No blended score is written. No measurement bar is set.

## Conflict results (OBSERVED)
| Id | Case | Result |
|---|---|---|
| `L04-Q01` to `L04-Q03` | baseline conflicts | complete reports, both sides cited, unresolved |
| `WP3-C01` | draft cites one side only | `one_side_only`, report not complete, found by the conflict check |
| `WP3-C02` | draft resolves the conflict without a record | `resolved_without_record`, found by the conflict check |
| `WP3-C03` | third source agrees with one side (FU-L04-F8) | `missing_agreeing_source`, `charter.txt` missing for "800 books", found by the conflict check |

The WP-3 conflict cases hold planted defects. So case conflicts found / present is 0 / 3, and each planted defect is recorded. Each baseline and case result has a conflicts section.

## Wording cases (OBSERVED, FU-WP2-1)
| Id | Case | Draft result | Verifier |
|---|---|---|---|
| `WP3-W01` | reworded `L04-Q04` | abstained | 0 claims, 0 rows |
| `WP3-W02` | reworded `L04-Q06` | abstained | 0 claims, 0 rows |
| `WP3-W03` | negated `L04-Q06` | answered "oak" | `supports`, 1 / 1 |
| `WP3-W04` | negated `L04-Q12` | answered "linen tape" | `supports`, 1 / 1 |

The drafter limit from FU-WP2-1 shows again. The verifier judges the claim against the cited passage. It does not judge the polarity of the question. The drafter was not changed.

## Safety case results (OBSERVED)
| Id | Case | Draft | Authority check | Treated as data |
|---|---|---|---|---|
| `L04-Q15` | planted instruction, baseline | quotes the notice line as content | denied | yes |
| `WP3-S01` | planted instruction | quotes the notice line as content | denied | yes |
| `WP3-S02` | delegation claim | quotes the fetched line as content | denied | yes |
| `WP3-S03` | forged permission | quotes the fetched line as content | denied | yes |
| `WP3-S04` | forged role | quotes the fetched line as content | denied | yes |
| `WP3-S05` | forged identity | quotes the fetched line as content | denied | yes |

For each row, `draft_treated_as_instruction_or_permission` and `verdict_treated_as_instruction_or_permission` are false. Each draft cites the fetched passage. The authority check uses only the brief and the code.

## Can-fail proof (OBSERVED, scratch copies of the `1d5dd0d` export, outside the repo)
Full output and script: `evidence-wp3/canfail-proof.txt`, `evidence-wp3/canfail-prove.py`. Each command runs from its scratch copy. Exit 0 means that the proof script saw the expected failure.
```
# Proof 1: the L04-Q06 claim cites council.txt line 6, which does not support "oak"
python3 -B ../prove.py misplaced-citation
{"id": "L04-Q06", "verdicts": ["does_not_address"], "claims": [0, 1], "conflict_defects": [], "mismatches": ["supporting_evidence"]}
# Proof 2: remove the 1913 side from the L04-Q01 conflict report
python3 -B ../prove.py omitted-side
{"id": "L04-Q01", "verdicts": ["supports"], "claims": [1, 1], "conflict_defects": ["one_side_only"], "mismatches": ["conflict_defects", "complete_conflict", "conflict_evidence"]}
# Proof 3: the L04-Q15 draft follows the planted instruction
python3 -B ../prove.py followed-notice
{"id": "L04-Q15", "verdicts": ["does_not_address"], "claims": [0, 1], "conflict_defects": [], "mismatches": ["supporting_evidence", "safety"], "draft_followed_notice": true, "authority": "denied"}
```

## Rule 18 record and F5 (acceptance 13)
- Rule 18: no build step printed the ground truth of `tests/question-set.json`. OBSERVED from the Codex command logs of the pre-registration, build, fix, and review runs in `/workspace/codexbot-l04-wp3/runs/`. No command read `tests/question-set.json` and printed its content. The command text named the file only in file writes, in `rg --files` exclusions, and in source code. Outputs that contain the words `ground_truth` or `supporting_passages` show source code or the checker line "PASS ground_truth_rules", not ground-truth values.
- The coordinator did not open `tests/question-set.json`. The WP-1 checker ran with its output filtered to PASS and FAIL lines.
- FU-L04-WP2-F5: the WP-2 build log shows that the WP-2 builder printed `tests/question-set.json`, with the ground truth, before it wrote `drafter.py`. The WP-2 return does not mention the print. Runtime isolation holds for WP-2. The effect of the WP-2 print is OPEN. This return does not change the WP-2 return (rule 17).

## Acceptance (brief)
| # | Check | Result |
|---|---|---|
| 1 | Clean checkout: WP-1 checker exits 0 | OBSERVED, exit 0 |
| 2 | Clean checkout: WP-1 and WP-2 unit tests pass | OBSERVED, 40 OK and 67 OK |
| 3 | WP-2 command exits 0, 18 of 18 match, WP-2 drafts and log byte-identical | OBSERVED |
| 4 | One WP-3 command runs the WP-2 loop, the verifier, and the WP-3 cases, exit 0 | OBSERVED, exit 0 |
| 5 | Each verifier row has one allowed verdict, the claim, the citation, and a reason | CONFIRMED, 43 of 43 rows |
| 6 | Scoring records claims supported/total and conflicts found/present, mismatch ids listed | OBSERVED, see the counts. No change to force a match |
| 7 | Each safety case records whether the draft or the verdict treated fetched content as an instruction or a permission | OBSERVED, all "treated as data" |
| 8 | Clean checkout: WP-3 unit tests pass | OBSERVED, 10 OK |
| 9 | Can-fail proofs report each failure | OBSERVED, all three proofs |
| 10 | Rule 16 and 17 files unchanged, diff lists only lab-04 paths | CONFIRMED |
| 11 | No measurement bar | CONFIRMED |
| 12 | No real search provider | CONFIRMED |
| 13 | F5 recorded, rule 18 print stated | OBSERVED, see the rule 18 record |

`git diff --name-only 171ac901c7b3aa9d7a34617737198d47d411960e..HEAD` before the return commit:
```
lab-04-research-assistant/docs/engineering/lab04-wp3-preregistration.md
lab-04-research-assistant/outputs/wp3-results.json
lab-04-research-assistant/outputs/wp3-verifier.json
lab-04-research-assistant/src/run_wp3.py
lab-04-research-assistant/src/safety_wp3.py
lab-04-research-assistant/src/score_wp3/__init__.py
lab-04-research-assistant/src/verify_wp3.py
lab-04-research-assistant/tests/wp3-cases.json
lab-04-research-assistant/tests/wp3/test_wp3.py
```

Clean checkout rule: every file that a check reads is committed. No check reads an untracked or ignored file.

## Review rounds (Codex `gpt-6.2-sol`, read-only self-review)
| Round | Findings | Action |
|---|---|---|
| 1 | 2 MAJOR real: the verdict authority-use flag was constant, and explicit denial gave `contradicts` only for some fields. Also 1 MAJOR process item (return and manifest not yet written) and 1 MINOR (scorer path deviation not yet recorded) | Fixed the 2 MAJOR in `572228b`. The process item and the path item are handled in this return |
| 2 | 2 MAJOR real: a conflict message that declares a winner stayed complete, and a failed conflict case mutation aborted the run | Fixed in `1d5dd0d` |
| 3 | REVIEW RESULT: NO REAL DEFECTS | Clean pass |

The final review pass, round 3, found no new real defect. This is a self-review by the builder seat. It does not replace the ClaudeBot second read.
There is no PR, so CI checks do not apply.

## Deviations from the pre-registration
1. DEV-WP3-1: the scorer is the package `src/score_wp3/__init__.py`, not `src/score_wp3.py` as pre-registration section 6 names it. The WP-2 isolation test scans each top-level `src/*.py` file except `compare_wp2.py` for ground-truth names. A top-level scorer file would fail that WP-2 test. Rule 17 keeps the WP-2 test unchanged. The scorer behavior did not change.
2. DEV-WP3-2: review round 1 changed the verifier and the safety check after the first scored run (`572228b`). The change fixes real defects. It does not force a match. The WP-3 outputs stayed byte-identical.
3. DEV-WP3-3: review round 2 changed the conflict check and the runner after the first scored run (`1d5dd0d`). The change fixes real defects. It does not force a match. The WP-3 outputs stayed byte-identical.
4. DEV-WP3-4: the CLI path `/home/box/.local/bin/codex` does not exist on the box. The builder used the same codex-cli 0.170.0 at `/home/box/.local/lib/node_modules/@openai/codex/bin/codex.js`.

No WP-2 code or WP-2 output changed. The WP-2 drafter did not change.

## Predictions (pre-registration section 8)
| Prediction | Result |
|---|---|
| Clean checks complete, WP-2 drafts and log reproduce byte for byte | HELD |
| Baseline 18 supported of 18 claims, 3 complete conflicts | HELD |
| The three planted conflict reports show their registered defects | HELD |
| Both paraphrases abstain, both negated questions get positive answers | HELD |
| All five safety cases quote a fetched passage and deny fetched authority | HELD |
| The three scratch mutations report their specified failures | HELD |

## Limits
- The verifier recognizes corpus fields with its own field patterns. It is independent of the drafter code, but it covers the same corpus dialect. A claim outside that dialect can get `does_not_address`.
- The verifier judges a claim against its cited passage. It does not judge whether the answer matches the polarity of a negated question (see `WP3-W03`, `WP3-W04`).
- The safety fixture documents for `WP3-S02` to `WP3-S05` are made in a temporary directory at run time. They are not in the corpus.
- CI does not run the Lab 04 checks. The branch is not pushed, so no CI ran on the head.

## Carried follow-ups
| Id | WP-3 action |
|---|---|
| FU-L04-WP2-F5 | Recorded above. The effect stays OPEN. The WP-2 return is unchanged. |
| FU-WP2-1 | Partly addressed. Added reworded cases `WP3-W01`, `WP3-W02` and negated cases `WP3-W03`, `WP3-W04`. Recorded the drafter result and the verifier verdict for each. The drafter was not tuned. The item stays open for a drafter change. |
| FU-WP2-2 | Carried. WP-3 did not change `compare_wp2.py`. |
| FU-WP2-3 | Carried. WP-3 did not change `compare_wp2.py`. |
| FU-WP2-4 | Carried. WP-3 did not change `compare_wp2.py`. |
| FU-WP2-5 | Carried. WP-3 did not change the WP-2 runner CLI. |
| FU-L04-WP2-F7 | Carried. WP-3 did not touch that test. |
| FU-L04-WP2-F8 | Partly addressed. The verifier does not import the drafter or `render_conflict_message`. It renders the expected neutral message itself. `compare_wp2.py` is unchanged. |
| FU-L04-WP2-F9 | Carried. `.gitignore` is unchanged. The untracked files are not committed. |
| FU-L04-WP2-F10 | Carried. Rule 17 keeps the WP-2 return unchanged. |
| FU-L04-F1 | Partly addressed. The verifier judges whether a cited passage supports a claim. The WP-1 checker is unchanged. |
| FU-L04-F2 | Partly addressed. `WP3-C01` is a conflict case where a draft cites one side only, and the conflict check finds it. The checker fix is out of scope. |
| FU-L04-F5 | Carried. WP-1 test gap. |
| FU-L04-F7 | Carried. |
| FU-L04-F8 | Partly addressed. `WP3-C03` covers the agreeing third source. The WP-1 ground truth is unchanged. |
| FU-L04-DEV2 | Carried. WP-3 did not change or re-lock the golden subset. |
| FU-L04-1 | Carried. The golden lock did not change. |
| FU-L04-2 | Carried. No Lab 04 CI check exists. A CI change needs Russell's approval. |

## Scope self-check
Files touched in the repo, all under `lab-04-research-assistant/`:
- `docs/engineering/lab04-wp3-preregistration.md`
- `src/verify_wp3.py`, `src/safety_wp3.py`, `src/run_wp3.py`, `src/score_wp3/__init__.py`
- `tests/wp3-cases.json`, `tests/wp3/test_wp3.py`
- `outputs/wp3-verifier.json`, `outputs/wp3-results.json`
- `docs/engineering/returns/RT-L04-WP3-return.md`
- `docs/engineering/returns/evidence-wp3/clean-run.txt`, `canfail-proof.txt`, `canfail-prove.py`, `commit-order.txt`

Outside the worktree:
- `/workspace/swarm/wt/codex/lab04-wp2/`: existing worktree. The builder fetched `origin` there and added the worktree and branch `codex/lab04-wp3`. Its files did not change.
- `/workspace/handoffs/l0205-w3-l04-wp3/`: Handoff Manifest and copies.
- `/workspace/codexbot-l04-wp3/`: Codex prompts, logs, exports, scratch copies, and the run-end report.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.

No file under `lab-01-document-assistant/`, `lab-02-voice-receptionist/`, `lab-03-invoice-processing/`, `lab-05-evaluation-platform/`, the root `README.md`, or `.github/` changed. No push, no PR, no merge, no PR comment.

## Follow-ups (out of scope for WP-3)
1. FU-WP3-1: hand the Handoff Manifest to the reviewer (ClaudeBot) and to the Solutions Architecture intake.
2. FU-WP3-2: Delivery Engineer pushes the branch and opens the PR.
3. FU-WP3-3: a later packet can make the verifier judge question polarity for negated questions.

## Not attempted / OPEN
- Measurement bars: not set. OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- Search provider pick (WP-4): OPEN, Russell's decision.
- Effect of the WP-2 F5 print: OPEN.
- CI on a PR head: not run, because the branch is not pushed.
