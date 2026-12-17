# WP-7 pre-registration: 500-page scale-up, PO-5 re-run, A-4 scale-limit checks (Step 1)

- **Status:** pre-registration, WP-7 Step 1 (docs only). Committed before any 500-page ingest, any embedding of the added books and any 500-page score. Every rule, threshold and prediction below is frozen at that commit. A later change is a dated amendment that changes no earlier rule.
- **Authority:** ClaudeBot Brief 1 for WP-7 Step 1 (`/workspace/briefs/claude-lab01-wp7/brief-1.md`, sha256 `1cb76317a196fc8b1dceccba40b88c46f75a291ce1b03accfe3bcdd7393ea954`), per Russell t1899u relayed by Mesh, Dec 17 2026 3:29 AM CT, and Russell's 5:59 AM CT switch to a Sonnet 5.5 swarm. The deviation is recorded as `WP7-DEV-1` in `deviations.md`.
- **Repo state it was written against:** branch `claude/lab01-wp7`, base `origin/main` `642d377417302898c3984c93c58e5c93c2409f08`.
- **Stop point:** Step 1 ends here. Step 2 (any 500-page ingest) does not start until Solutions Architecture has reviewed this document (section 9 lists what it is asked to accept or change).
- **Labels:** OBSERVED = read from a committed file, or computed offline from named files, or a shell command run on the Mesh computer on Dec 17 2026. INFERRED = arithmetic or reasoning from OBSERVED values. UNKNOWN = not established until Step 2 measures it. Paths are relative to `lab-01-document-assistant/` unless stated.
- **What was run for Step 1:** offline text scans, the unmodified `chunker.chunk_text` on cleaned text (a dry run: no embedding, no model, no store written), and arithmetic. No ingest, no model, no network call. No tracked file was modified while drafting; one git-ignored `lab-01-document-assistant/chunker/__pycache__/chunker.cpython-313.pyc` was created by a dry-run import of the chunker (OBSERVED: matched by `.gitignore` `__pycache__/`, so `git status --porcelain` is unaffected); the two Step 1 files were copied in afterwards (the only paths that differ from the base commit are listed in 7.3).

## 0. Scope Self-Check

Files touched by Step 1 in the repo: exactly two, `docs/engineering/wp7-preregistration.md` (new) and `docs/engineering/deviations.md` (append-only, `WP7-DEV-1`). Nothing else. Out-of-scope items are in section 9 as follow-ups.

| # | Brief item | Where covered | Status |
|---|---|---|---|
| 1a | Deterministic selection anchored by full #43, from the pinned 30-book catalog, ~150,000-200,000 words | section 1.2-1.3 | Covered. 3 books, 163,990 words (OBSERVED) |
| 1b | Exact cleaning | section 1.4 | Covered |
| 1c | Provenance: book + chapter + line ranges | section 1.5 and Appendix A (all 66 sections with line ranges) | Covered |
| 1d | Verification hashes | section 1.6 | Covered (raw, cleaned, manifest, section table) |
| 2a | PO-5: hit_rate@4 and MRR on all 76 questions, retriever c, k=4, 500-page store vs small store, Wilson CIs and effect-size intervals | section 2.1-2.4 | Covered |
| 2b | CF-3 | section 2.5 | Covered: met for sample size, not met for scale coverage or held-out status (stated, not hidden) |
| 2c | CF-4: Q17-Q20 across the full 500-page corpus; newly answerable handling | section 3 | Covered; preliminary counts for #43, #74, #2814 are OBSERVED and the preliminary verdict is INFERRED; manual second-reader pass is a Step 2 duty |
| 2d | Predictions and pass/fail/breakage criteria before seeing scores | sections 2.6-2.8 | Covered |
| 3a | A-4 measurements: ingest wall, peak RSS, disk size, p50/p95 latency, score degradation | section 4.1 and 2.7 | Covered |
| 3b | Concrete quantitative A-4 thresholds | section 4.2 (T1-T5) and 2.7 (score-degradation rules for score) | Covered |
| 3c | Can-fail check (`04-design-and-proofs.md` L352) | section 5 (one merged suite) | Covered |
| 3d | Breakage log format, incl. `"nothing broke"` | section 6 | Covered |
| 4a | Layout and write set for Step 2 | section 7.1-7.2 | Covered |
| 4b | Zero edits to the small store and WP-1..WP-6 artifacts | section 7.3 (protected set with hashes; proof method) | Covered as a Step 1 fact (OBSERVED: nothing under those paths is edited by Step 1) and a Step 2 proof obligation |
| 5 | Deviation entry `WP7-DEV-1` (append-only) | `deviations.md` | Covered |
| 6 | Commit, `pytest checker/tests`, run-end report to Principal Architect with copy to Mesh | not part of this document | Done by the committing step, not here. It is listed so it is not forgotten |
| - | WP-7 exclusions: no new pipeline pieces, no WP-8 hardening, no silent managed vector DB | section 4.3 (A-4 failure handling), section 7.4 | Respected. Nothing is descoped |
| - | Rollback invariant: scaled store in a separate directory | section 7.1, 7.5 | Covered |

No brief item was dropped or descoped. Items that cannot be settled in a docs-only step are listed in section 9 rather than decided silently.

## 1. The 500-page corpus (ER-1 scale-up; `WP7-DEV-1` extends `DEV-1`)

### 1.1 Pinned source

- Catalog `data/book_catalog.json` of `rlancaster243/gutenberg-ngram-vs-transformer` @ `5284a72478394b3eab9bf4b75eaa34336592e2cd`, sha256 `3a32d7ff9fe835a3a641c817ce8fe0b48d0c93b3369c612f9b9fffe1cf0a7110` (OBSERVED). 30 books in catalog order. #43 is idx 18.
- Cleaner: `gutenberg_experiment/data/clean.py` at the same commit.
- The catalog pins the list. The book text is a live download from gutenberg.org, so the raw sha256 values in 1.6 are the real pin. OBSERVED: the raw files were downloaded on Dec 17 2026 at about 5:59 AM CT by ClaudeBot with `wordcounts.py`, which tries `https://www.gutenberg.org/cache/epub/<id>/pg<id>.txt` first and falls back to `https://www.gutenberg.org/files/<id>/<id>-0.txt` (which URL answered for each book was not recorded, UNKNOWN). A later fetch whose raw sha256 differs is a STOP, not a silent re-clean.
- OBSERVED: the cleaned #43 reproduced from the raw download is byte-identical to the committed `tests/corpus/pg43-cleaned-full.txt` (sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a`, 141,045 bytes, 25,631 words, 2,523 lines).

### 1.2 Selection rule R1 (deterministic; no subjective choice)

1. Anchor: #43, whole book, always first.
2. Candidates: the other 29 catalog books in catalog order (the `books` array order, idx 0..29, skipping idx 18).
3. **Eligibility gate (an implementer choice, see 1.2a).** Run the committed, unmodified `chunker.chunk_text` on the cleaned text. A book is eligible only if it yields at least 10 sections (headings that start a non-empty section) and at least 95% of its cleaned words land in chunks.
4. Walk eligible candidates in catalog order. Add a book if the running total plus its cleaned words is at most 200,000. Otherwise skip it and continue. Never take a partial book or a prefix. Stop as soon as the running total reaches 150,000 or more.
5. Ties are impossible (catalog order is a strict order). If the walk ends under 150,000, the rule has failed: STOP and report, do not improvise.

**1.2a The eligibility gate is an implementer choice, not a plan or brief rule.** Reason (CF-1, `wp4-entry-and-carry-forward.md`): the chunker's heading rule (`is_heading`) is tuned to #43, and the brief bars new pipeline pieces, so the corpus has to be limited to books the unmodified chunker handles. Without the gate, the walk takes idx 0, #1342 *Pride and Prejudice* (127,360 words, total 152,991, done), but the unmodified chunker finds only 2 headings there, chunks 82.0% of its words, and skips 634 paragraphs as front matter. "Chapter" provenance for that book would be false. The two constants are the only chosen numbers: 10 is #43's own section count, and 95% is a stated cutoff. Solutions Architecture is asked to accept or change them (section 9, item 1). Changing them changes the corpus and needs a new pre-registration commit before any ingest.

### 1.3 Result (OBSERVED by running R1 offline with the unmodified chunker)

| order | Gutenberg id | title | cleaned words | lines | sections | words in chunks | chunks |
|---|---|---|---|---|---|---|---|
| 1 (anchor) | 43 | The Strange Case of Dr. Jekyll and Mr. Hyde | 25,631 | 2,523 | 10 | 99.6% | 339 |
| 2 | 74 | The Adventures of Tom Sawyer | 70,800 | 8,731 | 40 | 99.9% | 2,062 |
| 3 | 2814 | Dubliners | 67,559 | 7,824 | 16 | 99.9% | 1,675 |
| | | **total** | **163,990** | **19,078** | 66 | | **4,076** |

- Chunk counts were re-run by a second pass and match the first: 339 + 2,062 + 1,675 = **4,076 chunks**, 0 dropped, 14 front-matter paragraphs skipped (13 in #43, 1 in #2814). This is a dry run on the cleaned text; no embedding was done.
- **Scale factor S = 4,076 / 151 = 26.99** (INFERRED arithmetic on the OBSERVED count; 151 is the small store's chunk count). This replaces the earlier 13-18x estimate that assumed #43's chunk rate (339 chunks per 25,631 words) for every book. The added books chunk much finer: #74 gives 2,062 chunks for 70,800 words and #2814 gives 1,675 for 67,559. Every rule below that depends on S or on the store size N uses N = 4,076 and S = 26.99 as the planning value, and the rules themselves are written as formulas of the real `record_count`, which Step 2 reads back from the store manifest.
- **Pages:** 163,990 / 300 = 546.6; / 400 = 410.0; / 350 (midpoint) = 468.5. "About 500 pages" holds at about 328 words per page. This document uses the brief's 300-400 words per page range. (`tests/README.md` uses 500 words per page for the small excerpt; the two bases are not mixed. At 500 words per page the corpus would be 328 pages.)
- **Walk trace (OBSERVED):** idx 3 #74 eligible (40 sections), total 96,431. idx 8 #345 (161,321 words) would give 257,752 and is skipped by the cap. #2554 (203,612), #2600, #1260 (185,390) and #768 (115,945, total would be 212,376) are skipped by the cap. idx 21 #2814 (67,559) gives 163,990 and the walk stops. Eligible books skipped by the cap: 345, 2554, 2600, 1260, 768. #768 overshoots the cap by 12,376 words (212,376 - 200,000), which is a consequence of the rule and not a choice. #82 (idx 24) is eligible but never reached.
- **Eligibility of all 30 books (OBSERVED, unmodified chunker):** eligible = 43, 74, 345, 2554, 2600, 1260, 768, 2814, 82. Not eligible (section counts use the step 3 metric, headings that start a non-empty section; recomputed offline Dec 17 2026): 1342 (2 sections, 82.0% chunked), 84 (0), 2701 (1), 11 (0), 829 (2), 98 (2), 1400 (0), 1184 (6), 5200 (1, 33.7%), 135 (6), 33901 (3), 174 (2), 120 (3), 215 (0), 131 (3), 408 (0), 6133 (0), 2852 (1), 16389 (0), 514 (23 sections but 79.6% chunked), 35 (1). Of 30 books, 9 pass the gate.
- **Corpus caveats (OBSERVED unless marked):**
  - The corpus is 3 books by 3 authors. Diversity is low (a limit on what PO-5 supports).
  - **Tom Sawyer contents and illustration-list chunks.** The chunker indexes the CONTENTS list as section 2 (35 chunks, 372 words) and the ILLUSTRATIONS list as section 3 (161 chunks, 438 words): 196 of 2,062 chunks (9.5%) are list fragments. They are kept (excluding them needs a rule beyond the unmodified chunker, which the brief bars). They can act as near-miss distractors (INFERRED, not measured); Step 2 reports whether any displacing chunk comes from them.
  - **Dubliners** THE DEAD is one section of 15,605 words and 455 chunks.
  - 24 chunk texts occur more than once (62 chunks; 15 repeated texts inside #74, 7 inside #2814, 2 across both, none in #43). None of them is a gold passage. Duplicate texts do not break the store (it rejects duplicate record ids, not duplicate texts).
  - No `[Illustration` or `[Footnote` markers in any of the three. Largest paragraph: 844 words in #43 (the DEV-14 largest chunk, 1,042 tokens), 525 in #74, 399 in #2814. The other two books' token counts are UNKNOWN until Step 2; by word count they are under #43's maximum, so the 8,192-token embedder limit is not expected to trip (INFERRED).
  - Strict UTF-8 decoding succeeded for all three (the chunker reads with `errors="strict"`).

### 1.4 Cleaning (exact)

Same code path as WP-1 and `clean.py` (OBSERVED identical):

1. Decode the raw bytes as `utf-8-sig` (a leading BOM is dropped; the three raw files have none and contain CRLF).
2. `strip_gutenberg_boilerplate`: CRLF and CR to LF; cut after the first START marker and before the first END marker, exactly as `clean.strip_gutenberg_boilerplate` at the pinned commit (OBSERVED: it tries `\*\*\*\s*START OF (?:THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*` first and `\*\*\*\s*START OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*` second, both `re.I | re.S`, and the same two patterns for END; with no marker found it cuts nothing); `strip()`; collapse runs of 3 or more newlines to 2.
3. Nothing else: no unicode folding, no unwrapping of hard line wraps, no removal of title or contents blocks.
4. Write UTF-8, LF, no trailing newline. Step 2 writes with an explicit `open(path, "w", encoding="utf-8", newline="\n")` (no platform default), which gives the same bytes as the default-encoding write used for the pinned hashes on this Linux machine (INFERRED; the cleaned-hash check in 1.6 proves it before ingest).
5. Word count = `len(text.split())` (the chunker's `word_count` basis). Line count = `len(text.split("\n"))`.
6. The raw sha256 is verified before cleaning. Mismatch = STOP.

### 1.5 Provenance (DEV-10: source + section + line range)

- One cleaned file per book; one `source_id` per file (the chunker and `store/ingest.py` reject duplicate `source_id`). Files are named `pg43.txt`, `pg74.txt`, `pg2814.txt` so that the default `source_id` is `pg43`, `pg74`, `pg2814` (the default is the file name without its extension; a name like `pg43.cleaned.txt` would give `pg43.cleaned`). The file bytes are the cleaned text, so the cleaned hashes below apply to them unchanged.
- Chunk id: `{source_id}:{section:02d}:{ordinal:03d}`. Chunk ids are not pinned (CF-2); anything that must survive a rebuild is pinned on `text_sha256`.
- "Chapter" = the section number and heading detected by the unmodified chunker. Line ranges are 1-based, within each cleaned file (not within a combined corpus), and span the first chunk's first line to the last chunk's last line of the section (the heading line sits 2 lines above the first chunk, with a blank line between).
- **Appendix A lists all 66 sections** (book, section number, heading, line range, chunks, words) as OBSERVED from the unmodified chunker. Step 2 regenerates the table as `wp7/corpus/section-table.tsv`; its expected sha256 is in 1.6. #43 chapters 1-5 are lines 29-984 (consistent with the excerpt in `tests/README.md`, which starts at the heading at line 27).

### 1.6 Verification hashes (OBSERVED)

Raw files downloaded Dec 17 2026, about 5:59 AM CT (see 1.1); a later raw hash that differs from this table is a STOP, and the date is the first clue for diagnosing it.

| id | raw sha256 | cleaned sha256 | raw bytes | cleaned bytes |
|---|---|---|---|---|
| 43 | `b43448a88391591f9cf82b25553df00faf47a2752a873185fcdd1156eebdb990` | `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a` | 163,495 | 141,045 |
| 74 | `74d77384b123a6360db9ab58463cff8b38df8525fbdc6000c81ee388e1f3cf10` | `2916861ef4ef54817daf06703575026ed69888dd9925cdef674515819c5ccaa8` | 434,357 | 405,472 |
| 2814 | `6be7d8400ac2549459307d1c1a20a25c86a736984269d3e9d989c817814be60c` | `f1d4b190b758c9cd0570f3d739d69f387607bb0bb5f9026d4ae48a4df8950749` | 405,706 | 377,955 |

- **Corpus manifest hash.** A UTF-8 text manifest, one line per book in selection order: `<gutenberg_id>\t<raw_sha256>\t<cleaned_sha256>\t<cleaned_words>\t<cleaned_lines>\n`. Corpus hash = sha256 of that manifest = `b87fc57ca7ae19994ad6651557ac953cfcd84536e9f1b6586ef04e3b08432129` (OBSERVED by the first drafting pass; word total 163,990 recomputed from the cleaned files).
- **Section table hash.** Tab-separated lines `<id>\t<section>\t<title>\t<first_line>\t<last_line>\t<chunks>\t<words>\n` for all 66 sections, in book order then section order. sha256 = `64cacaa144599fd57d30e77805c1078e9ff718bfa5f2338e1b5b38ca13c6fde6` (OBSERVED, computed in the assembly pass from the unmodified chunker; Appendix A prints the same rows).
- Step 2 checks, before ingest: the three raw hashes, the three cleaned hashes, the manifest hash, the section-table hash, and that cleaned #43 equals `tests/corpus/pg43-cleaned-full.txt`. Any mismatch is a STOP and a `corpus` breakage entry.
- The cleaned hashes pin the cleaner output on this machine (Linux, `utf-8-sig` decode, and a default-encoding write that equals the explicit `encoding="utf-8", newline="\n"` write of 1.4 step 4 on this machine). That is why the raw hashes are verified first.

### 1.7 Gold coverage of the new corpus (OBSERVED offline dry run)

For all 76 answerable questions, the sha256 of `gold_passage.text` matches exactly one chunk `text_sha256` in the 4,076-chunk dry run. All 151 small-store chunk texts also match exactly one chunk each. This is a pre-check of gate G1 (section 2.2); the gate is still run on the real store.

## 2. Measurement plan: PO-5, CF-3 (benchmark side)

### 2.1 What is held fixed

- **Retriever:** c = reciprocal-rank fusion (constant 60) of the dense jina-v2-small-en ranking and BM25 (`candidates/fusion.py`, `RrfRetriever`; `candidates/lexical.py`, `Bm25Retriever`), on the WP-2 paragraph chunks. k = 4, display_k = 20, query text exactly as in the test files, no prefix, gold matched by `text_sha256` (never by chunk id, CF-2), HIT = gold in the top 4, MRR@4 counts 0 beyond rank 4, ties as in `candidates/fusion.py` (fused score, then raw dense cosine, then chunk id). **Query vectors:** after G2 has passed, every scoring pass (the G0 replay, the small-store and scaled scoring passes, B1(b), B2, B3) uses `RecordedQueryEmbedder` over `a.seen-query-vectors.jsonl` and `c.fresh-query-vectors.jsonl`, so scores are reproducible offline and do not depend on the model; only the latency passes (4.1), G2 and the T5 re-embedding sample use the live embedder. Those two files hold only the 76 answerable questions (46 + 30 lines, OBSERVED); `RecordedQueryEmbedder.embed` raises `RetrieverError` for any text it has not recorded (`retriever/retriever.py` L441-443). The CF-4 Step D pass (3.2) therefore uses a third recorded file, `retriever/output/pg43-chapters-1-5.query-vectors.jsonl` (20 lines, Q01-Q20, OBSERVED: the question texts of Q17-Q20 match `tests/test-set.json`), also under G2.
- **Why "c on paragraph chunks":** c won WP-4c step 4 (35/46) but failed the fresh-set line in step 5 (19/30 against 23/30; `candidates/output/step5/step5.tally.txt`, outcome row 3), and WP-2b ended "Mixed, no adoption" (`docs/engineering/lab01-wp2b-results.md`). So c is a selection winner, not a passer. It is used as committed and nothing is tuned (no WP-8 work).
- **Benchmark:** the 76 answerable questions, Q01-Q16 (`tests/test-set.json`), H01-H30 (`tests/test-set-heldout.json`), F01-F30 (`tests/test-set-fresh.json`). Q17-Q20 are four additional unanswerable questions in `tests/test-set.json`; the whole benchmark is therefore 80 questions of which 76 are scored. The denominator for hit_rate@4 and MRR is **76**. Q17-Q20 are never scored here (`wp4-measurement-protocol.md` item 9). The three test files are read-only and their sha256 are checked before scoring: `5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4`, `9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad`, `f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465` (OBSERVED).

### 2.2 Gates before any score is interpreted (a gate failure is a STOP and a breakage entry, not a miss)

- **G0 baseline parity.** The scale harness, run read-only on the small store, must reproduce 54/76 hits and MRR@4 75/152 with every per-question gold rank **and the full ranking id list of every question (the committed `ranking` arrays, top 4 and, where committed, top 20)** equal to the committed results (scores within 1e-4, CF-7). The full lists are compared because B3's small-store value (4 of 76) depends on which other questions' golds sit in each top 4, which equal gold ranks alone do not guarantee. This freezes the baseline integers used in 2.7 and 5.
- **G1 gold uniqueness.** For all 76 questions, the sha256 of `gold_passage.text` must match exactly one chunk in the 500-page store (the protocol rule for 0 or more than 1 matches; a duplicate in a second book counts as more than 1).
- **G2 query-vector parity.** Re-embedded query vectors must have cosine at least 0.99999 with the committed vectors (`candidates/output/step4/a.seen-query-vectors.jsonl`, `candidates/output/step5/c.fresh-query-vectors.jsonl`) and, for the 4 questions Q17-Q20 that those two files lack, with the Q17-Q20 vectors of `retriever/output/pg43-chapters-1-5.query-vectors.jsonl` (the file Step D replays, 3.2).
- **G3 CF-1 check.** `chunker.is_heading` behaviour is re-checked on every added book before it is chunked (the section counts in 1.3 are the expected values), and chunk-size outliers are reported (max words in Step 2 step 1, which needs no model; the count over the 8,192-token embedder limit needs the embedder's tokenizer, so it is taken at ingest, where `check_token_limits` makes exit 4 catch it).
- **G4 inputs unchanged.** The three test-file hashes, the small store (`records.jsonl` `eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1`, `manifest.json` `8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62`) and the corpus hashes in 1.6 equal their pinned values.

### 2.3 Small-store baseline (OBSERVED, recomputed from the committed result files)

From `candidates/output/step4/c.seen-results.json` (sha256 `ab9d27653a2977a5568749fc6e85c1335053b3c0d2bb79bd4c5f91ff8e670e77`) and `candidates/output/step5/c.fresh-results.json` (sha256 `706a35aa2935fb48e903c48510f1e967d3baeaf10fbefe630a229a30709a18e1`), both on the 151-chunk WP-3 store. MRR@4 is the mean of 1/gold_rank for hits and 0 for misses. Wilson: z = 1.959964, no continuity correction (the `wp6-record.md` convention). Cross-checks with the committed tallies: seen-46 35/46 and 49/92 = 0.532608696; fresh 19/30 and 13/30 = 0.433333333.

| Subset | n | hits@4 | hit_rate@4 | Wilson 95% | MRR@4 (exact) | MRR@4 |
|---|---|---|---|---|---|---|
| Q01-Q16 | 16 | 12 | 0.7500 | [0.505, 0.898] | 49/96 | 0.5104 |
| H01-H30 | 30 | 23 | 0.7667 | [0.591, 0.882] | 49/90 | 0.5444 |
| F01-F30 | 30 | 19 | 0.6333 | [0.455, 0.781] | 13/30 | 0.4333 |
| seen-46 (Q+H) | 46 | 35 | 0.7609 | [0.621, 0.861] | 49/92 | 0.5326 |
| **all 76** | 76 | **54** | **0.7105** | **[0.600, 0.800]** | **75/152** | **0.4934** |

- Gold rank distribution of c on all 76: rank 1 = 27, rank 2 = 12, rank 3 = 9, rank 4 = 6, miss = 22 (27 + 6 + 3 + 1.5 = 37.5; 37.5/76 = 0.4934). The 15 hits at rank 3-4 are the most exposed to dilution.
- The small store is already below the 75% line of DEV-9 (54/76 = 71.1%), so an absolute 75% bar would fail the small store too. No absolute bar is used for PO-5; the criteria are relative to the small store. **DEV-9 revisit clause (`deviations.md` L62):** DEV-9 says the 75% ER-3 bar "is still revisited at WP-7 scale-up". WP-7 sets no new ER-3 bar and does not settle that revisit: the score classes of 2.7 are relative to the small store only, and the revisit is raised as an open decision in section 9, item 12.
- The pooled 76 is descriptive. WP-4c reported the fresh set "on its own and never pooled with the seen set" (`lab01-wp4c-results.md`); the brief asks for the pooled figure, so pooled and per-subset are reported side by side and no decision rests on the pooled number alone.
- INFERRED: all intervals treat questions as independent. Golds share chapters and neighbouring paragraphs, so true uncertainty is somewhat wider. The record says so and does not widen the intervals ad hoc.

### 2.4 Re-run, reporting and effect-size intervals

**Per store and subset (five subsets as in 2.3):** hits/n, hit_rate@4, Wilson 95% interval, MRR@4, the gold rank per question, and for each question that fell out of the top 4, the displacing chunks (book, chunk id).

**Difference (large minus small; negative = degradation), defined exactly:**
- Pairing: the same 76 questions on both stores. For question i, s_i and l_i are HIT indicators (small, large) and rs_i and rl_i are reciprocal ranks (0 when not in the top 4).
- **Primary: paired percentile bootstrap over questions.** Delta_hit = mean(l_i) - mean(s_i), Delta_MRR = mean(rl_i) - mean(rs_i). Resample the question indices with replacement B = 10,000 times with `random.Random(70001)` (standard library; indices drawn with `randrange(n)` in order, replicates in order; the same resample serves hits and MRR; each subset is resampled within itself, and the generator is re-seeded with `random.Random(70001)` at the start of every subset, in the table order Q01-Q16, H01-H30, F01-F30, seen-46, all 76, so each interval is reproducible on its own). Sort the replicate values; the 95% interval is the values at 0-based indices 250 and 9749. Report the point estimate and interval for each subset and for all 76.
- **Descriptive exact test:** b = HIT on small and MISS on large (lost), c = MISS on small and HIT on large (gained). Report b, c and the two-sided exact McNemar p = min(1, 2 P[X <= min(b,c)]), X ~ Bin(b+c, 0.5). A number, not a gate.
- **Conservative secondary:** Newcombe-Wilson (unpaired) interval on the hit rates, endpoints as in `wp6-record.md` L146, from the Wilson bounds above. It ignores pairing and is wider than the primary. If primary and secondary disagree on whether zero is inside the interval, report both and write "can't tell".

**Side-by-side table (small-store columns OBSERVED; large-store columns are blank until the run):**

| Subset | n | Small hits (rate) [Wilson] | Large hits (rate) [Wilson] | Delta_hit [paired bootstrap 95%] | b / c / McNemar p | Small MRR@4 | Large MRR@4 | Delta_MRR [95%] |
|---|---|---|---|---|---|---|---|---|
| Q01-Q16 | 16 | 12 (0.750) [0.505, 0.898] | _ | _ | _ | 0.5104 | _ | _ |
| H01-H30 | 30 | 23 (0.767) [0.591, 0.882] | _ | _ | _ | 0.5444 | _ | _ |
| F01-F30 | 30 | 19 (0.633) [0.455, 0.781] | _ | _ | _ | 0.4333 | _ | _ |
| seen-46 | 46 | 35 (0.761) [0.621, 0.861] | _ | _ | _ | 0.5326 | _ | _ |
| **all 76** | 76 | 54 (0.711) [0.600, 0.800] | _ | _ | _ | 0.4934 | _ | _ |

**What this measures (INFERRED; the record repeats it).** All 76 golds sit in #43 chapters 1-5, the same text as the small store. The re-run therefore measures **dilution**: 4,076 candidate chunks against 151 (27x), including #43 chapters 6-10 as in-book hard distractors and 3,737 chunks from two other books. It does not measure **coverage** of new content: no question has a gold in an added book or in #43 chapters 6-10. BM25 statistics (IDF, average length) change with the corpus, so c's scores are not a monotone function of the small-store scores; a few misses can become hits, and that is allowed and predicted below.

### 2.5 CF-3 (grow the gold set before WP-7)

`wp4-entry-and-carry-forward.md` CF-3: "grow the gold set before WP-7. The 95% interval on 12/16 is about 48% to 93%, so 16 questions cannot separate a pass from a fail with confidence."

- **Met for sample size (OBSERVED):** the answerable set grew from 16 to 76 (H01-H30 in WP-4b, F01-F30 in WP-4c). The pooled Wilson interval narrowed from [0.505, 0.898] (12/16, width 0.39; the CF text's "about 48% to 93%" likely used a different interval, and neither is relied on) to [0.600, 0.800] (54/76, width 0.20).
- **Not met for scale coverage:** no question is anchored outside #43 chapters 1-5 (see 2.4).
- **Not met for held-out status:** WP-2b's amendment states that "every set has now shaped M = 50" and treats the fresh set as a kill line (`wp2b-preregistration.md` section 10). The 76 are a **fixed regression benchmark, not a held-out test**. No wording below says "confirms".
- **The subsets differ** and are not interchangeable: fresh golds are shorter (median 33.5 words against 93.0 for seen-46) and have no chapter-3 question (6/9/0/6/9 by chapter; `step5.tally.txt`). c scored 76.1% on seen-46 and 63.3% on fresh, and WP-4c says the data cannot separate selection optimism from the different mix.
- **Decision (benchmark untouched):** WP-7 does not add, drop, edit or re-split any question. CF-3 is recorded as "met for sample size, not met for scale coverage and seen/unseen separation". A coverage set (golds in the added books and in #43 chapters 6-10) is a follow-up needing its own work packet (section 9, item 6).
- Any WP-7 verdict is a smoke gate, not a quality estimate (as `wp5-preregistration.md` L306 says of its own bars).

### 2.6 Pre-registered predictions (written from the small-store numbers; no 500-page score exists)

Basis (INFERRED): about 27x more chunks (N = 4,076), nearly all from other novels; c already misses 22 of 76; its 15 hits at rank 3-4 are the most exposed. No prior measurement of c at scale exists in the repo (UNKNOWN beyond that). The points and bands below were set with a 16-21x dilution in mind (an earlier draft's estimate of 2,400-3,200 chunks, distinct from the 13-18x of section 1.3 that came from another draft). They are kept unchanged at 27x and not tightened, because the bands are judgment calls and wide, and the direction of the correction (more dilution) is toward the lower half of each band. Bands are 80% ranges judged plausible by the author (not computed). Each prediction is scored HELD or DID NOT HOLD. A prediction failing is a finding, not a failure of WP-7.

| # | Prediction | Point | Band / rule |
|---|---|---|---|
| P1 | all-76 hits@4 | 46/76 (0.605) | 40-52 |
| P2 | Q01-Q16 hits | 10/16 | 8-12 |
| P3 | H01-H30 hits | 20/30 | 16-23 |
| P4 | F01-F30 hits | 16/30 | 12-19 |
| P5 | all-76 MRR@4 | 0.41 | 0.34-0.47 |
| P6 | hits do not increase: large-store hits <= 54 and gains (c) <= 3 | - | rule |
| P7 | at least 60% of lost questions (b) were rank 3 or 4 on the small store (vacuously HELD if b = 0) | - | rule |
| P8 | at least 23 of the 27 rank-1 hits stay in the top 4 | - | rule |
| P9 | the paired bootstrap 95% interval for Delta_hit (all 76) has an upper bound below 0 | point -0.105 (-8 hits) | rule. Borderline by arithmetic (INFERRED): with b = 10, c = 2 the interval is about -0.105 +/- 0.086 |
| P10 | at least half of the displacing chunks (for each lost question, the chunks ranked above the gold in the large-store top 4, pooled over the lost questions) come from #43 chapters 6-10 or from other books, not from chapters 1-5 (vacuously HELD if no chunk is displaced, that is no gold left the top 4) | - | rule |
| P11 | Q17-Q20 are all still UNANSWERABLE after the manual read (section 3) | - | rule |

(An earlier draft had a P12 about Jane Eyre appearing in Q17's top 4. It is void: Jane Eyre is not in the selected corpus; see 3.3.)

### 2.7 Score-degradation rule set (one rule set; also used by the A-4 section)

Let h_s = 54 and M_s = 0.4934 be the small-store values (frozen by gate G0, so the integers are fixed). Let x = large-store hits and M = large-store MRR@4, both on all 76. The class is decided on all 76; subsets are reported but do not change the class. If one subset moves against the rest (for example fresh drops by more than 10 points while Q and H hold), that is stated as a finding.

**Precedence (one class per run, evaluated top-down; the first row whose rule is true is the class).** The rules below are written to be read in this order, so a result that satisfies two rows takes the higher row. Equivalently the classes are disjoint: SUSPICIOUS GAIN = x >= 57; COLLAPSE = x <= 56 and (x <= 37 or M < 0.30); DEGRADED = not the two above and (x <= 48 or M < 0.44); HOLDS = 49 <= x <= 56 and M >= 0.44. Every x from 0 to 76 and every M falls into exactly one class. `check-thresholds` implements this order and the B5 cases in section 5 are full (x, M) pairs.

| Order | Class | Rule | Obligation |
|---|---|---|---|
| 1 | **SUSPICIOUS GAIN** | x >= h_s + 3 (x >= 57), whatever M is | Treated as a harness defect until shown otherwise (gold leakage, wrong store, duplicate golds); the can-fail suite (section 5) is re-checked; the PO-5 can-fail clause applies |
| 2 | **COLLAPSE** | not row 1, and (x <= 37 (below 50%, a drop of 17 hits or more) or M < 0.30) | As DEGRADED. A collapse with no named cause is the **falsifying observation of PO-5** ("scores collapse with no named cause"). A collapse with a named cause is logged as a breakage and the fix is applied under the WP-7 rules (fix the break, not the symptom), with the first run's number kept in the record |
| 3 | **DEGRADED** | not rows 1-2, and (x <= 48 or M < 0.44) | A breakage entry (section 6) for each lost question, or one entry per shared named cause listing its questions: displacing chunks (book, chunk id), gold rank in the top 20 (`gold_rank_display`), T5 status, and a stated cause |
| 4 | **HOLDS** | not rows 1-3, that is 49 <= x <= 56 and M >= 0.44 | Report the numbers and the lost/gained questions |

- This replaces the earlier drafts' separate "T6 watch" (x < 27, or a drop of more than 20 percentage points). Both triggers sit inside COLLAPSE or DEGRADED here, so there is one rule set and no gap between two sets.
- **A score drop is not by itself an A-4 failure.** The store does an exact linear scan with no approximate index (`retriever/retriever.py` `_raw_cosines`), so a drop comes from distractors or a defect, never from index approximation. A score drop whose named cause is a store fidelity failure is also an A-4 failure, through T5 (section 4.2).
- None of these classes is a pass against ER-3's 75% (the small store is at 71.1%); WP-7 sets no new ER-3 bar (DEV-9 revisit clause, 2.3; section 9, item 12). A DEGRADED or COLLAPSE result that is named and explained is a valid PO-5 outcome: "the system still measures, and degradation is X with cause Y".

### 2.8 PO-5 verdict and pass/fail/breakage criteria

- **Run valid** = gates G0-G4 pass, the can-fail suite (section 5) is `AS_EXPECTED` on every row, and no SUSPICIOUS GAIN is left with an unnamed cause. If not, no score is interpreted, a breakage is logged, and the harness is re-examined; the run is not reported as PO-5 evidence until the suite is re-run and passes.
- **PO-5 SUPPORTED:** run valid, every break named (section 6), and the class is HOLDS or DEGRADED (with named causes) or COLLAPSE with a named cause that has been fixed or classified.
- **SUSPICIOUS GAIN** has a verdict too: once the can-fail suite is re-checked and the gain is traced to a named, non-defect cause (for example BM25 statistics shifting previous misses into hits), it counts as SUPPORTED with a breakage entry of class EXPLAINED-NOT-A-DEFECT. A SUSPICIOUS GAIN traced to a named defect is a FIXED breakage: the run is invalid, the defect is fixed under section 6, the run is repeated after the fix and both numbers are recorded (as for COLLAPSE). If the cause cannot be named, the run is **invalid** (section 2.8 first bullet) and, if the cause stays `UNDIAGNOSED`, PO-5 is FALSIFIED by the rule below.
- **PO-5 FALSIFIED:** a COLLAPSE with no named cause, an unexplained SUSPICIOUS GAIN, a DEGRADED result with any `UNDIAGNOSED` entry (FALSIFIED (UNDIAGNOSED)), or any breakage entry, at any stage (section 6: corpus, chunk, ingest, store, load, retrieve, score, harness, can-fail), marked `UNDIAGNOSED`, whatever the score class. A run whose class is HOLDS and that has an `UNDIAGNOSED` entry is therefore FALSIFIED (UNDIAGNOSED), not SUPPORTED.
- **A-4 FAIL and the PO-5 verdict.** An A-4 FAIL (4.3) is a named breakage (class A4-FAIL) and does not by itself change the PO-5 verdict; the verdict follows the bullets above. The record reports both the PO-5 verdict and the A-4 outcome (which reopens the store choice, 4.3).
- **Reporting rule:** PO-5 expects hit_rate@4 and MRR re-reported with the method (WP-7 field 9: "scores reported without the method" is a material threshold). The record states the method, the gates, the intervals and the class.
- The predictions in 2.6 do not decide the verdict; they are calibration on record.

## 3. CF-4: do Q17-Q20 stay unanswerable across the whole 500-page corpus?

### 3.1 What CF-4 asks, and what changed since it was written

CF-4 (`wp4-entry-and-carry-forward.md`): "in WP-7 Q17, Q19 and Q20 may become answerable from later chapters. The gold set and the 16-question count must be redone before WP-7 measures."

- **The "later chapters of #43" half was handled in WP-1 rework (OBSERVED).** `tests/audit/unanswerable-audit.md` carries a SUPERSEDED note: the first drafts were answered later in the book, and Q17, Q19 and Q20 were replaced. The current questions are Poole's first name (Dr. Jekyll's servant), the year of the Carew murder (Q18), Inspector Newcomen's first name and the first name of Guest, Utterson's clerk. Each has `absence_scope: "full_book"` in `tests/test-set.json`, and `tests/harness/verify_test_set.py` checks absence over the whole cleaned #43 (`tests/corpus/pg43-cleaned-full.txt`). What remains open is the **added books**.
- The 16-question count was redone by CF-3 (section 2.5): 76 answerable questions.

### 3.2 Procedure (Step 2 runs this on the ingested files; offline text scan, no model)

Run over every book in the corpus (#43, #74, #2814), using the same cleaned files that are ingested (cleaned sha256 recorded):

- **Step A, automated scan.** For each book and each of Q17-Q20: (1) every `absence_regex` of the committed question, matched with `re.I`; (2) every `absence_terms` entry (none today); (3) the `absence_surname_check`, reusing only the flagging rule of `check_absence` (whole-word, case-sensitive occurrences; flags a preceding whitespace-delimited token that fully matches `[A-Z][a-z]+` and is not in the allowed list). The "surname occurs at least once" assertion of `check_absence` (`tests/harness/verify_test_set.py` L204-224, "vacuous" otherwise) is **not** reused for the added books: 0 occurrences of Poole, Newcomen or Guest in #74 or #2814 is the expected clean result, not a failure (3.3). The unmodified `verify_test_set.py` is still run on #43 (Step C), where the occurrence assertion holds; (4) an **entity-anchor scan** (added because the committed regexes are book-scoped): case-insensitive whole-word counts of `Poole`, `Carew`, `Newcomen`, `Guest`, `Jekyll`, `Hyde`, `Utterson`, `Lanyon`, `Scotland Yard`. **Multi-word anchors are whitespace-tolerant:** the cleaning keeps hard line wraps (1.4 step 3), so `Scotland Yard` is counted with the pattern `Scotland\s+Yard` (case-insensitive, whole-word, matching across a newline); a literal single-space match misses wrapped occurrences (as at #43 cleaned lines 759-760). The single-word anchors are unaffected. **Q18's committed regex (any year 1500-1999) is a #43-only check:** any other novel contains years. For the added books it is run and its hits are read, but the cross-corpus verdict for Q18 rests on the `Carew` anchor plus the manual read.
- **Step B, manual read.** Every regex hit, flagged surname occurrence and anchor occurrence outside #43 is read in context (at least 2 paragraphs either side). Record per hit: book, line, text, and one of: **SAME-ENTITY-ANSWER** (the passage lets a reader answer the question as asked, for the same person or event), **DIFFERENT-ENTITY** (same word, another person, event or sense), **NOISE** (the pattern matched something that is not the entity). Two independent readers if available (not the scan's author); if only one, say so in the record as a limitation. A reader disagreement is AMBIGUOUS and handled as newly answerable (3.4).
- **Step C, verdict.** STILL UNANSWERABLE for a question if there are zero SAME-ENTITY-ANSWER hits across the corpus; otherwise NEWLY ANSWERABLE (or AMBIGUOUS). Re-run `tests/harness/verify_test_set.py` unchanged for #43.
- **Step D, recorded exposure (not scored).** For Q17-Q20 on the 500-page store, record the top 4 (book, chunk id) from c, as WP-4 did, using `RecordedQueryEmbedder` over `retriever/output/pg43-chapters-1-5.query-vectors.jsonl` (the only committed file holding Q17-Q20 vectors; its Q17-Q20 vectors are covered by G2, 2.2), so the output is reproducible offline. Flag any top-4 chunk from another book that contains an anchor name, and note whether any comes from Tom Sawyer's CONTENTS or ILLUSTRATIONS sections. Informational for WP-5/6; not part of hit_rate@4 or MRR.
- The scan outputs (counts per book per question and every flagged line number) are committed with the WP-7 record.

### 3.3 Preliminary result for the SELECTED books (OBSERVED, offline text scan of the three cleaned files produced by 1.4. These are working copies outside the repo, and their sha256 equal the cleaned hashes in 1.6. Step 2 repeats the scan on `wp7/corpus/`; Step A only plus the lines named; not the required Step B manual read)

Counts are whole-word. "Regex" = the committed regexes of the question with `re.I`.

| Check | #43 | #74 Tom Sawyer | #2814 Dubliners |
|---|---|---|---|
| Q17 regex (initial or hyphen + Poole) | 0 | 0 | 0 |
| `Poole` (any case): occurrences / surname-check flags | 61 / 0 | 0 / 0 | 0 / 0 |
| Q18 regex (year 1500-1999) | 0 | 1 | 2 |
| `Carew` | 5 | 0 | 0 |
| Q19 regex | 0 | 0 | 0 |
| `Newcomen`: occurrences / flags | 1 / 0 | 0 / 0 | 0 / 0 |
| Q20 regex | 0 | 0 | 0 |
| capitalised `Guest`: occurrences / flags | 9 / 0 | 0 / 0 | 0 / 0 |
| lowercase `guest` (noun, count only) | 1 | 0 | 3 |
| `Guest` by the Step A (4) metric (case-insensitive, any case): occurrences | 10 | 0 | 3 |
| `Jekyll`, `Hyde`, `Utterson`, `Lanyon`, `Scotland Yard` | 102, 101, 131, 35, 1 (line-wrapped "Scotland⏎Yard", cleaned lines 759-760; counted with `Scotland\s+Yard`) | 0, 0, 0, 0, 0 | 0, 0, 0, 0, 0 |

- #43 matches the committed audits (`tests/audit/q17-poole-absence-audit.md`: 61 occurrences, all exact "Poole").
- The three added-book Q18 regex hits were read: #74 line 442 `HARTFORD, 1876.` (the preface's place and date) and #2814 line 135 `July 1st, 1895` and line 4320 `6_th October_ 1891`. All NOISE: years in unrelated text. #43 itself has 0 year matches, and the only `Carew` in the selected corpus is in #43.
- The lowercase `guest` hits (3 in Dubliners, 1 in #43) were counted but not read in Step 1; a lowercase noun cannot be the surname, so they cannot answer Q20. Under the Step A (4) metric (any case) the 3 Dubliners hits are `Guest` anchor occurrences outside #43, so Step B must read all 3 (expected: lowercase nouns, hence NOISE or DIFFERENT-ENTITY).
- **Preliminary verdict (INFERRED from the counts above):** Q17, Q18, Q19 and Q20 all look STILL UNANSWERABLE across the selected corpus. Neither added book contains any of the nine anchor names of Step A (4) in a form that can answer a question, subject to the Step B read: no `Poole`, `Carew`, `Newcomen`, `Jekyll`, `Hyde`, `Utterson`, `Lanyon` or `Scotland Yard`, and `Guest` only as the lowercase noun `guest` (3 in #2814). The scan covered those nine anchors only; it did not cover other character names of #43. **OBSERVED context (whole-word, case-sensitive grep of the cleaned files, notes dir):** #43 first names occur in the added books as different entities: `Gabriel` (Gabriel John Utterson, #43 L1620) 158 times in #2814 and 0 in #74; `Edward` 3 in #2814; `Henry` 2 in #2814; `Richard` (Richard Enfield) 2 in #74 and 1 in #2814. They are not answers to Q17-Q20, but bare first names can give small BM25 overlaps with questions whose text contains them: "Edward" in Q08, Q16, F23 and F24, and "Henry" in Q09 (OBSERVED in the question text of the three test-set files). For Q02 and H05 the question text contains none of Henry, Edward, Richard or Gabriel; "Richard" (Enfield) occurs only in their gold passage, so a chunk containing "Richard" can compete there only through dense similarity to gold-like text, not through BM25 query terms. They are context for P10 and the displacing-chunk analysis.
- **Hazard that does not arise:** a scan of all 30 catalog books (OBSERVED) found that `Poole` appears in two other catalog books: Jane Eyre #1260 (Grace Poole, 32 occurrences, a different character) and The Picture of Dorian Gray #174 (young Lord Poole, 1 occurrence). With either in the corpus, Q17 would have a tempting, grounded, wrong answer ("Grace") with a real citation, and the committed surname check would flag it and need a manual verdict. Neither book is selected (#1260 is eligible but skipped by the 200,000 cap; #174 is not eligible), so the hazard is absent from this corpus. It matters if Solutions Architecture changes the selection (section 9, item 2).
- Limits: one scanner, no second reader, and only the hits named above were read. Do not treat this as the manual read the procedure requires.

### 3.4 If a question is found NEWLY ANSWERABLE or AMBIGUOUS in Step 2

1. **Benchmark files unchanged.** No gold is invented, no question is edited, removed or relabelled in `tests/*.json`. A gold written after seeing the corpus is exactly the retrofit this pre-registration exists to prevent, and `verify_test_set.py` pins the files.
2. The question is flagged in the WP-7 record as `CF-4: ANSWERABLE-IN-500` (or `AMBIGUOUS`) with book, line and quoted text.
3. It is excluded from every refusal-related figure of the 500-page run and reported on its own line; refusal denominators are shown both ways (for example "4 of 4 refused" and "3 of 3 excluding Q##"). PO-5 never scores Q17-Q20, so hit_rate@4, MRR and the denominator 76 are unaffected, and **no change of denominator needs deciding in WP-7**.
4. A correct answer to a newly answerable question must not count as a failure to refuse in later WP-5/6 re-runs on the 500-page store. That rule goes to Mesh as a follow-up; WP-7 only records the status.
5. If any of Q17-Q20 is newly answerable, CF-4's second sentence (redo the gold set) is declared **not done** in WP-7 and listed as a follow-up, not done silently.
6. DIFFERENT-ENTITY hits (such as a Grace Poole) do not make a question answerable. They are recorded as a "plausible wrong source" with book and line, and as an exposure note for WP-5/6.

## 4. A-4 scale-limit checks

### 4.1 What A-4 says; what is measured

A-4 (`02-decisions.md`): "a file-backed store is enough for 500 pages at lab scale", label INFERRED, tested in the WP-7 scale run. If A-4 fails, "the store choice reopens at WP-7 and a managed vector DB becomes an option then, as a new decision — not built silently" (`02-decisions.md`, A-4 Risk; WP-7 field 6 words it: "the store choice reopens as a new decision; a managed vector DB becomes an option then — not built silently").

**Machine (OBSERVED, shell, Dec 17 2026):** 8 CPUs, 16,002 MiB RAM, 0 swap, 77 GB free on `/workspace`. No swap means a process out of RAM is killed, not slowed, so an RSS ceiling is a hard-failure guard. Embedding stays CPU-only with intra-op 1, inter-op 1 and batch 1 threads as in every earlier run (`embedder/embedder.py`); the harness reads the settings back into its log and refuses to run if they differ. There is no `/usr/bin/time`, so RSS comes from Python `resource.getrusage` (`RUSAGE_SELF` and `RUSAGE_CHILDREN`, the precedent in `candidates/run_wp2b.py` L160-161) and `os.wait4` for the single ingest child (`os.wait4` has no precedent in the repo; it is used only because it returns that child's own rusage).

| Quantity | Tool and field | Process boundary | Repetitions |
|---|---|---|---|
| Ingest wall time | `scale_harness.py ingest` runs `store/ingest.py` (unchanged, repo root as cwd, venv Python) as **one child process**; `time.monotonic()` from before the spawn to after the child exits, field `ingest.wall_seconds`; the child's `SUMMARY:` line verbatim in `ingest.summary` | the child is the only embedding process; no concurrent child | **1 scored ingest**; a second ingest into the scratch path `wp7/output/canfail/rebuild.store` (allowed by the guard, 7.2) is run once as the byte-identity check (`ingest.rebuild_identical`), not timed for the threshold |
| Peak RSS (ingest) | `os.wait4(pid)` rusage of that child, `ru_maxrss * 1024`, `ingest.peak_rss_bytes`; the harness's own RSS is logged separately as `harness.peak_rss_bytes` and never substituted | same single child | same |
| Peak RSS (query) | `resource.getrusage(RUSAGE_SELF).ru_maxrss * 1024` at the end of the query process, `query.peak_rss_bytes` | separate fresh process from ingest | one process per store |
| Store load time | wall of `store.read_store` + `Bm25Retriever(records)` + `Retriever(records, ...)` construction, `query.load_seconds` | in the query process, before any query | once per store, fresh process (cold file cache not forced; `loadavg` and `MemAvailable` logged beforehand) |
| On-disk size | `os.stat().st_size` of `records.jsonl` and `manifest.json`, `store.records_bytes`, `store.manifest_bytes`, `store.total_bytes`, `store.bytes_per_record` = total / `record_count` | n/a | once, after ingest |
| Query latency p50/p95 | `time.perf_counter_ns()` around `retriever_c.retrieve(question, 4)` for each of the 76 questions (a separate timed call; scoring is a different, untimed call) with the live local embedder (so it includes query embedding); `query.latency_ms.{p50,p95,min,max,n}`; also `embed_p50` and `retrieve_only_p50` (replaying recorded vectors, no model) | the query process | 1 untimed warm-up pass, then **5 timed passes** of all 76 questions = **380 samples** per store; p50 and p95 by nearest rank on the 380 sorted samples |
| Score and degradation | `eval/heldout.evaluate_set(..., k=4, display_k=20)` with retriever c on Q01-Q16, H01-H30, F01-F30 (`evaluate_set` raises on an unanswerable question, `eval/heldout.py` L259, so `tests/test-set.json` is not passed whole: the seen-46 set comes from `candidates.seen_set.load_seen_set`, which drops Q17-Q20, and the fresh set is passed as is); `scores.{small,scaled}`, `scores.delta` with per-question `gained` and `lost` | the query process | the scoring pass is a separate untimed pass (`evaluate_set` calls `retrieve(q, 20)` for display_k = 20, which is not the timed `retrieve(q, 4)` call); the five timed passes (live vectors) assert that their ordered top-4 ids equal the top 4 of the recorded-vector scoring pass under the CF-7 rule (`wp4-measurement-protocol.md` L40: the ranking of the top 4 must be the same; scores may differ by up to 1e-4). A mismatch is a breakage-log entry with threshold `G2` (query-vector drift), not a silent pass |
| Small-store baseline | the **same** script, same session and settings, run read-only on `store/output/pg43-chapters-1-5.store`; output goes to the new directory. The small-store **latency and RSS pass** is run in Step 2 step 4 immediately before the scaled query run (section 8), so that both T4 p50 values come from the same machine state; G0 and G2 on the small store run earlier (section 8, step 2) | separate process | same |

Small-store figures already in the repo (OBSERVED): 151 records; `records.jsonl` 1,236,871 B; `manifest.json` 694 B; total 1,237,565 B; 8,196 B per record (INFERRED division); ingest 6.0 s wall (two runs, `docs/engineering/returns/evidence/wp3-ingest-run.txt`; that the wall time includes model load is INFERRED, since the log records only "6.0 s wall" for the whole ingest process); the nearest logged jina process RSS is 271,970,304 B (scored run) and 416,669,696 B (re-chunk run; `lab01-wp2b-results.md` L18; `candidates/output/wp2b/rechunk-run-log.json` L108). **Ingest RSS and per-query latency were never logged (UNKNOWN):** `store/ingest.py` has no RSS logging and no `p50`/`p95` appears in `docs/engineering/*.md`. Step 2 therefore measures the small store with the same script instead of quoting a number; this is a read-only measurement, not an edit. The small-store ingest figures (6.0 s) are not re-measured by re-ingesting into the small store (that would replace it); a like-for-like ingest baseline would go to a scratch directory only if Mesh wants it (section 9, item 8).

### 4.2 Quantitative A-4 thresholds (frozen now; evaluated from the logged JSON only)

Scale used for the estimates: N = 4,076 records, S = N / 151 = 26.99 (OBSERVED count, section 1.3). Thresholds written with S use the real `record_count / 151` once the store exists. Estimates are INFERRED from the small-store figures, labelled as such, and the thresholds do not depend on them.

| # | Quantity | A-4 **FAIL** if | **WATCH** (a breakage entry, not an A-4 failure) if | Estimate at N = 4,076 (INFERRED) | Why this number |
|---|---|---|---|---|---|
| T1 | Ingest wall | `ingest.wall_seconds` > 1,800 s | > 3 x S x 6.0 s (about 486 s at S = 26.99) | about 162 s (6.0 s / 151 x 4,076; includes model load so it overstates) | 1,800 s is the WP-4c 30-minute ceiling for one embedding command on this box (`wp4c-preregistration.md` L18), already reviewed; about 11x the linear estimate, so it fails only for superlinear or stuck behaviour |
| T2 | Peak RSS (ingest and query, each tested) | `ingest.peak_rss_bytes` or `query.peak_rss_bytes` > 8 x 1024^3 B | > 2 x 1024^3 B | well under 1 GiB: 0.27-0.42 GB jina process plus about 0.07-0.2 GB of records (16 KB per record x 4,076 = 65 MB of Python lists) | 8 GiB is the WP-4c RSS ceiling and about half of the 15.6 GiB total on a no-swap box (room for the OS and a later generator, which WP-5 measured at about 3.1 GB, `wp5-preregistration.md` L48); 2 GiB is about 5x the largest logged jina figure |
| T3 | On-disk store | `store.total_bytes` > 268,435,456 B (256 MiB) or `store.bytes_per_record` > 16,392 B (2 x 8,196) | `store.total_bytes` > 64 MiB (67,108,864 B) | about 33.4 MB (8,196 x 4,076; the tiny list chunks in Tom Sawyer may lower it) | disk is not the constraint (77 GB free); the whole store is read into Python lists, so 256 MiB (about 8x the estimate) marks a format or content defect; a doubling of bytes per record means the record format changed or text is duplicated |
| T4 | Query latency | `query.latency_ms.p95` > 2,000 ms **or** `query.latency_ms.p50` / small-store p50 > 2 x S (about 54 at S = 26.99) | p95 > 500 ms, or `query.load_seconds` > 60 s (FAIL at > 300 s) | about 0.15-0.5 s per query for the dense scan (a pure-Python `fsum` over 4,076 x 512 values; no measurement exists, UNKNOWN, this is the number most likely to be wrong) | 2 s p95 is where a one-question-at-a-time assistant feels broken; the ratio test catches worse-than-linear growth (INFERRED: the dense scan grows about S x, and the full-ranking sort in fusion, which orders all N records, about S x log N / log 151, about 1.7 S here; a constant model cost only lowers the ratio), so a ratio above 2 x S means something other than the scan and sort is growing |
| T5 | Fidelity: the store holds all 500 pages and is intact | any of: `read_store` raises; `record_count` differs from the lines of `records.jsonl`; any record fails the README record rules (finite floats, norm 1 +/- 1e-4, `1 <= tokens <= 8192`); `store/store_scan.py` reports a problem; `ingest.exit_code` is 5, or is any value other than 0, 1, 2, 3, 4, 5 (a signal death is logged as the negative signal number, see the exit-code rule below; exit 1, 2, 3 and 4 are input, usage, environment or chunk problems and are not A-4 evidence: see the exit-code rule below); `failed_inputs` is non-empty or any input book has 0 records while the exit code is 0 (consistency checks: with exit 1 these cases are NOT EVALUATED first); `record_count` differs from the dry-run 4,076 of section 1.3; a re-embedded sample of exactly 100 records (sort record ids lexicographically; n = floor(record_count / 100); take indices 0, n, 2n, ..., 99n; no randomness) has cosine < 0.99999 with its stored vector; any of the 151 small-store chunks, found by `text_sha256`, has cosine < 0.99999 with its small-store vector | none | all pass | "can the store hold 500 pages" must include "intact"; 0.99999 is the repo's vector tolerance for re-embedded jina vectors (CF-7, `wp4-measurement-protocol.md` L40, `retriever/vector_check.py` `COSINE_MIN`), the same value as gate G2; the looser 0.9999 of `wp4c-preregistration.md` was for other candidate models and is not used; byte-identity is not demanded across machines. The 4,076 check ties the store to the dry run: a different count means the chunker, the files or the ingest changed |

Rules for reading the table:
- Every FAIL and WATCH is evaluated by `scale_harness.py check-thresholds` from the logged fields only, so a reviewer can re-run the verdict offline from a JSON file. That file is `wp7/output/a4-input.json` (7.1): the one merged JSON holding every dotted field named below (`ingest.*` from `ingest-run.json`; `store.*` and `t5.*` from `check.json`, the output of `scale_harness.py check`; `query.*` and `scores.scaled.*` from `query-scaled.json` and `scores.scaled.json`; `baseline.query.latency_ms.p50` copied from `query-small.json`). It is committed with the record, so the verdict can be re-run offline with `check-thresholds wp7/output/a4-input.json`. Exact output, in this order: (1) **one line per field test**: `T1.ingest_wall`, `T2.ingest_rss`, `T2.query_rss`, `T3.total_bytes`, `T3.bytes_per_record`, `T4.p95`, `T4.p50_ratio`, `T4.load_seconds`, and one `T5.<item>` line per T5 item, where `<item>` is, in the order of the T5 list: `read_store`, `line_count`, `record_rules`, `store_scan`, `exit_code`, `failed_inputs`, `empty_books`, `dry_run_count`, `sample_cosine`, `small_cosine` (10 items; the JSON field behind each item is named below, and the B5 missing-field logs are one per named field), each as `<id> PASS|WATCH|FAIL value=... fail_limit=... watch_limit=...` (a value above the WATCH limit and at or below the FAIL limit is `WATCH`; above the FAIL limit is `FAIL`; a test with no WATCH limit prints `watch_limit=none`; a test with no FAIL limit prints `fail_limit=none`; a T5 item prints `PASS` or `FAIL`); (2) one line per threshold, `Tn PASS|WATCH|FAIL`, whose state is the **worst** of its field lines (FAIL over WATCH over PASS); (3) `CLASS: SUSPICIOUS GAIN|COLLAPSE|DEGRADED|HOLDS`, the score class of 2.7 computed from `scores.*` in the same JSON, with x = `scores.scaled.hits` and M = `scores.scaled.mrr_at_4` (if either field is missing the line is `CLASS: NOT COMPUTED (missing scores.*)`, the run is invalid under 2.8, and B5 has one more missing-field log for it, 20 in all with the 19 threshold-field logs); (4) the **last line**, `A4: PASS`, `A4: FAIL (Tn[,Tm...])` or `A4: NOT EVALUATED (ingest exit n)`. **JSON field names of the T5 items** (one named field per item input; each field is read from the logged JSON): `read_store` = `t5.read_store_ok` (true or false); `line_count` = `t5.records_lines` against `store.record_count`; `record_rules` = `t5.record_rule_failures` (count); `store_scan` = `t5.store_scan_problems` (count); `exit_code` = `ingest.exit_code`; `failed_inputs` = `ingest.failed_inputs` (list); `empty_books` = `t5.books_without_records` (count); `dry_run_count` = `store.record_count` against the frozen 4,076; `sample_cosine` = `t5.sample_below_count` (count of the 100 sampled records below 0.99999); `small_cosine` = `t5.small_below_count` (count of the 151 small-store chunks below 0.99999). **Encoding of `ingest.exit_code`:** the harness takes the status from `os.wait4`; a normal exit is `WEXITSTATUS` (0-255); a death by signal is `-WTERMSIG` (for example `-9` for an OOM kill, which on this no-swap box is the realistic out-of-range case). Any value outside 0-5 is `T5.exit_code FAIL`. **Exit-code rule (evaluated first):** the evaluator reads `ingest.exit_code` before anything else. If it is 1, 2, 3 or 4, the thresholds say nothing about whether a file-backed store can hold 500 pages, so the evaluator prints only `ingest.exit_code value=n` and the last line `A4: NOT EVALUATED (ingest exit n)` (no field, threshold or CLASS lines). Exit 2 is a usage error, 3 is a model unavailable (for example a wrong `--model-dir`) and 4 is a chunk over the 8,192-token limit: no store was written. Exit 1 is an unreadable input or bad UTF-8 (`failed_inputs`), a dropped chunk, or nothing to store; any store it wrote is partial or absent and the cause is an input or chunk problem, not capacity. Each such event gets a breakage entry: class FIXED for 1 (input file at fault), 2 or 3 once the file, invocation or environment is corrected and the ingest re-run (the failed attempt stays in the log); `OUT-OF-SCOPE-FOLLOWUP` for 4 and for an exit 1 caused by a dropped chunk or an unchunkable corpus (section 4.3). Exit 5 (`write_store` refused or raised `StoreError` or `OSError`) is scored as T5 `exit_code` FAIL, since a write that fails at this size is capacity evidence (for example `ENOSPC`); if the breakage entry's root cause shows an environment error unrelated to size (for example a permission error or an existing `--out`), the entry is class FIXED, the cause is corrected and the ingest re-run, and A-4 is judged on the final ingest only. If instead the root cause is a record that `write_store` refused by its validation rules (an invalid record, for example a non-finite or badly normalised vector from the embedder or `tokens` out of range, or a duplicate `id` or (`source_id`, `section.number`, `ordinal`) position; `store/README.md` exit-code table), that has nothing to do with whether a file-backed store can hold 500 pages: the entry is class `OUT-OF-SCOPE-FOLLOWUP` under 4.3 (the fix would be in `embedder/`, `store/` or `chunker/`), A-4 is not judged on that ingest, and the `A4: FAIL (T5)` line stays in the log but is set aside (there is no re-run; the record states `A4: NOT EVALUATED (exit 5, OUT-OF-SCOPE-FOLLOWUP)`; for an environmental exit 5 the re-run supersedes it). **If `ingest.exit_code` itself is absent**, the exit-code rule cannot route: the evaluator treats it as the missing field of T5 `exit_code` (`T5.exit_code FAIL value=missing`), prints the full output for every other field and ends with `A4: FAIL (T5)`. **Shared fields:** a field line is FAIL when any field it reads is missing, so one missing field can fail several lines. In particular `store.record_count` feeds `T1.ingest_wall` (the WATCH limit uses S), `T4.p50_ratio`, `T5.line_count` and `T5.dry_run_count`; if it is absent those four lines print FAIL (`value=missing`), thresholds T1, T4 and T5 are FAIL and the last line is `A4: FAIL (T1,T4,T5)`. Otherwise the last line is `A4: PASS` unless some threshold is `FAIL` or has a missing field, in which case it is `A4: FAIL (Tn[,Tm...])` listing every failed threshold in ascending order; WATCH and the class do not fail A-4. The T4 ratio reads the small-store p50 from the field `baseline.query.latency_ms.p50` (copied into the evaluated JSON from the small-store measurement) and the scaled p50 from `query.latency_ms.p50`; `record_count` (for S) from `store.record_count`.
- A threshold that cannot be computed because a field is missing is a FAIL of that threshold (a missing measurement is not a pass).
- Thresholds and the score-degradation rules are fixed before the run and are not adjusted after seeing 500-page numbers. A change is a new pre-registration amendment, not silent.
- A WATCH does not stop Step 2, but it must appear in the breakage log with a root cause or the return is incomplete (WP-7 field 9).
- The thresholds are proposals with stated reasons, not Mesh-approved numbers; they are frozen by this commit (section 9, item 3).

### 4.3 What happens on A-4 failure

If any of T1-T5 is FAIL: (1) the record states `A4 = FAIL` with the threshold, the measured value and the command that produced it; (2) Step 2 **stops** (except an ingest exit 5 whose breakage entry is FIXED under 4.2 because its cause was environmental, or `OUT-OF-SCOPE-FOLLOWUP` because `write_store` refused an invalid or duplicate record, in which case Step 2 stops under the follow-up rule below without an A-4 verdict: that attempt's `check-thresholds` output stays in the log; for FIXED the re-run supersedes it, and for `OUT-OF-SCOPE-FOLLOWUP` there is no re-run, the `A4: FAIL (T5)` line is set aside and the record states `A4: NOT EVALUATED (exit 5, OUT-OF-SCOPE-FOLLOWUP)` as its A-4 outcome): no tuning, sharding, added index, changed store format, or managed vector DB, built or run; (3) the store choice reopens as a new decision (AD-1, WP-7 field 6), with a managed store as an option in that decision only; (4) the 500-page store stays in place for inspection and rollback (section 7.5) is still available. A FAIL visible before step 5 does not skip steps 4-5 unless a step cannot run (for example `read_store` raises); A-4 is decided by `check-thresholds` at step 5, and "stops" means no tuning or remediation follows.

Ingest exit 1, 2, 3 or 4 is not an A-4 failure either (an input, usage, environment or chunk problem; the last line of `check-thresholds` is `A4: NOT EVALUATED (ingest exit n)`, 4.2). Exit 2 or 3 is a usage or environment error, fixed outside the code (arguments, `--model-dir`) and logged as FIXED; exit 1 from an unreadable input is fixed by correcting the input file (FIXED) and from a dropped chunk is a chunker break (below); A-4 is evaluated only after an ingest that ends with exit 0 or 5 (5 only when its cause is capacity, 4.2; an exit 5 caused by `write_store` refusing an invalid or duplicate record is not capacity evidence: it is `OUT-OF-SCOPE-FOLLOWUP`, not an A-4 failure, and its `A4: FAIL (T5)` line is set aside: there is no re-run, and the record states `A4: NOT EVALUATED (exit 5, OUT-OF-SCOPE-FOLLOWUP)`; for an environmental exit 5 the line is superseded by the re-run). T5's `exit_code`, `failed_inputs` and `empty_books` items therefore apply only to logs that reach the field lines (exit 0, 5 or an out-of-range code). A break whose fix needs a change to `chunker/`, `embedder/`, `store/`, `retriever/`, `eval/`, `candidates/`, `checker/` or `generator/` (a heading rule failing on a book, or a chunk over the 8,192-token limit, ingest exit 4) is a break but **not** an A-4 failure: it is a new pipeline piece or WP-8 hardening (excluded). It is logged as `OUT-OF-SCOPE-FOLLOWUP`, Step 2 stops, and the item goes to Mesh. The code is not edited.

## 5. Can-fail check (PO-5, `04-design-and-proofs.md` L352): one suite

**Why it is needed.** The 76 gold passages all come from #43 chapters 1-5, and #43 is part of the 500-page corpus, so the test set is a subset of the indexed pages. PO-5's can-fail text says that if this guarantees hits, the harness is re-examined. It does not guarantee hits here (c ranks 4,076 chunks and the golds are 1 chunk each), but the check must prove the re-run can fail. The proof is that the same scaled harness, with exactly one input broken, goes red for the named reason. This section merges the earlier drafts' benchmark-side checks and harness-side checks into one suite.

B1-B3 run the same code path as the real run (`scale_harness.py score`), but only its untimed scoring path with recorded query vectors (a `--no-latency` mode of `score`: no warm-up or timed passes, no live embedder, no model load, so B1(a) needs no model and B1(b), B2 and B3 need only the recorded vectors); B4 runs the `check` path (`read_store`, `store/store_scan.py`, T5) on scratch copies and then `check-thresholds` on the B5 complete base log with the scratch copy's four model-free T5 inputs; B5 runs `check-thresholds` only, on synthetic logs (no store, no model). All planted runs work on **scratch copies** under `wp7/output/canfail/`; the real store and the small store are only read. The un-broken scaled run is the control for all of them.

**Chance model for N = 4,076 (INFERRED; assumes a gold is one chunk and a ranking is random).** Per question p = 4/N = 9.81e-4, expected hits over 76 questions = 0.0746. P(at least 1) = 7.2e-2, P(at least 2) = 2.6e-3, P(at least 3) = 6.3e-5, P(at least 4) = 1.1e-6. The `hits <= 2` limit in B2 therefore has a false-alarm probability of 6.3e-5. The two earlier drafts disagreed (2 against 3) because they used different N; at N = 4,076, 2 is the limit chosen. In formula form: the limit is the **smallest** integer L with P(hits > L) < 1e-4 at the real N (so L = 2 here); Step 2 recomputes L from the real `record_count` and the table value applies if N is unchanged.

| Id | Planted breakage | Method | "Failed as expected" means (all must hold) | If not |
|---|---|---|---|---|
| B1 | Gold-bearing chunks removed (an earlier draft's "gold removed" and "B1") | scratch store = the scaled `records.jsonl` minus every record whose `text_sha256` is one of the 76 gold hashes (the count of distinct gold hashes is logged as `canfail.B1.removed_records`), rewritten with `store.write_store` | (a) with the real `corpus_hashes` guard, `heldout.evaluate_set` raises `HarnessError` for the missing gold hash and the harness exits non-zero with that message (the missing golds are reported, not scored as misses); (b) with the guard bypassed by passing the hash set of the unbroken store: `hits == 0` of 76 and `mrr_at_4 == 0.0` exactly, and the score class is COLLAPSE. Any hit means gold is matched by something other than its own text | harness examined; WP-7 may not claim PO-5 |
| B2 | Deliberately shuffled ranking over the whole store | `harness.ShuffledRanking(retriever_c, seed="wp7-b2", pool=record_count)`. `pool` must be at least the record count: the default 1,000 would shuffle only the top 1,000 of 4,076 | `hits <= 2` of 76 (chance above), the class is COLLAPSE, and, when `scores.scaled.hits > 2`, `scores.B2.hits < scores.scaled.hits` (if the real scaled run itself has 2 or fewer hits, that clause does not apply: a genuine total collapse must still be reportable as a named COLLAPSE, and the B2 verdict then rests on the first two conditions). If the single seeded run exceeds 2, the harness is re-examined; the seed is not changed to obtain a pass | harness examined |
| B3 | Gold hashes deranged across questions | keep the real ranking; give each answerable question the gold `text_sha256` of another question by a fixed derangement: order the 76 questions in **file order** (Q01-Q16, then H01-H30, then F01-F30; lexicographic order gives the same result below), shift cyclically by 1, and if two questions share a gold passage shift further until no question holds its own | `hits <= 7` of 76. **OBSERVED (offline, Dec 17 2026, from the committed `c.seen-results.json` and `c.fresh-results.json`):** the same derangement on the small store gives **4 of 76** hits in file order and in lexicographic order, because neighbouring questions share scenes, so a mismatched gold can hit by topical proximity. The limit is the small-store value 4 plus a stated margin of 3 (to allow for the larger candidate pool shifting a few ranks); a correct harness must not come out `NOT_AS_EXPECTED` on the small-store value. The earlier clause "< 0.2 x scaled hits" is dropped because it is below 4 whenever scaled hits are 20 or fewer. The limit is the integer 7 (the small-store value 4 plus 3) and it is the one that governs. Step 2 also logs the small-store B3 value it re-measures; a re-measured value other than 4 is a G0 failure (the small-store results are frozen), not a reason to change the limit | the matcher is not really comparing gold to the ranking; harness examined |
| B4 | Store corrupted (scratch copies) | copy 1: flip one byte mid-file in `records.jsonl`; copy 2: delete `manifest.json`; copy 3: set one record's vector to 511 floats **and** rewrite `manifest.json` `records_sha256` to the new file's sha256 (so that `read_store`'s hash check passes) | copy 1: `read_store` raises `StoreError("manifest.json records_sha256 does not match file")` (`store/store.py` L607) and T5 reports FAIL; copy 2: `read_store` raises `StoreError("missing manifest.json: ...")` (L571); copy 3: `read_store` succeeds (it checks the hash, count and JSON shape, not vector length, L606-L630) and `store/store_scan.py` reports a `PROBLEM` line `vector must have 512 components, got 511` naming that record, so T5 reports FAIL through the `store_scan.py` item; in all three the harness exits non-zero. `check-thresholds` for B4 evaluates **the B5 complete base log (the last table row, all thresholds passing) with only the four T5 inputs that need no model (`t5.read_store_ok`, `t5.records_lines`, `t5.record_rule_failures`, `t5.store_scan_problems`) replaced by what was re-measured on the scratch copy** (`t5.sample_below_count` and `t5.small_below_count` need live re-embedding or cosines and keep their base values of 0; every other field keeps its base value, so a field the scratch copy cannot measure, such as the manifest size of copy 2, does not create further failures). The base log is used, not the real run's JSON, so that B4's expected result does not depend on the real run's own A-4 state: a real run that already fails T1-T4 (or has a missing non-T5 field) would otherwise print `A4: FAIL (T4,T5)` or similar and make B4 `NOT_AS_EXPECTED` for good, which would contradict 2.8 and the section 5 control rule. The output must have the `T5.<item>` line for the corrupted item and the `T5` line at FAIL, and the last line exactly `A4: FAIL (T5)` | T5 cannot see corruption; the A-4 verdict is not trusted |
| B5 | Evaluator forced over each limit (no store, no model) | feed `check-thresholds` synthetic logs, one at-limit and one just-over for **every** FAIL limit and **every** WATCH limit of 4.2: T1 `ingest.wall_seconds` FAIL 1,800 / 1,801, WATCH at `3 * (record_count / 151) * 6.0` with S taken from the log's own `record_count` (at-limit value written into the log using exactly that expression, as the evaluator computes it, to avoid float rounding differences; just-over = +0.001 s); T2 `ingest.peak_rss_bytes` and `query.peak_rss_bytes` each tested separately at 8 x 1024^3 / +1 (FAIL) and 2 x 1024^3 / +1 (WATCH); T3 `store.total_bytes` 268,435,456 / +1 (FAIL), 67,108,864 / +1 (WATCH) and `store.bytes_per_record` 16,392 / 16,393 (FAIL); T4 `query.latency_ms.p95` 2,000 / 2,000.1 ms (FAIL) and 500 / 500.1 ms (WATCH), p50 ratio at the FAIL limit / just above (FAIL), the at-limit scaled p50 written into the log with the evaluator's own expression `2 * (record_count / 151) * baseline p50` (no hand-rounded value; just above = that value + 0.001 ms), `query.load_seconds` 60 / 60.1 s (WATCH) and 300 / 300.1 s (FAIL); T5 one log per failed item of the T5 list that can reach the field lines (each item alone, except that for `dry_run_count` `store.record_count` and `t5.records_lines` are both set to 4,077 (the same value, so `T5.line_count` does not fail too; 4,077 keeps S, and with it the `T4.p50_ratio` limit and the T1 WATCH limit, at or above the base-log values, so no other line changes); each prints `T5.<item> FAIL`, `T5 FAIL` and `A4: FAIL (T5)`; the `failed_inputs` and `empty_books` logs carry `ingest.exit_code` 0, as consistency checks), plus ingest exit code 5 (`T5.exit_code FAIL`, `A4: FAIL (T5)`), the out-of-range codes 6 and -9 (signal death; `T5.exit_code FAIL`, `A4: FAIL (T5)`) and exit codes 1, 2, 3 and 4 (exactly two lines: `ingest.exit_code value=n` and the last line `A4: NOT EVALUATED (ingest exit n)`, and no other lines); **one missing-field log per named threshold JSON field (19 logs), plus one log with `scores.scaled.hits` or `scores.scaled.mrr_at_4` removed (expected `CLASS: NOT COMPUTED (missing scores.*)`, run invalid; 20 logs in all)**: `store.record_count`, `ingest.wall_seconds`, `ingest.peak_rss_bytes`, `query.peak_rss_bytes`, `store.total_bytes`, `store.bytes_per_record`, `query.latency_ms.p95`, `query.latency_ms.p50`, `baseline.query.latency_ms.p50`, `query.load_seconds` and the nine T5 fields of 4.2 other than `store.record_count` (`t5.read_store_ok`, `t5.records_lines`, `t5.record_rule_failures`, `t5.store_scan_problems`, `ingest.exit_code`, `ingest.failed_inputs`, `t5.books_without_records`, `t5.sample_below_count`, `t5.small_below_count`), each removed alone. Expected: every field line that reads the field prints `FAIL value=missing`, so each threshold with such a line is FAIL, and the last line is `A4: FAIL (...)` listing exactly those thresholds. A field used by one line fails that line and its threshold only (for example `query.latency_ms.p50` gives `T4.p50_ratio FAIL`, `T4 FAIL`, `A4: FAIL (T4)`; `t5.read_store_ok` gives `T5.read_store FAIL`, `A4: FAIL (T5)`). The shared field `store.record_count` gives `T1.ingest_wall`, `T4.p50_ratio`, `T5.line_count` and `T5.dry_run_count` FAIL and `A4: FAIL (T1,T4,T5)`. `ingest.exit_code` removed gives `T5.exit_code FAIL value=missing` with the full output and `A4: FAIL (T5)`; and the score-class cases of 2.7 as full (x, M) pairs, with M = 0.50 unless stated and x = 54 where M is varied: (49, 0.50) HOLDS; (56, 0.50) HOLDS; (57, 0.50) SUSPICIOUS GAIN; (48, 0.50) DEGRADED; (38, 0.50) DEGRADED; (37, 0.45) COLLAPSE (M = 0.45 is feasible, since MRR@4 can be at most hits / 76 = 0.487 for 37 hits; an earlier draft's (37, 0.50) cannot occur); (54, 0.44) HOLDS; (54, 0.4399) DEGRADED; (54, 0.30) DEGRADED; (54, 0.2999) COLLAPSE; and the precedence cases (57, 0.20) SUSPICIOUS GAIN; (45, 0.20) COLLAPSE; (37, 0.40) COLLAPSE | for each limit the line of the tested field is: a FAIL-limit at-limit log prints `WATCH` on that field's line, or `PASS` if that field has no WATCH limit of its own (`T3.bytes_per_record`, `T4.p50_ratio`; every other FAIL limit is above a WATCH limit of the same field). The threshold line is the worst of its field lines; with the base log that equals the tested field's line, so the `Tn` line reads `WATCH` or `PASS` accordingly, a FAIL-limit just-over log prints `FAIL`, a WATCH-limit at-limit log prints `PASS`, a WATCH-limit just-over log prints `WATCH`, and each missing-field log prints `FAIL` for every line that reads the field and for those lines' thresholds. The last line is `A4: FAIL (Tn[,Tm...])` naming exactly the right thresholds only for FAIL just-over logs, T5 failed-item logs, exit 5, 6 and -9 logs and the 19 threshold-field missing-field logs; it is `A4: NOT EVALUATED (ingest exit n)` for the exit 1, 2, 3 and 4 logs, whose whole output is the two lines `ingest.exit_code value=n` and `A4: NOT EVALUATED (ingest exit n)` (4.2); it is `A4: PASS` for every other log. The 20th missing-field log (`scores.scaled.hits` or `scores.scaled.mrr_at_4` removed) reads no threshold field, so no field line or threshold line fails and it ends with the two lines `CLASS: NOT COMPUTED (missing scores.*)` and, last, `A4: PASS` (the run is invalid under 2.8); B5 keeps all 20 missing-field logs; for the 13 score-class cases the test is on the `CLASS:` line (exact string compared). **Complete base log** (fields not under test take these values): `store.record_count` 4,076; `baseline.query.latency_ms.p50` 100; `query.latency_ms.p50` 100 (ratio 1.0); `query.latency_ms.p95` 300; `query.load_seconds` 10; `ingest.wall_seconds` 162; `ingest.peak_rss_bytes` and `query.peak_rss_bytes` 1,073,741,824; `store.total_bytes` 33,400,000; `store.bytes_per_record` 8,196; T5 inputs all pass (`t5.read_store_ok` true, `t5.records_lines` 4,076, `t5.record_rule_failures` 0, `t5.store_scan_problems` 0, `ingest.exit_code` 0, `ingest.failed_inputs` empty, `t5.books_without_records` 0, `t5.sample_below_count` 0, `t5.small_below_count` 0); `scores.*` x = 54 and M = 0.50 unless a case says otherwise. A log with any of the 19 named threshold fields absent is a missing-field log, so the base log must contain all of them (the `scores.*` fields are in the base log too but are not part of the missing-field tests). Every score-class case resolves as listed. `check-thresholds` applies no cross-field feasibility check to synthetic logs (the 4.2 output spec defines none; it computes each line and the class from the fields as given), so the synthetic logs need not be physically reachable: for example the T4 p50-ratio at-limit logs carry a scaled p50 (about 5,399 ms) above the base p95 of 300 ms, and that must not change any other line than the one under test (the test is on the lines named, not on cross-field plausibility). If Step 2 adds such a check, it must be limited to real runs or the B5 logs must be made feasible first, and this is stated in the record | the evaluator cannot fail; the A-4 verdict and score class are not trusted |
| U1 | Inputs unchanged (an earlier draft's "unmodified test files"); evaluated last, after `unchanged-proof.txt` (after) exists (section 8 step 5) | the 7.3 Method: `sha256sum -c` against `unchanged-proof.txt` (the three test files, the small store and the corpus files, before and after the run), the `deviations.md` prefix proof, and `git status --porcelain` / `git diff --name-only <baseline>` limited to the allowed paths | all hashes equal their pinned values; the prefix proof holds; both path lists contain only allowed paths, and no path under `tests/` appears in either list | the run is invalid (G4) |

Result record: `wp7/output/wp7-canfail-record.json` and a copy of its human-readable table in `wp7-record.md`, one row per check: id, command, exit code, measured values, expected condition, `AS_EXPECTED` or `NOT_AS_EXPECTED`. **The can-fail check passes only if B1-B5 and U1 are all `AS_EXPECTED` and the control run is green on the same code path.** "Green" means: the control `score` command exits 0, gates G0-G4 pass and no `HarnessError` is raised, whatever the score class (HOLDS, DEGRADED, COLLAPSE or SUSPICIOUS GAIN) and whatever the A-4 state (WATCH included); a control that is red for any of those reasons is a breakage entry and the suite is not passed. The score class and A-4 state of the control are reported on their own terms and do not decide the can-fail suite. If any row is `NOT_AS_EXPECTED`, the scaled harness is re-examined, the cause is named in the breakage log, and the PO-5 re-run is not reported as evidence until the suite is re-run and passes. B1(a), B4, B5 and U1 are checked offline against logs and scratch files and need no model; B1(b), B2 and B3 need the scaled store and the recorded query vectors.

## 6. Breakage log format

`wp7-record.md` has a section headed `## Breakage log` holding either entries or the single line `nothing broke`. Entry format (one per break, fields in this order):

```
BRK-<n>
  stage:           corpus | chunk | ingest | store | load | retrieve | score | harness | can-fail
  symptom:         what was observed: command, exit code, exact message or number, and where it is logged
  threshold:       T1..T5, a score class (2.7), a gate (G0..G4), or "none"
  root cause:      one named cause with the evidence (file, line, hash, measured value). "Unknown" is not allowed;
                   if it cannot be named, write `UNDIAGNOSED` in this field and in `class`, and the return is incomplete (WP-7 field 9)
  class:           FIXED | A4-FAIL | OUT-OF-SCOPE-FOLLOWUP | EXPLAINED-NOT-A-DEFECT | UNDIAGNOSED
  fix:             what changed and where (path, before/after sha256 for a file), and why it removes the cause and not
                   only the symptom (lab spec step 7); for A4-FAIL: "store choice reopened as a new decision" and nothing else
  verification:    the command re-run after the fix and its result (exit code, the bad number, now good)
                   (for A4-FAIL, where nothing is re-run: `verification: the check-thresholds output line that failed (no re-run)`;
                   for classes other than FIXED and A4-FAIL, where nothing is fixed or re-run: write `fix: none (class X)`
                   and `verification: none`)
  files touched:   paths; each must be inside the section 7 write set
```

Rules:
- `nothing broke` may be written only when all of these are true and listed beside it: every ingest, check and score command exited 0; T1-T5 all PASS with no WATCH; the score class is HOLDS; gates G0-G4 passed; the can-fail suite passed; `ingest.rebuild_identical` is true; no command was re-run after an error. A retry after any error means something broke and needs an entry.
- A threshold WATCH, an ingest exit code other than 0, a non-empty `failed_inputs`, a rebuild that is not byte-identical (`ingest.rebuild_identical` false; stage `ingest`, threshold `none`, and an A-4 failure only if the named cause is store fidelity, T5), a dropped chunk, a token-limit stop (exit 4), a duplicate-record stop (exit 5), a `HarnessError`, a harness crash, a gate failure, a score class other than HOLDS, or a can-fail row `NOT_AS_EXPECTED` each requires an entry. Possible entries named in advance: gold sha not unique (G1); query-vector drift (G2); a heading-rule misfire in an added book (CF-1); a chunk over the embedder limit; tie-break or ordering differences from the corpus size; BM25 statistics shifting a previous hit.
- A fix may touch only files in the section 7 write set. No "fix" may drop a book, drop a question, relax a threshold, or edit a gold passage to make a number pass.
- The log is appended as breaks happen, not reconstructed at the end; failed attempts stay in it.

## 7. Layout and write set for Step 2

### 7.1 New files (all new; none replaces an existing file)

One new directory holds everything WP-7 produces except the record, so the whole experiment can be removed with one `rm -r`. File names follow existing conventions (per-component `output/` directories; `docs/engineering/wpN-record.md`, as `wp6-record.md` exists).

```
lab-01-document-assistant/wp7/                          NEW (created by Step 2)
  scale_harness.py                                      driver: subcommands ingest, check, score, canfail, check-thresholds, guard. `score` runs the whole query process once per store (store load, 1 warm-up pass, 5 timed passes, the untimed scoring pass, query RSS; `score --no-latency` runs only the load and the untimed scoring pass with recorded vectors, and is the mode used by the planted runs of section 5) and is run once on the small store and once on the scaled store (4.1, section 8 step 4).
                                                        Imports existing modules only (for example: store/ingest.py, store.read_store, store.write_store, store/store_scan.py, retriever/vector_check.py, retriever.RecordedQueryEmbedder, embedder.LocalOnnxEmbedder, retriever.Retriever, candidates.seen_set.load_seen_set,
                                                        candidates.lexical.Bm25Retriever, candidates.fusion.RrfRetriever,
                                                        eval/heldout.evaluate_set, eval/harness.ShuffledRanking). Adds no pipeline piece.
  corpus/
    pg43.txt, pg74.txt, pg2814.txt                      the cleaned books, bytes as produced by 1.4 (cleaned sha256 = section 1.6)
    corpus-manifest.json                                per book: Gutenberg id, title, raw sha256, cleaned sha256, words, lines, chunks, sections
    corpus-manifest.tsv                                 the exact format of 1.6 (`<id>\t<raw>\t<cleaned>\t<words>\t<lines>\n`, one line per book); its sha256 must equal the pinned corpus hash `b87fc57c...2129`
    section-table.tsv                                   the 66-row table of Appendix A (expected sha256 in 1.6)
  output/
    pg500.store/                                        the scaled store: records.jsonl + manifest.json (written only by store/ingest.py)
    ingest-run.json                                     command, exit code, SUMMARY line, wall, peak RSS, thread read-back, versions, input/output sha256
    query-small.json, query-scaled.json                 load time, latency summary, query RSS, scores per set, per-question ranks
    scores.small.json, scores.scaled.json               evaluate_set results (with rankings), tallies as .txt
    absence-scan.json                                   CF-4 Step A output and the Step B hit list with verdicts
    check.json                                          output of `scale_harness.py check`: G1 result, `store.*` sizes and `store.record_count`, the `t5.*` items
    a4-input.json                                       the merged JSON that `check-thresholds` reads (every dotted field of 4.2, including `baseline.query.latency_ms.p50` and `scores.scaled.*`); committed with the record
    thresholds.json                                     the T1-T5 evaluation and score class printed by check-thresholds (its output, not its input)
    canfail/                                            scratch stores and logs for B1-B4, and `canfail/b5/` (the synthetic B5 logs and their `check-thresholds` outputs), and `rebuild.store/` (the byte-identity rebuild; deletable). Scratch stores under `canfail/` are deleted before the Step 2 commit (not git-ignored: the only ignore file is `.gitignore` at the lab root, which is outside the 7.3 write set; a `wp7/.gitignore` would be inside it and is the only permitted alternative); only their logs and hashes are committed
    wp7-canfail-record.json
    unchanged-proof.txt                                 before/after sha256 of the protected set (7.3) and the git diff name list
lab-01-document-assistant/docs/engineering/wp7-record.md   NEW: the Step 2 record (scores with method, thresholds, can-fail table,
                                                        breakage log, unchanged-proof summary, Scope Self-Check)
lab-01-document-assistant/docs/engineering/deviations.md   append-only, only if Step 2 finds a new deviation (WP7-DEV-n)
```

Raw Gutenberg downloads are fetched in Step 2 to a scratch directory outside the repository, verified against the raw hashes in 1.6, cleaned, and only the cleaned files are written under `wp7/corpus/` (section 9, item 4). The corpus directory could instead be `tests/corpus/wp7/`; `wp7/corpus/` is chosen so that rollback and the "zero changes outside `wp7/` and the record" check are one path test. No CI file is added or changed.

### 7.2 Store invariants (enforced by `scale_harness.py guard` before ingest, and re-verified after)

- `--out` must resolve (`os.path.realpath`) to exactly one of two paths: `lab-01-document-assistant/wp7/output/pg500.store` (the scored ingest) or `lab-01-document-assistant/wp7/output/canfail/rebuild.store` (the byte-identity rebuild of 4.1, deletable scratch). The guard refuses any other `--out`, any path equal to or inside a protected path (7.3), and, in the pre-ingest check only, any `--out` that already exists. The post-ingest check verifies that the `--out` realpath is still one of the two allowed paths and that every protected hash (7.3) is unchanged.
- Ingest runs from the repo root with repo-relative `FILE` paths, so `source` values are repo-relative as in the small store.
- Corpus files are read-only inputs; nothing writes into `wp7/corpus/` after the manifest is created.

### 7.3 Zero-edit confirmation

**Step 1 (this commit):** touches only `docs/engineering/wp7-preregistration.md` (new) and `docs/engineering/deviations.md` (appended). No file of the small store, the WP-1..WP-6 artifacts, the plan records, the tests or any code is edited. OBSERVED at assembly, before the two Step 1 files were copied in: the worktree `git status --porcelain` was empty and the assembly pass wrote only to a separate notes directory. OBSERVED after the copy (before the commit): `git status --porcelain` lists exactly ` M lab-01-document-assistant/docs/engineering/deviations.md` and `?? lab-01-document-assistant/docs/engineering/wp7-preregistration.md`. The committing step re-checks `git status` and runs `pytest checker/tests`.

**Step 2 proof obligation.** Protected set (nothing in it may change):
- the small store `store/output/pg43-chapters-1-5.store/`: `records.jsonl` `eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1`, `manifest.json` `8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62` (OBSERVED with `sha256sum`);
- every store under `candidates/output/`: `d1/store` `records.jsonl` `f43541123af9d99f8ab40c8e8a5a65670e769e9340c71ed6050fc730a3c681a3`, `manifest.json` `78dc00ff81de67b5e531ed025a3bca84e0a5654c944815320f4d14185808686c`; `wp2b/mrg50.store` `records.jsonl` `d4311ed37db39a781222625e189701f2474efee0ff7005972834035230399dc4`, `manifest.json` `c4c67ba0e6a96f976f0bc9df4ee455e789752f5888d354ba173730fc63fa00e2` (OBSERVED);
- all other `candidates/output/**`, `checker/output/wp6/**`, `retriever/output/**`, `chunker/output/**`, `eval/`, `generator/`, `tests/**`, and `docs/engineering/**` except `wp7-preregistration.md` (Step 1 and any dated amendment committed before the "before" snapshot, see the baseline commit below), `wp7-record.md` and the `deviations.md` append.

Coverage: the stores, `candidates/output/**`, `checker/output/wp6/**`, `retriever/output/**`, `chunker/output/**`, `tests/**` and `docs/engineering/**` are covered by the `sha256sum` list below, with one exception: `docs/engineering/deviations.md` is excluded from the hashed list and covered by the append-only prefix proof instead (a hash change in it is expected if Step 2 appends). `docs/engineering/wp7-record.md` is new in Step 2 and `wp7-preregistration.md` is fixed at the baseline commit, so neither is a protected change (`eval/` has no output files today; it is covered by the git path check only). The code directories (`chunker/*.py`, `store/*.py`, `embedder/`, `retriever/*.py`, `candidates/*.py`, `checker/*.py`, `eval/*.py`, `generator/`) are protected by the `git status --porcelain` / `git diff --name-only` path check (any path outside the allowed set fails), unless Step 2 also adds them to the hashed list, which it may.

**Baseline commit.** `<baseline>` below means the last commit that changes `wp7-preregistration.md` before the first Step 2 command: the Step 1 commit, or the latest dated amendment if Solutions Architecture accepted a change (section 9). An amendment is itself committed before any ingest, so this keeps the amendment route open without making U1 fail. `unchanged-proof.txt` (before) records the `<baseline>` SHA and checks that `wp7-preregistration.md` is unchanged since it (`git diff <baseline> -- docs/engineering/wp7-preregistration.md` empty).

Method: before the first Step 2 command, `unchanged-proof.txt` records `sha256sum` of every protected file and `git rev-parse HEAD`, and the Step 1 `deviations.md` sha256 and byte length (append-only proof: after Step 2 those bytes must be an unchanged prefix of the file, and `git diff <baseline> -- docs/engineering/deviations.md` shows only `+` lines); after the last command, the same, and the diff of the two lists must be empty. `git status --porcelain` and `git diff --name-only <baseline>` after Step 2 may list only paths under `lab-01-document-assistant/wp7/`, `docs/engineering/wp7-record.md` and (if used) `docs/engineering/deviations.md`. The small store is opened read-only (`store.read_store`) for the baseline and the fidelity check; no command with the small store as `--out` is ever issued.

### 7.4 Exclusions respected

No new chunker, embedder, retriever, reranker, hybrid or chunk-size experiment; no WP-8 hardening; no managed vector database. Retriever c at k = 4 is used as committed. The harness is a driver that calls existing modules and logs numbers.

### 7.5 Rollback and recovery

- **Rollback (WP-7 field 8):** delete `wp7/output/pg500.store/` (or all of `wp7/`). The small system is intact because nothing in the protected set was written; `sha256sum -c` over the protected list passes after the delete.
- **Recovery:** re-run `scale_harness.py ingest` from `wp7/corpus/`. The store is rebuilt whole (README: no incremental patch) and is byte-identical for the same inputs, paths and embedder (`ingest.rebuild_identical` checks once).
- **Partial failure:** exit 2, 3, 4 or 5: no store is written (`store/README.md` exit-code table; exit 5 is a `StoreError` or `OSError` from `write_store`). Exit 1, 2, 3 and 4 give `A4: NOT EVALUATED` (4.2, 4.3); exit 5 is a T5 FAIL when its cause is capacity (4.2). Exit 1: a partial store is written that lists `failed_inputs`, or no store if nothing could be chunked (README: nothing to store); a partial store is kept for inspection, A-4 is not evaluated and a breakage entry is made. Any re-ingest needs the partial store deleted first, because the 7.2 guard refuses an existing `--out`. The harness records the exit code and stops. Nothing is retried silently.

## 8. Order of Step 2 (for the record; not run now)

1. Verify hashes (1.6), including gate G4 (the three test files, the small store and the corpus files), and gates that need no model (G1 on a chunker dry run, G3 max-words report only; the token-limit count is at ingest); run `guard`; write `unchanged-proof.txt` (before).
2. Small-store gates G2, then G0 (G0 replays recorded vectors only after G2 has passed), read-only (the small-store latency and RSS pass is not run here: see step 4).
3. One scored ingest, then the byte-identity rebuild into scratch.
4. `check` (including G1 on the real store), then the small-store latency and RSS pass (380 samples, query RSS, read-only), immediately followed by the scaled query run (same session and settings), scores, CF-4 steps A-D.
5. `canfail` (B1-B5; U1 is **not** run here), `check-thresholds`, record with scores, thresholds, intervals, can-fail table (B1-B5 and the control), breakage log and Scope Self-Check; `unchanged-proof.txt` (after, taken after the last command above); then **U1 last** (the 7.3 comparison of the before and after lists and the git path check), whose `AS_EXPECTED` or `NOT_AS_EXPECTED` row is added to `wp7-canfail-record.json` and to the table in `wp7-record.md` last. The can-fail pass rule is unchanged: B1-B5 and U1 must all be `AS_EXPECTED` and the control green.
6. Run-end report. Step 2 starts only after Solutions Architecture review of this document.

## 9. Follow-ups and open questions for Solutions Architecture (and Mesh)

1. **Accept or change the eligibility gate (1.2a).** It is an implementer choice: at least 10 sections and at least 95% of words chunked, to avoid a corpus where "chapter" provenance is false (CF-1). Changing the constants or dropping the gate changes the corpus and needs a new commit before any ingest. A per-book heading rule would be a new pipeline piece and is excluded by the brief; whether SA would accept one is UNKNOWN.
2. **Corpus diversity and selection sensitivity.** Only 3 books by 3 authors pass; #768 overshoots the 200,000 cap by 12,376 words. Jane Eyre (#1260) and Dorian Gray (#174) are excluded from this corpus; if the selection changes, the Q17 "Grace Poole" hazard (3.3) returns and the record needs the manual read for it.
3. **Accept the thresholds and predictions (2.6, 2.7, 4.2) before Step 2.** They are implementer proposals with stated reasons, not Mesh-approved numbers. T4's dense-scan estimate (0.15-0.5 s) is the weakest (UNKNOWN until measured).
4. **Corpus directory and raw files.** `wp7/corpus/` against `tests/corpus/wp7/`; and whether Step 2 may fetch the three Gutenberg raw files from the network (it must, to verify the raw hashes) or whether raw files should be committed. Also whether `wp7/output/pg500.store` (about 33 MB) is committed or only its hashes (default if not decided: only its hashes and logs).
5. **"About 500 pages" is 410-547 pages** depending on 300-400 words per page (328 at the 500 words per page of `tests/README.md`). Confirm the brief's basis.
6. **Coverage gold set.** A set of golds in the added books and in #43 chapters 6-10 (the missing half of CF-3) needs its own packet with its own isolation; WP-7 does not write it. **Mesh follow-up** (CF-4 item 4 of 3.4): a newly answerable Q17-Q20 must not count as a failure to refuse in WP-5/6 re-runs on the 500-page store.
7. **Second reader for CF-4 Step B.** Not available at Step 1 (UNKNOWN); if none exists in Step 2 it is a stated limitation.
8. **Latency and ingest-RSS baselines do not exist.** Step 2 measures the small-store query side read-only. If Mesh wants a like-for-like ingest baseline, a scratch-path re-ingest of the small corpus is the only form (it must never write to the small store).
9. **Tom Sawyer list fragments (196 chunks, 9.5%)** are kept as known noise, not excluded. SA may prefer a rule beyond the unmodified chunker; that would be a pipeline change.
10. **Whether a CI step or the repo `checker` scans new directories** such as `wp7/`: OBSERVED in Step 1, `.github/workflows/ci.yml` names explicit file paths and `unittest discover -s <dir>` roots only, none of them `wp7/`, and no repo Python file reads `deviations.md`. The committing step's `pytest checker/tests` run is still re-checked.
11. **Step 1 completion items** that this document does not do: commit on `claude/lab01-wp7`, `pytest checker/tests`, clean `git status`, and the run-end report to Principal Architect (`1a5f73d2-0d11-4cff-91d1-19c01f3b4417`) with a copy to Mesh (`aa925fa8-c56a-41b9-8348-1202b57685f4`).

12. **DEV-9 revisit of the ER-3 bar.** `deviations.md` DEV-9 (L62) assigns a revisit of the 75% retrieval bar to WP-7 scale-up. This pre-registration sets no new bar (2.3, 2.7); score classes are relative to the small store (54/76 = 71.1%, itself under 75%). Solutions Architecture or Mesh is asked to decide the revisit, or to confirm it is deferred to a later packet.

## Appendix A. Section table and provenance (OBSERVED, unmodified `chunker.chunk_file` on the cleaned files)

Columns: section number, heading as detected, line range (first chunk's first line to last chunk's last line, 1-based in the cleaned file), chunks, words in chunks. Section table sha256: `64cacaa144599fd57d30e77805c1078e9ff718bfa5f2338e1b5b38ca13c6fde6`.

**#43, `pg43.txt`** (10 sections; 339 chunks; 25,531 words in chunks of 25,631)

| § | heading | lines | chunks | words |
|---|---|---|---|---|
| 1 | STORY OF THE DOOR | 29-251 | 28 | 2,394 |
| 2 | SEARCH FOR MR. HYDE | 255-553 | 50 | 2,933 |
| 3 | DR. JEKYLL WAS QUITE AT EASE | 557-639 | 17 | 793 |
| 4 | THE CAREW MURDER CASE | 643-798 | 18 | 1,663 |
| 5 | INCIDENT OF THE LETTER | 802-984 | 38 | 1,631 |
| 6 | INCIDENT OF DR. LANYON | 988-1121 | 13 | 1,492 |
| 7 | INCIDENT AT THE WINDOW | 1125-1184 | 14 | 551 |
| 8 | THE LAST NIGHT | 1188-1666 | 99 | 4,354 |
| 9 | DR. LANYON’S NARRATIVE | 1670-1935 | 34 | 2,788 |
| 10 | HENRY JEKYLL’S FULL STATEMENT OF THE CASE | 1939-2523 | 28 | 6,932 |

**#74, `pg74.txt`** (40 sections; 2,062 chunks; 70,721 words in chunks of 70,800)

| § | heading | lines | chunks | words |
|---|---|---|---|---|
| 1 | THE ADVENTURES OF TOM SAWYER | 3-5 | 2 | 6 |
| 2 | CONTENTS | 9-96 | 35 | 372 |
| 3 | ILLUSTRATIONS | 100-420 | 161 | 438 |
| 4 | PREFACE | 424-442 | 5 | 159 |
| 5 | CHAPTER I | 446-794 | 110 | 2,381 |
| 6 | CHAPTER II | 798-1013 | 47 | 1,844 |
| 7 | CHAPTER III | 1017-1229 | 28 | 2,247 |
| 8 | CHAPTER IV | 1233-1591 | 58 | 3,376 |
| 9 | CHAPTER V | 1595-1763 | 13 | 1,913 |
| 10 | CHAPTER VI | 1767-2270 | 158 | 3,491 |
| 11 | CHAPTER VII | 2274-2530 | 78 | 1,907 |
| 12 | CHAPTER VIII | 2534-2720 | 35 | 1,738 |
| 13 | CHAPTER IX | 2724-2991 | 68 | 2,128 |
| 14 | CHAPTER X | 2995-3265 | 77 | 2,030 |
| 15 | CHAPTER XI | 3269-3440 | 37 | 1,467 |
| 16 | CHAPTER XII | 3444-3621 | 32 | 1,676 |
| 17 | CHAPTER XIII | 3625-3907 | 62 | 2,447 |
| 18 | CHAPTER XIV | 3911-4115 | 29 | 2,066 |
| 19 | CHAPTER XV | 4119-4280 | 23 | 1,676 |
| 20 | CHAPTER XVI | 4284-4623 | 65 | 3,168 |
| 21 | CHAPTER XVII | 4627-4743 | 19 | 1,119 |
| 22 | CHAPTER XVIII | 4747-5092 | 87 | 2,879 |
| 23 | CHAPTER XIX | 5096-5197 | 30 | 777 |
| 24 | CHAPTER XX | 5201-5376 | 32 | 1,673 |
| 25 | CHAPTER XXI | 5380-5601 | 27 | 2,152 |
| 26 | CHAPTER XXII | 5605-5705 | 16 | 1,005 |
| 27 | CHAPTER XXIII | 5709-5970 | 73 | 1,913 |
| 28 | CHAPTER XXIV | 5974-6014 | 7 | 408 |
| 29 | CHAPTER XXV | 6018-6339 | 109 | 2,049 |
| 30 | CHAPTER XXVI | 6343-6685 | 94 | 2,577 |
| 31 | CHAPTER XXVII | 6689-6806 | 32 | 954 |
| 32 | CHAPTER XXVIII | 6810-6937 | 32 | 1,083 |
| 33 | CHAPTER XXIX | 6941-7205 | 46 | 2,539 |
| 34 | CHAPTER XXX | 7209-7561 | 81 | 2,998 |
| 35 | CHAPTER XXXI | 7565-7898 | 67 | 2,990 |
| 36 | CHAPTER XXXII | 7902-8004 | 17 | 1,019 |
| 37 | CHAPTER XXXIII | 8008-8418 | 105 | 3,314 |
| 38 | CHAPTER XXXIV | 8422-8531 | 29 | 864 |
| 39 | CHAPTER XXXV | 8535-8717 | 34 | 1,754 |
| 40 | CONCLUSION | 8721-8731 | 2 | 124 |

**#2814, `pg2814.txt`** (16 sections; 1,675 chunks; 67,524 words in chunks of 67,559; line 1 is one skipped paragraph)

| § | heading | lines | chunks | words |
|---|---|---|---|---|
| 1 | DUBLINERS | 5-23 | 3 | 37 |
| 2 | THE SISTERS | 27-373 | 75 | 3,089 |
| 3 | AN ENCOUNTER | 377-680 | 40 | 3,243 |
| 4 | ARABY | 684-913 | 37 | 2,329 |
| 5 | EVELINE | 917-1093 | 26 | 1,819 |
| 6 | AFTER THE RACE | 1097-1313 | 23 | 2,230 |
| 7 | TWO GALLANTS | 1317-1755 | 92 | 3,905 |
| 8 | THE BOARDING HOUSE | 1759-2023 | 31 | 2,787 |
| 9 | A LITTLE CLOUD | 2027-2605 | 129 | 4,918 |
| 10 | COUNTERPARTS | 2609-3045 | 80 | 4,089 |
| 11 | CLAY | 3049-3282 | 24 | 2,633 |
| 12 | A PAINFUL CASE | 3286-3628 | 37 | 3,618 |
| 13 | IVY DAY IN THE COMMITTEE ROOM | 3632-4394 | 233 | 5,205 |
| 14 | A MOTHER | 4398-4882 | 84 | 4,509 |
| 15 | GRACE | 4886-5931 | 306 | 7,508 |
| 16 | THE DEAD | 5935-7824 | 455 | 15,605 |

## Amendment A1 (Dec 17 2026, committed before any Step 2 command)

- **Authority:** Solutions Architecture ruling DRE #1 on the Step 1 review, folded into ClaudeBot Brief 2 (`/workspace/briefs/claude-lab01-wp7/brief-2.md`, sha256 `83157adfa83cd91c8c4d4a5e6eab0845f8781a1ff07af30eb589e057c9c65e00`), relayed by Mesh [REPORTED].
- **Change (section 5, row B5, "Failed as expected" column only):** the parenthetical that listed the `A4: PASS` logs as only "at-limit logs, WATCH just-over logs and the 13 score-class cases" is removed, because it contradicted the B5 action column and section 4.2 item (3) for the 20th missing-field log. The column now says explicitly that the 20th log (`scores.scaled.hits` or `scores.scaled.mrr_at_4` removed) ends with `CLASS: NOT COMPUTED (missing scores.*)` and then `A4: PASS`, and that the `A4: FAIL (...)` list covers the 19 threshold-field missing-field logs. The count of 20 missing-field logs is unchanged.
- **No other rule changes.** No threshold, prediction, gate, corpus item or can-fail limit is changed. This commit is the `<baseline>` of section 7.3 (the last commit that changes this file before the first Step 2 command).
