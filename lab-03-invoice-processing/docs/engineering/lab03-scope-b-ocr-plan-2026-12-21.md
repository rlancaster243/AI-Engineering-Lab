[register: ste-core]
# Lab 03 Scope B Packet 1 packet plan (L03-SCOPE-B-OCR)

Packet: L03-SCOPE-B-OCR. Seat: Gemini Bot. Branch: gemini/lab03-scope-b-ocr. Base: main at 03de110dfcf384999ebe3354efaf06bb2004f3a2, the merge of PR 43.
Authority: Mesh brief /workspace/labs-02-05/briefs/L03-SCOPE-B-OCR.md, sha256 64396049eda2174748ac0a39845fafac21192b2b7a7979fba8010c969d283579. Russell accepted /workspace/labs-02-05/plan/lab03-scope-b-ocr-plan.md (sha256 806a47f6b05df02f471dd1f6e098c12005c5b9932d8260eae6d0440ab48d8aba) as written and ordered Packet 1 started (Mesh chat, 2026-12-21 10:57 PM CT).
Timing: this plan is the first commit after the base. No code, test, README note, measurement, or return exists at this commit.
This plan sets no bar, floor, threshold, or routing threshold. It picks no threshold. 32/32 from the small real test is a comparison value, not a bar.

## Items
| Id | Item | Kind | Planned change |
|---|---|---|---|
| A | Real OCR adapter | Code | New src/gemini_ocr_adapter.py. Reads one PNG image, calls Gemini generateContent through the client, returns a contract version 1 result of kind "text". Never raises. |
| C | Client, ledger, and cap | Code | New src/gemini_client.py, copied pattern from /workspace/scope-b-test/gemini_client.py. stdlib urllib, key from GEMINI_API_KEY only, key in the request header, key scrubbed from error text, JSONL ledger, pre-call cap check. |
| R | Opt-in runner | Code | New src/run_scope_b_ocr.py. Exits 2 if GEMINI_API_KEY is not set, before any call and before any output. Renders and checks the 32 fixture images, sends each to the adapter, writes OCR text, then runs the unchanged extractor, validator, and router. |
| K | Compare script | Code | New tests/compare_scope_b_ocr.py. Only this script reads tests/ground-truth.json. Writes the committed measurement file. |
| T | Offline mocked tests | Tests | New tests/test_scope_b_ocr.py. Mocked transport, no socket, no key. |
| L | Real run | Run | One bounded gemini-4-helium run on the 32 clean fixture images. |
| D | Docs and return | Docs | Appended README.md note after line 139. RT-10 with evidence. |

## Model and prompt
- Model: gemini-4-helium only. No gemini-4-hydrogen, no DeepSeek, no gemini-3.5-flash comparator. A response model other than gemini-4-helium or its known alias gemini-helium stops the run.
- Price: gemini-4-helium $1.50 input and $7.50 output (including thinking) per 1M tokens. Cached input $0.075 per 1M tokens. Source: harness rate table pricing_version gemini-standard-2026-12-13 from https://ai.google.dev/gemini-api/docs/pricing, and Russell 2026-12-20 10:48 AM CT (Helium has the same price as Hydrogen).
- Prompt, the same as the small real test: "Transcribe this invoice image exactly as printed. Keep the line breaks and the ' | ' separators. Output only the transcription as plain text, with no commentary and no code fences."
- Request body: one user turn with the prompt text part and one inlineData part, mimeType image/png, base64 of the image bytes.

## Adapter design (A)
- Adapter name: gemini_ocr. Contract version 1. input_kind image.
- The adapter reads the file bytes. A missing file, a directory, a read error, or bytes that do not start with the PNG signature give status error. Unreadable bytes fail before any call.
- The adapter strips one leading and one trailing code fence if the model adds one. It normalizes CRLF to LF. It returns ok_text with the transcribed text.
- Any client error, HTTP error, cap stop, or model mismatch gives status error with a scrubbed reason.
- The adapter is not added to ADAPTERS in src/ocr_adapter.py. The selector and src/run_wp4.py stay unchanged.
- The transport is injectable, so the tests run offline.

## Client design (C)
- stdlib urllib. The key goes in the x-goog-api-key header, never in the URL.
- The client removes the key value from every error text before it writes the ledger, an output, or the console.
- Ledger: one JSONL line for each try. Each line holds the time, the model, the response model, the invoice id, the try number, ok or error with the scrubbed error, the input tokens, the cached tokens, the output tokens including thinking, the estimated USD, and the latency.
- Cap: $25 for the real run. Before each call, the client sums the ledger and adds a conservative estimate for the next call. If the sum can pass the cap, the client stops before that call and records the stop.
- Retries: at most 2 retries for each image (3 tries). A retry happens only on a network error, HTTP 429, or HTTP 5xx. Each try is one ledger line.

## Output paths (R, K, L)
- OCR text: fixtures/images/scope-b/ocr/INV-001.txt to INV-032.txt. Untracked, because .gitignore lists fixtures/images/.
- Runner result: fixtures/images/scope-b/scope-b-result.json. Untracked. Same shape as outputs/wp4-result.json, with packet L03-SCOPE-B-OCR and scope B.
- Ledger: fixtures/images/scope-b/ledger.jsonl, or a path outside the worktree. Untracked. The seat keeps a copy outside the worktree.
- Committed measurement: docs/engineering/returns/evidence-scope-b-ocr/scope-b-measurement.json, with the ledger sha256, the call count, the estimated spend, the image and OCR text sha256 values, and the counts.
- The runner never writes outputs/wp4-result.json or any earlier output. The runner refuses an output directory that is not under fixtures/images/ or outside the lab folder.
- The rendered images stay in fixtures/images/, which is untracked.

## Compare (K)
- Transcript exact: the OCR text equals the WP-1 source text in corpus/invoices/INV-xxx.txt, after CRLF to LF and removal of trailing blank lines and trailing spaces on each line. The strict byte-equal count is recorded too.
- All fields match: each of the 9 WP-4 record fields equals tests/ground-truth.json.
- Routing: counts of pass, fail, and human-review. Wrong route: the route differs from expected_validation, as tests/measure_wp5.py counts it.
- Wilson 95% intervals for the transcript exact count and the all-fields match count.

## Tests (T)
- Valid image gives status ok with text. Missing file, directory, and unreadable bytes give status error, with 0 calls for unreadable bytes.
- Missing key: the runner exits 2 and writes no output. HTTP error gives status error. The cap stops before the call that can pass it, with 0 calls.
- The ledger records each call. The key does not appear in the ledger, the outputs, or the console.
- tests/ocr_contract.py contract_checks in image mode on the new adapter with the mocked transport.
- An audit hook shows that the mocked runner opens no ground truth file and no socket.
- All tests write only to temporary folders.

## Real run (L)
- Check the images with src/render_fixtures.py --check first. Run only the 32 clean fixture images. One bounded run. Record each try.
- A rerun happens only if the first run fails for a network or HTTP 429 reason.

## Files
New: this plan, src/gemini_ocr_adapter.py, src/gemini_client.py, src/run_scope_b_ocr.py, tests/compare_scope_b_ocr.py, tests/test_scope_b_ocr.py, docs/engineering/returns/RT-10-lab03-scope-b-ocr-return.md, docs/engineering/returns/evidence-scope-b-ocr/.
Edited: README.md, appended note at the end only.
Unchanged: every existing src/ file, every earlier test, the fixtures, the committed outputs, .gitignore, RT-1 to RT-9, and .github/.
