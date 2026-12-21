[register: ste-core]
# Lab 05 WP-2: rule scorers and regression diff over frozen Lab 01 outputs

Stdlib Python only. No network, no paid service, no LLM judge. The grader reads `frozen/lab-01/` only, through `MANIFEST.sha256`, and re-checks each file's sha256 when it reads it. It never opens `lab-01-document-assistant/`. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Tier: OPEN, strict Tier 2 applies.

## 1. Restore step (FU-L05-1, FU-L05-7)

A clean checkout lacks 7 untracked frozen files. Run this from `lab-05-evaluation-platform/` before any check or run. For each missing file, `<source path>` is the second column of its `MANIFEST.sha256` line:

```sh
cd lab-05-evaluation-platform
git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>
PYTHONDONTWRITEBYTECODE=1 python3 -B frozen/check_frozen.py    # must exit 0
```

A `git archive` export has no `.git`. Restore in the repository, then copy the 7 files into the export at the same frozen paths.

## 2. The one command

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp2.py --out DIR
```

It runs from any working directory. It runs `frozen/check_frozen.py` and refuses (exit 1, writes nothing) unless that exits 0. Then it scores, writes records, validates them, and prints per-dimension counts. It prints no blended score. Without `--out` it writes to a new temp directory. Options: `--frozen-root DIR` (default `frozen/lab-01`), `--subject-rank REL` (a manifest-listed `wp8/output/rank.*.jsonl` to score as the run subject; default `wp8/output/rank.opt1.jsonl`). Exit 0 ok, 1 refused or failed, 2 usage. It also refuses (exit 1, writes nothing) when the `MANIFEST.sha256` of the frozen root differs from the sha256 pinned in the code (`PINNED_MANIFEST_SHA256`), so another tree with its own matching manifest does not pass.

Files in `DIR` (no timestamp, absolute path, or random value; two runs give identical bytes):

| File | Content |
|---|---|
| `run-lab05-wp2-lab01-frozen-best-arm.json` | run record (`l05-run/1`), dimensions `retrieval_hit`, `grounding`, `citation_valid` |
| `run-lab01-wp8-retrieval-best-arm.json` | baseline `lab01-wp8-retrieval-best-arm` (`retrieval_hit`, from `rank.opt1.jsonl`) |
| `run-lab01-wp6-generator-grounding.json` | baseline `lab01-wp6-generator-grounding` (`grounding` and `citation_valid`, from `mapping-generate.json` and `mapping-descriptive.json`) |
| `diff-<run_id>-vs-<baseline_id>.json` (two) | `l05-diff/1`, one against each baseline |

The suite subject is the frozen best-arm output, so every shared pair is `unchanged`. Each diff covers the union of the dimensions of both records: the run's dimensions the baseline lacks give `added` rows, the baseline's dimensions the run lacks give `removed` rows. This is a regression baseline for later packets. It is not a quality claim, and it sets no bar.  Each record is canonical JSON (sorted keys, 2-space indent, UTF-8, trailing newline).

## 3. Validator CLI

```sh
python3 -B lab-05-evaluation-platform/src/validate.py FILE [FILE ...] [--run RUN.json] [--baseline BASELINE.json]
```

Exit 0 all valid, 1 any invalid (including a malformed record, and a diff whose run or baseline record cannot be found), 2 usage or an unreadable named file. For a diff it finds `run-<run_id>.json` and `run-<baseline_id>.json` next to the diff unless `--run` and `--baseline` are given. It rejects: a blended score (undeclared key, or a structural key named like a combined score; a `detail` key the dimension does not declare, a `detail` value not of its declared type, or a key inside a `detail` map named like a combined score); undeclared keys in `per_dimension_counts` or undeclared values; counts that do not match the rows; a diff without `per_question` rows; a diff missing a row for any (question, dimension) pair of the two records; a wrong `change`; a baseline whose sha256 differs from `baseline_sha256`; a file whose object keys are not in sorted order.

`diff.py RUN BASELINE --out DIR` writes a diff by hand.

## 4. Tests

```sh
cd lab-05-evaluation-platform && PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s src/tests
```

They need the restore step (they read the real frozen files). They cover the scorers, record writer, diff, validator (blended score, no per-question rows, missing pair, baseline sha256 mismatch), and the command (refuses when `check_frozen.py` fails, determinism, other working directory).

## 5. Dimension decisions

| Dimension | Decision | Label | Reason and rule |
|---|---|---|---|
| `retrieval_hit` | BUILT | OBSERVED | `hit` when the recorded `gold_rank` is not null in `rank.opt1.jsonl`, else `miss`. Gold ids are outside the frozen set, so the scorer trusts the recorded field. |
| `grounding` (FU-L05-4) | BUILT as a script check | OBSERVED data; INFERRED that it is enough | The frozen `mapping-*.json` rows hold per-claim `script_pass` and `script_status` for 82 questions (Q01-Q20, INJ-1, INJ-2, H01-H30, F01-F30). `pass` when every claim has `script_pass` true, else `fail`; `detail.unsupported_claims` counts the failures. Known difference: a claim can have `script_pass` true but action `CUT` (reader-unsupported), so a `pass` row can record `claims_supported` below `claims_total` (Q05: 1 of 2, Q05-c2 `READER_UNSUPPORTED`). `detail.recorded_claims_supported` and `detail.claims_cut_by_action` expose it; the script-only rule is not changed. An exact refusal has no claim: vacuous `pass` (`detail.vacuous` true). A citation-only answer has no checkable claim and the recorded checker cut it whole: `fail`. It scores the raw claims before cutting, not the post-cut answer. It is a script citation check; `mapping-descriptive.json` states "semantic grounding not judged". Layer B reader labels cover 19 claims only and are not used. The baseline is not backed by the WP-5 generator outputs or `wp6-record.md` (outside the frozen set, FU-L05-3, OPEN). |
| `citation_valid` | BUILT | OBSERVED data; INFERRED meaning | The rows record `valid_citations`, `invalid_citations` (with a reason: `chunk_not_retrieved`, `section_mismatch`, `unclosed`) and `has_invalid_citation` per claim. `pass` when no claim has an invalid citation. "Exists in the evidence set" means the question's retrieved chunk set, as the frozen check defines it (INFERRED). An uncited claim has no id to check (counted in `detail.uncited_claims`; `grounding` fails it). A question with no claim is a vacuous `pass`: for a citation-only answer (F01, F02) it means "no invalid citation recorded", not "checked" (INFERRED); `detail.unchecked_citations` counts the ids cited in `units[].citations` that no claim check covered. Its baseline lives in the `lab01-wp6-generator-grounding` record (same evidence, one baseline id). |
| `abstain_correct` | OPEN | OPEN | It needs an `answerable` flag per question. No frozen file holds one as data. The only mention is prose in `RT-1-wp1-return.md` (Q17-Q20 unanswerable), and it says nothing for H and F. The test-set and gold files are outside the frozen set (contract 7.3). A later packet must freeze them. |

Subset tag: `retrieval_hit` copies the evidence `subset` (`Q`, `H`, `F`). `grounding` and `citation_valid` rows carry no subset, so the tag is the id prefix letters (`Q`, `H`, `F`, `INJ`), a recorded mapping. No `golden` tag is invented.

## 6. Deviations from the contract example (LABEL: HELD; see `docs/engineering/grader-contract-amendment-2026-12-20-wp2.md`)

1. `test_set` has `golden_sha256: null` and `regression_only: true`. The test-set and gold files are outside the frozen set and no golden subset is locked, so there is no hash to write. `test_set.sha256` pins the sorted (question id, subset) pairs seen in the evidence, not question text or gold.
2. `subject` adds `evidence_sha256` (sha256 of each evidence path read). Both extra fields are optional in the validator.
3. Result `label` is OBSERVED for every row.

## 7. Files

`scorer_retrieval_hit.py`, `scorer_grounding.py`, `scorer_citation_valid.py` (each self-contained; its sha256 goes in `scorer_set`), `dimensions.py` (declared values and direction), `evidence.py` (manifest-checked reads), `records.py`, `baseline.py`, `diff.py`, `validate.py`, `run_lab05_wp2.py`, `tests/`.

## 8. WP-3: can-fail suite (planted regressions must go red)

Pre-registration: `docs/engineering/wp3-preregistration.md`. The suite plants one change per case in a scratch copy and records whether the WP-2 grader goes red. It sets no bar and writes no blended score. It never writes to `frozen/lab-01/` and does not change a scorer, the diff, or the validator (a case that does not go red is a recorded grader gap).

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp3.py --out DIR
```

It runs from any working directory, after the restore step (section 1). It runs the manifest pin and `frozen/check_frozen.py` first and refuses (exit 1, writes nothing) unless both pass. It writes `DIR/wp3-canfail-record.json` (`l05-canfail/1`, deterministic) and prints one line per case: id, expected signal, observed signal, detected, label, outcome. Exit 0 when the suite ran and wrote the record, even if a case is a grader gap; exit 1 only for a refusal (check_frozen or the manifest pin fails) or an error that stops the suite; exit 2 for a usage error (unknown or malformed option). If the environment variable `L05_WP3_NESTED` is set, the command exits 1 instead of starting the suite once check_frozen has passed (a guard used by CF-FROZEN against a nested suite). The record has `required_cases_all_detected`, a top-level `not_matched_case_ids` list (case ids, in case order, of every row whose outcome is not `detected`) and a top-level `gap_case_ids` list (only the rows with outcome `grader_gap` or `rejected_other_reason`); the printed output has a line `GRADER GAP <case id>` for each `gap_case_ids` entry and `NOT MATCHED <case id> (<outcome>)` for the other not-matched rows. The probes CF-FU3, CF-FU4, CF-FU6 are recorded; every row is labelled `OBSERVED`; the `outcome` field is `detected`; `grader_gap` (a planted regression that does not go red, rule 19: an unmatched CF-EV-RH, CF-EV-GR, CF-EV-CV, CF-REC-BLEND, CF-REC-NOPQ, CF-REC-MISSPAIR, CF-REC-BASE, CF-FU3, CF-FU4 or CF-FU6); `control_red` (an unmatched CF-CTRL: a false alarm); `guard_failed` (an unmatched CF-FROZEN: the refusal guard did not refuse); `rejected_other_reason` (a probe record the validator rejected, but not for the reason the follow-up is about); or `error` (a row whose validator call raised an exception; the exception is kept in the observed signal). `detected` is false for every outcome except `detected`. `detected` means that the case matched its expected signal; for CF-CTRL, `detected` means that the control stayed green: no regressed row, no row other than `unchanged` for a pair in the diff's own baseline, one row per pair in the union of the baseline pairs in each diff, no changed scratch file, no validator error. An evidence case also requires that its target pair is the only row that is not `unchanged` across both diffs (a run pair that is only in the other baseline is `added` by design and is not counted). The observed signal records the rows that are not unchanged and the row counts. Options: `--out`, `--frozen-root`. A copy of the record is committed at `docs/engineering/returns/evidence/wp3-canfail-record.json`.

Methods: evidence cases copy the needed frozen files (hash-checked) to scratch, plant the change there, score the scratch bytes through the scorer modules, and diff against baselines built from the unchanged frozen evidence (the WP-2 command pins the evidence hashes, so it is not used for these). Record cases run the WP-2 command into scratch, plant the change in a copy, and run the validator; a required record case counts only when the validator rejects it for the expected reason. CF-FROZEN copies the whole lab folder to scratch, puts a copy of the suite's frozen root (the `--frozen-root` in use) at `frozen/lab-01` in the copy, changes one byte of `checker/output/wp6/mapping-generate.json` (one of the 7 restored files) and runs the copy's WP-3 command. It counts only on a non-zero exit, no record written, the message `REFUSING TO RUN: check_frozen.py exit`, and check output naming `MISMATCH checker/output/wp6/mapping-generate.json`. CF-REC-BASE changes one result value (the first retrieval_hit value) in the baseline record and writes it with the canonical record writer. The probes CF-FU3 and CF-FU6 count as detected only for a blended-score reason and a test_set reason. A validator exception is not counted as a rejection; the row gets outcome `error` and the exception is shown in the observed signal.

Suite self can-fail proof (disables one detection in a scratch copy of the lab, so the suite must report the planted misses as not matched (not detected)):

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/selfproof_lab05_wp3.py
```

WP-3 tests are in `src/tests/test_canfail.py` (run with the command in section 4). Files: `canfail_suite.py`, `run_lab05_wp3.py`, `selfproof_lab05_wp3.py`.

## 9. WP-4: judge calibration slice

Pre-registration: `docs/engineering/wp4-preregistration.md`. Amendment: `docs/engineering/grader-contract-amendment-2026-12-20-wp4.md` (names `semantic_grounding` as a judged dimension). Label register: `docs/engineering/wp4-label-register.json` (path, sha256, writer, writer kind per label file). It marks both Layer B label files as `agent` and records that no `human` label file exists. No model call, no network, no paid service. It sets no bar and writes no blended score.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp4.py --out DIR
```

It runs the manifest pin and `frozen/check_frozen.py` first and refuses (exit 1, writes nothing) unless both pass. The harness (`src/calibration.py`) reads the 19 Layer B items and joins, per item, the judge label, the agent reference label, and a human label if the register lists a human file. The judge is the recorded file `claudebot-reviewer-labels.txt`. The agent reference is `examiner-labels.txt`. It writes `DIR/wp4-calibration-record.json` (`l05-calibration/1`, deterministic, one row per item). Per label source it reports `agree/n`. `human_agreement` is `OPEN` with `human_n` 0 while no human label file exists. `agent_agreement` is an agent-agreement proxy, not a human agreement. `judge_self_agreement` (the judge file against its own file) is marked `independent: false`. A copy of the record is committed at `docs/engineering/returns/evidence/wp4-calibration-record.json`. No judged row is written. `calibration.check_judged_rows` holds the checks for a future judged row (rule 19: not in the validator). The register check rejects a file marked `human` unless its writer is on `human_reviewers` in the register (an allowlist, empty now), and rejects agent-looking or placeholder writers. A human label file is not frozen evidence: the harness reads it from `docs/engineering/human-labels/` (outside `frozen/lab-01/`, not in the manifest), checks its sha256 against the register, and requires the `Reviewer:` line to equal the registered writer. The format is defined in `docs/engineering/wp4-human-label-format.md`. `check_judged_rows` follows the brief: a judged row names its `detail.label_source`; with `detail.human_n` 0 it is accepted only if `detail.human_agreement` is exactly `OPEN` and `detail.agreement_kind` says the rate is an agent-agreement proxy, not a human agreement; with `human_n` of at least 1 the source must be `human` and `human_agreement` must be `a/n` matching the rate. The tension with contract 3.3 and 4.1 is a HELD point (amendment item 8). Amendments for the pre-registration: `docs/engineering/wp4-preregistration-amendment-2026-12-20.md`, `-b.md`, and `wp4-preregistration-amendment-2026-12-20-c.md`.

Human review packet for Russell: `docs/engineering/wp4-human-review-packet.md`, generated from the frozen packet by `src/human_packet.py` (19 items, no agent label, empty label fields).

Can-fail proofs (a) to (d), in scratch copies: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/canfail_lab05_wp4.py`. Tests: `src/tests/test_calibration.py` (run with the command in section 4). Files: `calibration.py`, `run_lab05_wp4.py`, `human_packet.py`, `canfail_lab05_wp4.py`.

## 10. WP-5: measurement

Pre-registration: `docs/engineering/wp5-preregistration.md`. No model call, no network, no paid service. It sets no bar, floor, or threshold, and writes no blended score, no judged row, and no human label.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp5.py --out DIR
```

It runs the manifest pin and `frozen/check_frozen.py` first and refuses (exit 1, writes nothing) unless both pass. Then it reruns the WP-3 suite (`canfail_suite.run`) through `src/measurement.py` and writes `DIR/wp5-measurement-record.json` (`l05-measurement/1`, deterministic). It prints one line per case (id, group, detected, caught, novelty, outcome) and the summary counts. Exit 0 when the record was written.

The seed set is the 12 WP-3 cases (1 control, 8 required, 3 probes). No new seed was added, so the new-seed comparison does not apply. The measurement is not blind: the builder knew the committed WP-3 record. A seeded case is caught when the WP-3 suite marks it `detected`. The probes CF-FU3, CF-FU4, and CF-FU6 stay grader gaps and count as not caught. The record holds `caught/n` for the required group and for the probe group, each with a 95% Wilson score interval; the control result with its false-alarm count (the regressed rows it shows); a novelty score per case (the share of a case's description tokens that no other seeded case uses; definition in the pre-registration, which borrows only the idea of "previously unseen" content from arXiv:2612.29384 and does not follow that paper's monitor); `human_agreement` `OPEN` with `human_n` 0; and `"catch_rate_bar": null`. It also records whether the rebuilt WP-3 record bytes equal the committed WP-3 record. A copy of the measurement record is committed at `docs/engineering/returns/evidence/wp5-measurement-record.json`.

Can-fail proofs (a) to (d), in scratch copies: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/canfail_lab05_wp5.py`. Tests: `src/tests/test_measurement.py` (`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-05-evaluation-platform/src/tests -p 'test_measurement.py'`). Files: `measurement.py`, `run_lab05_wp5.py`, `canfail_lab05_wp5.py`.

## WP-6: hardening picks and the Lab 02 to 04 ingest

Plan: `docs/engineering/wp6-hardening-plan.md`. Rules: `docs/engineering/grader-contract-amendment-2026-12-21-wp6.md`. No model call, no network, no paid service. It sets no bar, floor, or threshold, and writes no blended score, no judged row, and no human label (`human_agreement` `OPEN`, `human_n` 0).

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/run_lab05_wp6.py --out DIR
```

It runs the manifest pin, `frozen/check_frozen.py`, and the ingest check first and refuses (exit 1, writes nothing) if any fails. Then it reruns the WP-3 suite, runs the partial `abstain_correct` scorer for Q01 to Q20, and writes `DIR/wp6-hardening-record.json` (`l05-wp6/1`, deterministic). A copy is committed at `docs/engineering/returns/evidence/wp6-hardening-record.json`.

- **L05-1 (FU-L05-WP3-G1).** `validate.py`: a key of `grounding` `detail.fail_statuses` must be a script-status name (CF-FU3); `test_set.id` must be registered and `test_set.sha256` is always checked (CF-FU6). `scorer_citation_valid.py`: a structural check of the unchecked citations of a claim-less row (CF-FU4). Limit: the frozen set holds no full chunk list, so a well-formed id with a wrong ordinal inside the range is not caught. After L05-1 a fresh WP-3 record and the WP-5 command output differ from the committed records (the three probes are `detected`); the committed records are not rewritten.
- **L05-2 (FU-L05-WP2-2).** `scorer_abstain_correct.py` scores Q01 to Q20 (flags: frozen `harness-output.txt` line 23; answers: frozen `mapping-generate.json` `answer_kind`). Partial only; the full-suite `abstain_correct` stays OPEN. `run_lab05_wp2.py` still prints its old OPEN line.
- **Ingest.** `frozen/lab-02/`, `frozen/lab-03/`, `frozen/lab-04/` hold 18 files copied from base commit `c9e108bc20bfd83a5a5761248265b3b7c836916f`; each has a tracked `MANIFEST.sha256`. The copies are untracked (9787 lines is over the 7,500-line cap). **Restore step**, from `lab-05-evaluation-platform/` in a repository that holds the base commit, before any check or run: `python3 -B frozen/restore_ingest.py` (for each manifest line it runs `git show c9e108bc20bfd83a5a5761248265b3b7c836916f:<source path> > frozen/lab-0N/<frozen path>`, binary-safe). A `git archive` export has no `.git`: restore in a repository, then copy the files into the export at the same frozen paths. Then `python3 -B frozen/check_frozen_ingest.py` (exit 0; add `--source-ref c9e108bc20bfd83a5a5761248265b3b7c836916f` to compare each copy with its base blob). Restore the 7 Lab 01 files first (see above).

Can-fail proofs (a) to (d), in scratch copies: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/src/canfail_lab05_wp6.py` (proof (a) needs no repository: it plants the committed base copies in `docs/engineering/wp6-base-versions/*.base`, sha256-pinned, byte copies of `src/validate.py` and `src/scorer_citation_valid.py` at the base commit; the script exits 0 only when all four proofs are red). Tests: `src/tests/test_wp6_l05_1.py`, `test_wp6_abstain.py`, `test_wp6_ingest.py`. Files: `scorer_abstain_correct.py`, `run_lab05_wp6.py`, `canfail_lab05_wp6.py`, `frozen/check_frozen_ingest.py`, `frozen/restore_ingest.py`.
