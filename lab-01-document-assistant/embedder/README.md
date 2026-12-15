# WP-3 embedder

`embedder.py` embeds text with a small local sentence-embedding model and
checks token limits without ever truncating. `fetch_model.py` downloads and
verifies the pinned model weights; it can be run manually or by the conditional
`real-model-check` CI job. The binding specification is
`docs/engineering/lab01-wp3-contract.md`; the model choice is recorded in
`docs/engineering/wp3-embedder-choice.md`.

## The model and why

The model is `jinaai/jina-embeddings-v2-small-en` (Apache-2.0), run from its
ONNX export on the CPU. It produces 512-dimensional embeddings with a
maximum input length of 8,192 tokens, mean pooling over the attention mask and
L2 normalisation. It was chosen because the largest corpus chunk is 1,042
tokens and must be embedded whole: most small English embedding models stop at
256 or 512 tokens, while this one accepts the whole chunk with a wide margin.
It runs with `onnxruntime`, `tokenizers` and `numpy` only (no PyTorch, no GPU,
no network after the weights are downloaded).

The model files live outside the repository, in a directory supplied as
`--model-dir` (for example `/workspace/ai-eng-lab-models/jina-v2-small-en`):
`model.onnx` and `tokenizer.json`.

## Pins live in `model-manifest.json`

`embedder/model-manifest.json` is the single source of truth for the model id,
revision, dimension, token limit, pooling/normalisation settings, ONNX
input/output names, the weight and tokenizer filenames, and each file's sha256
and byte size. The code reads this manifest through `load_manifest()` and does
not hardcode hashes. The pinned runtime versions live in
`embedder/requirements.txt` and are mirrored in the manifest's `runtime`
block.

## Fetch the weights

This is the only code in this folder that touches the network; no test touches
the network (tests call `fetch_model.main` only with `urlopen` patched; the hash
helpers are called directly and do no network I/O). Run it manually on the machine that will run ingest, or let the conditional
`real-model-check` CI job run it:

```
python3 lab-01-document-assistant/embedder/fetch_model.py /workspace/ai-eng-lab-models/jina-v2-small-en
```

The tool downloads every file listed in the manifest from
`https://huggingface.co/<model_id>/resolve/<revision>/<file>` into `DEST_DIR`
(creating it if needed), verifies each download's sha256 and byte size, and
skips a file already present with the right hash and size. A file that fails
verification is deleted and the tool exits 1. To verify an existing download
without the network, use the public helpers `sha256_file(path)` and
`verify_file(path, sha256, size)`.

Exit codes for `fetch_model.py`: `0` all files verified or skipped; `1`
unreadable/invalid manifest, download error, or verification failure; `2`
usage error (not exactly one `DEST_DIR` argument).

## Install the pinned runtime

Only the machine that constructs `LocalOnnxEmbedder` needs the runtime. In a
dedicated Python 3.13 environment:

```
python3 -m pip install -r lab-01-document-assistant/embedder/requirements.txt
```

The versions are pinned (`onnxruntime`, `tokenizers`, `numpy`); see
`requirements.txt` and the manifest's `runtime` block for the exact pins.

## API and exceptions

`embedder.py` uses only the Python 3 standard library at import time.
`LocalOnnxEmbedder` imports `onnxruntime`, `tokenizers` and `numpy` lazily;
`import embedder` does not import them.

- `load_manifest(path=None) -> dict`: reads `model-manifest.json` next to
  `embedder.py` by default. Raises `ModelUnavailableError` if the file is
  missing, is invalid JSON, or lacks valid values for the keys the embedder
  uses.
- `check_token_limits(chunks, embedder) -> list[int]`: calls
  `embedder.count_tokens(chunk["text"])` for every chunk and returns the counts
  in order. If any count exceeds `embedder.max_tokens`, raises `TokenLimitError`
  listing **all** offenders; a limit of zero or negative is a `TokenLimitError`
  for every chunk.
- `TokenLimitError`: attributes `offenders` (`list[tuple[str, int]]` of
  `(id, token_count)`) and `limit` (`int`). Its message lists every offending
  id with its token count and the limit.
- `ModelUnavailableError`: model files missing, sha256 mismatch, runtime not
  installed, or the tokenizer/ONNX session cannot load. In
  `LocalOnnxEmbedder`, file existence and hash checks run **before** importing
  the runtime, so a missing model directory raises `ModelUnavailableError` even
  on a stock python3 without `onnxruntime`.
- `LocalOnnxEmbedder(model_dir, manifest_path=None, verify_hashes=True)`:
  exposes `model_id`, `revision`, `dim`, `max_tokens`, `info()`,
  `count_tokens(text)` and `embed(text)`. `info()` returns the embedder's
  model/pin metadata for the store manifest. The tokenizer is loaded with
  `no_truncation()` and `no_padding()` called explicitly. The ONNX session is
  CPU-only with one intra-op and one inter-op thread for deterministic output.
  `embed(text)` runs one text per call (batch size 1, no padding), feeds int64
  `input_ids`, `attention_mask` and zero `token_type_ids`, reads
  `last_hidden_state`, pools by the attention mask, L2-normalises, and returns
  `dim` finite floats, each formatted as `float(f"{x:.9g}")`.

## Nothing truncates

Truncation and padding are disabled explicitly on the tokenizer.
`count_tokens(text)` is the tokenizer's full count including special tokens.
Any text over `max_tokens` raises `TokenLimitError` (in `embed`, the offending
entry uses the placeholder id `<text>`); it is never shortened, split, or
silently dropped. `check_token_limits` reports every over-limit chunk before
any embedding happens.

## CI

The no-model CI jobs run on a stock `python3` with no `onnxruntime`,
`tokenizers` or `numpy`: they install no packages, download no model and use no
secrets (no network beyond the GitHub actions themselves). Importing `embedder`
(and `fetch_model`) requires only the standard library. Model-dependent tests in
those jobs skip with a reason because no model directory or runtime is provided.

The separate `real-model-check` CI job is conditional: it runs only when the
model pins, the store manifest, the requirements or lockfile, or the workflow
itself changes (and on a run with no usable base commit). It has no secrets and
runs with read-only repository permissions. When it runs, it installs the pinned
runtime from `embedder/requirements-lock.txt`, caches `model-cache` under a key
derived from the two weight sha256 values, and runs `fetch_model.py model-cache`
to download the two pinned public weight files (`model.onnx` and
`tokenizer.json`). Each file is verified by size and sha256 and skipped when
already cached with the right size and hash; the hashes are verified again
before use. It then runs the real-model check and the live model unit tests. No
model files are committed to the repository.

## What this folder does NOT do

- No retrieval, search, ranking, or query pipeline beyond `embed(text)`;
  retrieval and generation belong to later work packets (WP-4).
- No chunking or re-chunking (WP-2 owns the chunker and its records).
- No store writing, ingestion, or token-limit logging policy (the `store/`
  folder and `ingest.py` own those).
- No network at import time or during embedding; `fetch_model.py` is the only
  downloader, run manually or by the conditional `real-model-check` CI job when
  its trigger paths change, and no test touches the network.
- No model download in tests or the no-model CI jobs, and no model files
  committed to the repo (the real-model CI job caches its two verified downloads
  under `model-cache`); no hashes hardcoded outside `model-manifest.json`.
- No truncation, paragraph splitting, smaller-model fallback, batching, GPU
  execution, hosted API, or reading/writing of environment secrets.
