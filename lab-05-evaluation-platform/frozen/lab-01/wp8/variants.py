#!/usr/bin/env python3
"""WP-8 retriever variants: c reproduction, ablation arms (2.1) and hybrid_change switch (2.4 as amended A1).

Only ``wp8/`` code: it calls the unmodified ``candidates/fusion.py`` and ``candidates/lexical.py``
(tokenizer, K1, B, idf formula) and replicates their arithmetic exactly with parameters exposed.
``hybrid_change = none`` delegates to the unmodified ``fusion.RrfRetriever`` (byte for byte).
"""
from __future__ import annotations

import math
import os
import sys
from collections import Counter

_HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(_HERE)
for _sub in ("candidates", "retriever", "store"):
    _p = os.path.join(LAB, _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import fusion  # noqa: E402
import lexical  # noqa: E402

K1, B = lexical.K1, lexical.B
RRF_C = fusion.DEFAULT_CONSTANT  # 60
HG_CONSTANT = 120  # H-G (A1)
HD_L = 20  # H-D
CHANGES = ("none", "H-S", "H-D", "H-G")
ARMS = ("A0", "A1", "A2", "A3i", "A3l", "A3b", "A4", "A5", "A5g", "A6")
SABOTAGES = (None, "ignore_L", "ignore_constant", "global_stats", "absent_idf", "natural_stats",
             "unrestricted", "recompute_ranks")


class Stats:
    """BM25 corpus statistics: n documents, document frequency per token, mean length."""

    def __init__(self, token_lists):
        self.n = len(token_lists)
        self.df = Counter()
        for toks in token_lists:
            for t in set(toks):
                self.df[t] += 1
        self.avgdl = (sum(len(t) for t in token_lists) / self.n) if self.n else 0.0


class Engine:
    """BM25 and RRF arithmetic over ``records`` with selectable statistics."""

    def __init__(self, records, small_records):
        self.records = list(records)
        self.ids = [r["id"] for r in self.records]
        self.pos = {i: n for n, i in enumerate(self.ids)}
        self.src = [r["source_id"] for r in self.records]
        toks = [lexical.bm25_tokenize(r["text"]) for r in self.records]
        self.tf = [Counter(t) for t in toks]
        self.dl = [len(t) for t in toks]
        self.nat = Stats(toks)
        self.small = Stats([lexical.bm25_tokenize(r["text"]) for r in small_records])
        by_src = {}
        for s, t in zip(self.src, toks):
            by_src.setdefault(s, []).append(t)
        self.per_source = {s: Stats(v) for s, v in by_src.items()}
        small_sha = {r["text_sha256"] for r in small_records}
        self.orig = {r["id"] for r in self.records if r["text_sha256"] in small_sha}
        self._idf = {}

    # ---- BM25 -------------------------------------------------------------
    def _idf_of(self, st, token, absent_idf=False):
        key = (id(st), token, absent_idf)
        v = self._idf.get(key)
        if v is None:
            n_t = st.df.get(token, 0)
            if n_t == 0 and not absent_idf:
                v = 0.0
            else:
                v = math.log(1.0 + (st.n - n_t + 0.5) / (n_t + 0.5))
            self._idf[key] = v
        return v

    def bm25(self, question, idf_stats, avgdl_stats, docs=None, absent_idf=False):
        """Positive raw BM25 scores {id: score}; ``idf_stats``/``avgdl_stats``: Stats or callable doc index -> Stats."""
        qt = lexical.bm25_tokenize(question)
        if not qt:
            return {}
        out = {}
        for i in (range(len(self.ids)) if docs is None else docs):
            si = idf_stats(i) if callable(idf_stats) else idf_stats
            sa = avgdl_stats(i) if callable(avgdl_stats) else avgdl_stats
            tf_i, dl = self.tf[i], self.dl[i]
            vals = []
            for t in qt:
                tf = tf_i.get(t, 0)
                if tf == 0:
                    vals.append(0.0)
                    continue
                idf = self._idf_of(si, t, absent_idf)
                vals.append(idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / sa.avgdl)))
            score = math.fsum(vals)
            if score > 0.0:
                out[self.ids[i]] = score
        return out

    def bm25_natural(self, q, docs=None):
        return self.bm25(q, self.nat, self.nat, docs)

    def bm25_per_source(self, q):
        f = lambda i: self.per_source[self.src[i]]  # noqa: E731
        return self.bm25(q, f, f)

    def bm25_frozen(self, q, idf=True, avgdl=True, absent_idf=False):
        return self.bm25(q, self.small if idf else self.nat, self.small if avgdl else self.nat,
                         absent_idf=absent_idf)

    # ---- dense / fusion ---------------------------------------------------
    @staticmethod
    def dense_entries(pairs):
        """pairs: [(record, raw_cosine)] -> [(rounded9, id, raw)] sorted (-rounded, id) as fusion.py."""
        ent = [(float(format(raw, ".9g")), rec["id"], raw) for rec, raw in pairs]
        ent.sort(key=lambda e: (-e[0], e[1]))
        return ent

    @staticmethod
    def lex_order(lex):
        return [i for i, _s in sorted(((i, s) for i, s in lex.items() if s > 0.0), key=lambda x: (-x[1], x[0]))]

    def fuse(self, dense, lex, constant=RRF_C, L=None, cands=None):
        """RRF exactly as ``RrfRetriever`` (ties: raw cosine desc, id) with optional list-depth cutoff ``L`` and
        candidate restriction ``cands`` (ranks always come from the given lists).  Returns [(fused, id, rounded, raw)]."""
        dr = {e[1]: n for n, e in enumerate(dense, 1)}
        lr = {i: n for n, i in enumerate(self.lex_order(lex), 1)}
        rows = []
        for rounded, rid, raw in dense:
            if cands is not None and rid not in cands:
                continue
            fused = 0.0
            if L is None or dr[rid] <= L:
                fused = 1.0 / (constant + dr[rid])
            else:
                fused = 0.0
            rb = lr.get(rid)
            if rb is not None and (L is None or rb <= L):
                fused += 1.0 / (constant + rb)
            rows.append((fused, rid, rounded, raw))
        rows.sort(key=lambda r: (-r[0], -r[3], r[1]))
        return rows

    # ---- hybrid switch ----------------------------------------------------
    def hybrid_rows(self, change, question, pairs, sabotage=None):
        dense = self.dense_entries(pairs)
        if change == "none":
            return self.fuse(dense, self.bm25_natural(question))
        if change == "H-S":
            lex = self.bm25_natural(question) if sabotage == "global_stats" else self.bm25_per_source(question)
            return self.fuse(dense, lex)
        if change == "H-D":
            return self.fuse(dense, self.bm25_natural(question), L=None if sabotage == "ignore_L" else HD_L)
        if change == "H-G":
            return self.fuse(dense, self.bm25_natural(question),
                             constant=RRF_C if sabotage == "ignore_constant" else HG_CONSTANT)
        raise ValueError(f"hybrid_change must be one of {CHANGES}, got {change!r}")

    # ---- ablation arms ----------------------------------------------------
    def arm_rankings(self, question, pairs, sabotage=None):
        """Full id rankings for A1..A6 (A0 is the unmodified c, built by the caller); A6 also gives 'A6b' (BM25)."""
        dense = self.dense_entries(pairs)
        ids_of = lambda rows: [r[1] for r in rows]  # noqa: E731
        nat = self.bm25_natural(question)
        out = {"A1": [e[1] for e in dense], "A2": self.lex_order(nat)}
        out["A3i"] = self.lex_order(self.bm25_frozen(question, idf=True, avgdl=False))
        out["A3l"] = self.lex_order(self.bm25_frozen(question, idf=False, avgdl=True))
        a3b = self.bm25_frozen(question, True, True, absent_idf=(sabotage == "absent_idf"))
        if sabotage == "natural_stats":
            a3b = nat
        out["A3b"] = self.lex_order(a3b)
        out["A4"] = ids_of(self.fuse(dense, a3b))
        orig_docs = [self.pos[i] for i in self.ids if i in self.orig]
        dense_o = [e for e in dense if e[1] in self.orig]
        lex_o = self.bm25_natural(question, docs=orig_docs)
        if sabotage == "unrestricted":
            out["A5"] = ids_of(self.fuse(dense, nat))
        else:
            out["A5"] = ids_of(self.fuse(dense_o, lex_o))
        if sabotage == "recompute_ranks":
            out["A5g"] = ids_of(self.fuse(dense_o, lex_o))
        else:
            out["A5g"] = ids_of(self.fuse(dense, nat, cands=self.orig))
        out["A6"] = [e[1] for e in dense_o]
        out["A6b"] = self.lex_order(lex_o)
        return out


class HybridRetriever:
    """Config switch ``hybrid_change`` in {none, H-S, H-D, H-G}; ``none`` is the unmodified RrfRetriever."""

    def __init__(self, engine, dense, hybrid_change="none", sabotage=None):
        if hybrid_change not in CHANGES:
            raise ValueError(f"hybrid_change must be one of {CHANGES}, got {hybrid_change!r}")
        self.engine, self.dense, self.change, self.sabotage = engine, dense, hybrid_change, sabotage
        self._c = fusion.RrfRetriever(dense, lexical.Bm25Retriever(engine.records)) if hybrid_change == "none" else None

    def retrieve(self, question, k=4):
        if self._c is not None:
            return self._c.retrieve(question, k)
        pairs = self.dense._raw_cosines(question)
        rows = self.engine.hybrid_rows(self.change, question, pairs, self.sabotage)
        by_id = {r["id"]: r for r in self.engine.records}
        return [{"rank": n, "id": rid, "score": float(format(f, ".9g")), "own_score": rounded,
                 "text_sha256": by_id[rid]["text_sha256"], "text": by_id[rid]["text"]}
                for n, (f, rid, rounded, _raw) in enumerate(rows[:k], 1)]
