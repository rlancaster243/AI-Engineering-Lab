# RT-3 — WP-3 return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check. dsh review sessions are separate model sessions, not independent humans.
Work stops at the WP-3 checkpoint. WP-4 was not started. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED. Runtime: the Mesh computer only (DEV-4): CPU, no GPU, no GCP, no hosted API, no API key.

## Requested (WP-3 fields 1, 3 and 7; field 7 is quoted)
"all chunks embedded and stored with metadata; the store rebuilds from the corpus." Observation: count stored chunks vs chunker output; re-run ingest and compare. Check: PO-4's oracle; expected result: chunk counts match, zero missing provenance. Objective (field 1): chunks embedded and stored with metadata in the file-backed store (RQ-5, INV-3). Write set: the embedder script and the store files; exclusions: retrieval, generation. The first commit of this branch records Russell's answers on card t1763s16945 (DEV-13), the WP-4 entry items and the carry-forward notes (`wp4-entry-and-carry-forward.md`).

## Attempted (what was built; partition in `lab01-wp3-partition.md`, contract in `lab01-wp3-contract.md`)
| Piece | Owner | Path |
|---|---|---|
| Local embedder (jina-embeddings-v2-small-en via onnxruntime), token guard, model download helper | w01 | `embedder/embedder.py`, `embedder/fetch_model.py`, `embedder/README.md` |
| File-backed store and the ingest pipeline | w02 | `store/store.py`, `store/ingest.py`, `store/README.md` |
| Independent store scanner (PO-4 oracle for the store) and its tests | w03 | `store/store_scan.py`, `store/tests/test_store_scan.py` |
| Tests for embedder, store, ingest, committed store, live model | w04 | `embedder/tests/test_embedder.py`, `store/tests/test_{store,ingest,committed_store,live_model}.py` |
| Model pins, runtime lock, committed store, CI steps, docs, this return, evidence, session log | integrator | `embedder/model-manifest.json`, `embedder/requirements*.txt`, `store/output/pg43-chapters-1-5.store/`, `.github/workflows/ci.yml`, `docs/engineering/` |

## Embedder choice and token limit (OBSERVED; `wp3-embedder-choice.md`, DEV-14, `evidence/wp3-token-limit-check.txt`)
Model: `jinaai/jina-embeddings-v2-small-en` revision `44e7d1d6…`, 512 dimensions, input limit 8,192 tokens (the model's own config and `sentence_bert_config.json`). Largest chunk `pg43-chapters-1-5:01:008` (844 words, lines 77 to 139) = 1,042 tokens with the model's own tokenizer (special tokens included, truncation off); the next four are 558, 509, 476 and 406 tokens. The whole book has the same maximum. The brief's stop rule (limit below about 1,100 tokens or any chunk over it) did not trigger; no choice between splitting and truncating was needed and nothing is truncated: ingest checks every chunk against the limit before embedding anything and fails with exit code 4 (no store written) if one is over; `LocalOnnxEmbedder.embed` also refuses an over-limit text; the committed store is tested in CI against the limit.

## Observed (OBSERVED, run on the Mesh computer, 2026-12-15 CT, from the repo root)
- Ingest of `tests/corpus/pg43-chapters-1-5.txt` with the real model: 151 chunks in, 151 stored, 0 dropped, 0 errors, maximum 1,042 tokens, about 6 s on CPU (`evidence/wp3-ingest-run.txt`). Store: `store/output/pg43-chapters-1-5.store/` = `records.jsonl` (1,236,871 bytes, sha256 `eb40cf9c…e5a1`) + `manifest.json` (694 bytes).
- Rebuild: two further ingest runs are byte-identical to each other and to the committed store directory (same machine, one thread, batch of one).
- Count check: stored records 151 = chunker records 151; the store's ids, source, section, ordinal, line range, text, `text_sha256` and `word_count` equal the freshly regenerated chunker output in order (`store_scan.py --expect-chunks`).
- PO-4 scan of the store (independent scanner; does not import the store, embedder or chunker code): `SUMMARY: 151 records, 0 provenance problems` (`evidence/wp3-scan-output.txt`).
- Vector cross-check (evidence only, not in CI): all 151 stored vectors against the model repository's own `model-w-mean-pooling.onnx` (normalised): max absolute difference 1.1e-7, minimum cosine 0.99999993; all 151 stored token counts equal a fresh count (`evidence/wp3-vector-crosscheck.txt`).
- Unit tests, stock python3, no model: `embedder/tests` 21 tests OK; `store/tests` 149 tests OK with 1 skipped (the live-model class, skipped because `LAB01_MODEL_DIR` is not set) (`evidence/wp3-unittest-output.txt`). Live-model run with the pinned runtime and the model: embedder 21 OK; store 155 OK, none skipped, including the 6 live tests (re-count 151 token counts, tokenizer truncation and padding off, largest chunk accepted and not truncated, five re-embedded chunks equal the stored vectors within 1e-5, two calls identical, over-limit text refused) (`evidence/wp3-live-model-output.txt`).
- Clean-interpreter run (a venv with no packages at all, which is what CI has): embedder 21 tests OK, store 149 OK with 1 skipped, the scan with regenerated chunks gives 0 problems (`evidence/wp3-clean-interpreter-run.txt`). Note: the Mesh computer's own python3 has numpy and onnxruntime installed, so the clean venv is the faithful stand-in for CI.
- Failure modes with the real model (`evidence/wp3-failure-modes.txt`): model directory missing -> exit 3, no store written (ES-3); a 9,002-token paragraph -> exit 4, nothing truncated, no store written; an unreadable file plus a good file -> exit 1, the good file stored, `failed_inputs` in the manifest; an existing complete store is byte-identical after a failed re-run (exit 3, then exit 4); missing `--out` -> exit 2; after review pass 1: an output path that is an existing non-store directory, a regular file or `.`, or whose parent is missing -> exit 5, nothing destroyed.
- Can-fail record (`evidence/wp3-can-fail-record.txt`): nine deliberate defects. Eight make tests fail: token check off by one (3 failures), no over-limit refusal in `embed` (1 error in the unit suite, and the live over-limit test then kills the process: the unguarded runtime is OOM-killed on a 9,002-token input), no sha256 check in `read_store` (1), ingest without the token guard (1), scanner without the token check (1), `write_store` replacing any non-empty directory (3), tokenizer truncation not switched off (1), one character of one stored vector changed (store suite errors, scanner exit 1, norm problem). One mutant (duplicate-id check removed) survives because it is equivalent: the duplicate (source_id, section, ordinal) check still rejects the same input.
- The WP-1 harness and the WP-2 chunker suites still pass (CI runs them; not changed).

## Class B decisions (WP-3 field 5) and what they rest on
Store format: a directory of JSON lines plus a manifest written last (plan default CH-2 / AD-1). Batching: one text per call (no padding, one CPU thread) for byte-identical rebuilds. Vectors are L2-normalised and written with 9 significant digits. See DEV-16.

## Not attempted / UNTESTED
- Retrieval, ranking, query handling, generation, the 12-of-16 bar: WP-4 and later, not started. No retrieval quality is claimed; the vectors were only checked against the model's own reference output.
- Whether this model is a good choice for retrieval on this corpus: UNKNOWN until WP-4 / XP-3.
- Rebuild on a different machine or CPU: UNTESTED (the byte-identical result is for this machine; another CPU may differ in the last digits, which is why the live test compares vectors within 1e-5 and CI does not re-embed).
- CI does not run the model (DEV-17): CI checks the committed store against its sha256, count, the regenerated chunks, the token limit and the scanner; whether the committed vectors are what the model produces rests on the Mesh computer run.
- The `fetch_model.py` download path was never run against the network by the workers or the tests (its hash helpers and `main` are unit tested with `urllib.request.urlopen` patched; no test uses the network); the weights in use were downloaded once with curl.
- Readability of the paragraph chunks: moved to WP-4 by Russell (DEV-13); the threshold must be written first (EI-1, open, not set by me).

## Issues for the owner (escalation candidates; nothing recorded as answered)
1. DEV-14: Russell has not named the embedder; this is the implementer's choice under ER-4. Accept it or name another (a different model changes the store and WP-4/XP-3).
2. EI-1: the written readability pass/fail threshold must exist before WP-4 measures anything (open, owner Russell / the WP-4 issuer).
3. Carry-forward CF-1 (heading rule tuned to #43) and CF-2 (chunk ids shift when paragraphs are inserted; do not pin ids across corpus edits).
4. The chunker's review-10 nits (audit line range 1668-2523, `clean_raw` lone CR) and the lone-surrogate limit noted in RT-2 are untouched (files not changed by WP-3).

## Review passes (OBSERVED)
Review pass 1 (session 0120ed03, deepseek-flash / high, isolated /tmp copy of head 97746e7): NOT CLEAN. 1 MAJOR: `write_store` renamed away and deleted whatever existed at the output path (a file, or a directory with unrelated files, or `.`), and ingest still reported success. 7 MINOR and 3 NIT: invalid UTF-8 manifest raised UnicodeDecodeError instead of StoreError; integer vector components accepted by the store but rejected by the scanner; duplicate ids not rejected at write; ingest did not catch StoreError/OSError from the write; the contract claimed no absolute paths in the files although input paths are stored as given; no test guarded `no_truncation()`/`no_padding()` or the 9-digit formatting; RT-3 said fetch_model was tested with mocks when it was not; write replacement is two renames, not atomic against readers; a wrong path-depth sentence in the contract; the lock file missing from the ownership table. All fixed in fix round 2 (contract clarifications 12 to 17, new ingest exit code 5, w02 and w04), and the nine mutants above include the MAJOR. The reviewer could not see /tmp/lab01-wp3-model and /tmp/lab01-wp3-venv (its sandbox did not expose them), so that pass did not re-embed with the real model; the integrator's own live runs are in the evidence files. Later passes: see the PR body and the final report.

## Local log LD-3
- The first w04 test run surfaced one defect found by the integrator, not by w04: with `LAB01_MODEL_DIR` set but the `tokenizers` package missing the live tests errored instead of skipping; fixed in w04's fix round 1 (skip now checks onnxruntime, tokenizers, numpy and the directory), and one embed() over-limit unit test was added.
- No session was lost or aborted.

## dsh session log
See `dsh-session-log.md` (section "WP-3"): every worker session with model and effort from the request header, steps, runtime, tokens, INFERRED USD. Review passes are in the PR body and the final report; the review of the last committed head is not in the file (the file is committed before it runs).
