# WP-4b pre-registration (committed BEFORE any scored run; an ancestor of the run commit)

Authority: Orchestrator · Mesh brief of 2:55 PM CT Dec 15 2026 relaying Russell's option A (2:54 PM CT). Base: main 8ceb2ff (PR #4 merged: the 9 of 16 baseline). I did not see the answer card's own text.

What I knew when I wrote this: the committed baseline of the 16 seen questions (`retriever/output/pg43-chapters-1-5.*`, PR #4). What I did NOT do: run the rule below on any question (seen or held-out), run any retrieval of a held-out question, or write any held-out question (five dsh writers did, from the corpus only; see `tests/heldout/README.md`). The code that implements the rule does not exist yet at this commit.

## Fixed, unchanged
- k = 4. The bar for the verdict: at least 12 of the 16 seen questions HIT (HIT, hit_rate@4 and MRR@4 exactly as in `wp4-measurement-protocol.md`). The embedder (jina-embeddings-v2-small-en), the store, the chunks, the query text (verbatim, no prefix) and cosine similarity are unchanged. No BM25, no hybrid, no reranker, no query rewriting.

## The ONE neighbor-window rule (WM-1)
- Window size: 1. The window of a chunk c is c itself plus the chunks of the same section (same source_id, section number and section title) whose ordinal differs from c's ordinal by at most 1 (so: the previous and next paragraph in the same chapter). At a section edge the window has 2 chunks; a one-chunk section has 1.
- How the ranks merge: there is no rank merging; scores merge. Merged score of c = the arithmetic mean (uniform weights) of the raw query cosines of the chunks in c's window (`math.fsum` over the window divided by its size; raw cosines are the unrounded cosine values; the merged score is rounded to 9 significant digits for output).
- Final ranking: all 151 chunks sorted by merged score descending; ties by the chunk's own raw cosine descending, then by chunk id ascending. The top 4 CHUNKS (not windows) are the result; a returned hit is the chunk itself with its merged score (its own cosine is kept as an extra field). The display window of PR #4 (1 paragraph before and after a hit, display only) stays display-only.
- HIT: the gold chunk (matched by text sha256, never by id) is among the 4 returned chunks.
- The baseline ranker (own cosine, as in PR #4) is also computed in the same run, for the side-by-side numbers. It is not a second rule: it is the existing code, unchanged.
- No sweep: window size 1 and uniform weights are the whole rule. If the result fails the bar I stop and report; I do not run another window size, weighting or merge.

## Predictions, written before the run
The hypothesis under test (from the brief): the misses whose gold chunk lacks the question's name are neighbors of chunks that carry the name, so a neighbor window lifts them.
1. Q06, Q07, Q10, Q11 and Q13 (baseline misses) RISE into the top 4, that is MISS under baseline and HIT under WM-1. Each is a separate prediction; a prediction holds iff Qxx is a HIT under WM-1.
2. Q05 and Q08 DO NOT rise: each is a prediction that Qxx is a MISS under WM-1.
3. Q04 and Q14 (rank 4 in the baseline) STAY in the top 4 under WM-1 (any rank 1 to 4). Confidence about 55% each; smoothing can push a rank-4 chunk out as easily as keep it.
4. My own calibrated estimate for the seen-set tally under WM-1 (not a replacement for the above): most likely 9 to 11 of 16; I put the probability of reaching the bar (12 or more) at about 20%. Q07 and Q11 are not in the baseline top 20 at all, and Q13 is at display rank 19, so I expect the hypothesis to hold for some of the five at most, which is exactly what this run is meant to show.
5. Held-out set (30 questions, written without knowledge of any result): the baseline hit rate on it will be within 15 points of the seen baseline (0.5625), that is between 0.41 and 0.71; WM-1's held-out hit count will be at least the baseline's held-out hit count (about 55% confidence); the informational held-out line (23 of 30, 75%) will not be reached (about 80% confidence).

## Reporting, fixed now
One command regenerates everything: `python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --model-dir DIR` (DIR holds model.onnx and tokenizer.json; it embeds the 30 held-out questions once and records their vectors) and the model-free check `... --offline --check`. It writes to `retriever/output/wp4b/`: results (both rankers, both sets, top 4 and top 20 per question), a tally, a report with the side-by-side table, and the held-out query vectors. The run is made ONCE, on the committed implementation head, and committed as produced. The report shows: (a) the 16 original questions, labelled "seen set", baseline 9 of 16 next to WM-1; (b) the 30 held-out questions on their own, baseline next to WM-1, with the informational line; (c) per-question ranks for both rankers; (d) for each prediction above, whether it held. Verdict line: PASS or FAIL against the bar of 12 of 16 on the seen set under WM-1. If FAIL, I stop and report; no re-run, no rule change, no parameter change. A later code change that could move a number would be a re-measurement and would be disclosed as such.


## Commit-order note (added in the step-2 commit)
This file was first committed by mistake inside `41ac48a` ("1b-pre"), together with the five drafts, the build script and the built `test-set-heldout.json`, before the audits and the held-out README record were committed (`9679279`, the end of step 1). Its text was written before any run, did not change between that commit and this one except for this note, and no held-out question was edited after the audits. The step-2 commit is this one: it is a descendant of the whole of step 1, and no scored run, no rule code and no retrieval of any held-out question exists at or before it (the implementation starts after this commit). Recorded as DEV-25.
