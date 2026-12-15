# WP-4 entry items and carry-forward notes

Recorded in the WP-3 first commit (Mesh brief 10:39 AM CT Dec 15 2026; items from PA and DRE; Russell's answers on card t1763s16945, 10:38 AM CT, are in DEV-13). Nothing here sets a value that Russell or the WP-4 owner has not set.

## Open entry items (must be closed before WP-4 measures anything)
- **EI-1: a written pass/fail threshold for readability.** WP-2's readability question moved to WP-4 (DEV-13, option a: keep paragraph chunks, judge readability with the retrieval numbers). A written threshold must exist before WP-4 measures. **Status: CLOSED at WP-4 (1:01 PM CT Dec 15 2026, DEV-19; see the section at the end of this file).** The original WP-3 status line was: OPEN, threshold not set by the WP-3 implementer. Owner: Russell / the WP-4 issuer.
- **EI-2: the embedder choice comes before EI-1** (DRE). The embedder is chosen and measured in WP-3 (`wp3-embedder-choice.md`, DEV-14), so EI-1 can be written against a known input limit and known chunk token counts. The choice is the implementer's recommendation under ER-4 (answered 2026-12-12: local small open model first, no corpus egress); Russell has not named a model.

## Measured facts for EI-1 (OBSERVED, `returns/evidence/wp3-token-limit-check.txt`)
- Confirmed from the committed chunks (`chunker/output/pg43-chapters-1-5.chunks.jsonl`, 151 chunks): the five largest are 844, 458, 420, 359 and 307 words; the largest is `pg43-chapters-1-5:01:008` at lines 77 to 139. (The brief said "307 to 844"; confirmed.)
- Tokenizer of the chosen embedder: that chunk is 1,042 tokens (with [CLS] and [SEP]); the next ones are 558, 509, 476 and 406. The whole book (339 chunks) has the same maximum, 1,042 tokens; the next are 826 and 808.
- The embedder's input limit is 8,192 tokens, so no chunk is over the limit and the token-limit STOP in the brief does not apply. Nothing is truncated: the tokenizer has truncation disabled and ingest refuses (fails loudly) if any chunk exceeds the limit.

## Carry-forward notes (yellow, recorded as given)
- **CF-1: the heading rule is tuned to Gutenberg #43.** A second book needs a fresh check of `chunker.is_heading` before it is chunked (the rule: one-line paragraph, no leading whitespace, at least 3 letters, no lowercase, no trailing period, only letters, spaces and a few punctuation marks).
- **CF-2: chunk ids shift when paragraphs are inserted.** An id is `{source_id}:{section:02d}:{ordinal:03d}`, so inserting or removing a paragraph renumbers the later ones in its section. Ids must not be pinned across corpus edits (for example in a test set); pin on `text_sha256` or on the text instead, and rebuild the store whole after a corpus edit (PD-1: the store is rebuilt, not patched).

## EI-1 CLOSED by Russell's decision relayed by Mesh, 1:01 PM CT Dec 15 2026 (the answer card text was not seen by the implementer; DEV-19)
The readability pass line is the ER-3 bar alone: at least 12 of the 16 answerable questions are HITs (DEV-9). There is no subgroup gate and no subgroup readout. The written line and the exact definition of a HIT are in `wp4-measurement-protocol.md`, committed before any measurement. EI-2 is closed too: the embedder stays `jinaai/jina-embeddings-v2-small-en` (DEV-14 resolved); embedders are compared later in XP-3, which first needs a bigger gold set.

## Open items for later work packets (recorded from the gate seats, relayed 1:01 PM CT Dec 15 2026; NOT implemented in WP-4)
- **CF-3 (PA): grow the gold set before WP-7.** The 95% interval on 12/16 is about 48% to 93%, so 16 questions cannot separate a pass from a fail with confidence. Owner: before WP-7 starts.
- **CF-4 (Examiner): in WP-7 Q17, Q19 and Q20 may become answerable from later chapters.** The gold set and the 16-question count must be redone before WP-7 measures.
- **CF-5 (DRE): the 12/16 bar never scores refusals.** WP-5 and WP-6 need their own refusal pass line (PO-3 has "every unanswerable question refused" but WP-4's bar does not touch it).
- **CF-6: WP-5 and WP-6 get planted bad citations with a known count** that the citation checker must catch (can-fail for PO-2).
- **CF-7: the WP-8 reproducibility check must use a cosine tolerance, not byte identity** (WP-4 already does this for its own vector checks).
