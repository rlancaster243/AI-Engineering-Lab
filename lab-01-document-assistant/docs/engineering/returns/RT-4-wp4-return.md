# RT-4 — WP-4 return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check. dsh review sessions are separate model sessions, not independent humans.
Work stops at the WP-4 checkpoint. WP-5 was not started. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED. Runtime: the Mesh computer only (DEV-4): CPU, no GPU, no GCP, no hosted API, no API key.

## Requested (WP-4 fields 1 and 7; field 7 is quoted)
"hit_rate@4 and MRR reported on the 20-question test set, with the test set and method named." Observation: read the harness output; check the can-fail demonstration (harness red on a shuffled ranking). Check: PO-1; expected result: two numbers + the can-fail record. Pass line (DEV-9, DEV-19): at least 12 of the 16 answerable questions HIT. Decisions relayed by Mesh as Russell's, 1:01 PM CT Dec 15 2026 (the card text was not seen): DEV-14 resolved (keep the embedder); EI-1 closed at the ER-3 bar alone; open items CF-3 to CF-7 recorded, not implemented.

## Result (OBSERVED; one measurement run, committed as produced)
- Test set: `tests/test-set.json` (`lab01-ts-2`, sha256 `5301e8f9...e1d4`), 20 questions (16 answerable, 4 unanswerable, not scored). Store: 151 chunks (WP-3, unchanged). Embedder: `jinaai/jina-embeddings-v2-small-en` rev `44e7d1d6...`. Method: question text verbatim, no prefix; cosine; top k = 4; HIT = the gold chunk (matched by text sha256) is in the top 4 (`wp4-measurement-protocol.md`, DEV-20).
- **hits: 9/16. hit_rate@4 = 0.5625. MRR@4 = 0.34375. VERDICT: FAIL** (bar: 12 of 16). Informational MRR within the display ranking (k = 20): 0.378463085.
- Per question: Q01 HIT (rank 1), Q02 HIT (3), Q03 HIT (1), Q04 HIT (4), Q05 MISS (gold at display rank 6), Q06 MISS (9), Q07 MISS (not in the top 20), Q08 MISS (10), Q09 HIT (3), Q10 MISS (8), Q11 MISS (not in the top 20), Q12 HIT (3), Q13 MISS (19), Q14 HIT (4), Q15 HIT (1), Q16 HIT (1). Q17 to Q20 not scored. Full tables: `retriever/output/pg43-chapters-1-5.tally.txt`, `.results.json` (top 20 per question), `.report.md` (top 4 with text and the display windows).
- Of the 7 misses, 5 have the gold chunk at display ranks 6 to 10 or 19; 2 are not in the top 20. No subgroup readout is made (EI-1 closed, DEV-19).
- The run was made once on head `2399dc3` (the first run; no earlier run exists). The parameters were committed in `e499063` before it. A later code change that could move a number is a re-measurement and is disclosed in the PR body.
- Can-fail (`retriever/output/pg43-chapters-1-5.can-fail.txt`): the same harness over a deliberately shuffled ranking (seed 20261215) reports 1/16 HIT and VERDICT: FAIL, as it must; unit tests also show that a perfect stub PASSES and that 11/16 FAILs and 12/16 PASSes. These show the harness can go red and green; they do not show retrieval quality.

## Attempted (what was built; partition in `lab01-wp4-partition.md`, contract in `lab01-wp4-contract.md`)
| Piece | Owner | Path |
|---|---|---|
| Retriever (embed question, cosine ranking, display window, recorded query vectors, CLI) | w01 | `retriever/retriever.py` |
| Eval harness (its own fixed module; stdlib only; no import of retriever, store or embedder) | w02 | `eval/harness.py`, `eval/README.md` |
| One-command driver, cosine vector checks, README | w03 | `retriever/run_measurement.py`, `retriever/vector_check.py`, `retriever/README.md` |
| Tests | w04 | `retriever/tests/`, `eval/tests/` |
| Artifacts, CI jobs, pin test, docs, evidence | integrator | `retriever/output/`, `.github/workflows/ci.yml`, `retriever/tests/test_pins.py`, `docs/engineering/` |
The one command: `python3 lab-01-document-assistant/retriever/run_measurement.py --model-dir DIR` regenerates the query vectors, the top-k results with the tally, the tally text and the report. Without a model: `... --offline --check` re-ranks from the committed query vectors and compares.

## Readability fix (display time only)
No stored chunk, chunk id, store file or gold mapping was changed (`evidence/wp4-pins-and-store-unchanged.txt`: store, chunk output and test-set hashes equal the WP-3 values; nothing under chunker/, embedder/, store/ or tests/ differs from main). The only readability aid is the display window (1 paragraph before and after a hit, same section, shown in `report.md` and the retriever CLI), which is never part of the scored top 4 and was fixed before the measurement. Whether the retrieved chunks are readable is judged by the pass line alone (EI-1 closed): the line is not met.

## Vector checks
Cosine tolerance, never byte identity: `vector_check.COSINE_MIN = 0.99999` for re-embedded chunk and query vectors; scores in a re-run may differ by 1e-4 with the same top-4 ids. Real-model check (`--model-dir ... --check`, also the conditional CI job): all 151 stored chunk vectors and all 20 recorded query vectors re-embedded on the Mesh computer, minimum cosine 1 (printed with 9 significant digits, so 1 means 1 to nine digits), 0 differences (`evidence/wp4-real-model-check.txt`). Runtime pins: `onnxruntime==1.32.0`, `tokenizers==0.23.3`, `numpy==2.5.5` in requirements, lockfile and model manifest, agreeing (test_pins).

## Not attempted / UNTESTED
- XP-2 (chunk-size) and XP-3 (model swap) were not run (DEV-21): XP-2 would change the chunks, which the brief forbids; XP-3 is deferred by Russell's decision (DEV-19).
- The conditional CI job's first real run on GitHub Actions: see the PR body for the result on the final head (it cannot be observed before the push).
- Refusals, citations and generation (WP-5 and later). Retrieval quality beyond these 16 questions: the 95% interval on a count like 9/16 is wide (CF-3).
- A human read of the report.

## Issues for the owner (escalation candidates; nothing recorded as answered)
- The stop condition of WP-4 field 6: retrieval is below the bar (9 of 16 against 12 of 16). WP-5 should not start; what to change (a bigger k is not allowed as a tune of this result; other embedders are XP-3; chunk size is XP-2) is Russell's decision, with a new, separately recorded measurement.
- CF-3 to CF-7 are open (`wp4-entry-and-carry-forward.md`).

## Review passes (OBSERVED)
Reviews are dsh sessions (deepseek-flash, high), run from isolated /tmp directories, adversarial and read-only; they are not independent humans.
- Pass 1 (head fc2e087 plus CI and docs; session 85dabbe8): VERDICT CLEAN (no BLOCKER or MAJOR), 4 MINOR and 3 NIT. Its independent recomputation (own embedding of the 20 questions, own cosine ranking, no repo code) reproduced 9 of 16 and the top-4 ids exactly. Findings, all fixed in the next commits: report.md summary line read `hits: 9/None` (fixed; results, tally and query vectors byte-identical, so the measurement is not re-run); `--offline --check` did not verify tally.txt, report.md, the meta constants or question texts (fixed, contract clarification 2); surviving test mutants (added tests, contract clarification 3); the evidence file recorded a literal `retally exit=$?` and a wrong head label (evidence regenerated, headers corrected); README omitted RT-4 (fixed); stale docstring in test_committed_artifacts (fixed). The pre-existing tag-pinned `actions/checkout@v4` in the WP-1 job was left unchanged on purpose (DEV-23).
- Pass 2 (head 452636c): NOT CLEAN, 1 MAJOR, 4 MINOR, 2 NIT. MAJOR: an integrator script had overwritten the WP-2 and WP-3 tables of dsh-session-log.md with the WP-4 rows (restored from the earlier commit, WP-4 heading re-added). MINOR: harness independence audit missed some dynamic-import forms; no test for tampering meta.embedder_weights_sha256; no test isolating harness.check_consistent; --offline --check did not verify gold blocks, the bar constants, meta.test_set_id, embedder_model_id or embedder_revision. NIT: WP-3 statements in embedder/ files superseded by the CI job (recorded in DEV-23); cosine wording. All fixed in fix round 2 (contract clarifications 4 and 5). The measurement artifacts stayed byte-identical to commit fc2e087.
- Pass 3 (head 3d68af3): NOT CLEAN, 1 MAJOR, 3 MINOR. MAJOR: the session-log cumulative line was duplicated and stale (fixed: one cumulative paragraph that reconciles 64 sessions and $5.3788 to the WP-3 table's 63 sessions and $5.1973 plus WP-3 review pass 4). Its independent recomputation again reproduced 9 of 16 and all top-4 and top-20 ids; it confirmed all pass-2 fixes except the log arithmetic. Open MINOR items, recorded and NOT fixed (none changes a number or a claim): (a) --offline --check does not cross-check the committed top-level k, display_k, test_set_id, or the non-gold display ranking metadata (line numbers and hashes of ranked entries) against the store; (b) two eval-test mutants survive (compare_results ignoring scores at ranks 2-4; ShuffledRanking without the descending sort of reassigned scores); (c) two window-test mutants survive (the constructor default window capped at 1; the window grouping key without source_id).
- Pass line before measurement (proof from the commit order): commit e499063 (13:04:47 CT Dec 15) records the pass line (at least 12 of 16, protocol line 8) and all parameters; it is an ancestor of the commit that first adds retriever code (6877ba5, 13:15:49) and of the commit that first adds any file under retriever/output (fc2e087, 13:16:16). The ordering rests on the git ancestry; the clock times are the box clock.
- Later passes on later heads are in the PR body (this file is committed before they run).

## dsh session log
See `dsh-session-log.md` (section "WP-4").
