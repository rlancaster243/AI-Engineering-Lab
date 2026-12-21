[register: ste-core]
# RT-5: Lab 03 WP-5 return bundle, measurement gate (TPL-16 shell, copied from RT-4)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat measured the fake_ocr path. The seat did not build Scope B and did not start WP-6. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L0205-W5-L03-WP5)
"Build the Lab 03 WP-5 measurement gate. Measure per-field accuracy, the routing split, and human-queue precision on the 32 invoices, on the fake_ocr path. Report each measurement with its n and an interval. Prove that each measurement can fail, before any result counts. Set no bar and pick no routing threshold."
Brief sha256 b8f854cb71fafad04ffcb8334e0db3eda400d0da649a760e1b02972b79c9c322 matched before the start (CONFIRMED).
Base: main at dcf0d7a9c12ab2f792ec2d6c566b529997127f94. Branch: gemini/lab03-wp5. Worktree: /workspace/swarm/wt/gemini/lab03-wp5.
Input hashes at the base matched the brief: outputs/wp4-result.json 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b, RT-4 return 78092aaeb5fb476f7174d966f3e1dc54fe754753be7d7ff0ee43d3b780f26ec3 (CONFIRMED).

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, first commit after the base (deliverable 1) | docs/engineering/wp5-preregistration.md |
| Measurement script, a comparison script (deliverable 2) | tests/measure_wp5.py |
| Measurement record, JSON (deliverable 3) | outputs/wp5-measurement.json |
| One deterministic command: python3 lab-03-invoice-processing/tests/measure_wp5.py (deliverable 4) | tests/measure_wp5.py |
| Stdlib unit tests (deliverable 5) | tests/test_wp5_measurement.py |
| Can-fail proofs in scratch copies (deliverable 6) | this file, section "Can-fail proofs" |
| This return file (deliverable 7) | docs/engineering/returns/RT-5-lab03-wp5-return.md |

All paths in the table are relative to lab-03-invoice-processing/.

## Pre-registration timing
- Pre-registration commit: ac463ac5253aca1cdeeb2700a938b79649213d83, committed 2026-12-21 12:58:54 AM CT. Its parent is the base dcf0d7a9 (CONFIRMED by git log). It adds only docs/engineering/wp5-preregistration.md (CONFIRMED by git show).
- The first builder run (gemini-4-helium) started at 12:59:04 AM CT (OBSERVED, seat log).
- The first measurement record outputs/wp5-measurement.json was written at 12:59:49 AM CT (OBSERVED, file birth time). This is the first scored run.
- The pre-registration file did not change after ac463ac5 (CONFIRMED by git diff).

## Commits on gemini/lab03-wp5
| Commit | Time (CT) | Content |
|---|---|---|
| ac463ac5 | 2026-12-21 12:58:54 AM | Pre-registration |
| 27787040 | 2026-12-21 1:00:48 AM | Measurement script, record, unit tests |
| 5aea0f0a | 2026-12-21 1:06:59 AM | Advisor pass 1 fixes: input checks, write errors, signal detection, tests |
| e3105478 | 2026-12-21 1:09:41 AM | Advisor pass 2 fix: the NaN test targets parse-time rejection |
| (this commit) | see git log | This return file |

## Scope self-check: files touched
git diff --name-status against dcf0d7a9:
~~~
A	lab-03-invoice-processing/docs/engineering/returns/RT-5-lab03-wp5-return.md
A	lab-03-invoice-processing/docs/engineering/wp5-preregistration.md
A	lab-03-invoice-processing/outputs/wp5-measurement.json
A	lab-03-invoice-processing/tests/measure_wp5.py
A	lab-03-invoice-processing/tests/test_wp5_measurement.py
~~~
All five files are new. No existing file changed (CONFIRMED). No file outside lab-03-invoice-processing/ changed (CONFIRMED).
Out of scope, as follow-ups: Scope B, other invoice layouts, CI, the root README.md, workflow files, other lab folders, and WP-6 work.
Files outside the repo: the seat folder /workspace/swarm/wt/gemini/lab03-wp5-seat/, the budget log /workspace/swarm/wt/gemini/logs/lab03-wp5.budget.jsonl, the Handoff Manifest under /workspace/handoffs/L0205-W5-L03-WP5/, and one ledger row.
Nothing was pushed. No PR was opened.

## Measurements (OBSERVED on a clean export of e3105478, adapter fake_ocr, n = 32 invoices)
Record: outputs/wp5-measurement.json, sha256 8f4adc138d0d023a872ee293743144488b02652588a47e3844b3b1993049a080.

### Per-field accuracy
| Field | Matches / n | Proportion | 95% Wilson interval |
|---|---|---|---|
| invoice_id | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| vendor_id | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| vendor_name | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| invoice_date | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| currency | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| line_items | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| subtotal | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| tax | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| total | 32 / 32 | 1.000000 | [0.892821, 1.000000] |
| all_fields_match | 32 / 32 | 1.000000 | [0.892821, 1.000000] |

### Routing split
| Route | Count / n | Proportion | 95% Wilson interval |
|---|---|---|---|
| pass | 24 / 32 | 0.750000 | [0.578934, 0.867476] |
| fail | 8 / 32 | 0.250000 | [0.132524, 0.421066] |
| human-review | 0 / 32 | 0.000000 | [0.000000, 0.107179] |

### Routing correctness
| Route | expected_validation pass | expected_validation fail |
|---|---|---|
| pass | 24 | 0 |
| fail | 0 | 8 |
| human-review | 0 | 0 |

Wrong-route invoices: none. Failure-list mismatches: none. Route correct: 32 / 32, 95% Wilson [0.892821, 1.000000].

### Human queue
- Human-queue precision: undefined, n 0. No record is routed to human-review, so the denominator is 0. The value is not 0 and not 1.
- Human-queue recall: undefined, n 0. The ground truth marks no record for review. It holds expected_validation pass or fail only.

### Failure-type counts
| Failure type | Found | Expected | Found and expected | Found, not expected | Expected, not found |
|---|---|---|---|---|---|
| wrong_total | 2 | 2 | 2 | 0 | 0 |
| date_out_of_range | 2 | 2 | 2 | 0 | 0 |
| unknown_vendor | 2 | 2 | 2 | 0 | 0 |
| tax_mismatch | 2 | 2 | 2 | 0 | 0 |

### Comparison, threshold signals, bar
- Comparison: "no comparison". No second path exists on main. Scope B is not built.
- Threshold signals: "no per-invoice routing signal on this path". The WP-4 result holds no per-invoice confidence value.
- "bar": null. "routing_threshold": null. No line in the diff sets a bar, a floor, a threshold, or a latency budget (OBSERVED, grep of added lines).
- No blended score is written.

All predictions in the pre-registration matched the results (OBSERVED).

## Measurement limits (acceptance 14)
- fake_ocr path: the fake OCR returns the invoice text as written. Per-field accuracy measures the extractor on clean text. It does not measure OCR errors.
- The corpus has one fixed invoice layout (FU-L03-W2-2). The results do not show behavior on other layouts.
- Scope B is not built.
- n = 32 is small. The 95% Wilson interval for 32 of 32 runs from 0.892821 to 1.000000.
- Human-queue precision and recall are undefined on this path.

## Can-fail proofs (acceptance 11)
Each proof ran in its own scratch copy of a clean export (git archive) of e3105478. The committed outputs did not change. Script: /workspace/swarm/wt/gemini/lab03-wp5-seat/canfail.sh.

(a) Change one extracted field. Command and output:
~~~
== (a) change one extracted field (INV-001 total) in a scratch WP-4 result ==
$ python3 -c "import json; ... r['total']='0.01' ..."
before '97.20'
after '0.01'
$ python3 tests/measure_wp5.py --result scratch-a.json --out scratch-a-measure.json
field total: 31/32
all_fields_match: 31/32
exit=0
{'invoice_id': 32, 'vendor_id': 32, 'vendor_name': 32, 'invoice_date': 32, 'currency': 32, 'line_items': 32, 'subtotal': 32, 'tax': 32, 'total': 31} all_fields_match 31
rows with total mismatch: ['INV-001']
~~~
Result: total accuracy dropped from 32 to 31. The proof holds (OBSERVED).

(b) Change one route from fail to pass. Command and output:
~~~
== (b) change one route from fail to pass (INV-025) in a scratch WP-4 result ==
before route fail
after route pass
$ python3 tests/measure_wp5.py --result scratch-b.json --out scratch-b-measure.json
routing_split: pass=25 fail=7 human-review=0
wrong_route_invoices: 1
exit=0
confusion_table {"pass": {"pass": 24, "fail": 1}, "fail": {"pass": 0, "fail": 7}, "human-review": {"pass": 0, "fail": 0}}
wrong_route_invoices [{"invoice_id": "INV-025", "route": "pass", "expected_validation": "fail", "expected_failures": ["wrong_total"], "failures": ["wrong_total"]}]
~~~
Result: the confusion table lists INV-025 as wrong. The proof holds (OBSERVED).

(c) Route one invoice to human-review. Command and output:
~~~
== (c) route one invoice (INV-003, expected pass) to human-review in a scratch WP-4 result ==
before route pass
after route human-review
$ python3 tests/measure_wp5.py --result scratch-c.json --out scratch-c-measure.json
routing_split: pass=23 fail=8 human-review=1
human_queue_precision: value=0.0 n=1
exit=0
human_queue_precision {"numerator": 0, "denominator": 1, "n": 1, "value": 0.0, "wilson_95": [0.0, 0.793451]}
~~~
Result: the denominator became 1, and the value is 0.0, not "undefined". The proof holds (OBSERVED).

(d) Wilson function on known inputs. Output:
~~~
k=8 n=10: wilson_95=[0.490162, 0.943318] hand=[0.490162, 0.943318] preregistered=[0.490162, 0.943318] agree=True
k=0 n=32: wilson_95=[0.0, 0.107179] hand=[0.0, 0.107179] preregistered=[0.0, 0.107179] agree=True
k=32 n=32: wilson_95=[0.892821, 1.0] hand=[0.892821, 1.0] preregistered=[0.892821, 1.0] agree=True
k=0 n=0: wilson_95=None expected=None agree=True
invalid (5, 3): ValueError: invalid counts k=5, n=3
invalid (-1, 3): ValueError: invalid counts k=-1, n=3
wilson check: all agree
~~~
Result: the Wilson function agrees with the hand-computed values. The proof holds (OBSERVED).

## Acceptance on a clean export (self-check)
Clean export: git archive of the head into the seat scratch folder. The final run on the head that holds this return file is recorded in the Handoff Manifest.
| Check | Result on e3105478 |
|---|---|
| 1 WP-1 checker | exit 0, invoices=32 problems=0 |
| 2 WP-2 and WP-3 outputs | extracted.json and routed.json byte-identical. run_validation.py: pass=24 fail=8 human-review=0 |
| 3 WP-4 | run_wp4.py exit 0. wp4-result.json byte-identical, sha256 31274e94...f5ab2b. compare_wp4.py: 32 of 32 |
| 4 tests | WP-1 20, WP-2 44, WP-3 24, WP-4 31, WP-5 10, all OK. discover: 129 OK |
| 5 WP-5 command | exit 0. Regenerated record equals the committed record |
| 6 per-field accuracy | nine fields and all_fields_match, each with n and 95% Wilson interval |
| 7 routing | split, confusion table, failure-type counts present |
| 8 human-queue precision | undefined, n 0 |
| 9 bar | "bar": null, "routing_threshold": null. No added line sets a bar |
| 10 two runs | byte-identical, sha256 8f4adc13...a080 |
| 11 can-fail | (a), (b), (c), (d) hold |
| 12 ground truth | no src/*.py file names ground-truth or ground_truth (9 files scanned) |
| 13 protected files | protected paths changed: 0 |
| 14 limits | recorded in the record and in this file |

Clean checkout rule: no acceptance check reads an untracked file. The export has no fixtures/images/ folder (OBSERVED).

## Ground-truth reads (acceptance 12)
The extractor, the validator, and the router live in src/. A grep of all 9 src/*.py files for ground-truth and ground_truth finds no match. The measurement script tests/measure_wp5.py reads the ground truth. It is a comparison script. corpus/generate_corpus.py also names the ground truth, because it writes it in WP-1. See WP4-INFO-3.

## Deviations
- WP5-DEV-1: after the first scored run, advisor fixes changed tests/measure_wp5.py and tests/test_wp5_measurement.py. The changes add input checks, write-error handling, signal detection limits, and tests. They do not change a measurement. Before: record sha256 8f4adc138d0d023a872ee293743144488b02652588a47e3844b3b1993049a080 at 27787040. After: the same sha256 at 5aea0f0a and e3105478 (CONFIRMED by rerun and cmp). No src/ file changed after the first scored run.
- No other deviation.

## Carried follow-ups
| Id | WP-5 action | Status |
|---|---|---|
| FU-L03-W2-2 | Recorded the limit: one fixed layout, and real OCR output is untested. No layout was added. | Open, carried |
| FU-L03-W2-4 | Nothing. CI does not run the Lab 03 checks. A CI change needs Russell's approval. | Open, carried |
| FU-L03-W2-1 | Record only. The ledger row uses meter_bucket api_usd_est. Each cost figure is labeled an estimate. | Recorded |
| WP4-DEV-1 | Record only. The scan allow list adds run_wp4.py. WP-5 did not change the scan. | Recorded |
| WP4-DEV-2 | Record only. The WP-4 pre-registration names read_invoice(path). The code gives fake_ocr_adapter(path). | Recorded |
| WP4-INFO-2 | Carried. The scan reads literal text in top-level src/*.py files only. WP-5 did not change src/. | Open, carried |
| WP4-INFO-3 | Record only. The measurement script is a comparison script in tests/. Other test files and the WP-1 checker also read the ground truth. | Recorded |

## Advisor review
gemini-4-neon reviewed the diff in 3 passes. Pass 1 found 4 items. A ground-truth invoice without a required field was not rejected. An unwritable --out path crashed. NaN was accepted. Some tests were weak. Pass 2 found 1 item: the NaN test did not target parse-time rejection. Pass 3 on e3105478 found no new findings. The Neon effort is the harness default, because the harness has no effort setting (OBSERVED).

## Class B decisions (one line each)
- The measurement script reads the committed WP-4 result. It does not rerun the pipeline.
- A human-review route counts as not correct, because it never equals expected_validation.
- Human-queue recall treats expected_route "human-review" or a review label as a review mark. The ground truth has neither.

## Not attempted / UNTESTED
- Scope B: a real OCR or structured-output adapter.
- Other invoice layouts.
- Any measurement bar or routing threshold. These are Russell's open decision.
- CI on the head. The branch is not pushed.

## Follow-ups
- CodexBot second-reader review of the Handoff Manifest. The seat did not send the manifest.
- Delivery Engineer push and PR, when Mesh directs it.
- Solutions Architecture gate on a clean export of the head.
- Russell: the measurement bars, the routing threshold, and the Scope B dependency pick.

## Spend
See the Handoff Manifest and the cost-ledger row. All cost figures are estimates, not actual charges.

## Verdict
HELD, pending the CodexBot second read and the Solutions Architecture gate.
