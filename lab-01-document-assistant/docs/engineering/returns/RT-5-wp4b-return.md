# RT-5 — WP-4b return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check. dsh review sessions are separate model sessions, not independent humans.
Work stops at the WP-4b checkpoint. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED. Runtime: the Mesh computer only (DEV-4): CPU, no GPU, no GCP, no hosted API, no API key. Times are CT, Dec 15 2026.

## Requested (Orchestrator brief 2:55 PM CT, relaying Russell's option A pick at 2:54 PM CT)
Four ordered, separately committed steps on `deepseek/lab01-wp4b` from main `8ceb2ff`: (1) held-out questions; (2) pre-registration committed before any scored run; (3) one scored run of one neighbour-window rule against the 12/16 bar; (4) two small fixes. Quote: "If it fails the bar, stop and report honestly. No re-runs and no rule changes."

## Result (OBSERVED; one scored run, committed as produced in `8288b7a`)
- Rule WM-1 (`wp4b-preregistration.md`): merged score = mean of the raw cosines of the chunk and its same-section neighbours at ordinal distance 1; top 4 chunks; k = 4 and the 12 of 16 bar unchanged; no BM25, no hybrid, no sweep.
- **Seen set (the original 16 answerable questions of `tests/test-set.json`, `lab01-ts-2`; labelled SEEN: the rule was designed after the baseline on these was known): WM-1 6/16, hit_rate@4 0.375, MRR@4 0.270833333, VERDICT FAIL against 12 of 16. Baseline (own cosine, PR #4) 9/16, 0.5625, 0.34375.** Net -3: one question gained (Q10), four lost (Q04, Q09, Q12, Q14).
- **Held-out set (30 questions, `tests/test-set-heldout.json`, written from the corpus only by writers that never saw the repo or any result; reported on its own, never pooled):** WM-1 15/30, hit_rate@4 0.5, MRR@4 0.333333333; baseline 16/30, 0.533333333, 0.411111111. Net -1: four gained (H04, H07, H14, H20), five lost (H03, H06, H08, H11, H17). Informational line (23 of 30, `info_bar`): both BELOW. The held-out set is not a pass bar (no bar was registered for it).
- **Conclusion: WM-1 does not help retrieval. It did not reach the bar on the seen set and it did not beat the baseline on the held-out set (15 vs 16).** The result was not tuned, re-run or rationalised. The 9/16 baseline and the XP-1 FAIL verdict of WP-4 stand (DEV-24).
- Per-question ranks (baseline and window, strict top-4 rank and display rank to 20): `retriever/output/wp4b/wp4b.report.md` and `wp4b.tally.txt`; full top-20 lists: `wp4b.results.json`.

## Predictions (pre-registered in `01e5fc5`, before any run; scored by the driver)
| Prediction | Result |
|---|---|
| Q06, Q07, Q11, Q13 rise into the top 4 (4 predictions) | none held (all still MISS) |
| Q10 rises into the top 4 | HELD (gold rank 2) |
| Q05 and Q08 do not rise | HELD (both still MISS) |
| Q04 and Q14 (baseline rank 4) stay in the top 4 | neither held (both fell out) |
| Seen WM-1 tally 9 to 11 hits | did not hold (6) |
| Seen bar of 12 not reached | HELD (6 < 12) |
| Held-out baseline hit rate in 0.41 to 0.71 | HELD (0.533) |
| Held-out WM-1 hits at least the baseline count | did not hold (15 < 16) |
| Held-out WM-1 below 23 of 30 | HELD (15) |
Of 14 registered predictions, 6 held and 8 did not. Reading (INFERRED, not tested further): averaging with neighbours moves the same section's chunks together, which pushes some right-answer chunks out of the top 4 when a neighbour is irrelevant, and a one-paragraph window is too short to rescue gold paragraphs that are weak matches on their own.

## Commit-order proof (OBSERVED, `evidence/wp4b-pins-and-store-unchanged.txt`)
Step 1 `407d250`, `c44e992` (w11 verifier), `41ac48a`, `9679279` (held-out set, audits, record, CI verify step). Step 2 `01e5fc5` (pre-registration, an ancestor of the run head `0df0fd8` and of `8288b7a`; see DEV-25 for how the file first entered `41ac48a`). Contract and workers `041371f`, `656ff59`, `1494616`, `74cc430` (w14), `21a9d30` (w15), `d67b903`, `7be215b`, `d3ec3f3`, `f1c8b5e`, `5669fee`, `38b5e97` (DEV-26), merged head `0df0fd8`. Step 3 `8288b7a` (the one scored run, start 15:47 CT; stdout, stderr and exit in `wp4b-scored-run-capture.txt`; exit 1 = bar not reached). `ba992d4` CI steps. Step 4 `9240b59` (w16) merged as `c54c3d8`. Between the run head and `8288b7a` only the four artifacts changed; no code.
Held-out writers and auditors: isolated /tmp directories, rules files with no mention of retrieval, a mechanical scan of every tool call afterwards (zero reads of the repo or any result). This is an observation on a box that cannot block reads, not a proof (`tests/heldout/README.md`).

## Attempted (partition in `lab01-wp4b-partition.md`, contract in `lab01-wp4b-contract.md`)
| Piece | Owner | Path |
|---|---|---|
| Held-out question writers (5 chapters) and auditors (5) | w01 to w05, a01 to a05 | `tests/heldout/`, `tests/test-set-heldout.json` |
| Verifier extension | w11 | `tests/harness/verify_test_set.py` |
| Window rule | w12 | `retriever/retriever.py` (`WM_WINDOW`, `WindowMeanRetriever`) |
| Held-out evaluation | w13 | `eval/heldout.py` |
| One-command driver (once-guard, all-or-nothing writes) | w14 | `retriever/run_window_measurement.py` |
| Tests | w15 | `retriever/tests/`, `eval/tests/` |
| Step 4 fixes | w16 | `embedder/README.md`, `retriever/retriever.py` (CLI only), `retriever/tests/test_retriever.py` |
| Artifacts, CI steps, docs, evidence, integration | integrator | `retriever/output/wp4b/`, `.github/workflows/ci.yml`, `docs/engineering/` |
The regenerate commands are in the report: the scored run (`--model-dir DIR --out NEWDIR`, refused in the committed directory, once only), the model-free regeneration plus `diff -r`, and the two checks.

## Verified and not verified
- OBSERVED (evidence files run at head `c54c3d8`, which differs from the reviewed head only by docs, evidence and the `verify_test_set.py` docstring; see evidence/): `run_window_measurement.py --offline --check` OK; PR #4 `run_measurement.py --offline --check` OK; eval 76 tests and retriever 141 tests (1 skipped, the live-model test needs LAB01_MODEL_DIR) pass; the real-model check of the 30 held-out query vectors reproduced them (min cosine 1, differences 0); store, chunks, `test-set.json` and the WP-4 artifacts are byte-identical to main; the dsh lock file is unchanged (sha256 `0dd7bf22...bde0766d`, mode 444).
- OBSERVED: a negative `--window` now exits 2 with a usage message; the stale "CI installs nothing" wording in `embedder/README.md` now matches `ci.yml`. No ranking changed (the offline checks reproduce the committed artifacts byte for byte).
- Not verified: independence of the held-out writers beyond the tool-call scan (UNTESTED as proof); any generalisation beyond this book and this model (UNKNOWN); USD cost (UNKNOWN; tokens are logged, the dollar column is INFERRED). The post-run dsh review passes and the CI run on the final head are recorded in the PR body, because recording them in this file would change the head they review.
- Deviations: DEV-25 (pre-registration first committed in `41ac48a`), DEV-26 (two chapters not 2 per third), DEV-27 (what step 4 left stale), DEV-28 (CI additions and the implementer-run acceptance).
