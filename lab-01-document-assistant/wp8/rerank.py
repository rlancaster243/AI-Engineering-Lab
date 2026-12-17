#!/usr/bin/env python3
"""WP-8 top-k re-ranking (pre-registration section 3, as amended A1).

* pool = top ``POOL_K`` (20) of the given first-stage ranking; items below keep their order, never promoted;
* order: ``float(format(logit, ".6g"))`` descending, then original rank ascending, then chunk id ascending;
* switch ``rerank`` in {off, on}; ``off`` returns the input unchanged;
* scorers: a stub interface (tests, can-fail suite) and ``OnnxCrossEncoder`` (3.1-3.2, hash-checked, not run in Step 2 lane B1).
"""
from __future__ import annotations

import hashlib
import json
import os
import struct

POOL_K = 20
MODEL_DIR = "/workspace/ai-eng-lab-models/wp8/ms-marco-MiniLM-L-6-v2"
MODEL_SHA = "5d3e70fd0c9ff14b9b5169a51e957b7a9c74897afd0a35ce4bd318150c1d4d4a"
SMALL_FILES = ("tokenizer.json", "config.json", "tokenizer_config.json")
MAX_LEN = 512
SWITCH = ("off", "on")


class RerankError(Exception):
    pass


def rounded_key(x: float) -> float:
    """6-significant-digit rounding used for the tie rule (A1: a float, not a string)."""
    return float(format(x, ".6g"))


def default_key(logit, orig_rank, cid):
    return (-rounded_key(logit), orig_rank, cid)


def rerank_ids(ids, logits, k=POOL_K, key_fn=default_key):
    """Reorder the first ``k`` ids by ``logits`` (list aligned with ``ids[:k]``); the rest are unchanged."""
    pool = list(ids[:k])
    if len(logits) != len(pool):
        raise RerankError(f"{len(logits)} logits for a pool of {len(pool)}")
    order = sorted(range(len(pool)), key=lambda n: key_fn(logits[n], n + 1, pool[n]))
    return [pool[n] for n in order] + list(ids[k:])


class StubScorer:
    """Stub scorer: ``fn(query, text, call_index) -> float`` (call_index counts calls since reset)."""

    def __init__(self, fn):
        self.fn, self.n = fn, 0

    def reset(self):
        self.n = 0

    def score(self, query, text):
        v = self.fn(query, text, self.n)
        self.n += 1
        return float(v)


def list_scorer(logits):
    """Stub returning the given logits in call order (pool order)."""
    return StubScorer(lambda _q, _t, n: logits[n])


def rerank(mode, ids, texts, query, scorer, k=POOL_K, key_fn=default_key):
    """Config switch.  Returns (new ids, pool logits or None).  ``off`` returns the input list unchanged."""
    if mode not in SWITCH:
        raise RerankError(f"rerank must be one of {SWITCH}, got {mode!r}")
    if mode == "off":
        return list(ids), None
    if hasattr(scorer, "reset"):
        scorer.reset()
    logits = [scorer.score(query, texts[i]) for i in ids[:k]]
    return rerank_ids(ids, logits, k, key_fn), logits


def logits_hex(logits):
    """float32 hex of each logit (byte-determinism comparison, 3.4)."""
    return [struct.pack(">f", x).hex() for x in logits]


def logits_digest(rows):
    """sha256 over the float32 hex of every (question, pool item) logit, rows in order."""
    h = hashlib.sha256()
    for logits in rows:
        h.update(("".join(logits_hex(logits)) + "\n").encode("ascii"))
    return h.hexdigest()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_pins(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


class OnnxCrossEncoder:
    """cross-encoder/ms-marco-MiniLM-L-6-v2 fp32 ONNX scorer (3.1-3.2): 1 pair per pass, no padding, raw logit.

    Hashes of ``onnx/model.onnx`` (pinned here) and, unless ``require_pins=False`` (smoke checks), of the three small
    files (pinned in ``reranker-pins.json`` by amendment A2) are checked before every load; a mismatch is a STOP.
    """

    def __init__(self, model_dir=MODEL_DIR, pins_path=None, require_pins=True):
        self.model_dir = model_dir
        self.truncated = 0
        self.pairs = 0
        paths = {"model": os.path.join(model_dir, "onnx", "model.onnx")}
        for f in SMALL_FILES:
            paths[f] = os.path.join(model_dir, f)
        for name, p in paths.items():
            if not os.path.isfile(p):
                raise RerankError(f"reranker-unavailable: {p} missing")
        if sha256_file(paths["model"]) != MODEL_SHA:
            raise RerankError("reranker-unavailable: onnx/model.onnx sha256 mismatch (STOP)")
        if require_pins:
            if not pins_path or not os.path.isfile(pins_path):
                raise RerankError("reranker-pins.json missing: small-file hashes are not pinned (STOP)")
            pins = load_pins(pins_path)
            for f in SMALL_FILES:
                want = pins.get("sha256", pins).get(f)
                if want is None or sha256_file(paths[f]) != want:
                    raise RerankError(f"{f} sha256 does not match the pin (STOP)")
        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self._np = np
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.session = ort.InferenceSession(paths["model"], opts, providers=["CPUExecutionProvider"])
        self.input_names = [i.name for i in self.session.get_inputs()]
        if sorted(self.input_names) != ["attention_mask", "input_ids", "token_type_ids"]:
            raise RerankError(f"unexpected model inputs {self.input_names} (STOP)")
        self.tok = Tokenizer.from_file(paths["tokenizer.json"])
        self.tok.no_padding()
        self.tok.enable_truncation(max_length=MAX_LEN, strategy="only_second")

    def score(self, query, text):
        enc = self.tok.encode(query, text)
        self.pairs += 1
        if enc.overflowing:
            self.truncated += 1
        np = self._np
        feed = {"input_ids": np.array([enc.ids], dtype=np.int64),
                "attention_mask": np.array([enc.attention_mask], dtype=np.int64),
                "token_type_ids": np.array([enc.type_ids], dtype=np.int64)}
        out = self.session.run(None, {k: feed[k] for k in self.input_names})[0]
        if tuple(out.shape) != (1, 1):
            raise RerankError(f"unexpected output shape {out.shape} (STOP)")
        return float(out[0][0])
