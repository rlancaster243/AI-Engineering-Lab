[register: ste-core]
# RT-12: Lab 03 N1 follow-up return bundle (TPL-16 shell, copied from RT-11)

Self-check only. The builder is not the reviewer. CodexBot is the second reader.
Solutions Architecture decides pass or rework.
This packet fixes `N1`: a line item printed after the `Subtotal:` line was dropped, and the record routed `pass`.
It adds the new test file `tests/test_n1_fu.py` and this return with its evidence folder.
It did not fix `F1-A`, `R-A`, `G-A`, `K-A`, or `CB-1` from PR 45.
Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L03-N1-FU)
"Fix `N1` in `lab-03-invoice-processing/src/extractor.py`. On the base, the extractor stops to collect line items at the first label line after `Line Items:`. A printed line item that comes after the `Subtotal:` line is dropped. The record keeps its earlier items, `missing` stays empty, and the record routes `pass`. Make the extractor keep each line item printed after the `Subtotal:` line. Then the record does not route `pass`. Add targeted regression tests for LAY-1, LAY-3, LAY-4, LAY-5, and LAY-6 in one new test file. Keep every committed fixture, output, and earlier test unchanged. Set no bar. Pick no routing threshold."

Brief sha256 `b7cd5540570971a831447eee471c2750b47f17002955324529b8074bf39cbd9f` matched before the start (CONFIRMED).
Finding source sha256 `0c3b6b4f565613f8b127c9486ac4d70d1ee5f638e82b4b45988f77164d56c07d` matched (CONFIRMED).
Base: `main` at `b7b09e1b03453040bc97611fbe5e8e5ea3dcbcb5`.
Branch: `gemini/lab03-n1-fu`. Worktree: `/workspace/swarm/wt/gemini/lab03-n1-fu`.

## Attempted
| Item | Where |
|---|---|
| Packet plan, first commit after the base (deliverable 1) | `docs/engineering/lab03-n1-fu-plan-2026-12-22.md` |
| N1 change (deliverable 2) | `src/extractor.py` |
| New test file (deliverable 3) | `tests/test_n1_fu.py` |
| Optional README note (deliverable 4) | Not added. The README stays unchanged. |
| Can-fail proofs in scratch copies (deliverable 5) | `evidence-n1-fu/can-fail-proofs.txt` |
| This return file and evidence (deliverable 6) | `docs/engineering/returns/RT-12-lab03-n1-fu-return.md`, `evidence-n1-fu/` |
| Handoff Manifest (deliverable 7) | `/workspace/handoffs/L03-N1-FU/` |
| Cost-ledger row (deliverable 8) | `/workspace/telemetry/cost-ledger.jsonl` |

Paths in the table are relative to `lab-03-invoice-processing/`, except the last two rows.

## Packet plan timing
- Plan commit `fc919a49155db6b4f2fc2fd1b0c2b3981895ae7b`, 2026-12-22 7:42:55 AM CT.
- Its parent is the base `b7b09e1b`. It adds only the packet plan (CONFIRMED by `git show`).
- The first code commit `1cd6b1fa` came after the plan commit (CONFIRMED by `git log`).
- The plan names N1 and the tests. It records the base probe results, the malformed row choice, and the item row rule.
- It sets no bar (CONFIRMED by read).
- Log: `evidence-n1-fu/commit-order.txt`.

## Commits on gemini/lab03-n1-fu (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| `fc919a49155db6b4f2fc2fd1b0c2b3981895ae7b` | 7:42:55 AM | packet plan |
| `1cd6b1fa49c93b60d058beb1fc5f6bc1caa91e2b` | 7:46:53 AM | helium build of the N1 fix and the N1 tests |
| `df1fa8cd4016e27061e602b0b7b5b11ad3d09c58` | 8:01:31 AM | seat review fixes in the N1 tests |

The branch is local. The seat did not push it. No PR is open for it.
The evidence folder and this return come in the final commit.

## Scope self-check: files touched
`git diff --name-status b7b09e1b df1fa8cd` (CONFIRMED, `evidence-n1-fu/files-touched.txt`):
- `A lab-03-invoice-processing/docs/engineering/lab03-n1-fu-plan-2026-12-22.md`
- `M lab-03-invoice-processing/src/extractor.py` (31 added lines, 1 removed line)
- `A lab-03-invoice-processing/tests/test_n1_fu.py`
- The final commit adds `docs/engineering/returns/RT-12-lab03-n1-fu-return.md` and `evidence-n1-fu/`.

No protected file changed. The sha256 check covers 953 tracked files from base `b7b09e1b`.
It finds 0 changed files (CONFIRMED, `evidence-n1-fu/protected-sha256.txt`).
The check covers `.github/workflows/ci.yml`, the root `README.md`, the lab `README.md`, and the other lab folders.
It covers the WP-1 corpus and all earlier tests. It covers RT-1 to RT-11 and the three earlier evidence folders.
It covers `fixtures/manifest.json`, `fixtures/lay7-manifest.json`, `fixtures/layouts/`, `outputs/`, and `.gitignore`.
It covers every other existing `src/` file. `src/layout_adapter.py` is byte-identical (`971ebff8...b45d`).

## Design: the N1 change in src/extractor.py
- The first loop keeps its stop at the first label line after `Line Items:`. It now records the stop line index.
- After the stop, the code finds the first line at or after the stop line whose stripped text starts with `Subtotal:`.
- If there is no such line, the code collects no later row.
- The code reads each line after that `Subtotal:` line to the end of the text. It skips blank lines.
- It skips label lines: a line that starts with a prefix in `ALL_LABEL_PREFIXES`, or whose stripped text starts with one.
- It adds each later item row to `raw_rows`, in printed order, after the rows before the stop.
- The unchanged row parser parses all rows. So a later row gets the same parsing as a row before `Subtotal:`.
- Lines between an earlier stop label and `Subtotal:` stay unread by the extractor. So the F3 behavior of the adapter stays unchanged.

## Item row rule (item 5)
A later line that is not a label line is an item row when one of these holds:
- The line contains ` | `. This is the WP-1 pipe row form. A malformed pipe row also contains ` | `.
- The line has no ` | `. Its stripped text splits on runs of two or more spaces into exactly 5 columns. Its first column is a positive integer. This is the LAY-3 space row form.
Any other later line is not an item. The trailing note `Thank you for your business` stays ignored.

Why the LAY-3 form is needed: the LAY-3 normalizer turns space rows into pipe rows only before the first WP-1 label.
After `Subtotal:` it copies the lines unchanged. So a LAY-3 item after `Subtotal:` reaches the extractor in space form.
OBSERVED by a scratch normalization probe on the base.

## Malformed row choice (item 4)
Choice: the parser records a malformed row after `Subtotal:` as a malformed item, as it does before `Subtotal:`.
The row enters `line_items` with `None` fields, and `missing` gets entries for the bad fields.
On `LAY-1-INV-001`, the malformed row `3 | Broken item | x` after `Subtotal:` gives 3 items and route `human-review`.
On the base it gave 2 items, empty `missing`, and route `pass` (OBSERVED, `evidence-n1-fu/control-head.txt`).

## N1 probe results, base and head
The probes use the Mesh scripts in `/workspace/labs-02-05/review/om99-n1-probes/`. They ran on clean exports, under `unshare -rn`, with `GEMINI_API_KEY` unset.
The base probe and control outputs equal the Mesh base outputs byte for byte (CONFIRMED).
Logs: `evidence-n1-fu/probe-base.txt`, `probe-head.txt`, `control-base.txt`, `control-head.txt`.

Each row below is for the fixtures of that layout that route `pass` on the base. The item count grows by the number of added items.

| Layout | Fixtures that route `pass` | Base: item after `Subtotal:` | Head: item after `Subtotal:` | Head: after `Tax:` / after `Total:` | Head: CRLF | Head: two items |
|---|---|---|---|---|---|---|
| LAY-1 | `LAY-1-INV-001`, `LAY-1-INV-012`, `LAY-1-INV-021` | dropped, `pass` | kept, `fail` | kept, `fail` | kept, `fail` | kept, `fail` |
| LAY-2 | `LAY-2-INV-002`, `LAY-2-INV-007`, `LAY-2-INV-018` | dropped, `pass` | kept, `fail` | kept, `fail` | kept, `fail` | kept, `fail` |
| LAY-3 | `LAY-3-INV-003`, `LAY-3-INV-009`, `LAY-3-INV-016` | dropped, `pass` | kept, `fail` | kept, `fail` | kept, `fail` | kept, `fail` |
| LAY-4 | `LAY-4-INV-004`, `LAY-4-INV-010`, `LAY-4-INV-020` | dropped, `pass` | kept, `fail` | no separate line | kept, `fail` | kept, `fail` |
| LAY-5 | `LAY-5-INV-005`, `LAY-5-INV-011`, `LAY-5-INV-022` | dropped, `pass` | kept, `human-review` | kept, `human-review` | kept, `human-review` | kept, `human-review` |
| LAY-6 | `LAY-6-INV-006`, `LAY-6-INV-013`, `LAY-6-INV-023` | dropped, `pass` | kept, `fail` | kept, `fail` | kept, `fail` | kept, `fail` |
| WP-1 | `INV-001` to `INV-024` | dropped, `pass` | kept, `fail` | not probed | not probed | not probed |

All results in this table are OBSERVED.
On the head, 0 of the 96 layout probe lines route `pass` (OBSERVED).
The fixtures that route `fail` on the base keep the added item and keep `fail`, except LAY-5, which routes `human-review`.
WP-1 `INV-025` to `INV-032` keep the added item and keep `fail`.

Controls (acceptance 11), base and head (OBSERVED, `control-base.txt`, `control-head.txt`):
- The same item right before `Subtotal:` keeps its base result on all 24 layout fixtures: item count grows by 1, and the route is `fail`.
- The trailing note `Thank you for your business` after `Total:` keeps its base result on LAY-1, LAY-3, LAY-6, and WP-1 `INV-001`: same item count, route `pass`.
- The F3 form puts an inserted label and an item before `Subtotal:`. It gives the same layout, item count, route, and `missing` reasons on the base and the head. This holds for all 24 LAY fixtures (`f3-probe-base-vs-head.txt`).

## LAY-5 route is human-review (OPEN for the gate)
On LAY-5, a valid item after `Subtotal:` is kept, and the item count grows by 1. The route is `human-review`, not `fail`.
Cause: `_normalize_lay5` in `src/layout_adapter.py` cleans `$...` money only on rows inside the item table.
A LAY-5 item after `Subtotal:` reaches the extractor as `$30.00`. The unchanged parser reads it as malformed money and adds `missing` entries.
The route is not `pass`, so acceptance 10 holds. The brief says the gate decides a `human-review` route.
The adapter is out of scope (rule 22). `test_13` records this behavior. OPEN for the gate.

## Tests (tests/test_n1_fu.py)
15 new stdlib tests. They write no file and make no network call.
- `test_01`: item right after `Subtotal:` on LAY-1 to LAY-6, on one passing fixture each.
- `test_02`: item right after `Subtotal:` on WP-1 `INV-001` through `extractor.extract`.
- `test_03`: item after `Tax:` and after `Total:`, and after the combined LAY-4 trailer line.
- `test_04`: CRLF endings on LAY-1 and LAY-3. `test_05`: two items after `Subtotal:` on LAY-1, LAY-3, and LAY-5.
- `test_06` and `test_15`: malformed row after `Subtotal:`, kept as a malformed item, route not `pass`.
- `test_07`: control, the same item right before `Subtotal:` keeps count +1 and route `fail`.
- `test_08`: trailing note keeps its base result.
- `test_09` and `test_14`: `Currency: XXX` after `Subtotal:` keeps `human-review` with the duplicate label entry.
- `test_10`: F3 inserted label and item before `Subtotal:` keeps the item count, route `human-review`, and the F3 entry.
- `test_11`: all 26 layout fixtures match `outputs/layouts-result.json`, and all 32 WP-1 invoices match `outputs/extracted.json`.
- `test_12`: `src/extractor.py` has no ground truth text. `test_13`: LAY-5 item after `Subtotal:` routes `human-review`.
Each N1 probe test asserts the item count and that the route is not `pass`.

## Offline acceptance checks
All checks ran on clean `git archive` exports of base `b7b09e1b` and head `df1fa8cd`, with `env -u GEMINI_API_KEY`, under `unshare -rn`.
A socket connect inside the namespace fails, so the namespace has no network (OBSERVED).
Log: `evidence-n1-fu/offline-acceptance.txt`.

| # | Check | Result | Label |
|---|---|---|---|
| 1 | WP-1 checker | exit 0, "Summary: invoices=32 problems=0" | CONFIRMED |
| 2 | WP-2 `run_pipeline.py`, WP-3 `run_validation.py` | exit 0. `validation: invoices=32 pass=24 fail=8 human-review=0 cases=8`. `extracted.json` `133d4dba...17fa` and `routed.json` `36f55069...079c8` byte-identical to the base | CONFIRMED |
| 3 | `run_wp4.py`, `compare_wp4.py` | exit 0. `wp4-result.json` `31274e94...f5ab2b` byte-identical | CONFIRMED |
| 4 | `measure_wp5.py`, `measure_fu_signals.py`, `run_layouts.py`, `compare_layouts.py`, `wp6_signals.py` | exit 0. `wp5-measurement.json` `8f4adc13...a080`, `fu-signals.json` `5a28e722...b712`, `layouts-result.json` `af0a0ca2...f960` byte-identical | CONFIRMED |
| 5 | `render_fixtures.py --check`, `render_lay7_images.py --check` | 32 of 32 and 96 of 96 match. Same output as the base | CONFIRMED |
| 6 | `unittest discover` | base 227 OK. Head 242 OK (227 earlier + 15 new). 0 network calls | CONFIRMED |
| 7 | First commit after the base | `fc919a49` adds only the packet plan | CONFIRMED |
| 8 | Protected files | 953 of 953 unchanged. 3 changed paths before this return, all under `lab-03-invoice-processing/` | CONFIRMED |
| 9 | Lab `README.md` | unchanged, 175 lines | CONFIRMED |
| 10 | N1 probes on the head | no probe routes `pass`. Item count grows by the added items | CONFIRMED |
| 11 | Control and trailing note | same as the base | CONFIRMED |
| 12 | Can-fail proofs | see the next section | CONFIRMED |
| 13 | Ground truth and network | `src/extractor.py` imports only `datetime` and `re`. No `open(`. No ground truth text in any `src/*.py` | CONFIRMED |
| 14 | Bar, floor, threshold | 0 added lines set one | CONFIRMED |
| 15 | CI on the PR head | OPEN. The branch is not pushed. Delivery Engineer owns the git hop | OPEN |
| 16 | Workflow file | `.github/workflows/ci.yml` unchanged. `lab-03-checks` runs `unittest discover -s lab-03-invoice-processing/tests -v`, which finds `test_n1_fu.py`. No workflow edit is needed | INFERRED from the workflow read. CI confirms it after the push |

The seat reruns these checks on the final head after the RT-12 commit. The manifest records that rerun.

## Can-fail proofs
Log: `evidence-n1-fu/can-fail-proofs.txt`. Scratch copies only.

| Proof | Command | Result | Label |
|---|---|---|---|
| (a) base extractor | Put `src/extractor.py` from `b7b09e1b` (`ab7fd846...4a66`) in a scratch copy of the head. Run `python3 -B -m unittest discover -s tests -p test_n1_fu.py -v` | RED. 15 tests, 8 failures: `test_01` to `test_06`, `test_13`, `test_15` | CONFIRMED |
| (a) probes | Mesh `probe.py` in the same copy | Output equals the Mesh base output. The item is dropped and the route is `pass` | CONFIRMED |
| (b) head | Same test command on a clean export of the head | GREEN. 15 tests OK. 0 of 96 layout probe lines route `pass` | CONFIRMED |
| c1 | Disable the later scan | RED, 8 failures | CONFIRMED |
| c2 | Drop the LAY-3 space form rule | RED, 4 failures | CONFIRMED |
| c3 | Turn every other later line into an item | RED, `test_08` fails | CONFIRMED |
| c4 | Start the later scan at the stop label, not at `Subtotal:` | RED, `test_10` fails | CONFIRMED |
| c5 | Keep only 5-field later pipe rows | RED, `test_06` and `test_15` fail | CONFIRMED |

## Secret-leak check
The scan reads each committed file at `df1fa8cd` and compares it with the `GEMINI_API_KEY` value. It never prints the key.
Committed files scanned: 957. Exact key matches: 0. `AIza` pattern matches: 0 (CONFIRMED, `evidence-n1-fu/secret-leak-check.txt`).

## Advisor review
- `gemini-4-neon` round 1 on `1cd6b1fa`: 0 findings. VERDICT: CLEAN.
- The seat review after round 1 found 1 test gap. `test_10` did not assert the F3 item count.
- `df1fa8cd` fixes it and adds `test_13`, `test_14`, and `test_15`.
- `gemini-4-neon` round 2 on `df1fa8cd`: 0 findings. VERDICT: CLEAN.
- Log: `evidence-n1-fu/advisor-reviews.txt`.

## Carried follow-ups
| Id | This packet |
|---|---|
| `N1` | Fixed in `src/extractor.py`, with regression tests. |
| `F1-A`, `R-A`, `G-A`, `K-A`, `CB-1` | Not fixed. Out of scope. Logged separately. |
| `T-A`, `CB-2`, `O1`, `O2`, `O3` | Not fixed. Carried. |
| `N2`, `N3` | Not fixed. Carried. |
| `N4` | Only the test gap for an item after `Subtotal:` is closed, by the new tests. The other N4 gaps are carried. |
| F2 on LAY-1, F4, F5, F6 | Not fixed. Carried. |

## Limits
- The probes use scratch text. They do not change a committed fixture.
- The committed fixtures and the WP-1 corpus hold no line after `Total:`.
- A later LAY-3 row in space form with fewer than 5 columns is not an item row. The brief names only the pipe form for a malformed row.
- CI on the PR head is not run, because the branch is not pushed.
- The LAY-5 `human-review` route is OPEN for the gate.
- The packet code and tests made 0 live Gemini API calls.

## Spend
Builder lane only. Estimate at Standard rates, with cached tokens at the cached rate. It is not an actual charge.
- `gemini-4-helium`: 14 calls, 219,300 input tokens, 164,029 cached tokens, 19,141 output tokens, estimate $0.238767.
- `gemini-4-neon`: 22 calls, 905,857 input tokens, 784,129 cached tokens, 39,552 output tokens, estimate $1.076081.
- Total estimate $1.314848 of the $25 carried cap.

## Verdict
held. Each offline acceptance item that can run before the push passes on the seat reruns. Acceptance 15 stays OPEN until the Delivery git hop.
