# Lab 01 — Document Assistant (RAG)

Status: **WP-1 (test set) merged; WP-2 (chunker) in review.** Draft, not frozen. The only lab-system code is the chunker (`chunker/`); there is no embedder, store, retriever or generator, and no model calls. One read-only test-set check script is in `tests/harness/` (DEV-3, confirmed in DEV-8).
Work stops at the WP-2 checkpoint for Russell's read. Merging is Russell's.

- `docs/engineering/` — the Lab 01 plan records (rev r1), copied verbatim from Muse's approved plan
  (plan sha256 `52e749f6ec1b5897ad8a91f7b718aff2aaa318be156e973a9161248da09d0a86`); each file matches the
  plan's manifest sha256. `deviations.md` records every deviation and `decisions-after-plan.md` the decisions made after the plan. `returns/RT-1-wp1-return.md` and `returns/RT-2-wp2-return.md` are the work-packet returns.
- `tests/` — the 20-question test set, its corpus (excerpt and whole book), and the A-1 record (waived, DEV-7). See `tests/README.md`.
- `chunker/` — the WP-2 chunker, the provenance scanner (PO-4 oracle), their tests and the chunk output for the corpus excerpt. See `chunker/README.md`.
- CI (`.github/workflows/ci.yml` at the repo root) runs the test-set check and the chunker checks on every pull request.
