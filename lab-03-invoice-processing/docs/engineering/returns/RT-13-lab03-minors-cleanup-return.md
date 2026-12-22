[register: ste-core]
# RT-13: Lab 03 MINOR cleanup return bundle (TPL-16 shell, copied from RT-12)

Self-check only. The builder is not the reviewer. CodexBot is the second reader.
Solutions Architecture decides pass or rework.
This packet fixes 10 logged MINOR follow-ups from PR 45 and PR 46.
Verdict of this return: HELD. Mesh settled the CB-1 conflict with C3 option (a). See "CB-1 conflict and Mesh decision C3".
Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L03-MINORS-CLEANUP)
"Fix the 10 logged 3-yellow MINOR follow-ups from PR 45 and PR 46 in one small Lab 03 packet. Five items harden the LAY-7 and ledger path (F1-A, CB-1, R-A, G-A, K-A). Five items close post-Subtotal: gaps in the layout path (LAY-5, O2a, O2b, O2c, N1-FU-09). Add one new test file. Keep every committed fixture, output, and earlier test unchanged. Set no bar. Pick no routing threshold."

Brief sha256 `607632e32196dc3c7569338645b250b33c9bc12662b74a78cd560b2aaf2c4c51` matched before the start (CONFIRMED).
Updated brief after the C3 decision: sha256 `e1c02b55dc67bdd15462d25e4f90ac24a351e05d73adbbb1d0d6a838365bf1da` matched before the C3 follow-up (CONFIRMED).
The six finding source hashes matched (CONFIRMED).
Base: `main` at `3f6a391e979acf62541d1c48e1ca61a1f541724d`.
Branch: `gemini/lab03-minors-cleanup`. Worktree: `/workspace/swarm/wt/gemini/lab03-minors-cleanup`.

## Attempted
| Item | Where |
|---|---|
| Packet plan, first commit after the base | `docs/engineering/plans/lab03-minors-cleanup-plan-2026-12-22.md` |
| Code changes | `src/gemini_client.py`, `src/run_scope_b_ocr.py`, `src/render_lay7_images.py`, `src/layout_adapter.py`, `src/extractor.py`, `tests/compare_lay7_images.py` |
| C1 option (a), test_13 only | `tests/test_n1_fu.py` |
| C3 option (a), two CB-1 subtests only | `tests/test_lay7_images.py` |
| New test file | `tests/test_minors_cleanup.py` |
| Can-fail proofs in scratch copies | `evidence-minors-cleanup/can-fail-proofs.txt` |
| This return and evidence | `docs/engineering/returns/RT-13-lab03-minors-cleanup-return.md`, `evidence-minors-cleanup/` |
| Handoff Manifest | `/workspace/handoffs/L03-MINORS-CLEANUP/` |
| Cost-ledger row | `/workspace/telemetry/cost-ledger.jsonl` |

## Commits on gemini/lab03-minors-cleanup (before this return)
| Commit | Time (CT) | Content |
|---|---|---|
| `f334036d00b530641fcfa4cba0cd7764771f1aed` | 2026-12-22 10:08:04 AM CT | Packet plan only. Parent is the base `3f6a391e`. |
| `60c579ff992fb9cd9e931082ad02bf66cb6100e8` | 2026-12-22 10:34:10 AM CT | Helium build of the 10 items and the new tests. |
| `758c94eccd51f51abf198a541948ac16aa220260` | 2026-12-22 10:47:12 AM CT | Advisor fixes: CB-1 content rule and O2c malformed rewrite. |
| `31946d2edf06d8396b5438d37615a691c59a264c` | 2026-12-22 11:07:09 AM CT | First RT-13 return and evidence. Verdict BLOCKED. |
| `82223229b4ec2c23b39fe1ed0c4ee0280d248947` | 2026-12-22 11:26:47 AM CT | C3 option (a): two CB-1 subtests in `tests/test_lay7_images.py` assert unchanged ledger bytes. |

This RT-13 update commit comes after `82223229`. Log: `evidence-minors-cleanup/commit-order.txt`.

## Scope self-check: files touched
Against the base, before this return: the packet plan, the 5 allowlisted `src/` files, `tests/compare_lay7_images.py`, `tests/test_minors_cleanup.py`, `tests/test_n1_fu.py`, and `tests/test_lay7_images.py`.
In `tests/test_lay7_images.py`, only 3 lines were added, inside `test_damaged_ledgers_fail_closed_and_record_refusal`. They make the `invalid_utf8` and `non_dict_json` subtests assert `raw_after == payload` (CONFIRMED by `git diff`, `evidence-minors-cleanup/c3-diff.patch`).
In `tests/test_n1_fu.py`, only `test_13` changed: the name and the route assertion, from `human-review` to `fail` (CONFIRMED by `git diff`).
This return adds `RT-13-lab03-minors-cleanup-return.md` and `evidence-minors-cleanup/`.
No new `src/` file. No README, `.gitignore`, workflow, fixture, output, or earlier return changed (CONFIRMED by sha256, `evidence-minors-cleanup/protected-sha256.txt`).
List: `evidence-minors-cleanup/files-touched.txt`.

## Mesh decisions on C1, C2, and C3
- C1: option (a). `test_13` in `tests/test_n1_fu.py` now asserts `fail`. No other test in that file changed.
- C2: option (a). The R-A guard refuses `fixtures/images`, `fixtures/images/lay7`, `fixtures/images/scope-b`, and paths inside `fixtures/images/lay7`. The other LAY-7 run folders still run.
- C3: option (a). Keep the CB-1 content rule. In `tests/test_lay7_images.py`, edit only `invalid_utf8` and `non_dict_json` inside `test_damaged_ledgers_fail_closed_and_record_refusal`. These two subtests assert unchanged bytes, `ledger_damaged` True, and 0 calls. The other 9 subtests stay unchanged.

## Rules recorded in the packet plan
- CB-1 file rule: a file that is not valid UTF-8 is not a ledger. A UTF-8 file is not JSONL when no non-empty line is a JSON object and no non-empty line starts with `{`. Both cases refuse with `ledger_damaged` and 0 calls, and the client does not append. A damaged JSONL ledger has at least one JSON object line, or a truncated row that starts with `{`. It still gets the `ledger_damaged` row. An unreadable path keeps the base append try.
- R-A guard: in LAY-7 mode only, the runner resolves `--out-dir`. It refuses the four protected targets inside the lab folder with exit 2, 0 calls, and no file.
- K-A re-extraction path: the compare calls `extractor.extract(ocr_text, image_id)`, the same call as the LAY-7 runner. It compares the result with the stored `extracted` record.
- Item row rule: see the plan. In the extractor, a later non-label line with `|` is an item row.
- LAY-3 item row rule: a later row is an item row in three cases. First, it has 2 or more columns, split on 2 or more spaces, and a positive integer first column. Second, it has 5 such columns, and one column is a money value. Third, its single-space tokens start with a positive integer and end with two money values.

## Item results, base and head
Probes: the Mesh scripts in `/workspace/labs-02-05/review/om100-minors-probes/`. Logs: `evidence-minors-cleanup/probe_*-base.txt` and `probe_*-head.txt`. OBSERVED on clean exports, under `unshare -rn`, with `GEMINI_API_KEY` unset.

| Id | Base | Head |
|---|---|---|
| F1-A | Duplicate `estimated_usd` key: 1 mocked call. Duplicate other key: 1 mocked call. | Both refuse with `ledger_damaged`, 0 calls. A valid ledger still runs 1 call. |
| CB-1 | PNG bytes: file grows 520 to 969. Plain text: file grows 25 to 450. | PNG bytes: 520 to 520, no append. Plain text: 25 to 25, no append. JSON array line: no append. Malformed JSON and truncated row: the `ledger_damaged` row is appended. |
| R-A | `fixtures/images`, `fixtures/images/lay7`, `fixtures/images/scope-b`: exit 0, 96 calls, new files. | Each exits 2, 0 calls, 0 new files. `lay7-run` and `lay7-safe`: exit 0, 96 calls. |
| G-A | Symlinked `lay7` folder: write exit 0, 96 PNGs in the target. Manifest edits: `--check` exit 0. | Symlink: write exit 1, 0 PNGs in the target. `--check-disk` exit 1. Changed variant, params, packet, image_file, or duplicate file_name: `--check` and `--check-disk` exit 1. |
| K-A | Edited, removed OCR text, or changed recorded hash: compare exit 0. | Edited OCR text, removed OCR text, changed recorded hash, and edited stored extraction: compare exit 2. Intact run: exit 0. |
| LAY-5 | `$30.00` row after `Subtotal:` on LAY-5-INV-005: 4 items, `human-review`. | 4 items, `fail`. |
| O2a, O2b, O2c | Each malformed LAY-3 row after `Subtotal:`: 3 items, `pass`. | Each: 4 items, `human-review`. |
| N1-FU-09 | No-space pipe row after `Subtotal:`: dropped, `pass`, on LAY-1, LAY-3, and WP-1. | Kept as a malformed item, `human-review`, on LAY-1, LAY-3, and WP-1. |
| Controls | Valid LAY-3 row after `Subtotal:`: 4 items, `fail`. Note: `pass`. F3 LAY-3: 3 items, `human-review`. | Same as the base. |

## CB-1 conflict and Mesh decision C3
The earlier test `test_damaged_ledgers_fail_closed_and_record_refusal` in `tests/test_lay7_images.py` writes 11 damaged payloads to `ledger.jsonl`. It asserted that `generate()` appends a `ledger_damaged` row for each payload.
Two payloads conflicted with CB-1:
- `invalid_utf8`: CB-1 item 3 says do not append to a file that is not valid UTF-8.
- `non_dict_json` (`[1, 2, 3]`): CB-1 item 4 says a file is not JSONL when no non-empty line is a JSON object. Do not append.
On `31946d2e`, `unittest discover` ran 251 tests with 2 errors, both in that earlier test (CONFIRMED).
Mesh then decided C3 option (a). The seat kept the CB-1 content rule and changed no `src/` file.
`gemini-4-helium` added 3 lines in that test. For `invalid_utf8` and `non_dict_json`, the test asserts `raw_after == payload` and goes to the next subtest. The lines before still assert 0 calls and `ledger_damaged` True for every subtest. The other 9 subtests still assert the appended row.
`gemini-4-neon` reviewed the diff: 0 findings, VERDICT CLEAN. Log: `evidence-minors-cleanup/c3-neon-final.txt`.

## Offline acceptance checks
Clean `git archive` exports of the base and of `82223229`, under `unshare -rn`, with `GEMINI_API_KEY` unset. Log: `evidence-minors-cleanup/offline-acceptance.txt`.

| # | Check | Result |
|---|---|---|
| 1 | `unittest discover` | Base: 242 tests, OK. Head: 251 tests, OK, 0 errors and 0 failures. CONFIRMED. |
| 2 | `check_corpus.py` | `Summary: invoices=32 problems=0`, exit 0. CONFIRMED. |
| 3 | `outputs/` and `fixtures/` | 6 output files and 30 fixture files byte-identical to the base. CONFIRMED. |
| 4 | LAY-7 renders | `--check` 96/96. `--check-disk` 96/96 in a scratch copy. `render_fixtures.py --check` 32/32. CONFIRMED. |
| 5-12 | Item checks | See the item table. CONFIRMED by probe. |
| 13 | Can-fail | See below. CONFIRMED. |
| 14 | First commit | Adds only the packet plan. CONFIRMED. |
| 15 | Changed paths | Only allowlisted paths, with `tests/test_lay7_images.py` allowed only for the two C3(a) subtests and `tests/test_n1_fu.py` only for `test_13` under C1(a). 968 protected base files unchanged. CONFIRMED. |
| 16 | Secret scan and Rule 23 | 0 exact key matches and 0 AIza pattern matches in 1008 committed files and in the diff. 0 `ground-truth` or `ground_truth` strings in `src/*.py`. CONFIRMED. |
| 17 | No bar or threshold | The only added line with these words says the plan sets no bar. CONFIRMED. |
| 18 | CI | OPEN. The branch is not pushed, so no CI ran. |
| 19 | Manifest | See the handoff folder. |
| 20 | Cost ledger | Two rows, labeled estimate. The second row is the C3 follow-up. |

WP-2 to WP-5, fu-signals, and the layouts runner and compare exit 0 on the head. `run_validation` gives `pass=24 fail=8 human-review=0`.

## Can-fail proofs
Log: `evidence-minors-cleanup/can-fail-proofs.txt`.
- (a) The head `tests/test_minors_cleanup.py` in a scratch copy of the base: 9 tests, 7 failures and 1 error. Each of the 8 item tests is RED. The non-regression test passes on the base. The head `test_13` is RED on the base.
- (b) The head: 9 tests, OK.
- (c) The seat reverted each fixed file to the base, one at a time, in a scratch copy of the head. The files are `gemini_client.py`, `run_scope_b_ocr.py`, `render_lay7_images.py`, `compare_lay7_images.py`, `layout_adapter.py`, and `extractor.py`. Each revert turns the related tests RED.
- (d) The suffix-rule `gemini_client.py` from `60c579ff` turns the CB-1 test RED.

## Advisor review
`gemini-4-neon`. Round 1 on `60c579ff`: 1 BLOCKER (CB-1 suffix rule), 1 MAJOR (O2c rewrite), 3 MINOR test gaps, 1 NIT. Fixed in `758c94ec`.
Round 2 on `758c94ec`: 0 new findings, VERDICT CLEAN, with the CB-1 conflict noted as escalated.
Logs: `evidence-minors-cleanup/advisor-1-final.txt`, `advisor-2-final.txt`.
C3 follow-up: `gemini-4-neon` reviewed the `tests/test_lay7_images.py` diff: 0 findings, VERDICT CLEAN.

## Carried follow-ups
- The PR 45 NITs T-A, CB-2, CB-3, O1, O2, and the F1-A underflow NIT.
- The PR 46 NITs N1-FU-04 to N1-FU-08 and N1-FU-10, and the Mesh observations O1 and O3.
- N2, N3, and N4 NIT notes from PR 43.
- CI on the PR head (acceptance 18) waits for the Delivery git hop.

## Limits
- Local commits only. Not pushed. No PR. No clone.
- The packet code and tests made 0 live Gemini API calls. The builder lane called `gemini-4-helium` and `gemini-4-neon` through the harness only.
- The O2 item row rule is a seat choice. The gate checks it (rule conflict 15).

## Spend
Builder lane estimate at Standard rates, not an actual charge.
- Before C3: Helium 53 calls, Neon 48 calls, $2.816365.
- C3 follow-up: Helium 6 calls (input 37518, cached 15706, output 1276), $0.043466. Neon 3 calls (input 21682, cached 0, output 1510), $0.087696. Total $0.131162.
- Cumulative packet: Helium 59 calls (input 2360193, cached 2103856, output 70441), $1.070601. Neon 51 calls (input 2511458, cached 2275328, output 55149), $1.876926. Total $2.947527 of the $25 carried cap.

## Verdict
HELD. All 10 items meet their probe targets. After C3 option (a), `unittest discover` on the head runs 251 tests, OK. CI stays OPEN until the Delivery git hop.
