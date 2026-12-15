# Lab 01 — Document Assistant (RAG)

Status: **WP-1 (test set) and WP-2 (chunker) merged; WP-3 (embedder + store) in review.** Draft, not frozen. Lab-system code: the chunker (`chunker/`), the local embedder (`embedder/`) and the file-backed store with its ingest script (`store/`); there is no retriever or generator (WP-4 and later), no hosted model call and no API key. One read-only test-set check script is in `tests/harness/` (DEV-3, confirmed in DEV-8).
Work stops at the WP-3 checkpoint. Merging is Russell's.

- `docs/engineering/` — the Lab 01 plan records (rev r1), copied verbatim from Muse's approved plan
  (plan sha256 `52e749f6ec1b5897ad8a91f7b718aff2aaa318be156e973a9161248da09d0a86`); each file matches the
  plan's manifest sha256. `deviations.md` records every deviation and `decisions-after-plan.md` the decisions made after the plan. `returns/RT-1-wp1-return.md`, `returns/RT-2-wp2-return.md` and `returns/RT-3-wp3-return.md` are the work-packet returns; `wp4-entry-and-carry-forward.md` lists what WP-4 must settle first.
- `tests/` — the 20-question test set, its corpus (excerpt and whole book), and the A-1 record (waived, DEV-7). See `tests/README.md`.
- `chunker/` — the WP-2 chunker, the provenance scanner (PO-4 oracle), their tests and the chunk output for the corpus excerpt. See `chunker/README.md`.
- `embedder/` — the WP-3 local embedder (`jinaai/jina-embeddings-v2-small-en`, ONNX, 8,192-token limit; weights are not in the repo, see `embedder/README.md`) and its tests.
- `store/` — the WP-3 file-backed store, `ingest.py` (corpus -> chunks -> token guard -> embedder -> store), the independent store scanner (PO-4 oracle), tests, and the committed store for the corpus excerpt (`store/output/`). See `store/README.md`.
- CI (`.github/workflows/ci.yml` at the repo root) runs the test-set check, the chunker checks and the embedder/store checks on every pull request. It installs nothing and downloads no model (DEV-17).
