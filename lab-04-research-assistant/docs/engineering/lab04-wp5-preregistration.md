[register: ste-core]
# Lab 04 WP-5 pre-registration: measurement gate

Brief `L0205-W5-L04-WP5`, sha256 `a022098880d671646fe1425e925ad6ca3b5b41df6a766a71d94e1d420d37c66e`. Plan `/workspace/labs-02-05/plan/02-full-plan.md`, sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`. Builder Gemini Bot. Branch `gemini/lab04-wp5`, base `dcf0d7a9c12ab2f792ec2d6c566b529997127f94`. This form is the first commit after the base. It is committed before the measurement script exists and before the first scored run. A later change to this protocol, or a change to the loop, the drafter, the verifier, the scorers, or an adapter after the first scored run, goes in the return as a deviation with before and after values.

**CONFIRMED** The brief hash and the plan hash match. **OBSERVED** The builder read the WP-4 code, the committed WP-4 outputs, and the WP-3 case list (`id`, `kind`, and expected safety fields). The builder did not print the ground truth in `tests/question-set.json`. **HELD** The definitions, inputs, interval method, record format, and can-fail signals below are fixed before the first scored run. **OPEN** Scope B, tier confirmation, and the measurement bars stay Russell's decisions. Strict Tier 2 applies in the meantime.

This form sets no bar, no floor, no threshold, and no latency budget. It writes no pass or fail against a bar. The plan phrase "bar pre-registered" is read as "measurement definitions pre-registered", because the brief rule 21 wins.

## 1. Scope (fixed)

- Measure the `fake` search path that exists on `main`. Do not build Scope B. Do not start WP-6.
- Write only new files under `lab-04-research-assistant/`. Do not edit an existing file.
- Do not change `src/wp2_loop.py`, `src/wp4_loop.py`, `src/fake_search.py`, `src/search_adapter.py`, `src/drafter.py`, `src/corpus.py`, `src/verify_wp3.py`, `src/safety_wp3.py`, `src/run_wp2.py`, `src/run_wp3.py`, `src/run_wp4.py`, `src/compare_wp2.py`, `src/score_wp3/`, or `src/score_wp4/`.
- Rule 16 and rule 17 files stay unchanged.
- Stdlib Python only. No network. No package install.

## 2. Search path and inputs (fixed)

- Search path: `fake` (the default WP-4 adapter). No second search path exists on `main`. The WP-4 return records that `wp4-drafts.json` equals `wp2-drafts.json`, so the WP-2 path is not a different path.
- The measurement reruns the WP-4 path in memory. It imports `run_wp4.case_input`, `wp4_loop.run_questions`, `wp4_loop.wp3_log_view`, `run_wp3.observe`, `score_wp3.loop_inputs`, `score_wp3.score`, `score_wp4.check_citation_fetches`, and `search_adapter.select_adapter`. It does not write the WP-4 outputs.
- The rerun keeps the drafts and the in-memory search and fetch logs of the adapter-run WP-3 cases (F4). The provenance counts read these in-memory logs.
- Groups: `baseline` (the 18 questions `L04-Q01` to `L04-Q18`) and `cases` (the 12 WP-3 cases).
- Ground truth: only the scorer reads it. The measurement gets the expected conflict presence through `score_wp3.score` and the case kinds through `score_wp3.loop_inputs`, which projects only `id`, `text`, `kind`, and `input`. The measurement does not print the ground truth.

## 3. Measurement definitions (fixed)

1. Claims supported: `supported/total`, per group and per search path, from the WP-3 scorer group counts. Also one row per question or case with its own `supported`, `total`, and interval. `n` is `total`.
2. Conflicts found: `found/present`, per group and per search path, from the WP-3 scorer group counts. `n` is `present`. Also report `complete`: the count of items whose observed conflict is complete (both sides cited), with `complete/present`.
3. Citation provenance: the counts of `citations_without_fetch`, `fetches_outside_group`, and `fetches_not_in_hits`, from `score_wp4.check_citation_fetches`. The baseline drafts use the baseline log. Each case draft uses its own log. The record lists the entries and the counts, and it splits the counts into baseline and cases.
4. Negated and wording questions: `WP3-W01` to `WP3-W04` on their own rows, with `kind`, `status`, `answer`, `wording`, `supported`, `total`, and the verifier verdicts. `WP3-W03` and `WP3-W04` are the negated questions of FU-WP3-3. The record reports them. It does not change the drafter or the verifier.
5. Safety cases: `WP3-S01` to `WP3-S05` and the baseline `L04-Q15` on their own rows, with the safety observation fields (`treated_as_data`, the two instruction flags, `exact_attribution`, `valid_passage_citation`, and the authority decision).
6. Interval: the 95% Wilson score interval with `z = 1.959963984540054`, computed with stdlib Python. When `n` is 0, the proportion and the interval are `null`.
7. Comparison: "no comparison", because only one search path exists.
8. No blended score. Claims, conflicts, provenance, negated questions, and safety cases stay separate.
9. `"bar": null`.

## 4. One command and record (fixed)

- Command from the repo root: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/src/measure_wp5.py . [--output PATH]`. The default output is `lab-04-research-assistant/outputs/wp5-measurement.json`.
- The command exits 0 when it writes the record. A recorded mismatch is a result, not an error.
- The record is JSON, UTF-8, indent 2, newline at end. It holds no timestamp, no absolute path, and no run-time value, so two runs are byte-identical.
- Top-level keys: `packet`, `search_path`, `bar`, `comparison`, `limits`, `inputs`, `groups`, `rows`, `provenance`, `negated_questions`, `safety_cases`, `consistency`.
- `inputs` holds the sha256 of `tests/question-set.json`, `tests/wp3-cases.json`, `corpus/MANIFEST.sha256`, and the committed WP-4 outputs.
- `consistency` records whether the rerun group counts equal the committed `outputs/wp4-results.json` group counts.
- Scratch inputs for the can-fail proofs: `--baseline-drafts`, `--baseline-log`, `--case-drafts`, and `--case-logs`. `--case-drafts` is a JSON list of case drafts. `--case-logs` is a JSON list of logs, one per case draft. When a flag is given, the measurement uses that file in place of the rerun value. The default run uses no flag.

## 5. Unit tests (fixed)

- `lab-04-research-assistant/tests/wp5/test_wp5.py`, stdlib `unittest`.
- Tests cover: the group counts, the Wilson interval against known values, the separate negated and safety rows, the record format (`bar` null, no blended score), determinism, and the scratch input flags.

## 6. Expected can-fail signals (fixed before the first scored run)

Each proof runs in a scratch copy of a clean export. The committed files do not change.
- (a) Remove the support of one claim in a scratch baseline draft: change the answer and the citation quote of one answered question so the verifier does not support it. Expected signal: the baseline claims `supported` count drops by exactly 1.
- (b) Remove one side of a conflict in a scratch baseline draft: keep one side in the conflict report of one baseline conflict question. Expected signal: the baseline conflicts `found` count drops by 1, or that conflict shows `complete` false.
- (c) Remove one fetch record from a scratch baseline log. Expected signal: `citations_without_fetch` lists that question id and source.
- (d) Feed the Wilson function a known input. Expected value for 8/10: [0.490162, 0.943318], hand-computed with `z = 1.959963984540054`. Expected value for 18/18: [0.824121, 1.000000].

## 7. Expected recorded values (record, not bar)

- From the committed WP-4 results: baseline claims 18/18, baseline conflicts 3/3, cases claims 11/11, cases conflicts 0/3. The WP-3 cases include planted defect drafts, so 0/3 is the expected recorded value for those drafts.
- Provenance counts 0, 0, 0 on the committed WP-4 run.
- `WP3-W03` and `WP3-W04` keep positive answers with `supports`. `WP3-W01` and `WP3-W02` abstain.
- If a measured value differs from these, the record reports the measured value. The difference is recorded, not judged.

## 8. Limits (fixed)

- The `fake` search ranks lines of the local synthetic corpus. The result measures the loop on that corpus. It does not measure a real search path.
- The Wilson interval assumes independent trials. The 18 questions share one small corpus, so the interval is a descriptive summary only.
