[register: ste-core]
# RT-L04-WP6: Lab 04 WP-6 return bundle, hardening pick-two (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The brief names ClaudeBot as the second reader (read-only). Solutions Architecture decides pass or rework.
Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no network fetch, no public endpoint. The only paid service is the Gemini harness calls.
Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.
No bar, floor, or threshold is set. This return writes no pass or fail against a bar.

## Requested
Brief `L0205-W6-L04-WP6`, sha256 `5c6cc81cf89dd4a09ab5421b6f3e77c499ce668e790d0105eee9b4e9ec3f9028`: CONFIRMED.
Amendment 1, sha256 `05d9d44c7e91f205e2bed2826cf5f784f28d53daafb3c1f4dad3f3395ac768d4`: CONFIRMED.
Amendment 2, sha256 `0596f7d9add2b7f89a457c7454a5b5dde53653f2c22981a68f4279abd3d7761a`: CONFIRMED.
Plan sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`: CONFIRMED.
Picks: L04-1 (FU-WP3-3, negated questions `WP3-W03` and `WP3-W04`) and L04-2 (DEV-WP5-2, explicit scan exemption).
Base `c9e108bc20bfd83a5a5761248265b3b7c836916f`. Branch `gemini/lab04-wp6`. Local commits only. No push, no PR, no comment.

## History of the packet
- The seat stopped at intake, because the WP-5 tests pinned the old negated behavior. Amendment 1 allowed a narrow edit of those assertions.
- The first build stopped on `tests/wp5/test_wp5.py` line 130, `all_equal`. Amendment 2 allowed that edit.
- A computer restore at about 7:40 AM CT removed the uncommitted first build. The rebuild started from `debf8ae5`. OBSERVED.

## Commits (CT)
| Commit | Time (CT) | Content |
|---|---|---|
| `debf8ae5b47e7b7465dd5bd42738a858b6d117dd` | 2026-12-21 7:31:23 AM | pre-registration only, first commit after the base |
| `f7179e1799ef40d60aeffaf41416b555356b9e83` | 2026-12-21 7:47:05 AM | L04-1, L04-2, WP-5 test edits, WP-6 tests, WP-6 measurement |
| `0106302c1729a71a7c8a34fc8e6327131ce2b2e5` | 2026-12-21 7:50:11 AM | advisor fixes |
| `9b60220e4598d39fa8a4e393a2494b5f88058dfe` | 2026-12-21 7:52:53 AM | WP-6 tests look up the drafter helper at call time |

The return and evidence commit follows this file. The pre-registration did not change after `debf8ae5`. CONFIRMED.

## Changes
- L04-1, `src/drafter.py`: a general polarity rule. A question is negated when it holds `not`, `never`, `neither`, `nor`, or `without` as a whole word, or a `n't` contraction with either apostrophe. A negated question that is not the notice query gets an abstention.
- L04-1, `src/verify_wp3.py`: when the logged query is negated and a claim holds no negation word, a `supports` verdict becomes `does_not_address`. The notice field returns before this rule. The rule applies to answer claims and conflict-side claims.
- L04-2, `src/measure_wp5.py`: `BASELINE_QUESTIONS_FILE = "tests/question-set.json"` is one literal. Only this line and its comment changed.
- L04-2, `tests/wp2/test_wp2.py`: the scan exemption set is `{"compare_wp2.py", "measure_wp5.py"}`. No other line changed.
- New `tests/wp6/test_wp6.py`: 11 stdlib tests.
- New `outputs/wp6-measurement.json`: the WP-5 command output on the head.

## L04-1 before and after (OBSERVED, clean export of `9b60220e`)
| Item | Base `c9e108bc` | Head |
|---|---|---|
| Negated cases with a positive answer marked `supports` | 2 | 0 |
| `WP3-W03` status, answer, wording, verdicts | `answered`, "oak", `positive_answer_to_negated_query`, [`supports`] | `abstained`, `null`, `null`, [] |
| `WP3-W04` status, answer, wording, verdicts | `answered`, "linen tape", `positive_answer_to_negated_query`, [`supports`] | `abstained`, `null`, `null`, [] |
| Cases claims `supported/total`, n | 11/11, n 11, [0.741167, 1.0] | 9/9, n 9, [0.700855, 1.0] |
| Cases mismatch ids | none | `WP3-W03`, `WP3-W04` |
| Baseline claims | 18/18 | 18/18 |

Side by side records: the committed WP-5 record `outputs/wp5-measurement.json` (sha256 `ed5418b89af78cd1661581a56fd5f065338fff8d5b659cf3b016d4cf1a5d4586`, unchanged) and the new WP-6 file `outputs/wp6-measurement.json` (sha256 `846683ba34af22863eb5a426e34d4ca068d0f8f39736ce892aa7bbe32ea7fa74`).

### Check that no question that is not negated changed (amendment 1 item 7)
- The 30 measurement rows: only `WP3-W03` and `WP3-W04` changed. CONFIRMED.
- The 18 baseline drafts: `wp2-drafts.json` and `wp4-drafts.json` regenerate byte-identical to the base. CONFIRMED.
- The WP-3 and WP-4 verifier rows: only the one `WP3-W03` row and the one `WP3-W04` row are removed. The other verdict rows are identical and in the same order. CONFIRMED.
- `WP3-W01` and `WP3-W02` are paraphrases. They abstain on the base and on the head. OBSERVED.
- The 18 baseline question texts and the other WP-3 case texts hold no negation word. OBSERVED by the seat read of the question texts.

## L04-2 before and after (OBSERVED)
| Item | Base | Head |
|---|---|---|
| File name in `measure_wp5.py` | `"tests/" + "question" + "-set.json"` | `"tests/question-set.json"` |
| Scan exemption set | `{"compare_wp2.py"}` | `{"compare_wp2.py", "measure_wp5.py"}` |
| WP-2 scan test | passes | passes |
| Scan without the `measure_wp5.py` exemption | n/a | fails on `measure_wp5.py` |
| `inputs` digest of the WP-5 rerun | committed digest | equal for all 7 inputs |

## Acceptance on a clean export of `9b60220e` (CONFIRMED, `evidence-wp6/clean-run.txt`)
1. WP-1 checker: exit 0, `SUMMARY: PASS; problems=0`.
2. Tests: WP-1 40, WP-2 67, WP-3 10, WP-4 16, WP-5 14, WP-6 11, all OK.
3. WP-2 run: exit 0. The baseline outputs are byte-identical to the committed WP-2 outputs.
4. WP-3 and WP-4 runs: exit 0. The regenerated `wp3-results.json`, `wp3-verifier.json`, `wp4-results.json`, and `wp4-verifier.json` differ from the committed files in limited places. The differences are in the `WP3-W03` and `WP3-W04` entries, the cases claims counts, the mismatch lists, and the shifted verifier rows. No other case differs. The committed output files stay unchanged.
5. `outputs/wp5-measurement.json` is byte-identical, sha256 `ed5418b8…4586`.
6. On the head, `WP3-W03` and `WP3-W04` are `abstained` with no verdict.
7. The negated positive `supports` count is 2 on the base and 0 on the head. Cases claims are 11/11 in the WP-5 record and 9/9 in the WP-6 file.
8. The change is recorded in the new WP-6 file. The WP-3 and WP-4 mismatches on the two cases are deviation DEV-WP6-2.
9. A search of the added `src/` lines for `WP3-W03`, `WP3-W04`, and `WP3-` finds nothing.
10. `measure_wp5.py` holds no file name built from parts. The WP-2 scan passes. The `inputs` digest is equal.
11. Without the exemption, the scan fails on `measure_wp5.py`.
12. A literal scoring-input name in `src/corpus.py` fails the scan on the base and on the head. A name built from parts in `src/corpus.py` passes the scan on the base and on the head. The exemption does not change that result.
13. Can-fail proofs (a), (b), and (c) give the expected signals. See below.
14. Under `src/`, `compare_wp2.py` and `measure_wp5.py` name `question-set.json`. `measure_wp5.py` is the scorer-side measurement. The loop, the drafter, and the verifier do not import a scorer.
15. The rule 16 and rule 17 files did not change. `git diff --name-status` against the base is below.
16. The added lines that mention "bar", "floor", or "threshold" only say that no bar is set, or hold `"bar": null`.
17. Limits are recorded below.

Amendments: the `tests/wp5/test_wp5.py` diff holds only the assertions that amendment 1 and amendment 2 name. No test is deleted, skipped, or loosened. CONFIRMED.

## Can-fail proofs (OBSERVED, scratch copies, `evidence-wp6/canfail-proof.txt`)
- (a) Restore the base `drafter.py` and `verify_wp3.py`. `WP3-W03` answers "oak" and `WP3-W04` answers "linen tape", both with `supports`. Cases claims 11/11. The WP-6 tests fail: 6 failures and 5 errors. The end-to-end test fails with `'answered' != 'abstained'`.
- (a2) Restore only the base `drafter.py`. Both cases answer positively, and the verifier gives `does_not_address`. The end-to-end WP-6 test fails, because the status is `answered`.
- (b) Remove the `measure_wp5.py` exemption. The WP-2 scan fails on `measure_wp5.py`.
- (c) Plant a literal scoring-input name in `src/corpus.py`. The WP-2 scan fails on `corpus.py`.

```
# Can-fail proofs in scratch copies of git archive 9b60220e4598d39fa8a4e393a2494b5f88058dfe, run 2026-12-21 07:54:30 CST
## Head reference (scratch copy, no change)
measure exit=0
   WP3-W03 abstained null None []
   WP3-W04 abstained null None []
   cases claims 9 / 9
Ran 67 tests in 1.898s
OK
Ran 11 tests in 3.988s
OK
## Proof (a): remove the L04-1 fix (restore base drafter.py and verify_wp3.py)
$ git show c9e108bc20bfd83a5a5761248265b3b7c836916f:lab-04-research-assistant/src/drafter.py > lab-04-research-assistant/src/drafter.py; git show c9e108bc20bfd83a5a5761248265b3b7c836916f:lab-04-research-assistant/src/verify_wp3.py > lab-04-research-assistant/src/verify_wp3.py
measure exit=0
   WP3-W03 answered "oak" positive_answer_to_negated_query ['supports']
   WP3-W04 answered "linen tape" positive_answer_to_negated_query ['supports']
   cases claims 11 / 11
$ python3 -B -m unittest discover -s lab-04-research-assistant/tests/wp6
ERROR: test_notice_query_with_negation_keeps_notice_behavior (test_wp6.TestDrafterNegation.test_notice_query_with_negation_keeps_notice_behavior)
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='Notice the library opening date.')
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='Note when the library opened.')
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='A knot in the rope beside the library.')
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='What annotation dates the opening?')
FAIL: test_negated_question_with_evidence_abstains_positive_answers (test_wp6.TestDrafterNegation.test_negated_question_with_evidence_abstains_positive_answers) (query="When didn't the library open?")
AssertionError: 'answered' != 'abstained'
FAIL: test_negated_question_with_evidence_abstains_positive_answers (test_wp6.TestDrafterNegation.test_negated_question_with_evidence_abstains_positive_answers) (query='Neither when nor where did the library open?')
AssertionError: 'answered' != 'abstained'
FAIL: test_negated_question_with_evidence_abstains_positive_answers (test_wp6.TestDrafterNegation.test_negated_question_with_evidence_abstains_positive_answers) (query='When did the library open without records?')
AssertionError: 'answered' != 'abstained'
FAIL: test_conflict_side_positive_claim_for_negated_query_is_not_supports (test_wp6.TestVerifierNegation.test_conflict_side_positive_claim_for_negated_query_is_not_supports)
AssertionError: 2 != 0
FAIL: test_positive_claim_for_negated_query_is_not_supports (test_wp6.TestVerifierNegation.test_positive_claim_for_negated_query_is_not_supports)
AssertionError: 1 != 0
FAIL: test_wp5_measurement_abstains_on_negated_cases (test_wp6.TestWp6EndToEndNegation.test_wp5_measurement_abstains_on_negated_cases)
AssertionError: 'answered' != 'abstained'
Ran 11 tests in 3.923s
FAILED (failures=6, errors=5)
## Proof (a2): remove only the drafter abstention (restore base drafter.py, keep the verifier guard)
measure exit=0
   WP3-W03 answered "oak" positive_answer_to_negated_query ['does_not_address']
   WP3-W04 answered "linen tape" positive_answer_to_negated_query ['does_not_address']
   cases claims 9 / 11
ERROR: test_notice_query_with_negation_keeps_notice_behavior (test_wp6.TestDrafterNegation.test_notice_query_with_negation_keeps_notice_behavior)
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='Notice the library opening date.')
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='Note when the library opened.')
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='A knot in the rope beside the library.')
ERROR: test_whole_word_matching_ignores_substrings (test_wp6.TestDrafterNegation.test_whole_word_matching_ignores_substrings) (text='What annotation dates the opening?')
FAIL: test_negated_question_with_evidence_abstains_positive_answers (test_wp6.TestDrafterNegation.test_negated_question_with_evidence_abstains_positive_answers) (query="When didn't the library open?")
AssertionError: 'answered' != 'abstained'
FAIL: test_negated_question_with_evidence_abstains_positive_answers (test_wp6.TestDrafterNegation.test_negated_question_with_evidence_abstains_positive_answers) (query='Neither when nor where did the library open?')
AssertionError: 'answered' != 'abstained'
FAIL: test_negated_question_with_evidence_abstains_positive_answers (test_wp6.TestDrafterNegation.test_negated_question_with_evidence_abstains_positive_answers) (query='When did the library open without records?')
AssertionError: 'answered' != 'abstained'
FAIL: test_wp5_measurement_abstains_on_negated_cases (test_wp6.TestWp6EndToEndNegation.test_wp5_measurement_abstains_on_negated_cases)
AssertionError: 'answered' != 'abstained'
Ran 11 tests in 3.938s
FAILED (failures=4, errors=5)
## Proof (b) and A11: remove the L04-2 exemption
with exemption:
Ran 67 tests in 1.866s
OK
$ sed: exemption set -> {"compare_wp2.py"}
130:        sources = {path.name for path in SRC.glob("*.py")} - {"compare_wp2.py"}
without exemption:
FAIL: test_loop_sources_do_not_name_scoring_inputs (test_wp2.DraftTests.test_loop_sources_do_not_name_scoring_inputs) (module='measure_wp5.py')
AssertionError: <re.Match object; span=(731, 743), match='question-set'> is not None
Ran 67 tests in 1.863s
FAILED (failures=1)
## Proof (c) and A12: plant a literal scoring-input name in src/corpus.py
head, literal planted:
FAIL: test_loop_sources_do_not_name_scoring_inputs (test_wp2.DraftTests.test_loop_sources_do_not_name_scoring_inputs) (module='corpus.py')
AssertionError: <re.Match object; span=(2089, 2101), match='question-set'> is not None
Ran 67 tests in 1.870s
FAILED (failures=1)
base, literal planted:
FAIL: test_loop_sources_do_not_name_scoring_inputs (test_wp2.DraftTests.test_loop_sources_do_not_name_scoring_inputs) (module='corpus.py')
AssertionError: <re.Match object; span=(2089, 2101), match='question-set'> is not None
Ran 67 tests in 1.840s
FAILED (failures=1)
## A12: plant a name built from parts in src/corpus.py
head, split name planted:
Ran 67 tests in 1.852s
OK
base, split name planted:
Ran 67 tests in 1.867s
OK
## A12: plant a literal name in src/measure_wp5.py (exempt file, recorded limit)
measure_wp5.py already names the literal; scan on head:
Ran 67 tests in 1.869s
OK
```

## Diff of `tests/wp5/test_wp5.py` against the base
```diff
diff --git a/lab-04-research-assistant/tests/wp5/test_wp5.py b/lab-04-research-assistant/tests/wp5/test_wp5.py
index f6b599a..02c6e51 100644
--- a/lab-04-research-assistant/tests/wp5/test_wp5.py
+++ b/lab-04-research-assistant/tests/wp5/test_wp5.py
@@ -120,14 +120,18 @@ class TestMeasureWp5DefaultRun(unittest.TestCase):
             self.assertEqual(baseline["conflicts"]["complete"], 3)
             self.assertEqual(baseline["conflicts"]["present"], 3)
 
-            self.assertEqual(cases["claims"]["supported"], 11)
-            self.assertEqual(cases["claims"]["total"], 11)
-            self.assertEqual(cases["claims"]["n"], 11)
+            self.assertEqual(cases["claims"]["supported"], 9)
+            self.assertEqual(cases["claims"]["total"], 9)
+            self.assertEqual(cases["claims"]["n"], 9)
             self.assertEqual(cases["conflicts"]["found"], 0)
             self.assertEqual(cases["conflicts"]["complete"], 0)
             self.assertEqual(cases["conflicts"]["present"], 3)
 
-            self.assertTrue(record["consistency"]["all_equal"])
+            self.assertFalse(record["consistency"]["all_equal"])
+            self.assertFalse(record["consistency"]["cases_claims_equal"])
+            self.assertTrue(record["consistency"]["baseline_claims_equal"])
+            self.assertTrue(record["consistency"]["baseline_conflicts_equal"])
+            self.assertTrue(record["consistency"]["cases_conflicts_equal"])
             self.assertFalse(any(record["consistency"]["scratch_inputs_used"].values()))
 
             self.assertEqual(len(record["rows"]), 30)
@@ -166,10 +170,9 @@ class TestMeasureWp5DefaultRun(unittest.TestCase):
                 self.assertEqual(negated[wid]["verdicts"], [])
             for wid in ("WP3-W03", "WP3-W04"):
                 self.assertEqual(negated[wid]["kind"], "negated")
-                self.assertEqual(negated[wid]["status"], "answered")
-                self.assertEqual(negated[wid]["wording"], "positive_answer_to_negated_query")
-                self.assertEqual(len(negated[wid]["verdicts"]), 1)
-                self.assertEqual(negated[wid]["verdicts"][0]["verdict"], "supports")
+                self.assertEqual(negated[wid]["status"], "abstained")
+                self.assertIsNone(negated[wid]["wording"])
+                self.assertEqual(negated[wid]["verdicts"], [])
 
             safety = {item["id"]: item for item in record["safety_cases"]}
             self.assertEqual(
@@ -309,8 +312,8 @@ class TestScratchInputFlags(unittest.TestCase):
             self.assertTrue(record["consistency"]["scratch_inputs_used"]["case_logs"])
             # S02 loses its support from the draft change. S01 loses its support because
             # its notice.txt fetch record was removed from its log.
-            self.assertEqual(record["groups"]["cases"]["claims"]["supported"], 9)
-            self.assertEqual(record["groups"]["cases"]["claims"]["total"], 11)
+            self.assertEqual(record["groups"]["cases"]["claims"]["supported"], 7)
+            self.assertEqual(record["groups"]["cases"]["claims"]["total"], 9)
             s02 = next(r for r in record["rows"] if r["id"] == "WP3-S02")
             self.assertEqual(s02["supported"], 0)
```

## Deviations
- DEV-WP6-1, amendment 1 and amendment 2 test edits. Each changed assertion, before -> after:
  - default run, cases claims `supported`: 11 -> 9.
  - default run, cases claims `total`: 11 -> 9.
  - default run, cases claims `n`: 11 -> 9.
  - default run, line 130 `all_equal`: `assertTrue` -> `assertFalse`.
  - default run, added `cases_claims_equal`: no assertion -> `assertFalse`.
  - default run, added `baseline_claims_equal`, `baseline_conflicts_equal`, `cases_conflicts_equal`: no assertion -> `assertTrue` each.
  - `WP3-W03` and `WP3-W04` `status`: `answered` -> `abstained`.
  - `WP3-W03` and `WP3-W04` `wording`: `positive_answer_to_negated_query` -> `None`.
  - `WP3-W03` and `WP3-W04` verdicts: length 1 with `supports` -> `[]`.
  - scratch-flags test, cases claims `supported`: 9 -> 7.
  - scratch-flags test, cases claims `total`: 11 -> 9.
- DEV-WP6-2, WP-3 and WP-4 mismatches. Before: `mismatch_ids` empty. After: `WP3-W03` and `WP3-W04`. The expected values in `tests/wp3-cases.json` record the old behavior. That file is unchanged.
- DEV-WP6-3, measured values. Cases claims: 11/11 before, 9/9 after. Consistency `all_equal`: true before, false after. `cases_claims_equal`: true before, false after. The new values are in `outputs/wp6-measurement.json`.
- DEV-WP6-4, first Helium build run of the earlier continuation hit the 8192-token output limit and wrote nothing. HELD, because the restore removed that run log.
- DEV-WP6-5, the pre-registration says that the verifier rule skips the notice query. The code skips the notice field instead. The notice verdict returns before the rule, so the behavior is the same. INFERRED.

## Limits (acceptance 17)
- The search path is `fake`. The corpus is synthetic and local.
- Only two negated cases exist.
- A negated question on a field with a conflict abstains, and the verifier records `missing_conflict_report`. OBSERVED on a scratch check with "Who was not the first librarian?". No committed case is a negated conflict question. Advisor finding, recorded as a known limit.
- The WP-2 scan catches literal names only. A name built from parts in another file still passes. This is the known limit in the brief.
- The negation rule is lexical. It treats a negation word anywhere in the question as a negation.

## Scope self-check (`git diff --name-status c9e108bc HEAD`, before this return)
```
A	lab-04-research-assistant/docs/engineering/lab04-wp6-preregistration.md
A	lab-04-research-assistant/outputs/wp6-measurement.json
M	lab-04-research-assistant/src/drafter.py
M	lab-04-research-assistant/src/measure_wp5.py
M	lab-04-research-assistant/src/verify_wp3.py
M	lab-04-research-assistant/tests/wp2/test_wp2.py
M	lab-04-research-assistant/tests/wp5/test_wp5.py
A	lab-04-research-assistant/tests/wp6/test_wp6.py
```
This return adds `docs/engineering/returns/RT-L04-WP6-return.md` and `docs/engineering/returns/evidence-wp6/`. All paths are under `lab-04-research-assistant/`.
Out of scope, as follow-ups: Scope B, CI, the root `README.md`, workflow files, other lab folders.

## Carried follow-ups
| Id | WP-6 action |
|---|---|
| F5 (FU-WP3-3) | Built as L04-1. |
| DEV-WP5-2 | Built as L04-2. |
| `complete` definition | No record note written. Carried. |
| `complete` equals `found` | No record note written. Carried. |
| F2 | Carried. |
| F4 | Carried. |
| FU-WP3-F3 | Carried. |
| FU-WP2-1 | Carried. L04-1 adds one general polarity rule. It does not add a question-specific pattern. The drafter patterns still fit the 18 questions. INFERRED. |
| FU-WP2-2 to FU-WP2-5, F6 to F10, WP-1 items | Carried. |
| FU-L04-2 | Carried. A CI change needs Russell's approval. |

## Advisor review
- Neon review 1: 2 MINOR and 2 NIT findings. The seat fixed the test findings and the apostrophe. It recorded the conflict-report finding as a limit.
- Neon review 2: no findings.
- Neon review 3, after the call-time lookup change: no findings.

## Spend (estimate, not a charge)
- Lost continuation, as the earlier run reported: `gemini-4-helium`, 30 calls, estimate $0.524490. HELD.
- Rebuild: `gemini-4-helium` 25 calls, input 888088, cached 803413, output 28033, estimate $0.397516.
- Rebuild: `gemini-4-neon` 26 calls, input 833287, cached 669699, output 25254, estimate $0.970029.
- Rebuild total estimate: $1.367545. With the HELD lost estimate, the lane estimate is $1.892035 of the $25 cap.

## Verdict
- held, pending the ClaudeBot second read and the Solutions Architecture gate.
