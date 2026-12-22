[register: ste-core]
# RT-11: Lab 03 Scope B Packet 2 return bundle (TPL-16 shell, copied from RT-10)

Self-check only. The builder is not the reviewer. CodexBot is the second reader.
Solutions Architecture decides pass or rework.
This packet built the LAY-7 renderer, the LAY-7 manifest, and the opt-in LAY-7 runner mode.
It also built the LAY-7 compare script, the PR 44 follow-ups `F1` to `F4`, and the offline tests.
It added the README note and made one bounded real run on the 96 LAY-7 images.
It did not fix `N1`, and `src/extractor.py` stays unchanged.
Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.

## Requested (quoted from brief L03-LAY7-IMAGES)
"Build the LAY-7 degraded image variants for Lab 03. Add a deterministic LAY-7 renderer and a LAY-7 manifest. Add opt-in runner and compare support for the LAY-7 set. Measure each variant on the fake OCR arm and on the real Gemini OCR. Make one bounded real run with `gemini-4-helium` on the LAY-7 images. Record the counts, the Wilson 95% intervals, the routing breakdown, and the estimated spend. Fix the PR 44 follow-ups `F1` to `F4`. Keep the offline fake OCR as the CI default. Keep `src/extractor.py`, each existing test, and each committed output unchanged. Set no bar. Pick no routing threshold."

Brief sha256 `dc72901efbb313c77b51dd31ac1fa1c80a145694e8cc36bb6cfd629db14180de` matched before the start (CONFIRMED).
Plan sha256 `806a47f6b05df02f471dd1f6e098c12005c5b9932d8260eae6d0440ab48d8aba` matched before the start (CONFIRMED).
Base: `main` at `26fec83fd9d0965ac42d8043325a7f9a960dce12`.
Branch: `gemini/lab03-lay7-images`. Worktree: `/workspace/swarm/wt/gemini/lab03-lay7-images`.

## Attempted
| Item | Where |
|---|---|
| Packet plan, first commit after the base (deliverable 1) | `docs/engineering/lab03-lay7-images-plan-2026-12-22.md` |
| LAY-7 renderer, manifest, compare script (deliverable 2) | `src/render_lay7_images.py`, `fixtures/lay7-manifest.json`, `tests/compare_lay7_images.py` |
| Edits within rule 22 (deliverable 3) | `src/run_scope_b_ocr.py`, `src/gemini_client.py`, `src/render_fixtures.py` |
| Offline mocked tests and F3 tests (deliverable 4) | `tests/test_lay7_images.py` |
| Measurement file and evidence (deliverable 5) | `docs/engineering/returns/evidence-lay7-images/` |
| Appended README note (deliverable 6) | `README.md`, 18 added lines, 0 removed lines |
| Can-fail proofs in scratch copies (deliverable 7) | `evidence-lay7-images/can-fail-proofs.txt` |
| This return file (deliverable 8) | `docs/engineering/returns/RT-11-lab03-lay7-images-return.md` |
| Handoff Manifest (deliverable 9) | `/workspace/handoffs/L03-LAY7-IMAGES/` |
| Cost-ledger row (deliverable 10) | `/workspace/telemetry/cost-ledger.jsonl` |

Paths in the table are relative to `lab-03-invoice-processing/`, except the last two rows.

## Packet plan timing
- Plan commit `b46e825f3816448d3505597dea49caf01ef2f6d5`, 2026-12-22 12:07:36 AM CT.
- Its parent is the base `26fec83f`. It adds only the packet plan (CONFIRMED by `git show`).
- The first code commit `f49c8810` came after the plan commit (CONFIRMED by `git log`).
- The plan names items G, R, K, F1, F2, F3, F4, T, L, and D. It names the variants, the parameters, and seed `20261222`.
- It names the output paths, the ledger path, and the fake OCR arm input. It sets no bar (CONFIRMED by read).
- Log: `evidence-lay7-images/commit-order.txt`.

## Commits on gemini/lab03-lay7-images (before this return)
| Commit | Time (CT) | Subject |
|---|---|---|
| `b46e825f3816448d3505597dea49caf01ef2f6d5` | 12:07:36 AM | packet plan |
| `f49c881077139e8ea1abd0f7e42de55c0f79b711` | 12:24:09 AM | helium build of renderer, manifest, runner, compare, F1 to F4, tests, README note |
| `a6d84ae91793303c84127629259fb833d02669e6` | 12:35:58 AM | advisor round 1 fixes and runner tests |

The branch is local. The seat did not push it. No PR is open for it.
The evidence folder and this return come in the final commit.

## Scope self-check: files touched
`git diff --name-status 26fec83f a6d84ae9` (CONFIRMED, `evidence-lay7-images/files-touched.txt`):
- `M lab-03-invoice-processing/README.md` (18 added lines after line 157, 0 removed lines)
- `A lab-03-invoice-processing/docs/engineering/lab03-lay7-images-plan-2026-12-22.md`
- `A lab-03-invoice-processing/fixtures/lay7-manifest.json`
- `M lab-03-invoice-processing/src/gemini_client.py`
- `M lab-03-invoice-processing/src/render_fixtures.py`
- `A lab-03-invoice-processing/src/render_lay7_images.py`
- `M lab-03-invoice-processing/src/run_scope_b_ocr.py`
- `A lab-03-invoice-processing/tests/compare_lay7_images.py`
- `A lab-03-invoice-processing/tests/test_lay7_images.py`
- The final commit adds `docs/engineering/returns/RT-11-lab03-lay7-images-return.md` and `evidence-lay7-images/`.

No protected file changed. The sha256 check covers 931 tracked files from base `26fec83f`.
It finds 0 changed files (CONFIRMED, `evidence-lay7-images/protected-sha256.txt`).
The check covers `.github/workflows/ci.yml`, the root `README.md`, and the other lab folders.
It covers the WP-1 corpus and the earlier tests, with `tests/test_scope_b_ocr.py` and `tests/compare_scope_b_ocr.py`.
It covers RT-1 to RT-10, `evidence-layouts-fu/`, and `evidence-scope-b-ocr/`.
It covers `fixtures/manifest.json`, `fixtures/layouts/`, `outputs/`, and `.gitignore`.
It covers every other existing `src/` file, and `src/extractor.py` is byte-identical.

## Design
- G: `src/render_lay7_images.py` uses stdlib Python only. It starts from the clean render of `src/render_fixtures.py`.
- G: it builds 3 variants for each of the 32 corpus invoices, so 96 PNGs, under `fixtures/images/lay7/`.
- G: the fixed integer seed is `20261222`. Each image gets its own PRNG seed from a sha256 of the seed, the invoice id, and the variant.
- G: `rotated` uses an angle from -3.0 to -1.5 or from 1.5 to 3.0 degrees, with bilinear interpolation on a larger white canvas.
- G: `low_contrast` maps the gray range `[0, 255]` to `[110, 215]`.
- G: `light_noise` adds uniform noise from -28 to +28 and salt-and-pepper speckles at probability 0.008.
- G: the script has a default write mode, a `--check` mode, and a `--check-disk` mode.
- G: `fixtures/lay7-manifest.json` records the seed, the parameters, and 96 image entries with sha256, width, and height.
- R: `src/run_scope_b_ocr.py` adds the opt-in flag `--image-set lay7`. The default `clean` mode stays unchanged.
- R: in LAY-7 mode, an unset `GEMINI_API_KEY` gives exit 2 and writes nothing.
- R: it renders only missing LAY-7 PNGs and never overwrites an existing file.
- R: it checks all 96 on-disk LAY-7 PNGs against `fixtures/lay7-manifest.json` before any call. A mismatch gives exit 2 with 0 calls.
- R: it runs the unchanged adapter, extractor, validator, and router.
- R: it stops with exit 3 on `cap_stop`, `ledger_damaged`, `model_mismatch`, or `billing_error`.
- R: it writes only under `fixtures/images/lay7-run/` by default, or to a path outside the worktree.
- K: `tests/compare_lay7_images.py` is the only LAY-7 script that reads `tests/ground-truth.json`.
- K: the fake OCR arm reads the WP-1 source text `corpus/invoices/INV-xxx.txt` through the unchanged `src/fake_ocr.py`.
- K: it records per-variant and overall counts, Wilson 95% intervals, routing counts, and wrong routes.
- K: it records the 96 image sha256 values, the 96 OCR text sha256 values, the ledger sha256, and the estimated spend.
- K: it sets `bar: null` and `routing_threshold: null`.

## PR 44 follow-ups F1 to F4
- F1: `src/gemini_client.py` reads the ledger fail closed and raises `LedgerCorruptedError` on a damaged ledger.
- F1: a damaged ledger has a malformed JSON line, invalid UTF-8, or a non-dict row.
- F1: a missing, non-numeric, boolean, negative, `NaN`, infinite, or overflowing `estimated_usd` also marks it damaged.
- F1: `spent()` and `ledger_summary()` never skip a bad row and never subtract a value.
- F1: `generate()` refuses a new call before the transport runs and records the refusal. An absent ledger still means 0 spent.
- F1: a refusal row appended after a truncated line starts on its own line.
- F1: the runner stops cleanly on `ledger_damaged` in both modes. A valid ledger keeps the base behavior.
- F2: `src/gemini_client.py` scrubs the key from `response_model` on a model mismatch and on success.
- F2: it scrubs the key from the success `text`, before the ledger write and the return.
- F3: `tests/test_lay7_images.py` copies the lab to a temp folder and flips one byte of one on-disk image.
- F3: it does this for one clean PNG and for one LAY-7 PNG. The runner exits 2 with 0 transport calls in both modes.
- F4: `src/render_fixtures.py` adds the opt-in flag `--check-disk`. It reads the 32 on-disk PNGs and writes no file.
- F4: it exits non-zero on a changed byte, a truncated file, or a missing file. The default write and `--check` stay unchanged.

## Bounded real run (gemini-4-helium on 96 LAY-7 images)
Run window: 2026-12-22 12:42:35 AM CT to 12:50:21 AM CT (OBSERVED). One try. No rerun was needed.
Before the run, `render_lay7_images.py --check-disk` gave 96 of 96 match (CONFIRMED).
Ledger: `/workspace/swarm/wt/gemini/lab03-lay7-images-seat/real-run-ledger.jsonl`, outside the worktree.
Ledger sha256: `d22168e461c2c24bc493a61a2ac4b4fdffd5d4664a4c785b5bb2426c2005860b` (CONFIRMED).
Measurement file: `evidence-lay7-images/lay7-measurement.json`, sha256 `b9762693a19831bf6cc67a78f3094eb10e3c9bfed8c63eb4700280369d0f7788` (CONFIRMED).
Calls: 96 calls, 96 ok, 0 errors, 0 retries, 0 cap stops. Each image used try 1 only (CONFIRMED).
The response model was `gemini-helium` on all 96 calls. This is the accepted alias for `gemini-4-helium` (CONFIRMED).
The 96 image sha256 values match `fixtures/lay7-manifest.json`, 96 of 96 (CONFIRMED).
Tokens: input `110,913`, cached `0`, output `86,559` with thinking. Estimated Standard cost: `$0.815562` (estimate, not an actual charge).

| Arm or variant | n | Transcript exact | Wilson 95% exact | All fields match | Wilson 95% fields | Routing pass / fail / human-review | Wrong routes |
|---|---|---|---|---|---|---|---|
| Fake OCR arm, clean WP-1 text | 32 | 32/32 | [0.892821, 1.0] | 32/32 | [0.892821, 1.0] | 24 / 8 / 0 | 0 |
| `rotated`, real OCR | 32 | 32/32 | [0.892821, 1.0] | 32/32 | [0.892821, 1.0] | 24 / 8 / 0 | 0 |
| `low_contrast`, real OCR | 32 | 32/32 | [0.892821, 1.0] | 32/32 | [0.892821, 1.0] | 24 / 8 / 0 | 0 |
| `light_noise`, real OCR | 32 | 32/32 | [0.892821, 1.0] | 32/32 | [0.892821, 1.0] | 24 / 8 / 0 | 0 |
| Overall LAY-7, real OCR | 96 | 96/96 | [0.961524, 1.0] | 96/96 | [0.961524, 1.0] | 72 / 24 / 0 | 0 |

`transcript_strict_equal` is 0/32 for each variant and 0/96 overall (Wilson 95% [0.0, 0.038476]).
The cause is the missing final line feed in the Gemini text, the same as in Packet 1 (OBSERVED).

### Comparison with the Packet 1 clean baseline
- Packet 1, 32 clean PNGs: 32/32 transcript exact and 32/32 all fields match, Wilson 95% [0.892821, 1.0].
- Packet 1 routing was 24 / 8 / 0 with 0 wrong routes. The estimated spend was `$0.2545305`.
- Packet 2, 96 LAY-7 PNGs: 32/32 exact and 32/32 all fields match on each variant. The difference is 0 images on each variant (OBSERVED).
- The baseline is a comparison value, not a bar. No bar and no routing threshold apply.

### Limits
- The images are synthetic renders with synthetic degradation.
- There is one run and no comparator model.
- The costs are Standard-rate estimates, not actual charges.
- The fake OCR arm reads clean WP-1 text, so it cannot show image degradation.

## Offline acceptance checks
Clean `git archive` exports of base `26fec83f` and head `a6d84ae9`, under `unshare -rn`, with `GEMINI_API_KEY` unset.
Log: `evidence-lay7-images/offline-acceptance.txt`. The final head gets the same checks again after this commit.
1. WP-1 `check_corpus.py`: exit 0, "Summary: invoices=32 problems=0" (CONFIRMED).
2. WP-2 and WP-3: `extracted.json` and `routed.json` are byte-identical to the base. Validation gives pass=24 fail=8 human-review=0 (CONFIRMED).
3. WP-4: `run_wp4.py` and `compare_wp4.py` exit 0. `wp4-result.json` is byte-identical, sha256 `31274e94...f5ab2b` (CONFIRMED).
4. WP-5, `measure_fu_signals.py`, and the layouts runner and compare exit 0. The three outputs are byte-identical (CONFIRMED).
5. `render_fixtures.py --check` exits 0 with 32 of 32 match and the same output as the base. The 32 clean images keep the base sha256 values (CONFIRMED).
6. LAY-7 `--check` exits 0 with 96 of 96 match, `seed_match=yes`, and `two_renders_identical=yes`. LAY-7 `--check-disk` gives 96 of 96 (CONFIRMED).
7. `unittest discover`: base 206 tests OK, head 227 tests OK. The 21 new `test_lay7_images` tests all pass. The run is offline (CONFIRMED).
8. The runner with no key exits 2 and writes nothing, in `clean` mode and in `lay7` mode (CONFIRMED).
9. The first commit after the base adds only the packet plan (CONFIRMED).
10. Protected files: 931 of 931 are byte-identical to the base (CONFIRMED).
11. Default behavior: the valid-ledger probe of `gemini_client.py` gives identical output on base and head. The default renderer write and the default runner no-key path also match the base (CONFIRMED).
12. The Lab 03 `README.md` keeps lines 1 to 157 equal to the base and adds 18 lines (CONFIRMED).
13. The `src/*.py` scan finds 0 ground truth names. The audit hook test passes, with 0 ground truth opens and 0 sockets (CONFIRMED).

`test_lay7_images.py` runs under `unittest discover`, so `lab-03-checks` runs it with no workflow edit (INFERRED from the CI command and the discover run).

## Can-fail proofs
Log: `evidence-lay7-images/can-fail-proofs.txt`. Script: `evidence-lay7-images/verify_final.py`.
- 14(a): a planted wrong OCR text for `INV-001__rotated` gives 95/96 exact, and the compare script lists `INV-001__rotated` (CONFIRMED, RED).
- 14(b): a cap of `$0.01` stops the LAY-7 run with exit 3, 0 calls, and `cap_stop` (CONFIRMED).
- 14(c): a planted ground truth read in the LAY-7 renderer makes the audit hook test fail with exit 1 (CONFIRMED, RED).
- 14(d): `--seed 999999 --check` exits 1 with `seed_match=no` (CONFIRMED, RED).
- 15 (F1): an intact ledger with 25 one-dollar rows stops at 0 calls under a 25 USD cap.
- 15 (F1): 11 damaged ledgers each refuse the call with `ledger_damaged=True` and 0 transport calls (CONFIRMED).
- 15 (F1): the cases are malformed JSON, invalid UTF-8, non-dict, missing, string, bool, negative, `NaN`, infinite, huge integer, and truncated with no LF.
- 16 (F2): a planted key in the mismatch `modelVersion` and in the 200 text leaves 0 key copies in the result and the ledger (CONFIRMED).
- 17 (F3): the two F3 tests pass on the head. With the runner sha256 guard removed, both fail with exit 1 (CONFIRMED, RED).
- 18 (F4): a changed byte, a truncated PNG, and a missing PNG each make `--check-disk` exit 1. On the changed PNG, `--check` still exits 0 (CONFIRMED, RED).

Note: the first can-fail pass before the interruption named two test methods that do not exist.
Those two results, 14(c) and 17, were not valid. The rerun uses the real method names and confirms the unmodified tests pass first (CONFIRMED).

## Secret-leak check
The check searched the tracked files, the evidence files, and the real-run ledger for the `GEMINI_API_KEY` value.
It did not print the key. It also searched for the pattern `AIza` plus 35 key characters.
Result: 0 exact matches and 0 pattern matches (CONFIRMED, `evidence-lay7-images/secret-leak-check.txt`).
The final head gets this check again after this commit.

## Advisor review
Log: `evidence-lay7-images/advisor-reviews.txt`.
- Round 1 on `f49c8810`: 1 CRITICAL, 1 MAJOR, 4 MINOR, 1 NIT. The CRITICAL item was a runner crash after a `ledger_damaged` stop.
- Helium fixed all round 1 findings in `a6d84ae9`.
- Round 2 on `a6d84ae9`: 0 CRITICAL, 0 MAJOR, 0 MINOR remain.

## Carried follow-ups
| Id | Item | This packet |
|---|---|---|
| `F1` | Fail-closed ledger read | Fixed and tested (CONFIRMED). |
| `F2` | Scrub `response_model` and success text | Fixed and tested (CONFIRMED). |
| `F3` | Test for the runner image sha256 guard | Added for clean and LAY-7 modes (CONFIRMED). |
| `F4` | On-disk fixture check | `--check-disk` added and tested (CONFIRMED). |
| `N1` | Item after `Subtotal:` routes `pass` | Out of scope. Next packet `L03-N1-FU`. |
| `N2`, `N3`, `N4` | NIT notes | Out of scope. Carried. |
| F2 on LAY-1, F4, F5, F6 | Earlier layout notes | Out of scope. Carried. |
| CodexBot `F5` | Adapter checks only PNG magic bytes | Out of scope. Carried. |
| CodexBot `F7` | Fixed 0.05 USD next-call estimate | Out of scope. Carried. |

## Spend
All values are Standard-rate estimates, not actual charges. The cap is $25 carried.
- Builder `gemini-4-helium`: 82 calls, input `2,554,060`, cached `2,117,733`, output `131,351`, USD 1.798452.
- Advisor `gemini-4-neon`: 44 calls, input `1,847,110`, cached `1,642,067`, output `31,967`, USD 1.340946.
- Builder lane total: USD 3.139398.
- Real LAY-7 run `gemini-4-helium`: 96 calls, input `110,913`, cached `0`, output `86,559`, USD 0.815562.
- Packet total estimate: USD 3.954960 of the $25 cap.

## Verdict
HELD for the Mesh rerun, the second reader, and the gate. Not blocked. The builder did not push and did not open a PR.
