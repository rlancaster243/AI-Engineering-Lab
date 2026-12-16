# WP-4c steps 4 and 5: results

Dispatched by Mesh (relaying Russell) at 5:44 PM CT, Dec 15 2026, to run exactly the pre-registration `wp4c-preregistration.md` (amended at `0f36fd3`, sections 9 and 10). Every result number below is computed from the committed artifacts (`candidates/output/`, the PR #4 and PR #5 results under `retriever/output/`, and the test sets under `tests/`); `run_step4.py --offline --check` and `run_step5.py --offline --check` recompute them in CI without a model.

## Step 4: the five candidates on the 46 seen questions (Q01-Q16, H01-H30; k = 4)
Run once each on the Mesh computer, CPU only. Logged per candidate: for a batch size 1 and `intra_op_num_threads = 1` / `inter_op_num_threads = 1` read back from the baseline session and the fed input tensor, with peak RSS and wall (b is lexical and starts no session; c reuses a's query vectors and dense ranking; the log entries of b and c copy a's read-back values and the one process-wide peak RSS); for d1 the same plus CPUExecutionProvider and versions (onnxruntime 1.32.0, tokenizers 0.23.3, numpy 2.5.5); for d2 threads 1/1 and the provider were read back but batch size is null because no input tensor was fed before the NOT RUN. The provider for a, b and c is fixed to CPUExecutionProvider in `embedder/embedder.py` but is not written to their log. d1 and d2 weights were fetched at the pinned revisions and checked by size and sha256 before use.

| Candidate | Status | Hits/46 | MRR@4 (exact) | Peak RSS | Wall |
|---|---|---|---|---|---|
| a  jina v2 small dense (baseline) | RAN | 25 | 107/276 = 0.387681159 | 276,586,496 B (one process for a, b, c) | 0.22 s scoring |
| b  BM25 | RAN | 34 | 38/69 = 0.550724638 | same process | 0.03 s |
| c  RRF(a, b), constant 60 | RAN | **35** | 49/92 = 0.532608696 | same process | 0.22 s |
| d1 nomic-embed-text-v1.5 | RAN | 28 | 39/92 = 0.423913043 | 1,182,097,408 B | 43.3 s (regenerate command, 151 chunks and 46 questions) |
| d2 bge-m3 | NOT RUN (`output_missing`) | - | - | 1,596,084,224 B (session load only) | 6.0 s |

**Winner: c** by the first rule (most hits, 35 against b's 34); no tie-break was needed. The baseline cross-check passed (a: 9/16 on Q01-Q16 and 16/30 on H01-H30, equal to the committed PR #4 and PR #5 numbers).

**d2 NOT RUN.** The pinned bge-m3 ONNX graph declares two outputs, `token_embeddings` [batch, tokens, 1024] and `sentence_embedding` [batch, 1024], and no output named `last_hidden_state`. Pre-registration section 3 (i)(2) makes that NOT RUN, with no retry, tuning or workaround. The regenerate command exited 6 and wrote only a run log. This was foreseen from the graph metadata (read at session creation, no inference) before the run and recorded in `returns/evidence/wp4c-graph-signatures.txt`; the NOT RUN itself was produced by the committed command, not decided by hand.

## Step 5: one fresh-set score (F01-F30; fresh sha256 `f38c932b...7465` verified before scoring)
| | Hits/30 | hit rate@4 | MRR@4 |
|---|---|---|---|
| winner c | **19** | 0.633333333 | 0.433333333 |
| baseline a | 16 | 0.533333333 | 0.347222222 |

Pass line 23 of 30: **FAIL** for the winner and for the baseline. Outcome-table row (section 10): **row 3, nothing reaches 23 of 30 (winner and baseline both below 23).** The pre-registered consequence is: WP-4 fails, WP-2 chunking reopens, there is no WP-5. This document records that consequence and decides nothing about it; the decision belongs to the SA room and Russell. The winner gains F14, F17 and F24 against the baseline and loses none. Each was scored once; nothing was re-run.

With n = 30 a hit rate carries a 95% interval of about +-17 percentage points. The fresh set is reported on its own and never pooled with the seen set.

### Fresh against seen (computed from the gold passages)
| Set | n | median gold words | min | max | chapters 1/2/3/4/5 |
|---|---|---|---|---|---|
| fresh F01-F30 | 30 | 33.5 | 20 | 420 | 6/9/0/6/9 |
| seen Q01-Q16 | 16 | 101.5 | 45 | 844 | 7/4/2/2/1 |
| seen H01-H30 | 30 | 74.0 | 28 | 458 | 6/6/6/6/6 |
| seen 46 | 46 | 93.0 | 28 | 844 | 13/10/8/8/7 |

The fresh golds are much shorter (DEV-29) and there is no chapter 3 question, so the fresh and seen rates are not like for like. c's rate fell from 35/46 = 76.1% on the seen set to 19/30 = 63.3% on the fresh set. This is consistent with selection optimism and with the different gold length and chapter mix, and the data cannot separate the two.

## Predictions P1-P11 (section 6)
| | Prediction | Result | Outcome |
|---|---|---|---|
| P1 | c at least 27 on the 46 | 35 | HELD |
| P2 | b at most 24 | 34 | DID NOT HOLD |
| P3 | d2 at least 28 and above d1 | d2 NOT RUN | DID NOT HOLD |
| P4 | d1 between 22 and 28 | 28 | HELD |
| P5 | selection picks c or d2 (baseline at most about 15%) | c | HELD |
| P6 | winner between 28 and 36 on the 46 | 35 | HELD |
| P7 | baseline 12 to 20 on the fresh set | 16 | HELD |
| P8 | winner's fresh rate below its seen rate | 63.3% against 76.1% | HELD |
| P9 | winner at least as many as the baseline (and at least 3 more, about 40%) | 19 against 16 | HELD (both parts; 3 more exactly) |
| P10 | winner does not reach 23 (about 75%) | 19 | HELD |
| P11 | all five run | d2 NOT RUN | DID NOT HOLD |

## What is not verified
- The d1 rerun check (`regenerate.py --compare`: cosine at least 0.9999 on 151 chunks, identical top-20 ranks) was run once by the implementer into a scratch directory after the scored run, as a verification rerun under section 7, not a scored run, and its outputs were not committed; it printed `PASS chunk vectors: 151 chunks, min cosine 1 >= 0.9999` and `PASS seen ranking: 46 questions top-20 rankings identical`. CI ran the same step green on head `68dd0f7` (run 49683545605). No transcript of either is committed; the Examiner's rerun is the independent check.
- Step 5 has no run log: its peak RSS, wall time, batch size and thread counts were not logged (see DEV-32). The whole step 5 command took about 2 s of wall time by the shell clock.
- d2 was never run on data, so nothing is claimed about bge-m3's retrieval quality; the d2 tokenizer comparison and the 151-chunk checks were not reached.
- Peak RSS for a, b and c is one shared process figure (`ru_maxrss`), not a per-candidate figure.
- d1 and d2 are measure-only. No candidate was adopted, no code swapped the retriever.
