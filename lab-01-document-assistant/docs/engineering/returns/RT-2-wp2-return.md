# RT-2 — WP-2 return bundle (TPL-16 shell)

Self-check only. The implementer is not the reviewer the plan names (Russell); no step here is an independent intake check. dsh review sessions are separate model sessions, not independent humans.
Work stopped at the WP-2 checkpoint. WP-3 was not started. Labels: OBSERVED / INFERRED / UNKNOWN / UNTESTED. Runtime: the Mesh computer only (DEV-4).

## Requested (WP-2 fields 1, 3 and 7; field 7 is quoted)
"five chunks printed and readable out of context; every chunk carries source + page + section." Observation: read five printed chunks; scan the chunk output for missing provenance. Check: PO-4's oracle (scan); expected result: 5/5 readable, zero chunks missing provenance. Objective (field 1): a chunker that splits on structure and keeps source + page + section on every chunk (RQ-5, INV-3). Write set: the chunker script in the lab folder. Exclusions: embedding, store, retrieval, generation.
Conflicts between the plan text and decisions already recorded are deviations: no pages in the corpus (DEV-10), a wider write set (DEV-11), acceptance run by the implementer (DEV-12). Russell's three decisions (A-1 waived, DEV-3 confirmed, 12 of 16 retrieval bar) were recorded first (DEV-7 to DEV-9, `decisions-after-plan.md`).

## Attempted
| Item | Owner | Where |
|---|---|---|
| Decisions recorded (commit 1) | w00 | `deviations.md`, `decisions-after-plan.md`, `tests/a1-record.md`, RT-1 addendum |
| Partition and chunker contract (commit 2) | w00 | `lab01-wp2-partition.md`, `lab01-wp2-chunker-contract.md` |
| Chunker | w01 | `chunker/chunker.py`, `chunker/README.md` |
| Chunker tests | w02 | `chunker/tests/test_chunker.py` |
| Provenance scanner (PO-4 oracle) and its tests | w03 | `chunker/provenance_scan.py`, `chunker/tests/test_provenance_scan.py` |
| Chunk output for the excerpt (generated, committed) | w00 | `chunker/output/pg43-chapters-1-5.chunks.jsonl` |
| CI steps added to the approved workflow | w00 | `.github/workflows/ci.yml` |
| Deviations DEV-10 to DEV-12, decisions-after-plan, contract and partition, this return, the evidence files, the session log | w00 | `docs/engineering/` and `docs/engineering/returns/` |
| Lab README and `tests/README.md` (status lines) | w00 | `README.md`, `tests/README.md` |

## Observed (OBSERVED, run on the Mesh computer, 2026-12-15 CT, from the repo root)
- Unit tests: `python3 -B -m unittest discover -s lab-01-document-assistant/chunker/tests` = 97 tests, OK (59 for the chunker, 38 for the scanner); full output in `evidence/wp2-unittest-output.txt`. The chunker suite was written by w02 from the contract before the chunker existed; two of its tests were wrong against the contract (a one-line block directly followed by a non-blank line is one paragraph) and were fixed in the test, not the chunker.
- Chunking the committed excerpt `tests/corpus/pg43-chapters-1-5.txt` gives 151 chunks (9,414 words) in 5 sections (28, 50, 17, 18, 38 chunks), exit 0, nothing skipped or dropped. Every one of the 16 gold passages (Q1 to Q16; Q17 to Q20 have no gold passage, not 20 gold) and the 4 near-miss passages (Q17 to Q20) in `tests/test-set.json` equals exactly one chunk's text, with the same chapter, paragraph number and line range (a test asserts this). Running twice gives byte-identical output, equal to the committed `chunker/output/pg43-chapters-1-5.chunks.jsonl` (sha256 `a9cfd3edda52573457890a60d50c6603aab7bf1421ad453ca22b1ce92538f9a6`).
- Provenance scan (PO-4 oracle) of the committed output: `SUMMARY: 151 chunks, 0 provenance problems` (`evidence/wp2-scan-output.txt`). The scanner does not import the chunker.
- Chunking the whole book `pg43-cleaned-full.txt`: 339 chunks in 10 sections, 13 front-matter paragraphs (title block and contents list) skipped and logged, scan: 0 problems.
- Can-fail checks (integrator, throwaway copy of the committed tree in /tmp; commands and output in `evidence/wp2-can-fail-record.txt`): letting a heading end with a period made 4 tests fail; not restarting the ordinal per section made 17 fail; not removing a leading BOM made 2 fail; reverting the scanner's ordinal resync made 1 fail; the unmutated copy passes all 97. The whole-book run and its scan are in `evidence/wp2-fullbook-output.txt`.
- The five chunks printed with `--show 5` (`evidence/wp2-five-chunks.txt`) are the even sample at indices i*151//5: `pg43-chapters-1-5:01:001` (224 words), `02:003` (49), `02:033` (6), `03:013` (16), `05:008` (14). Size statistics are in `evidence/wp2-chunk-stats.txt`.
- Harness from WP-1 still passes: 102 PASS, 0 FAIL. The plan files still match their manifest hashes.

## Counts
151 chunks from the excerpt; 339 from the whole book. 0 chunks missing source, section or line range in either run. 97 unit tests.

## Class B decisions (one line each, with default)
- Internal script structure: one module, plain functions, JSON lines; default taken.
- Chunk record and id format (`source_id:section:ordinal`, e.g. `pg43-chapters-1-5:01:001`); the plan proposes source + page + section + ordinal; default taken, see DEV-10.
- Heading rule: a one-line, unindented, all-uppercase paragraph without a trailing period. It is a heuristic that fits this Gutenberg text; other layouts may need another rule. Default taken; stated in the chunker README.
- Chunk text is kept verbatim with the original hard line wraps, so a chunk equals its gold passage byte for byte; whitespace normalization, if the embedder wants it, belongs to WP-3.
- Chunk size: none. The chunker is paragraph-unit only (ER-2 option a) and has no size parameter; see the open items.

## Verified
Nothing here is independently verified. The checks are self-checks of structure and reproducibility: ids, provenance fields, verbatim quoting against the test set, determinism. They do not show that the paragraph unit is a good retrieval unit.

## Not attempted / UNTESTED
- **Status update (Dec 15 2026, 10:38 AM CT, after the gate; DEV-13):** Russell answered the two escalations below on card t1763s16945. The readability question: option (a), keep paragraph chunks and judge readability at WP-4 with the retrieval numbers (so it is open for WP-4, with a written threshold required first; nothing was changed in WP-2). DEV-10: accepted. The two entries below are kept as written at the time of the return.
- Whether the five printed chunks are "readable out of context" (field 7): Russell's judgment. My own reading of the sample: the 224-word and 49-word chunks read on their own; the 6-, 14- and 16-word chunks are short dialogue lines (for example "“Jekyll, for instance,” said the lawyer.") that do not make sense without the neighbouring paragraphs. So the expected 5/5 is not reached by my reading, and 63 of the 151 chunks have 20 words or fewer (25 have 10 or fewer; median 25 words). This is a finding for the owner, not something the chunker hides.
- Whether a line range is an acceptable replacement for "page" in the citation and in the PO-4 spot-check (DEV-10).
- Embedding, store, retrieval, generation, the 12-of-16 bar (WP-3 to WP-4): not started.
- XP-2 (the chunk-size experiment): not run; PDQ-4 is unanswered.

## Issues for the owner (escalation candidates; no default chosen, nothing recorded as answered)
1. Short paragraphs. With the ER-2 paragraph unit, many chunks are single dialogue lines. Options for Russell (each changes WP-2 or WP-4): (a) keep paragraph chunks and accept that embedding quality is measured at WP-4; (b) add a merge parameter that joins adjacent whole paragraphs of a section up to N words (never splitting a paragraph), which also answers PDQ-4 but breaks the 1:1 map between chunks and the test set's gold passages; (c) both, as the XP-2 comparison. No size was chosen here.
2. PDQ-4 (chunk-size values for XP-2, owner the user, "by WP-2 start") is still unanswered.
3. DEV-10: line range instead of page.
4. Review pass 3 (session 057c269d, head d2319d4: CLEAN) noted that the public APIs raise UnicodeEncodeError on a text with a lone surrogate (reachable only through JSON escapes such as \ud800; not from strict-UTF-8 source files). Not fixed, not on the WP-2 path: a known limit for the owner.
5. The review-10 nits that were not in files WP-2 changed (the Q17/Q20 audit line range 1668-2522 and clean_raw's lone-CR handling) are still open; the USD rounding in the session log was fixed.

## Local log LD-2
- No WP-2 session was lost or aborted. The w02 tests were written without the chunker present, as the partition says.

## dsh session log
See `dsh-session-log.md` (section "WP-2"): every worker session with model and effort from the request header, steps, runtime, tokens, INFERRED USD. The review sessions of the final head are in the PR body and the final report.

## Review passes 1 and 2 and the round-2 and round-3 fixes (OBSERVED)
Review pass 1 (session da978bdc, deepseek-flash / high, isolated /tmp copy of head 52a1a8d) returned CLEAN with 3 MINOR and 4 NIT, all fixed in round 2: empty sections made the scanner reject valid chunker output (contract clarification 8: the scanner no longer requires section numbers to start at 1 or be gapless), a leading BOM silently lost the first heading (clarification 9: removed), a heading with trailing whitespace after its period was accepted (clarification 10), two tests that could pass on an empty result and the no-op-overwrite test (guards and a sentinel added), the README exit-code list (failed --out write added), and the unrecorded can-fail counts (now an evidence file). Tests went from 87 to 95.

Review pass 2 (session 6eb30356, deepseek-flash / high, isolated /tmp copy of head 2a321d3) returned CLEAN with 1 MINOR and 1 NIT, both fixed in round 3: the scanner resynchronized with max(expected, ordinal + 1) instead of ordinal + 1 as clarification 6 says (a valid continuation after a gap was flagged; w03 fixed it, two regression tests added, 97 tests now), and this section's heading now names the WP-2 fields it summarises. Later review passes are listed in the PR body and the final report.

## Decisions after the gate (Dec 15 2026, 10:38 AM CT)
Mesh DM card t1763s16945, answered by Russell: issue 1 (short paragraphs) = option (a), keep paragraph chunks and judge readability at WP-4 with the retrieval numbers; issue 3 (DEV-10) = accepted. Correction: 16 gold passages each equal one chunk (Q17 to Q20 have no gold passage; their 4 near-miss passages also equal one chunk each). Recorded in DEV-13 and `decisions-after-plan.md`.

