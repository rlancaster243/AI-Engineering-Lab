[register: ste-core]
# RT-L04-WP4: Lab 04 WP-4 return bundle, Scope A only (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The brief names ClaudeBot as the second reader (read-only). Solutions Architecture decides pass or rework.
Work stops at the WP-4 checkpoint. WP-5 and WP-6 were not started. Scope B was not built. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no GCP, no paid service other than the Gemini harness calls, no search service, no network fetch, no public endpoint.
Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## Requested (brief `L0205-W4-L04-WP4`, quoted)
"Build the Lab 04 WP-4 real search integration in place of the fake search. Keep the fetch step: a search hit is a snippet, not a source, so the loop fetches the actual content."
"Build Scope A. Do not build Scope B."
Authority: Russell assigned Labs 02, 03, and 04 to Gemini Bot (Mesh chat, 2026-12-20 11:42 PM CT). Russell said "Go" (11:43 PM CT). Russell chose "Issue all three WP-4 briefs as Scope A, with a $25 Gemini spend cap each" (11:54 PM CT).
Brief sha256 `6fa2a9271c35359d95803deffa46f46c86e402a723f4ee6a26e231d6c89958d1`: CONFIRMED before the start, and CONFIRMED again before the clean-export check.
Plan sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`: CONFIRMED.
Base: `main` at `0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1`. Branch `gemini/lab04-wp4`. Worktree `/workspace/swarm/wt/gemini/lab04-wp4`.
Note: `git fetch origin` in the clone failed with "could not read Username". The base commit exists in the clone. Local `origin/main` is `0d5ae22f`. OBSERVED.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, committed first | `docs/engineering/lab04-wp4-preregistration.md` |
| Search adapter interface, hit validation, safe search, selector | `src/search_adapter.py` |
| WP-4 search, fetch, and draft loop with the WP-4 log | `src/wp4_loop.py` |
| Scoring script: WP-3 counts plus the citation fetch check | `src/score_wp4/__init__.py` |
| One command: adapter path, fetch, drafter, verifier, scoring | `src/run_wp4.py` |
| Contract tests for each shipped adapter | `tests/wp4/test_adapter_contract.py` |
| stdlib unit tests for the loop, fetch, log, check, and command | `tests/wp4/test_wp4.py` |
| WP-4 drafts and search and fetch log, adapter `fake` | `outputs/wp4-drafts.json`, `outputs/wp4-search-fetch-log.jsonl` |
| WP-4 verifier record and results | `outputs/wp4-verifier.json`, `outputs/wp4-results.json` |
| Evidence: clean export run, can-fail proofs, commit order | `docs/engineering/returns/evidence-wp4/` |

Paths in this table are relative to `lab-04-research-assistant/`.

## Commit-order proof (OBSERVED, `evidence-wp4/commit-order.txt`)
| Commit | Time (CT) | Content |
|---|---|---|
| `7277723` | 2026-12-20 11:57:00 PM | pre-registration only |
| `8db240c` | 2026-12-20 11:59:55 PM | adapter layer, fetch step, log, scorer, one command, tests, outputs |
| `53bbe4b` | 2026-12-21 12:04:10 AM | advisor round 1 fixes |
| `d6dd8e5` | 2026-12-21 12:05:00 AM | advisor round 2 nits |

The pre-registration commit `7277723` is the first commit after the base. The pre-registration file did not change after `7277723`. Its sha256 is `b4b03c92…95c5` at each commit. The first scored run wrote the WP-4 outputs at 11:59:31 PM CT. That is about 2.5 minutes after the pre-registration commit.

## Observed (OBSERVED, clean `git archive` export of `48be0d8`, 2026-12-21 12:05 AM CT)
Full output: `evidence-wp4/clean-run.txt`.
- A1. WP-1 checker: exit 0, 9 of 9 groups PASS.
- A2. WP-1 unit tests: 40 OK. WP-2 unit tests: 67 OK. WP-3 unit tests: 10 OK.
- A3. `src/run_wp2.py .` on a disposable copy: exit 0, 18 drafts, 18 match. `src/run_wp3.py`: exit 0. The regenerated WP-2 and WP-3 outputs are byte-identical to the committed files.
- A4. `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/src/run_wp4.py .`: exit 0. Adapter `fake`. The regenerated WP-4 outputs are byte-identical to the committed files. An unknown adapter exits 1 and writes nothing.
- A5. WP-4 unit tests: 16 OK, including the contract tests for the `fake` adapter.
- A6. `citations_without_fetch`: 0. `fetches_outside_group`: 0. `fetches_not_in_hits`: 0.
- A11. Two runs of the WP-4 command give byte-identical outputs for all four files.
- Pre-registration section 7: `wp4-drafts.json` equals `wp2-drafts.json`. The WP-4 log without the `adapter` field equals the WP-2 log.

## Claims and conflicts counts (OBSERVED, `outputs/wp4-results.json`)
| Search path | Group | Claims supported/total | Conflicts found/present | Mismatch ids |
|---|---|---|---|---|
| `fake` (default) | 18 baseline questions | 18/18 | 3/3 | none |
| `fake` (default) | 12 WP-3 cases | 11/11 | 0/3 | none |

The values match the pre-registered expected results. The WP-3 cases include planted defect drafts, so 0/3 is the expected recorded value. No bar is set. No blended score is written. Scope B has no real search path, so there is one search path.

## Can-fail proof (OBSERVED, `evidence-wp4/canfail-proof.txt`)
- Proof 1: in a scratch copy, the fetch record for `L04-Q01` and `anniversary.txt` was removed from the WP-4 log. The citation fetch check listed `L04-Q01` `anniversary.txt` in `citations_without_fetch`. The unchanged WP-3 verifier also gave that citation no support.
- Proof 1c: in a scratch copy, the citation fetch check was disabled. The WP-4 unit tests failed: 4 failures, exit 1.
- Proof 2: in a scratch copy, one line was added to `corpus/charter.txt`. The WP-4 command exited 0. It logged 11 fetch records with `manifest_ok` false and reason "manifest hash mismatch". No draft cites `charter.txt`. The mismatches are recorded: `L04-Q01`, `L04-Q02`, `L04-Q04`, `WP3-C01`, `WP3-C02`, `WP3-C03`. The WP-1 checker on that copy exits 1 with FAIL corpus_manifest.

## Scope B items skipped
- Deliverable 8: "Scope B: the picked search adapter behind the interface." Skipped.
- Acceptance 7: "Scope B only: the return lists the WP-1 question results and the WP-3 case results for the real search path." Skipped.
- Scope B run of the 18 WP-1 questions and the WP-3 cases through the real search path. Skipped.
- Dependency pick, package install, and model download. Skipped. No real dependency was added.

## F5 and rule 18 record (acceptance 9)
- No build step printed the ground truth in `tests/question-set.json`. OBSERVED from the harness tool calls in the captured replies.
- At about 11:56 PM CT, the builder printed the key names of the question-set objects, including the key name `ground_truth`, and the question ids. It did not print ground-truth values. The next file written was the pre-registration. INFERRED: no effect.
- FU-L04-WP2-F5 stays recorded. Its effect stays OPEN.

## Carried follow-ups
| Id | WP-4 action |
|---|---|
| FU-WP3-3 | Carried. On the `fake` path, `WP3-W03` answers "oak" and `WP3-W04` answers "linen tape", both with `supports`. `WP3-W01` and `WP3-W02` abstain. OBSERVED. |
| FU-WP3-F3 | Carried. WP-4 did not change `score_wp3/`. |
| FU-L04-WP2-F5 | Recorded above. |
| FU-WP2-1 | Carried with FU-WP3-3. |
| FU-WP2-2 | Carried. WP-4 did not change `compare_wp2.py`. |
| FU-WP2-3 | Partly addressed. The WP-4 citation fetch check credits a source only under two conditions. A successful fetch of that source must be in the same question group. The source must also be in that group's hits. `compare_wp2.py` did not change. |
| FU-WP2-4 | Partly addressed. The WP-4 log check ties each fetch to its question group. A moved fetch is listed in `fetches_outside_group`. `compare_wp2.py` did not change. |
| FU-WP2-5 | Carried. WP-4 did not change the WP-2 runner CLI. |
| FU-WP3-F2 | Carried. |
| FU-WP3-F5 | Carried. |
| FU-WP3-DEV | Recorded only. DEV-WP3-1 to DEV-WP3-4 stay as recorded. |
| FU-L04-WP2-F7 | Carried. |
| FU-L04-WP2-F9 | Carried. `.gitignore` did not change. |
| FU-L04-WP2-F10 | Carried. |
| FU-L04-F1 | Carried. |
| FU-L04-F2 | Carried. |
| FU-L04-F5 | Carried. |
| FU-L04-F7 | Carried. |
| FU-L04-DEV2 | Carried. The golden subset did not change. |
| FU-L04-1 | Carried. |
| FU-L04-2 | Carried. No Lab 04 CI check exists. A CI change needs Russell's approval. |

## Deviations
- DEV-WP4-1: `git fetch origin` failed for missing credentials. The base was checked in the local clone. No effect on the build.
- No WP-2 or WP-3 code changed. No protected file changed.

## Scope self-check
Files touched in the repo, all under `lab-04-research-assistant/` and all new:
- `docs/engineering/lab04-wp4-preregistration.md`
- `src/search_adapter.py`, `src/wp4_loop.py`, `src/run_wp4.py`, `src/score_wp4/__init__.py`
- `tests/wp4/test_adapter_contract.py`, `tests/wp4/test_wp4.py`
- `outputs/wp4-drafts.json`, `outputs/wp4-search-fetch-log.jsonl`, `outputs/wp4-verifier.json`, `outputs/wp4-results.json`
- `docs/engineering/returns/RT-L04-WP4-return.md`
- `docs/engineering/returns/evidence-wp4/clean-run.txt`, `canfail-proof.txt`, `canfail-prove.sh`, `commit-order.txt`

Outside the worktree:
- `/workspace/gemini-wp6-inspect/lab-clone`: `git fetch origin` (failed) and `git worktree add`.
- `/workspace/swarm/wt/gemini/lab04-wp4-seat/`: harness copy, prompts, replies, scratch exports.
- `/workspace/swarm/wt/gemini/logs/lab04-wp4.budget.jsonl`: harness budget log.
- `/workspace/handoffs/L0205-W4-L04-WP4/`: Handoff Manifest and copies.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.

No file under `lab-01-document-assistant/`, `lab-02-voice-receptionist/`, `lab-03-invoice-processing/`, `lab-05-evaluation-platform/`, the root `README.md`, or `.github/` changed. No push, no PR, no merge, no PR comment.

## Follow-ups (out of scope for WP-4 Scope A)
1. Hand the Handoff Manifest to the reviewer (ClaudeBot) and to the Solutions Architecture intake.
2. Delivery Engineer pushes the branch and opens the PR.
3. Scope B waits for the dependency pick by Russell.
4. The WP-4 question loader reads `tests/question-set.json` through `score_wp3.loop_inputs`, which projects only `id` and `text`. The file content enters memory, but the ground truth is not used outside the scorer. INFERRED: acceptable. The reviewer can check this.

## Not attempted / OPEN
- Real search pick: OPEN, Russell's decision.
- Measurement bars: not set. OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- CI on a PR head: not run, because the branch is not pushed.

## Verdict
held. Pending the ClaudeBot second read and the Solutions Architecture gate.
