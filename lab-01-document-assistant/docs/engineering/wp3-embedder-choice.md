# WP-3: embedder choice (ER-4) and the token limit

Status: the implementer's recommendation under ER-4, answered 2026-12-12 by Russell as "local embedding model first (small open model on his machine); no corpus egress; a hosted embedder only if local retrieval misses the ER-3 bar, decided then with measurements; the XP-3 swap compares embedders". Russell has not named a model, so this is an implementer choice (WP-3 field 5 lets the implementer decide batching and the store format; the model is ER-4's, class C, so the choice is recorded as DEV-14 for Russell to accept or change).

## Requirement that decides the choice
The largest chunk is 844 words (`01:008`, lines 77 to 139) and must be embedded whole, with no silent truncation and no splitting of paragraphs (splitting would change ids; WP-2 is closed). The brief's stop rule: if the embedder's input limit is below about 1,100 tokens, or any chunk exceeds it, stop and report. Measured (see `returns/evidence/wp3-token-limit-check.txt`): largest chunk = 1,042 tokens.

## Chosen: jinaai/jina-embeddings-v2-small-en, run locally with onnxruntime
- 33M parameters (4 layers, 512 dimensions), Apache-2.0, input limit 8,192 tokens (config `max_position_embeddings` and `model_max_length` 8192, ALiBi positions; `sentence_bert_config.json` `max_seq_length` 8192). The limit is 7.9 times the largest chunk (1,042 tokens), so the STOP condition does not apply.
- Revision `44e7d1d6caec8c883c2d4b207588504d519788d0`; weights file `model.onnx` (130 MB), sha256 `974fdefe71fc9889258f569132b35acae6278874c8d09dbdf7806d23ad0b4497`; tokenizer `tokenizer.json` sha256 `e9f999ac74497843ed9f4303246a8f43d9f100ee8aab8e133667903f447ceb48`.
- Pooling: mean over the attention mask of `last_hidden_state` (the model's own `1_Pooling/config.json`). The numpy pooling was cross-checked against the repo's `model-w-mean-pooling.onnx`: cosine 1.0000000 on ten chunks, max absolute difference 6.3e-7.

## Why this one (smallest that meets the plan and the limit)
- The usual small English models stop at 256 or 512 tokens (all-MiniLM-L6-v2: 256; bge-small-en-v1.5 and snowflake-arctic-embed-s: 512), which is below the 1,042-token chunk, so they would force truncation or splitting; that is exactly the decision the brief reserves for Russell. Not chosen for that reason (not run; the limits are from their published model cards and are not verified here).
- Of the models that accept at least 1,100 tokens, this is the smallest I know of (33M parameters; nomic-embed-text-v1.5 is 137M, bge-m3 568M). Not benchmarked against them: no retrieval has been measured (WP-4); the XP-3 swap test is where embedders get compared.
- It ships an ONNX export, so it runs with `onnxruntime` and the `tokenizers` library only: no PyTorch, no `trust_remote_code` (the PyTorch route needs custom model code downloaded from the hub), no GPU, no network after the one-time download.

## What this does not decide
Retrieval quality (WP-4). The ER-3 bar (12 of 16). Whether a hosted embedder is needed later (ER-4 says only if local misses the bar).
