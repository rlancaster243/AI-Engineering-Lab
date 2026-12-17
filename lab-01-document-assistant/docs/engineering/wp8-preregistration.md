# WP-8 pre-registration: retrieval hardening (hybrid retrieval + top-k re-ranking) on the 500-page store (Step 1)

- **Status:** pre-registration, WP-8 Step 1 (docs only). Committed before any WP-8 code, any WP-8 score, any ablation run and any reranker download. Every rule, parameter, threshold and decision rule below is frozen at that commit. A later change is a dated amendment that changes no earlier rule. **Amendment A1 (2026-12-17, Commit 2, before any ablation, model download or score):** applies the five Solutions Architecture Cycle 1 rulings (ClaudeBot Brief 2, sha256 `0954d1ee6f7c03712c0a2dda65a9dfc2b0092d6ad4a0cff5fa4dc53b1f1b8220`); every changed rule is marked `[A1]` in place and listed in section 10.
- **Authority:** ClaudeBot Brief 1 for WP-8 Step 1 (`/workspace/briefs/claude-lab01-wp8/brief-1.md`, 36 lines, sha256 `efee18af24a07d04d11865a078a9c2cc022acc4dc67667f5f1b2fe70035cab23`, OBSERVED by `sha256sum` Dec 17 2026), per Russell t1910u, Dec 17 2026 10:50 AM CT ("Yes but plan a sonnet-5-5-medium swarm") [REPORTED by Mesh]. ER-7 was ANSWERED 2026-12-14: option (a), hybrid retrieval plus top-k re-ranking (`00-state.md` L359-373); no third option, no contract change.
- **Repo state:** branch `claude/lab01-wp8`, base `origin/main` `cd8e5774df8f610412289dbe0ed0fe833d90d160` (WP-7 merged, PR #10).
- **Stop point:** Step 1 ends here. Step 2 (any code, ablation, download or score) does not start until Solutions Architecture has reviewed this document (section 9 lists what it is asked to accept or change). Brief cap: at most 2 internal review rounds on `claude-sonnet-5-5` medium, no Opus escalation.
- **Labels:** OBSERVED = read from a named file on disk, or computed offline from named files, or a shell command run Dec 17 2026. INFERRED = arithmetic or reasoning from OBSERVED values. UNKNOWN = not established until Step 2 measures it. REPORTED = relayed by Mesh, not checked here. Paths are relative to `lab-01-document-assistant/` (LAB) unless stated. `W7` = `wp7/output/`.
- **What was run for Step 1:** read-only file inspection, `sha256sum`, and arithmetic. No model, no embedding, no rerank, no weights download, no git command that changes state. **One disclosed exception to the "no network" rule:** to pin the reranker, ClaudeBot read the public Hugging Face model API metadata (a metadata read only; no weights or other model files were downloaded) in Step 1. Those values are labelled "OBSERVED by ClaudeBot from HF metadata; not re-verifiable offline until Step 2 checks them" (3.1). The exception is to be reported in the run-end report and is listed for SA in section 9 item 1.

## 0. Scope Self-Check

Files touched by Step 1: exactly one, `docs/engineering/wp8-preregistration.md` (new). `deviations.md` is NOT touched: no deviation from the r1 plan is genuinely required (section 8.6 lists the points checked and why none is a conflict). Out-of-scope items are in section 9.

| # | Brief item | Where covered | Status |
|---|---|---|---|
| 1 | Status/authority, brief sha256, t1910u, base, docs-only, SA review before Step 2 | header, section 0 | Covered |
| 2 | Baseline: `pg500.store`, 4,076 chunks, 40/76, MRR@4 0.3487 (53/152), per subset, small store 54/76, 0.4934; sha256 cross-check | section 1 | Covered |
| 3 | Option 1: retriever c already BM25 + dense RRF | 2.0 | Covered |
| 3a | Follow-up #13 ablation diagnostic first; exact definitions, decision rule, diagnostic only | 2.1-2.3 | Covered |
| 3b | One pre-registered hybrid change, frozen numeric parameters, selected by a frozen rule; no tuning; no gain = no delta | 2.4-2.5 | Covered |
| 4 | Option 2: pinned offline cross-encoder, runtime, pool k, scoring rule, tie-break, latency/RSS budget, byte-determinism, STOP if unobtainable | section 3 | Covered; model availability is UNKNOWN (3.1); the HF metadata read is disclosed (header) |
| 5 | Combined check (alone, alone, both), orthogonality | section 4 | Covered |
| 6 | 76-question benchmark, subsets, effect sizes, paired bootstrap, McNemar, low-power "can't tell", per-query diff, no tuning | section 5 | Covered |
| 7 | DEV-9 / ER-3 75% bar revisit, honest verdict wording, WP7-DEV-2 pending sign-off | section 6 | Covered |
| 8 | Isolation under `wp8/`, rollback, zero edits to protected files with hashes | 7.1-7.2 | Covered |
| 8 | Can-fail suite (scorer, delta calculator, reranker/hybrid switches) | 7.3 | Covered |
| 8 | `.gitignore` plan, compact evidence, PR <= 7,500 added lines, no bulky blobs | 7.4 | Covered |
| 9 | Order of Step 2, gates before scoring, predictions, follow-ups, open questions | sections 8, 9 | Covered |
| - | Deviation entry only if required | 8.6 | None required; none appended |

No brief item was dropped or descoped. Items that cannot be settled in a docs-only step are OPEN items in section 9.

## 1. Baseline (OBSERVED)

Source files: `W7/scores.scaled.txt` (sha256 `a58b1d1b209eae0068f4ac28a70cfc687191f130cdeb26a7e50d9107f5ce806a`), `W7/scores.small.txt` (`1015c39a938e35f381f7892b326c62b1db63c99f74df6bb75ebdaa638c6c0031`), `docs/engineering/wp7-record.md` (`849081ae6b002bfc4032cc2f923e2d150eb56e616e04ccadc24e6b0550c6b371`), and the untracked `scores.scaled.json` (sha256 `8e3a46e641dfbad0bf87d1df78e707edd5897379f1324a339f86819c29152aed`) and `scores.small.json` (`33eb0d3926ee39032d699d774257c5107f17ad7f7474404bca69455663a9dce8`), read read-only from `/workspace/swarm/wt/claude/lab01-wp7/lab-01-document-assistant/wp7/output/`. Both JSON hashes were recomputed with `sha256sum` Dec 17 2026 and equal the pins in `W7/untracked-artifacts.sha256`. The 500-page store `pg500.store` (same worktree, `wp7/output/pg500.store/`): `records.jsonl` sha256 `9dc5516061a0209cace73f91060704fdefcee8d3a6a0a708a4746de4b7fd5d1b` (32,725,325 B), `manifest.json` sha256 `18ec97f9944359dd1fa8eb493355e5ef9b28f013954880823b48a9996c137411` (708 B); `record_count` 4,076, embedder `jinaai/jina-embeddings-v2-small-en` rev `44e7d1d6...`, dim 512 (recomputed and read Dec 17 2026; `records_sha256` in the manifest equals the file hash).

Retriever c on k = 4, display_k = 20, the 76 answerable questions (`scores.scaled.txt` TOTALS; `scores.small.txt`):

| Subset | n | Scaled hits | Scaled hit rate | Scaled MRR@4 (exact) | Small hits | Small MRR@4 (exact) |
|---|---|---|---|---|---|---|
| Q01-Q16 | 16 | 9 | 0.5625 | 0.3854 (37/96) | 12 | 0.5104 (49/96) |
| H01-H30 | 30 | 16 | 0.5333 | 0.3500 (7/20) | 23 | 0.5444 (49/90) |
| F01-F30 | 30 | 15 | 0.5000 | 0.3278 (59/180) | 19 | 0.4333 (13/30) |
| seen-46 | 46 | 25 | 0.5435 | 0.3623 (25/69) | 35 | 0.5326 (49/92) |
| **all 76** | 76 | **40** | **0.5263** | **0.3487 (53/152)** | **54** | **0.4934 (75/152)** |

- Small-store figures for H and F match `wp7-preregistration.md` 2.3 (23/30, 19/30). Scaled: 14 questions lost, 0 gained (`wp7-record.md` L7 and L140, `W7/score-comparison.md`). Gold-rank distribution all 76 (rank 1/2/3/4/miss): small 27/12/9/6/22, scaled 17/13/6/4/36; of the 36 scaled misses, 22 have the gold at rank 5-20 and 14 are outside the top 20 (`wp7-record.md` L102).
- **Pool ceiling (INFERRED, arithmetic on the line above):** a top-20 candidate pool contains the gold for 40 + 22 = 62 of 76 questions (81.6%); 14 questions are unreachable by any re-ranker of a top-20 pool.
- Displacement facts (OBSERVED, `wp7-record.md` L118, L185, L187): the 14 lost questions are Q06, Q12, Q14, H04, H06, H07, H18, H20, H23, H29, F09, F10, F14, F17 (`W7/breakage-log.md`, `wp7-record.md` L170-183). The pooled 56 displacing top-4 chunks split 36 ch 1-5, 20 ch 6-10 of #43, 0 from Tom Sawyer or Dubliners. The mechanism behind the 36 is INFERRED / OPEN (BRK-1 to BRK-3, follow-up 13).
- Baseline cost (OBSERVED, `W7/query-scaled.json`): scaled query p50 138.06 ms, p95 201.68 ms, max 241.31 ms, retrieve-only p50 123.03 ms, peak RSS 375,017,472 B; runtime onnxruntime 1.31.1, tokenizers 0.23.3, numpy 2.5.4, Python 3.13.5, intra_op = inter_op = 1.
- **Benchmark status (carried from WP-7 2.5, OBSERVED):** the 76 are a fixed regression benchmark, not a held-out set; every set has shaped earlier selections. WP-8 adds, drops, edits and re-splits no question. All 76 golds sit in #43 chapters 1-5, so WP-8 measures recovery from dilution, not coverage of the added books.

## 2. Option 1: hybrid retrieval hardening

### 2.0 What already exists (OBSERVED)

Retriever c is **already** a hybrid: reciprocal-rank fusion (constant 60, equal weights) of the dense jina-v2-small-en ranking and a BM25 ranking (`candidates/fusion.py` `RrfRetriever`, sha256 `6dce135ef5a7c2619c0c4f3fab009d6b09a07c73f4e116a0d50c3692a901f8f8`; `candidates/lexical.py` `Bm25Retriever`, k1 = 1.2, b = 0.75, Lucene idf `ln(1 + (N - n_t + 0.5)/(n_t + 0.5))`, sha256 `dc8ed7843ed9a402ce8030f75fcb826de099c3191a87bc02bb22d319b6c05751`), adopted in WP-4c. "Hybrid hardening" in WP-8 therefore means **changing one aspect of that existing hybrid** so that it holds at 4,076 chunks. It does not mean adding BM25. `candidates/` is not edited (7.2); the WP-8 variants live in `wp8/` and call the unmodified classes or subclass them there.

### 2.1 Diagnostic first: the follow-up #13 ablation (diagnostic only)

Source: `wp7-record.md` L339. **The diagnostic selects a mechanism label and nothing else. It is not an Option, it adds nothing to the system, and its scores are never reported as a hardening delta.** It runs before any Option 1 change is scored, and its output file is committed before the change is run (8, step 4).

**Inputs (fixed).** `pg500.store` records (4,076; ids, texts, vectors); the small store `store/output/pg43-chapters-1-5.store/records.jsonl` (151 records, sha256 `eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1`); query vectors replayed with `RecordedQueryEmbedder` from `candidates/output/step4/a.seen-query-vectors.jsonl` (sha256 `9807de3b3b65cc8440b0e83caf1238b85ccc75331a9f775dbc210eb4a8f8ffa0`) and `candidates/output/step5/c.fresh-query-vectors.jsonl` (`fdea5b525c88b797fb0a94db520ccf03409d55e74c4666d83167a6a43b6bf6b2`); the same 76 question texts. No live embedder, no model. The "original 151" ids are the 151 pg500 records whose `text_sha256` equals a small-store `text_sha256` (each matches exactly one pg500 chunk: OBSERVED by an offline reviewer check of all 151 on Dec 17 2026, not a WP-7 gate; Step 2 adds it as gate G1b).

**Frozen small-store BM25 statistics.** Same tokenizer `bm25_tokenize` and same k1, b. `N_s = 151`; `n_t,s` = number of small-store chunks containing token t (0 if absent); `avgdl_s` = mean small-store token count per chunk. Frozen idf: `idf_s(t) = ln(1 + (151 - n_t,s + 0.5)/(n_t,s + 0.5))` when `n_t,s > 0`, and **`idf_s(t) = 0` when `n_t,s = 0`**, exactly as `candidates/lexical.py` L152-162 does (a token in no chunk contributes 0). A3b/A4 therefore equal small-store BM25 on the originals and give new-chunk-only tokens no weight. Document length `dl(d)` is always the chunk's real token count; term frequency is the real count.

**Ablation arms (each is a full ranking of the 4,076 chunks unless stated; ranks and ties follow `fusion.py` rules; RRF constant 60):**

| Arm | Ranking |
|---|---|
| A0 | Unmodified c on pg500 (parity arm; must equal baseline, 8 step 1) |
| A1 | Dense only (cosine, 9 significant digits, ties by id) on all 4,076 |
| A2 | BM25 only, natural pg500 statistics, on all 4,076 |
| A3i | BM25 only with `idf_s` frozen, avgdl natural (pg500) |
| A3l | BM25 only with `avgdl_s` frozen, idf natural |
| A3b | BM25 only with `idf_s` and `avgdl_s` both frozen |
| A4 | RRF of dense (A1) and A3b over all 4,076 (**stats frozen, dilution kept**) |
| A5 | RRF of dense and BM25 computed with natural pg500 statistics, but **ranking only the original 151 ids** (dense and BM25 ranks recomputed within the 151; **stats shifted, dilution removed**) |
| A5g | RRF (constant 60) over the original 151 only, where each chunk's dense and BM25 ranks are its ranks in the **full 4,076-chunk** lists (natural stats), so rank gaps are kept and the new chunks are removed from competition only (**gaps kept, dilution removed**) |
| A6 | Dense only and BM25 only (natural) restricted to the original 151 (for the report; not used in the rule) |

**What is counted (on the 14 lost questions, L14, and the 36 ch 1-5 displacements).** For each arm: `R` = number of L14 whose gold chunk is in the arm's top 4 (fused top 4 for A0, A4, A5, A5g); `D` (reported only; it plays no part in the label rule or tie order) = number of the 36 (question, displacing ch 1-5 chunk) pairs, taken from the committed `W7/compact/breakage-diagnostic.json` and `W7/breakage-log.md`, in which that chunk still outranks the gold in the arm; hits on all 76 and on the 62 non-lost questions (a collateral check, informational). Also report per L14 question the gold rank in A1, A2, A3b, A4, A5, A5g.

**Mechanism counts and decision rule (frozen).** Define three counts out of 14:
- `E_stats = R(A4)`: lost questions recovered when only the BM25 statistics are returned to the small-store values.
- `E_dil = R(A5g)`: lost questions recovered when only the competition from the added chunks is removed (the rank gaps and the shifted statistics stay).
- `E_gap` = number of L14 recovered by A5 but **not** by A5g: recovered only when the rank inflation (gaps) is removed as well (RRF rank-gap shift, BRK-3). Reads as `|R(A5) \ R(A5g)|` over question ids.

**Label rule.** Let `E_max = max(E_stats, E_dil, E_gap)`. If `E_max >= 5` (more than one third of 14), the label is the mechanism with `E_max` (ties broken in the order STATS, then DIL, then GAP). If the two largest counts differ by at most 1, the label is suffixed MIXED (the selection in 2.4 still uses the single label chosen by the tie order). If `E_max < 5` the label is UNRESOLVED and 2.4 still selects the largest count, ties by the order STATS, DIL, GAP; **when all three counts are 0 the tie order applies, so STATS** (the first in the order; one rule, no special case). The record states "mechanism unresolved". C11 tests this. The numbers 5 and 1 are judgment calls fixed here (not fitted); SA is asked to accept them (section 9, item 2).
- **Secondary split (reported, does not enter the rule):** A3i against A3l against A3b says how much of a STATS label is idf and how much is average length (BRK-2 said this was not isolated). A6 against A1/A2 says whether the dense order among the originals is unchanged (WP-7 OBSERVED it is).
- **Limit (INFERRED):** the arms are not exclusive and the three counts overlap; A4, A5 and A5g overlap (A5g removes only competition; A5 removes competition and gaps), so the label is a screening decision for choosing one change, not proof of causation. The 14 questions are the same questions later scored (not held out): the label comes from rank patterns on L14 and is fixed by the rule before any hardening score exists, but the selection-optimism caveat of WP-7 2.5 applies and is repeated in the record.

### 2.2 Why a diagnostic before a change

BRK-1..3 (`W7/breakage-log.md`) name displacement by new #43 chunks, BM25 statistics shift and list dilution as causes, but record that the split between idf and average length was not isolated and that the mechanism behind the 36 ch 1-5 displacements is INFERRED (`wp7-record.md` L131, L187). Choosing a fix before testing the mechanism would be tuning to the score. The diagnostic makes the choice mechanical.

### 2.3 What the diagnostic cannot do

It cannot change any reported WP-7 number, does not evaluate a candidate system, and uses no rerank model. Its arms are never described as "hardenings". If any arm's all-76 hit count exceeds 40 that is a diagnostic fact, not an Option 1 result.

### 2.4 The one hybrid change (frozen; selected by the label, not by score)

Exactly **one** of these three is implemented and scored, determined by the 2.1 label. The other two are never run in WP-8 (they are follow-ups). No parameter below is tuned, and none is chosen after seeing any hardening score.

| Label | Change | Frozen definition and parameters |
|---|---|---|
| STATS | **H-S: per-source BM25 statistics** | BM25 for a chunk of source s uses `N_s'`, `n_t,s'` and `avgdl_s'` computed only over source s's own chunks (source = `source_id`: `pg43`, `pg74`, `pg2814`); k1 = 1.2, b = 0.75 unchanged; one merged BM25 list by raw score, ties by id; dense list, RRF constant 60 and all tie rules unchanged. Targets: statistics shift. Rationale: appending a book no longer changes another book's BM25 scores. Known limit (INFERRED): it does not remove shift from #43 chapters 6-10 (same source) and makes scores of different books less comparable |
| DIL | **H-D: list-depth cutoff** | In RRF, a chunk adds `1/(60 + rank)` from the dense list only if its dense rank <= **L = 20**, and from the BM25 list only if its BM25 rank <= **L = 20**; otherwise that list adds 0. Constant 60 and ties unchanged. L = 20 is `display_k`, chosen so a chunk's score depends only on ranks inside the reported window, not by fitting. Targets: dilution, only partly (INFERRED): it zeroes deep-list contributions but new chunks still compete inside the top 20, which A5g measures |
| GAP | **H-G: flatter RRF constant** [A1] | RRF constant **60 -> 120** [A1, SA ruling 2: was `60 -> 10`], equal weights, no cutoff; all else unchanged. 120 is a round larger value fixed here without a trial (no literature claim is made). Targets: rank-gap shift (INFERRED): a larger constant makes `1/(k + rank)` less sensitive to rank differences, so the inflated ranks of original chunks after scale-up cost them less fused score; it dampens rank-gap sensitivity instead of amplifying it (the Step 1 value 10 would have amplified it) |

- **The expected gain of any of the three may be nil** (INFERRED); a nil or negative result is allowed and reported under the no-tuning rule.
- **Evaluated once** on the 76 questions with `RecordedQueryEmbedder` (deterministic). If the change is found to be defective (a harness bug), the fix is logged as a breakage and both numbers are kept; nothing else is re-run with other parameters.
- **If it produces no gain it is reported as no delta** (WP-8 section 8; section 5.4 wording) and **no second change is tried**. "Tuning until the score moves" is barred: no other constant, no other L, no weights, no combination of H-S/H-D/H-G.
- **Switch:** a config field `hybrid_change` in {`none`, `H-S`, `H-D`, `H-G`}; `none` must reproduce c exactly (can-fail C4, 7.3).

### 2.5 Predictions (calibration only; section 8.7)

Stated in 8.7. They do not decide any verdict.

## 3. Option 2: top-k re-ranking with a pinned offline cross-encoder

### 3.1 The model (availability UNKNOWN until Step 2)

- **Pinned artifact (OBSERVED by ClaudeBot from HF metadata: the public Hugging Face model API metadata was read over the network Dec 17 2026, no weights downloaded; not re-verifiable offline until Step 2 checks them; source note `lab01-wp8-step1-notes/CONTEXT.md`):** `cross-encoder/ms-marco-MiniLM-L-6-v2`, revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`, license Apache-2.0, `BertForSequenceClassification`, 6 layers, hidden 384, 1 output logit (Identity activation), `max_position_embeddings` 512. Files used: `onnx/model.onnx` (fp32), 91,011,230 B, sha256 `5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a`; `tokenizer.json`, 711,396 B; `config.json`, 794 B; `tokenizer_config.json`, 1,330 B (`model_max_length` 512). Step 2 records the sha256 of the three small files on first fetch; they are then pinned by amendment before scoring (the CONTEXT note lists sizes but no hashes for them; UNKNOWN until fetched).
- **Not used:** `onnx/model_quint8_avx2.onnx` (23,200,716 B, sha256 `c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9`): quantisation changes the scores and is a different system. The `Xenova/ms-marco-MiniLM-L-6-v2` mirror (rev `a09144355adeed5f58c8ed011d209bf8ee5a1fec`) is not used either; using a mirror needs a dated amendment.
- **On disk today (OBSERVED, filesystem search Dec 17 2026 by ClaudeBot):** no reranker or cross-encoder weights under `/workspace/ai-eng-lab-models` (only jina-v2-small-en, nomic and bge-m3 embedders and a llama-3.2-3b GenAI model). Availability offline is therefore UNKNOWN until Step 2 fetches and hash-checks the files (the download for Step 2 is approved by Russell, see the next bullet).
- **Acquisition:** a model-file fetch is a download, not a provider call. Russell approved the download for Step 2 (OBSERVED, t130u, Dec 17 2026 11:08 AM CT: "You have the ok to download it"). The download is NOT done in Step 1 (docs only); it happens in Step 2, after Solutions Architecture has reviewed this document. [A1, SA ruling 5] Locked: upstream `cross-encoder/ms-marco-MiniLM-L-6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` only, **no mirror**. Location (was proposed, now fixed): `/workspace/ai-eng-lab-models/wp8/ms-marco-MiniLM-L-6-v2/` (outside the repo; never committed; a copy or symlink under `wp8/models/` is git-ignored). Hashes are checked before every use. [A1] After the fetch and before any scoring: verify `onnx/model.onnx` sha256 `5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a` (mismatch = STOP, last bullet of 3.1), then commit the pinned sha256 of `tokenizer.json`, `config.json` and `tokenizer_config.json` (dated amendment A2 in this file plus `wp8/output/reranker-pins.json`). SA accepted the disclosed Step 1 read-only HF metadata lookup.
- **If the model cannot be obtained offline or a hash does not match: STOP.** Log a breakage entry of stage `model` (`reranker-unavailable`), report Option 2 as NOT RUN, and continue Option 1 only. **No substitute model, no quantised variant, no mirror, no live API reranker** is used without a dated amendment signed off by SA. This is reported as not run, never as "no delta".

### 3.2 Runtime (fixed)

`/workspace/wenv/bin/python` (Python 3.13.5) with onnxruntime 1.31.1 (CPU execution provider only), tokenizers 0.23.3, numpy 2.5.4 (OBSERVED, same as the WP-7 runtime). No transformers, no torch. Session options: `intra_op_num_threads = 1`, `inter_op_num_threads = 1`, `execution_mode` sequential, graph optimisation level ENABLE_ALL, `enable_cpu_mem_arena` default; same as WP-7's single-thread setting. Input names (`input_ids`, `attention_mask`, `token_type_ids`) and the output shape `[1,1]` are read from the model graph in Step 2 and recorded; a mismatch is a STOP (UNKNOWN until loaded). The box has 8 CPUs and 15 GiB RAM, shared (OBSERVED); single thread keeps the timing repeatable.

### 3.3 Pool, scoring rule and tie-break (fixed)

- **Candidate pool k = 20**: the top 20 of retriever c (unmodified in the Option 2-alone arm), which is `display_k`. Pool ceiling 62/76 (section 1). Items below rank 20 keep their c order and are never promoted.
- **Pair construction:** `encode(query, chunk_text)` with the tokenizer's own template (`[CLS] query [SEP] chunk [SEP]`, `token_type_ids` 0/1), `truncation = only_second`, **`max_length = 512`**; the query is the exact string of the test file; the chunk is the record's `text` unmodified. Chunk text longer than the window is truncated at its tail (INFERRED: the largest chunk is 1,042 jina tokens, so some golds may be cut; Step 2 counts truncated pairs and reports it).
- **Batch:** 1 pair per forward pass, no padding, 20 passes per question (avoids batch-dependent numerics).
- **Score:** the single raw logit as float32, cast to Python float. No sigmoid.
- **Order:** sort the pool by logit descending. **Tie-break:** logits are compared after rounding to 6 significant digits (`float(format(x, ".6g"))` [A1, SA ruling 3: was `format(x, ".6g")`, a string, whose comparison is lexicographic and mis-orders negative and differently scaled logits]); if equal, the **original c rank ascending** (the pool order), then chunk id ascending. Top 4 of the sorted pool is the answer; ranks 5-20 in the report follow the same order.
- **Switch:** config `rerank` in {`off`, `on`}, `off` must reproduce the input ranking byte for byte (C5, 7.3).

### 3.4 Budgets and determinism

- **Latency:** added re-rank time per question (20 passes, tokenization included, single thread, warm-up 1 pass, 5 timed passes over the 76 questions as in WP-7): **p50 <= 1,000 ms and p95 <= 2,000 ms** on top of the baseline p50 138.06 ms. These are budgets (judgment, INFERRED as plausible for a 6-layer 384-hidden model at <= 512 tokens on avx512 CPU; no measurement exists, UNKNOWN). Exceeding a budget is reported as a finding and does not change any score or invalidate the run.
- **Peak RSS:** process peak (`ru_maxrss` basis as in WP-7 `query-scaled.json`) **<= 1,073,741,824 B (1 GiB)** with store, BM25, dense retriever and reranker loaded; baseline 375,017,472 B so the reranker may add up to about 698 MB (INFERRED: the fp32 model is 91 MB). Same reporting rule.
- **Byte-determinism check:** run the scoring twice in two fresh processes. The logits of every (question, pool item) pair (76 x 20 = 1,520 float32 values, written as hex) and the final top-20 id lists must have identical sha256 across the two runs, and equal the committed compact output **on the same machine and ORT build** (limit, INFERRED: AVX512 vs AVX2 kernel choice under `ENABLE_ALL` fusions can change float32 bits, so equality with the committed output cannot be verified on another CPU or in CI; `reranker-pins.json` records the CPU flags and onnxruntime version). Any difference is a breakage and the run is invalid until diagnosed (not "close enough"). A separate smoke check before scoring uses 5 fixed synthetic (query, passage) pairs, none from the benchmark, to prove load, shapes, and repeatability without looking at a benchmark score.
- **CI:** existing CI (`.github/workflows/ci.yml` L120-135, OBSERVED) already conditionally fetches pinned embedder weights with size and sha256 checks, so CI is not offline today; the WP-8 rule is that **WP-8 adds no download step to CI**. Reranker unit tests use a stub scorer (7.3), and any test that needs the real model is skipped with an explicit "SKIPPED: model absent" line counted in the record.

## 4. Combined check (reporting only)

Arms, each scored once: **1-alone** (selected hybrid change, rerank off); **2-alone** (unmodified c, rerank on, pool = c top 20); **1+2** (selected change gives the ranking, pool = its top 20, rerank on). The baseline is `none`/`off`.

- **Orthogonality definition.** Option 1 changes how the first-stage ranking is formed; Option 2 only reorders the first 20 items of whatever first stage it is given. They are *orthogonal by construction* if (a) the two switches are independent config fields, (b) the reranker reads only the pool (ids and texts) and never the first-stage scores, and (c) with `rerank = off` the 1+2 arm equals the 1-alone arm exactly and with `hybrid_change = none` it equals the 2-alone arm exactly (can-fail C4, C5, and the tests in 7.3). The combined arm is reported only if (a)-(c) pass. Otherwise it is listed NOT REPORTED with the reason.
- **Empirical reporting (descriptive, no claim of additivity):** Delta_hit(1+2), Delta_hit(1), Delta_hit(2), the interaction `Delta(1+2) - Delta(1) - Delta(2)`, and the overlap of the gained sets (`|G1 ∩ G2| / min(|G1|, |G2|)`, undefined if either is empty), each with the section 5 interval for the arms. The pool ceiling of the 1+2 arm is recomputed from the 1-alone display ranks.
- The combined arm is **not** a third hardening option (ER-7, r1 plan field 3). It is a measurement of the two chosen options together and is labelled so in the record.

## 5. Statistical and evaluation rules

### 5.1 Benchmark and comparison

The exact 76 answerable questions: Q01-Q16 (`tests/test-set.json`, sha256 `5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4`), H01-H30 (`tests/test-set-heldout.json`, `9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad`), F01-F30 (`tests/test-set-fresh.json`, `f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465`). Q17-Q20 are not scored. Metrics as in WP-7: k = 4, display_k = 20, gold matched by `text_sha256`, HIT = gold in top 4, MRR@4 counts 0 beyond rank 4, denominator 76. Subsets: Q01-Q16, H01-H30, F01-F30, seen-46, all 76. The comparison for every option is **option minus the WP-7 scaled baseline** (section 1, positive = gain), on the same store and the same recorded query vectors.

### 5.2 Effect sizes and tests (reuse WP-7 2.4 exactly)

- For question i: `b_i` = HIT on baseline, `o_i` = HIT on the option; `rb_i`, `ro_i` reciprocal ranks (0 beyond 4). **Delta_hit = mean(o) - mean(b); Delta_MRR@4 = mean(ro) - mean(rb).**
- **Primary: paired percentile bootstrap** over questions, **B = 10,000**, **`random.Random(70001)`**, indices drawn with `randrange(n)` in order, same resample for hits and MRR, each subset resampled within itself, the generator **re-seeded with 70001 at the start of every subset** in the order Q01-Q16, H01-H30, F01-F30, seen-46, all 76; sorted replicate values, the 95% interval is the values at 0-based indices **250 and 9749**. Implementation: import `paired_bootstrap`, `mcnemar_exact`, `wilson` from `wp7/score_stats.py` (sha256 `d8a78e686a70d0f63430c2541cd1c86f2d99456f1c5c0bbd1ccedd1e7e14f627`, read-only, not copied) after checking its hash and a golden-value test (7.3 C3). If its interface does not fit, a copy under `wp8/` is made with a diff against the original recorded; the method is not changed.
- **Descriptive exact test:** lost `b` = HIT on baseline and MISS on the option, gained `c` = the reverse; two-sided exact McNemar `p = min(1, 2 P[X <= min(b,c)])`, X ~ Bin(b+c, 0.5). A number, not a gate. Also report Wilson 95% for each hit rate (z = 1.959964) and the Newcombe-Wilson unpaired interval as the conservative secondary (as in WP-7); if primary and secondary disagree on whether 0 is inside, report both and write "can't tell".

### 5.3 Low-power rule (frozen)

With n = 76 and `d = b + c` discordant pairs, the smallest possible two-sided exact p is `2 x 0.5^d`. **Low power** is declared when (i) the paired bootstrap interval for Delta_hit (all 76) contains 0 (this only encodes that any null is "can't tell"), **or** (ii) `d <= 5` (no result can reach p < 0.05) **or** (iii) the interval half-width `(hi - lo)/2` exceeds 0.05 (about 4 hits). Whenever low power is declared, a null or a point estimate whose interval contains 0 reads **"can't tell"**, never "no effect" [A1, SA ruling 4: the undefined phrase "a small gain" is removed]. The words "no effect" or "equivalent" are allowed only if the whole interval lies within +/- 4/76 = +/- 0.0526 (an equivalence margin chosen by the author, section 9 item 3), which is not expected at n = 76 (INFERRED: for d about 10 the half-width is about 0.09).

**Precedence of 5.3 and 5.4 [A1, SA ruling 4].** Section 5.4 governs GAIN and HARM: when both the primary bootstrap interval and the Newcombe interval exclude 0, the class is GAIN or HARM even if condition (iii) (half-width > 0.05) holds. The low-power "can't tell" label applies only when an interval contains 0 or `d <= 5`; with `d <= 5` no exact result can reach p < 0.05, so a case with both intervals excluding 0 but `d <= 5` is classed POSSIBLE GAIN or NO GAIN / LOSS with "can't tell" (INFERRED reading of the ruling, fixed here before any score). The +/- 0.0526 margin gates only the words "no effect" and "equivalent"; it never gates GAIN or HARM. C12 tests each of these cases.

### 5.4 Wording classes per option (all 76, chosen mechanically)

| Class | Condition | Report wording |
|---|---|---|
| GAIN | point Delta_hit > 0, the interval lower bound > 0 and the Newcombe interval also excludes 0 (otherwise POSSIBLE GAIN, "can't tell") | "gain distinguishable from 0 on this benchmark" (regression benchmark, not held out) |
| POSSIBLE GAIN | point > 0 and the primary or the Newcombe interval contains 0 | "gain of +x hits, can't tell" |
| NO DELTA | point = 0 | "no delta (reported as no delta, not tuned)"; with low power also "can't tell" |
| NO GAIN / LOSS | point < 0 and the primary or the Newcombe interval contains 0 | "no gain; point estimate -x, can't tell" |
| HARM | interval upper bound < 0 and the Newcombe interval also excludes 0 (otherwise NO GAIN / LOSS, "can't tell") | "harm distinguishable from 0" |

A MRR or subset movement against the all-76 direction is stated as a finding, not used to reclassify. No class is changed after the fact. **No tuning-until-it-moves:** one pre-registered configuration per option, scored once; the reported number is that one.

### 5.5 Per-query regression diff (each option and the combined arm)

One row for every one of the 76 questions where anything changed, plus a summary for those that did not: `id`, subset, baseline top-4 rank (or `-`) and display rank (top 20 or `-`), option rank and display rank, status in {GAINED (miss -> hit), LOST (hit -> miss), UP (hit rank improved), DOWN (hit rank worsened), DISPLAY-UP, DISPLAY-DOWN (miss with rank 5-20 moved), SAME}, and for GAINED/LOST the chunk ids entering/leaving the top 4 (with book and chapter tag as in WP-7). Totals: gained, lost, up, down, same; and the gold-rank distribution (rank 1/2/3/4/miss) beside the baseline row 17/13/6/4/36. Committed as `wp8/output/diff.<arm>.jsonl` plus a Markdown rendering; the L14 rows are marked.

## 6. DEV-9 / ER-3 75% retrieval bar revisit (WP7-DEV-2 deferral)

**Facts (OBSERVED):** DEV-9 (`deviations.md` L59-64): the ER-3 pass bar for WP-4 is 12 of 16 answerable questions (75%) and "is still revisited at WP-7 scale-up"; WP7-DEV-2 (L359) deferred that revisit to WP-8 and sets no bar, "pending Russell's sign-off at the WP-7 merge gate" (UNKNOWN whether it has been given; the deferral is a recommendation, not a settled change to DEV-9). The small store is 54/76 = 71.1% and 12/16 = 75.0% on Q01-Q16; the 500-page baseline is 40/76 = 52.6% and 9/16 = 56.3%. 75% of 76 is exactly 57 hits.

**How WP-8 revisits it.** WP-8 does not edit DEV-9 or set a new bar. It reports, for each of the two options and the combined arm, the all-76 hit count and Wilson 95% interval, and the Q01-Q16 count against the literal DEV-9 bar (12 of 16), then classifies the **best arm** (the arm with the most all-76 hits; ties by lower regression count, then 1-alone, 2-alone, 1+2) with this frozen table. This is read-only reporting: no arm is chosen or tuned to cross a line.

| Result (best arm, all 76) | Verdict wording |
|---|---|
| x >= 57 | "Reaches the 75% ER-3 line on the 500-page store as a point estimate (x/76). The Wilson interval [lo, hi] is reported as computed and said to span or exclude 75% accordingly (for x = 57 it is [0.642, 0.834]; for x >= 65 the lower bound exceeds 0.75); only if it spans 75% is this not evidence that the true rate is at or above 75%. The benchmark is a regression set, not held out." Sign-off needed before any change to DEV-9 |
| 54 <= x <= 56 | "Recovers the small-store level (54/76 = 71.1%) but stays below 75%" |
| 41 <= x <= 53 | "Partial recovery of the 14 lost hits; below the small store and below 75%" |
| x <= 40 | "No recovery on the 500-page store; below 75%" |

Q01-Q16 is worded separately against the literal DEV-9 bar: "Q01-Q16: y/16 (12/16 bar met / not met), point estimate; n = 16, can't tell beyond the point estimate."

**If neither option reaches 75% (the honest verdict, written before any result):** "Neither hardening brings retrieval on the 500-page store to the 75% ER-3 line; the best arm's point estimate stays below 75% on this benchmark (the Wilson interval spans or excludes 75% as computed: INFERRED offline, it lies wholly below 75% for x <= 49 and reaches 75% for x >= 50, and at the baseline 40/76 it is [0.416, 0.635]; so a point estimate below 75% does not by itself show that the true rate is below 75%). The WP-7 and WP-8 measurements do not support restating the bar as met. Whether the bar should be restated (for example as a relative bar) is for Russell, not decided by this packet." If Russell's sign-off on WP7-DEV-2 is not on record when the WP-8 record is written, the record says the revisit is built on an unsigned deferral (OPEN, section 9 item 4). The record also states that the small store itself was below 75% on the pooled 76 (71.1%) and that all intervals treat questions as independent (INFERRED: true uncertainty is wider).

## 7. Isolation, rollback, can-fail suite, PR size cap

### 7.1 Layout (all new files under `wp8/`)

```
wp8/.gitignore            first Step 2 commit, before any output exists (7.4)
wp8/variants.py           hybrid variants H-S, H-D, H-G, ablation arms (calls candidates/ unchanged, no edit of it)
wp8/rerank.py             reranker wrapper, pool logic, stub scorer
wp8/harness.py            scoring over pg500.store, gates, diff, stats driver (imports wp7/score_stats.py read-only)
wp8/canfail_suite.py      can-fail suite (7.3)
wp8/check_pr_size.py      PR-size and blob checker (7.4)
wp8/output/               compact committed evidence (7.4); wp8/output/scratch/ and models/, store-copy/ are git-ignored
docs/engineering/wp8-record.md   (Step 2, new)   docs/engineering/deviations.md (append-only, only if needed)
```

The only writes outside `wp8/` in all of WP-8 are `wp8-preregistration.md` (this file), `wp8-record.md`, and, only if needed, an appended deviation entry. **Rollback (WP-8 section 8):** `rm -rf wp8/` (plus deleting the two docs) leaves the WP-7 system, the small store and every earlier artifact byte-identical. The `pg500.store` is copied read-only into git-ignored `wp8/store-copy/` (hashes checked, 7.2); the WP-7 original is never opened for writing. If the copy is impossible, the harness reads the WP-7 path read-only; a rebuild needs live embedding and is not allowed without approval.

### 7.2 Protected set (zero edits; sha256 OBSERVED Dec 17 2026 at base `cd8e5774`)

Proof method: `sha256sum -c` of this list before the first Step 2 command and after the last, `git diff --name-only cd8e5774` restricted to allowed paths, and a `deviations.md` prefix proof (`deviations.md` at base is 385 lines, sha256 `fe59464733207b263d22e88599836418fcce2cc228c8bfb0d53dfa792f97f518`; the first 385 lines of the final file must hash to the same value).

| Group | File | sha256 |
|---|---|---|
| tests | `tests/test-set.json` | `5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4` |
| tests | `tests/test-set-heldout.json` | `9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad` |
| tests | `tests/test-set-fresh.json` | `f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465` |
| small store | `store/output/pg43-chapters-1-5.store/records.jsonl` | `eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1` |
| small store | `.../manifest.json` | `8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62` |
| retriever c | `candidates/fusion.py` | `6dce135ef5a7c2619c0c4f3fab009d6b09a07c73f4e116a0d50c3692a901f8f8` |
| retriever c | `candidates/lexical.py` | `dc8ed7843ed9a402ce8030f75fcb826de099c3191a87bc02bb22d319b6c05751` |
| vectors | `candidates/output/step4/a.seen-query-vectors.jsonl` | `9807de3b3b65cc8440b0e83caf1238b85ccc75331a9f775dbc210eb4a8f8ffa0` |
| vectors | `candidates/output/step5/c.fresh-query-vectors.jsonl` | `fdea5b525c88b797fb0a94db520ccf03409d55e74c4666d83167a6a43b6bf6b2` |
| WP-7 code | `wp7/score_stats.py` | `d8a78e686a70d0f63430c2541cd1c86f2d99456f1c5c0bbd1ccedd1e7e14f627` |
| WP-7 code | `wp7/scale_harness.py` | `e547d65df4de5ecb84ca9f1cbc94a45c0d5d6bb8f70f02897269ab4af0d9caa7` |
| WP-7 code | `wp7/thresholds.py` | `a4357c0aa86c227b0656b52889caddac4d611266d2bf9a6838b9bd347622d2af` |
| WP-7 code | `wp7/canfail_suite.py` | `b09f6da011f1ea664a7fe461cdb45259639aecb05c8c77be30030fc936e6491f` |
| WP-7 code | `wp7/cf4_scan.py` | `30742c3ec75625e3831e42ef429cda69f5da1f5c0e83a41fa31342b2143990d9` |
| WP-7 outputs | `W7/breakage-log.md` | `c0e8be808203fdb009262f6a4b8d14957a31171b3638b6e2bd122363b3154857` |
| WP-7 outputs | `W7/compact/breakage-diagnostic.json` | `93b8436649a43e867d44850d6cfbf4c40f060a332f6de4cb715892ceca1aba71` |
| dense retriever | `retriever/retriever.py` (`Retriever`, `RecordedQueryEmbedder`) | `e1259cc6bc342a8eddaeff84765066d2dbe48066d6bcefa496d16c1800bbd5cf` |
| WP-7 docs | `wp7-preregistration.md`, `wp7-record.md` | `edaababb6dbe3156b85b3d59bf86fdd05cf99b7eb8d08dc614e7ba97b9cd7913`, `849081ae6b002bfc4032cc2f923e2d150eb56e616e04ccadc24e6b0550c6b371` |
| WP-7 outputs | `W7/scores.scaled.txt` | `a58b1d1b209eae0068f4ac28a70cfc687191f130cdeb26a7e50d9107f5ce806a` |
| WP-7 outputs | `W7/scores.small.txt` | `1015c39a938e35f381f7892b326c62b1db63c99f74df6bb75ebdaa638c6c0031` |
| WP-7 outputs | `W7/untracked-artifacts.sha256` | `6109348fee63fa0d91bf8c3d6e7988090326919d9c97eb695db7d01e7470ab3f` |
| WP-7 outputs | `W7/score-comparison.md` | `0942bf26d131875404cbea6ad9dfb476b485c9472bed99462924f6bbc39177cf` |
| WP-7 untracked | `scores.scaled.json`, `scores.small.json` (WP-7 worktree) | `8e3a46e641dfbad0bf87d1df78e707edd5897379f1324a339f86819c29152aed`, `33eb0d3926ee39032d699d774257c5107f17ad7f7474404bca69455663a9dce8` |
| WP-7 untracked | `pg500.store/records.jsonl`, `manifest.json` | `9dc5516061a0209cace73f91060704fdefcee8d3a6a0a708a4746de4b7fd5d1b`, `18ec97f9944359dd1fa8eb493355e5ef9b28f013954880823b48a9996c137411` |

Step 2 writes the complete hash list (this table plus every other `tests/`, `store/`, `checker/` and `candidates/output/` file already pinned in `W7/unchanged-proof.txt`, which holds a before and an after list of about 268 entries each) to `wp8/output/unchanged-proof.txt` before and after. WP-1..WP-7 contracts and artifacts are covered by that list; `.github/` is also unchanged (CI wiring is an open item, section 9 item 6).

### 7.3 Compact can-fail suite (`wp8/canfail_suite.py`, no network, no model; the reranker uses a stub)

Each row is run on scratch copies (under git-ignored `wp8/output/scratch/`); expected result is that the check **fails/detects**; a row where detection does not occur is `NOT_AS_EXPECTED` and blocks interpretation of any score (same rule as WP-7 2.8). Rows are evaluated before scoring and again last (after the final output), with the after-proof of 7.2.

| Row | What is broken | Expected detection |
|---|---|---|
| C1 scorer | deliberately shuffled ranking over all 4,076 (seed `wp8-c1`) | scorer reports hits <= 2 (chance limit `L = 2` at N = 4,076, `wp7-preregistration.md` B2) while the true baseline ranking still scores 40 |
| C2 scorer | gold hashes deranged across questions (fixed derangement) | hits <= 7 [A1, SA ruling 1: was `hits <= 2`; raised to match WP-7 B3's observed 4/76 under derangement] |
| C3a delta | synthetic (baseline, option) pairs with a known answer (+5 gained, 0 lost: Delta = +5/76, McNemar p = 0.0625) | exact golden values for Delta, b, c, p and for the bootstrap endpoints under seed 70001 |
| C3b delta | sabotage: swap baseline and option; bootstrap index 250/9749 -> 251/9750; reseeding removed | sign flips / golden-value mismatch / interval differs; each caught |
| C3c delta | identical baseline and option | Delta = 0, b = c = 0, p = 1, class NO DELTA (not GAIN) |
| C4 hybrid switch | (a) `hybrid_change = none` vs unmodified `RrfRetriever`; (b) each of H-S, H-D, H-G vs none; (c) sabotage: parameter ignored (L or constant not applied; per-source stats replaced by global) | (a) 76 rankings byte-identical top 20; (b) at least one of the 76 top-20 lists differs on a synthetic fixture where it must differ, and the 2.1 frozen-stats arm equals small-store BM25 exactly on the 151-only store; (c) the "switch on equals switch off" fixture check fails |
| C5 rerank switch | stub scorer: (a) reversed-pool scorer; (b) constant scorer; (c) scorer favouring rank-20 item; (d) pool wrongly set to 4; (e) `rerank = off`; (f) [A1] negative-logit stub: logits such as `-3.2, -0.5, -10.0, -1.2345671, -1.2345674` (the last two equal after `float(format(x, ".6g"))`); sabotage: sort on the string `format(x, ".6g")` or on `abs(x)` | (a) top 4 = pool reversed; (b) order = c order (proves tie rule); (c) rank-20 item becomes rank 1 (a pool of 4 cannot, so (d) is detected); (e) output byte-identical to input; (f) order is numeric descending (-0.5, -1.23457, -3.2, -10.0), the rounded tie is resolved by c rank, and each sabotage gives a different order and is caught |
| C6 determinism | second run with injected noise (1e-6) in one logit | the byte comparison (sha256 of hex logits) fails |
| C7 parity gate | one baseline ranking edited in a scratch copy; one chunk id swapped | gate G0 (8 step 1) fails |
| C8 ablation arms | A4 built with pg500 statistics instead of `idf_s`/`avgdl_s`; A4 with `idf_s = ln(304)` for absent tokens instead of 0; A5 not restricted to 151; A5g with ranks recomputed within the 151 (gaps lost) | A4 then equals A0 (detected: fixed-point test) / A4 differs from small-store BM25+dense on a fixture with a new-chunk-only token / A5 ranking contains an id outside the 151 / A5g then equals A5 on a fixture where they must differ |
| C9 protected-set | one byte flipped in a scratch copy of a protected file | `sha256sum -c` fails |
| C10 size gate | scratch tree with a 300 KB file and a diff of 7,501 added lines | `check_pr_size.py` exits non-zero on each |
| C11 decision logic | synthetic counts (E_stats, E_dil, E_gap) -> label and chosen change, incl. ties, MIXED, `E_max < 5` and all-zero (-> STATS); sabotage: swapped tie order | each case gives the frozen label/change; the sabotage changes at least one case and is caught |
| C12 class and verdict logic | synthetic intervals -> each 5.4 class (incl. [A1] both intervals excluding 0 with half-width > 0.05 -> GAIN/HARM; `d <= 5` with both excluding 0 -> "can't tell"; equivalence wording only inside +/- 0.0526), and x = 57/56, 54/53, 41/40 -> each section 6 row; sabotage: off-by-one at 57/56 and 54/53 | every class and row matches; the sabotage is caught |
| U1 last | inputs unchanged (7.2 before and after; prefix proof; `git status --porcelain` limited to allowed paths) | any difference makes the run invalid |

Runs offline in under a minute (INFERRED; none of C1-C12 loads a model). Results are written to `wp8/output/wp8-canfail-record.json` (compact).

### 7.4 `.gitignore`, compact evidence and the 7,500-line cap (from day 1)

- `wp8/.gitignore` is the **first** file of the first Step 2 commit, before any output exists. Ignored: `store-copy/`, `models/`, `output/scratch/`, `output/raw/`, `*.onnx`, `*.npy`, `*.bin`, `*.log`, `__pycache__/`. Bulky scratch (full 4,076-record BM25 matrices, copies of `scores.*.json`, copies of the store) goes only to ignored paths.
- **Committed evidence is compact:** one-line JSON per arm or per question (`separators=(',',':')`), no pretty-printing, no vectors, no chunk texts. Planned: `baseline.top20.jsonl` (76 lines), one `rank.<arm>.jsonl` per arm (76 lines each: ablation arms A0, A1, A2, A3i, A3l, A3b, A4, A5, A5g, A6 (10 files), options 1, 2, 1+2), `diff.<arm>.jsonl`, `diagnostic.json`, `gates.json`, `stats.json`, `selection.json` (the 2.1 label and chosen change, committed before 2.4 is run), `wp8-canfail-record.json`, `latency-rss.json`, `reranker-pins.json`, `breakage-log.md`, `unchanged-proof.txt`, `wp8-record.md`.
- **Line budget (INFERRED planning values):** code <= 1,800 lines, can-fail suite <= 600, evidence JSONL + MD <= 2,000, `wp8-record.md` <= 450, this file <= 450: about 5,300 added lines against the 7,500 cap (WP7-DEV-3 context: a swarm rule relayed by Mesh [REPORTED]).
- **Hard checks:** `wp8/check_pr_size.py` runs before every commit: (1) `git diff --numstat origin/main...HEAD` plus staged changes, sum of added lines must be <= 7,500 (action at > 6,500: stop adding evidence); (2) no staged or new file larger than 200 KB; (3) no blob larger than 1 MB anywhere in `git rev-list --objects origin/main..HEAD` (branch history, not only the final tree), so no bulky blob is ever committed and later removed (the WP-7 history problem of `859d454` and `a55e313`, `WP7-DEV-3`). Any bulky file is added to `.gitignore` before it is created, never after. A branch that fails (3) is rebuilt from a clean branch before any push (no push is made in Step 1 or without approval).

## 8. Order of Step 2, gates, predictions

### 8.1 Order (each step committed locally before the next; no step starts before SA review of this file)

0. Pre-flight: verify the brief and protected hashes (7.2); create `wp8/.gitignore` and `check_pr_size.py`; first commit. Copy `pg500.store` into `wp8/store-copy/` and check its two hashes.
1. **G0 baseline parity (before any scoring):** re-score `pg500.store` with unmodified c, `RecordedQueryEmbedder`, k = 4, display_k = 20: must reproduce **40/76**, MRR@4 **53/152**, per-subset 9/16, 16/30, 15/30, and **per-question gold ranks and the top-4 and top-20 id lists** of `scores.scaled.json` (sha `8e3a46e6...`; if the untracked file is gone, the committed `scores.scaled.txt` allows gold-rank parity only and the record says so). Mismatch is a STOP. Write `baseline.top20.jsonl`.
2. Other gates: G1 gold uniqueness on pg500 (76 golds match exactly one chunk); G1b the 151 small-store `text_sha256` values each match exactly one pg500 chunk; G2 recorded query vectors present for all 76 (no live embedder is needed for Option 1 and the diagnostic; Option 2 needs none either, the reranker takes text only); G3 protected hashes; G4 test-file hashes.
3. Can-fail suite C1-C12 `AS_EXPECTED` on every row (stub reranker, no model), committed.
4. **Option 1 diagnostic (2.1)** on the L14/36: write `diagnostic.json` and `selection.json` (label, counts, chosen change H-S/H-D/H-G), **commit** them. Then implement and score the selected change once (2.4).
5. **Option 2:** obtain the model (download approved by Russell for Step 2, t130u; location and mirror still for SA, 3.1); verify hashes and the 5-pair smoke check; score once (pool 20); run the byte-determinism pass and the latency/RSS pass (live timing only; scores are replayed from recorded vectors).
6. Combined arm if 4's orthogonality conditions hold; stats (5.2-5.5) for each arm; DEV-9 verdict (section 6).
7. `wp8-record.md`, breakage log (including `"nothing broke"` only if true), `unchanged-proof.txt` after-snapshot, C-suite re-run, U1 last, `check_pr_size.py`. Run-end report to Principal Architect `1a5f73d2-0d11-4cff-91d1-19c01f3b4417` with copy to Mesh `aa925fa8-c56a-41b9-8348-1202b57685f4`: commit SHA, file sha256s, scope self-check, cost.

### 8.2 Run valid

A run is valid only if G0-G4 and G1b pass and C1-C12 and U1 are `AS_EXPECTED`. Otherwise no score is interpreted and a breakage is logged. A defect found after scoring is fixed under the breakage log and both numbers are kept.

### 8.3 Single-run policy

Each arm is scored once. Re-runs are allowed only for (a) the byte-determinism check and (b) a logged defect fix. A hardening that does not move the score is reported as no delta (section 5.4); it is never re-parameterised.

### 8.4 Failure and rollback

A failed Option leaves WP-7 intact (7.1). Option 2 unobtainable is NOT RUN (3.1). The record never calls a not-run option "no effect".

### 8.5 Breakage log

Format as WP-7 section 6 (stages: corpus, model, retrieve, rerank, score, harness, can-fail). A breakage marked `UNDIAGNOSED` makes the run FALSIFIED (UNDIAGNOSED) in the same sense as WP-7 2.8; WP-8 has no PO-5 verdict, so the effect is that no hardening is reported as a delta.

### 8.6 Deviation check (no entry appended)

Checked against r1 WP-8 (`05-work-packets-and-returns.md` L303-324) and ER-7: objective (two of hybrid, re-rank, chunk-size): ER-7 picked hybrid and re-rank; the r1 text says "hybrid retrieval" and c already is hybrid, which is read as hardening that hybrid, not a conflict; write set (hardening code + measured deltas) and exclusions (no third option, no contract change): respected, the diagnostic and combined arm are measurements, not options; field 7 (PO-1 oracle re-run per option, one delta per option): met; field 8 rollback: met; no chunk-size experiment, so the XP-2 note in field 6 does not apply. The local reranker is a new model dependency but ER-7 chose re-ranking, so it is not a plan change. The 7,500-line cap and can-fail suite come from the brief and swarm rules. **Result: no deviation is genuinely required, so `deviations.md` is not touched.** If SA reads any point above as a conflict, a `WP8-DEV-1` entry is appended in Step 2 before the affected work.

### 8.7 Predictions (calibration only, no verdict rests on them; judgment, not computed; UNKNOWN until measured)

| # | Prediction | Point | Band |
|---|---|---|---|
| P1 | Diagnostic label | STATS or DIL (BRK-2 reports BM25 stats shift and dense order unchanged among the originals) | label only |
| P2 | Option 1 (selected change) all-76 hits | 42/76 | 38-48 |
| P3 | Option 2 all-76 hits | 46/76 | 36-56 (ceiling 62; the model is trained on MS MARCO web queries, and truncation at 512 may cut some golds; UNKNOWN on literary text) |
| P4 | Option 1 gains no more than 6 questions and loses at most 3 | - | rule |
| P5 | The best arm stays below 57/76 (75%) | - | rule |
| P6 | Option 2 added latency p50 | 600 ms | within the 3.4 budget |

A prediction that fails is a finding, not a failure of WP-8.

## 9. Follow-ups and open questions (for Solutions Architecture / Mesh)

1. **Model acquisition (Option 2):** Russell approved the download for Step 2 (OBSERVED, t130u, Dec 17 2026 11:08 AM CT: "You have the ok to download it") for the pinned files (about 91 MB model plus tokenizer files) from the Hugging Face repo. Nothing is downloaded in Step 1. Still for SA: where the files may live (proposed `/workspace/ai-eng-lab-models/wp8/`) and whether a mirror is acceptable. Option 2 availability stays UNKNOWN until Step 2 fetches and hash-checks the files; if they cannot be obtained or a hash fails, Option 2 is NOT RUN (3.1) and ER-7's second option is open. Please also accept the pinned revision and hashes in 3.1 (they come from the metadata read disclosed in the header and are first re-checked in Step 2), accept or object to that Step 1 network metadata read, and say whether a mirror is acceptable.
2. Accept or change the diagnostic rule constants (`E_max >= 5`, MIXED margin 1, tie order STATS > DIL > GAP) and the three frozen changes and their parameters (L = 20, constant 10; [A1] the constant is now 120, section 10), the arm definitions (A5g, `idf_s = 0` for absent tokens) and the all-zero rule (-> STATS). Changing them needs a new pre-registration commit before any ablation runs.
3. Accept or change the low-power rule and the equivalence margin of +/- 0.0526 (5.3), the latency and RSS budgets (3.4), and the best-arm tie rule (section 6).
4. **DEV-9 / ER-3:** Russell's sign-off on `WP7-DEV-2` is UNKNOWN; WP-8 reports against 75% and 12/16 without restating the bar. Whether Russell wants a new bar is out of scope here.
5. **Selection optimism:** the 14 lost questions and the 76 are not held out, and a coverage gold set (golds in #74, #2814 and #43 ch 6-10) is still missing (`wp7-record.md` follow-ups 5 and 13 context); recommended as its own packet.
6. **CI wiring:** WP-8's can-fail suite runs by script; adding it to `.github/workflows/ci.yml` would edit a file outside `wp8/` and is not done here. Mesh/SA to decide (offline stub tests would suit CI; the model-gated tests must stay out; WP-8 adds no model download to CI).
7. **Store custody:** the WP-8 copy of `pg500.store` depends on the untracked WP-7 worktree copy; if that worktree is removed before Step 2, the store must be rebuilt by live embedding (needs approval) and its byte identity checked against 7.2 hashes.
8. **Not tried, by design:** the two unselected hybrid changes, a different reranker, a larger pool, a chunk-size experiment (ER-7), and any WP-5/6 re-run on the 500-page store; they are follow-ups.

## 10. Amendment A1 (2026-12-17): Solutions Architecture Cycle 1 rulings

Committed as Commit 2 of WP-8 Step 2, before any ablation, model download or score (ClaudeBot Brief 2, sha256 `0954d1ee6f7c03712c0a2dda65a9dfc2b0092d6ad4a0cff5fa4dc53b1f1b8220`; SA Cycle 1 cleared Step 1 commit `3811126` with zero red blockers [REPORTED by Mesh]). Each change is also marked `[A1]` where it applies.

| # | Ruling | Where | Change |
|---|---|---|---|
| 1 | C2 deranged-gold limit | 7.3 C2 | `hits <= 2` -> `hits <= 7` (WP-7 B3 observed 4/76) |
| 2 | H-G RRF constant | 2.4, 9 item 2 | `60 -> 10` -> `60 -> 120` (dampens rank-gap sensitivity instead of amplifying it) |
| 3 | Tie-break type | 3.3, 7.3 C5 | `format(x, ".6g")` -> `float(format(x, ".6g"))`; C5 gains a negative-logit case (f) |
| 4 | 5.3 vs 5.4 precedence | 5.3, 7.3 C12 | 5.4 governs GAIN/HARM when both intervals exclude 0; "can't tell" only when an interval contains 0 or `d <= 5`; +/- 0.0526 gates only "no effect"/"equivalent"; "a small gain" removed |
| 5 | Section 9 locks | 3.1, 7.1, 7.2, 6 | see the list below |

Section 9 locks (ruling 5):
- **Model:** `/workspace/ai-eng-lab-models/wp8/ms-marco-MiniLM-L-6-v2/`, upstream rev `233902d25c440f23af6f7d6e94d2946bac0bee0a`, no mirror; verify `onnx/model.onnx` sha256 `5d3e70fd...`, then commit the pinned sha256 of `tokenizer.json`, `config.json`, `tokenizer_config.json` after the fetch and before any scoring (amendment A2). Resolves section 9 item 1.
- **Step 1 network read:** the disclosed read-only HF metadata lookup is accepted by SA.
- **Strict `wp8/` isolation:** no edit of `.github/workflows/ci.yml` (section 9 item 6 stays a follow-up) or of any file outside `wp8/`, `docs/engineering/wp8-preregistration.md`, `docs/engineering/wp8-record.md` and append-only `docs/engineering/deviations.md`.
- **Store copy:** `pg500.store` is copied read-only from `/workspace/swarm/wt/claude/lab01-wp7` into git-ignored `wp8/store-copy/` and checked against the 7.2 hashes; the WP-7 worktree is not touched.
- **DEV-9:** reporting against 75% (57/76) and 12/16 is read-only; DEV-9 is not edited. `WP7-DEV-2` (the deferral of the DEV-9 revisit to WP-8) was merged in PR #10 at `cd8e5774` on Russell's t1907u merge go [REPORTED by Mesh]; this updates the UNKNOWN in section 6 and section 9 item 4.

No other rule, parameter or threshold changes.

## 11. Amendment A2 (2026-12-17): reranker file pins (after the fetch, before any scoring)

Fetched 2026-12-17 11:45 AM CT from upstream Hugging Face `cross-encoder/ms-marco-MiniLM-L-6-v2` at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a` (no mirror; Russell's download approval t130u) into `/workspace/ai-eng-lab-models/wp8/ms-marco-MiniLM-L-6-v2/`. OBSERVED by `sha256sum`:

| File | Bytes | sha256 |
|---|---|---|
| `onnx/model.onnx` | 91,011,230 | `5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a` (equals the 3.1 pin) |
| `tokenizer.json` | 711,396 | `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66` |
| `config.json` | 794 | `380e02c93f431831be65d99a4e7e5f67c133985bf2e77d9d4eba46847190bacc` |
| `tokenizer_config.json` | 1,330 | `a5c2e5a7b1a29a0702cd28c08a399b5ecc110c263009d17f7e3b415f25905fd8` |

These pins are also in `wp8/output/reranker-pins.json` (with the onnxruntime version and CPU flags) and are checked before every model load. No benchmark question has been re-ranked at this commit.

*End of pre-registration.*
