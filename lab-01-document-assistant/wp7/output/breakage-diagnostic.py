#!/usr/bin/env python3
"""WP-7 Step 2 (run lane): read-only diagnostic naming the cause of each lost question (pre-reg 6).
Uses the committed retriever c (RRF of dense + BM25) over the small store and the scaled store with the
recorded query vectors; never writes a store. Output: output/breakage-diagnostic.json.
Run from the worktree root:  python -B lab-01-document-assistant/wp7/output/breakage-diagnostic.py
"""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import scale_harness as H
from scale_harness import read_store, lexical, fusion, Retriever

cmp = json.load(open(os.path.join(HERE, "score-comparison.json")))
lost = {e["id"]: e for e in cmp["lost_questions"]}
ordered, _ = H.load_questions()
qs = {q["id"]: q for _s, q in ordered}
_m, small = read_store(H.SMALL_STORE)
_m, large = read_store(os.path.join(HERE, "pg500.store"))
old_hashes = {r["text_sha256"] for r in small}
emb = H.MergedRecordedEmbedder([H.SEEN_VECTORS, H.FRESH_VECTORS])

def build(records):
    dense = Retriever(records, emb)
    bm = lexical.Bm25Retriever(records)
    return dense, bm, fusion.RrfRetriever(dense, bm)

def comp_ranks(dense, bm, q):
    pairs = dense._raw_cosines(q)
    d = sorted(((float(format(c, ".9g")), r["id"]) for r, c in pairs), key=lambda t: (-t[0], t[1]))
    dr = {i: n for n, (_c, i) in enumerate(d, 1)}
    s = bm.raw_scores(q)
    b = sorted(((v, i) for i, v in s.items() if v > 0.0), key=lambda t: (-t[0], t[1]))
    br = {i: n for n, (_v, i) in enumerate(b, 1)}
    return dr, br

S, L = build(small), build(large)
by_id_large = {r["id"]: r for r in large}
out = {}
for qid, e in lost.items():
    q = qs[qid]["question"]
    gh = hashlib.sha256(qs[qid]["gold_passage"]["text"].encode("utf-8")).hexdigest()
    gs = next(r["id"] for r in small if r["text_sha256"] == gh)
    gl = next(r["id"] for r in large if r["text_sha256"] == gh)
    row = {"gold_chunk_small": gs, "gold_chunk_large": gl}
    for name, (dense, bm, f), gid in (("small", S, gs), ("large", L, gl)):
        dr, br = comp_ranks(dense, bm, q)
        full = [h["id"] for h in f.retrieve(q, len(dense._records))]
        row[name] = {"fused_rank": full.index(gid) + 1, "dense_rank": dr[gid], "bm25_rank": br.get(gid),
                     "bm25_ranked_chunks": len(br)}
        if name == "large":
            old_only = [i for i in full if by_id_large[i]["text_sha256"] in old_hashes]
            row["large"]["rank_among_original_151_chunks"] = old_only.index(gid) + 1
            top4 = full[:4]
            row["large"]["top4_new_corpus"] = [i for i in top4 if by_id_large[i]["text_sha256"] not in old_hashes]
            row["large"]["top4_original_chunks"] = [i for i in top4 if by_id_large[i]["text_sha256"] in old_hashes]
            row["large"]["new_chunks_above_gold_fused"] = sum(1 for i in full[:full.index(gid)]
                                                              if by_id_large[i]["text_sha256"] not in old_hashes)
            row["large"]["dense_new_above_gold"] = sum(1 for i, n in dr.items() if n < dr[gid]
                                                       and by_id_large[i]["text_sha256"] not in old_hashes)
            row["large"]["bm25_new_above_gold"] = (None if gid not in br else sum(
                1 for i, n in br.items() if n < br[gid] and by_id_large[i]["text_sha256"] not in old_hashes))
            def kind(i):
                r_ = by_id_large[i]
                if r_["text_sha256"] in old_hashes:
                    return "ORIG-151"
                if r_["source_id"] == "pg43":
                    return "PG43-CH6-10"
                t = (r_.get("section") or {}).get("title", "").strip().upper()
                if r_["source_id"] == "pg74" and t in ("CONTENTS", "ILLUSTRATIONS"):
                    return "TS-LIST-FRAGMENT"
                return "OTHER-BOOK-" + r_["source_id"]
            from collections import Counter
            row["large"]["bm25_above_gold_by_kind"] = dict(Counter(kind(i) for i, n in br.items() if gid in br and n < br[gid]))
            row["large"]["dense_above_gold_by_kind"] = dict(Counter(kind(i) for i, n in dr.items() if n < dr[gid]))
            row["large"]["fused_above_gold_by_kind"] = dict(Counter(kind(i) for i in full[:full.index(gid)]))
            row["large"]["top4_kinds"] = [kind(i) for i in top4]
            row["large"]["bm25_rank_among_original_151"] = (None if gid not in br else
                1 + sum(1 for i, n in br.items() if n < br[gid] and by_id_large[i]["text_sha256"] in old_hashes))
            row["large"]["dense_rank_among_original_151"] = 1 + sum(1 for i, n in dr.items() if n < dr[gid]
                                                                    and by_id_large[i]["text_sha256"] in old_hashes)
    r = row["large"]["rank_among_original_151_chunks"]
    row["cause_class"] = ("NEW-CHUNKS-OCCUPY-TOP4" if r <= 4 else "CORPUS-STATISTICS-AND-RANK-GAP-SHIFT-AMONG-ORIGINAL-CHUNKS")
    out[qid] = row
json.dump(out, open(os.path.join(HERE, "breakage-diagnostic.json"), "w"), indent=1, sort_keys=True)
for k, v in out.items():
    print(k, v["cause_class"], "small", v["small"], "large", {a: b for a, b in v["large"].items() if not a.startswith("top4")}, "new_top4", v["large"]["top4_new_corpus"])
