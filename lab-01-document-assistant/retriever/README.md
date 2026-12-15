# WP-4 retriever + measurement driver

Implements the WP-4 contract (`docs/engineering/lab01-wp4-contract.md`) and the
measurement protocol (`docs/engineering/wp4-measurement-protocol.md`):
`retriever.py` (the retriever), `vector_check.py` (cosine checks) and
`run_measurement.py` (the one-command driver). The evaluation harness lives in
`../eval/harness.py`. Standard library only; the model runtime is imported
lazily by `embedder.LocalOnnxEmbedder` and is needed only in `--model-dir`
modes. The WP-3 store, chunks, embedder and test set are read-only here.

All commands below are run from the repository root. Defaults are relative to
the lab folder (`lab-01-document-assistant/`):

- store: `store/output/pg43-chapters-1-5.store`
- test set: `tests/test-set.json`
- out dir: `retriever/output`

Override them with `--store DIR`, `--test-set FILE` and `--out DIR`.

## The one command (real model, regeneration)

```sh
python3 -B lab-01-document-assistant/retriever/run_measurement.py \
    --model-dir /workspace/ai-eng-lab-models/jina-v2-small-en
```

This embeds every test-set question verbatim with `LocalOnnxEmbedder`, writes
the query-vector file, evaluates with `Retriever.from_store` and the harness
(`k = 4`, `display_k = 20`, `window = 1`), writes the artifacts atomically and
prints the tally followed by `SUMMARY: hits=<h>/16 verdict=<V>`. It exits 0 on
`VERDICT: PASS` and 1 on `VERDICT: FAIL`; artifacts are written in both cases.

## Modes

Exactly one of `--model-dir DIR` and `--offline` must be given; anything else
is a usage error (exit 2).

1. `--model-dir DIR` (regenerate with the real model): as above. Exit 0 PASS,
   1 FAIL, 3 model unavailable (`ModelUnavailableError`: missing files, hash
   mismatch or missing runtime), 4 store / test-set / gold-mapping error.
2. `--offline` (no model, no runtime): the same evaluation, but queries come
   from the existing query-vector file in the out dir via
   `RecordedQueryEmbedder`. Writes the results, tally and report artifacts
   (the query-vector file is the input and is left unchanged) and exits like
   mode 1.
3. `--offline --check` (CI, no model): evaluates from the recorded query
   vectors into memory, writes nothing, and verifies every committed artifact
   in the out dir: `harness.check_consistent` on the committed results;
   `harness.compare_results` with `score_tol=1e-6`; the committed results
   `meta` carries the protocol constants (`query_prefix` `"none"`, `similarity`
   `"cosine"`, `tie_break` `"id ascending"`, `k` 4, `display_k` 20, `window`
   1), the test-set sha256 and the store `records_sha256` of the files in use,
   and the store manifest `embedder.weights_sha256`; every test-set question
   has a recorded vector; every committed question text equals the test set's;
   the committed `<stem>.tally.txt` equals `harness.render_tally` of the
   committed results; and the committed `<stem>.report.md` equals the report
   built from the committed results and the store (the same `build_report`
   used by regeneration). It also verifies against the test set and the store
   manifest rather than against the committed results themselves: for every
   question the committed `gold` block (`text_sha256`, `chapter`,
   `paragraph_in_chapter`, `line_start`, `line_end`; `null` for unanswerable
   questions) equals the block built from the test-set `gold_passage`;
   `results["bar"]` equals `{"hits": 12, "of": 16}`; `meta.test_set_id`
   equals the test-set id; and `meta.embedder_model_id` and
   `meta.embedder_revision` equal the store manifest's `embedder.model_id`
   and `embedder.revision`. Exit 0 when everything matches, 1 for any
   difference (one printed line per mismatch), 4 for errors (including a
   missing or invalid committed artifact such as tally.txt, report.md,
   results.json or the query-vector file). The verdict itself (PASS or FAIL)
   never makes `--check` fail.
4. `--model-dir DIR --check` (real-model check): never writes. (a) the
   embedder constructor verifies the model pins and file hashes; (b) every
   store chunk text is re-embedded and its cosine with the stored vector is
   checked with `vector_check` (`COSINE_MIN`); (c) every question is
   re-embedded and its cosine with the recorded query vector is checked;
   (d) the ranking is recomputed from the freshly embedded queries and compared
   with the committed results with `compare_results` (`score_tol=1e-4`, same
   top-k ids). Prints
   `SUMMARY: chunks=<n> min_cosine=<x> queries=<n> min_query_cosine=<x> differences=<d>`
   and exits 0 when there are no differences, 1 otherwise, 3 model unavailable,
   4 errors.
5. `--offline --can-fail FILE`: evaluates with
   `harness.ShuffledRanking(retriever, seed=20261215)` and writes the rendered
   tally preceded by one line saying it is a deliberately shuffled ranking.
   Exit 0 only when that verdict is FAIL (the harness is red as it must be),
   1 otherwise. Cannot be combined with `--check` or `--model-dir`.

## Artifacts

In the out dir, with `stem` = store directory name without `.store`
(`pg43-chapters-1-5` for the committed store):

- `<stem>.results.json` — `harness.dump_results(results)`
- `<stem>.tally.txt` — `harness.render_tally(results)`
- `<stem>.report.md` — human-readable report: tally summary, every question,
  the top-4 table, the hit text (first 400 characters), the previous/next
  paragraph window of the same section labelled "context, not scored" (first
  200 characters each), and the can-fail pointer line
- `<stem>.query-vectors.jsonl` — recorded query vectors
  (`retriever.write_query_vectors`, written in `--model-dir` regeneration mode
  and read in the offline modes)

`results["meta"]` carries `test_set_id`, `test_set_sha256`,
`store_records_sha256`, `embedder_model_id`, `embedder_revision`,
`embedder_weights_sha256`, `k`, `display_k`, `window`, `query_prefix`
(`"none"`), `similarity` (`"cosine"`) and `tie_break` (`"id ascending"`). No
timestamps, host names or absolute paths are recorded.

The can-fail record is produced with the offline mode, for example:

```sh
python3 -B lab-01-document-assistant/retriever/run_measurement.py \
    --offline --can-fail lab-01-document-assistant/retriever/output/pg43-chapters-1-5.can-fail.txt
```

## How Examiner reruns

Offline check (no model, writes nothing):

```sh
python3 -B lab-01-document-assistant/retriever/run_measurement.py --offline --check
```

Real-model check (re-embeds every chunk and question, writes nothing; use the
model directory that holds the pinned `model.onnx` and `tokenizer.json`):

```sh
python3 -B lab-01-document-assistant/retriever/run_measurement.py \
    --model-dir /workspace/ai-eng-lab-models/jina-v2-small-en --check
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | ok (including PASS, a consistent `--check`, or an expected FAIL can-fail) |
| 1 | FAIL verdict (measurement), differences (`--check`), or a broken ranking that still passed (can-fail) |
| 2 | usage error (bad arguments, or not exactly one mode) |
| 3 | model unavailable (`ModelUnavailableError`; message to stderr, no traceback) |
| 4 | store, test-set, gold-mapping, recorded-vector or artifact error (message, no traceback) |

## Cosine tolerance rule (CF-7)

Vectors are compared by cosine similarity with a tolerance, never by byte
identity or exact equality. `vector_check.COSINE_MIN = 0.99999`: a re-embedded
vector must have cosine >= 0.99999 with the recorded/stored one. Re-run score
comparisons use `score_tol=1e-4` in the real-model check (protocol) and
`score_tol=1e-6` in the offline check, and the top-k ids must be identical.
