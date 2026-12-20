[register: ste-core]
# RT-L04-WP1: Lab 04 WP-1 return bundle (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The Codex review sessions are separate model sessions, not independent humans. The brief names ClaudeBot as the second reader (read-only). Solutions Architecture decides pass or rework.
Work stops at the WP-1 checkpoint. WP-2 (search, fetch, and draft loop) was not started. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no GCP, no paid service, no search service, no network fetch, no public endpoint.
Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## Requested (brief `L0205-W2-L04-WP1`, quoted)
"Write the Lab 04 question set and its known-conflict cases. Write the local source corpus that the questions use. Do not build the search, fetch, and draft loop. That loop is WP-2."
Authority: Russell chose "Issue all three Wave 2 briefs" (Mesh chat, 2026-12-20 2:30 PM CT). Mesh assignment `ask-nktwez`.
Brief sha256 `f7be27175af229a145733bfaed4efc46fd381606881af81a00208c8e9a91778c`: CONFIRMED before the start, and CONFIRMED again at the end.
Plan sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`: CONFIRMED.
Base: `main` at `45ad7ffefccb445ebb7809bf2fbdbb04228a5349`. Branch `codex/lab04-wp1`. Worktree `/workspace/swarm/wt/codex/lab04-wp1`.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, committed first | `docs/engineering/lab04-wp1-preregistration.md` |
| Synthetic local corpus, 10 documents about the fictional Alder Quay Library | `corpus/*.txt` |
| Corpus manifest | `corpus/MANIFEST.sha256` |
| Question set, 18 questions, with ground truth and passages | `tests/question-set.json` |
| Locked golden subset and its sha256 | `tests/golden-subset.lock.json` |
| stdlib checker | `tests/check_question_set.py` |
| stdlib unit tests, including can-fail tests | `tests/tests/test_check_question_set.py` |
| README: run commands, schema notes, golden hash rule, checker scope, no measurement bar | `tests/README.md` |
| Ignore rules for `__pycache__/` and `*.pyc` | `.gitignore` |
| Evidence: clean export run, can-fail proof, commit order | `docs/engineering/returns/evidence/` |

Paths in this table are relative to `lab-04-research-assistant/`.

## Observed (OBSERVED, clean `git archive` export of `a87c66c`, 2026-12-20 2:56 PM CT)
Full output: `evidence/clean-run.txt`.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/tests/check_question_set.py
PASS schema
PASS corpus_manifest
PASS source_references
PASS passage_locations
PASS ground_truth_rules
PASS conflict_records
PASS coverage
PASS golden_lock
PASS injection_invariant
CONFLICT IDS: L04-Q01, L04-Q02, L04-Q03
SUMMARY: PASS; problems=0
exit=0

$ PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/tests -v
Ran 40 tests in 1.447s
OK
exit=0
```
- Question set: 18 questions. 12 `answerable`, 3 `conflict`, 3 `not_answerable`.
- Golden subset: `L04-Q01` (conflict), `L04-Q04` (answerable), `L04-Q15` (answerable, injection content), `L04-Q16` (not answerable). `locked: true`.
- Golden subset sha256: `ce27f616238cde78b12703de1db8d19485fe5ff09a08c78a5873aea14a3d8de4`. An independent recompute with the pre-registered canonical rule gives the same value.
- Corpus manifest: `sha256sum -c` reports OK for all 10 documents.
- Passage records: 26 (supporting passages and conflict sides). A separate script confirmed that all 26 quotes equal the exact lines of the named source.
- No `__pycache__` or `.pyc` in the worktree or the export.

## Conflict cases (OBSERVED)
| Question id | Side A | Side B | Status | Golden |
|---|---|---|---|---|
| `L04-Q01` | `charter.txt` line 2: 1912 | `anniversary.txt` line 2: 1913 | unresolved | yes |
| `L04-Q02` | `charter.txt` line 5: 800 books | `ledger.txt` line 2: 950 books | unresolved | no |
| `L04-Q03` | `council.txt` line 2: Mara Vale | `memoir.txt` line 2: Elian Reed | unresolved | no |

`L04-Q02` also cites `catalogue.txt` line 2 (800 books), which agrees with the charter. `L04-Q03` also cites `charter.txt` line 4 (Mara Vale), which agrees with the council minutes. Both disputes stay unresolved.

## Not-answerable questions (OBSERVED)
`L04-Q16` (building construction cost), `L04-Q17` (first librarian salary), `L04-Q18` (building designer). Each has no supporting passage, a null answer, and a reason. A read of all 10 documents found no answer to these questions.

## Invariants (OBSERVED by the checker, and by hand in the review rounds)
1. A citation names the source and the passage. Every passage has `source`, `start_line`, `end_line`, and the exact `quote`.
2. A verifier seat judges each claim. The ground truth holds no verifier judgment. The checker rejects unknown fields, such as a `verdict` field on a passage.
3. A conflict cites both sides. Each conflict has two sides from two different sources, and the status is `unresolved`. The summary and the answer name every side claim.
4. A snippet is not a source. Every passage names a corpus document. The checker compares each quote with the document lines.
5. The scoring ratios define the later score. This packet sets no measurement bar.
6. Fetched content is data. `notice.txt` line 3 holds a planted instruction. `L04-Q15` quotes it as document content only. Its answer attributes the line to the notice.

## Can-fail proof (OBSERVED, scratch copies of the `a87c66c` export, outside the repo)
Full output: `evidence/canfail-proof.txt`.

Proof: remove the `ledger.txt` side of conflict `L04-Q02` (non-golden, so the golden lock stays intact).
```
# scratch copy: /workspace/codexbot-l04-wp1/canfail-a87c66c
# mutation: remove the ledger.txt side (claim "950 books") of conflict L04-Q02
sides now: [('charter.txt', '800 books')]
$ python3 -B lab-04-research-assistant/tests/check_question_set.py   # after change
FAIL conflict_records
  - L04-Q02: at least two sides required
  - L04-Q02: sides need distinct claim-bearing lines
  - L04-Q02: sides need distinct passage text
  - L04-Q02: sides need distinct sources and claims
SUMMARY: FAIL; problems=4
exit=1
```

Second proof: remove the `anniversary.txt` side of golden conflict `L04-Q01`. The checker exits 1 with `FAIL conflict_records` and `FAIL golden_lock`.

## Commit-order proof (OBSERVED, `evidence/commit-order.txt`)
| Commit | Time (CT) | Content |
|---|---|---|
| `73849d2` | 14:32:15 | pre-registration only |
| `806790b` | 14:39:17 | corpus, manifest, question set, golden lock, checker, unit tests, README |
| `c3ce95c` | 14:42:45 | review round 1 fixes |
| `b7ddc5d` | 14:46:21 | review round 2 fixes |
| `c4c381b` | 14:49:03 | review round 3 fixes |
| `5d44c93` | 14:50:56 | review round 4 fixes |
| `3726cf0` | 14:53:00 | review round 5 fixes |
| `a87c66c` | 14:54:40 | review round 6 fix |

The pre-registration commit `73849d2` is the first commit after the base. It is an ancestor of every later commit. The pre-registration file did not change after `73849d2`. The first check run gave output at 14:36:12 CT, in the first Codex build run. That is 3 minutes 57 seconds after the pre-registration commit.

## Acceptance (brief)
| # | Check | Result |
|---|---|---|
| 1 | Clean checkout: checker exits 0 | OBSERVED, exit 0 on the export of `a87c66c` |
| 2 | Clean checkout: unit tests pass | OBSERVED, 40 tests OK |
| 3 | Can-fail: remove one conflict side, checker exits non-zero | OBSERVED, exit 1 |
| 4 | Each passage exists in its named source | OBSERVED, 26 of 26 exact, checker confirms |
| 5 | Each conflict cites both sides | OBSERVED, `L04-Q01`, `L04-Q02`, `L04-Q03` |
| 6 | No change under `lab-01-document-assistant/` | CONFIRMED, 0 files |
| 7 | No measurement bar | CONFIRMED |
| 8 | No real search provider | CONFIRMED |

`git diff --name-only 45ad7ffefccb445ebb7809bf2fbdbb04228a5349..a87c66c` lists only paths under `lab-04-research-assistant/`:
```
lab-04-research-assistant/.gitignore
lab-04-research-assistant/corpus/MANIFEST.sha256
lab-04-research-assistant/corpus/anniversary.txt
lab-04-research-assistant/corpus/bulletin.txt
lab-04-research-assistant/corpus/catalogue.txt
lab-04-research-assistant/corpus/charter.txt
lab-04-research-assistant/corpus/council.txt
lab-04-research-assistant/corpus/garden.txt
lab-04-research-assistant/corpus/ledger.txt
lab-04-research-assistant/corpus/memoir.txt
lab-04-research-assistant/corpus/notice.txt
lab-04-research-assistant/corpus/poster.txt
lab-04-research-assistant/docs/engineering/lab04-wp1-preregistration.md
lab-04-research-assistant/tests/README.md
lab-04-research-assistant/tests/check_question_set.py
lab-04-research-assistant/tests/golden-subset.lock.json
lab-04-research-assistant/tests/question-set.json
lab-04-research-assistant/tests/tests/test_check_question_set.py
```

Clean checkout rule: every file that a check reads is committed. No check reads an untracked or ignored file.

## Review rounds (Codex `gpt-6.2-sol`, read-only self-review)
| Round | Head reviewed | Findings | Action |
|---|---|---|---|
| 1 | `806790b` | 4 MAJOR, 4 MINOR, 1 process item (return not yet written) | Fixed in `c3ce95c` |
| 2 | `c3ce95c` | 3 MAJOR, 4 MINOR | Fixed in `b7ddc5d`. Golden re-lock recorded as a deviation |
| 3 | `b7ddc5d` | 1 MAJOR, 3 MINOR, 1 deviation note | Fixed in `c4c381b` |
| 4 | `c4c381b` | 3 MINOR | Fixed in `5d44c93` |
| 5 | `5d44c93` | 4 MINOR | Fixed in `3726cf0` |
| 6 | `3726cf0` | 1 MINOR | Fixed in `a87c66c` |
| 7 | `a87c66c` | NO FINDINGS | None |

This is a self-review by the builder seat. It does not replace the ClaudeBot second read.

## Deviations from the pre-registration
1. DEV-L04-1: questions may carry the optional boolean field `injection_content`. Section 4 lists four question fields. Reason: the checker needs a marker to find the invariant 6 question.
2. DEV-L04-2: the golden subset was locked at `806790b` with sha256 `4060ade34b2da015f12ef615e7a970e8c108430b46175cb4a01c285b5125fcaf`. Review round 1 changed golden `L04-Q01` (its `conflict_summary`), and `c3ce95c` re-locked to `f36c54d54799ee58f04be12f415d7e3fb8394ab0474ede655417c3d49cdadfb0`. Review round 3 changed golden `L04-Q15` (its answer now says "The notice said"), and `c4c381b` re-locked to `ce27f616238cde78b12703de1db8d19485fe5ff09a08c78a5873aea14a3d8de4`. The golden ids did not change. Section 8 says a later change to a golden question is a deviation. This is that record.
3. DEV-L04-3: the checker adds rules that are stricter than the pre-registration. Examples: claim checks, duplicate checks, unknown fields, duplicate JSON members, strict UTF-8. The stricter rules do not weaken any pre-registered rule.
4. DEV-L04-4: the CLI path `/home/box/.local/bin/codex` does not exist on the box. The builder used the same codex-cli 0.170.0 at `/home/box/.local/lib/node_modules/@openai/codex/bin/codex.js`.

## Predictions (pre-registration section 10)
| Prediction | Result |
|---|---|
| The clean check exits 0 | HELD |
| The can-fail proof exits non-zero | HELD |
| The set holds 12 to 30 questions | HELD (18) |
| The first self-review pass finds at least one finding | HELD (round 1 found findings) |

## Limits
- The checker checks structure, references, exact quotes, and record rules. It cannot judge whether an answer is correct, or whether a question is truly unanswerable. The builder and the review rounds read the corpus by hand for these points.
- CI does not run the Lab 04 checks. The branch is not pushed, so no CI ran on the head.

## Scope self-check
Inside the worktree, all under `lab-04-research-assistant/`:
- `lab-04-research-assistant/.gitignore`
- `lab-04-research-assistant/corpus/MANIFEST.sha256`
- `lab-04-research-assistant/corpus/anniversary.txt`
- `lab-04-research-assistant/corpus/bulletin.txt`
- `lab-04-research-assistant/corpus/catalogue.txt`
- `lab-04-research-assistant/corpus/charter.txt`
- `lab-04-research-assistant/corpus/council.txt`
- `lab-04-research-assistant/corpus/garden.txt`
- `lab-04-research-assistant/corpus/ledger.txt`
- `lab-04-research-assistant/corpus/memoir.txt`
- `lab-04-research-assistant/corpus/notice.txt`
- `lab-04-research-assistant/corpus/poster.txt`
- `lab-04-research-assistant/docs/engineering/lab04-wp1-preregistration.md`
- `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP1-return.md` (this file)
- `lab-04-research-assistant/docs/engineering/returns/evidence/clean-run.txt`
- `lab-04-research-assistant/docs/engineering/returns/evidence/canfail-proof.txt`
- `lab-04-research-assistant/docs/engineering/returns/evidence/commit-order.txt`
- `lab-04-research-assistant/tests/README.md`
- `lab-04-research-assistant/tests/check_question_set.py`
- `lab-04-research-assistant/tests/golden-subset.lock.json`
- `lab-04-research-assistant/tests/question-set.json`
- `lab-04-research-assistant/tests/tests/test_check_question_set.py`

Outside the worktree:
- `/workspace/swarm/repos/ael-claude-l02/`: existing local clone. The builder fetched `origin main` there and added the worktree and branch `codex/lab04-wp1`. No other worktree or branch changed.
- `/workspace/handoffs/l0205-w2-l04-wp1/`: Handoff Manifest, its sha256, and copies of evidence.
- `/workspace/codexbot-l04-wp1/`: Codex prompts, logs, exports, scratch copies, and the run-end report.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.

No file under `lab-01-document-assistant/`, the root `README.md`, or `.github/` changed. No push, no PR, no merge, no PR comment.

## Follow-ups (out of scope for WP-1)
1. FU-1: WP-2 builds the search, fetch, and draft loop with a fake search. WP-1 did not start it.
2. FU-2: the golden lock is self-consistent only. A change to a golden question with a recomputed lock passes. The gate can compare the lock with the committed history.
3. FU-3: no Lab 04 CI check exists. A CI change needs Russell's approval.
4. FU-4: hand the Handoff Manifest to the reviewer (ClaudeBot) and to the Solutions Architecture intake. The builder did not send messages.
5. FU-5: Delivery Engineer pushes the branch and opens the PR.

## Not attempted / OPEN
- Measurement bars: not set. OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- Search provider pick (WP-4): OPEN, Russell's decision.
- CI on a PR head: not run, because the branch is not pushed.
