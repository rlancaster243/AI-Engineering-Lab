[register: ste-core]
# RT-L02-WP4: Lab 02 WP-4 return bundle, Scope A (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The Neon advisor passes are separate model sessions, not independent humans. The brief names CodexBot as the second reader (read-only).
Work stops at the WP-4 Scope A checkpoint. Scope B, WP-5, and WP-6 were not started. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU: Intel(R) Xeon(R) Processor. No GPU, no GCP, no paid service besides the Gemini harness build and review calls, no real STT, TTS, or calendar, no public endpoint.
Tier: OPEN. Strict Tier 2 applies, because Lab 02 touches identity and calendar mutation.

## Requested (brief `L0205-W4-L02-WP4`, quoted)
"Build the Lab 02 WP-4 real dependency swap: real local speech-to-text (STT), real local text-to-speech (TTS), and a private calendar." The brief issues Scope A only: "Build Scope A. Do not build Scope B."
Authority: Russell chose "Issue all three WP-4 briefs as Scope A, with a $25 Gemini spend cap each" (Mesh chat, 2026-12-20 11:54 PM CT).
Brief sha256 `eb28b43b9d6f27c7ed9ad1b1c120d7df1443806d8aa015b43ec24c4877f610dd`: CONFIRMED before the start. Plan sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`: CONFIRMED.
Base: `main` at `0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1`. Branch `gemini/lab02-wp4`.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form, first commit after the base | `docs/engineering/lab02-wp4-preregistration.md` |
| Adapter interfaces `STTAdapter`, `TTSAdapter`, `CalendarAdapter`. The fakes are registered as virtual subclasses, so `src/adapters.py` did not change. | `src/adapter_interfaces.py` |
| Contract checks for STT, TTS, the calendar, and the tool-layer guards | `src/adapter_interfaces.py` |
| Adapter selector. Defaults are fake. TTS also allows `file`. Other names exit 2. | `src/adapter_select.py` |
| Audio fixture layout and manifest check | `audio/fixtures/manifest.json`, `audio/fixtures/README.md`, `src/audio_files.py` |
| TTS step that writes receptionist text to local WAV and text files (`FileTTS`) | `src/audio_files.py` |
| Per-stage CPU timing wrappers | `src/latency.py` |
| One WP-4 command | `src/run_lab02_wp4.py` |
| stdlib unit tests, 21 WP-4 tests | `src/tests/test_wp4_adapters.py` |
| Evidence: clean run, can-fail proof, commit order, CLI sessions | `docs/engineering/returns/evidence-wp4/` |

Paths in this table are relative to `lab-02-voice-receptionist/`.

## Pre-registration order (OBSERVED)
- The pre-registration form is in commit `33748a13e4598ccf4879496985846f3e8387d4a7` (2026-12-20 11:57:06 PM CT). It is the first commit after the base `0d5ae22f`. It adds one file and no code.
- The first build session started after that commit and ended at 11:58:19 PM CT. The first WP-4 code is in commit `6b2d6c79f9f3a95d540565869f2dd75a7030e1be` (2026-12-21 12:04:42 AM CT).
- See `evidence-wp4/commit-order.txt`. CONFIRMED by `git log`.

## One command
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp4.py [--stt fake] [--tts fake|file] [--calendar fake] [--out DIR] [--latency-out FILE]
```
It runs the loop and the scorer on the 20 WP-1 cases and the 15 WP-3 cases with the selected adapters. It prints the adapters in use, one line per case, and a summary per set. It writes turn logs, `scorer-results.json`, and `wp4-results.json` to a temp directory, or to `--out DIR`. With `--tts file`, it writes receptionist audio under `<out>/audio/` and an `audio-manifest.json`. With `--latency-out FILE`, it writes the per-stage CPU time to that file only. It exits 0 when the run completes. It exits 2 when it cannot start. A case mismatch is a recorded result, not a command failure.

## Adapters used (OBSERVED)
| Run | STT | TTS | Calendar |
|---|---|---|---|
| WP-4 command, default | `fake` (`FakeSTT`) | `fake` (`FakeTTS`) | `fake` (`FakeCalendar`) |
| WP-4 command, `--tts file` | `fake` (`FakeSTT`) | `file` (`FileTTS`, writes placeholder WAV files, not speech) | `fake` (`FakeCalendar`) |
| `src/run_lab02_wp3.py` | `FakeSTT` | `FakeTTS` | `FakeCalendar` |

## Acceptance (OBSERVED on a clean `git archive` export of `8ddd8eb14fbd7f77b0981e8e0db2e933a0676811`, 2026-12-21 12:10:50 AM CT)
Full output: `evidence-wp4/clean-run.txt`. This return file and its evidence were added after that commit. The final clean-export run on the head that holds this file is recorded outside the repo, in `/workspace/handoffs/L0205-W4-L02-WP4/acceptance-final.txt`.
1. WP-1 checker: `SUMMARY: 8/8 check groups passed, 0 failed`, exit 0. CONFIRMED.
2. Unit tests in `src/tests/`: `Ran 201 tests ... OK`, exit 0. This is the 180 WP-2 and WP-3 tests plus 21 new WP-4 tests. WP-1 unit tests in `tests/tests/`: `Ran 122 tests ... OK`, exit 0. No existing test changed. CONFIRMED.
3. `src/run_lab02_wp3.py` exits 0. WP-1: `19/20 MATCH`, only `L02-C17` NO_MATCH. WP-3: `15/15 MATCH`. CONFIRMED.
4. WP-4 command, default fake adapters: exit 0. WP-1: `19/20 MATCH`, only `L02-C17` NO_MATCH on `actions`. WP-3: `15/15 MATCH`. The turn logs and `scorer-results.json` are byte-identical to the WP-3 runner output. CONFIRMED. The WP-4 command with `--tts file` exits 0 with the same results and byte-identical turn logs. CONFIRMED.
5. Contract tests pass for `FakeSTT`, `FakeTTS`, `FileTTS`, and `FakeCalendar`. The tool-layer guard contract passes for `FakeCalendar`. CONFIRMED.
6. Scope B only: skipped. See "Scope B items skipped".
7. Can-fail proofs: see below. CONFIRMED.
8. No network: the WP-4 modules import no `socket`, `urllib`, `http`, or `requests`, and call no `subprocess`. A grep of `src/` finds no network import. Audio is written only under the output directory. A unit test greps the WP-4 modules. CONFIRMED.
9. `git diff --name-only 0d5ae22f HEAD` lists only new paths under `lab-02-voice-receptionist/`. Protected files changed: 0. CONFIRMED.
10. Two WP-4 runs with the fake adapters: `scorer-results.json`, `wp4-results.json`, and the turn logs are byte-identical. `scorer-results.json` sha256 `e7649505075957c4b66596df375ecd8234f5a7be0f456b4b7e3b12059d2ea96b`. `wp4-results.json` sha256 `92635db0166b788b749c0272579cb05ac0c7b366239eeabee277550c9617def6`. CONFIRMED.
11. Latency, CPU time (`time.process_time`), fake path, 35 cases: STT 0.000153 s, loop 0.013398 s, TTS 0.000227 s, calendar 0.000163 s. File TTS path: STT 0.000221 s, loop 0.017527 s, TTS 0.476905 s, calendar 0.000220 s. CPU: Intel(R) Xeon(R) Processor. No GPU. OBSERVED. Timing values change between runs, so they are not part of the byte-identical check.
12. No measurement bar and no latency budget is set. The latency record has `"budget": null`. CONFIRMED.
13. No dependency that the brief does not name is used. stdlib only. CONFIRMED.

## Per-case scorer results (OBSERVED, clean export of `8ddd8eb`)
| Adapter path | WP-1 MATCH | WP-1 NO_MATCH | WP-3 MATCH | WP-3 NO_MATCH |
|---|---|---|---|---|
| fake / fake / fake | 19/20 | `L02-C17` (`actions`, FU-W2-3) | 15/15 | none |
| fake / file / fake | 19/20 | `L02-C17` (`actions`, FU-W2-3) | 15/15 | none |

WP-1 MATCH ids: `L02-C01` to `L02-C16`, `L02-C18` to `L02-C20`. WP-3 MATCH ids: `L02-W3-T1` to `T4`, `L02-W3-O1` to `O4`, `L02-W3-M1` to `M7`.
The file TTS path wrote 174 WAV files and 174 text files. Their manifest check: `ok: True, checked: 174`. The audio is a deterministic tone, not speech.

## Can-fail proof (OBSERVED, scratch copies of the clean export of `8ddd8eb`)
Full output: `evidence-wp4/canfail-proof.txt`.
1. CF-1: `FakeSTT.listen` raises `AdapterError` on every call. The WP-4 command exits 0, as designed, and records WP-1 `0/20 MATCH` and WP-3 `0/15 MATCH`. The unit tests report `FAILED (failures=61, errors=7)`, exit 1.
2. CF-2: the calendar stops refusing a taken slot. The contract and calendar tests report `Ran 13 tests ... FAILED (failures=4)`, exit 1.
3. CF-3: the tool-layer identity guard is off by default. The unit tests report `FAILED (failures=4)`, exit 1, including `test_tool_layer_guard_contract_passes_for_fake_calendar`. The WP-4 command still gives 19/20 and 15/15, because the loop itself does not try to mutate before identity on these scripts. The unit tests catch this break.
4. CF-4: the tool-layer read-back guard is off by default. The unit tests report `FAILED (failures=8)`, exit 1.
5. CF-5: the written audio manifest lists one file with a wrong sha256. The manifest check reports `ok: False` with a sha256 mismatch, exit 1.

## Scope B items skipped
- Deliverable 6, Scope B part: local audio files for the caller turns of the WP-1 and WP-3 cases, made with the picked TTS. Skipped.
- Deliverable 7, Scope B: the picked local STT, the picked local TTS, and the picked private calendar behind the interfaces. Skipped.
- Acceptance 6, Scope B only: the WP-4 command through the real adapters, with match counts and STT transcript differences. Skipped.
- The dependency pick and any package or model weight for it. Skipped. The pick stays OPEN for Russell.

## Packages, model weights, and audio files
- Packages installed: none. Model weights downloaded: none.
- Committed audio files: none. The committed fixture manifest lists 0 files.
- Generated audio: 174 placeholder WAV files and 174 text files per `--tts file` run, written to a temp output directory outside the repo. Not committed.

## Carried follow-ups
| Id | WP-4 scope? | What WP-4 did |
|---|---|---|
| DEV-1 (WP-3) | No | Recorded only. |
| FU-W2-1b | No | Carried. Not changed. |
| FU-W2-1c | Only if WP-4 changes that test | Carried. WP-4 did not change that test. |
| FU-W2-1d | Only if WP-4 touches that code | Carried. WP-4 did not touch that code. |
| FU-W2-3 | No | Carried. `L02-C17` stays NO_MATCH. The WP-1 expected actions did not change. |
| FU-W3-1 | No | Carried. Not changed. |
| FU-W3-2 | Only if WP-4 changes the tool layer | Carried. WP-4 did not change `src/tools.py`. |
| FU-W2-4 | No | Carried. No CI change. |

## Deviations
- None against the pre-registration. The pre-registration file did not change after its commit.
- Note: `run_lab02_wp4.py` repeats the case setup of `src/harness.py`. The harness builds the fakes itself. WP-4 does not edit it. A unit test checks that the WP-4 turn logs stay byte-identical to the WP-3 runner.

## Known limits (recorded, not fixed)
- The loop stage CPU time includes the calendar adapter time, as pre-registration section 6 fixes. The calendar time is also listed on its own line. Advisor round 1 item 4.
- `CalendarAdapter` adds `snapshot()` with a default that copies `read_bookings()`. The tool layer needs it. The brief lists six method signatures. This adds one more method to the calendar contract.
- The Scope A placeholder WAV is a tone, not speech. It proves the local file path only.
- WP-4 turn logs record `"unread_script_items": null` for an STT adapter without `remaining`. The fake adapter has `remaining`, so the fake logs are unchanged.

## Review rounds (OBSERVED)
- Round 1 (`gemini-4-neon`, on the uncommitted build): 3 MAJOR (no reusable tool-layer guard contract and no `snapshot` in the calendar contract, `FileTTS` write errors not `AdapterError`, weak `free_slots` and change checks), 2 MINOR (calendar time inside the loop stage, manifest path escape and bool bytes), 1 MINOR (`remaining` on other STT adapters), 1 NIT (selector argument checks). All fixed before `6b2d6c7`, except the loop stage item, which follows the pre-registration.
- Round 2 (`gemini-4-neon`): 1 MAJOR (`FileTTS` changed the inner adapter before a failed write), 1 MINOR (the bool-bytes test could not fail), 1 NIT. All fixed in `ea5749b`. A misplaced `snapshot` key from that fix was corrected in `8ddd8eb`.
- Round 3 (`gemini-4-neon`, on `8ddd8eb`): "no findings".

## Scope self-check
`git diff --name-only 0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1..HEAD`:
- `lab-02-voice-receptionist/audio/fixtures/README.md`
- `lab-02-voice-receptionist/audio/fixtures/manifest.json`
- `lab-02-voice-receptionist/docs/engineering/lab02-wp4-preregistration.md`
- `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP4-return.md`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp4/canfail-proof.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp4/clean-run.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp4/cli-sessions.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp4/commit-order.txt`
- `lab-02-voice-receptionist/src/adapter_interfaces.py`
- `lab-02-voice-receptionist/src/adapter_select.py`
- `lab-02-voice-receptionist/src/audio_files.py`
- `lab-02-voice-receptionist/src/latency.py`
- `lab-02-voice-receptionist/src/run_lab02_wp4.py`
- `lab-02-voice-receptionist/src/tests/test_wp4_adapters.py`

No existing file changed. No file under `lab-01-document-assistant/`, `lab-03-invoice-processing/`, `lab-04-research-assistant/`, `lab-05-evaluation-platform/`, the root `README.md`, or `.github/` changed. No push, no PR, no merge, no amend, no rebase.

Outside the worktree:
- `/workspace/gemini-wp6-inspect/lab-clone`: `git fetch origin` updated the refs. The plain fetch failed with "could not read Username", so the fetch ran again with the existing `gh` credential helper. The worktree and branch `gemini/lab02-wp4` were added there.
- `/workspace/swarm/wt/gemini/lab02-wp4-seat/`: harness copy, prompts, captured responses, scripts, scratch exports, and can-fail copies.
- `/workspace/swarm/wt/gemini/logs/lab02-wp4.budget.jsonl`: harness budget log.
- `/workspace/handoffs/L0205-W4-L02-WP4/`: final acceptance output, diff, Handoff Manifest, and STE lint output.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.

## Follow-ups
1. Scope B waits for the dependency pick by Russell, with a spend cap.
2. Carried follow-ups above stay open.
3. Hand the Handoff Manifest to CodexBot and to the Solutions Architecture intake. Mesh routes it.
4. Delivery Engineer pushes and opens the PR. The 2-PR cap applies across the three WP-4 lanes.

## Not attempted / OPEN
- Real local STT, TTS, and private calendar: Scope B. OPEN.
- Measurement bars and latency budgets: OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- CI on a PR head: not run, because the branch is not pushed.

## Handoff Manifest
The manifest is outside the repo at `/workspace/handoffs/L0205-W4-L02-WP4/handoff-manifest-v1.json`. Its sha256 is recorded beside it.

## Spend (estimate, not an actual charge)
See the Handoff Manifest and the ledger row for the token counts and the estimate.
