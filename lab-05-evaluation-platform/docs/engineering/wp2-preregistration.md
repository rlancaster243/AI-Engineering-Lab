[register: ste-core]
# Lab 05 WP-2 pre-registration: rule scorers and regression diff over frozen Lab 01 outputs

- **Status:** pre-registration for Lab 05 WP-2. This file is the first commit after the base. It is committed before any scored run of this packet. A later change is a dated amendment in a new file (brief rule 16). This file is not edited after this commit.
- **Authority:** brief `L0205-W3-L05-WP2` (`/workspace/labs-02-05/briefs/L0205-W3-L05-WP2.md`, sha256 `1cbad035be386b7a236c90ebe507ac3549603dc6e81f9d033d151be9f18866c3`). Russell approved the brief at 6:37 PM CT on 2026-12-20 [REPORTED by Mesh; the parent agent reports the approval verified on the Mesh question card at Mesh transcript position 18569].
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-wp2`, base `main` at `1db902ea2db4b01399c737270f5174a4a6fc34c5`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **What ran before this commit:** read-only inspection only. The operator ran `git ls-tree`, `git show` of base-commit blobs under `lab-05-evaluation-platform/`, `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:lab-01-document-assistant/checker/output/wp6/<file>` for the four WP-6 files, `wc`, `sha256sum`, and JSON structure reads. The operator ran `python3 -B frozen/check_frozen.py` once in the new worktree. It reported 7 MISSING files and exit 1, because a fresh worktree lacks the 7 untracked frozen files (FU-L05-1). No restore, no scorer, and no scored run happened before this commit.

## 1. Evidence

1. The grader reads `lab-05-evaluation-platform/frozen/lab-01/` only. It reads each evidence file only if the file is listed in `MANIFEST.sha256` and its sha256 matches.
2. The restore step from amendment 1 runs from `lab-05-evaluation-platform/` before each acceptance check on a clean checkout. For each missing file it runs `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`. Then `python3 -B frozen/check_frozen.py` must exit 0.
3. No code reads `lab-01-document-assistant/` from disk.

## 2. Dimensions and scoring rules (registered before any scored run)

1. `retrieval_hit` is built. Input: `frozen/lab-01/wp8/output/rank.opt1.jsonl` (sha256 `66cd1b6280be24f5173e2f7a4cfba15e77fbb23d38cc8bb64593da55c1a4038b`).
   - A row is `hit` when its `gold_rank` is not null. A row is `miss` when its `gold_rank` is null. OBSERVED before this commit: this rule gives 10 hits and 6 misses for Q01 to Q16, and 45 hits for all 76 rows.
   - `detail` holds `gold_rank`, `gold_full_rank`, and `gold_rank_display`.
   - Direction: `hit` is better than `miss`.
   - The gold chunk ids are not in the frozen set. The scorer uses the recorded `gold_rank` field, which Lab 01 computed against its gold. This limit is recorded.
2. `grounding` (FU-L05-4): the worker decides from the frozen `checker/output/wp6/` files whether the per-claim data supports a rule `grounding` scorer and a baseline `lab01-wp6-generator-grounding`. The worker records the decision with a label. If the worker builds it, the rule uses only the recorded per-claim script fields, and it states how exact refusals are scored.
3. `citation_valid`: the worker builds it only if the frozen per-claim data records, for each claim, whether each cited id exists. Otherwise the worker records it as OPEN with the reason.
4. `abstain_correct`: this needs an `answerable` flag per question. The gold and question files are outside the frozen set (contract 7.3). If no frozen file holds the flag, the worker records `abstain_correct` as OPEN.
5. No dimension is added or renamed. A contract change needs a dated amendment file.
6. The subset tag in each result row is the value in the evidence row (`Q`, `H`, or `F`), or a recorded mapping. The result does not invent a `golden` tag.

## 3. Records, baseline, and diff

1. The baseline builder writes `l05-run/1` baseline records. The retrieval baseline id is `lab01-wp8-retrieval-best-arm`. It scores the frozen best-arm evidence with the same scorers.
2. The run record writer writes one row per question and dimension, sorted keys, UTF-8, and no blended score.
3. The suite subject is the frozen Lab 01 best-arm output, `rank.opt1.jsonl`. So the run record and the retrieval baseline hold the same `retrieval_hit` rows, and the diff against the baseline is expected to be all `unchanged` for `retrieval_hit`. This is a regression baseline for later packets. It is not a quality claim.
4. The diff follows `l05-diff/1`. It has per-dimension counts and one per-question row for every question and dimension.
5. The validator rejects a blended score, a diff without per-question rows, and a diff whose `baseline_sha256` differs from the sha256 of the baseline file.
6. The one command checks the frozen evidence with `frozen/check_frozen.py`, refuses to run if it does not exit 0, runs the scorers, writes the run record, writes the baseline records, writes the diff, and validates the records. It exits non-zero on any failure.
7. Determinism: the records hold no timestamp, no absolute path, and no random value. Two runs give identical bytes.

## 4. Acceptance checks (registered before any run)

A1 to A10 are the ten acceptance items in the brief. Each runs on a clean `git archive` export of the head, after the restore step. The can-fail proof runs in a scratch copy.

## 5. Limits

1. No measurement bar is set. The 12 of 16 bar is not restated (DEV-9).
2. No LLM judge, no paid service, no network.
3. Stdlib Python only. Writes only under `lab-05-evaluation-platform/`. The files in brief rule 16 do not change.
4. The WP-3 can-fail suite is not built.

## 6. Predictions (calibration only, no verdict rests on them)

- P1: the `retrieval_hit` baseline record agrees with 10 of 16 for Q01 to Q16.
- P2: two runs give identical bytes.
- P3: a changed frozen file makes the one command exit non-zero.

## 7. Order

1. Commit this pre-registration.
2. Build the scorers, the records, the diff, the validator, the command, and the tests.
3. Run the acceptance checks.
4. Run the review loop. Fix each MAJOR and MINOR correctness finding.
5. Write the return file.
