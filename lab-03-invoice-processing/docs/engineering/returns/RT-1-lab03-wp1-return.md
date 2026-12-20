[register: ste-core]
# RT-1: Lab 03 WP-1 return bundle (TPL-16 shell, copied from Lab 01)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat did not start WP-2. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W1-L03-WP1)
"Write the Lab 03 invoice corpus and its ground-truth fields. Do not build the extraction pipeline. The pipeline is WP-2."
Brief sha256 a18bf8170c2d7e2d236ac1343d40281dfb11d9f01f2ffe5bfd1615ce7daff116 matched before the start (CONFIRMED).
Plan sha256 44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2 matched (CONFIRMED).
Base: main at 9abdd24510527e6aaedb0227eda3790bcccb11bd. Branch: gemini/lab03-wp1. Worktree: /workspace/swarm/wt/gemini/lab03-wp1.

## Attempted
| Item | Where |
|---|---|
| Synthetic invoice corpus, 32 invoices | corpus/invoices/INV-001.txt .. INV-032.txt |
| Vendor registry, 8 fictional vendors | corpus/vendor-registry.json |
| Valid date range, 2026-01-01 to 2026-12-31 inclusive | corpus/date-range.json |
| Deterministic generator | corpus/generate_corpus.py |
| Ground truth, schema | tests/ground-truth.json |
| Locked golden subset and its sha256 | tests/golden-subset.json, tests/golden-subset.sha256 |
| Check script, stdlib | tests/check_corpus.py |
| Unit tests, stdlib unittest | tests/test_check_corpus.py |
| Pre-registration form | docs/engineering/wp1-preregistration.md |
| Folder README and .gitignore | README.md, .gitignore |
| This return file | docs/engineering/returns/RT-1-lab03-wp1-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Observed (OBSERVED, run on the shared box, 2026-12-20 CT, from the repo root)
Recorded acceptance run, after the review fixes:

```
$ python3 lab-03-invoice-processing/tests/check_corpus.py
Summary: invoices=32 problems=0
exit=0

$ python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py
Ran 20 tests in 0.856s
OK
exit=0
```


Can-fail proof. The scratch copy is outside the repo.

```
scratch copy: /workspace/swarm/wt/gemini/lab03-wp1-seat/scratch-canfail/lab-03-invoice-processing
$ python3 lab-03-invoice-processing/tests/check_corpus.py --root /workspace/swarm/wt/gemini/lab03-wp1-seat/scratch-canfail/lab-03-invoice-processing   # before change
Summary: invoices=32 problems=0
exit=0
change: INV-003 total in tests/ground-truth.json and in corpus/invoices/INV-003.txt; file_sha256 updated so only the total rule can catch it
INV-003 total 145.88 -> 999.99; text and ground truth changed together; file_sha256 updated
$ python3 lab-03-invoice-processing/tests/check_corpus.py --root /workspace/swarm/wt/gemini/lab03-wp1-seat/scratch-canfail/lab-03-invoice-processing   # after change
FAIL INV-003 validation_mismatch computed=['wrong_total'] expected=[]
Summary: invoices=32 problems=1
exit=1
```


Can-fail variant. Only the ground-truth total of INV-003 changed.

```
INV-003 ground-truth total 145.88 -> 999.99 (invoice text unchanged)
FAIL INV-003 text_mismatch total: text='145.88' gt='999.99'
FAIL INV-003 validation_mismatch computed=['wrong_total'] expected=[]
Summary: invoices=32 problems=2
exit=1
```


Golden subset: tests/golden-subset.json, sha256 5a714542a4ff8adf8d97122a9f3ae3d889d338cb147e97a20d0489e2c890368c. sha256sum -c golden-subset.sha256 gives OK.
Golden ids: INV-001, INV-005, INV-010, INV-015, INV-019 and INV-024 are valid. INV-025 is wrong_total. INV-028 is date_out_of_range.
The generator is deterministic. A rerun gave byte-identical invoices and ground truth (sha256sum -c).

## Counts
32 invoices. 24 valid. 8 failure cases.
| Failure type | Invoice ids |
|---|---|
| wrong_total | INV-025, INV-026 |
| date_out_of_range | INV-027, INV-028 |
| unknown_vendor | INV-029, INV-030 |
| tax_mismatch | INV-031, INV-032 |

Pre-registered predictions: 1 held, 2 held, 3 held (OBSERVED).

## Review passes
- Seat review 1 of the Helium output: added a coverage check (each failure type labels at least one invoice), 2 unit tests, and .gitignore.
- Neon advisor review (gemini-4-neon, default effort): VERDICT NOT CLEAN. 0 BLOCKER, 2 MAJOR, 3 MINOR, 1 NIT.
  - MAJOR 1, malformed input caused a traceback: CONFIRMED by probe. Fixed. The checker now gives a clean FAIL line. A top-level guard exits 2 on an unexpected error.
  - MAJOR 2: an empty golden subset passed. Metadata schema gaps were also reported. CONFIRMED by probe for the empty golden subset, duplicate failure_types, a string inclusive flag and a duplicate vendor id. Fixed.
  - The golden redirect claim was not a bypass before the fix. The .sha256 line check caught it (OBSERVED). The fix also pins the golden file path.
  - MINOR 3, no path containment: fixed. Paths must be relative and inside the lab folder.
  - MINOR 4, non-canonical integers in invoice text: fixed. Line numbers and quantities must match ^[1-9][0-9]*$.
  - MINOR 5, unit test gaps: fixed. 11 unit tests were added.
  - NIT 6, return path base in the pre-registration: fixed.
- Seat review 2 ran after the fixes. The clean check exits 0. 19 of 19 unit tests passed at that point. The can-fail proof exits 1. All 9 probe mutations exit 1 with no traceback. The review found nothing new (OBSERVED).
- Neon advisor review 2 (gemini-4-neon, default effort): fixes 1 to 6 FIXED. VERDICT CLEAN. 1 new MINOR: three early schema returns printed no FAIL line and no summary. The exit code was still 1. CONFIRMED by probe. Fixed. The seat added 1 unit test.
- Seat review 3 ran after that fix. The clean check exits 0. 20 of 20 unit tests pass. The can-fail proof exits 1. The review found nothing new (OBSERVED).

## Scope self-check
Files written in the repo, all under lab-03-invoice-processing/:
.gitignore, README.md, corpus/date-range.json, corpus/generate_corpus.py, corpus/vendor-registry.json, corpus/invoices/INV-001.txt .. INV-032.txt, tests/check_corpus.py, tests/golden-subset.json, tests/golden-subset.sha256, tests/ground-truth.json, tests/test_check_corpus.py, docs/engineering/wp1-preregistration.md, docs/engineering/returns/RT-1-lab03-wp1-return.md.
No file under lab-01-document-assistant/, the root README.md or .github/ changed (CONFIRMED by git status).
Files outside the repo are listed in the final report. Nothing was pushed. No PR was opened.

## Class B decisions (one line each, with default)
- Corpus size: 32 invoices, 24 valid and 8 failure cases. The brief gives no count.
- Invoice format: fixed plain-text layout, one field per line. The brief gives no format.
- Valid date range: calendar year 2026. The brief gives no range.
- Ground-truth values: the values as printed on the invoice, plus expected_validation and expected_failures.
- Golden subset: 8 ids, 6 valid and 2 failure cases of different types.

## Verified
The checks are self-checks. They show that the corpus, the ground truth and the golden subset agree with the rules in code. They do not show that the corpus is hard enough for later packets.

## Not attempted / UNTESTED
- The extraction pipeline (WP-2).
- Any measurement bar or routing threshold. These are Russell's open decision.
- CI on the head. The branch is not pushed. Delivery Engineer pushes.

## Follow-ups
- CodexBot second-reader review of the Handoff Manifest.
- Delivery Engineer push and PR, when Mesh directs it.
- Solutions Architecture gate.

## Spend
See the final report and the cost-ledger row. All cost figures are estimates, not actual charges.
