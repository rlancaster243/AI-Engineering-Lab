[register: ste-core]
# RT-L02-SCOPE-B-SPEECH return

Packet: `L02-SCOPE-B-SPEECH` (Lab 02 Scope B, real Gemini STT and TTS).
Builder: Gemini Bot. Builder model: `gemini-4-helium`. Advisor model: `gemini-4-neon`.
Branch: `gemini/lab02-scope-b-speech`. Local commits only. Not pushed. No PR. No PR comment. No clone.
Verdict: HELD, with findings. The findings are in section 8.

## 1. Head, base, and commits

- Base: `da5b28c116b22ef1180185dae58a376639a2537a` (`main`, merge of PR 47). CONFIRMED by `git rev-parse`.
- Brief: `/workspace/labs-02-05/briefs/L02-SCOPE-B-SPEECH.md`, sha256 `9bb007b30a971c847777606e4c22894fc8943f7564d67e5e90d43313f7b7e8d2`. Match. CONFIRMED.
- Plan: `/workspace/labs-02-05/plan/lab02-scope-b-speech-plan.md`, sha256 `109deaa308d4da922b471c7b6e259e168ade87832d63c7913fda6b8f91452c69`. Match. CONFIRMED.
- Small real test report: `/workspace/scope-b-test/report.md`, sha256 `f11037c7839eabb7a5d07e37a5044a21a41b4b951d04e8caaebf6c632fcd8fd2`. Match. CONFIRMED.

| # | Commit | Time (CT) | Subject |
|---|---|---|---|
| 1 | `9368e590197676574c7863b01d2d7d4fd72b4fb7` | 2026-12-22 1:12:14 PM | Lab 02 Scope B speech: packet plan |
| 2 | `9aea96326436f5fc36762c13b8bd2d4aa8d49b12` | 2026-12-22 1:21:50 PM | Lab 02 Scope B speech: multi-model Gemini STT/TTS client, adapters, runner, compare script, and offline tests |
| 3 | `c71a7663189d7fa5f399587c21d69924b70f0aeb` | 2026-12-22 1:27:31 PM | Lab 02 Scope B speech: advisor fixes for adapter registration, fatal STT abort, and F2 redaction |
| 4 | `748cd88058a2e013f68499ba70e1fb70b602b65e` | 2026-12-22 1:33:02 PM | Lab 02 Scope B speech: add optional TTS pacing flag and ledger model recovery on resume |
| 5 | this return and `evidence-scope-b-speech/` | see `commit-order.txt` and the manifest | Lab 02 Scope B speech: RT return and evidence |

Commit 1 adds only `lab-02-voice-receptionist/docs/engineering/lab02-scope-b-speech-plan-2026-12-22.md`. CONFIRMED by `git show --name-status`.

## 2. Acceptance results

Offline checks ran on a clean `git archive` export under `unshare -rn` with `GEMINI_API_KEY` unset. The evidence is in `evidence-scope-b-speech/acceptance-748cd880.txt`. The final-head rerun is in the seat scratch folder `final-verify/`.

| # | Check | Result | Label |
|---|---|---|---|
| 1 | `unittest discover -s lab-02-voice-receptionist/src/tests` | Base 233 OK. Head 248 OK (233 earlier + 15 new). | CONFIRMED |
| 2 | `unittest discover -s lab-02-voice-receptionist/tests/tests` | 122 OK, same as base. | CONFIRMED |
| 3 | `check_caller_test_set.py` | `SUMMARY: 8/8 check groups passed, 0 failed`. | CONFIRMED |
| 4 | WP-3, WP-4, WP-4 `--tts file`, WP-5 runners | All exit 0 with the base results (WP-1 19/20, WP-3 15/15). | CONFIRMED |
| 5 | Protected files | 8 of 8 protected sha256 values match the brief. 0 existing files changed or deleted. | CONFIRMED |
| 6 | Mocked transport, no socket, no key | New tests use an injected transport and run with the key unset. | CONFIRMED |
| 7 | STT both response shapes, leading `thought` line removed | Covered by `test_stt_both_response_shapes`. | CONFIRMED |
| 8 | TTS writes a WAV with a RIFF header | Covered by `test_tts_writes_riff_wav_raw_and_prewrapped`. All 287 real-run WAV files have a RIFF header. | CONFIRMED |
| 9 | Missing key exits 2 with 0 calls | Covered by `test_missing_api_key_exits_2_zero_calls`. | CONFIRMED |
| 10 | HTTP 429 exhausts the model and moves on. All models exhausted stops the run. | Covered by `test_429_exhausts_model_and_all_exhausted_records_row`. Also observed live in try 1. | CONFIRMED |
| 11 | Cap stops before the call that would pass it | Covered by `test_spend_cap_enforcement` and can-fail (b). | CONFIRMED |
| 12 | Damaged ledger cases refuse with 0 calls. Non-UTF-8 and non-JSONL files keep their bytes. | Covered by `test_damaged_ledger_cases_refuse_zero_calls` and can-fail (d). | CONFIRMED |
| 13 | Key planted in error, transcript, and response model | 0 key copies. Covered by `test_f2_redaction_everywhere`. | CONFIRMED |
| 14 | `GeminiSTT` and `GeminiTTS` pass the contract checks | Covered by `test_contract_checks_and_no_script_fallback`. Adapters register at module level since `c71a7663`. | CONFIRMED |
| 15 | `--run-dir` or `--ledger` inside the worktree exits 2 with 0 calls | Covered by `test_worktree_guard`. | CONFIRMED |
| 16 | Can-fail proofs (a) to (e) | All 5 go red as required. See section 5. | CONFIRMED |
| 17 | First commit adds only the packet plan | Yes. | CONFIRMED |
| 18 | `git diff --name-status` lists only allowlisted new paths | Only added files under `lab-02-voice-receptionist/`. | CONFIRMED |
| 19 | `git status --porcelain` lists 0 untracked files | Yes, after removal of a `__pycache__` file from the compare run. The run folder is outside the git tree. | CONFIRMED |
| 20 | Secret scan | 0 exact key matches and 0 `AIza` matches in the diff, the evidence, and the run-folder JSON files. | CONFIRMED |
| 21 | No added line sets a bar, floor, threshold, or routing threshold | The measurement sets `measurement_bar` and `routing_threshold` to null. | CONFIRMED |
| 22 | Live run evidence | Recorded in section 7. | CONFIRMED |
| 23 | CI on the PR head, 9 checks green | Not run. The builder does not push. Delivery Engineer owns the git hop. | OPEN |
| 24 | Handoff manifest, `.sha256`, `diff.patch`, mode 444 | Written after this commit. See the manifest. | CONFIRMED |
| 25 | Cost-ledger row | Appended after this commit. | CONFIRMED |

## 3. Scope self-check

New files, all under `lab-02-voice-receptionist/`:
- `docs/engineering/lab02-scope-b-speech-plan-2026-12-22.md`
- `src/speech_models.py`
- `src/gemini_speech_client.py`
- `src/gemini_speech_adapters.py`
- `src/run_scope_b_speech.py`
- `tests/compare_scope_b_speech.py`
- `src/tests/test_scope_b_speech.py`
- `docs/engineering/returns/RT-L02-SCOPE-B-SPEECH-return.md`
- `docs/engineering/returns/evidence-scope-b-speech/` (`measurement.json`, acceptance, can-fail, advisor reviews, commit order, files touched, ledger summary, secret scan, and the two verification scripts)

Edited files: none. Outside the git tree: `/workspace/runs/lab02-scope-b-speech/`, `/workspace/handoffs/L02-SCOPE-B-SPEECH/`, and the seat scratch folder.

## 4. Out-of-scope follow-ups

- CI check 23 waits for the Delivery git hop.
- The 6 caller turns that the loop did not reach (section 7) are a follow-up for Mesh. A separate STT pass over all 124 caller WAV files would make the transcript counts comparable with the small real test.
- The compare script lists successful calls on a fallback model as fallback entries. A follow-up can limit that list to failed tries with a fallback reason.
- Optional Packet 2 (`L02-SPEECH-VARIANTS`) waits for Russell.
- Identity drops stay findings. No loop change.

## 5. Can-fail proofs

Command: `python3 -B run_canfail.py` in scratch copies of clean exports. Output in `evidence-scope-b-speech/canfail-748cd880.txt`:

```
CANFAIL (a) RED CONFIRMED: exact_match=123/124, L02-C01 verdict=NO_MATCH
CANFAIL (b) RED CONFIRMED: SpendCapReachedError (spend cap reached), calls=0
CANFAIL (c) RED CONFIRMED: AllModelsExhaustedError (all models exhausted), calls=1
CANFAIL (d) RED CONFIRMED: LedgerCorruptedError (bad JSON on line 1: duplicate JSON key: 'estimated_usd'), calls=0
CANFAIL (e) CONFIRMED: base rc=1 (RED), head rc=0 (GREEN)
ALL_5_CANFAIL_PROOFS_PASSED
```

## 6. CB-1 file rule and run folder rule

- CB-1 file rule: if the ledger file is not valid UTF-8, the client refuses with 0 calls and does not append. The same holds if the file is UTF-8 with no JSON-object line. The file keeps its bytes. The client appends a `ledger_damaged` row only to a damaged JSONL ledger. A refusal row after a truncated line starts on its own line. CONFIRMED by the damaged-ledger test.
- Run folder rule: the run folder is `/workspace/runs/lab02-scope-b-speech/`, outside the git tree. Lab 02 has no `.gitignore`, and none was added. The runner refuses a `--run-dir` or `--ledger` path inside the worktree. CONFIRMED by `test_worktree_guard` and by `git status`.

## 7. Bounded real speech run

Run folder: `/workspace/runs/lab02-scope-b-speech/`. Ledger: `spend-ledger.jsonl`, sha256 `58cb7a73d62c97224ce5f538c834d71bd26b8ebc09d0e1be67cd278529979366`, 177882 bytes.

| Try | Time (CT) | Result | Rows | Estimated USD |
|---|---|---|---|---|
| 1 | 1:29 PM to 1:31 PM | Stopped: all TTS models exhausted. Each of the 4 TTS models returned HTTP 429 within 87 s. 36 caller WAV files made. | 42 | 0.030992 |
| 2 | 1:34 PM to 2:19 PM | Completed with `--resume --tts-min-interval-s 6.5`. Exit observed as completion, with `run-output.json` written. | 387 | 0.511365 |

The brief allows one rerun after a network or HTTP 429 failure. Try 1 failed for HTTP 429. OBSERVED.
Deviation: try 2 added client-side TTS pacing (`--tts-min-interval-s 6.5`) to avoid the per-minute 429 limit. The fallback-on-429 rule did not change. The pacing flag is new in `748cd880`. `gemini-4-neon` reviewed it: CLEAN.

Call counts (both tries): 429 ledger rows, 428 call rows, 417 ok, 11 failed calls, 1 `all_models_exhausted` row. CONFIRMED from the ledger.
- Caller TTS: 124 WAV files. Models: `gemini-3.1-flash-tts-preview` 85, `gemini-3.8-flash-lite-tts` 21, `gemini-3.8-flash-tts` 11, `gemini-2.5-flash-preview-tts` 7.
- STT: 118 calls, all `gemini-3.5-flash`, 0 fallback. The loop ended 6 cases early with `refused_identity`. So it did not reach 6 later caller turns. The turns are `L02-C07` t8, `L02-C11` t11, `L02-W3-T1` t10, `L02-W3-T4` t10, and `L02-W3-M4` t9 and t11. OBSERVED.
- Receptionist TTS: 163 WAV files. Models: `gemini-2.5-flash-preview-tts` 80, `gemini-3.8-flash-lite-tts` 62, `gemini-3.8-flash-tts` 21.
- Probes: 12 receptionist sample checks with `gemini-3.5-flash`.
- Fallbacks: 7 HTTP 429 rows, 4 no-audio rows (HTTP 200 with no audio), 1 `all_models_exhausted` row. After a model was exhausted, later calls skipped it and used the next model in the list. CONFIRMED from the ledger.
- Audio manifest sha256 `0a920c753b5d5d540796ebefd23d2cd01e125c4792e8b2aeb3023bd0d677a722`. 0 sha256 or byte mismatches. `run-output.json` sha256 `27d9afb17ad15e3670374c297012c041c5d11e4d9dc9a7c7b2eeeabdd657a8f3`. Transcripts sha256 `21a3ff77d00b3415f0f05acea4ae6dca615dff6066a8d0463deac45584888bbc`.

Measurement (`evidence-scope-b-speech/measurement.json`), with Wilson 95% intervals:

| Measure | Count | Wilson 95% |
|---|---|---|
| Exact transcript match | 29/118 | [0.1769, 0.3306] |
| Normalized transcript match | 78/118 | [0.5717, 0.7401] |
| WP-1 MATCH | 13/20 | [0.4329, 0.8188] |
| WP-3 MATCH | 12/15 | [0.5481, 0.9295] |
| All 35 MATCH | 25/35 | [0.5495, 0.8367] |
| Scope A all 35 MATCH (script text) | 34/35 | [0.8547, 0.9949] |

- Identity-drop count: 3 of 31 identity turns (`L02-C11` Lindqvist to Lindquist, `L02-W3-T1` Hartmann to Hartman, `L02-W3-T4` Svensson to Svennson). The compare script counts a changed last-name spelling as a drop. OBSERVED.
- `refused_identity` count: 11. Scope A has 2 (`L02-C04`, `L02-C05`). The 9 extra cases are `L02-C06`, `L02-C07`, `L02-C08`, `L02-C11`, `L02-C12`, `L02-C18`, `L02-W3-T1`, `L02-W3-T4`, `L02-W3-M4`. OBSERVED.
- Unverified calendar change count: 0. CONFIRMED.
- Receptionist TTS sample check: 12 files, 6 exact matches, 7 normalized matches. The differences are formatting (for example `12th` for `12`). OBSERVED.
- Ledger total: estimated $0.542357. Under the cap. All USD figures are estimates at Standard rates, not actual charges.

## 8. Comparison with the small real test

Small real test, `gemini-3.5-flash`: exact 38/124 [0.232, 0.392], normalized 93/124 [0.667, 0.818], WP-1 17/20, WP-3 11/15, all 35 28/35 [0.641, 0.900].

| Measure | Small real test | This run | Difference |
|---|---|---|---|
| All 35 MATCH | 28/35 | 25/35 | -3 cases |
| WP-1 MATCH | 17/20 | 13/20 | -4 cases |
| WP-3 MATCH | 11/15 | 12/15 | +1 case |
| Normalized transcript match | 93/124 | 78/118 | lower rate |

This is a finding. Do not hide it. The all-35 intervals overlap. So the difference is not separable from run-to-run variation. Reading: cannot tell.
OBSERVED cause candidates follow. In the small real test, `gemini-3.5-flash` read the patient ID correctly on 5 cases. The cases are `L02-C06` (P 1005), `L02-C07` (P1006), `L02-C08` (P-1004), `L02-C12` (P 1010), and `L02-C18` (P1015). In this run it read P 1000, P 10 06, P-004, P101, and P-15. Each case ended as `refused_identity`. The caller audio in this run came from different TTS models than the small real test. INFERRED: the TTS audio caused part of the loss.
Also, this run transcribed 118 turns, not 124, because the loop stopped early in 6 cases.

Limits: synthetic TTS audio, no mumble (bracket tags removed before TTS), scripted events, one completed run after one 429 rerun, 118 of 124 STT turns, and estimated costs.

## 9. Spend

Estimates at Standard rates, not actual charges.

| Lane | Model | Calls | Input tokens | Cached tokens | Output tokens | Estimated USD |
|---|---|---|---|---|---|---|
| Builder | `gemini-4-helium` | 61 | 1403642 | 1102443 | 112502 | 1.378249 |
| Advisor | `gemini-4-neon` | 23 | 519923 | 361382 | 31146 | 0.997021 |
| Real speech run | speech models | 428 | 17880 | n/a | 50690 | 0.542357 |
| Total | | | | | | 2.917627 |

The packet total estimate is $2.917627 of the $25 carried cap. Response models: `gemini-helium` for every `gemini-4-helium` turn, `gemini-4-neon` for every advisor turn. CONFIRMED from the capture files.

## 10. Advisor review

- Round 1 on `9aea9632`: 3 BLOCKER, 2 MAJOR, and minor findings. Fixed in `c71a7663`.
- Round 2 on `c71a7663`: CLEAN.
- Round 3 on `748cd880` (pacing flag and resume model recovery): CLEAN, with 2 non-blocking notes.

## 11. Judgment loop

- Intake: in scope. Out of scope items are in section 4.
- Self-verify: clean-export rerun, sha256 checks, secret scan, and manifest checksum.
- Return: HELD, with the findings in sections 7 and 8.
