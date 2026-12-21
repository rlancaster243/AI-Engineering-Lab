[register: ste-core]
# RT-L04-FU: Lab 04 follow-up return bundle, minor follow-ups after WP-6

Self-check only. The builder is not the reviewer. ClaudeBot is the second reader. Solutions Architecture decides pass or rework.
The seat built the record notes, the lexical negation rule, L04-3, L04-4, and L04-5. Amendment 1 carries the item "Negated conflict question". L04-8 stays carried. The seat did not build Scope B.
Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested
Brief `/workspace/labs-02-05/briefs/L0205-W7-L04-FU.md`, sha256 `2f5977615425599b23b44381a94369e87de47ffe8ec6a307a9d5da814ccf155f`. It matched before the start and again before the build (CONFIRMED).
Amendment 1 `/workspace/labs-02-05/briefs/L0205-W7-L04-FU-amendment-1.md`, sha256 `b5c130fc2f6f7c585c0b66ae0aceab162def17debc2078ab4ab1de833fb2d857`. It matched (CONFIRMED).
All input hashes in the brief matched (CONFIRMED). They are: plan `44adec29`, inventory `71fa744b`, WP-6 second read `c572670f`, PA WP-6 gate `2916506a`, and DE WP-6 verdict `53eab422`.
The others are: WP-6 brief `5c6cc81c`, RT-L04-WP6 `74e6f4a6`, RT-L04-WP5 `c544e19f`, wp5-measurement `ed5418b8`, and wp6-measurement `846683ba`.
Base: `main` at `8acdc9937c8488b28061f2bc06aacf20b1936ec9`. Branch: `gemini/lab04-fu`. Worktree: `/workspace/swarm/wt/gemini/lab04-fu`.
The branch is local. The seat did not push it. No PR is open for it.

## History
- At intake, the seat found that the item "Negated conflict question" conflicts with the WP-6 test `test_conflict_side_positive_claim_for_negated_query_is_not_supports`. The seat stopped and reported the block. OBSERVED.
- Amendment 1 carries that item out of this packet. The other items proceed.

## Commits on gemini/lab04-fu (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| `bf311c5821c8d0d08075fbac4f073081f1f6ab1b` | 10:59:37 AM | Lab 04 FU: follow-up plan for record notes, lexical negation rule, L04-3, L04-4, and L04-5 |
| `a871114e1a897659f22060db089e7e4bc3a8009a` | 11:02:29 AM | Lab 04 FU: lexical negation rule, record notes, L04-3 error contract tests, L04-4 case logs, L04-5 opposing check |
| `7ba8fe4089798ecacb87cd6f609ce2e679ad9f13` | 11:09:30 AM | Lab 04 FU: advisor round 1 fixes for the L04-3 error contract, the case log tests, and the negation tests |

The plan commit is the first commit after the base. It adds only the plan (CONFIRMED by git show).

## Scope self-check: files touched
`git diff --name-status 8acdc993 7ba8fe40`:
```
A	lab-04-research-assistant/docs/engineering/lab04-fu-plan-2026-12-21.md
A	lab-04-research-assistant/docs/engineering/lab04-fu-record-notes-2026-12-21.md
A	lab-04-research-assistant/outputs/wp4-case-logs.jsonl
M	lab-04-research-assistant/src/drafter.py
M	lab-04-research-assistant/src/run_wp4.py
M	lab-04-research-assistant/src/verify_wp3.py
A	lab-04-research-assistant/tests/fu/check_fu_opposing.py
A	lab-04-research-assistant/tests/fu/test_fu_negation.py
A	lab-04-research-assistant/tests/fu/test_fu_opposing.py
A	lab-04-research-assistant/tests/wp4/test_fu_adapter_contract_errors.py
A	lab-04-research-assistant/tests/wp4/test_fu_case_logs.py
```
This return adds `docs/engineering/returns/RT-L04-FU-return.md` and its evidence folder `docs/engineering/returns/evidence-fu/`.
The changed earlier files are `src/drafter.py` and `src/verify_wp3.py` (lexical negation rule only) and `src/run_wp4.py` (case log write only). No earlier test, earlier record, or earlier committed output changed (CONFIRMED). No path outside `lab-04-research-assistant/` changed (CONFIRMED).

## Record notes
The new dated file `docs/engineering/lab04-fu-record-notes-2026-12-21.md` holds three notes:
- Scratch-flags order: the seat edited `TestScratchInputFlags` in `f7179e17` and reported the open point later. The gate read the edit as inside amendment 1 item 1. The edit needs no revert. Sources: WP-6 second read finding 1, PA WP-6 gate finding 1, DE WP-6 verdict finding 1.
- L04-6: the `complete` definition changed after the build scored run. The pre-fix code counts `complete` over all items. The head counts only expected-present items. The WP-5 return does not call the fix a deviation. Sources: PA WP-5 gate line 32, DE WP-5 verdict line 28.
- L04-7: `found` and `complete` count the same set. Sources: PA WP-5 gate line 33, DE WP-5 verdict line 29.

## Before and after, code items
No bar is set. The values come from clean exports of the base and the head `7ba8fe40`.

### Lexical negation rule (OBSERVED)
The drafts come from the WP-4 loop with the `fake` adapter.
| Probe | Base: negated flag, draft | Head: negated flag, draft |
|---|---|---|
| "Which tape cannot have been used?" | false, `abstained` (no field rule matches "Which tape") | true, `abstained` |
| "What material was the 1914 reading table other than oak?" | false, `answered` "oak", verifier `supports` | true, `abstained` |
| "Who was no longer the first librarian?" | false, `conflict` | true, `abstained`, verifier `missing_conflict_report` |
| "When did the library open, never mind the date?" | true, `abstained` | false, `conflict`, the same as "When did the library open?" |
| "Was the repair tape used without permission?" | true, `abstained` | false, `abstained` (no field rule matches "Was the repair tape") |
| "What tape was used at the repair afternoon without permission?" (field-matching form) | true, `abstained` | false, `answered` "linen tape", verifier `supports` |

- `WP3-W03` and `WP3-W04` stay `abstained` with no verdict row, on the base and on the head (CONFIRMED).
- The notice query keeps its behavior. The new test checks that the baseline notice question is answered (OBSERVED).
- The change in `src/drafter.py` and `src/verify_wp3.py` adds `cannot`, `no`, and `other than` to the negation pattern. It removes `never mind` and `without permission` before the search. No other line changed.

### L04-3 F2 adapter contract error tests (OBSERVED)
- Before: `AdapterContractMixin` has 4 tests. None checks error behavior.
- After: the new mixin `AdapterErrorContractMixin` in `tests/wp4/test_fu_adapter_contract_errors.py` checks the success path, the exception path, 7 malformed-hit forms, and the loop `search_error` record. It runs for `fake`. A later adapter reuses it by subclassing and by defining `make_adapter`.
- The error tests call the real adapter first, through a wrapper. Then the wrapper raises, or it corrupts the real hits.

### L04-4 F4 case logs (OBSERVED)
- Before: `run_wp4.py` writes no case log file.
- After: `run_wp4.py` writes `outputs/wp4-case-logs.jsonl`, sha256 `6439d9eae4c67d7407ff4895fa33dc8c5fcca734777825f1757c5ad5a176a04a`. It honors `--output-dir`.
- The file holds 12 lines, one for each case. The 9 adapter-run cases each hold 1 search and their fetches. W01 to W04 hold 6 fetches each. S01 holds 2. S02 to S05 hold 1 each.
- The 3 mutation cases C01 to C03 hold their baseline log rows. They are in the file too.
- The earlier WP-4 outputs stay byte-identical to the base rerun (CONFIRMED).

### L04-5 FU-WP3-F3 opposing conflict passages (OBSERVED)
| Count | Base result | Head |
|---|---|---|
| Opposing conflict passages in the baseline | 8 | 8 |
| Opposing passages that get `contradicts` | 8 | 8 |
The base has no check. The seat ran the new check `tests/fu/check_fu_opposing.py` on the base rerun outputs to get the base counts.
An opposing row is a baseline conflict row whose cited passage is in the conflict inventory under a different value from the claim.

## Acceptance on clean exports
Command: `bash acceptance_fu.sh <commit> ...`, with `git archive <commit> | tar -x`. Evidence: `evidence-fu/acceptance-base.txt` and `evidence-fu/acceptance-head.txt`.
1. WP-1 checker: exit 0, `SUMMARY: PASS; problems=0`. CONFIRMED.
2. Tests on the fresh export, before the runs: WP-1 40, WP-2 67, WP-3 10, WP-4 16, WP-5 14, WP-6 11, all OK. The new files: `tests/wp4` 26 (16 earlier + 10 new), `tests/fu` 13, all OK. CONFIRMED.
3. WP-2 run exits 0. `wp2-drafts.json`, `wp2-search-fetch-log.jsonl`, and `wp4-drafts.json` are byte-identical to the base. CONFIRMED.
4. WP-3 and WP-4 runs exit 0. `wp3-results.json`, `wp3-verifier.json`, `wp4-results.json`, and `wp4-verifier.json` equal the base rerun. The only new output is `wp4-case-logs.jsonl`. CONFIRMED.
   The committed WP-3 and WP-4 results differ from a rerun, on the base and on the head. This is the recorded WP-6 deviation DEV-WP6-2. It is not new.
5. `wp5-measurement.json` `ed5418b8...4586` and `wp6-measurement.json` `846683ba...fa74` are unchanged. CONFIRMED.
6. `WP3-W03` and `WP3-W04` stay `abstained`. CONFIRMED.
7. The record-note file holds the three notes. CONFIRMED.
8. Acceptance 8 does not apply (amendment 1). See the carried state below.
9. The lexical probes give the results in the table above. OBSERVED.
10. L04-3 tests pass for `fake`. The plants fail them. See the can-fail proofs.
11. The case log file exists after the WP-4 run, and it regenerates byte-identical to the committed file. CONFIRMED.
12. The L04-5 check reports 8 opposing passages, and 8 get `contradicts`. The plant fails the new test. CONFIRMED.
14. Rules 16 and 17 files, earlier tests, scorers, and paths outside lab-04 are unchanged. CONFIRMED by `git diff`.
15. No added line sets a bar, a floor, or a threshold. The only matches are the plan sentences "sets no bar, floor, or threshold" and "not bars". CONFIRMED.

## Can-fail proofs (scratch copies of the head export)
Evidence: `evidence-fu/canfail-head.txt`. Script: `evidence-fu/canfail_fu.sh`.
- (a) Restore the base `drafter.py` and `verify_wp3.py`: `tests/fu` FAILED (failures=13). Restore only the base `drafter.py`: failures=10. Restore only the base `verify_wp3.py`: failures=5.
- (b) L04-3: plant `FakeAdapter.search` that raises: `tests/wp4` FAILED (failures=27, errors=2). Plant `FakeAdapter.search` that returns a malformed hit: FAILED (failures=29). Plant `safe_search` that does not catch exceptions: FAILED (failures=1, errors=4). Plant `safe_search` that accepts malformed hits: FAILED (failures=24).
- (c) Remove the case log write, and remove the committed file first: `run_wp4` exits 0, and `wp4-case-logs.jsonl` is MISSING.
- (d) Change the opposing row L04-Q01 "1913" `charter.txt` line 2 to `supports`: the check reports 8 opposing and 7 `contradicts`. `tests/fu` FAILED (failures=1).
- Control: the unplanted head gives `tests/fu` 13 OK and `tests/wp4` 26 OK.

## Carried follow-up: Negated conflict question
Amendment 1 carries this item. The seat did not build it. The seat did not change `src/drafter.py` or `src/verify_wp3.py` for it.

Carried state, probe "Who was not the first librarian?" on `charter.txt`, `council.txt`, and `memoir.txt` (OBSERVED on the base and on the head, same result):
- The drafter abstains. The verifier records `missing_conflict_report`, and `complete` is false.
- A conflict draft from outside gets `does_not_address` for each positive side. The defects are `missing_conflict_value` and `side_citation_does_not_support_value`. `complete` is false.

Conflict with the earlier test:
- `lab-04-research-assistant/tests/wp6/test_wp6.py` line 200, `test_conflict_side_positive_claim_for_negated_query_is_not_supports`.
- Line 251: `self.assertEqual(summary["supported"], 0)`. Lines 253 to 255 require the reason "question is negated and the claim is positive". Line 256: `self.assertIn("side_citation_does_not_support_value", summary["conflicts"]["defects"])`.
- The test uses an outside conflict draft on the conflict field `opening_year`, with the negated query "When did the library open? Do not guess." (line 226).

Seat prototype results (scratch copies, not committed):
| Prototype | Change | Probe result | WP-6 tests |
|---|---|---|---|
| `proto2` | The drafter reports the conflict for a negated question on a conflict field. The verifier skips `missing_conflict_report` for a negated abstained draft. | The drafter draft is `conflict`, with defects `missing_conflict_value` and `side_citation_does_not_support_value`, `complete` false. The outside draft has `complete` false. | 11 OK |
| `proto3` | `proto2`, plus the verifier turns off the negation downgrade on a field with two or more values. | The outside draft keeps `complete` true. | FAILED at line 251, `2 != 0` |
| `proto4` | `proto3`, plus the lexical negation change. | The outside draft keeps `complete` true. | FAILED at line 251, `2 != 0` |

## Other carried follow-ups
| Id | This packet |
|---|---|
| Negated conflict question | Carried by amendment 1. See above. |
| L04-8 FU-WP2-1 | Carried. Not built. |
| DE WP-6 NIT, WP-5 tests fail at line 130 after the WP-3 and WP-4 runs | Carried. Acceptance 2 runs the tests before the runs. |
| WP-6 NITs | Carried. |
| FU-WP2-2 to FU-WP2-5, F6 to F10, WP-1 items | Carried. |
| FU-L04-2, CI does not run the Lab 04 checks | Carried. |

## Deviations
- FU-DEV-1: the source probe "Was the repair tape used without permission?" matches no drafter field rule. It abstains on the base and on the head. The flag changes from true to false. The field-matching form "What tape was used at the repair afternoon without permission?" shows the release: `abstained` before, `answered` "linen tape" after.
- FU-DEV-2: the "no" probe "Who was no longer the first librarian?" is on a conflict field. On the head it abstains, and the verifier records `missing_conflict_report`. This is the carried negated conflict behavior. It is not a new defect.
- FU-DEV-3: the advisor read `tests/question-set.json` in advisor pass 1 and pass 2 (OBSERVED in the captured replies). The build prompts did not ask for it. The packet does not use the ground truth. The effect stays OPEN.

## Advisor review (gemini-4-neon)
- Pass 1 on `a871114e`: 1 HIGH, 1 MEDIUM, 2 LOW, 1 NIT. The HIGH said that the L04-3 error tests replaced the adapter and did not call it. Helium fixed all five findings in `7ba8fe40`.
- Pass 2 on `7ba8fe40`: NO NEW FINDINGS.
- The harness has no effort setting, so Neon ran at its default effort.

## Limits (acceptance 16)
- The search path is `fake`. The corpus is synthetic and local.
- The negation rule is still lexical. It can miss a negation that is split across clauses. It treats phrases such as "no doubt" or "not only" as negation. INFERRED, not measured.
- "Which tape cannot have been used?" abstains on the base and on the head, because no field rule matches it. Only the flag shows the change.
- The L04-5 check reads the committed `wp4-results.json` and `wp4-verifier.json`. After a WP-3 or WP-4 rerun in place, the verifier rows for `WP3-W03` and `WP3-W04` change, but the baseline conflict rows do not. INFERRED.
