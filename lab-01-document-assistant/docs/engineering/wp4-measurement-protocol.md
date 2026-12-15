# WP-4 measurement protocol (written and committed before any retrieval was measured)

Status: fixed in the first commit of branch `deepseek/lab01-wp4`, before any retrieval number existed. Decisions relayed by Mesh, 1:01 PM CT Dec 15 2026, as Russell's (the answer card text was not seen by the implementer); see DEV-19 to DEV-21 in `deviations.md`. Nothing here may be changed after a number has been seen; a change after measurement needs a new deviation that says so and a re-run of everything.

## What is measured
- Test set: `tests/test-set.json` (`lab01-ts-2`): 20 questions, 16 answerable (Q01 to Q16, each with one gold passage) and 4 unanswerable (Q17 to Q20, near-miss passages only).
- Store: `store/output/pg43-chapters-1-5.store` (151 chunks, WP-3). It is read, never written. Its `records.jsonl` sha256 stays `eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1` and its `manifest.json` sha256 stays `8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62`.
- Embedder: `jinaai/jina-embeddings-v2-small-en`, revision `44e7d1d6caec8c883c2d4b207588504d519788d0`, as pinned in `embedder/model-manifest.json` (DEV-14 resolved by DEV-19: kept).

## Definitions (ER-3 / PO-1 as the plan states them, made exact)
1. **Query.** The question text exactly as in the test set, no prefix, no rewriting, embedded by the WP-3 embedder (unit vector, 512 floats).
2. **Ranking.** Every chunk of the store is scored by cosine similarity between the query vector and the stored chunk vector (both unit length; the cosine is computed with the norms anyway). Scores are rounded to 9 significant digits. Sort by score descending; ties by chunk id ascending (string order). Rank 1 is the best.
3. **Top-k.** k = 4 ("Top-k = 4 everywhere, measurement and generation", plan). The measured ranking is the first 4 chunks of the ranking, and nothing else. A window of neighbouring paragraphs is never part of the measured top 4.
4. **Gold chunk.** The one chunk whose `text_sha256` equals the sha256 of the UTF-8 text of the question's `gold_passage.text`. Matching is by text hash and never by chunk id (CF-2). A gold passage that matches no chunk or more than one is an error that stops the run (it is not a miss).
5. **HIT.** An answerable question is a HIT when its gold chunk is among the top 4. Otherwise MISS. Unanswerable questions have no HIT/MISS: their top 4 is recorded, not scored.
6. **hit_rate@4** = HITs / 16.
7. **MRR@4** = the mean over the 16 answerable questions of 1/rank of the gold chunk when its rank is 1 to 4, and 0 when it is not in the top 4. (The figure that also counts ranks beyond 4 is printed as INFORMATIONAL and is never the reported MRR.)
8. **Pass line (ER-3 as set by DEV-9; EI-1 closed by DEV-19):** at least 12 of the 16 answerable questions are HITs. PASS if HITs >= 12, FAIL otherwise. This single line is also the readability pass line. There is no subgroup gate and no subgroup readout (for example no split by chunk length or by question kind).
9. **The 4 unanswerable questions are not scored here.** Refusal is WP-5 and WP-6 (see CF-5).

## Parameters fixed before measuring
| Parameter | Value | Why |
|---|---|---|
| k (measured) | 4 | plan: "Top-k = 4 everywhere" |
| similarity | cosine of unit vectors | the stored vectors are L2-normalised (WP-3) |
| tie break | chunk id ascending | deterministic |
| query prefix | none | the model card for this model names none; no tuning |
| display k | 20 | class B (WP-4 field 5): shows where a missed gold chunk landed; INFORMATIONAL only |
| display window | 1 paragraph before and 1 after each hit, same section only | class B: the only readability aid, display only; never scored, never stored |

If the tally is below 12 of 16 the result is reported as FAIL with the numbers. Nothing (k, the window, the query text, the prefix, the model) is changed to get over the bar. A later change would be a new, separate measurement under a new deviation.

## Readability
Readability is judged by the pass line above and nothing else (EI-1 closed). If retrieved chunks are hard to read, the repair is at display time only: the window above. The stored chunks, their ids, the store and the gold mapping are never changed (the store hashes above are checked by a test).

## Artifacts (committed, rerunnable by one command)
See `retriever/README.md` once WP-4 is built. The artifacts are: the top-4 results and display-k ranks for every question, the tally with per-question HIT/MISS, the recorded query vectors, a human-readable report with the display windows, and the can-fail record (a deliberately shuffled ranking must make the harness report FAIL).

## Vector comparisons
Vectors are compared by cosine similarity with a tolerance, never by byte identity (CF-7): a re-embedded vector must have cosine >= 0.99999 with the recorded one; scores in a re-run may differ by up to 1e-4 and the ranking of the top 4 must be the same.
