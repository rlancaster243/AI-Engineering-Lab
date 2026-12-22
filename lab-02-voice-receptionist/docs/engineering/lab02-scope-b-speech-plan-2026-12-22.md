[register: ste-core]
# Packet plan: L02-SCOPE-B-SPEECH (Lab 02 Scope B real Gemini STT and TTS)

Date: 2026-12-22.
Base commit: `da5b28c116b22ef1180185dae58a376639a2537a` (`main`, merge of PR 47).
Branch: `gemini/lab02-scope-b-speech`. Local commits only. No push, no PR, no comment, no clone.
Brief: `/workspace/labs-02-05/briefs/L02-SCOPE-B-SPEECH.md` (sha256 `9bb007b30a971c847777606e4c22894fc8943f7564d67e5e90d43313f7b7e8d2`).
Source plan: `/workspace/labs-02-05/plan/lab02-scope-b-speech-plan.md` (sha256 `109deaa308d4da922b471c7b6e259e168ade87832d63c7913fda6b8f91452c69`).
Spend cap: $25 carried cap for the builder lane and the real run together. All spend figures are estimates at Standard rates, not actual charges.
Measurement bar: none. Routing threshold: none.

## 1. Objective and scope

Add real Gemini speech-to-text (STT) and text-to-speech (TTS) to `lab-02-voice-receptionist/` as an opt-in Scope B path.
Keep offline fake STT and fake or file TTS as the default CI path at $0.
Add new files only under `lab-02-voice-receptionist/`. Keep every earlier file byte-identical to `da5b28c1`. Do not add a `.gitignore` file. Do not edit workflow files, the root `README.md`, or any other lab. Do not import Lab 03 code.

## 2. Items and output paths

All committed paths are new files under `lab-02-voice-receptionist/`:

| Item | Content | Path |
|---|---|---|
| P | Packet plan (Commit 1 only) | `docs/engineering/lab02-scope-b-speech-plan-2026-12-22.md` |
| C | Multi-model Gemini speech client, hardened ledger, and spend cap | `src/gemini_speech_client.py` |
| M | STT and TTS model registry with prices, response shapes, and fallback order | `src/speech_models.py` |
| A | `GeminiSTT` and `GeminiTTS` adapters | `src/gemini_speech_adapters.py` |
| R | Opt-in runner CLI | `src/run_scope_b_speech.py` |
| K | Compare script (the only file that reads `expected_outcome`) | `tests/compare_scope_b_speech.py` |
| T | Offline mocked-transport unit tests (run by CI `unittest discover`) | `src/tests/test_scope_b_speech.py` |
| L | Bounded real speech run measurement and evidence | `docs/engineering/returns/evidence-scope-b-speech/` |
| D | Return document | `docs/engineering/returns/RT-L02-SCOPE-B-SPEECH-return.md` |

Untracked output paths outside the git tree:
- Run folder: `/workspace/runs/lab02-scope-b-speech/` (holds caller WAV files, receptionist WAV files, audio manifest, transcripts, replay outputs, and the spend ledger).
- Ledger path: `/workspace/runs/lab02-scope-b-speech/spend-ledger.jsonl`.
- Runner guard: `src/run_scope_b_speech.py` refuses any `--run-dir` or `--ledger` path inside the git worktree. It exits 2 with 0 transport calls.
- Handoff manifest folder: `/workspace/handoffs/L02-SCOPE-B-SPEECH/` (`handoff-manifest-v1.json`, `handoff-manifest-v1.sha256`, `diff.patch`, all mode 444).

## 3. Default models and fallback lists

- Default STT model: `gemini-3.5-flash`.
- STT fallback list: `gemini-transcribe-1`.
- Default TTS model: `gemini-3.1-flash-tts-preview`.
- TTS fallback list: `gemini-3.8-flash-lite-tts`, then `gemini-2.5-flash-preview-tts`, then `gemini-3.8-flash-tts`.
- Unknown model name exits 2 before any call.
- On HTTP 429: record the failed try and mark that model exhausted for the run. Move to the next model with no backoff retry.
- On HTTP 404 or a response with no audio: move to the next model.
- On HTTP 503 or another 5xx: retry the same model up to 2 times, then move to the next model.
- If all models are exhausted: stop the run and record the error.
- STT reader accepts `parts[].audioTranscription.text` and `parts[].text`. It skips thought parts and removes a leading `thought` line.

## 4. Ledger hardening and CB-1 file rule

- API key: read only from `GEMINI_API_KEY`, send in `x-goog-api-key` header, never in the URL. Missing key exits 2 with 0 calls and writes no output.
- F2 redaction: remove the API key from every error text, transcript, and response model value before writing the ledger, a result, or the console.
- F1 fail-closed: malformed JSON, invalid UTF-8, or a non-dict row marks the ledger damaged. A missing, non-numeric, boolean, negative, NaN, infinite, or overflowing `estimated_usd` also marks it damaged. The client refuses the call with 0 transport calls. `spent()` never skips a bad row.
- F1-A duplicate keys: parse each ledger line with an `object_pairs_hook` that rejects duplicate keys in any JSON object.
- CB-1 file rule: if the ledger file is not valid UTF-8, refuse with 0 calls and keep its bytes. If it is UTF-8 with no JSON-object line (not JSONL), refuse with 0 calls and keep its bytes. Append a `ledger_damaged` refusal row only to a damaged JSONL ledger. Start the refusal row on its own line if the file lacks a trailing newline.
- Pre-call spend cap: sum the ledger before each call. If spent plus the next-call estimate can pass the cap, stop before the call. Record a `cap_stop` row.

## 5. Verification and real run plan

- Run all offline acceptance checks on a clean `git archive` export under `unshare -rn` with `GEMINI_API_KEY` unset.
- Run all 5 can-fail proofs (a through e) in scratch copies.
- After offline tests pass, execute one bounded real speech run in `/workspace/runs/lab02-scope-b-speech/` (124 caller TTS turns, 124 STT turns, 163 receptionist TTS turns, plus receptionist TTS sample check). Rerun once only on network or HTTP 429 failure.
- Record counts with Wilson 95% intervals. Record the identity-drop count, the `refused_identity` count, and the unverified calendar change count. Record fallbacks, ledger sha256, call count, and estimated spend. Compare against `/workspace/scope-b-test/report.md`.
- Identity drops are findings, not fix targets. Set no measurement bar, floor, threshold, or routing threshold.
