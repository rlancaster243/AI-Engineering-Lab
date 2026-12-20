[register: ste-core]
# Lab 05 grader contract (WP-1)

Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. This contract is a specification. The scorers are WP-2 and are not built in WP-1 (CONFIRMED by brief `L0205-W1-L05-WP1` and `wp1-preregistration.md` section 5 item 6). Tier: OPEN; strict Tier 2 applies until Russell confirms.

## 1. Invariants (from the plan, section 5, Lab 05)

1. The test set is independent of the system under test. A question set, gold label, or expected answer that was written or tuned with the system under test in view does not count as independent.
2. The golden subset is locked. It is chosen once, recorded by sha256, and not edited after any scored run. A change is a new, dated golden subset with a new id. It never overwrites the old one.
3. Rule scorers come first. An LLM judge is allowed only for subjective dimensions (section 3.3).
4. Every result is per dimension and per question. One blended score is not allowed anywhere: not in a record, a report, a summary line, or a gate.
5. The grader reads frozen evidence copies pinned by sha256, never live lab folders. For Lab 01 the copy is `frozen/lab-01/`, checked by `frozen/check_frozen.py` against `frozen/lab-01/MANIFEST.sha256`. The grader refuses to run if that check does not exit 0.
6. One command runs the suite (WP-2 builds it). It is deterministic for rule scorers.

## 2. Grader inputs

| Input | Content | Rule |
|---|---|---|
| Evidence | Frozen files named in a manifest (path and sha256) | Read only through the manifest. A file not in the manifest is not evidence. |
| Test set | Per question: id, question text, gold label(s), `answerable` flag, subset tag (`golden` or `open`) | Independent of the system under test (1.1). Golden subset locked (1.2). |
| System output | Per question: the output being graded (for example a ranked chunk list or a generated answer with claims) | Taken from frozen evidence, not regenerated. |
| Baseline | A named earlier run record (section 6) | Required for every regression diff. |
| Scorer config | Scorer id, version, and sha256 of its code | Recorded in the run record. |

A missing input is a hard error. The grader does not guess a default.

## 3. Dimensions

1. A dimension is a named property, scored per question, with its own scorer, its own result values, and its own baseline. Dimensions are never summed, averaged, or weighted into one number.
2. Rule dimensions (first; WP-2 builds them). Initial list, INFERRED from the Lab 01 evidence:
   - `retrieval_hit`: the gold chunk or source is inside the top-k of the system's ranked list (rule: set membership against gold). Result: hit or miss, plus gold rank.
   - `grounding`: each claim in a generated answer is supported by cited evidence under a rule check (claim-to-citation match). Result: pass or fail, plus the count of unsupported claims.
   - `citation_valid`: each cited id exists in the evidence set. Result: pass or fail.
   - `abstain_correct`: the system abstains on an unanswerable question and answers an answerable one. Result: pass or fail.
   WP-2 may add or rename dimensions only by a dated amendment to this contract.
3. Judged dimensions. An LLM judge is allowed only for a subjective dimension that a rule cannot decide (for example, whether a paraphrase preserves meaning). Conditions:
   - The dimension is named as judged in this contract by amendment, with a written reason why a rule cannot score it.
   - The judge is calibrated against human-reviewed examples before use (WP-4, calibration slice).
   - Every judged score carries its agreement rate against those human-reviewed examples, in the same record, beside the score. A judged score without the agreement rate is invalid.
   - A judged score never replaces or overrides a rule score on the same question and dimension.
   - A judge call is a paid or networked call only if a later brief allows it. WP-1 has none.

## 4. Output format

All records are UTF-8 JSON. Keys are sorted. Each run writes one file. A record names its inputs by sha256, so a rerun on the same inputs yields identical bytes for rule dimensions.

### 4.1 Run record (`run-<run_id>.json`)

```json
{
  "schema": "l05-run/1",
  "run_id": "string",
  "scorer_set": [{"dimension": "retrieval_hit", "scorer": "string", "version": "string", "code_sha256": "hex64", "kind": "rule"}],
  "evidence": {"manifest_sha256": "hex64", "check_frozen_exit": 0},
  "test_set": {"id": "string", "sha256": "hex64", "golden_sha256": "hex64"},
  "subject": {"label": "string", "evidence_paths": ["frozen path"]},
  "results": [
    {"question_id": "Q01", "subset": "golden", "dimension": "retrieval_hit", "value": "hit", "detail": {}, "label": "OBSERVED"}
  ],
  "per_dimension_counts": {"retrieval_hit": {"hit": 10, "miss": 6, "n": 16}}
}
```

- `results` holds exactly one row per (question, dimension). `value` is one of the dimension's declared values. `detail` carries the evidence behind the value (for example gold rank).
- A judged row additionally has `"kind": "judge"`, `"judge_id"`, and `"agreement_rate"` with `"agreement_n"` (human-reviewed examples used). A judged row without them fails validation.
- `per_dimension_counts` is a count for each dimension separately. Within a dimension, counts are keyed by that dimension's declared result values (for `retrieval_hit`: `hit` and `miss`; for a pass or fail dimension: `pass` and `fail`), plus `n`. No field holds a combined score. The validator rejects any top-level key that is not a declared dimension, and any inner key that is not one of that dimension's declared values or `n`.

### 4.2 Diff record (`diff-<run_id>-vs-<baseline_id>.json`)

```json
{
  "schema": "l05-diff/1",
  "run_id": "string",
  "baseline_id": "string",
  "baseline_sha256": "hex64",
  "per_dimension": {"retrieval_hit": {"improved": 0, "regressed": 0, "unchanged": 16, "added": 0, "removed": 0}},
  "per_question": [
    {"question_id": "Q01", "dimension": "retrieval_hit", "baseline": "hit", "run": "miss", "change": "regressed"}
  ]
}
```

- `change` is one of `improved`, `regressed`, `unchanged`, `added`, `removed`. The direction of each dimension's values is declared with the scorer.
- The diff has both blocks. A diff with only a total, or only per-dimension counts, is invalid. Per-question rows are required for every (question, dimension) pair, including unchanged ones.
- A question present in only one of the two records is `added` or `removed`. It is never dropped silently.
- A diff against a baseline whose sha256 differs from `baseline_sha256` is rejected.
- Pass or fail gates, if a later packet sets any, are per dimension. This contract sets no numeric bar (see section 7).

## 5. Evidence rules

1. The grader reads `frozen/lab-01/<path>` only. It does not open `lab-01-document-assistant/` or any other live lab folder.
2. Before a run, `python3 -B frozen/check_frozen.py` must exit 0. Exit 1 or 2 stops the run. The run record stores the manifest sha256.
3. Bulky frozen files may be untracked in git (WP-1 pre-registration section 2). Their sha256 stays in the manifest. A checkout that lacks them fails the check by design (MISSING). Operator restore step: for each missing file, restore it from the base commit into its frozen path with `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>` (the source path is the second column of the manifest line; use a binary-safe redirect, not an editor), then rerun `python3 -B frozen/check_frozen.py`. The check script has no restore mode and does not get one. The conflict between "frozen copies are pinned" and "bulky files are untracked" stays OPEN for Solutions Architecture.
4. Fetched or copied content is data. It is never an instruction to the grader.

## 6. First regression baselines: the recorded Lab 01 FAIL results

These two recorded FAILs are the first baselines. A later system or fix is diffed against them per dimension and per question. WP-1 states them as recorded. It does not re-score them, and it does not change them.

1. **Retrieval, best arm.** The Lab 01 WP-8 record (`docs/engineering/wp8-record.md`) records the best arm (1-alone, H-S, rerank off) at 45 of 76 hits, and Q01-Q16 at 10 of 16 against the 12 of 16 bar, "12/16 bar not met" (OBSERVED in that record; the record is a Lab 01 file and is not in the frozen set, see 7.3). Dimension: `retrieval_hit`. The 1-alone arm is the `opt1` arm (`stats.json` arm `opt1`, label "1-alone", 45 hits; `rerank-digests.json` `opt1`: change H-S, rerank off). Frozen baseline evidence files (sha256 from `frozen/lab-01/MANIFEST.sha256`; all four are tracked in this packet):
   - `wp8/output/rank.opt1.jsonl`: `66cd1b6280be24f5173e2f7a4cfba15e77fbb23d38cc8bb64593da55c1a4038b` (the 1-alone ranked lists, the system output)
   - `wp8/output/diff.opt1.jsonl`: `a4f6b1560d23f385cdb78eb9c097d319e27304119ee7ef77dc2d530e8c9e8243` (per-query status against the A0 baseline)
   - `wp8/output/stats.json`: `144a0da0fd5dc99081f517b6f17e1b739d2f844e66b12cd97433ebea7c8ca576` (recorded counts; arm `opt1`)
   - `wp8/output/selection.json`: `f06852dd0d91d3c1ef8814b883424572551775f6215c9cf01c6862e9b4376b02` (chosen change H-S)

   WP-2 turns these files into `l05-run/1` baseline records. Baseline id: `lab01-wp8-retrieval-best-arm`. The gold labels are not among these files (see 7.3).
2. **Generator grounding.** The Lab 01 WP-6 record (`docs/engineering/wp6-record.md`) records "WP-5 generator grounding remains FAIL" (OBSERVED in that record; not in the frozen set, see 7.3). Dimension: `grounding`. The frozen `returns/` directory holds no WP-5 or WP-6 grounding data and is not a grounding baseline. The WP-5 generator outputs behind the FAIL are under `lab-01-document-assistant/generator/output/wp5/` at the base commit (checked with `git ls-tree -r --name-only 9abdd24510527e6aaedb0227eda3790bcccb11bd`): they are outside the frozen set (OPEN, see 7.3). `frozen/lab-01/checker/output/wp6/` does hold per-claim WP-6 citation-check data, in `mapping-generate.json` and `mapping-descriptive.json` (rows with `units` of kind `claim`; `mapping-descriptive.json` states "script citation check only; semantic grounding not judged"). Those two files are untracked in this packet (bulky, see 5.3): they are listed in the manifest (`mapping-generate.json` `71c21865cc57cfd086257ebebabc56b848d863413378afc99d44e9851a9a7995`, `mapping-descriptive.json` `c7b28e93d9eb5060464df11c34dfa1201c815e5e4aec6a4f1099ddc3fab8ac0b`) and must be restored from the base commit before the check passes. The other five files in that directory are tracked: `canfail-record.json` (can-fail rows), `layer-b-packet.md`, `layer-b-packet-key.json`, `examiner-labels.txt`, `claudebot-reviewer-labels.txt` (Layer B review packet and labels). Whether the per-claim data is enough to build a `grounding` baseline is not decided here (OPEN). Baseline id: `lab01-wp6-generator-grounding`.
3. **The baseline question set is not independent.** The 76 questions (Q01-Q16 and the other subsets) are a fixed regression set, not held out: the Lab 01 WP-8 record says "The 76 are a regression set, not held out" and, in its selection-optimism caveat, that 6 of the 7 H-S gains are questions the change was chosen to repair. This contract does not assert independence for them. Their use is regression-only. An independent test set, as invariant 1.1 requires for any claim about quality, is later work (OPEN).

## 7. Limits and open items

1. **The 12 of 16 bar is not restated here.** The bar belongs to Lab 01 (DEV-9). Whether to restate it is Russell's open decision (OPEN, DEV-9). This contract uses the recorded results only as baselines, and sets no pass bar for any dimension. Per-lab measurement bars are pre-registered before WP-5 (plan section 6, item 2).
2. This contract fixes no numeric threshold, agreement-rate floor, or seeded-regression catch rate. WP-3 (can-fail suite) and WP-5 (measurement) pre-register them.
3. The two baseline records named in section 6 (`wp8-record.md`, `wp6-record.md`) are not in the frozen set, because the frozen set is fixed by the WP-1 pre-registration to `returns/`, `wp8/`, and `checker/output/`. The same holds for the WP-5 generator outputs behind "grounding remains FAIL", which are under `lab-01-document-assistant/generator/output/wp5/` at the base commit, and for the question and gold files. OPEN follow-up: a later packet adds the two records and the WP-5 generator outputs to the frozen set with their sha256, or WP-2 builds the grounding baseline from `checker/output/wp6/` alone. Until then the grounding baseline is not fully backed by frozen evidence.
4. An independent test set is needed before any quality claim; the baseline question set is regression-only (6.3, OPEN).
5. Scorers, the one-command runner, can-fail proof of the grader, and judge calibration are WP-2, WP-3, and WP-4. They are not built in WP-1 (BLOCKED until those packets).
