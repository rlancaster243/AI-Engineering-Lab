VERDICT: FAIL
Seen set, window rule (WM-1): 6/16 hits, bar 12 of 16
Seen set, baseline (own cosine): 9/16 hits

## Seen set (the original 16 answerable questions; Q17 to Q20 unscored)

| Question | Baseline gold rank | Window gold rank | Baseline | Window | Baseline display rank | Window display rank |
| --- | --- | --- | --- | --- | --- | --- |
| Q01 | 1 | 1 | HIT | HIT | 1 | 1 |
| Q02 | 3 | 3 | HIT | HIT | 3 | 3 |
| Q03 | 1 | 1 | HIT | HIT | 1 | 1 |
| Q04 | 4 | - | HIT | MISS | 4 | 8 |
| Q05 | - | - | MISS | MISS | 6 | - |
| Q06 | - | - | MISS | MISS | 9 | 8 |
| Q07 | - | - | MISS | MISS | - | - |
| Q08 | - | - | MISS | MISS | 10 | - |
| Q09 | 3 | - | HIT | MISS | 3 | 11 |
| Q10 | - | 2 | MISS | HIT | 8 | 2 |
| Q11 | - | - | MISS | MISS | - | 5 |
| Q12 | 3 | - | HIT | MISS | 3 | 11 |
| Q13 | - | - | MISS | MISS | 19 | - |
| Q14 | 4 | - | HIT | MISS | 4 | - |
| Q15 | 1 | 1 | HIT | HIT | 1 | 1 |
| Q16 | 1 | 2 | HIT | HIT | 1 | 2 |

| Seen totals | Baseline | Window (WM-1) |
| --- | --- | --- |
| hits | 9/16 | 6/16 |
| hit_rate@4 | 0.5625 | 0.375 |
| MRR@4 | 0.34375 | 0.270833333 |

## Held-out set (30 questions, reported on its own)

The held-out set is reported on its own; no numbers are pooled with the seen set.

| Question | Baseline gold rank | Window gold rank | Baseline | Window | Baseline display rank | Window display rank |
| --- | --- | --- | --- | --- | --- | --- |
| H01 | 1 | 3 | HIT | HIT | 1 | 3 |
| H02 | 1 | 1 | HIT | HIT | 1 | 1 |
| H03 | 1 | - | HIT | MISS | 1 | 13 |
| H04 | - | 4 | MISS | HIT | 17 | 4 |
| H05 | 1 | 2 | HIT | HIT | 1 | 2 |
| H06 | 2 | - | HIT | MISS | 2 | 9 |
| H07 | - | 1 | MISS | HIT | 6 | 1 |
| H08 | 2 | - | HIT | MISS | 2 | 6 |
| H09 | 3 | 2 | HIT | HIT | 3 | 2 |
| H10 | - | - | MISS | MISS | 11 | - |
| H11 | 4 | - | HIT | MISS | 4 | 8 |
| H12 | - | - | MISS | MISS | - | 17 |
| H13 | 1 | 1 | HIT | HIT | 1 | 1 |
| H14 | - | 4 | MISS | HIT | 20 | 4 |
| H15 | - | - | MISS | MISS | - | 7 |
| H16 | 1 | 1 | HIT | HIT | 1 | 1 |
| H17 | 1 | - | HIT | MISS | 1 | - |
| H18 | - | - | MISS | MISS | 9 | 18 |
| H19 | 2 | 1 | HIT | HIT | 2 | 1 |
| H20 | - | 1 | MISS | HIT | 6 | 1 |
| H21 | 1 | 1 | HIT | HIT | 1 | 1 |
| H22 | 1 | 2 | HIT | HIT | 1 | 2 |
| H23 | 4 | 3 | HIT | HIT | 4 | 3 |
| H24 | - | - | MISS | MISS | 5 | 5 |
| H25 | 1 | 3 | HIT | HIT | 1 | 3 |
| H26 | - | - | MISS | MISS | - | - |
| H27 | - | - | MISS | MISS | - | - |
| H28 | - | - | MISS | MISS | 6 | - |
| H29 | - | - | MISS | MISS | 5 | - |
| H30 | - | - | MISS | MISS | 6 | 8 |

| Held-out totals | Baseline | Window (WM-1) |
| --- | --- | --- |
| hits | 16/30 | 15/30 |
| hit_rate@4 | 0.533333333 | 0.5 |
| MRR@4 | 0.411111111 | 0.333333333 |
| MRR within display k (informational) | 0.457028124 | 0.368731236 |

Informational line (baseline): info_bar 23 of 30; verdict BELOW
Informational line (window rule WM-1): info_bar 23 of 30; verdict BELOW

## Predictions (pre-registered in wp4b-preregistration.md)

| Prediction | Observed | Result |
| --- | --- | --- |
| Q06 rises into the top 4 under WM-1: MISS under baseline, HIT under WM-1 | baseline: MISS (gold rank -); window: MISS (gold rank -) | DID NOT HOLD |
| Q07 rises into the top 4 under WM-1: MISS under baseline, HIT under WM-1 | baseline: MISS (gold rank -); window: MISS (gold rank -) | DID NOT HOLD |
| Q10 rises into the top 4 under WM-1: MISS under baseline, HIT under WM-1 | baseline: MISS (gold rank -); window: HIT (gold rank 2) | HELD |
| Q11 rises into the top 4 under WM-1: MISS under baseline, HIT under WM-1 | baseline: MISS (gold rank -); window: MISS (gold rank -) | DID NOT HOLD |
| Q13 rises into the top 4 under WM-1: MISS under baseline, HIT under WM-1 | baseline: MISS (gold rank -); window: MISS (gold rank -) | DID NOT HOLD |
| Q05 does not rise under WM-1: MISS under WM-1 | baseline: MISS (gold rank -); window: MISS (gold rank -) | HELD |
| Q08 does not rise under WM-1: MISS under WM-1 | baseline: MISS (gold rank -); window: MISS (gold rank -) | HELD |
| Q04 (baseline gold rank 4) stays in the top 4 under WM-1 (rank 1 to 4) | baseline: HIT (gold rank 4); window: MISS (gold rank -) | DID NOT HOLD |
| Q14 (baseline gold rank 4) stays in the top 4 under WM-1 (rank 1 to 4) | baseline: HIT (gold rank 4); window: MISS (gold rank -) | DID NOT HOLD |
| Seen-set WM-1 tally is 9 to 11 hits (inclusive) | window hits 6/16 | DID NOT HOLD |
| Seen-set bar of 12 of 16 is NOT reached under WM-1 (holds iff window hits < 12) | window hits 6/16; bar 12 of 16 | HELD |
| Held-out baseline hit rate is between 0.41 and 0.71 inclusive | 0.533333333 (16/30) | HELD |
| Held-out WM-1 hit count is at least the baseline hit count | window 15/30, baseline 16/30 | DID NOT HOLD |
| Held-out WM-1 hits are below 23 of 30 (informational line not reached) | window hits 15/30; informational line info_bar 23 of 30 -> BELOW | HELD |

## How to regenerate

(a) The scored run (real model, once). NEWDIR must not contain wp4b.results.json; the committed directory refuses by design.

```sh
python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --model-dir DIR --out NEWDIR
```

(b) The model-free regeneration into NEWDIR, followed by a recursive diff against the committed output directory (the diff must be empty):

```sh
python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --offline --out NEWDIR --vectors lab-01-document-assistant/retriever/output/wp4b/wp4b.heldout-query-vectors.jsonl
diff -r NEWDIR lab-01-document-assistant/retriever/output/wp4b
```

(c) The model-free check (writes nothing):

```sh
python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --offline --check
```

(d) The real-model check (writes nothing):

```sh
python3 -B lab-01-document-assistant/retriever/run_window_measurement.py --model-dir DIR --check
```

Rule text (WM-1, copied from wp4b-preregistration.md):

- Window size: 1. The window of a chunk c is c itself plus the chunks of the same section (same source_id, section number and section title) whose ordinal differs from c's ordinal by at most 1 (so: the previous and next paragraph in the same chapter). At a section edge the window has 2 chunks; a one-chunk section has 1.
- How the ranks merge: there is no rank merging; scores merge. Merged score of c = the arithmetic mean (uniform weights) of the raw query cosines of the chunks in c's window (`math.fsum` over the window divided by its size; raw cosines are the unrounded cosine values; the merged score is rounded to 9 significant digits for output).
- Final ranking: all 151 chunks sorted by merged score descending; ties by the chunk's own raw cosine descending, then by chunk id ascending. The top 4 CHUNKS (not windows) are the result; a returned hit is the chunk itself with its merged score (its own cosine is kept as an extra field). The display window of PR #4 (1 paragraph before and after a hit, display only) stays display-only.
