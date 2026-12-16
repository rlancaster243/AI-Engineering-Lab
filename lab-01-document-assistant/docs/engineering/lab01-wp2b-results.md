# WP-2b step 3: results of the one scored run (MRG-50 units, retriever c, k = 4)

Dispatched by Mesh at 8:48 PM CT, Dec 15 2026 (GO for step 3 at head `3b4415a`). Pre-registration: `wp2b-preregistration.md`; section 10 (DEV-35) governs the verdict. Every number below is read from the committed step outputs under `candidates/output/wp2b/`; `python3 candidates/run_wp2b.py check` recomputes them from the committed files without a model (local offline check, not in CI; CI is unchanged).

## Verdict (section 10)
**Mixed, no adoption.** Fresh hit@4 is **23 of 30**, which reaches the 23 line and would read "fits a tuned set" (not a WP-4 pass). But **A6 failed**: F14, one of the 19 fresh hits of WP-4c c, was lost (gold display rank 5). Section 10 item 2 makes that the mixed row: "mixed, no adoption". A2 and A3 held. Adopting MRG-50 is not supported by this run under any row; the 23-or-more row would itself have needed a replication on a new sealed set from an isolated writer, which is not part of this run. What follows is for Mesh, the SA room and Russell; this document decides nothing beyond the pre-registered label.

## The run
| Step | Commit | What |
|---|---|---|
| a | `931af79` | `chunker/mrg50.py` (MRG-50, M = 50, fixed) and `chunker/tests/test_mrg50.py`; WP-2 chunker unchanged |
| b | `99c3714` | `candidates/run_wp2b.py` and `candidates/tests/test_wp2b_gold_match.py`; parity **76/76**: line-range gold equals sha256 gold on the 151 WP-2 chunks for all 46 seen and 30 fresh questions |
| c | `078049e` | re-chunk: **73 units**, every one of the 76 golds in exactly one unit (65 distinct gold units); store embedded with jina v2 small `44e7d1d6`; run log `rechunk-run-log.json` status RAN |
| d | `4e38608` | the one scored run, `run_wp2b.py score`, run once at git head `078049e`, at 8:56 PM CT; run log `score/run-log.json` status RAN |

MRG-50 units: 73 (sections 1 to 5: 15/23/7/12/16), 151 paragraphs in total, none dropped or duplicated; unit words median 86, min 13, max 858; 2 units under 50 words (end-of-section remainders); 28 units are single paragraphs, byte-identical to their WP-2 chunk; for every unit the source-line slice equals the blank-line join of its paragraphs.

Run log (section 8), read back during the run: batch size 1 (from the fed input tensor, all 76 session calls), intra/inter threads 1/1 (from the session options), CPUExecutionProvider; onnxruntime 1.32.0, tokenizers 0.23.3, numpy 2.5.5; peak RSS 271,970,304 B (RUSAGE_SELF x 1024; RUSAGE_CHILDREN 0, no child started); wall 1.90 s (re-chunk run: 416,669,696 B, 6.21 s, 73 calls); the git head and the sha256 of every output, of the model files, the units and store, the test sets, the WP-2 chunks or store records and the WP-4c c results are in the logs. Three inputs read by the scored run are not hashed in its log: the WP-4c query-vector files used for the vector check (`candidates/output/step4/a.seen-query-vectors.jsonl`, `candidates/output/step5/c.fresh-query-vectors.jsonl`) and the WP-2 store `manifest.json`; they are unchanged since main `5b2948f` and their sha256 are recorded in DEV-36 and checked by a unit test. The 76 query vectors match the recorded WP-4c vectors (min cosine 1.0) before ranking. The output directory was empty before the run (`started.json` written first); nothing was re-run or tuned.

## Hits and MRR per set, with the context budget of both stores
| Set | WP-4c c on WP-2 store (N = 151, 4/N = 4/151 = 0.0265) | mean words top-4 | c on MRG-50 store (N = 73, 4/N = 4/73 = 0.0548) | MRR@4 | mean words top-4 |
|---|---|---|---|---|---|
| fresh F01-F30 | **19/30**, MRR 13/30 = 0.433 | 384.6 | **23/30** | 7/12 = 0.583 | 591.7 |
| seen-46 | **35/46**, MRR 49/92 = 0.533 | 423.4 | **41/46** | 15/23 = 0.652 | 540.0 |
| held-out-30 (H01-H30) | **23/30**, MRR 49/90 = 0.544 | 450.1 | **27/30** | 83/120 = 0.692 | 541.0 |
| Q01-Q16 | 12/16, MRR 49/96 = 0.510 | 373.2 | 14/16 | 37/64 = 0.578 | 538.0 |

The WP-4c columns are the committed results of c (`candidates/output/step4/c.seen-results.json`, `candidates/output/step5/c.fresh-results.json`), read, not re-run; their mean words use the WP-2 store word counts.

**Context-budget confound (reporting only, changes no verdict):** the MRG-50 store has about half as many units, so the chance that a given unit is in the top 4 roughly doubles (4/151 to 4/73, x2.07), and the top 4 carry more text (fresh: 384.6 to 591.7 words, +54%; seen-46: 423.4 to 540.0, +28%). Some or all of the gain may come from a larger retrieval budget rather than from better units; this run cannot separate the two. With n = 30 a hit rate carries a 95% interval of about +-17 percentage points.

## Per-question predictions, fresh set (section 6)
| Question | Gold words | WP-4c c | Predicted | MRG-50 | Prediction |
|---|---|---|---|---|---|
| F01 | 29 | HIT | HIT | HIT, rank 1 | HELD |
| F02 | 23 | HIT | HIT | HIT, rank 1 | HELD |
| F03 | 23 | HIT | HIT | HIT, rank 1 | HELD |
| F04 | 21 | HIT | HIT | HIT, rank 4 | HELD |
| F05 | 26 | HIT | HIT | HIT, rank 2 | HELD |
| F06 | 42 | HIT | HIT | HIT, rank 3 | HELD |
| F07 | 25 | MISS | HIT | MISS (display 14) | **DID NOT HOLD** |
| F08 | 49 | MISS | MISS | MISS (not in top 20) | HELD |
| F09 | 80 | HIT | HIT | HIT, rank 4 | HELD |
| F10 | 420 | HIT | HIT | HIT, rank 1 | HELD |
| F11 | 46 | HIT | HIT | HIT, rank 1 | HELD |
| F12 | 29 | MISS | HIT | HIT, rank 1 | HELD |
| F13 | 20 | MISS | HIT | HIT, rank 1 | HELD |
| F14 | 96 | HIT | HIT | MISS (display 5) | **DID NOT HOLD** |
| F15 | 307 | MISS | MISS | MISS (display 7) | HELD |
| F16 | 126 | HIT | HIT | HIT, rank 1 | HELD |
| F17 | 52 | HIT | HIT | HIT, rank 1 | HELD |
| F18 | 40 | HIT | HIT | HIT, rank 3 | HELD |
| F19 | 21 | MISS | HIT | HIT, rank 1 | HELD |
| F20 | 33 | HIT | HIT | HIT, rank 2 | HELD |
| F21 | 60 | MISS | MISS | MISS (display 18) | HELD |
| F22 | 32 | MISS | HIT | MISS (not in top 20) | **DID NOT HOLD** |
| F23 | 34 | MISS | HIT | HIT, rank 1 | HELD |
| F24 | 22 | HIT | HIT | HIT, rank 1 | HELD |
| F25 | 25 | MISS | HIT | HIT, rank 2 | HELD |
| F26 | 49 | HIT | HIT | HIT, rank 3 | HELD |
| F27 | 140 | MISS | MISS | MISS (display 5) | HELD |
| F28 | 51 | HIT | HIT | HIT, rank 1 | HELD |
| F29 | 26 | HIT | HIT | HIT, rank 2 | HELD |
| F30 | 21 | HIT | HIT | HIT, rank 1 | HELD |

27 of 30 rows HELD; 3 DID NOT HOLD (F07, F14, F22). Predicted fresh total 26/30: **DID NOT HOLD** (23/30). Predicted gains F07, F12, F13, F19, F22, F23, F25: 5 of 7 gained (F12, F13, F19, F23, F25); F07 and F22 stayed misses. Predicted still missed F08, F15, F21, F27: all four still missed. Lost: F14 (predicted HIT).

## Aggregate predictions
| | Prediction | Result | |
|---|---|---|---|
| A1 | fresh at least 23/30 and above 19/30 | 23/30 | **HELD** (reaching 23 reads "fits a tuned set", section 10) |
| A2 | seen-46 at least 35/46 | 41/46 | **HELD** |
| A3 | held-out-30 at least 23/30 | 27/30 | **HELD** |
| A4 | at least 3 of H10, H12, H14, H15, H27 become hits | 3 (H12 rank 1, H14 rank 2, H15 rank 2); H10 display 10, H27 not in top 20 | **HELD** |
| A5 | Q10, Q11, Q13 stay misses (sanity check only) | Q13 became a hit (rank 3); Q10 display 7, Q11 display 11 | **DID NOT HOLD** |
| A6 | none of the 19 WP-4c fresh hits lost (strict) | F14 lost | **DID NOT HOLD** |

Seen-46 against WP-4c c: gained Q07, Q13, H11, H12, H14, H15; lost none. Fresh: gained F12, F13, F19, F23, F25; lost F14.

A5 is out of scope by pre-registration and is not evidence for or against the hypothesis; that Q13 (an out-of-scope question) became a hit is consistent with the larger budget above.

## Deviations
DEV-36 in `deviations.md` lists the implementation choices not spelled out in the pre-registration (output layout, the query-vector check against WP-4c, rounding of query vectors, `member_ordinals` kept in the units file but not in the store, the WP-2 budget read from committed rankings, and a fake-embedder end-to-end smoke test run in a temp directory before the scored run). None changes the rule, the retriever, k, the matching rule or a test set.
