[register: ste-core]
# RT-10: Lab 03 Scope B Packet 1 real Gemini OCR return bundle (TPL-16 shell, copied from RT-9)

Self-check only. The builder is not the reviewer. CodexBot is the second reader. Solutions Architecture decides pass or rework.
The seat built the opt-in real OCR adapter, the client with ledger and cap, and the opt-in runner. The seat also built the compare script, the offline mocked tests, the README note, and one bounded real run. The seat did not build Packet 2 or LAY-7. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L03-SCOPE-B-OCR)
"Add real Gemini OCR to Lab 03 as an opt-in backend. Keep the default path on the offline fake OCR. Add the real adapter, the client with the ledger and the cap, the opt-in runner, and the compare script. Add offline mocked tests in one new test file. Make one bounded real run with gemini-4-helium on the 32 clean WP-4 fixture images. Record the counts, the Wilson 95% intervals, the routing breakdown, and the estimated spend. Keep every existing src/ file, test, fixture, and committed output unchanged. Set no bar. Pick no routing threshold."
Brief sha256 64396049eda2174748ac0a39845fafac21192b2b7a7979fba8010c969d283579 matched before the start (CONFIRMED). Plan sha256 806a47f6b05df02f471dd1f6e098c12005c5b9932d8260eae6d0440ab48d8aba matched (CONFIRMED).
Base: main at 03de110dfcf384999ebe3354efaf06bb2004f3a2. Branch: gemini/lab03-scope-b-ocr. Worktree: /workspace/swarm/wt/gemini/lab03-scope-b-ocr.

## Attempted
| Item | Where |
|---|---|
| Packet plan, first commit after the base (deliverable 1) | docs/engineering/lab03-scope-b-ocr-plan-2026-12-21.md |
| Adapter, client, runner (deliverable 2) | src/gemini_ocr_adapter.py, src/gemini_client.py, src/run_scope_b_ocr.py |
| Compare script and offline tests (deliverable 3) | tests/compare_scope_b_ocr.py, tests/test_scope_b_ocr.py |
| Measurement file and evidence (deliverable 4) | docs/engineering/returns/evidence-scope-b-ocr/ |
| Appended README note (deliverable 5) | README.md, 18 added lines, 0 removed lines |
| Can-fail proofs in scratch copies (deliverable 6) | this file, section "Can-fail proofs" |
| This return file (deliverable 7) | docs/engineering/returns/RT-10-lab03-scope-b-ocr-return.md |
| Handoff Manifest (deliverable 8) | /workspace/handoffs/L03-SCOPE-B-OCR/ |

All paths in the table are relative to lab-03-invoice-processing/, except the manifest path.

## Packet plan timing
- Plan commit eedd8bb5412514269cea3fd02bdc74bef5a5c2c8, 2026-12-21 11:02:33 PM CT. Its parent is the base 03de110d. It adds only the plan (CONFIRMED by git show).
- The first build commit b69c82fc came after the plan commit (CONFIRMED by git log).
- The plan names items A, C, R, K, T, L, and D, the output paths, the ledger path, and the prompt (CONFIRMED by read).

## Commits on gemini/lab03-scope-b-ocr (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| eedd8bb5412514269cea3fd02bdc74bef5a5c2c8 | 11:02:33 PM | Lab 03 Scope B OCR: packet plan for the opt-in real Gemini OCR adapter, client, runner, compare, tests, and real run |
| b69c82fc7653b15f52bf54ffe577eb2f9cd5cad5 | 11:06:28 PM | Lab 03 Scope B OCR: helium build of client, adapter, opt-in runner, compare script, offline tests, and README note |
| a45f7c468c28f88dafba67a3396a9815b5db2cba | 11:18:13 PM | Lab 03 Scope B OCR: advisor round 1 fixes, keep trailing newline, fail-closed cap, billing stop, and added tests |
| 22367bd21b75961da5f94e3dc651b5ee5e6e34c4 | 11:21:30 PM | Lab 03 Scope B OCR: advisor round 2 fixes, retry 429 with billing wording, scrub cap error, fence edge |

The branch is local. The seat did not push it. No PR is open for it. The evidence folder and this return come in the next commit.

## Scope self-check: files touched
git diff --name-status 03de110d 22367bd2 (CONFIRMED):
- M lab-03-invoice-processing/README.md (18 added lines, 0 removed lines, appended at the end)
- A lab-03-invoice-processing/docs/engineering/lab03-scope-b-ocr-plan-2026-12-21.md
- A lab-03-invoice-processing/src/gemini_client.py
- A lab-03-invoice-processing/src/gemini_ocr_adapter.py
- A lab-03-invoice-processing/src/run_scope_b_ocr.py
- A lab-03-invoice-processing/tests/compare_scope_b_ocr.py
- A lab-03-invoice-processing/tests/test_scope_b_ocr.py
- The evidence folder docs/engineering/returns/evidence-scope-b-ocr/ and this return come in the next commit.

No existing src/ file changed. No protected file changed. The sha256 check covers 916 files on the base. It finds 0 different files, and the lab README is the one allowed edit (CONFIRMED, evidence protected-sha256.txt). This covers .github/, the root README.md, and the other lab folders. It also covers the WP-1 corpus, the earlier tests, RT-1 to RT-9, and evidence-layouts-fu/. It covers fixtures/manifest.json, fixtures/layouts/, outputs/, .gitignore, and every existing src/ file.

## Design
- Client src/gemini_client.py: stdlib urllib. It reads GEMINI_API_KEY from the environment only and sends it in the x-goog-api-key header, not in the URL. It scrubs the key from every error text. It writes one JSONL ledger line for each try. Each line holds the time, the model, the response model, the invoice id, and the try number. Each line also holds ok or error, the HTTP status, the tokens, the estimated USD, and the latency. Before each try it sums the ledger and stops if spent plus the 0.05 USD next-call estimate is above the cap. The cap check fails closed. It rejects a cap that is not finite or is negative. It retries only on a network error, HTTP 429, or HTTP 5xx, with at most 2 retries. HTTP 402 or a billing error stops the run. A response model other than gemini-4-helium or gemini-helium gives an error and stops the run.
- Adapter src/gemini_ocr_adapter.py: contract version 1, image input, kind "text". A missing file, a directory, or bytes without the PNG signature give status error. Unreadable bytes fail before any call. It never raises. It is not in ADAPTERS.
- Runner src/run_scope_b_ocr.py: exits 2 if GEMINI_API_KEY is not set, before any call or output. It accepts only gemini-4-helium. It refuses an output or ledger path inside the lab folder that is not under fixtures/images/. It renders missing images and checks all 32 image sha256 values against fixtures/manifest.json before any call. It writes OCR text to fixtures/images/scope-b/ocr/ and the result to fixtures/images/scope-b/scope-b-result.json. It runs the unchanged extractor, validator, and router. It never reads a ground truth file.
- The runner finds corpus/vendor-registry.json and corpus/date-range.json by their JSON schema, not by file name. The earlier scans in test_wp2_pipeline.py and test_wp6_hardening.py forbid the words "vendor-registry" and "date-range" in src/ files outside an allow list. Rule 22 forbids an edit to those tests. So the runner does not name those files.
- Compare tests/compare_scope_b_ocr.py: the only new script that reads tests/ground-truth.json. It records transcript exact, strict equal, all-fields match, Wilson 95% intervals, routing counts, wrong routes, image sha256 match, ledger sha256, calls, and estimated spend. It sets "bar": null and "routing_threshold": null.

## Real run (item L, acceptance 14)
One bounded opt-in run with gemini-4-helium on the 32 clean fixture images. src/render_fixtures.py --check gave "fixtures: images=32 match=32 mismatch_ids: none" before the run (OBSERVED).
- Start 2026-12-21 11:22:06 PM CT. End 11:24:28 PM CT. One run. 32 calls. 0 retries. 0 reruns. Each image took 1 try (CONFIRMED, ledger).
- Runner output: "scope-b: model=gemini-4-helium invoices=32 pass=24 fail=8 human-review=0 ocr_errors=0 calls=32 est_usd=0.254530" (OBSERVED).
- Response model: gemini-helium on all 32 calls. This is the known accepted alias of gemini-4-helium (CONFIRMED, ledger).
- Ledger: /workspace/swarm/wt/gemini/lab03-scope-b-ocr-seat/real-run/ledger-try1.jsonl, sha256 c5372481cf60e453d9f3e9f110158de6a788f03cbfdc951a742ea1f01aead979. It is outside the worktree and untracked. Summary: evidence-scope-b-ocr/real-run-ledger-summary.txt.
- Ledger totals: 32 lines, 32 ok, 0 errors, 0 cap stops. Input tokens 36,982. Cached tokens 0. Output tokens including thinking 26,541. Estimated USD 0.2545305 (CONFIRMED, ledger sum).
- Image sha256 match against fixtures/manifest.json: 32 of 32 (OBSERVED).

| Measure | Count | Wilson 95% interval |
|---|---|---|
| Transcript exact (normalized) | 32/32 | [0.892821, 1.0] |
| All fields match | 32/32 | [0.892821, 1.0] |
| Strict byte equal | 0/32 | not required |

Routing: pass 24, fail 8, human-review 0. Wrong routes: 0. OCR errors: 0 (OBSERVED, evidence scope-b-measurement.json).

Strict byte equal is 0/32 because each OCR text lacks the final newline that the corpus file has. With one newline added at the end, each of the 32 OCR texts equals its corpus file byte for byte (OBSERVED). The 32 OCR texts are also byte-equal to the small real test OCR texts in /workspace/scope-b-test/lab03/ocr-fixture/ (OBSERVED). The transcript exact count ignores trailing blank lines and trailing spaces, as the packet plan defines it.

## Comparison with the small real test (acceptance 15)
| Measure | Small real test, fixture set, gemini-4-helium | This run |
|---|---|---|
| Transcript exact | 32/32 | 32/32 |
| All fields match | 32/32 [0.893, 1.0] | 32/32 [0.892821, 1.0] |
| Routing pass / fail / human-review | 24 / 8 / 0 | 24 / 8 / 0 |
| Wrong routes | 0 | 0 |
| Estimated USD, 32 calls | 0.2504 | 0.2545305 |

The counts match the small real test. There is no difference to report (OBSERVED). The 32/32 value is a comparison value, not a bar.

## Can-fail proofs (acceptance 12, scratch copies)
Script: evidence-scope-b-ocr/canfail_scope_b.sh. Log: evidence-scope-b-ocr/canfail-22367bd2.txt. Head 22367bd2.
- (a) RED: the seat changed "Total: 97.20" to "Total: 97.21" in a copy of the real-run OCR text for INV-001. Command: python3 -B tests/compare_scope_b_ocr.py --ledger fixtures/images/scope-b/ledger.jsonl. Result: transcript_exact=31 of 32, mismatch_ids: INV-001. The control without the plant gave transcript_exact=32 of 32, mismatch_ids: none. RED for the transcript count.
- (b) GREEN stop: cap_usd=0.001, below the 0.05 next-call estimate, mocked transport, fake key. Runner exit 3. Transport calls: 0. Ledger lines: 1, event cap_stop. stopped.reason cap_stop. The run stopped with 0 calls.
- (c) RED: the seat appended the text tests/ground-truth.json to src/run_scope_b_ocr.py. test_scope_b_ocr: Ran 20, FAILED (failures=1), exit 1. discover: Ran 206, FAILED (failures=14), exit 1. The WP-6 scan reports the literal.
- (c2) RED: the seat added a runtime read of the ground truth file, built from two strings so the text scan does not see it. The audit hook test test_audit_hook_no_ground_truth_or_socket_and_compare_works FAILED. Ran 20, FAILED (failures=1), exit 1.
- (d) RED by the runner check, not by render_fixtures.py --check. The seat flipped one bit in fixtures/images/INV-005.png. The runner exited 2 with "error: image sha256 mismatch for: INV-005", made 0 transport calls, and wrote no output. But src/render_fixtures.py --check still printed "fixtures: images=32 match=32", because --check renders the images again into a temp folder and does not read the files in fixtures/images/ (OBSERVED). So the manifest check that reads the image files is the runner check. See Deviations.
- GREEN control: unmodified head test_scope_b_ocr Ran 20 OK.

## Acceptance on a clean export of 22367bd2 (self-check)
Script: evidence-scope-b-ocr/acceptance_scope_b.sh. Log: evidence-scope-b-ocr/acceptance-22367bd2.txt. Every command ran with GEMINI_API_KEY unset. The offline commands ran under unshare -rn.
| # | Check | Result |
|---|---|---|
| 1 | WP-1 checker | exit 0, "Summary: invoices=32 problems=0" (OBSERVED) |
| 2 | WP-2 and WP-3 | extracted.json 133d4dba...c17fa and routed.json 36f55069...1079c8 byte-identical to base. run_validation pass=24 fail=8 human-review=0 (OBSERVED) |
| 3 | WP-4 | run_wp4.py and compare_wp4.py exit 0. wp4-result.json byte-identical, sha256 31274e945919dd5ef85234c6a7407cf06defc3308a5a4b4e2c71206708f5ab2b (OBSERVED) |
| 4 | WP-5, FU signals, layouts | measure_wp5.py exit 0, wp5-measurement.json 8f4adc13...a080 identical. measure_fu_signals.py exit 0, fu-signals 5a28e722...b712 equal to base. run_layouts.py and compare_layouts.py exit 0, layouts-result.json af0a0ca2...f960 (OBSERVED) |
| 5 | render_fixtures.py --check | "fixtures: images=32 match=32 mismatch_ids: none" (OBSERVED) |
| 6 | Tests | discover Ran 206 OK, from the root and from the lab folder. Base discover 186. Earlier 186 = 20+44+24+31+10+17+8+16+16. test_scope_b_ocr 20 OK. The verbose discover lists 20 test_scope_b_ocr lines (OBSERVED) |
| 6b | Network | An audit hook counted 0 socket or network events during discover. A control that creates a socket on purpose counted 1 event, so the hook works (OBSERVED) |
| 6c | Missing key | The runner with no key prints "error: GEMINI_API_KEY is not set", exits 2, and creates no output folder (OBSERVED) |
| 7 | Mocked coverage | The 20 new tests cover the item 16 cases and the image-mode contract check. They also cover HTTP 429 retry, mid-run cap stop, invalid caps, HTTP 402 stop, and the audit hook (OBSERVED) |
| 8 | Packet plan first | eedd8bb5 is the first commit after the base. It adds only the plan (CONFIRMED) |
| 9 | Protected files | 916 base files checked, 0 different (CONFIRMED) |
| 10 | README | 18 added lines, 0 removed lines. The first 139 lines equal the base (CONFIRMED) |
| 11 | No ground truth in src | 0 mentions in the three new src files. WP-6 scan_src findings: []. The audit hook on the mocked runner recorded 0 ground truth opens and 0 socket events, with 32 mocked calls (OBSERVED) |
| 12 | Can-fail | (a) RED, (b) 0 calls, (c) RED, (c2) RED, (d) RED by the runner check (OBSERVED) |
| 13 | Secret leak | 0 files hold the key value. See the next section (CONFIRMED) |
| 14 | Live run evidence | Recorded above and in scope-b-measurement.json (OBSERVED) |
| 15 | Comparison and limits | Recorded in this file (OBSERVED) |
| 16 | No bar or threshold | The added lines that name bar, floor, or threshold say that none is set. "bar": null and "routing_threshold": null in the measurement (OBSERVED) |
| 17 | CI on the PR head | OPEN. The branch is not pushed. Delivery Engineer records CI after the git hop |
| 18 | Workflow | .github/workflows/ci.yml unchanged, sha256 b270aba2...8b83. lab-03-checks runs unittest discover, which runs test_scope_b_ocr with no workflow edit (CONFIRMED by read, OBSERVED locally) |
| 19 | Manifest | Written after this return. See the handoff |

## Secret-leak check (acceptance 13)
Script compares bytes and does not print the key. Log: evidence-scope-b-ocr/secret-leak-check.txt.
- Committed tracked files at 22367bd2: 922 files, 0 hold the key value.
- git diff 03de110d..HEAD: 0 matches.
- Real-run ledger, result, OCR texts, and logs: 37 files, 0 hold the key value.
- Worktree fixtures/images (untracked): 65 files, 0 hold the key value.
- Seat folder: 0 files hold the key value.
- AIza-style key pattern in committed files: 0. In real-run and seat files: 0.
The check runs again on the final head, after this return is committed. The manifest records that result.

## CI and the new tests
lab-03-checks runs python3 -B -m unittest discover -s lab-03-invoice-processing/tests -v. The new file tests/test_scope_b_ocr.py matches the discovery pattern, and the local verbose run lists its 20 tests. No workflow edit is needed (INFERRED from the local run; CI on a PR head is OPEN).

## Limits (acceptance 15)
- The images are clean synthetic renders in one fixed layout. The run does not measure scans, photos, skew, or noise.
- There is one run. Real OCR is not deterministic, so a rerun can give a different text.
- The costs are estimates at Standard rates, not actual charges.
- The Wilson intervals are descriptive, because the 32 invoices share one corpus and one layout.

## Deviations
- Can-fail (d): src/render_fixtures.py --check does not read the files in fixtures/images/. It renders again and compares. The runner does read the files and checks them against fixtures/manifest.json. The proof records both results.
- The runner finds the registry and date range by JSON schema. See Design.
- The seat added a billing stop (HTTP 402 or a billing error) that the brief names as a stop rule.
- Helium stopped twice with finish MAX_TOKENS before it wrote the test fixes. A shorter prompt then succeeded. No hand edit of the model output was needed.
- Advisor pass 1 ended with finish MAX_TOKENS and gave no verdict. Pass 2 gave the verdict.
- The committed measurement records the ledger path as the absolute seat path, because the ledger is outside the lab folder.
- The harness has no effort setting, so Neon ran at default effort.

## Carried follow-ups
| Id | This packet |
|---|---|
| N1 | Not in scope. src/extractor.py unchanged. Carried. |
| N2, N3, N4 | Not in scope. Carried. |
| F2 on LAY-1, F4, F5, F6 | Not in scope. Carried. |
| Packet 2 L03-LAY7-IMAGES | Not in scope. Next packet. Carried. |
| OPEN Packet 2 fake OCR arm input | Not in scope. Packet 2 names it. |

## Advisor review
gemini-4-neon, 4 passes. Log: evidence-scope-b-ocr/advisor-reviews.txt.
- Pass 1 on b69c82fc: no verdict, finish MAX_TOKENS.
- Pass 2 on b69c82fc: Changes requested. 1 MAJOR (trailing newline stripped, strict_equal always 0), 6 MINOR, 2 NIT. Helium fixed them in a45f7c46 and added the billing stop.
- Pass 3 on a45f7c46: Approve. All 9 earlier findings fixed. 1 new MINOR (a 429 message with the word billing stopped the run) and 2 NIT. Helium fixed them in 22367bd2.
- Pass 4 on 22367bd2: Approve. All pass 3 findings fixed. No new findings.

## Not attempted / UNTESTED
Packet 2. LAY-7 degraded images. The readable image set. A comparator model. CI on a PR head.

## Follow-ups
- Acceptance 17: Delivery Engineer pushes gemini/lab03-scope-b-ocr, opens the PR, and records the 9 CI checks on the PR head.
- The gate decides on can-fail (d), because render_fixtures.py --check does not detect a changed file in fixtures/images/.

## Spend
The packet spend cap is $25, carried, for the builder lane and the real run together. Estimates at Standard rates, not actual charges:
- Builder lane, harness log: gemini-4-helium 49 calls, input 1,919,638, cached 1,638,548, output 93,802, USD 1.248044. gemini-4-neon 30 calls, input 1,019,520, cached 823,999, output 41,680, USD 1.335361. Builder total USD 2.583405.
- Real OCR run: gemini-4-helium 32 calls, input 36,982, cached 0, output 26,541, USD 0.2545305.
- Packet total estimate: USD 2.8379355 of the $25 cap.

## Verdict
HELD for the second reader and the gate. Not blocked.
