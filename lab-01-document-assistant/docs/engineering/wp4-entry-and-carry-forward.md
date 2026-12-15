# WP-4 entry items and carry-forward notes

Recorded in the WP-3 first commit (Mesh brief 10:39 AM CT Dec 15 2026; items from PA and DRE; Russell's answers on card t1763s16945, 10:38 AM CT, are in DEV-13). Nothing here sets a value that Russell or the WP-4 owner has not set.

## Open entry items (must be closed before WP-4 measures anything)
- **EI-1: a written pass/fail threshold for readability.** WP-2's readability question moved to WP-4 (DEV-13, option a: keep paragraph chunks, judge readability with the retrieval numbers). A written threshold must exist before WP-4 measures. **Status: OPEN. The threshold is NOT set here and the WP-3 implementer does not set it.** Owner: Russell / the WP-4 issuer.
- **EI-2: the embedder choice comes before EI-1** (DRE). The embedder is chosen and measured in WP-3 (`wp3-embedder-choice.md`, DEV-14), so EI-1 can be written against a known input limit and known chunk token counts. The choice is the implementer's recommendation under ER-4 (answered 2026-12-12: local small open model first, no corpus egress); Russell has not named a model.

## Measured facts for EI-1 (OBSERVED, `returns/evidence/wp3-token-limit-check.txt`)
- Confirmed from the committed chunks (`chunker/output/pg43-chapters-1-5.chunks.jsonl`, 151 chunks): the five largest are 844, 458, 420, 359 and 307 words; the largest is `pg43-chapters-1-5:01:008` at lines 77 to 139. (The brief said "307 to 844"; confirmed.)
- Tokenizer of the chosen embedder: that chunk is 1,042 tokens (with [CLS] and [SEP]); the next ones are 558, 509, 476 and 406. The whole book (339 chunks) has the same maximum, 1,042 tokens; the next are 826 and 808.
- The embedder's input limit is 8,192 tokens, so no chunk is over the limit and the token-limit STOP in the brief does not apply. Nothing is truncated: the tokenizer has truncation disabled and ingest refuses (fails loudly) if any chunk exceeds the limit.

## Carry-forward notes (yellow, recorded as given)
- **CF-1: the heading rule is tuned to Gutenberg #43.** A second book needs a fresh check of `chunker.is_heading` before it is chunked (the rule: one-line paragraph, no leading whitespace, at least 3 letters, no lowercase, no trailing period, only letters, spaces and a few punctuation marks).
- **CF-2: chunk ids shift when paragraphs are inserted.** An id is `{source_id}:{section:02d}:{ordinal:03d}`, so inserting or removing a paragraph renumbers the later ones in its section. Ids must not be pinned across corpus edits (for example in a test set); pin on `text_sha256` or on the text instead, and rebuild the store whole after a corpus edit (PD-1: the store is rebuilt, not patched).
