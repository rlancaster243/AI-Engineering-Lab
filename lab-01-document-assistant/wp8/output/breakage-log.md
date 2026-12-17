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
