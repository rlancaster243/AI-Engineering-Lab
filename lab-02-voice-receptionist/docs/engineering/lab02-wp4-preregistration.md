[register: ste-core]
# Lab 02 WP-4 pre-registration: adapter layer first (Scope A)

Brief `L0205-W4-L02-WP4`, sha256 `eb28b43b9d6f27c7ed9ad1b1c120d7df1443806d8aa015b43ec24c4877f610dd`. Plan `/workspace/labs-02-05/plan/02-full-plan.md`, sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`. Authority: Russell chose "Issue all three WP-4 briefs as Scope A, with a $25 Gemini spend cap each" (Mesh chat, 2026-12-20 11:54 PM CT). Builder: Gemini Bot. Branch `gemini/lab02-wp4`, base `main` at `0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1`.

This file is written and committed BEFORE any WP-4 code, contract test, audio fixture, or WP-4 command exists, and before the first scored WP-4 run. A later change to a rule or an expected result in this file is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier. Lab 02 touches identity and calendar mutation.

## 1. Scope
- Build Scope A only: one adapter interface for STT, one for TTS, and one for the calendar, behind the method signatures of `FakeSTT`, `FakeTTS`, and `FakeCalendar`. The fake adapters implement the interfaces. An adapter selector names the adapter in use. An audio fixture layout holds a manifest of sha256 values. A TTS step writes the receptionist text to local audio files. Contract tests check each adapter. Stdlib unit tests cover the new code.
- Scope B is not built: no real STT, no real TTS, no private calendar engine, and no caller audio made with a picked TTS.
- No package install, no model weight download, no paid service, no GPU, no GCP, no network, no public endpoint.
- stdlib Python only.
- The loop (`src/loop.py`), the tool layer (`src/tools.py`), `src/harness.py`, the scorer, `src/nlu.py`, `src/turnlog.py`, and the WP-2 and WP-3 runners do not change. The WP-4 path adds new modules and wraps adapters from outside.
- Protected files do not change: `tests/caller-test-set.json`, `tests/golden-subset.lock.json`, `tests/check_caller_test_set.py`, `tests/tests/`, `tests/wp3-failure-cases.json`, `src/patients.json`, `src/patients-wp3.json`, the WP-2 and WP-3 return files, and their evidence.

## 2. Adapter contracts (fixed)
- STT interface `STTAdapter`: method `listen()`. It returns `{"kind": "caller", "text": str}`, `{"kind": "event", "event": str}`, or `{"kind": "hangup"}`. A failure raises `AdapterError`.
- TTS interface `TTSAdapter`: methods `speak(text, lang="en")` and `stop()`. A failure raises `AdapterError`.
- Calendar interface `CalendarAdapter`: methods `read_bookings()`, `free_slots()`, and `apply(change)`. A failure raises `AdapterError`.
- Each adapter error becomes an observation in the tool layer or the loop, never a crash.
- The identity check and the read-back check stay in `tools.ToolLayer`. No adapter and no selector can turn them off.
- An adapter that writes audio writes only under the output directory, which is local. No adapter opens a socket or a listener.

## 3. Selector (fixed)
- Names: STT `fake`, TTS `fake` and `file`, calendar `fake`. The default is `fake` for all three. The name `file` is the Scope A TTS step: it wraps `FakeTTS` and also writes each spoken receptionist text to a local WAV file.
- Any other name, including a real engine name, is refused with exit 2 until the Scope B pick.
- The return records which adapter each run used.

## 4. Audio fixture plan (fixed)
- Layout: `lab-02-voice-receptionist/audio/fixtures/` with `manifest.json` (schema `lab02-wp4-audio-manifest-v1`, a list of `{path, sha256, bytes}`) and a README. Scope A commits an empty file list, because no caller audio exists and Scope B makes it with the picked TTS.
- The TTS step writes receptionist audio under the output directory as 8 kHz, 8-bit, mono PCM WAV. Each sample comes from a deterministic tone whose pitch depends on the character codes of the text. This is not speech. It is a placeholder that proves the local file path.
- A manifest check compares each listed file with its sha256. A mismatch or a missing file fails the check.
- The WP-1 and WP-3 cases are text scripts (`"audio_form": "text_script"`). No audio is synthetic caller speech in Scope A.

## 5. One WP-4 command (fixed)
```
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp4.py [--stt fake] [--tts fake|file] [--calendar fake] [--out DIR] [--latency-out FILE]
```
It runs the loop and the scorer on the 20 WP-1 cases and the 15 WP-3 cases with the selected adapters. It records results, the adapters in use, the audio files written with their sha256 values, and the manifest check. It exits 0 when the run completes, whatever the per-case results. It exits 2 when it cannot start. It sets no bar.

## 6. Latency (fixed)
- Per stage: STT (`listen`), the loop, and TTS (`speak` and `stop`). CPU time from `time.process_time`, in seconds, summed per stage and per case.
- Timing wrappers sit outside the adapters. Turn logs and scorer results hold no timing value.
- Latency goes to a separate file named by `--latency-out`, never into the deterministic results. The record names the CPU model from `/proc/cpuinfo`. No GPU. No latency budget.

## 7. Expected results (fixed before the first scored run)
1. The WP-1 checker exits 0.
2. The unit tests in `src/tests/` pass, and the WP-1 unit tests in `tests/tests/` pass. This includes the new WP-4 tests.
3. `src/run_lab02_wp3.py` exits 0. The WP-1 cases give 19 of 20 MATCH, with only `L02-C17` NO_MATCH. The WP-3 cases give 15 of 15 MATCH.
4. The WP-4 command with the default fake adapters exits 0 and gives the same per-case results as `src/run_lab02_wp3.py`: WP-1 19 of 20 MATCH with only `L02-C17` NO_MATCH, WP-3 15 of 15 MATCH. Its turn logs are byte-identical to the WP-3 runner turn logs.
5. The WP-4 command with `--tts file` exits 0 and gives the same per-case results and the same turn logs as the fake path.
6. The contract tests pass for `FakeSTT`, `FakeTTS`, the file TTS step, and `FakeCalendar`.
7. Two runs of the WP-4 command with the fake adapters give byte-identical results (`scorer-results.json`, `wp4-results.json`, and the turn logs).
8. Can-fail proof, in a scratch copy: one adapter raises an error on every call, or a contract is broken. A contract test or a unit test reports the failure. A scratch copy with the identity guard off lets a mutation happen before identity, and a unit test reports it.
9. The code opens no network listener and calls no cloud speech service. Audio stays in local files.
10. `git diff --name-only 0d5ae22f..HEAD` lists only paths under `lab-02-voice-receptionist/`.

## 8. Clean checkout rule
Each acceptance check passes on a clean `git archive` export of the head. Every file that an acceptance check reads is committed. No acceptance check reads an untracked audio file.
