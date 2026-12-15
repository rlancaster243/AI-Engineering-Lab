# Lab 01 — Document Assistant (RAG)

Status: **WP-1 (test set), WP-2 (chunker) and WP-3 (embedder + store) merged; WP-4 (retriever + measurement) in review. WP-4 measured 9 of 16 answerable questions as HITs against the bar of 12 of 16: VERDICT FAIL.** Draft, not frozen. Lab-system code: the chunker (`chunker/`), the local embedder (`embedder/`), the file-backed store (`store/`), the retriever (`retriever/`) and the eval harness (`eval/`).
Work stops at the WP-4 checkpoint (the XP-1 decision point; WP-5 does not start until Russell has read RT-4). Merging is Russell's.

- `docs/engineering/` — the Lab 01 plan records (rev r1), copied verbatim from Muse's approved plan
  (plan sha256 `52e749f6ec1b5897ad8a91f7b718aff2aaa318be156e973a9161248da09d0a86`); each file matches the
  plan's manifest sha256. `deviations.md` records every deviation and `decisions-after-plan.md` the decisions made after the plan. `returns/RT-1-wp1-return.md`, `returns/RT-2-wp2-return.md`, `returns/RT-3-wp3-return.md` and `returns/RT-4-wp4-return.md` are the work-packet returns; `wp4-measurement-protocol.md` is the WP-4 definition of a hit and the fixed parameters (written before the measurement); `wp4-entry-and-carry-forward.md` lists the closed entry items and the open items for later work packets.
- `tests/` — the 20-question test set, its corpus (excerpt and whole book), and the A-1 record (waived, DEV-7). See `tests/README.md`.
- `chunker/` — the WP-2 chunker, the provenance scanner (PO-4 oracle), their tests and the chunk output for the corpus excerpt. See `chunker/README.md`.
- `embedder/` — the WP-3 local embedder (`jinaai/jina-embeddings-v2-small-en`, ONNX, 8,192-token limit; weights are not in the repo, see `embedder/README.md`) and its tests.
- `store/` — the WP-3 file-backed store, `ingest.py` (corpus -> chunks -> token guard -> embedder -> store), the independent store scanner (PO-4 oracle), tests, and the committed store for the corpus excerpt (`store/output/`). See `store/README.md`.
- `retriever/` — the WP-4 retriever, the one-command driver (`run_measurement.py`), the cosine vector checks, tests, and the committed measurement artifacts (`retriever/output/`: top-k results and tally, report, recorded query vectors, can-fail record). See `retriever/README.md`.
- `eval/` — the WP-4 eval harness, a fixed standard-library module that knows a retriever only through `retrieve(question, k)`. See `eval/README.md`.
- CI (`.github/workflows/ci.yml` at the repo root) runs the test-set check, the chunker checks, the embedder/store checks, and (WP-4) a no-model job that re-ranks the committed query vectors and re-tallies the committed results, plus a real-model job that runs only when the model pins, the store manifest, the runtime pins or the workflow change (DEV-23). It downloads the pinned public weights only in that job.
