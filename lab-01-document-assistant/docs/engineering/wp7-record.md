# WP-7 Step 2 record: 500-page scaled ingest, PO-5 re-run, A-4 checks, CF-4 scan, can-fail suite

## Verdict block

```text
A-4:   A4: PASS (T1-T5 PASS, no WATCH; rebuild_identical = true)                      [a4-input.json, thresholds.json]
PO-5:  small 54/76 (MRR@4 0.4934) -> scaled 40/76 (MRR@4 0.3487); class DEGRADED; 14 lost, 0 gained
       paired bootstrap Delta_hit -0.184 [-0.276, -0.105]; every break named; no UNDIAGNOSED entry
       PO-5 SUPPORTED (DEGRADED, named causes); run valid (G0-G4 PASS, can-fail control + B1-B5 + U1 AS_EXPECTED); CF-4 second blind read DONE (outcome agrees 5 of 5; sub-labels agree 0 of 5)
CF-4:  Q17-Q20 STILL UNANSWERABLE on both reads: 0/5 SAME-ENTITY-ANSWER on the first read and 0/5 on the Examiner's blind second read (outcome agrees 5 of 5)
       the sub-labels agree on 0 of 5 (NOISE and DIFFERENT-ENTITY swapped in both directions); WP7-DEV-5, pending Russell's sign-off at merge
Can-fail: control + B1-B5 + U1 AS_EXPECTED (B4 only after one harness fix; whole suite re-run afterwards; U1 run last); `can_fail_pass` true
Predictions: P1-P9 HELD, P10 DID NOT HOLD, P11 HELD under binary answerability (0/5 SAME-ENTITY-ANSWER on both reads; sub-labels agree 0 of 5, WP7-DEV-5)
```

This is the record's reading of `wp7-preregistration.md` 2.7 and 2.8. The DEGRADED run is a valid PO-5 outcome ("the system still measures, and degradation is X with cause Y"). It is **not** a pass against ER-3's 75%: WP-7 sets no such bar (`WP7-DEV-2`). The 76 questions are a regression benchmark, not a held-out test (CF-3, 2.5).

## Status, authority, run metadata

- **Status:** WP-7 Step 2 record. Written at `93b33fe` on `claude/lab01-wp7` (HEAD when written), then updated by the docs-only CF-4 follow-up commit on top of `06b2dd3` (this record and `deviations.md` only; the new commit's sha is not stated here). This file is new and was the only file added by lane W. `deviations.md` got no new entry from lane W at `93b33fe`; entries were appended later in Step 2: `WP7-DEV-2` (already in `7ce687c`, before the run), `WP7-DEV-3` and `WP7-DEV-4` (Step 2 review commits), and `WP7-DEV-5` (this follow-up). See "Deviations and implementation notes".
- **Authority:** ClaudeBot Brief 2 (`/workspace/briefs/claude-lab01-wp7/brief-2.md`, sha256 `83157adfa83cd91c8c4d4a5e6eab0845f8781a1ff07af30eb589e057c9c65e00`, re-hashed by lane W). Russell t1901u: Sonnet 5.5 swarm (`claude-sonnet-5-5`, medium effort, parallel lanes) with a cap of 2 internal review rounds [REPORTED]. This record was written by lane W of that swarm (`claude-sonnet-5-5`).
- **Solutions Architecture rulings applied before any ingest (Brief 2):** (1) DRE #1: B5 20th log wording, Amendment A1 in `wp7-preregistration.md` (commit `7ce687c`, the `<baseline>`). (2) DRE #2: `WP7-DEV-2`, no new ER-3 bar, DEV-9 revisit deferred to WP-8 pending Russell's sign-off. (3) `wp7/.gitignore` ignoring `output/pg500.store/`, `corpus/raw/` and `canfail/`. (4) Tom Sawyer list-fragment tagging in the breakage log and here. (5) CF-4 blind packet for a second reader.
- **Later instruction (PR cap):** at most 7,500 added lines per PR, relayed by Mesh's orchestrator, Dec 17 2026 8:35 AM CT [REPORTED]. Recorded as `WP7-DEV-3`: the three cleaned books and nine bulky JSON outputs are on disk, git-ignored and hash-pinned in `wp7/output/untracked-artifacts.sha256`.
- **Compact evidence copies (review F4, `WP7-DEV-4`):** one-line copies of `gates.json`, `check.json`, `absence-scan.json`, `breakage-diagnostic.json` and `cf4-stepd.scaled.json` are committed under `O/compact/`, so the G0-G4, CF-4 and breakage numbers can be read from the PR. `scores.*.json` stay hash-pinned only, so `score_stats.py` cannot be re-run from the PR alone. `breakage-log.json` was edited for F2 (BRK-1 wording); `untracked-artifacts.sha256` was re-pinned to its new sha256 (32a2c385...; earlier bc74b59d...).
- **Labels:** OBSERVED = read from a named output file or a command logged in a lane log. INFERRED = arithmetic or reasoning from OBSERVED values. UNKNOWN = not established. REPORTED = relayed to the swarm and not checkable here. Paths are relative to `lab-01-document-assistant/`. `O` = `wp7/output/`. **A dagger (†) marks a file that is on disk, git-ignored and hash-pinned in `O/untracked-artifacts.sha256`** (not in the PR). Lane logs are in the notes dir `/workspace/swarm/wt/claude/lab01-wp7-step2-notes/` (outside the repo, not committed).
- **Machine and software (OBSERVED):** the Mesh computer of the pre-registration (4.1: 8 CPUs, 16,002 MiB RAM, 0 swap, Linux; lane logs do not re-record those figures). Query MemAvailable before the scaled run was 11,752,084 KiB, load average 1.76 (`O/query-scaled.json`). Python 3.13.5 (`/workspace/wenv/bin/python`), numpy 2.5.4, onnxruntime 1.31.1, tokenizers 0.23.3, CPUExecutionProvider, intra-op 1, inter-op 1, batch 1 (`O/ingest-run.json`, `O/query-scaled.json`). Model dir `/workspace/ai-eng-lab-models/jina-v2-small-en` (local ONNX; no Gemini, no GCP, no live provider, no key).
- **What was run, in order (lane R log, steps [1]-[24]):** `guard` pre -> corpus verify (`corpus --require-raw`) -> `gates --g4 --g3` -> `guard` -> `gates --g2 --g0` -> scored ingest -> byte-identity rebuild -> `guard --post` -> `check` -> small-store `score` (latency pass) -> scaled `score` -> CF-4 Step A, D, C -> `score_stats.py` -> `breakage-diagnostic.py` -> `merge-a4` -> `check-thresholds` -> `canfail` (control, B1-B5) -> B4 re-run after the fix -> breakage log -> (review round 1) whole-suite re-run (control, B1-B5) with the final `canfail_suite.py`. Then the after-proof, `pytest` and U1 last (all done); push and draft PR after the final commit.

## Corpus verification and gates G0-G4

**Corpus (OBSERVED; `O/gates.json`†, lane H and R logs).** Raw files fetched from `gutenberg.org/cache/epub/<id>/pg<id>.txt` (first URL answered for all three). Every raw and cleaned sha256, byte count and word count equals pre-registration 1.6. Manifest tsv sha256 `b87fc57c...2129` and section table `64cacaa1...fde6` equal the pins. `pg43.txt` equals `tests/corpus/pg43-cleaned-full.txt`. `scale_harness.py corpus --require-raw` printed `CORPUS OK`. No STOP.

| Book | Cleaned sha256 | Sections | Chunks | Max words/chunk | Words in chunks | Skipped paragraphs |
|---|---|---|---|---|---|---|
| #43 `pg43.txt` | `f4f2ec3d...a852a` | 10 | 339 | 844 (`pg43:01:008`) | 25,531 (99.61%) | 13 |
| #74 `pg74.txt` | `2916861e...caa8` | 40 | 2,062 | 525 (`pg74:09:011`) | 70,721 (99.9%) | 0 |
| #2814 `pg2814.txt` | `f1d4b190...0749` | 16 | 1,675 | 399 (`pg2814:02:029`) | 67,524 (99.95%) | 1 |
| total | | 66 | **4,076** | | | 14 |

| Gate | Result | Observed values (file) |
|---|---|---|
| G0 baseline parity | PASS | small store replayed with recorded vectors: 54/76 hits, MRR@4 75/152, 76 questions, 1,520 top-20 ids equal to the committed arrays, `compare_set_results` empty, B3 small-store value 4 (`O/gates.json`†) |
| G1 gold uniqueness | PASS | all 76 gold `text_sha256` match exactly one chunk of the 4,076; 76 distinct hashes (`O/check.json`†) |
| G2 query-vector parity | PASS | 80/80 live re-embedded vectors (76 + Q17-Q20), minimum cosine 1.0 (rounded display), threads 1/1, batch 1 (`O/gates.json`†) |
| G3 CF-1 heading check | PASS | section counts 10/40/16 and chunk counts 339/2,062/1,675 equal 1.3; 0 dropped; ingest `max_tokens=1042`, no token-limit stop (`O/gates.json`†, `O/ingest-run.json`) |
| G4 inputs unchanged | PASS | three test-file hashes, small store `records.jsonl` / `manifest.json`, corpus hashes equal their pins (`O/gates.json`†) |

OBSERVED: the live-vs-recorded top-4 comparison in both timed latency passes had 0 mismatches (`O/query-small.json`, `O/query-scaled.json`: `live_vs_recorded_top4_mismatches`), so no G2-drift breakage.

## A-4 scale-limit checks

Command chain: `scale_harness.py ingest` (one child `store/ingest.py`), `check`, `score`, `merge-a4`, then `check-thresholds O/a4-input.json --out O/thresholds.json` (exit 0). Ingest: exit 0, `SUMMARY: files=3 chunks=4076 stored=4076 max_tokens=1042 dropped=0 errors=0`, `failed_inputs` empty (`O/ingest-run.json`). Rebuild into scratch `canfail/rebuild.store`: exit 0, wall 70.09 s, `rebuild_identical = true` (lane R log [8]; `a4-input.json` `ingest.rebuild_identical`).

| # | Quantity (field) | Value | FAIL limit | WATCH limit | State |
|---|---|---|---|---|---|
| T1 | ingest wall (`ingest.wall_seconds`) | 68.85 s | > 1,800 s | > 485.88 s | PASS |
| T2 | peak RSS ingest child (`ingest.peak_rss_bytes`, wait4) | 642,609,152 B (612.8 MiB) | > 8,589,934,592 B | > 2,147,483,648 B | PASS |
| T2 | peak RSS query (`query.peak_rss_bytes`) | 375,017,472 B | same | same | PASS |
| T3 | on-disk total (`store.total_bytes`) | 32,726,033 B | > 268,435,456 B | > 67,108,864 B | PASS |
| T3 | bytes per record | 8,028.96 B | > 16,392 B | none | PASS |
| T4 | query p95 (380 samples, live embedder) | 201.68 ms | > 2,000 ms | > 500 ms | PASS |
| T4 | p50 ratio scaled / small | 138.06 / 15.34 ms = 8.997 | > 53.99 (2 x S x small p50) | none | PASS |
| T4 | store load (`query.load_seconds`) | 0.925 s | > 300 s | > 60 s | PASS |
| T5 | 10 items: read_store true; lines 4,076 = record_count; record rules 0; store_scan 0; exit_code 0; failed_inputs 0; empty_books 0; dry_run_count 4,076; sample_cosine 0 below; small_cosine 0 below | all as listed | see 4.2 | none | PASS |

`thresholds.json`: `T1 PASS`, `T2 PASS`, `T3 PASS`, `T4 PASS`, `T5 PASS`, `CLASS: DEGRADED`, **`A4: PASS`**.

Other measured figures (OBSERVED): `records.jsonl` 32,725,325 B, `manifest.json` 708 B. Small store (same script, read-only): p50 15.34 ms, p95 20.43 ms, load 0.038 s, query RSS 277,159,936 B (`O/query-small.json`). Scaled: p50 138.06 ms, embed p50 8.55 ms, retrieve-only p50 123.03 ms (small: 4.41 ms), p95 201.68 ms, max 241.31 ms. Ingest child CPU 69.15 s user (`O/ingest-run.json`); lane R polled the child's RSS every 15 s (max seen about 484 MB) with no kill.

**What A-4 means (4.3, INFERRED from the table).**
- A-4 ("a file-backed store is enough for 500 pages at lab scale") is **not contradicted** at this size: the 4,076-chunk store (163,990 words, about 410-547 pages at the brief's 300-400 words per page) was written, read back, scanned and queried well inside every limit, with no WATCH. Because all five thresholds pass, the store choice does **not** reopen and no managed vector DB is considered.
- Scope limit: this tests one corpus of three books at 27x the small store. It says nothing about a larger corpus, concurrent users or the 328 vs 547 page basis question (UNKNOWN which basis Russell meant).
- Growth shape (INFERRED, arithmetic only): retrieve-only time grew 4.41 -> 123.03 ms (27.9x for S = 26.99), which fits the exact linear scan of `_raw_cosines`. If that stays linear, the T4 p95 FAIL limit of 2,000 ms would be reached at roughly 10x the present store (about 40,000 chunks). That extrapolation is an estimate, not a measurement.
- The pre-registered estimates were pessimistic on time (162 s expected, 68.85 s observed; the 162 s figure included model load) and close on size (8,196 B/record expected, 8,029 observed). T4's p50 came in just under the estimated band of 0.15-0.5 s (0.138 s, faster than estimated).
- A score drop is not an A-4 failure (2.7). The T5 fidelity items passed, so the drop below is not a store-fidelity failure.

## PO-5: scores, intervals, class, predictions

Method (as frozen in 2.1-2.8; `O/score-comparison.md`, `O/score-comparison.json`†): retriever c (RRF 60 of dense jina-v2-small-en and BM25) at k = 4, display_k = 20, recorded query vectors, gold matched by `text_sha256`, denominator 76 (Q17-Q20 never scored). Wilson z = 1.959964, no continuity correction. Paired percentile bootstrap, B = 10,000, `random.Random(70001)` re-seeded per subset, interval = sorted indices 250 and 9,749. Exact McNemar (b = lost, c = gained). Newcombe-Wilson (unpaired) as the conservative secondary. Delta = large minus small. All intervals treat questions as independent (INFERRED: true uncertainty is somewhat wider).

**Side-by-side table (OBSERVED; 2.4 table filled):**

| Subset | n | Small hits (rate) [Wilson] | Large hits (rate) [Wilson] | Delta_hit [paired bootstrap 95%] | b / c / McNemar p | Small MRR@4 | Large MRR@4 | Delta_MRR [95%] |
|---|---|---|---|---|---|---|---|---|
| Q01-Q16 | 16 | 12 (0.750) [0.505, 0.898] | 9 (0.562) [0.332, 0.769] | -0.1875 [-0.3750, +0.0000] | 3 / 0 / 0.2500 | 0.5104 | 0.3854 | -0.1250 [-0.2448, -0.0260] |
| H01-H30 | 30 | 23 (0.767) [0.591, 0.882] | 16 (0.533) [0.361, 0.698] | -0.2333 [-0.4000, -0.1000] | 7 / 0 / 0.0156 | 0.5444 | 0.3500 | -0.1944 [-0.2778, -0.1167] |
| F01-F30 | 30 | 19 (0.633) [0.455, 0.781] | 15 (0.500) [0.332, 0.668] | -0.1333 [-0.2667, -0.0333] | 4 / 0 / 0.1250 | 0.4333 | 0.3278 | -0.1056 [-0.1972, -0.0333] |
| seen-46 | 46 | 35 (0.761) [0.621, 0.861] | 25 (0.543) [0.402, 0.678] | -0.2174 [-0.3478, -0.1087] | 10 / 0 / 0.0020 | 0.5326 | 0.3623 | -0.1703 [-0.2373, -0.1051] |
| **all 76** | 76 | 54 (0.711) [0.600, 0.800] | **40 (0.526) [0.416, 0.635]** | **-0.1842 [-0.2763, -0.1053]** | **14 / 0 / 0.0001** | 0.4934 | **0.3487** | **-0.1447 [-0.1996, -0.0943]** |

**Secondary interval and "can't tell" (Newcombe-Wilson on hit rates; `O/score-comparison.md`):**

| Subset | Delta | Newcombe-Wilson 95% | 0 inside primary? | 0 inside secondary? | Reading |
|---|---|---|---|---|---|
| Q01-Q16 | -0.1875 | [-0.4617, +0.1329] | yes (upper bound exactly 0) | yes | interval includes 0 |
| H01-H30 | -0.2333 | [-0.4404, +0.0074] | no | yes | **can't tell** |
| F01-F30 | -0.1333 | [-0.3575, +0.1119] | no | yes | **can't tell** |
| seen-46 | -0.2174 | [-0.3908, -0.0228] | no | no | interval excludes 0 |
| all 76 | -0.1842 | [-0.3269, -0.0298] | no | no | interval excludes 0 |

- Reading (INFERRED): on all 76 and on seen-46, both intervals exclude zero, so a loss in hits is supported. For H and F alone the two methods disagree on zero, so the record says **"can't tell"** for those two subsets, and Q01-Q16 (n = 16) cannot separate a drop from no change. Gained questions (c) = 0 in every subset, so the McNemar p-values rest on b alone and are descriptive.
- **Gold-rank distribution, all 76 (rank 1 / 2 / 3 / 4 / miss):** small 27 / 12 / 9 / 6 / 22; scaled 17 / 13 / 6 / 4 / 36. Of the 36 scaled misses, 22 have the gold at rank 5-20 and 14 are outside the top 20 (`O/score-comparison.md`). 12 further questions stayed hits with a worse rank (for example Q04 1 -> 4, F05 2 -> 4, F16 1 -> 3); H09 moved up (4 -> 3); 13 rank changes in all.
- **Score class (2.7), shown:** x = 40, M = 0.3487. Row 1: x >= 57? no. Row 2: x <= 37 or M < 0.30? no (40 > 37 and 0.3487 >= 0.30), so not COLLAPSE. Row 3: x <= 48 or M < 0.44? yes (both). **Class = DEGRADED.** The run sits 3 hits above the COLLAPSE line of 37. `check-thresholds` prints the same line (`thresholds.json`).

**Predictions (2.6; `O/score-comparison.md`):**

| # | Prediction | Observed | Result |
|---|---|---|---|
| P1 | all-76 hits 46 (band 40-52) | 40 (at the lower edge) | HELD |
| P2 | Q01-Q16 hits 10 (8-12) | 9 | HELD |
| P3 | H01-H30 hits 20 (16-23) | 16 (at the lower edge) | HELD |
| P4 | F01-F30 hits 16 (12-19) | 15 | HELD |
| P5 | all-76 MRR@4 0.41 (0.34-0.47) | 0.3487 (near the lower edge) | HELD |
| P6 | hits <= 54 and gains <= 3 | 40 hits, 0 gained | HELD |
| P7 | >= 60% of lost were small-store rank 3 or 4 | 9 of 14 (64%) | HELD |
| P8 | >= 23 of 27 rank-1 hits stay in top 4 | 26 of 27 (F10 left) | HELD |
| P9 | bootstrap upper bound of Delta_hit < 0 | -0.184 [-0.276, -0.105] | HELD |
| P10 | >= half of pooled displacing chunks not from #43 ch 1-5 | 20 of 56 (needs >= 28): 36 are ch 1-5, 20 are ch 6-10, 0 from other books | **DID NOT HOLD** |
| P11 | Q17-Q20 still UNANSWERABLE after the manual read | first read: yes; Examiner's blind second read: yes (0/5 SAME-ENTITY-ANSWER on both; the two reads agree on the outcome 5 of 5; sub-labels agree 0 of 5) [labels file; note (a) relayed REPORTED] | **HELD** under binary answerability (`WP7-DEV-5`, pending Russell's sign-off) |

INFERRED: P1 and P3 held exactly at their bounds and P5 (0.3487 against a 0.34 bound) near the lower edge of its band, so the pre-registered point values (46, 20, 0.41) were too optimistic and the bands were right to be wide; the 27x dilution (planned for 16-21x, see 2.6) sits in the lower half, as 2.6 said it would. P10 failed because **no lost question has any chunk from Tom Sawyer or Dubliners in its top 4**: the damage came from #43's own chapters 1-10 (see the breakage log), not from the other two books (OBSERVED: all 56 displacing chunks from #43, 36 ch 1-5, 20 ch 6-10, 0 other books, 0 Tom Sawyer fragments). The BM25/RRF causal mechanism behind the 36 ch 1-5 displacements is INFERRED / OPEN (see the breakage log; WP-8 follow-up 13).

**Dilution, not coverage (restated, INFERRED).** All 76 golds are in #43 chapters 1-5, the same text as the small store. The re-run measures retrieval against 27x more candidates (including #43 chapters 6-10 as in-book hard distractors). It does **not** measure whether the system finds content in the added books or in chapters 6-10: no question has a gold there. A DEGRADED score on this benchmark therefore cannot be read as "the system cannot retrieve from 500 pages"; it says "c loses 14 of 54 known hits when the store grows".

**CF-3 (2.5).** Met for sample size (16 -> 76 questions). Not met for scale coverage (no gold outside #43 ch 1-5) and not met for held-out status (the 76 are a fixed regression benchmark; WP-7 changed no question). Pooled Wilson width 0.20 on the small store, 0.22 on the scaled store.

**PO-5 verdict per 2.8, stated honestly.**
- Run valid requires gates G0-G4 pass (done), the can-fail suite `AS_EXPECTED` on every row (done: control, B1-B5 and U1, U1 run last) and no SUSPICIOUS GAIN with an unnamed cause (none: 0 gained). **The run is valid (OBSERVED, `wp7-canfail-record.json` `can_fail_pass` true).**
- Class DEGRADED, every one of the 14 lost questions has a named cause (BRK-1 to BRK-3), no entry is `UNDIAGNOSED`, so on the current evidence PO-5 is **SUPPORTED** in the sense "still measures; degradation is -14 hits with named causes".
- CF-4 second read: done (see CF-4 below). Neither read found a SAME-ENTITY-ANSWER, so no question is flagged `CF-4: ANSWERABLE-IN-500` and the 76-question denominator is unchanged. What is still open: Russell's sign-off at merge on the reading in `WP7-DEV-5` (a NOISE vs DIFFERENT-ENTITY sub-label split; the sub-labels agree on 0 of 5).
- The causes were produced by one author's diagnostic script (`O/breakage-diagnostic.py`) and no second person has read them (UNKNOWN whether any reviewer will). The split between IDF and average-length effects in BRK-2 was **not isolated** (UNKNOWN).
- PO-5 is not a retrieval-quality pass. The scaled hit rate 0.526 [0.416, 0.635] is below the small store's already sub-75% rate; no ER-3 verdict is made.

## Breakage log

`nothing broke` is **not** claimed: the class is DEGRADED, B4 was `NOT_AS_EXPECTED` on its first run, and two harness integration fixes were made (`O/breakage-log.md`, `O/breakage-log.json`†; entries below follow section 6 and are condensed here, with every number from `O/breakage-log.md` and `O/score-comparison.md`).

```text
BRK-1  stage: retrieve   threshold: DEGRADED (2.7)   class: EXPLAINED-NOT-A-DEFECT   fix: none   verification: none   files touched: none
  symptom:    scaled run 40/76, MRR@4 53/152 = 0.3487 (small 54/76, 75/152); 14 lost, 0 gained
  root cause: (OBSERVED displacement; mechanism INFERRED / OPEN, not isolated by ablation) NEW-CHUNK DISPLACEMENT (Q14, H06, H07): among the 151 original chunks the gold is still in the top 4 (rank 4, 4, 3;
              breakage-diagnostic.json `rank_among_original_151_chunks`), so the dominant mechanism is 1, 1 and 3 new #43 ch 6-10 chunks entering the top 4. For Q14 and H06 a BM25 statistics shift also moved the gold down 1 and 2 places among the originals (small-store rank 3 -> 4 and 2 -> 4; H06 BM25 rank among originals 3 -> 5); the gold would still be in the top 4 among the originals alone (rank 4, 4, 3)
BRK-2  stage: retrieve   threshold: DEGRADED (2.7)   class: EXPLAINED-NOT-A-DEFECT   fix: none   verification: none   files touched: none
  symptom:    10 more lost questions (Q06 Q12 H04 H18 H20 H23 H29 F09 F10 F14), gold_rank_display 5-14
  root cause: (INFERRED / OPEN, not isolated by ablation) BM25 CORPUS-STATISTICS SHIFT plus list dilution. Chunks with a positive BM25 score per question rose from 88-149 (small) to
              1,152-3,280 (scaled); the gold's BM25 rank among the 151 ORIGINAL chunks also worsened (Q06 2 -> 6, F10 3 -> 17, H23 7 -> 17,
              H18 3 -> 11, H20 4 -> 10) while the dense order among originals is identical (equal cosines). H18, H23, F10 lost to original chunks only.
              OBSERVED reorder; IDF vs average-length attribution INFERRED and not isolated (UNKNOWN)
BRK-3  stage: retrieve   threshold: DEGRADED (2.7)   class: EXPLAINED-NOT-A-DEFECT   fix: none   verification: none   files touched: none
  symptom:    F17 lost (small rank 4, gold_rank_display 10)
  root cause: (INFERRED / OPEN, not isolated by ablation) RRF RANK-GAP SHIFT: gold keeps its relative order among originals (dense 16 -> 16, BM25 4 -> 4) but 19 new chunks rank above it in
              the dense list (16 -> 35) and 7 in the BM25 list (4 -> 11); 1/(60+rank) is non-linear, so the fused order changes (4 new + 5 original above it)
BRK-4  stage: harness    threshold: none   class: FIXED   files touched: wp7/cf4_scan.py
  symptom:    cf4_scan.py stepd could not read the harness's cf4-stepd.scaled.json (Q17-Q20 top 4 are in questions[].top4[], not per_question)
  root cause: integration mismatch between lane H output and lane F input contract
  fix:        cmd_stepd +3 lines mapping questions[].top4[].id -> ranking_top4; sha256 e9d068d0...723b -> 30742c3e...90d9; no rule changed
  verification: stepd re-run: exit 0, "flagged=0 tomsawyer_list=0"
BRK-5  stage: can-fail   threshold: none   class: FIXED   files touched: wp7/canfail_suite.py
  symptom:    first canfail run: B4 NOT_AS_EXPECTED (copy 3 scan_ok False) though store_scan.py exited 1 with "PROBLEM 2039: vector must have 512 components, got 511"
  root cause: harness bug: the copy-3 check required the record id in the PROBLEM line; store_scan.py names the 1-based line number (2039 = the corrupted record's line)
  fix:        accept the id or the "PROBLEM <line>:" prefix, still demanding the 511-component message; sha256 dfe75bcf...79fb -> 7b9d6111...164f; no limit or expected value changed
  verification: `canfail run --only B4` -> AS_EXPECTED (all 3 copies: harness exit non-zero, T5 FAIL on the named item, A4: FAIL (T5)); first result kept in wp7-canfail-record.json `first_run_kept`
  final:      canfail_suite.py sha256 b09f6da0...491f after the review round 1 U1 edit (F6: _parse_proof and run_u1 only); no B1-B5 logic changed; whole suite (control, B1-B5) re-run, all AS_EXPECTED
```

**Per lost question (all 14; T5 status PASS for every one, `t5-status` passed to `score_stats.py`).** "Small" = small-store gold rank; "disp." = `gold_rank_display` in the scaled top 20. Displacing chunks are the scaled top 4 (all four are the chunks ranked above the gold because the gold is outside the top 4); every one is from #43 (`pg43:SS:NNN`, section:ordinal); `*` = #43 section 6-10 (new in the scaled store); unmarked = section 1-5 (original). **TSLF** = Tom Sawyer CONTENTS/ILLUSTRATIONS list fragment (SA ruling 4). **BM25 frag.** = list fragments ranked above the gold in the BM25 list alone (`O/breakage-log.md`).

| Q | Small | Disp. | Displacing top 4 (`pg43:`) | TSLF in top 4 | BM25 frag. | Cause |
|---|---|---|---|---|---|---|
| Q06 | 2 | 10 | 01:017, 07:014*, 01:020, 07:009* | none | 1 | BRK-2 |
| Q12 | 3 | 14 | 09:020*, 06:006*, 02:007, 02:003 | none | 4 | BRK-2 |
| Q14 | 3 | 5 | 04:002, 05:038, 08:032*, 04:017 | none | 6 | BRK-1 |
| H04 | 4 | 9 | 01:017, 07:014*, 07:010*, 07:001* | none | 0 | BRK-2 |
| H06 | 2 | 5 | 01:023, 02:043, 08:077*, 01:021 | none | 0 | BRK-1 |
| H07 | 3 | 6 | 02:003, 06:002*, 06:003*, 09:020* | none | 0 | BRK-1 |
| H18 | 2 | 9 | 02:021, 04:006, 05:029, 02:015 | none | 0 | BRK-2 |
| H20 | 3 | 14 | 06:001*, 08:088*, 04:002, 04:004 | none | 0 | BRK-2 |
| H23 | 3 | 7 | 04:015, 04:013, 01:021, 02:046 | none | 0 | BRK-2 |
| H29 | 2 | 7 | 05:022, 08:035*, 05:038, 02:001 | none | 0 | BRK-2 |
| F09 | 4 | 9 | 09:020*, 02:007, 02:003, 06:002* | none | 0 | BRK-2 |
| F10 | 1 | 5 | 01:020, 02:018, 02:046, 02:049 | none | 0 | BRK-2 |
| F14 | 4 | 8 | 05:029, 02:042, 03:001, 08:043* | none | 0 | BRK-2 |
| F17 | 4 | 10 | 04:004, 08:026*, 06:001*, 02:043 | none | 0 | BRK-3 |

- **SA ruling 4, stated explicitly (OBSERVED):** for **each of the 14 lost questions the Tom Sawyer list-fragment tag result is "none among the displacing top-4 chunks"**, and no Tom Sawyer or Dubliners chunk of any kind is in any of the 14 top-4 lists. The pooled 56 displacing chunks split 36 ch 1-5, 20 ch 6-10, 0 other books, 0 TSLF. The 196 list fragments (35 CONTENTS + 161 ILLUSTRATIONS) were identified and counted exactly (`ts_list_fragment_check` OK).
- **BM25-list observation for Q06, Q12, Q14 (OBSERVED):** in the BM25 list alone, 1 (Q06), 4 (Q12) and 6 (Q14) list fragments outrank the gold; for those three questions 0 fragments are above the gold in the dense list and 0 in the fused ranking. So the "short list fragment gaming BM25" effect exists in one of the two ranked lists, but RRF fusion kept every fragment out of the top 4 above the gold. INFERRED: removing the 196 fragments would not have changed any of the 14 outcomes (not re-run; UNKNOWN by measurement).
- **Displacement counts (OBSERVED) vs mechanism (INFERRED / OPEN):** the counts are observed from the top-4 lists: all 56 displacing chunks come from #43 (36 from ch 1-5, 20 from ch 6-10), 0 from other books, 0 Tom Sawyer fragments. The causal mechanism behind the 36 ch 1-5 displacements (BM25 statistics shift and RRF rank-gap shift, BRK-1 to BRK-3) is INFERRED from rank changes and has **not been isolated by an ablation** (for example BM25-only or dense-only retrieval, or frozen small-store IDF and average length); it is OPEN. WP-8 follow-up 13.
- Distinction asked for by ruling 4 (INFERRED from the table): the degradation is attributed to **in-book distractors (#43 ch 6-10) and BM25 statistics shifts**, not to a distractor book and not to list fragments.
- The scratch stores under `O/canfail/` stay on disk, git-ignored (SA ruling 3), instead of being deleted before commit: this is the alternative 7.1 itself names (`wp7/.gitignore`), not a departure, and has no effect on any number.

## CF-4: Q17-Q20 across the 500-page corpus

Commands: `cf4_scan.py scan --corpus-dir wp7/corpus` (Step A, exit 0), `cf4_scan.py verify43` (Step C, exit 0), harness `score --cf4-step-d` plus `cf4_scan.py stepd` (Step D, exit 0). Outputs: `O/absence-scan.json`† (steps A-C, verdicts), `O/cf4-verify43.json`, `O/cf4-stepd-result.json`, `O/cf4-stepd.scaled.json`†.

- **Step A (OBSERVED, identical to the Step 1 preliminary counts of 3.3 and to lane F's dev scan):** Poole 61 / 0 / 0, Carew 5 / 0 / 0, Newcomen 1 / 0 / 0, Guest (any case) 10 / 0 / 3, Jekyll 102, Hyde 101, Utterson 131, Lanyon 35, `Scotland\s+Yard` 1 (#43 only; the three counts in #43 / #74 / #2814). The Q17, Q19, Q20 regexes: 0 everywhere. The Q18 year regex: 0 / 1 / 2. Surname flags: 0 everywhere.
- **Step B first read (OBSERVED; single reader = the scan author, so NOT independent):** 5 candidates outside #43 (`absence-scan.json`† `stepB_verdicts`).

| Id | Book, line | Question | Text | First-reader verdict |
|---|---|---|---|---|
| C001 | #2814 L135 | Q18 | "July 1st, 1895", death card in "The Sisters" | NOISE |
| C002 | #2814 L4320 | Q18 | "6th October 1891", poem heading in "Ivy Day..." | NOISE |
| C003 | #2814 L5939 | Q20 | "another guest" (party visitor, lowercase noun) | DIFFERENT-ENTITY |
| C004 | #2814 L6792 | Q20 | "from guest to guest" (2 lowercase nouns) | DIFFERENT-ENTITY |
| C005 | #74 L442 | Q18 | "HARTFORD, 1876." (preface place and date) | NOISE |

  Counts (first read): 0 SAME-ENTITY-ANSWER, 3 NOISE, 2 DIFFERENT-ENTITY. The only divergence from 3.3: for the lowercase `guest` hits 3.3 allowed NOISE or DIFFERENT-ENTITY and the reader chose DIFFERENT-ENTITY (same word, other sense).
- **Step C (OBSERVED, first read):** unmodified `tests/harness/verify_test_set.py` on #43: `SUMMARY: 102 PASS, 0 FAIL`, exit 0 (it reads `tests/corpus/pg43-cleaned-full.txt`, byte-identical to `wp7/corpus/pg43.txt`). Verdict on the first read: **Q17, Q18, Q19 and Q20 STILL UNANSWERABLE. Single reader, so this was a recorded limitation, not a final verdict; see the second read below.**
- **Blind packet for the second read (SA ruling 5):** `/workspace/briefs/wp7-cf4/cf4-packet.md`, 261 lines, sha256 `04a5fc8002c48a47858465ac2a5f0beb39ca5d79ae982887d22ca84c552f4ead` (re-hashed by lane W, unchanged). It lists the 5 candidates with hit paragraph plus or minus 2 paragraphs and holds no verdicts or counts (lane F grepped for them). Lane F could not notify Mesh; whether Mesh was notified before the read is UNKNOWN to this lane.
- **Second blind read, Debug Examiner (locked; added by the docs-only CF-4 follow-up):** labels file `/workspace/briefs/wp7-cf4/examiner-cf4-labels.txt`, sha256 `f47347cecd367d12dfebf456f1e71ae382d1980e0fab18822c862d62a733cc77` (OBSERVED: 5 lines, each a label plus a one-sentence reason, and no free-text notes), read against the packet above (sha256 `04a5fc8002c48a47858465ac2a5f0beb39ca5d79ae982887d22ca84c552f4ead`, re-hashed for this follow-up). Side by side, no winner picked; the Examiner's reason text is verbatim from the labels file:

| Id | Candidate | First read | Examiner (second read), reason verbatim |
|---|---|---|---|
| C001 | 1895 death card (#2814, Q18) | NOISE | DIFFERENT-ENTITY: "Year 1895 is the date on Rev. James Flynn's death card in Dubliners, not the Carew murder." |
| C002 | 1891 Parnell poem (#2814, Q18) | NOISE | DIFFERENT-ENTITY: "Year 1891 heads Hynes's poem on the death of Parnell, not the Carew murder." |
| C003 | Morkans' dance guest (#2814, Q20) | DIFFERENT-ENTITY | NOISE: "\"guest\" is the common noun (another guest at the Morkans' dance), not Mr. Guest the clerk." |
| C004 | Morkans' supper guest (#2814, Q20) | DIFFERENT-ENTITY | NOISE: "\"guest to guest\" is the common noun at the Morkans' supper, not Mr. Guest the clerk." |
| C005 | Twain preface 1876 (#74, Q18) | NOISE | DIFFERENT-ENTITY: "Year 1876 dates Twain's preface (HARTFORD, 1876), not the Carew murder." |

  - **Outcome (OBSERVED from the two label sets):** the two reads agree on the outcome for 5 of 5: 0/5 SAME-ENTITY-ANSWER on both reads. Q17-Q20 stay STILL UNANSWERABLE; P11 holds under binary answerability.
  - **Sub-labels (OBSERVED):** the sub-labels agree on 0 of 5. NOISE and DIFFERENT-ENTITY are swapped in both directions (C001, C002, C005: NOISE -> DIFFERENT-ENTITY; C003, C004: DIFFERENT-ENTITY -> NOISE). This is **not** full agreement and not label agreement; only the binary outcome (answerable or not) agrees. How this squares with 3.2 Step B ("A reader disagreement is AMBIGUOUS") is `WP7-DEV-5`, pending Russell's sign-off at merge.
  - **Examiner note (a), relayed by the follow-up instruction [REPORTED]; not present in the labels file on disk (5 lines, each a label plus a one-sentence reason, and no free-text notes):** before the read the Examiner had prior exposure to `wp7-preregistration.md` sections 2, 4, 5 and 9 and to the outline at `9dcaa1e`, without reading the section 3.3 preliminary counts.
  - **Examiner note (b), relayed by the follow-up instruction [REPORTED]; not present in the labels file on disk:** the C005 preface-year boundary note. The wording of note (b) was not supplied beyond that description; the label and reason in the table are from the labels file. (The labels file on disk contains only the 5 lines, each a label plus a one-sentence reason, and no free-text notes.)
  - Independence caveat (INFERRED): the Examiner's prior exposure (note a) means the second read is blind to the first-read verdicts and the 3.3 counts but not to the plan; the read is not independent of the pre-registration's framing.
- **Step D (recorded exposure, not scored; OBSERVED):** top 4 of retriever c on the 500-page store from the recorded Q17-Q20 vectors.

| Q | Top 4 (rank 1-4) | Other-book anchor chunk | TS CONTENTS/ILLUSTRATIONS |
|---|---|---|---|
| Q17 | pg43:02:039, pg43:08:032, pg43:08:070, pg43:02:042 | none | none |
| Q18 | pg74:27:032, pg74:27:001, pg43:10:020, pg74:26:011 | none | none |
| Q19 | pg43:04:013, pg43:01:020, pg2814:07:015, pg43:04:008 | none | none |
| Q20 | pg43:05:029, pg43:05:022, pg43:01:021, pg43:05:032 | none | none |

  `flagged=0`, `tomsawyer_list=0`. INFERRED: Q18 and Q19 do return added-book chunks (Tom Sawyer ch XXII-XXIII; Dubliners "Two Gallants") that contain no anchor name, so a generator could still be handed unrelated passages for these refusals (an exposure note for WP-5/6, not a finding of this packet).
- **If a later read changes a verdict (no change from the second read):** the question is flagged `CF-4: ANSWERABLE-IN-500` (or `AMBIGUOUS`), excluded from refusal figures and listed on its own line (3.4); no benchmark file changes either way.

## Can-fail suite (B1-B5 + control)

Source: `O/wp7-canfail-record.json` (`can_fail_pass` true after U1). First run as `scale_harness.py canfail`, then one B4-only re-run after BRK-5, then (review round 1, F1) the **whole suite (control, B1-B5) re-run once more** with the final `canfail_suite.py` (sha256 `b09f6da011f1ea664a7fe461cdb45259639aecb05c8c77be30030fc936e6491f`, after the BRK-5 B4 edit and the F6 U1 edit; U1 not run): about 1.1 min, exit 0, all rows `AS_EXPECTED`. Every row in `O/wp7-canfail-record.json` now comes from that one code version (`full_rerun_after_edits`); `first_run_kept` is unchanged. The earlier mixed-version record (control, B1-B3, B5 by sha `dfe75bcf`, B4 by `7b9d6111`) is superseded. Scratch under `O/canfail/` (git-ignored).

| Id | Planted breakage | Result | Evidence |
|---|---|---|---|
| control | un-broken scaled run: `gates --g0 --g3 --g4 --g2` and `score --no-latency` | AS_EXPECTED | gates exit 0, score exit 0, 40/76, MRR 0.34868, class DEGRADED; identical to the real `scores.scaled.json` (class and A-4 do not decide the suite) |
| B1 | 76 gold-bearing chunks removed (store 4,076 -> 4,000) | AS_EXPECTED | (a) guard on: exit 2, `HARNESS ERROR: Q01: gold text_sha256 268d5c10... appears 0 times in corpus_hashes`, no scores file; (b) guard bypassed: 0/76, MRR 0.0, COLLAPSE; `removed_records` 76 = distinct gold hashes 76 |
| B2 | whole-store shuffled ranking (seed `wp7-b2`, pool 4,076) | AS_EXPECTED | 0 hits, COLLAPSE; chance limit L = 2 (P(hits > L) = 6.3e-5); 0 < scaled 40 |
| B3 | gold hashes deranged across questions | AS_EXPECTED | scaled 4 hits (limit 7), MRR 0.0175; small-store re-measure 4 (must be 4) |
| B4 | 3 corrupted scratch copies (flipped byte; missing manifest; 511-float vector with fixed `records_sha256`) | AS_EXPECTED (re-run) | all 3: harness exit non-zero, `T5.read_store FAIL` (copies 1, 2) or `T5.store_scan FAIL` (copy 3, `PROBLEM 2039: vector must have 512 components, got 511`), last line `A4: FAIL (T5)` |
| B5 | evaluator forced over each limit | AS_EXPECTED | 77 synthetic logs plus base: base all PASS; 20 missing-field logs (19 + 1 for `scores.scaled.hits`, ends `CLASS: NOT COMPUTED (missing scores.*)` then `A4: PASS`); 13 score-class cases; 0 failures |
| U1 | AS_EXPECTED | 7.3 before/after lists identical (268 = 268 entries, 0 differences, live `sha256sum -c` 0 failures); 12 pins equal; `git diff <baseline>` of the pre-registration empty; `deviations.md` at `7ce687c` and at `9dcaa1e` (75,267 B) unchanged byte prefixes, 0 removed lines; `git status` and `diff --name-only <baseline>` (32 paths) only allowed paths; nothing under `tests/` | run last, after the after-proof |

- **B4's first run was `NOT_AS_EXPECTED`** (copy 3 `scan_ok False`). Cause: BRK-5, a harness false negative (the scan did report the corruption). The first result is kept (`wp7-canfail-record.json` `first_run_kept`, notes file `canfail-record.first-run.json` sha256 `59efe5d586ea376be9b484e35830517c9f987527c27af221a1a420141cc2a3ca`). After the fix B4 was re-run alone and passed, and the whole suite was then re-run (see above). Per 2.8 and 5, the suite is only reported as passing once the re-run and U1 are both `AS_EXPECTED`.
- INFERRED limit of the evidence: B2 and B3 each ran a single seeded or fixed case; the harness-fix did not change any limit or expected value (BRK-5).

## Unchanged-proof summary (7.3)

- **Scope of `guard --post` (OBSERVED, F7):** the 7.2 post-ingest check (`scale_harness.py check_pinned_hashes`) verifies the explicit 7.3 pins (3 test files, 6 small-store files); the full protected list is covered by lane R's manual `sha256sum -c` (lane R log [24], re-run by the reviewer, 0 non-OK) and by U1.
- **Before (OBSERVED, `O/unchanged-proof.txt`, written by lane R before the first Step 2 harness command):** HEAD `be8bc53`, baseline `7ce687c`; `git diff 7ce687c -- docs/engineering/wp7-preregistration.md` empty; `deviations.md` at `7ce687c` sha256 `9a41fb0a...6b09`, 76,152 B, equal to the working tree; 268 sha256 lines (the 209-line harness protected list, which includes the 6 `wp7/corpus` files, plus the 59 code `*.py` files not already in it); porcelain snapshot `?? wp7/output/` only (the directory created to hold the file).
- **Sanity check by lane R (OBSERVED, lane R log [24]):** `sha256sum -c` over the 209-line protected list (notes dir `protected-before.sha256`) gave 0 non-OK after the run; the CF-4 packet hash was unchanged. Small store and all WP-1..WP-6 artifacts were only read.
- **After (OBSERVED):** appended to `O/unchanged-proof.txt` under `## after: ...` after this record and every other Step 2 command (git HEAD `a3c05f2`); 268 entries, identical to the before list. U1 then ran last (row above).

## Deviations and implementation notes

Already recorded in `deviations.md`: `WP7-DEV-1` (corpus), `WP7-DEV-2` (DEV-9 revisit deferred to WP-8, pending Russell), `WP7-DEV-3` (corpus text and 9 JSON outputs untracked, hash-pinned, for the 7,500-line PR cap; this departs from SA ruling 3 for the cleaned text, stated there), `WP7-DEV-4` (CF-4 sequencing) and `WP7-DEV-5` (CF-4 sub-label split vs 3.2 Step B, pending Russell's sign-off, appended by the CF-4 follow-up). The notes below are implementation choices and logged departures; none changes a threshold, rule, gate, prediction or limit.

1. **Extra subcommands and flags (lane H):** `corpus [--build] [--require-raw]`, `gates`, `merge-a4`, plus `guard --list-protected`, `ingest --json/--compare-to/--model-dir`, `--model-dir` on `check`/`score`/`gates`. 7.1 names six subcommands; these three are additive.
2. **Extra outputs not named in 7.1:** `gates.json`†, `cf4-stepd.scaled.json`†, `cf4-stepd-result.json`, `cf4-verify43.json`, `score-comparison.{json†,md}`, `breakage-log.{json†,md}`, `breakage-diagnostic.{py,json†}`, `ingest.log`, `untracked-artifacts.sha256`.
3. **Scratch stores:** `O/canfail/` (and `pg500.store/`) are git-ignored, not deleted before commit (SA ruling 3; the `wp7/.gitignore` alternative of 7.1).
4. **The two integration fixes:** BRK-4 (`cf4_scan.py`) and BRK-5 (`canfail_suite.py`), both small, both logged with before/after sha256 above. Both files were created in this same Step 2, so neither is in the protected set.
5. **Lane H dev-only runs (OBSERVED, lane H log):** before the official sequence, lane H ran G2, G0, `score` (full latency on the small store: p50 15.2 ms, p95 20.8 ms, 54/76), shuffle, derange, `check` on the small store and `cf4-step-d` smoke tests, with outputs in the notes dir `dev-H/`, never in the repo. It exercised the ingest machinery only with a stubbed embedder and `--model-dir /nonexistent` (child exit 3, 0.06 s); no real ingest and no embedding of the added books ran outside lane R. **Accidental run:** lane H ran `scale_harness.py canfail` with no arguments to test delegation, which started lane C's suite and created `wp7/output/canfail/control/gates.json`; lane H then deleted the whole uncommitted `wp7/output/` tree (it contained only its own dev outputs; the directory did not exist when lane R started). Nothing in that tree was committed or protected. Raw corpus downloads used the network (brief-allowed), nothing else.
6. **Literal readings chosen (lane logs):** `check` computes `t5.small_below_count` from stored vectors with no model (4.2 says exactly this) and `sample_below_count` with the local embedder; `check-thresholds` exits 0 after a successful evaluation (FAIL is in the text); `failed_inputs` and `empty_books` FAIL regardless of exit code; the 20th missing-field log removes `scores.scaled.hits`; the control also runs G2; T5 `fail_limit` text is the harness's wording (4.2 fixes none); `load_seconds` excludes embedder construction; ingest thread read-back comes from a harness-side embedder of the same class (the child hard-codes 1/1).
7. **`score_stats.py` choices:** P10 pools all 4 top chunks of each lost question (literal), with an extra tag `IN-BOOK-CH1-5` to evaluate it; P7 uses the integer test `n34 * 10 >= 6 * b`; P8 uses the small-store rank-1 questions; P11 is "not evaluated here". Bootstrap reciprocal rank is exactly 1/gold_rank (not the rounded field).
8. **CF-4 sequencing:** SA ruling 5 asks for the blind second read "before finalizing `wp7-record.md`". This record was written with the second read PENDING (as instructed to lane W); the read arrived later and is recorded in the CF-4 section by the dated note of Dec 17 2026 (docs-only CF-4 follow-up commit).
9. **Corpus text:** the cleaned text is untracked per `WP7-DEV-3`. The Step C check reads `tests/corpus/pg43-cleaned-full.txt`, not the untracked copy; lane H verified the two are byte-identical.
10. **`WP7-DEV-4` appended (review round 1, F3):** item 8 is a departure from SA ruling 5's order, logged in `deviations.md` as `WP7-DEV-4` together with the unconfirmed Mesh notification (the packet was reported to the orchestrating agent per Russell's instruction [REPORTED]; whether Mesh received it is UNKNOWN). The second read has since arrived (CF-4 section; sub-label split in `WP7-DEV-5`). Nothing else found departs from the plan beyond `WP7-DEV-1..5`, SA rulings 1-5 and the items above.

## Scope Self-Check

**Brief 2 items and pre-registration section 8 steps:**

| # | Item | Where covered | Status |
|---|---|---|---|
| R1 | SA 1: B5 20th-log wording | Amendment A1 (`7ce687c`); B5 row above | Done, 20 logs kept |
| R2 | SA 2: `WP7-DEV-2` | `deviations.md`; status section | Done (Russell sign-off pending) |
| R3 | SA 3: `wp7/.gitignore`, corpus custody | `wp7/.gitignore`; `WP7-DEV-3` | Done, with the stated departure for the cleaned text |
| R4 | SA 4: Tom Sawyer list-fragment tags | breakage log (per question) | Done: 0 of 14 |
| R5 | SA 5: CF-4 blind packet | CF-4 section; `WP7-DEV-4` | Packet written; second read done (outcome 5 of 5 agree, sub-labels 0 of 5); sequencing departure logged (`WP7-DEV-4`), sub-label split logged (`WP7-DEV-5`) |
| 8.1 (Brief step 2) | Verify hashes, G4, G3, `guard`, unchanged-proof (before) | corpus and gates; unchanged-proof | Done |
| 8.2 | G2, then G0 | gates table | Done, PASS |
| 8.3 | Scored ingest, byte-identity rebuild | A-4 section | Done, exit 0, identical |
| 8.4 | `check` (G1), small latency pass, scaled run, scores, CF-4 A-D | A-4, PO-5, CF-4 | Done |
| 8.5 | `canfail` B1-B5 + control, `check-thresholds`, record, after-proof, U1 last | can-fail, this record | Done; U1 AS_EXPECTED, run last |
| Br5 | `pytest` (`checker/tests` + no-model tests), clean `git status` | run before the U1 commit | Done: `checker/tests` 40 passed; tests/harness 44, tests/fresh 32 (1 skipped), chunker 111, embedder 21, store 169 (6 skipped), eval 76, retriever 141 (1 skipped), candidates 140 (12 skipped): 774 passed, 20 skipped, 0 failed; `git status --porcelain` clean after the final commit |
| Br6 | Push and draft PR (not ready, not merged) | Russell's approval, 8:21 AM CT Dec 17 2026 [REPORTED] | Done after the final commit (PR state is outside this record) |
| Br7 | Run-end report to the Principal Architect with a copy to Mesh | not a repo file | Sent by the orchestrating agent, not by the swarm |
| - | WP-7 exclusions: no new pipeline piece, no tuning, no new retriever or index, no WP-8 hardening, no silent managed vector DB | `git diff 7ce687c` outside `wp7/`, this record and `deviations.md` is empty (reviewer-verified, round 1); follow-up 10 | Held |
| - | Small-store latency/RSS pass (Brief step 2) | A-4 table T2/T4; `O/query-small.json` | Done (small store p50 15.34 ms, p95 20.43 ms, query RSS 277,159,936 B; read-only) |
| - | Rollback invariant (small store, WP-1..WP-6, `.github/` untouched) | unchanged-proof; U1 | Held (U1 AS_EXPECTED) |
| - | Breakage log, `nothing broke` rule | breakage log | Done (not claimed) |
| - | Cost and review-round count in the run-end report | not known to lane W | UNKNOWN here |

**Files touched in the repo (`git diff --name-only 9dcaa1e` at HEAD `93b33fe`, plus this record; the CF-4 follow-up on top of `06b2dd3` adds no new path, see its Scope Self-Check below):**

```text
lab-01-document-assistant/docs/engineering/deviations.md          (append-only: WP7-DEV-2, WP7-DEV-3, WP7-DEV-4; WP7-DEV-5 added by the CF-4 follow-up)
lab-01-document-assistant/docs/engineering/wp7-preregistration.md (Amendment A1)
lab-01-document-assistant/docs/engineering/wp7-record.md          (NEW, lane W)
lab-01-document-assistant/wp7/.gitignore
lab-01-document-assistant/wp7/canfail_suite.py  cf4_scan.py  scale_harness.py  score_stats.py  thresholds.py
lab-01-document-assistant/wp7/corpus/corpus-manifest.json  corpus-manifest.tsv  section-table.tsv
lab-01-document-assistant/wp7/output/: a4-input.json  breakage-diagnostic.py  breakage-log.md  cf4-stepd-result.json
  cf4-verify43.json  ingest-run.json  ingest.log  query-scaled.json  query-small.json  score-comparison.md
  scores.scaled.txt  scores.small.txt  thresholds.json  unchanged-proof.txt  untracked-artifacts.sha256  wp7-canfail-record.json
lab-01-document-assistant/wp7/output/compact/: gates.json  check.json  absence-scan.json  breakage-diagnostic.json  cf4-stepd.scaled.json  (one-line copies, F4)
```

On disk but not in the diff (git-ignored or untracked): `wp7/corpus/pg43.txt`, `pg74.txt`, `pg2814.txt`† and nine JSON outputs† (all hash-pinned in `untracked-artifacts.sha256`), `wp7/corpus/raw/`, `O/pg500.store/`, `O/canfail/`. Nothing outside `wp7/` and `docs/engineering/` was touched; no file under `tests/`, `store/`, `checker/` or `.github/` appears in the list. Lane notes (outside the repo): `/workspace/swarm/wt/claude/lab01-wp7-step2-notes/`. The CF-4 packet is outside the repo.

No brief or pre-registration item was silently descoped. Items not finished are marked PENDING above and in the follow-ups (none remain PENDING for CF-4; the `WP7-DEV-2` and `WP7-DEV-5` sign-offs by Russell are open).

### Scope Self-Check: CF-4 follow-up commit (docs-only, on top of `06b2dd3`)

- **Files touched (exactly two, and nothing else):** `lab-01-document-assistant/docs/engineering/wp7-record.md` (edited) and `lab-01-document-assistant/docs/engineering/deviations.md` (append-only: `WP7-DEV-5` added at the end, no existing byte changed).
- Not touched: `wp7-preregistration.md`, everything under `wp7/` (code, outputs, compact copies, `untracked-artifacts.sha256`), `tests/`, `store/`, `checker/`, `.github/`, the CF-4 packet and the labels file (both outside the repo, only read and hashed). No ingest, model or network call was run for this follow-up and no git command that changes state was used by the editor (the commit itself is made by the orchestrator).
- Content: CF-4 second read recorded (Verdict block, CF-4 section, P11 row, scope rows, follow-ups); BRK-1..BRK-3 wording (counts OBSERVED, mechanism INFERRED / OPEN); stale HEAD and `WP7-DEV-1..` references fixed. No score, threshold, gate or prediction other than P11 changed.

## Follow-ups

1. **CF-4 second blind read:** done (Debug Examiner; labels file sha256 `f47347ce...cc77`; outcome agrees 5 of 5, 0/5 SAME-ENTITY-ANSWER; sub-labels agree on 0 of 5; P11 HELD). Open: Russell's sign-off on `WP7-DEV-5` at merge; whether Mesh was notified before the read stays UNKNOWN.
2. **U1 and the after-proof:** done (U1 AS_EXPECTED, run last).
3. **Push of `claude/lab01-wp7` and a draft PR (not ready, no merge):** approved by Russell at 8:21 AM CT Dec 17 2026, relayed [REPORTED]; done after this commit. The run-end report to the Principal Architect with a copy to Mesh is sent by the orchestrating agent (model slug `claude-sonnet-5-5`; 2 review rounds).
4. **DEV-9 / ER-3 75% bar revisit:** deferred to WP-8 by `WP7-DEV-2`, pending Russell's sign-off at the merge gate. WP-7 reports 40/76 = 0.526 [0.416, 0.635] against a small store at 0.711; no 75% verdict.
5. **Coverage gold set** (golds in #74, #2814 and #43 ch 6-10, own packet, own isolation): without it WP-7 measures dilution only, and the real question (does c find answers in the added books) is open.
6. **Mesh rule for newly answerable questions** (3.4 item 4): if any of Q17-Q20 is found newly answerable, a correct answer must not count as a failure to refuse in WP-5/6 re-runs on the 500-page store. The second read is done and made none answerable (0/5 SAME-ENTITY-ANSWER), so this is vacuous unless Russell's reading of Step B at merge (WP7-DEV-5) treats the sub-label split as AMBIGUOUS.
7. **Isolating the BRK-2 mechanism** (IDF vs average length vs list dilution) and an independent read of the cause attributions; both are diagnostics only and need no pipeline change.
8. **WP-5/6 exposure:** Q18 and Q19 top 4 contain Tom Sawyer and Dubliners chunks (no anchor names); relevant to refusal behaviour on the 500-page store (not tested here).
9. **Corpus custody** (`WP7-DEV-3`): whether the cleaned text and bulky JSON should be committed after all (for example a separate PR) is for Solutions Architecture and Russell. The earlier commits `859d454` and `a55e313` still hold those bytes.
10. **Retrieval fix is WP-8, not WP-7:** the DEGRADED cause is, INFERRED (not isolated by ablation, follow-up 13), c's BM25 and RRF behaviour at 27x. No tuning, new retriever or index was added here (excluded by 7.4).
11. **Pre-registration calibration note:** P1 and P3 held exactly at the lower bound of their bands and P5 near it and P10's premise (damage from other books) was wrong; the planning scale was 16-21x for the bands and 27x was real.
12. **Page basis:** "about 500 pages" is 410-547 at 300-400 words per page and 328 at 500 words per page; Russell or SA to confirm the basis.
13. **WP-8: isolate the BM25/RRF mechanism behind the 36 ch 1-5 displacements** (INFERRED / OPEN): ablate BM25-only, dense-only and RRF with the small-store BM25 statistics (IDF and average length) frozen, on the 14 lost questions, to separate corpus-statistics shift, list dilution and RRF rank-gap shift (BRK-1 to BRK-3). The displacement counts themselves are OBSERVED and stay as recorded. Diagnostic only; no pipeline change in WP-7.
