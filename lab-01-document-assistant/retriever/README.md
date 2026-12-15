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

## WP-4b window measurement driver (`run_window_measurement.py`)

Implements the driver section of `docs/engineering/lab01-wp4b-contract.md`:
it scores the seen set (`tests/test-set.json`, 16 answerable + 4 unanswerable)
with the unchanged harness and the held-out set
(`tests/test-set-heldout.json`, 30 questions, reported on its own) with
`eval/heldout.py`, using both the baseline `Retriever` and the WM-1
`WindowMeanRetriever` (`k = 4`, `display_k = 20`). Constants: `STEM = "wp4b"`,
`OUT_DIR = retriever/output/wp4b` (relative to the lab folder). Inputs also
include the committed PR #4 seen query vectors
(`retriever/output/pg43-chapters-1-5.query-vectors.jsonl`) and, for the
baseline comparison in the check, the committed PR #4 results
(`retriever/output/pg43-chapters-1-5.results.json`). The store is read-only.

Modes (exactly one of `--model-dir DIR` and `--offline`, else exit 2):

1. `--model-dir DIR` (the scored run): embeds the 30 held-out questions
   verbatim (no prefix) with `LocalOnnxEmbedder`, writes
   `wp4b.heldout-query-vectors.jsonl`, also embeds the 20 seen questions and
   requires cosine >= `vector_check.COSINE_MIN` against the recorded seen
   vectors (else exit 3 and nothing written), and uses the RECORDED seen
   vectors for the ranking. It refuses with exit 5 and the message "the scored
   run is committed already" when `wp4b.results.json` already exists in the
   output directory (unless `--out` names a different empty or new
   directory). Run it once.
2. `--offline`: the same evaluation from the recorded seen vectors and the
   held-out query-vector file in the output directory (or at `--vectors`); no
   model. Writes to `--out` (default `OUT_DIR`) with the same once-guard.
3. `--offline --check` (CI, no model, writes nothing): recomputes everything
   from the committed vectors and compares with the committed
   `wp4b.results.json`, `wp4b.tally.txt`, `wp4b.report.md` (text equal) and
   `wp4b.heldout-query-vectors.jsonl` (readable, vectors matching the
   held-out question texts); requires the seen baseline to equal the
   committed PR #4 results within `1e-6` with the same ids, every held-out
   gold hash to exist in the store, every `gold_chunk_id` to exist, and
   `harness.check_consistent` / `heldout.check_set_consistent` to pass. One
   printed line per mismatch; exits 0 on OK, 1 on mismatch, 4 on a missing
   input or committed artifact.
4. `--model-dir DIR --check` (real-model check, writes nothing): re-embeds the
   held-out questions and requires cosine >= `vector_check.COSINE_MIN` with
   the committed held-out query vectors; prints one line per difference and a
   summary line; exits 0/1 (3 model unavailable, 4 missing input/artifact).

Artifacts in `--out`: `wp4b.results.json` (`harness.dump_results`; top-level
`format`, `meta` with `rule_text` = the three WM-1 bullets ("Window size:",
"How the ranks merge:", "Final ranking:") copied verbatim from the
preregistration and joined with newlines, `k`, `display_k`, store hashes,
both test-set ids and sha256s, embedder id/revision, prereg sha256;
`seen: {baseline, window}`; `heldout: {baseline, window}`),
`wp4b.tally.txt`, `wp4b.report.md` (verdict line and baseline line; seen table
and totals; held-out table, totals and informational line; the pre-registered
prediction rows with HELD or DID NOT HOLD; the fixed "How to regenerate"
commands; the three-bullet rule text) and `wp4b.heldout-query-vectors.jsonl`.
Tally and report are deterministic functions of `results.json`, so an offline
regeneration is byte-identical. Override flags used by tests: `--store`,
`--test-set`, `--heldout`, `--seen-vectors`, `--seen-results`, `--vectors`,
`--prereg`, `--out`.

Artifact writes are all-or-nothing: the results, tally, report and held-out
vectors file content are rendered and validated in memory first; each file is
then written to `<name>.tmp` in the output directory and renamed into place
with `wp4b.results.json` renamed last. On any exception the driver removes
every `.tmp` and every file it renamed that did not exist before, prints the
error and exits 3, so a failure never leaves a partial set and the once-guard
(which keys on `wp4b.results.json`) still allows a re-run. A successful run
leaves exactly the four artifacts above.

The report's "How to regenerate" section prints fixed commands independent of
the output directory used: (a) the scored run
`python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --model-dir DIR --out NEWDIR`
(NEWDIR must not contain `wp4b.results.json`; the committed directory refuses
by design), (b) the model-free regeneration
`python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --offline --out NEWDIR --vectors lab-01-document-assistant/retriever/output/wp4b/wp4b.heldout-query-vectors.jsonl`
followed by `diff -r NEWDIR lab-01-document-assistant/retriever/output/wp4b`
(empty diff), (c) the check
`python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --offline --check`
and (d) the real-model check
`python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --model-dir DIR --check`.

Exit codes: 0 seen window verdict PASS or check OK, 1 seen window verdict FAIL
(artifacts are still written) or check differences, 2 usage error, 3 data
error (including a seen-vector cosine mismatch, gold mapping, model/runtime
error or an artifact write failure), 4 missing input or committed artifact,
5 refusal (scored run already committed).
