## Breakage log

nothing broke: NOT claimed. The scaled class is DEGRADED, B4 was NOT_AS_EXPECTED on the first can-fail run, and two integration fixes were made.

BRK-1
  stage:           retrieve
  symptom:         scaled run scores.scaled.json: 40/76 hits, MRR@4 53/152 = 0.3487 (small 54/76, 75/152): class DEGRADED; 14 questions lost, 0 gained (score-comparison.json). Lost questions in this entry: Q14, H06, H07.
  threshold:       DEGRADED (2.7: x <= 48 and M < 0.44)
  root cause:      NEW-CHUNK DISPLACEMENT by #43 chapters 6-10 (tag IN-BOOK) and original chunks: in the scaled fused ranking the gold is still within the top 4 among the 151 original chunks (rank 4, 4, 3 for Q14, H06, H07: breakage-diagnostic.json `rank_among_original_151_chunks`), so the dominant mechanism is that 1, 1 and 3 new chunks from #43 chapters 6-10 (pg43:08:032; pg43:08:077; pg43:06:002, pg43:06:003, pg43:09:020) entered the top 4. For Q14 and H06 a BM25 statistics shift also moved the gold down 1 and 2 places among the originals (small-store rank 3 -> 4 and 2 -> 4; BM25 rank among originals 3 -> 5 for H06); the gold would still be in the top 4 among the originals alone (rank 4, 4, 3). Dense order among original chunks is unchanged (same cosines). No Tom Sawyer or Dubliners chunk and no TS list fragment is in any of these top 4s (all top-4 chunks are #43). INFERRED from the diagnostic; not a store defect: T5 PASS.
  class:           EXPLAINED-NOT-A-DEFECT
  fix:             none (class EXPLAINED-NOT-A-DEFECT)
  verification:    none
  files touched:   none
  - Q14: small rank 3, scaled gold_rank_display 5, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:04:002[IN-BOOK-CH1-5]; 2:pg43:05:038[IN-BOOK-CH1-5]; 3:pg43:08:032[IN-BOOK]; 4:pg43:04:017[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 6 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H06: small rank 2, scaled gold_rank_display 5, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:01:023[IN-BOOK-CH1-5]; 2:pg43:02:043[IN-BOOK-CH1-5]; 3:pg43:08:077[IN-BOOK]; 4:pg43:01:021[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H07: small rank 3, scaled gold_rank_display 6, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:02:003[IN-BOOK-CH1-5]; 2:pg43:06:002[IN-BOOK]; 3:pg43:06:003[IN-BOOK]; 4:pg43:09:020[IN-BOOK]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking

BRK-2
  stage:           retrieve
  symptom:         same scaled run, 10 further lost questions: Q06, Q12, H04, H18, H20, H23, H29, F09, F10, F14; each has gold_rank_display 5-14 in the scaled top 20 (score-comparison.json).
  threshold:       DEGRADED (2.7)
  root cause:      BM25 CORPUS-STATISTICS SHIFT plus dilution of the BM25 and dense lists (the pre-registered 'BM25 statistics shifting a previous hit'): the number of chunks with a positive BM25 score for these questions rose from 88-149 (small store) to 1,152-3,280 (scaled), and the gold's BM25 rank among the 151 ORIGINAL chunks alone also worsened (e.g. Q06 2 -> 6, F10 3 -> 17, H23 7 -> 17, H18 3 -> 11, H20 4 -> 10), while the dense order among the original chunks is identical (breakage-diagnostic.json `dense_rank_among_original_151` equals the small-store dense rank for every lost question). So IDF and average-length changes from the added text reordered the original chunks, and new #43 chapters 6-10 chunks took further slots (H18, H23 and F10 have no new chunk in their top 4: original chunks only; 36 of the 56 pooled displacing top-4 chunks over all 14 lost questions are original chapters 1-5 chunks, 20 are chapters 6-10; none is from another book and none is a Tom Sawyer list fragment). The split between IDF and average-length changes was NOT isolated (UNKNOWN); the BM25 reorder itself is OBSERVED, the IDF/avgdl attribution is INFERRED.
  class:           EXPLAINED-NOT-A-DEFECT
  fix:             none (class EXPLAINED-NOT-A-DEFECT)
  verification:    none
  files touched:   none
  - Q06: small rank 2, scaled gold_rank_display 10, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:01:017[IN-BOOK-CH1-5]; 2:pg43:07:014[IN-BOOK]; 3:pg43:01:020[IN-BOOK-CH1-5]; 4:pg43:07:009[IN-BOOK]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 1 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - Q12: small rank 3, scaled gold_rank_display 14, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:09:020[IN-BOOK]; 2:pg43:06:006[IN-BOOK]; 3:pg43:02:007[IN-BOOK-CH1-5]; 4:pg43:02:003[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 4 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H04: small rank 4, scaled gold_rank_display 9, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:01:017[IN-BOOK-CH1-5]; 2:pg43:07:014[IN-BOOK]; 3:pg43:07:010[IN-BOOK]; 4:pg43:07:001[IN-BOOK]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H18: small rank 2, scaled gold_rank_display 9, T5 PASS, tags ['IN-BOOK-CH1-5']; displacing 1:pg43:02:021[IN-BOOK-CH1-5]; 2:pg43:04:006[IN-BOOK-CH1-5]; 3:pg43:05:029[IN-BOOK-CH1-5]; 4:pg43:02:015[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H20: small rank 3, scaled gold_rank_display 14, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:06:001[IN-BOOK]; 2:pg43:08:088[IN-BOOK]; 3:pg43:04:002[IN-BOOK-CH1-5]; 4:pg43:04:004[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H23: small rank 3, scaled gold_rank_display 7, T5 PASS, tags ['IN-BOOK-CH1-5']; displacing 1:pg43:04:015[IN-BOOK-CH1-5]; 2:pg43:04:013[IN-BOOK-CH1-5]; 3:pg43:01:021[IN-BOOK-CH1-5]; 4:pg43:02:046[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - H29: small rank 2, scaled gold_rank_display 7, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:05:022[IN-BOOK-CH1-5]; 2:pg43:08:035[IN-BOOK]; 3:pg43:05:038[IN-BOOK-CH1-5]; 4:pg43:02:001[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - F09: small rank 4, scaled gold_rank_display 9, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:09:020[IN-BOOK]; 2:pg43:02:007[IN-BOOK-CH1-5]; 3:pg43:02:003[IN-BOOK-CH1-5]; 4:pg43:06:002[IN-BOOK]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - F10: small rank 1, scaled gold_rank_display 5, T5 PASS, tags ['IN-BOOK-CH1-5']; displacing 1:pg43:01:020[IN-BOOK-CH1-5]; 2:pg43:02:018[IN-BOOK-CH1-5]; 3:pg43:02:046[IN-BOOK-CH1-5]; 4:pg43:02:049[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking
  - F14: small rank 4, scaled gold_rank_display 8, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:05:029[IN-BOOK-CH1-5]; 2:pg43:02:042[IN-BOOK-CH1-5]; 3:pg43:03:001[IN-BOOK-CH1-5]; 4:pg43:08:043[IN-BOOK]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking

BRK-3
  stage:           retrieve
  symptom:         same scaled run, lost question F17 (small gold rank 4, scaled gold_rank_display 10).
  threshold:       DEGRADED (2.7)
  root cause:      RRF RANK-GAP SHIFT (no change in the gold's relative order among original chunks in either list): the gold's dense rank among the 151 original chunks is 16 -> 16 and its BM25 rank among them 4 -> 4, but in the full lists 19 new chunks rank above it in the dense list and 7 in the BM25 list (dense rank 16 -> 35, BM25 4 -> 11), and RRF's 1/(60+rank) is non-linear, so inserting new chunks between two original chunks changes their fused order. In the fused ranking 4 new chunks (all #43 chapters 6-10) and 5 original chunks sit above the gold. OBSERVED from the diagnostic; the mechanism statement is INFERRED.
  class:           EXPLAINED-NOT-A-DEFECT
  fix:             none (class EXPLAINED-NOT-A-DEFECT)
  verification:    none
  files touched:   none
  - F17: small rank 4, scaled gold_rank_display 10, T5 PASS, tags ['IN-BOOK', 'IN-BOOK-CH1-5']; displacing 1:pg43:04:004[IN-BOOK-CH1-5]; 2:pg43:08:026[IN-BOOK]; 3:pg43:06:001[IN-BOOK]; 4:pg43:02:043[IN-BOOK-CH1-5]; TS-LIST-FRAGMENT: none among the displacing top-4 chunks; 0 list fragment(s) ranked above the gold in the BM25 list only, 0 in the dense list, 0 in the fused ranking

BRK-4
  stage:           harness
  symptom:         cf4_scan.py stepd could not read the harness output cf4-stepd.scaled.json (scores.scaled.json holds only Q/H/F per_question; the Q17-Q20 top 4 are in the harness's own questions[].top4[] format).
  threshold:       none
  root cause:      integration mismatch between lane H's output format and lane F's Step D input contract (cf4_scan.py cmd_stepd read only per_question / cf4_step_d).
  class:           FIXED
  fix:             cf4_scan.py cmd_stepd: +3 lines mapping questions[].top4[].id to ranking_top4 (path lab-01-document-assistant/wp7/cf4_scan.py; before sha256 e9d068d0f358526f80b235371b2b628eebc3fc183fb957dd7947aff63f98723b, after sha256 30742c3ec75625e3831e42ef429cda69f5da1f5c0e83a41fa31342b2143990d9); the reader now sees the same ids the harness recorded.
  verification:    cf4_scan.py stepd ... exit 0 'stepD: flagged=0 tomsawyer_list=0'
  files touched:   lab-01-document-assistant/wp7/cf4_scan.py

BRK-5
  stage:           can-fail
  symptom:         first canfail run: B4 NOT_AS_EXPECTED (copy 3: scan_ok False) although store_scan.py exited 1 and printed 'PROBLEM 2039: vector must have 512 components, got 511' (first result kept in wp7-canfail-record.json first_run_kept and notes canfail-record.first-run.json).
  threshold:       none
  root cause:      harness bug in canfail_suite.py: the B4 copy-3 check required the record id in the PROBLEM line, but store_scan.py names a record by its 1-based line number (2039 = the corrupted record's line); the corruption itself was detected (check exit 1, T5.store_scan FAIL, A4: FAIL (T5)).
  class:           FIXED
  fix:             canfail_suite.py B4: accept the record id or the 'PROBLEM <line>:' prefix, still requiring the 511-component message (path lab-01-document-assistant/wp7/canfail_suite.py; before sha256 dfe75bcf56f9ef7dab8e83ecd8af8f00c1f7f1e33bd87a445b765d02a87879fb, after sha256 7b9d61115ae318c8eccb06c9b3fdec484940984b51a481457a54f4dc10ad164f); no rule, limit or expected value changed.
  verification:    canfail run --only B4 -> B4 AS_EXPECTED (all three copies: harness exit non-zero, T5 FAIL on the named item, A4: FAIL (T5))
  final:      canfail_suite.py sha256 b09f6da0...491f after the review round 1 U1 edit (F6: _parse_proof and run_u1 only); no B1-B5 logic changed; whole suite (control, B1-B5) re-run, all AS_EXPECTED
  files touched:   lab-01-document-assistant/wp7/canfail_suite.py

Scratch stores under `wp7/output/canfail/` remain on disk (git-ignored per SA ruling 3) rather than deleted before commit: this is the alternative 7.1 itself names (`wp7/.gitignore`), not a departure; no effect on any number. (The on-disk, hash-pinned `breakage-log.json` keeps the earlier wording.)
