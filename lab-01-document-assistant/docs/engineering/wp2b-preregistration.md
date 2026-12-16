# WP-2b pre-registration: one fixed chunking rule (merge short units), retriever c held fixed, one scored pass

Step 1 of WP-2b (steps 1 and 2 only are briefed). Authority: Orchestrator · Mesh brief of 8:29 PM CT, Dec 15 2026. Written on branch `deepseek/lab01-wp2b` from main `5b2948f6dc06f0765458fdbe9f0c44c828b406f6` (the merge of PR #6, WP-4c, recorded by Russell as a negative result). **Written and committed BEFORE the new chunking rule was implemented or run, and before any score of the new chunks exists.** No new chunk was produced, and no chunk-count or length statistic of the new rule was computed, before this commit (see section 9 for what was read). Nothing in this file may change after this commit; a change is a deviation recorded in `deviations.md` with its reason, and any result it touched is reported as affected.

Status labels: OBSERVED = read from a committed file; INFERRED = my reasoning; UNKNOWN = not known until the scored pass.

## 1. Hypothesis (the only one this round tests)
**Retrieval units are too short.** Evidence named in the brief (OBSERVED, gold word counts are `len(gold_passage.text.split())`):
- Held-out misses of retriever c with short golds: H10 (29 words), H12 (32), H14 (41), H15 (46), H27 (38).
- The 11 fresh-set misses of retriever c have a median gold length of 32 words (20, 21, 25, 25, 29, 32, 34, 49, 60, 140, 307), and include F07 (25), F12 (29), F13 (20), F19 (21), F25 (25).
- The committed paragraph chunks have a median of 25 words (151 chunks, min 2, max 844).

**Out of scope, recorded and not targeted:** the name-elsewhere questions Q10 (62 words), Q11 (88) and Q13 (133). Their golds are not short, and their misses are attributed to the answer's name occurring elsewhere; no part of this rule is chosen with them in mind, and they are not counted as evidence for or against the hypothesis.

INFERRED caveat, stated before any run: on the seen-46 and fresh sets, the point estimates of c's hit rate are lower for golds under 50 words than for longer golds in both sets (seen-46: 9 of 14 = 64% against 26 of 32 = 81%; fresh: 13 of 21 = 62% against 6 of 9 = 67%), but the differences are not statistically distinguishable on these small groups. The hypothesis is therefore tested as given, not assumed true.

## 2. The one fixed chunking rule: MRG-50
Input: the committed WP-2 paragraph chunks of `tests/corpus/pg43-chapters-1-5.txt`, produced by the unchanged `chunker/chunker.py` (one chunk per blank-line-delimited paragraph, headings excluded, 151 chunks). MRG-50 is a post-pass over that list; the WP-2 chunker, its output and its tests are not changed.

**Parameter: minimum unit size M = 50 words** (`word_count = len(text.split())`, the field the WP-2 chunker already writes).

Rule, applied to each section (chapter) separately, in document order:
1. Take the section's paragraph chunks in order. Start a new unit with the first one.
2. While the current unit has fewer than M words and the section has a next paragraph chunk, append the next paragraph chunk to the current unit. Appending joins the two texts with one blank line (`"\n\n"`): the unit's text is the source lines from the first paragraph's `line_start` to the last paragraph's `line_end`, joined by newline, which is what the source file holds between them.
3. When the unit has at least M words, or the section ends, close the unit and start the next one with the following paragraph chunk.
4. A unit left at the end of a section with fewer than M words stays as it is (sections are never joined).
5. Units never cross a section boundary, paragraphs are never split, and no paragraph is dropped or duplicated: every WP-2 paragraph chunk belongs to exactly one unit.

Output record per unit, same fields as a WP-2 chunk: `source_id`, `source`, `section` (unchanged), `ordinal` (1-based position of the unit within its section, renumbered), `id` = `{source_id}:{section.number:02d}:{ordinal:03d}` (`section.number` is the section number; `text_sha256` and `word_count` are recomputed over the unit text), `line_start` of the first paragraph, `line_end` of the last, `text`, `text_sha256`, `word_count`. An optional field `member_ordinals` may list the WP-2 ordinals merged, for audit; it is not used in scoring. Units whose paragraphs were not merged are byte-identical in text to the WP-2 chunk.

**Why M = 50, from the evidence and before any score of the new rule:** the longest gold among the named short-gold misses is H15 at 46 words, and the fresh-set misses have a median of 32. A minimum of 50 words is the smallest round number above 46, so every named short-gold miss (H10, H12, H14, H15, H27, F07, F12, F13, F19, F25: 20 to 46 words) has a gold shorter than M. Each of these ten golds is followed by another paragraph of its section (none is the last paragraph of its section), so each ends up in a unit that also holds at least one neighbouring paragraph: it is either appended to an earlier open unit that was still under 50 words, or it opens a unit that then takes the next paragraph. A short paragraph that is last in its section and starts a new final unit stays alone and under 50 words; that case does not arise for the ten named golds. 50 is not tuned: no other value is tried, and no sweep is run. Whether a merged unit helps or hurts is UNKNOWN.

## 3. Retriever held fixed: c, k = 4
Retriever **c** of WP-4c, unchanged: `jinaai/jina-embeddings-v2-small-en` revision `44e7d1d6caec8c883c2d4b207588504d519788d0` (512 dimensions, mean pooling, L2-normalised, no prefix) plus BM25 (the WP-4c tokenizer, Lucene idf, k1 1.2, b 0.75, computed over the new units only) fused by reciprocal rank fusion with constant 60, as specified in `wp4c-preregistration.md` section 3. **k = 4**, display_k = 20, question text verbatim. The only change from WP-4c is the set of retrieval units (and therefore the store: the units are embedded with the same pinned model and settings). BM25 statistics (N, average length, document frequencies) are recomputed over the new units, which is a consequence of the new units, not a change of the retriever. No other parameter changes. CPU only, batch size 1, `intra_op_num_threads = 1`, `inter_op_num_threads = 1`.

## 4. Gold matching after re-chunking (DEV-10 line ranges)
Re-chunking changes chunk ids and, for merged units, the chunk text, so the WP-4c match "gold chunk by text sha256" no longer identifies the gold. The gold files are not edited. Each gold passage carries `line_start` and `line_end` (1-based lines of the corpus file, DEV-10) and names its file. Matching rule, fixed now:
- The `gold_chunk_id` field present in the held-out and fresh files names a WP-2 chunk id, which is stale after re-chunking; it is ignored, and the files are not edited.
- A unit is **the gold unit** of a question if it is from the same source file and `unit.line_start <= gold.line_start` and `gold.line_end <= unit.line_end`.
- Exactly one unit must satisfy this for every scored question (rule 5 of section 2 guarantees it if the implementation is right). If any gold matches zero or two or more units, the run stops before scoring and the case is reported to Mesh; nothing is edited to make it match.
- A question is a HIT at k = 4 if its gold unit is among the first 4 ranked units. MRR@4 uses the rank of the gold unit among the first 4.
- Check before scoring, on the unchanged WP-2 chunks: the line-range rule must give exactly the same gold chunk for every question as the text-sha256 match used in WP-4c (46 seen and 30 fresh questions). If it does not, stop and report.
This mapping needs no change to any gold, test set or held-out file, so no follow-up on gold mapping is needed at this step. It is verified in step 3.

## 5. Data and scope
- Seen-46 = Q01-Q16 of `tests/test-set.json` (16 answerable) plus H01-H30 of `tests/test-set-heldout.json`; held-out-30 = H01-H30; fresh = F01-F30 of `tests/test-set-fresh.json` (sha256 `f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465`). All three sets have been scored before (WP-4c), so none is unseen now; the fresh set is the pass-line set because it is the one WP-4c used for the verdict.
- **Files that may change:** the chunking code added for MRG-50 and its config, its tests, this pre-registration, the step outputs (new chunks, new store, results, run logs, reports), a DEV log entry, and (Mesh ruling of 8:45 PM CT, DEV-34, effective once the SA room has reviewed) the new scoring driver `candidates/run_wp2b.py` and its new unit test file `candidates/tests/test_wp2b_gold_match.py`. **Never changed:** `tests/test-set.json`, `tests/test-set-heldout.json`, `tests/test-set-fresh.json`, any gold, the corpus, the committed WP-2 chunk output, the committed baseline store, `embedder/` pins, and everything under `.github/workflows` (including `ci.yml`, which stays untouched: Mesh ruled at 8:45 PM CT that there is no CI change). Also unchanged in behaviour: the existing drivers and scoring code for the 151 chunks (`candidates/run_step4.py`, `candidates/run_step5.py`, `eval/heldout.py`) and the text-sha256 gold matching path.
- **Scoring driver (follow-up 1, closed by Mesh's ruling of 8:45 PM CT, DEV-34; effective once the SA room has reviewed):** the scoring driver is allowed as new step code, in a new file under the lab-01 scoring/candidates area: planned path `candidates/run_wp2b.py`, with its unit test in the new file `candidates/tests/test_wp2b_gold_match.py`. The existing 151-chunk drivers and the sha256 matching path must keep their behaviour unchanged. Before any scoring, a unit test must show that line-range matching gives the same gold as the sha256 path on the current 151 chunks, for all 76 scored questions (46 seen and 30 fresh). `run_step5.py` wrote no run log (DEV-32); the new driver writes the run log of section 8.
- **CI (follow-up 2, closed):** no CI change; `ci.yml` stays untouched.

## 6. Predictions (written before any run of the new rule; each is HELD or DID NOT HOLD)
Per-question predictions for the fresh set, at k = 4, for retriever c on MRG-50 units. "WP-4c c" is the committed result of c on the paragraph chunks.

| Question | Gold words | WP-4c c | Predicted |
|---|---|---|---|
| F01 | 29 | HIT | HIT |
| F02 | 23 | HIT | HIT |
| F03 | 23 | HIT | HIT |
| F04 | 21 | HIT | HIT |
| F05 | 26 | HIT | HIT |
| F06 | 42 | HIT | HIT |
| F07 | 25 | MISS | HIT |
| F08 | 49 | MISS | MISS |
| F09 | 80 | HIT | HIT |
| F10 | 420 | HIT | HIT |
| F11 | 46 | HIT | HIT |
| F12 | 29 | MISS | HIT |
| F13 | 20 | MISS | HIT |
| F14 | 96 | HIT | HIT |
| F15 | 307 | MISS | MISS |
| F16 | 126 | HIT | HIT |
| F17 | 52 | HIT | HIT |
| F18 | 40 | HIT | HIT |
| F19 | 21 | MISS | HIT |
| F20 | 33 | HIT | HIT |
| F21 | 60 | MISS | MISS |
| F22 | 32 | MISS | HIT |
| F23 | 34 | MISS | HIT |
| F24 | 22 | HIT | HIT |
| F25 | 25 | MISS | HIT |
| F26 | 49 | HIT | HIT |
| F27 | 140 | MISS | MISS |
| F28 | 51 | HIT | HIT |
| F29 | 26 | HIT | HIT |
| F30 | 21 | HIT | HIT |

Reasoning (INFERRED): the seven fresh misses whose gold is under 35 words (F07, F12, F13, F19, F22, F23, F25) turn into hits; the 35-word line is only a description of that group (all seven were outside the top 20 in WP-4c, display rank none), not a parameter. F08 (49 words, below M, so its unit is merged too, WP-4c display rank 17) is predicted to stay a miss because its gold is close to M and the merge adds less relative context; this is the least certain row. the long-gold misses F15 (307) and F27 (140) and the 60-word miss F21 stay misses: a long gold's unit can still absorb a preceding short paragraph, but the hypothesis is about short units and these golds are not short; no current fresh hit is predicted to be lost, although merging can dilute a short unit and losses are possible.

Counts from the table: **predicted fresh hits 26 of 30** (19 kept hits + 7 gained; 0 lost). Predicted gained: F07, F12, F13, F19, F22, F23, F25. Predicted still missed: F08, F15, F21, F27.

Aggregate predictions:
- **A1.** Fresh hit@4 of c on MRG-50 is at least 23 of 30 (pass), and above 19 of 30.
- **A2 (floor).** Seen-46 hit@4 is at least 35 of 46 (WP-4c c: 35 of 46).
- **A3 (floor).** Held-out-30 hit@4 is at least 23 of 30 (WP-4c c: 23 of 30).
- **A4.** At least 3 of the 5 named held-out short-gold misses (H10, H12, H14, H15, H27) become hits.
- **A5 (out-of-scope sanity check only, not evidence for or against the hypothesis).** The three out-of-scope questions Q10, Q11, Q13 stay misses.
- **A6.** None of the 19 fresh hits of WP-4c c is lost (as in the per-question table); reported as DID NOT HOLD if any is lost.

## 7. Pass line, comparison and kill rule
- **Pass line:** fresh hit@4 of **23 of 30 or more** (ceil(0.75 x 30)).
- **Report next to the WP-4c numbers of c:** seen-46 **35/46**, fresh **19/30**, held-out-30 **23/30**. The held-out figure exists: it is computed from the committed `candidates/output/step4/c.seen-results.json` (c: Q01-Q16 12/16 and H01-H30 23/30, total 35/46), so no separate measurement of c on held-out is needed; it is read, not re-run.
- **Kill rule:** if fresh hit@4 does **not rise above 19/30** (that is, 19 or fewer), record **FAIL**, and no more chunking tries follow. If fresh is 20, 21 or 22, it rose but missed the pass line: record FAIL against the pass line, and what follows is for Mesh and Russell.
- One scored pass only. Nothing (rule, M, retriever, k, matching rule) changes after it, and it is not repeated.

## 8. Step plan for steps 3 and 4 (not started; needs its own brief)
1. **Step 3, re-chunk:** implement MRG-50 and its tests (synthetic fixtures: minimum size, section boundary, end-of-section remainder, blank-line join, line ranges, ids). Produce the new units from the committed corpus and commit them as step outputs, with the new store embedded by the pinned jina model. Run the structural checks and the section 4 checks (each gold in exactly one unit; line-range rule equals the sha256 rule on the WP-2 chunks). Chunk statistics may be computed here, after this commit.
2. **Step 4, ONE scored pass:** score c on the new units once for seen-46 (which contains held-out-30) and once for fresh F01-F30, in one run of one command, with the fresh sha256 verified before scoring. Report per-question hits against the predictions, the aggregates, the pass line and the kill rule. Commit the outputs.
3. **One PR**, no merge; CI green on the exact head; review loop until clean. A DEV log entry for any change from this pre-registration.
4. Stop for the Examiner's rerun and the SA gate.

**Run-log requirements (so DEV-32 does not repeat):** every run that embeds, including the scored pass and the store build, writes a run log with: batch size and `intra_op_num_threads` and `inter_op_num_threads` **read back** from the session options and from the shape of the fed input tensor (not constants typed into the log), the execution provider, package versions, **peak RSS** (`resource.getrusage(RUSAGE_SELF).ru_maxrss` x 1024 bytes, of the one process that embeds; if it starts a child process the logged value is the larger of the SELF and CHILDREN values, and a run with concurrent children is reported as not valid), wall time, the sha256 of every input (model files, units, test sets) and of every output, and the git head. A local offline check (run by the implementer and by reviewers, not added to CI without approval) verifies that these fields exist and are consistent. The scored pass is refused if its output directory already holds a run log or a started marker.

## 9. What was read before this commit
Committed WP-4c results and reports (`candidates/output/step4`, `candidates/output/step5`), the three test-set files (question ids, gold word counts, gold line ranges), the committed store records (chunk count and word counts) and the chunker source. No new chunking rule was implemented or run, and no score under any new chunking exists.

## 10. Amendment 1 (DEV-35): pre-registered kill test, verdict table, mixed row, context-budget report (SA room review, passed on by Mesh at 8:47 PM CT, Dec 15 2026)
This amendment was written after the pre-registration commit and before any MRG-50 code, re-chunk or score exists. It changes how the result is labelled and read. The rule MRG-50, the predictions, retriever c, k = 4 and the DEV-34 driver constraints are unchanged. Where earlier sections use other words, this section governs.

**1. The run is a PRE-REGISTERED KILL TEST, not a confirm test.** Every set has now shaped M = 50: the fresh-set misses, the held-out golds and Q01-Q16 were all read when M was chosen and the predictions were written. The fresh set is therefore a kill line only. It can show that the hypothesis fails; it cannot confirm it or support adoption.

**Verdict table (replaces the pass line and kill rule of section 7):**

| Fresh hit@4 of c on MRG-50 | Verdict |
|---|---|
| 19 of 30 or less | FAIL. Chunking is closed, with no retry of M. |
| 20 to 22 of 30 | FAIL, with the same consequence: chunking is closed, with no retry of M. |
| 23 of 30 or more | Recorded as "fits a tuned set", NOT a WP-4 pass. Adopting MRG-50 would need a replication on a new sealed set from an isolated writer who sees neither MRG-50 nor the short-gold finding. That replication is NOT part of this run. |

**2. Mixed row:** fresh 23 of 30 or more, BUT A2, A3 or A6 fails (seen-46 below 35 of 46, held-out-30 below 23 of 30, or any current fresh hit lost). This reads as **"mixed, no adoption"**. A6 stays strict: any one of the 19 current fresh hits of WP-4c c lost makes A6 fail.

**3. Context-budget confound report (reporting only, changes no verdict).** Next to every hit count, for BOTH stores (the 151-chunk WP-2 store and the MRG-50 store), report: N, the number of units in the store; the chance rate 4/N (the chance that a unit drawn at random is among 4 drawn at random from N, that is, the chance a random unit is in the top 4); and the mean words retrieved at k = 4 (for each question, the sum of `word_count` over the first 4 ranked units, averaged over the questions of that set). The WP-2 store has N = 151. The MRG-50 N and word figures are computed at step 3, not now.

**Wording superseded by this amendment (the earlier text stays as written, as the record of what was committed):**
- Section 5: "the fresh set is the pass-line set because it is the one WP-4c used for the verdict" is read as: the fresh set is the kill-line set.
- Section 6, A1: "(pass)" is read as "reaches 23 of 30"; reaching it is "fits a tuned set", not a pass.
- Section 7 heading "Pass line, comparison and kill rule", "Pass line: fresh hit@4 of 23 of 30 or more", and the sentence "If fresh is 20, 21 or 22, it rose but missed the pass line: record FAIL against the pass line, and what follows is for Mesh and Russell" are replaced by the verdict table above: 20 to 22 is FAIL with chunking closed and no retry of M.
- Section 8, step 4: "the pass line and the kill rule" is read as the verdict table, the mixed row and the context-budget report of this section.
- "One scored pass" elsewhere in this file means the one scored run; it does not mean a pass verdict.
