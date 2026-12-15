# WP-4 retrieval measurement harness

`eval/harness.py` is the fixed measurement harness for WP-4 (the retriever is
`retriever/retriever.py`, the driver is `retriever/run_measurement.py`). It is
Python 3 standard library only, has no network or model runtime dependency, and
never imports `retriever`, `store`, `embedder`, `chunker` or any other module
in this repository. It knows a retriever only through the small interface
below.

The measurement definitions and parameters are fixed in
`docs/engineering/wp4-measurement-protocol.md`; this harness implements them and
must not be tuned. In short:

- `K = 4` (measured top-k), `DISPLAY_K = 20` (display only), `BAR_HITS = 12`,
  `BAR_OF = 16`, `RESULTS_FORMAT = "lab01-wp4-results/1"`.
- A gold chunk is the chunk whose `text_sha256` equals the sha256 of the UTF-8
  bytes of the question's `gold_passage.text`. Matching is by text hash, never
  by chunk id. The hash must occur exactly once in `corpus_hashes`.
- A **HIT** is an answerable question whose gold chunk is among the first `k`
  ranking entries. The display ranking (up to `display_k`) is recorded and used
  only for `gold_rank_display` and the informational MRR; it is not scored.
- `hit_rate@k = hits / 16`; `MRR@k` is the mean over the 16 answerable
  questions of `1/rank` for gold ranks 1..k and 0 otherwise. The figure that
  also counts ranks beyond k up to `display_k` is printed as informational and
  is never the reported MRR.
- Unanswerable questions are not scored (they have `hit: null`, no gold and
  `rr: 0.0`); their top-k is recorded only.
- The pass line is `hits >= 12` of 16 (`PASS` or `FAIL`). The verdict never
  changes the harness exit code for a consistent results file.

## Retriever interface

The harness accepts any object with:

```text
retrieve(question: str, k: int) -> list[dict]
```

Each hit dict must contain at least `rank`, `id`, `score` and `text_sha256`
(an object may also provide `text`, `section`, `ordinal`, `line_start`,
`line_end`; those fields are not required and `line_start`/`line_end` are copied
into the recorded ranking when present). For every question the harness calls
`retrieve(question, display_k)` and then `retrieve(question, k)`. The second
result must equal the first `k` entries of the first result by `id` and
`score`.

Every returned list is validated and `HarnessError` is raised when it is not a
list of dicts, has more than the requested number of hits, has ranks other than
exactly `1..n`, repeats an `id` or `text_sha256`, has a non-finite score or
scores that are not non-increasing, or has a `text` whose UTF-8 sha256 differs
from its `text_sha256`.

## Public functions and classes

- `load_test_set(path) -> dict`: load the WP-1 test-set JSON.
- `gold_hash(passage) -> str`: sha256 hex of the UTF-8 bytes of
  `passage["text"]`.
- `evaluate(test_set, retriever, corpus_hashes, k=K, display_k=DISPLAY_K, meta=None) -> dict`:
  `corpus_hashes` is the list of `text_sha256` of every corpus chunk, in any
  order, with duplicates kept. Raises `HarnessError` if the answerable count is
  not 16 or a gold hash does not appear exactly once, or if the retriever output
  is invalid. Returns a results dict with `format`, `meta`, `test_set_id`, `k`,
  `display_k`, `bar`, `questions` and `tally`. Each question entry records
  `id`, `answerable`, `question`, `gold` (`null` or `text_sha256`, `chapter`,
  `paragraph_in_chapter`, `line_start`, `line_end`), `ranking` (up to
  `display_k`; the first `k` are measured), `hit`, `gold_rank`,
  `gold_rank_display` and `rr`. The tally has `answerable`, `hits`,
  `hit_rate_at_k`, `mrr_at_k`, `mrr_within_display_k_informational`,
  `bar_hits`, `bar_of`, `verdict` and `per_question` (answerable ids only).
- `retally(results) -> dict`: returns a new results dict with `hit`,
  `gold_rank`, `gold_rank_display`, `rr` and `tally` recomputed purely from
  each question's `gold.text_sha256` and `ranking` (first `results["k"]`
  entries) without calling a retriever. The input is not mutated.
- `check_consistent(results) -> list[str]`: returns consistency problems (an
  empty list means consistent). It reports a wrong format, invalid ranking
  ranks (`1..n`), duplicate ids in a ranking, stored `hit`/`gold_rank`/
  `gold_rank_display`/`rr` differing from the recomputation, and a `tally`
  differing from the recomputation.
- `compare_results(committed, fresh, score_tol=1e-4) -> list[str]`: compares
  two results dicts. It reports different question ids or order, a different
  first-`k` id sequence, a score in the first `k` differing by more than
  `score_tol`, a different `hit`, different tally `hits` or `verdict`, and
  differing `meta` keys `test_set_sha256`, `store_records_sha256`,
  `embedder_weights_sha256` when present in both.
- `ShuffledRanking(retriever, seed, pool=1000)`: a deliberately broken
  retriever for the can-fail record. `retrieve(q, k)` gets
  `inner.retrieve(q, pool)`, shuffles it deterministically with
  `random.Random(f"{seed}:{q}")`, re-assigns ranks `1..n`, re-assigns the
  original scores in descending order and returns the first `k`. The output is
  still a structurally valid ranking list, but deliberately wrong.
- `render_tally(results) -> str`: fixed human-readable tally text,
  newline-terminated (title, test set id, method, hits, `hit_rate@4`, `MRR@4`,
  informational MRR, bar, verdict, one line per answerable question with
  HIT/MISS and gold ranks, and the unanswerable ids marked `not scored`).
- `dump_results(results) -> str`: deterministic JSON
  (`json.dumps(..., indent=1, sort_keys=True, ensure_ascii=False) + "\n"`).
- `load_results(path)`: read a results JSON file.

## CLI

From the repository root:

```sh
python3 -B lab-01-document-assistant/eval/harness.py retally RESULTS_JSON
```

It prints the consistency problems first (if any), then `render_tally` of the
file. Exit codes:

- `0`: the file is consistent (whether its verdict is `PASS` or `FAIL`);
- `3`: `check_consistent` found problems (printed before the tally);
- `2`: usage error or unreadable/invalid JSON file.

## Held-out set scorer (`eval/heldout.py`)

`eval/heldout.py` is the WP-4b scorer for a held-out gold set of any size (the
fixed 12-of-16 `harness.py` is unchanged). It imports only the standard library
plus `import harness`, and uses only harness's public names (`gold_hash`,
`HarnessError`, constants); it never imports `retriever`, `store`, `embedder`
or `chunker`, and has no CLI. Its results format string is
`RESULTS_FORMAT = "lab01-wp4b-setresults/1"`.

- `info_bar(n) -> int`: the smallest integer `>= 0.75 * n`, computed by integer
  arithmetic as `(3*n + 3)//4` (for example 12 of 16, 23 of 30).
- `evaluate_set(test_set, retriever, corpus_hashes, k=4, display_k=20, meta=None) -> dict`:
  every question in `test_set["questions"]` must be answerable, have a unique
  string `id`, a string `question`, and a `gold_passage`; otherwise
  `HarnessError`. `corpus_hashes` is a collection of chunk text hashes and each
  gold hash must appear exactly once in it. The retriever is called **once** per
  question as `retriever.retrieve(question, display_k)`; the first `k` entries
  are the measured top-k. Returned lists are validated like the harness
  (list, at most `display_k` entries, dict hits, ranks `1..n` in order, unique
  ids and text hashes, string id/hash, finite non-increasing scores, an
  optional finite `own_score`, and a matching `text` hash when `text` is
  present); every message names the question id. The result dict has `format`,
  `meta`, `k`, `display_k`, `test_set_id`, `questions` and `tally`. Each question
  records `id`, `question`, `gold` (`text_sha256`, `chapter`,
  `paragraph_in_chapter`, `line_start`, `line_end`, `chunk_id` from
  `gold_chunk_id` or `null`), `ranking` (up to `display_k` entries with `rank`,
  `id`, `score`, `text_sha256` and `own_score` when present), `gold_rank`
  (first rank within the first `k` entries matching the gold hash, or `null`),
  `gold_rank_display` (first rank up to `display_k`, or `null`), `hit` and `rr`
  (`1/gold_rank` or `0.0`, 9 significant digits). The tally has `n`, `hits`,
  `hit_rate`, `mrr`, `mrr_display` (informational: `1/gold_rank_display`
  averaged), `info_bar` and `info_verdict` (`AT OR ABOVE` if `hits >= info_bar`,
  else `BELOW`). All rates and means are rounded to 9 significant digits.
- `retally_set(results) -> dict`: returns the tally recomputed purely from the
  questions' gold hashes, rankings and `k`; the input is not mutated.
- `check_set_consistent(results) -> list[str]`: returns consistency problems
  (empty means consistent) for format, `k` and `display_k`, unique question ids,
  ranking ranks/ids/hashes/scores, stored `gold_rank`/`gold_rank_display`/
  `hit`/`rr` against the recomputation, and the `tally` against the
  recomputation.
- `render_set_tally(results, label) -> str`: deterministic newline-terminated
  text with a header containing the label, test set id, `k`, `n`, hits,
  `hit_rate`, `MRR@4`, informational MRR, the informational line and its
  verdict word, then one line per question (`id`, `HIT` or `MISS`, gold rank,
  display rank).
- `compare_set_results(committed, fresh, score_tol=1e-4) -> list[str]`:
  differences in question ids/order, `gold_rank`/`gold_rank_display`/`hit`,
  ranking id sequences, and any ranking score differing by more than
  `score_tol` (a difference equal to `score_tol` is accepted). The informational
  line never changes the fixed harness bar.

## Plugging in another retriever

No import of the harness into the retriever and no import of the retriever into
the harness is needed. Implement an object with `retrieve(question, k)` (for
example a stub or the WP-4 retriever) and pass it to `evaluate`:

```python
import sys
sys.path.insert(0, "lab-01-document-assistant/eval")
import harness

test_set = harness.load_test_set("lab-01-document-assistant/tests/test-set.json")
corpus_hashes = [record["text_sha256"] for record in records]  # all chunks, duplicates kept
results = harness.evaluate(test_set, my_retriever, corpus_hashes, meta={})
print(harness.render_tally(results), end="")
assert harness.check_consistent(results) == []
```

The harness scores only the recorded ranking lists. Retriever display windows,
chunk-store access and embedding are the retriever's or driver's concern; the
harness never reads the store and never calls a model. The driver
(`retriever/run_measurement.py`, WP-4 driver owner) supplies `meta` and writes
the artifacts; `ShuffledRanking` is used there for the can-fail record.

## How independence is kept

- Only standard-library modules are imported (`argparse`, `hashlib`, `json`,
  `math`, `random`, `sys`); the WP-4 tests' AST check verifies that no import
  comes from `retriever`, `store`, `embedder`, `chunker` or outside the standard
  library.
- The retriever is used only through `retrieve(question, k)`. The harness does
  not inspect records, vectors, chunk ids for gold matching, or the store.
- Gold matching uses the text sha256 only, and gold hashes are checked for
  uniqueness in `corpus_hashes` before any retrieval.
- `retally` and `check_consistent` recompute derived values from the recorded
  gold hash and ranking without calling a retriever, so tampering with a flag,
  a rank, the tally or the format is detected.
- The harness constants are fixed and not configurable by the retriever; the
  only optional argument is `score_tol` in `compare_results` as required by the
  contract's tolerance rule.
