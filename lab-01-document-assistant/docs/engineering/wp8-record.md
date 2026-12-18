# WP-8 Step 2 record: hybrid hardening (Option 1), top-k re-ranking (Option 2) and the combined arm on the 500-page store

Labels: OBSERVED = read from a named file or computed by a command run Dec 17 2026; INFERRED = reasoning or arithmetic from OBSERVED values; UNKNOWN = not established; REPORTED = relayed by Mesh, not checked here. Paths are relative to `lab-01-document-assistant/` (LAB); `W8` = `wp8/output/`; `W7` = `wp7/output/`. Every number below is read from a committed file in `W8` unless stated.

## Verdict block

```text
Baseline (WP-7 scaled, retriever c, pg500.store): 40/76, MRR@4 53/152 (0.3487); gold rank 1/2/3/4/miss 17/13/6/4/36
Diagnostic (follow-up 13): label STATS (E_stats 7, E_dil 3, E_gap 1 of 14) -> chosen change H-S (per-source BM25 statistics)
Option 1  1-alone (H-S, rerank off):      45/76  Delta_hit +0.0658 [-0.0132, +0.1447]  MRR@4 +0.1031 [+0.0537, +0.1579]  POSSIBLE GAIN, can't tell
Option 2  2-alone (c, rerank on, pool 20): 43/76  Delta_hit +0.0395 [-0.0395, +0.1184]  MRR@4 +0.0822 [+0.0154, +0.1546]  POSSIBLE GAIN, can't tell
Combined  1+2 (H-S pool, rerank on):      42/76  Delta_hit +0.0263 [-0.0526, +0.1053]  MRR@4 +0.0800 [+0.0121, +0.1535]  POSSIBLE GAIN, can't tell
DEV-9 (read-only): best arm 1-alone 45/76 -> "Partial recovery of the 14 lost hits; below the small store and below 75%"; Q01-Q16 10/16 (12/16 bar not met)
Gates G0-G4, G1b: PASS. Can-fail C1-C12: all AS_EXPECTED (re-run after scoring, and again after the round-1 strengthening of C3b and C4(a)). Determinism: identical (2 fresh processes, equal to committed).
Latency (added re-rank): 2-alone p50 502 ms, p95 772 ms, max 905 ms, peak RSS 374,697,984 B; 1+2 p50 551 ms, p95 820 ms, max 989 ms, peak RSS 392,327,168 B: inside every budget. Recorded query vectors, no live embedder, so the RSS is not like-for-like with WP-7's 375,017,472 B (section 10).
Internal review: round 1 (0 MAJOR, 10 MINOR, 8 NIT, all fixed) and round 2, the last allowed (0 MAJOR, 3 MINOR, 7 NIT, all fixed by ClaudeBot; not re-reviewed, section 20).
After-proof and U1: run last, after the final content commit; their result is recorded in `W8/unchanged-proof.txt` and the U1 row of `W8/wp8-canfail-record.json` (a later commit cannot state its own U1 result here).
Push and draft PR: Russell approved pushing `claude/lab01-wp8` and opening a draft PR against main (card t131s545, Dec 17 2026 11:18 AM CT) [REPORTED by the dispatching agent]; draft only, no ready-for-review, no merge.
```

Reading (INFERRED): no arm distinguishes itself from 0 on hits at n = 76 (every hit interval contains 0). All three arms move MRR@4 up with an interval that excludes 0, because many gold ranks improve inside the top 4, but that is a finding, not a reclassification (5.4). The MRR@4 intervals are descriptive, not a pre-registered test, and are uncorrected for multiple subsets and arms (5 subsets x 3 arms); do not quote them as "MRR gain, CI excludes 0". Option 1 is the best arm; combining it with the re-ranker is worse than Option 1 alone (interaction -6 hits).

## 1. Status and authority

- **Step:** WP-8 Step 2 (execution), branch `claude/lab01-wp8`, base `origin/main` `cd8e5774df8f610412289dbe0ed0fe833d90d160` (WP-7 merged, PR #10). Pre-registration `docs/engineering/wp8-preregistration.md` with amendments A1 (Commit 2) and A2 (reranker pins). When this record was written nothing was pushed and no PR was opened (brief push rule); later Russell approved the push and a draft PR (card t131s545), and WP-8 was squash-merged to `main` in PR #11 at `a4fe2c97`.
- **Authority:** ClaudeBot Brief 2 (`/workspace/briefs/claude-lab01-wp8/brief-2.md`, 35 lines, sha256 `0954d1ee6f7c03712c0a2dda65a9dfc2b0092d6ad4a0cff5fa4dc53b1f1b8220`, OBSERVED by `sha256sum` Dec 17 2026), under Russell t1910u, Dec 17 2026 10:50 AM CT ("Yes but plan a sonnet-5-5-medium swarm") [REPORTED by Mesh]; reranker download approved by Russell t130u, Dec 17 2026 11:08 AM CT [REPORTED by Mesh; quoted in pre-registration 3.1]; `WP7-DEV-2` merged in PR #10 at `cd8e5774` on Russell's t1907u merge go [REPORTED]. Swarm lock: `claude-sonnet-5-5` medium, at most 2 internal review rounds.
- **Branch commits on `claude/lab01-wp8` (OBSERVED `git log`):** `daef7fd` A1; `0ce5d74` `wp8/.gitignore` before any output; `bb2c2da` harness, variants, rerank wrapper, can-fail C1-C12, gates, protected-set before-proof; `9e97a85` ablation diagnostic and frozen selection (before any Option 1 score); `a2fe0dc` A2 reranker pins (before any scoring); `41bdbc1` Option 1, Option 2, combined arm, stats, determinism, latency/RSS and the first record draft; and `35ea3b4` round-1 fixes; the round-2 fix commit is `60c3bfd` on `claude/lab01-wp8`; the last branch commit is `8ca5faf` (protected-set after-proof and U1). At `41bdbc1` the branch adds 4,745 lines against `origin/main` (`check_pr_size.py`, OK; limit 7,500).
- **What was run:** `/workspace/wenv/bin/python -B` (Python 3.13.5, onnxruntime 1.31.1 CPU, tokenizers 0.23.3, numpy 2.5.4, intra_op = inter_op = 1). No network, no Gemini/GCP/provider call, no live embedder (recorded query vectors), no download in this lane. The 76 questions and 4,076 chunks are those of WP-7; no question was added, dropped or edited.

## 2. Gates (before any score) and run validity

OBSERVED `W8/gates.json` (committed in `bb2c2da`), all PASS:

| Gate | Result |
|---|---|
| G0 baseline parity | 40/76, MRR@4 53/152, Q 9 (37/96), H 16 (7/20), F 15 (59/180); gold ranks, top-4 and top-20 ids equal `scores.scaled.json` (sha `8e3a46e6...`) for all 76 |
| G0b (extra) engine arithmetic at c parameters | `hybrid_change = none` full ranking equals the unmodified `RrfRetriever` for all 76 (extra strictness; no rule changed) |
| G1 gold uniqueness | 76 golds each match exactly one pg500 chunk |
| G1b small-store ids | 151 `text_sha256` values each match exactly one pg500 chunk (151 distinct) |
| G2 recorded vectors | 76 present, dim 512 |
| G3 / G4 | 29 protected hashes / 3 test-file hashes: 0 bad |

Reranker gates (OBSERVED, lane B2, `W8/reranker-smoke.json`): `onnx/model.onnx` sha256 `5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a` and the three small-file pins of A2 are re-checked at every load (a mismatch raises STOP). Graph: inputs `input_ids`, `attention_mask`, `token_type_ids` (int64, `[batch_size, sequence_length]`), output `logits` float `[batch_size, 1]`, CPU provider only; runtime output shape `(1,1)` on every pass. Smoke check: 5 fixed synthetic pairs (spider legs, boiling point, "who wrote 1984"; none from the benchmark; token lengths 21-27), logits 9.8958, -11.3177, 7.2377, -9.9369, -0.6817; two passes bit-identical; relevant above irrelevant for both paired cases; 0 truncated. The run is valid on the gate evidence; U1 and the after-proof are run last and recorded in W8/wp8-canfail-record.json and W8/unchanged-proof.txt.

## 3. Can-fail suite (re-run after scoring; `W8/wp8-canfail-record.json`)

OBSERVED: `canfail_suite.py run` after all scores; all 14 rows (C1-C12 with C3a-c) AS_EXPECTED. The record file was first committed in `bb2c2da` and was byte-identical after the post-scoring re-run. It was re-run once more in the round-1 fix commit `35ea3b4` on `claude/lab01-wp8` after two can-fail rows were strengthened (C3b also compares the hit endpoints, C4(a) also compares `Engine.hybrid_rows("none")` with `c`); all 14 rows are still AS_EXPECTED and the record file changed only in those two detail strings (OBSERVED, `git diff`).

| Row | What is broken | Measured |
|---|---|---|
| C1 | shuffled ranking | shuffled hits 0 of 4,076; true baseline 40 |
| C2 | deranged golds (limit <= 7, A1) | 4 (shift 1) |
| C3a | known delta +5/76 | Delta 0.065789, b=0 c=5, p=0.0625, golden bootstrap endpoints |
| C3b | swap, idx 251/9750, no reseed | each caught; library equals the independent implementation |
| C3c | identical arms | Delta 0, b=c=0, p=1, NO DELTA |
| C4 | hybrid switch (a)-(c) | none equals c; H-S/H-D/H-G each differ on the fixture; frozen stats equal small-store BM25; ignored-parameter sabotage equals none |
| C5 | rerank switch (a)-(f), string and abs sorts | all caught; off is byte-identical |
| C6 | 1e-6 noise in one logit | sha256 of hex logits differs |
| C7 | edited ranking / swapped id | G0 fails (2 / 1 problems) |
| C8 | ablation arm sabotages | each detected |
| C9 | one flipped byte | `sha256sum -c` fails |
| C10 | 300 KB file, 7,501 lines, >1 MB blob | each fails, CLI exit 1 |
| C11 | decision logic incl. ties, MIXED, all-zero | no mismatch; swapped tie order changes 4 cases |
| C12 | classes and section 6 rows | no mismatch; off-by-one caught at 41, 54, 57 |

U1: run last after the final content commit; result in the U1 row of `W8/wp8-canfail-record.json`.

## 4. Diagnostic and selection (OBSERVED `W8/diagnostic.json`, `W8/selection.json`, committed in `9e97a85` before any Option 1 score)

L14 = the 14 lost questions of WP-7; `R` = L14 golds in the arm's top 4; `D` = of the 36 (question, displacing ch 1-5 chunk) pairs, those still ahead of the gold. A0 equals the baseline (parity arm). All-76 hits of the ablation arms are diagnostic facts, not hardening results (2.3).

| Arm | R of 14 | D of 36 | hits all 76 |
|---|---|---|---|
| A0 unmodified c | 0 | 36 | 40 |
| A1 dense only | 4 | 23 | 33 |
| A2 BM25 natural | 0 | 35 | 36 |
| A3i / A3l / A3b | 0 / 1 / 0 | 21 / 32 / 17 | 30 / 39 / 32 |
| A4 RRF, stats frozen, dilution kept | 7 | 19 | 46 |
| A5 stats shifted, dilution removed | 4 | 34 | 44 |
| A5g gaps kept, dilution removed | 3 | 36 | 43 |
| A6 dense on the 151 originals | 6 | 23 | 41 |
| A6 BM25 (natural) on the 151 originals | 3 | n/a | 43 (`hits_bm25_only_orig`) |

`E_stats = R(A4) = 7`, `E_dil = R(A5g) = 3`, `E_gap = |R(A5) \ R(A5g)| = 1` (H20). `E_max = 7 >= 5`, margin to the second count 4 > 1: label **STATS** (not MIXED); chosen change **H-S** (per-source BM25 statistics, k1 1.2, b 0.75, RRF constant 60, all else unchanged). The other two changes (H-D list-depth cutoff, H-G constant 120) were never run (follow-up). INFERRED secondary split: A3l (frozen average length alone) recovers 1, A3i (frozen idf alone) recovers 0 and A3b 0, so the stats effect shows only when the BM25 list is fused with the dense list (A4), not on BM25 alone. A6 against A1/A2 (secondary split of 2.1, OBSERVED): the dense order among the originals recovers 6 of the 14 when the 151 are ranked alone (A6) against 4 on the full store (A1, which also ranks the 3,925 new chunks); BM25 on the originals recovers 3 against 0 on the full store (A2). Per-question gold ranks of the 14 for A1, A2, A3b, A4, A5 and A5g are in `W8/diagnostic.json` (`L14_gold_full_ranks`). Limit (INFERRED): the counts overlap and the 14 questions are the questions later scored, so the label is a screening decision, not proof of cause.

## 5. Option 1 (1-alone): H-S, rerank off

OBSERVED `W8/rank.opt1.jsonl`, `W8/stats.json`. Scored once on the 76; no parameter was changed after the selection.

- **Headline:** 45/76 (0.592; Wilson [0.480, 0.696]); baseline 40/76 (Wilson [0.416, 0.635]). Delta_hit **+0.0658** (+5 hits), paired bootstrap 95% **[-0.0132, +0.1447]**; Newcombe [-0.0902, +0.2174]. Delta_MRR@4 **+0.1031** [+0.0537, +0.1579] (MRR@4 103/228 = 0.4518). McNemar: lost b = 2, gained c = 7, exact p = 0.1797; discordant d = 9. Low power: yes (interval contains 0; half-width 0.0790 > 0.05; d > 5). Class **POSSIBLE GAIN**: "gain of +5 hits, can't tell". Equivalence words not allowed.
- **Gained (7):** Q06, Q14, H06, H23, H29, F10, F27. **Lost (2):** Q04, H09. L14 recovered: 6 of 14 (Q06, Q14, H06, H23, H29, F10); one gain (F27) and both losses are outside L14.
- Gold-rank distribution 1/2/3/4/miss: **27/9/7/2/31** against baseline 17/13/6/4/36. Status counts: GAINED 7, LOST 2, UP 11, DISPLAY-UP 14, DISPLAY-DOWN 3, SAME 39. The display pool ceiling (gold in top 20) rises from 62 to 65.

## 6. Option 2 (2-alone): unmodified c, rerank on, pool 20

OBSERVED `W8/rank.opt2.jsonl`; logits in git-ignored `W8/raw/logits.opt2.hex` (sha256 `4a88ec426ff3508f6aabeda79fca8ea328fc6896413082d823b7b8372d76977a`), logits digest `77fd192cd84d0e05697d996c89d9d2a9635de2d769e3ce2f70fbbc94bd32bb02` in `W8/rerank-digests.json`.

- **Headline:** 43/76 (0.566; Wilson [0.454, 0.671]). Delta_hit **+0.0395** (+3), bootstrap **[-0.0395, +0.1184]**, Newcombe [-0.1162, +0.1925]. Delta_MRR@4 **+0.0822** [+0.0154, +0.1546] (MRR@4 131/304 = 0.4309). McNemar b = 3, c = 6, p = 0.5078; d = 9. Low power: yes (interval contains 0; half-width 0.0790). Class **POSSIBLE GAIN**: "gain of +3 hits, can't tell".
- **Gained (6):** Q10, Q14, H07, H23, F10, F14. **Lost (3):** H09, F18, F24. L14 recovered 5 of 14 (Q14, H07, H23, F10, F14); Q10 is outside L14.
- Gold-rank distribution **26/8/6/3/33**. Status counts: GAINED 6, LOST 3, UP 13, DOWN 8, DISPLAY-DOWN 12, DISPLAY-UP 2, SAME 32. Pool ceiling 62 (the pool is the baseline top 20); 43 of the 62 reachable golds end in the top 4 (INFERRED: the re-ranker puts 22 reachable golds that c had at rank 5-20 into the top 4 for only 6 of them, and moves 3 of the 40 baseline hits out).
- **Truncation (3.3):** 32 of 1,520 pairs (2.1%) exceeded 512 tokens and were cut at the tail; of the 62 questions with the gold in the pool, 3 had the gold chunk itself truncated (Q04, H19, F10; the gold's position in the pool was 4, 2, 5). Whether truncation changed those ranks is UNKNOWN (Q04 went UP to rank 3, H19 UP to rank 1 and F10 GAINED to rank 1 under 2-alone, so truncation did not stop them there; Q04 is LOST under 1-alone, display rank 5, where there is no re-ranking and no truncation). **1+2 (OBSERVED `W8/rerank-digests.json`):** 40 of 1,520 pairs truncated; 3 of the 65 golds in the pool were truncated (Q04 at pool position 3, H19 at 1, F10 at 1). 1-alone scores no pair, so 0 truncated.

## 7. Combined arm (1+2) and orthogonality (section 4)

OBSERVED `W8/orthogonality.json`: (a) the switches are separate parameters of `HybridRetriever(hybrid_change)` and `rerank(mode)` (as committed; round-1 review R1a MINOR-3 noted that scoring does not go through `HybridRetriever`, see the corrected check below), and a constant scorer makes rerank-on equal rerank-off for both `none` and H-S on all 76: PASS; (b) the scorer's signature is `score(query, text)`, `rerank(mode, ids, texts, query, scorer, ...)` has no first-stage score argument: PASS; (c) rerank off reproduces `rank.opt1.jsonl` exactly and hybrid `none` with the 2-alone logits replayed reproduces `rank.opt2.jsonl` exactly on all 76 (ids, display ranks, top 20): PASS. Supplementary: 1,123 (question, chunk) pairs scored in both arms have byte-identical logits (0 different), so a pair's logit depends only on (query, chunk text). **Corrected check (a), round 1 (OBSERVED; committed after round 2 as `W8/orthogonality.corrected.json`, `orthogonality.json` kept as first committed):** `run_options.orth_result()` now inspects the code path actually used for scoring, `run_arm(ctx, c, change, mode, scorer)` -> `first_stage(ctx, c, change, text)` -> `Engine.hybrid_rows(change, ...)`: `change` is a parameter of those and not of `rerank`, `mode` is a parameter of `rerank` and `run_arm` and not of `first_stage` or `Engine.hybrid_rows`; the constant scorer still makes on equal off for `none` and H-S (true, true); (b) and (c) pass again, and (c) is byte-identical to the committed `rank.opt1.jsonl` and `rank.opt2.jsonl` (ids, display ranks, top 20; nothing re-scored or rewritten). PASS for a, b, c. The same hybrid arithmetic is also compared with the unmodified retriever in C4(a) and G0b. The combined arm is therefore REPORTED. It is a measurement of the two chosen options together, not a third hardening option.

- **Headline:** 42/76 (0.553; Wilson [0.441, 0.659]). Delta_hit **+0.0263** (+2), bootstrap **[-0.0526, +0.1053]**, Newcombe [-0.1292, +0.1800]. Delta_MRR@4 **+0.0800** [+0.0121, +0.1535] (MRR@4 391/912 = 0.4287). McNemar b = 4, c = 6, p = 0.7539; d = 10. Low power: yes. Class **POSSIBLE GAIN**: "gain of +2 hits, can't tell".
- **Gained (6):** Q14, H07, H23, F10, F12, F14. **Lost (4):** H09, F18, F20, F24. L14 recovered 5 of 14. Gold-rank distribution **26/8/7/1/34**. Status counts: GAINED 6, LOST 4, UP 13, DOWN 7, DISPLAY-UP 8, DISPLAY-DOWN 11, SAME 27.
- **Interaction:** `Delta(1+2) - Delta(1) - Delta(2) = 2 - 5 - 3 = -6` hits (descriptive; no additivity claim). **Gained-set overlap** `|G1 ∩ G2| / min(|G1|, |G2|) = 3/6 = 0.50` (shared: Q14, H23, F10). **Pool ceiling of 1+2:** 65 (from the 1-alone display ranks); 1+2 reaches 42 of 65, 1-alone's top 4 reaches 45 of the same 65.
- INFERRED reading (not tested): after H-S the dense/BM25 fusion already puts many golds at ranks 1-3, and the re-ranker (trained on MS MARCO web queries, applied to 19th-century fiction) reorders those as often as it helps (F18 and F24 are top-4 hits under both the baseline and 1-alone and miss under both re-ranked arms; F20 is a hit under 2-alone, rank 4, and misses under 1+2 only). 1+2 has 4 losses against 1-alone's 2 and 6 gains against its 7.

## 8. Per-subset results (OBSERVED `W8/stats.json`; Delta_hit with paired bootstrap 95%; MRR delta in brackets after it)

| Subset (n) | base | 1-alone | 2-alone | 1+2 |
|---|---|---|---|---|
| Q01-Q16 (16) | 9 | 10: +0.0625 [-0.125, 0.25]; MRR +0.0885 [-0.005, 0.203] | 11: +0.1250 [0.0, 0.3125]; MRR +0.1094 [0.026, 0.214] | 10: +0.0625 [0.0, 0.1875]; MRR +0.0938 [0.016, 0.198] |
| H01-H30 (30) | 16 | 18: +0.0667 [-0.0667, 0.2]; MRR +0.1278 [0.05, 0.211] | 17: +0.0333 [-0.0667, 0.1333]; MRR +0.1306 [0.008, 0.261] | 17: +0.0333 [-0.0667, 0.1333]; MRR +0.1306 [0.008, 0.261] |
| F01-F30 (30) | 15 | 17: +0.0667 [0.0, 0.1667]; MRR +0.0861 [0.011, 0.178] | 15: 0.0 [-0.1333, 0.1333]; MRR +0.0194 [-0.086, 0.136] | 15: 0.0 [-0.1667, 0.1667]; MRR +0.0222 [-0.089, 0.142] |
| seen-46 | 25 | 28: +0.0652 [-0.0435, 0.1739]; MRR +0.1141 [0.051, 0.181] | 28: +0.0652 [-0.0217, 0.1522]; MRR +0.1232 [0.040, 0.212] | 27: +0.0435 [-0.0435, 0.1304]; MRR +0.1178 [0.034, 0.208] |
| **all 76** | 40 | **45**: +0.0658 [-0.0132, 0.1447]; MRR +0.1031 [0.054, 0.158] | **43**: +0.0395 [-0.0395, 0.1184]; MRR +0.0822 [0.015, 0.155] | **42**: +0.0263 [-0.0526, 0.1053]; MRR +0.0800 [0.012, 0.154] |

Subset McNemar (b/c, p): 1-alone Q 1/2 (1.0), H 1/3 (0.625), F 0/2 (0.5), seen-46 2/5 (0.4531); 2-alone Q 0/2 (0.5), H 1/2 (1.0), F 2/2 (1.0), seen-46 1/4 (0.375); 1+2 Q 0/1 (1.0), H 1/2 (1.0), F 3/3 (1.0), seen-46 1/3 (0.625). Every subset interval for Delta_hit contains 0 or touches it (a lower bound of exactly 0.0 counts as containing 0); every subset is low power and reads "can't tell" (the per-subset class and reasons are in `stats.json`). Q01-Q16 and F figures rest on n = 16 and n = 30 and carry little weight. Intervals treat questions as independent (INFERRED: true uncertainty is wider).

## 9. Per-query regression diffs (`W8/diff.opt1.jsonl`, `diff.opt2.jsonl`, `diff.opt12.jsonl`; one Markdown rendering `W8/diffs.md`, L14 rows marked `*`)

| Arm | GAINED | LOST | UP | DOWN | DISPLAY-UP | DISPLAY-DOWN | SAME | rank dist 1/2/3/4/miss |
|---|---|---|---|---|---|---|---|---|
| baseline | - | - | - | - | - | - | - | 17/13/6/4/36 |
| 1-alone | 7 | 2 | 11 | 0 | 14 | 3 | 39 | 27/9/7/2/31 |
| 2-alone | 6 | 3 | 13 | 8 | 2 | 12 | 32 | 26/8/6/3/33 |
| 1+2 | 6 | 4 | 13 | 7 | 8 | 11 | 27 | 26/8/7/1/34 |

- H09 is lost in all three arms (gold at 3 in the baseline, display rank 9 under 1-alone, 6 under both re-ranked arms); F18 and F24 are lost in both re-ranked arms. Q14, H23 and F10 are gained by all three arms; Q06, H06, H29 and F27 only by 1-alone; H07 and F14 by both re-ranked arms only.
- 1-alone has no DOWN rows (no hit got worse inside the top 4); the re-ranker arms have 7-8, i.e. it moves hits down as well as up. The re-ranker also pushes many misses deeper in the display list (DISPLAY-DOWN 11-12), where H-S pulls them up (DISPLAY-UP 14).
- Entering/leaving chunks for each GAINED/LOST row are in `diffs.md` (book:chapter tags). OBSERVED: most entering and leaving chunks are #43 chunks; a few H-S rows bring in pg74 or pg2814 chunks (Q04, Q06, H23). INFERRED: most recoveries swap one #43 chunk for another, so they are not a move between books.

## 10. Latency and peak RSS (OBSERVED `W8/latency-rss.json`; warm-up 1 pass + 5 timed passes x 76, single thread, one fresh process per arm, nothing else heavy running)

| Arm | added re-rank p50 / p95 / max (ms) | total query p50 / p95 / max (ms) | retrieve-only p50 (ms) | peak RSS (ru_maxrss) |
|---|---|---|---|---|
| 2-alone | 502.2 / 771.8 / 904.7 | 621.9 / 900.5 / 1,033.9 | 120.9 | 374,697,984 B |
| 1+2 | 550.8 / 820.4 / 988.6 | 682.3 / 951.0 / 1,139.9 | 124.1 | 392,327,168 B |

Budgets (3.4): added p50 <= 1,000 ms, p95 <= 2,000 ms, RSS <= 1,073,741,824 B: **all met** for both arms. The added time is 20 forward passes per question with tokenization (380 samples per arm). The logits digest of every timed pass equals the scoring run's digest (5 of 5, both arms). Caveats: (1) the WP-7 baseline p50 138.06 ms and RSS 375,017,472 B included the live jina query embedder; WP-8 uses recorded vectors, so total query time here excludes embedding (about 15 ms in WP-7, INFERRED from retrieve-only p50 123 vs total 138) and the RSS holds the reranker but no embedder: a live full-system peak RSS is UNKNOWN. (2) The 1+2 retrieve step is the unoptimised Python H-S arithmetic of `variants.py`, not a production path. Box state (load average 1.4-2.1 during the runs, MemAvailable ~12 GiB) is recorded in the file.

## 11. Determinism (3.4; OBSERVED `W8/determinism.json`)

Two fresh processes each re-scored 1-alone, 2-alone and 1+2 end to end (1,520 batch-1 pairs per reranked arm). The sha256 of the float32 hex logits and of the top-20 id lists is identical across the two processes **and equal to the committed values** in `W8/rerank-digests.json`:

| Arm | logits sha256 | top-20 lists sha256 |
|---|---|---|
| 1-alone | n/a (no rerank) | `dfbc8fbb7f4922ed6f900e998d5ac522b07b98f73e21571bf182ec8391be9a32` |
| 2-alone | `77fd192cd84d0e05697d996c89d9d2a9635de2d769e3ce2f70fbbc94bd32bb02` | `813ced67359cf45da7593fa0810abed638f3fef3ae9dafd2a9ae8608e84af984` |
| 1+2 | `fe7fbaaeaede362d707ffee1d44e95fa991ea0de53b4addede3144824a34a6f8` | `88258220902571e5a0e5e652c5e0150f9a298edc799ca90f145db1802df9589e` |

Limit (INFERRED, as in 3.4): equality holds on this machine and ORT build (CPU flags and version in `reranker-pins.json`); it cannot be verified on another CPU or in CI.

## 12. DEV-9 / ER-3 read-only verdict (section 6; DEV-9 NOT edited)

Facts: DEV-9 sets the WP-4 pass bar at 12 of 16 answerable questions (75%); `WP7-DEV-2` (deferral of the revisit to WP-8) was merged in PR #10 at `cd8e5774` on Russell's t1907u merge go [REPORTED], so the revisit is no longer built on an unsigned deferral, but WP-8 still sets no bar. 75% of 76 = 57 hits.

| Arm | all-76 hits | Wilson 95% | vs 57/76 | Q01-Q16 vs 12/16 |
|---|---|---|---|---|
| baseline | 40 | [0.416, 0.635] | below | 9/16 |
| 1-alone | 45 | [0.480, 0.696] | below | 10/16, not met |
| 2-alone | 43 | [0.454, 0.671] | below | 11/16, not met |
| 1+2 | 42 | [0.441, 0.659] | below | 10/16, not met |

Best arm (most hits; no tie): **1-alone, 45/76**. Frozen table row 41-53: **"Partial recovery of the 14 lost hits; below the small store and below 75%."** Q01-Q16 (best arm): "Q01-Q16: 10/16 (12/16 bar not met), point estimate; n = 16, can't tell beyond the point estimate."

Honest verdict (frozen wording): neither hardening brings retrieval on the 500-page store to the 75% ER-3 line; the best arm's point estimate (45/76 = 59.2%) stays below 75%, and its Wilson interval [0.480, 0.696] lies wholly below 75% (INFERRED: it lies wholly below 75% for x <= 49). The WP-7 and WP-8 measurements do not support restating the bar as met. Whether the bar should be restated (for example as a relative bar) is for Russell, not decided here. The small store itself was below 75% on the pooled 76 (54/76 = 71.1%); the best arm is +5 hits net over the baseline (6 of the 14 L14 questions recovered, 1 other question gained, 2 others lost), i.e. 45 against the small store's 54. The 76 are a regression set, not held out, and all intervals treat questions as independent.

## 13. Predictions P1-P6 (section 8.7) against outcome

| # | Prediction | Outcome |
|---|---|---|
| P1 | label STATS or DIL | label STATS: **held** |
| P2 | Option 1 42/76, band 38-48 | 45/76: in band, 3 above the point |
| P3 | Option 2 46/76, band 36-56 | 43/76: in band, 3 below the point |
| P4 | Option 1 gains <= 6, loses <= 3 | gains 7, loses 2: **failed** (gains one over) |
| P5 | best arm below 57/76 | 45/76: **held** |
| P6 | Option 2 added p50 about 600 ms | 502 ms: within budget (about 100 ms faster) |

A failed prediction is a finding, not a failure of WP-8 (INFERRED: P4 failed by one question and says little).

## 14. Breakage log summary (`W8/breakage-log.md`)

BRK-1 (proof wrote into a missing dir), BRK-2 (three WP-7 corpus files exist only in the WP-7 worktree), BRK-3 (`wp8/harness.py` shadowed `eval/harness.py`; loaded under another module name), BRK-4 (C12 NOT_AS_EXPECTED once because of an invented override in `classify`; fixed, no check weakened): all FIXED before any hybrid or reranker score existed. Lane B2: no new breakage; three notes (RSS not like-for-like with WP-7, a placeholder skip test (later replaced by a real smoke test in the round-1 fix, see breakage-log.md), `run_options.py` is an added file). Nothing is UNDIAGNOSED, so no hardening is withheld under 8.5. "nothing broke" is not claimed.

## 15. Selection-optimism caveat

The 76 questions are a fixed regression benchmark, not a held-out set, and the 14 lost questions that picked the mechanism label (STATS) are among the 76 that H-S is then scored on. 6 of H-S's 7 gains are L14 questions, i.e. the change was chosen to repair exactly those; an independent coverage set (golds in #74, #2814 and #43 chapters 6-10) is missing (WP-7 follow-up 5; pre-registration section 9 item 5). All 76 golds sit in #43 chapters 1-5, so WP-8 measures recovery from dilution, not coverage of the added books. H-S makes BM25 scores of different books less comparable and does not remove the shift from #43 chapters 6-10 (pre-registration 2.4, INFERRED). The Option 2 pool of 20 is also the same 76-question display window.

## 16. Follow-ups

1. **CI wiring:** the can-fail suite and `wp8/tests` run by script; adding them to `.github/workflows/ci.yml` is outside `wp8/` and was not done (SA ruling 5). Offline stub tests would suit CI; the model-gated check must stay out and WP-8 adds no model download to CI. Mesh/SA to decide.
2. **The two unselected hybrid changes** (H-D list-depth cutoff L = 20; H-G constant 120) were not run and are follow-ups, as are a different reranker (a literary or domain-tuned one), a larger pool, a chunk-size experiment (ER-7) and any WP-5/6 re-run on 500 pages.
3. **Coverage gold set** for #74, #2814 and #43 chapters 6-10 as its own packet (selection optimism, section 15).
4. **Truncation:** 2.1% of pairs exceed 512 tokens (largest chunk 1,042 jina tokens); a windowed or head+tail scoring variant would be a different system (amendment needed).
5. **MRR vs hits:** all arms' MRR@4 intervals exclude 0 while the hit intervals do not; a larger paired set or a rank-based test would resolve whether the within-top-4 gains are real.
6. **Live full-system RSS and latency** (live embedder + reranker + H-S in a production path) are UNKNOWN; this lane measured them with recorded vectors.
7. **DEV-9 / ER-3:** whether to restate the 75% bar is Russell's decision; DEV-9 was not edited.
8. **Store custody:** `wp8/store-copy/pg500.store` was copied from the untracked WP-7 worktree copy (hashes verified); the model files live outside the repo at `/workspace/ai-eng-lab-models/wp8/ms-marco-MiniLM-L-6-v2/`.

## 17. Tests

OBSERVED, Dec 17 2026, `PYTHONDONTWRITEBYTECODE=1 /workspace/swarm/gemini-venv/bin/python -B -m pytest -p no:cacheprovider`:
- `wp8/tests`: **29 passed, 1 skipped, 0 failed** (24 + 5 in `test_run_options.py`). The skip is the model-gated smoke test `ModelGated.test_onnx_scorer`: it prints "SKIPPED: model absent" when the model file is absent and "SKIPPED: runtime absent (numpy)" in the stdlib-only gemini venv (no numpy/onnxruntime). With `/workspace/wenv/bin/python -B -m unittest test_wp8.ModelGated` it runs for real and passes (loads the model, checks the three input names, output shape (1,1) and a 5-pair synthetic bitwise repeatability check; no benchmark text).
- Full lab run the way WP-7 did it (`checker/tests tests/harness tests/fresh chunker embedder store eval retriever candidates wp8/tests`, no model): **803 passed, 21 skipped, 0 failed** (1,824 subtests passed; WP-7's run was 774 passed, 20 skipped; the difference is the 29 passed + 1 skipped of `wp8/tests`). Skips: `zstandard` not importable (1), `LAB01_MODEL_DIR` not set (7), numpy absent in the gemini venv (12), wp8 model-gated smoke test (1, runtime absent). `generator/tests` is not in the WP-7 list and was not run.

## 18. After-proof, U1 and review status

| Item | Status |
|---|---|
| `unchanged-proof.txt` after-snapshot | Written last, in the final branch commit `8ca5faf` on `claude/lab01-wp8` (after the round-2 fix commit `60c3bfd`); see the after-section of `W8/unchanged-proof.txt` |
| U1 (inputs unchanged, prefix proof, porcelain) | Run last; result in the U1 row of `W8/wp8-canfail-record.json` |
| `check_pr_size.py` final | 4,782 added lines at `35ea3b4` (OBSERVED: `git diff --numstat cd8e5774 35ea3b4`, 0 deleted, 42 files); the round-2 fix commit `60c3bfd` on `claude/lab01-wp8` adds the round-2 fixes; PR #11 in total adds 5,104 lines against its base `cd8e5774` (OBSERVED: sum of the added-lines column of `git diff --numstat cd8e5774 a4fe2c97`, 0 deleted, 43 files; limit 7,500). `check_pr_size.py --repo . --base cd8e5774` on `main` agrees: 5,104. This figure includes the U1 outputs; the run-end report and the PR body repeat it |
| Internal review rounds (max 2, sonnet-5-5 medium) | Round 1 and round 2 done (section 20) |
| Push / draft PR | Approved by Russell (card t131s545) [REPORTED]; done after U1, draft only |

## 19. Scope Self-Check (every file touched in Step 2)

Inside the allowed set only (`wp8/`, `docs/engineering/wp8-preregistration.md`, `docs/engineering/wp8-record.md`, append-only `deviations.md`):

- **Docs:** `docs/engineering/wp8-preregistration.md` (A1 in `daef7fd`, A2 in `a2fe0dc`); `docs/engineering/wp8-record.md` (this file, new). `docs/engineering/deviations.md` is NOT touched (no genuine deviation from the pre-registration arose; no `WP8-DEV-1`).
- **Code (`wp8/`):** `.gitignore`, `harness.py`, `variants.py`, `rerank.py`, `canfail_suite.py`, `check_pr_size.py`, `run_options.py` (new, lane B2: scoring driver; not named in 7.1, inside `wp8/`), `tests/test_wp8.py`, `tests/test_run_options.py` (new, lane B2).
- **Committed evidence (`wp8/output/`):** `baseline.top20.jsonl`, `gates.json`, `unchanged-proof.txt` (before-proof and, last, the after-proof), `rank.A0.jsonl`..`rank.A6.jsonl` (10 files), `diagnostic.json`, `selection.json`, `reranker-pins.json`, `wp8-canfail-record.json`, `breakage-log.md` (B2 section appended); lane B2: `reranker-smoke.json`, `rank.opt1.jsonl`, `rank.opt2.jsonl`, `rank.opt12.jsonl`, `rerank-digests.json`, `orthogonality.json`, `orthogonality.corrected.json` (round-2 fix), `determinism.json`, `latency-rss.json`, `stats.json`, `diff.opt1.jsonl`, `diff.opt2.jsonl`, `diff.opt12.jsonl`, `diffs.md`.
- **Git-ignored, not committed:** `wp8/store-copy/pg500.store/` (copy; hashes verified), `wp8/output/raw/` (`cosines.json`, `logits.opt2.hex`, `logits.opt12.hex`), `wp8/output/scratch/`; outside the repo: `/workspace/ai-eng-lab-models/wp8/ms-marco-MiniLM-L-6-v2/` (downloaded in `a2fe0dc`'s step, hash-verified).
- **Not touched:** `.github/`, `candidates/`, `retriever/`, `store/`, `tests/`, `wp7/`, the WP-7 worktree (read-only) and every protected-set file (the U1 row confirms).

Out-of-scope items became follow-ups (section 16).

## 20. Review rounds

Round 1 (head `41bdbc1`; REVIEW-1a code: 0 MAJOR, 4 MINOR, 5 NIT; REVIEW-1b record: 0 MAJOR, 6 MINOR, 3 NIT). All findings were fixed or dispositioned in the round-1 fix commit `35ea3b4` on `claude/lab01-wp8`. No frozen rule, score, ranking, statistic or committed rank/diff/stats/digest file changed (checked with `sha256sum -c` before and after; no arm was re-scored).

| Finding | Disposition |
|---|---|
| R1a MINOR-1 model-gated test unconditionally skipped | Fixed: real smoke test (graph inputs, shape [1,1], 5-pair synthetic repeatability); skips with "SKIPPED: model absent" when the model is absent (section 17) |
| R1a MINOR-2 `P1 holds` hard-coded | Fixed in `run_options.py` (`holds` computed from the observed label); `stats.json` was not regenerated; the observed label STATS satisfies it |
| R1a MINOR-3 orthogonality (a) inspected `HybridRetriever` | Fixed in code; corrected result in section 7; `orthogonality.json` unchanged; round 2 added the committed artifact `orthogonality.corrected.json` |
| R1a MINOR-4 C4(a) tautological | Fixed: C4(a) also compares `Engine.hybrid_rows("none")` with `c`; suite re-run, all AS_EXPECTED |
| R1a N1 C3b MRR endpoints only | Fixed: hit endpoints compared too |
| R1a N2 sabotage hooks in production code | No code change; noted here: C4(c) and C8 test the hooks, backed by direct production checks (A5/A5g subset, A3b equals small-store BM25) |
| R1a N3 section 6 wording partly hand-written | No change; not applicable to this run (45/76) |
| R1a N4 dead code | Removed `harness.latency_budget`, `harness.cmd_stats` and its `stats` subcommand (no test or evidence used them); importlib workaround kept |
| R1a N5 `cmd_score` could overwrite an arm | Fixed: refuses unless `--rescore` (verified by running `score opt1`, which refused) |
| R1b MINOR-1 can-fail row count | Fixed (14 rows, section 3) |
| R1b MINOR-2 wrong commit for can-fail record | Fixed (`bb2c2da`) |
| R1b MINOR-3 stale status | Fixed (section 1); U1, the after-proof, the final size and round 2 were left for the close (round 2 and its fixes are below) |
| R1b MINOR-4 1+2 truncation | Added (section 6) |
| R1b MINOR-5 RSS caveat and 1+2 latency in verdict block | Added |
| R1b MINOR-6 A6 BM25, A6 vs A1/A2, pointer | Added (section 4) |
| R1b NIT-1 F20 | Fixed (section 7) |
| R1b NIT-2 MRR interval caveat | Added (reading paragraph) |
| R1b NIT-3 F10 / Q04 wording | Added (section 6) |

Round 2 (head `35ea3b4`, the last allowed round; REVIEW-2a code: 0 MAJOR, 0 MINOR, 4 NIT; REVIEW-2b record: 0 MAJOR, 3 MINOR, 3 NIT). Both reviewers confirmed every round-1 fix. All round-2 findings were fixed by ClaudeBot by hand in the round-2 fix commit `60c3bfd` on `claude/lab01-wp8`; under the two-round cap these fixes were not re-reviewed. No arm was re-scored and no rank, diff, stats or digest file changed.

| Finding | Disposition |
|---|---|
| R2b MINOR-1 breakage log and record still call the model-gated test an unconditional skip | Fixed: a dated note appended to `breakage-log.md` (earlier bytes unchanged); section 14 says the placeholder was later replaced |
| R2b MINOR-2 corrected orthogonality (a) had no committed artifact | Fixed: `W8/orthogonality.corrected.json` written from `run_options.orth_result()` (a, b, c PASS); `orthogonality.json` kept as first committed |
| R2b MINOR-3 verdict block omitted the round-1 strengthening of C3b and C4(a) | Fixed in the verdict block |
| R2a NIT stale `stats` subcommand in the `harness.py` usage text | Fixed |
| R2a NIT `orthogonality.json` holds the old (a) result | See R2b MINOR-2 |
| R2a NIT orthogonality (a) signature check passes on parameter names; the constant-scorer test is the real evidence | Noted here; no change |
| R2a/R2b NIT P1 line reads `selection.json` twice | Fixed |
| R2b NIT section 1 "this commit" and 4,745 lines stale | Fixed (section 1, section 18) |
| R2b NIT "M1-M4" labels could be read as MAJOR | Fixed: relabelled MINOR-1..4 |
