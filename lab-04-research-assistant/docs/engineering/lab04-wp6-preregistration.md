[register: ste-core]
# Lab 04 WP-6 pre-registration: hardening plan for pick-two

Brief `L0205-W6-L04-WP6`, sha256 `5c6cc81cf89dd4a09ab5421b6f3e77c499ce668e790d0105eee9b4e9ec3f9028`. Amendment 1 `/workspace/labs-02-05/briefs/L0205-W6-L04-WP6-amendment-1.md`, sha256 `05d9d44c7e91f205e2bed2826cf5f784f28d53daafb3c1f4dad3f3395ac768d4`. Plan sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`. Builder Gemini Bot. Branch `gemini/lab04-wp6`, base `c9e108bc20bfd83a5a5761248265b3b7c836916f`. This plan is the first commit after the base. It is committed before any code change.

**CONFIRMED** The brief hash, the amendment hash, and the plan hash match. The seat stopped once before this commit, because L04-1 conflicted with the WP-5 tests. Amendment 1 resolves that conflict. **OBSERVED** The builder read the WP-3 and WP-4 code, the WP-3 case texts and kinds, and the baseline question texts. The builder did not print the ground truth in `tests/question-set.json`. **HELD** The picks, the planned behavior, the before values, and the can-fail signals below are fixed before the code changes. **OPEN** Scope B, the tier, and the measurement bars stay Russell's decisions.

This plan sets no bar, no floor, and no threshold. It writes no pass or fail against a bar.

## 1. Picks

- L04-1 (FU-WP3-3): the negated questions `WP3-W03` and `WP3-W04` get positive answers marked `supports`. The fix makes the system handle a negated question.
- L04-2 (DEV-WP5-2): `measure_wp5.py` builds the baseline question file name from parts. The fix writes the name as one literal string and adds an explicit scan exemption for `measure_wp5.py`.

## 2. Planned L04-1 behavior

1. The drafter detects a negated question from the question text with a general polarity rule. A question is negated when it holds one of these forms as a whole word: `not`, `never`, `n't`, `neither`, `nor`, or `without`. The notice query keeps its current behavior.
2. For a negated question, the drafter abstains. The draft has status `abstained`, answer `null`, no citation, and no conflict.
3. The verifier does not mark a positive answer to a negated question as `supports`. When the logged query is negated and the claim holds no negation word, the verifier gives `does_not_address` with a reason that names the question negation. This guards a draft that the drafter did not make.
4. Neither change branches on `WP3-W03`, `WP3-W04`, or another case id.
5. A question that is not negated keeps its answer and its verdicts. The 18 baseline question texts hold no negation word. `WP3-W01` and `WP3-W02` are paraphrases with no negation word, and they already abstain. The notice cases hold no negation word in the question text.
6. `tests/wp3-cases.json` stays unchanged. Its expected values for the two negated cases record the old behavior. A WP-3 or WP-4 mismatch on the two cases is a recorded deviation.

## 3. Planned L04-2 behavior

1. `src/measure_wp5.py` writes the baseline question file name as one literal string.
2. The WP-2 scan `test_loop_sources_do_not_name_scoring_inputs` exempts `measure_wp5.py` by exact file name, beside `compare_wp2.py`. The exemption names no folder, no pattern, and no other file. The scan keeps each word that it checks today.
3. No other line of `tests/wp2/test_wp2.py` changes.

## 4. WP-5 test assertions that L04-1 makes wrong (amendment 1)

Amendment 1 allows a narrow edit of `tests/wp5/test_wp5.py`. Only these assertions change, each to the new correct behavior:

| Test | Assertion | Before |
|---|---|---|
| `test_record_format_groups_rows_and_determinism` | cases claims `supported` | 11 |
| `test_record_format_groups_rows_and_determinism` | cases claims `total` | 11 |
| `test_record_format_groups_rows_and_determinism` | cases claims `n` | 11 |
| `test_record_format_groups_rows_and_determinism` | `WP3-W03`, `WP3-W04` `status` | `answered` |
| `test_record_format_groups_rows_and_determinism` | `WP3-W03`, `WP3-W04` `wording` | `positive_answer_to_negated_query` |
| `test_record_format_groups_rows_and_determinism` | `WP3-W03`, `WP3-W04` `verdicts` length | 1 |
| `test_record_format_groups_rows_and_determinism` | `WP3-W03`, `WP3-W04` `verdicts[0]["verdict"]` | `supports` |
| `test_case_drafts_and_case_logs_flags` | cases claims `supported` | 9 |
| `test_case_drafts_and_case_logs_flags` | cases claims `total` | 11 |

No test is deleted, skipped, or loosened. No other assertion changes.

## 5. Before values on the base (OBSERVED, clean export of `c9e108bc`)

- Count of negated cases with a positive answer marked `supports`: 2.
- `WP3-W03`: status `answered`, answer "oak", wording `positive_answer_to_negated_query`, verdicts [`supports`].
- `WP3-W04`: status `answered`, answer "linen tape", wording `positive_answer_to_negated_query`, verdicts [`supports`].
- Committed WP-5 record `outputs/wp5-measurement.json`, sha256 `ed5418b89af78cd1661581a56fd5f065338fff8d5b659cf3b016d4cf1a5d4586`. Baseline claims 18/18. Cases claims 11/11. Cases mismatch ids: none.
- WP-3 and WP-4 runs exit 0. Their `mismatch_ids` are empty.
- WP-2 scan: passes. With a literal scoring-input name planted in `src/corpus.py`, the scan fails. With a name built from parts planted in `src/corpus.py`, the scan passes.
- Tests: WP-1 40, WP-2 67, WP-3 10, WP-4 16, WP-5 14, all OK. The WP-1 checker prints `SUMMARY: PASS; problems=0`.

## 6. Expected after values and can-fail signals

- L04-1: the count of negated cases with a positive answer marked `supports` is 0. Both cases are `abstained` with no verdict.
- L04-1: cases claims in the new WP-6 measurement file are expected to be 9/9. The committed WP-5 record stays 11/11.
- L04-1 can-fail (a): in a scratch copy, restore the base `drafter.py` and `verify_wp3.py`. `WP3-W03` and `WP3-W04` get positive answers marked `supports` again.
- L04-2: `measure_wp5.py` holds the literal name. The WP-2 scan passes. The `inputs` digest of a WP-5 rerun equals the committed digest.
- L04-2 can-fail (b): in a scratch copy, remove the `measure_wp5.py` exemption. The WP-2 scan test fails on `measure_wp5.py`.
- L04-2 can-fail (c): in a scratch copy, plant a literal scoring-input name in another top-level `src/` file. The WP-2 scan test fails. Plant a name built from parts in another top-level `src/` file. The result must equal the base result.
- A new WP-6 test fails when `WP3-W03` or `WP3-W04` gets a positive answer with `supports` again. New WP-6 tests also check the L04-2 exemption limits.

## 7. Outputs

- The WP-5 command runs on the head with `--output` set to the new file `outputs/wp6-measurement.json`. The committed WP-5 record is not rewritten.
- The return is `docs/engineering/returns/RT-L04-WP6-return.md`.
