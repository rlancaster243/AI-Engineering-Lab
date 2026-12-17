## Breakage log (WP-8 Step 2, lane B1, up to selection.json)

nothing broke: NOT claimed. Four integration/logic defects were met before any hybrid or reranker score existed; all are fixed, none touched a frozen rule, and no check was weakened.

BRK-1
  stage:           harness
  symptom:         `harness.py proof-before` raised FileNotFoundError (wp8/output/ did not exist).
  threshold:       none
  root cause:      cmd_proof wrote wp8/output/unchanged-proof.txt without creating the directory.
  class:           FIXED
  fix:             os.makedirs(OUT, exist_ok=True) at the start of cmd_proof
  verification:    proof-before exit 0, 288 entries, `sha256sum -c` on the before list passes
  files touched:   wp8/harness.py

BRK-2
  stage:           harness
  symptom:         first proof-before run: 3 pinned-value mismatches (wp7/corpus/pg43.txt, pg74.txt, pg2814.txt from W7/unchanged-proof.txt).
  threshold:       any mismatch makes the proof invalid
  root cause:      those three files are untracked and exist only in the WP-7 worktree, not in the WP-8 worktree (reported as missing).
  class:           FIXED
  fix:             entries missing under the WP-8 root resolve to the same relative path under the WP-7 worktree (absolute path in the list, read-only)
  verification:    288 entries, 0 mismatches, `sha256sum -c` passes
  files touched:   wp8/harness.py

BRK-3
  stage:           harness
  symptom:         `canfail_suite.py run` failed at import: module 'harness' has no attribute 'K' (wp8/harness.py shadowed eval/harness.py, which eval/heldout.py imports as `harness`).
  threshold:       none
  root cause:      file-name collision between wp8/harness.py (named by pre-registration 7.1) and eval/harness.py when wp8/ is first on sys.path.
  class:           FIXED
  fix:             canfail_suite.py and tests import scale_harness first, then load wp8/harness.py under the module name wp8_harness (importlib)
  verification:    canfail_suite.py run executes; pytest wp8/tests passes
  files touched:   wp8/canfail_suite.py, wp8/tests/test_wp8.py

BRK-4
  stage:           can-fail
  symptom:         first can-fail run: C12 NOT_AS_EXPECTED (NO DELTA with interval (-0.05, 0.05), d = 8 gave cant_tell False; expected True).
  threshold:       7.3 C12; 5.3(i) and A1 (an interval containing 0 reads "can't tell"; the +/-0.0526 margin only permits the words "no effect/equivalent")
  root cause:      my classify() had an invented override that cleared cant_tell inside the margin (defect in the code under test, not in the check).
  class:           FIXED
  fix:             removed the override; the margin is reported separately as equivalence_words_allowed
  verification:    second can-fail run: C1-C12 all AS_EXPECTED; unit tests cover the case
  files touched:   wp8/harness.py

## Lane B2 (scoring + record: smoke, Option 1, Option 2, combined, determinism, latency/RSS, statistics)

No new breakage met in lane B2: every command ran to completion on the first attempt (smoke, score opt1/opt2, orth, score opt12, overlap, determinism, latency, stats, can-fail re-run, pytest). "nothing broke" is NOT claimed for the whole run (BRK-1..4 above). Observations that are not breakage:
- NOTE: RSS is not like-for-like with WP-7. WP-7's 375,017,472 B was measured with the live jina embedder loaded; WP-8 uses recorded query vectors, so the measured 374,697,984 B (2-alone) has the reranker but no embedder. A full live system peak RSS is UNKNOWN (INFERRED to be higher).
- NOTE: the unit-test `ModelGated.test_onnx_scorer` (wp8/tests/test_wp8.py) is an unconditional skip placeholder; the real model check is `run_options.py smoke` (reranker-smoke.json).
- NOTE: `run_options.py` was added (not named in 7.1; same `wp8/` isolation, no frozen rule touched). 7.1's file list is a layout, not a closed set.
- NOTE (round-2 fix, 2026-12-17): the line above describing ModelGated.test_onnx_scorer as an unconditional skip placeholder was true when written (lane B2). Since the round-1 fix commit 35ea3b4 it is a real smoke test (graph inputs, output shape [1,1], 5-pair synthetic repeatability); it skips with "SKIPPED: model absent" only when the model file is absent, and with "SKIPPED: runtime absent (numpy)" in the stdlib-only pytest venv. run_options.py smoke remains the recorded pre-scoring smoke check.