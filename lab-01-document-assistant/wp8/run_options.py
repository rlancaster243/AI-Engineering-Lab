#!/usr/bin/env python3
"""WP-8 Step 2 lane B2: scoring driver for Option 1 / Option 2 / combined, determinism, latency/RSS, statistics.

Subcommands (run in this order; every arm is scored ONCE, no parameter is tuned):
    smoke            reranker load + graph check + 5-pair synthetic smoke check (3.2, 3.4)      -> reranker-smoke.json
    score opt1|opt2  1-alone (selected change, rerank off) / 2-alone (unmodified c, rerank on)  -> rank.<arm>.jsonl
    orth             section 4 orthogonality checks (a)-(c); `score opt12` refuses unless they pass
    score opt12      combined (selected change gives the pool, rerank on)                       -> rank.opt12.jsonl
    determinism      two fresh processes re-score everything; compare digests (3.4)             -> determinism.json
    latency          warm-up + 5 timed passes, single thread, peak RSS, per arm (3.4)           -> latency-rss.json
    stats            5.2-5.5 per arm, combined, DEV-9 (section 6), predictions                  -> stats.json, diff.*, diffs.md
Run with ``/workspace/wenv/bin/python -B``.  No network, no live embedder (recorded query vectors).
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import os
import struct
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "wp7"))
import scale_harness  # noqa: E402,F401  (keeps eval/harness.py as 'harness')
import rerank as R  # noqa: E402
import variants as V  # noqa: E402

_spec = importlib.util.spec_from_file_location("wp8_harness", os.path.join(_HERE, "harness.py"))
H = importlib.util.module_from_spec(_spec)
sys.modules["wp8_harness"] = H
_spec.loader.exec_module(H)
sh, OUT, RAW = H.sh, H.OUT, H.RAW

PINS = os.path.join(OUT, "reranker-pins.json")
DIGESTS = os.path.join(OUT, "rerank-digests.json")
ARMS = {"opt1": ("1-alone", "off", True), "opt2": ("2-alone", "on", False), "opt12": ("1+2", "on", True)}  # name: label, rerank, uses change
GAP_NOTE = "pool = top 20 of the first stage; batch 1, no padding, max_length 512, raw float32 logit"


def selected_change():
    sel = json.load(open(os.path.join(OUT, "selection.json"), encoding="utf-8"))
    return sel["chosen_change"]


def rank_path(arm):
    return os.path.join(OUT, f"rank.{arm}.jsonl")


# ----------------------------------------------------------------------------- pipeline (both switches independent)
class Track:
    """Wraps a scorer, recording per pair whether the pair was truncated at 512 tokens (3.3)."""

    def __init__(self, inner):
        self.inner, self.flags = inner, []

    def reset(self):
        self.flags = []

    def score(self, query, text):
        before = self.inner.truncated
        v = self.inner.score(query, text)
        self.flags.append(self.inner.truncated > before)
        return v


class ReplayScorer:
    """Returns recorded logits keyed by (query, text); used only by the orthogonality check (c)."""

    def __init__(self, table):
        self.table = table

    def score(self, query, text):
        return self.table[(query, text)]


def first_stage(ctx, c, change, text):
    """Full id ranking of the first stage for ``hybrid_change`` (none = the unmodified RrfRetriever)."""
    if change == "none":
        return [h["id"] for h in c.retrieve(text, len(ctx["records"]))]
    pairs = ctx["dense"]._raw_cosines(text)
    return [r[1] for r in ctx["engine"].hybrid_rows(change, text, pairs)]


def run_arm(ctx, c, change, mode, scorer):
    """(rows, logits_rows, summary).  ``change`` x ``mode`` are independent config switches."""
    texts = {r["id"]: r["text"] for r in ctx["records"]}
    tr = Track(scorer) if scorer is not None and hasattr(scorer, "truncated") else scorer
    rows, logits_rows, pairs, trunc, gold_in_pool, gold_trunc = [], [], 0, 0, 0, 0
    for _s, q in ctx["ordered"]:
        qid, text = q["id"], q["question"]
        ids = first_stage(ctx, c, change, text)
        extra = {}
        if mode == "on":
            new, logits = R.rerank("on", ids, texts, text, tr)
            logits_rows.append(logits)
            flags = getattr(tr, "flags", [])
            gpos = next((n for n, i in enumerate(ids[:R.POOL_K]) if ctx["sha_of"][i] == ctx["gold"][qid]), None)
            pairs += len(flags)
            trunc += sum(flags)
            extra = {"n_trunc": sum(flags), "gold_pool_pos": None if gpos is None else gpos + 1,
                     "gold_trunc": None if gpos is None or not flags else bool(flags[gpos])}
            if gpos is not None:
                gold_in_pool += 1
                gold_trunc += 1 if extra["gold_trunc"] else 0
            ids = new
        rows.append(H.question_row(qid, ids, ctx["gold"][qid], ctx["sha_of"], **extra))
    return rows, logits_rows, {"pairs": pairs, "truncated_pairs": trunc, "gold_in_pool": gold_in_pool, "gold_truncated": gold_trunc}


def top20_digest(rows):
    return hashlib.sha256(("\n".join(",".join(r["top20"]) for r in rows) + "\n").encode("utf-8")).hexdigest()


def write_hex(arm, rows, logits_rows):
    os.makedirs(RAW, exist_ok=True)
    p = os.path.join(RAW, f"logits.{arm}.hex")
    with open(p, "w", encoding="ascii", newline="\n") as fh:
        for r, lg in zip(rows, logits_rows):
            fh.write(r["id"] + " " + "".join(R.logits_hex(lg)) + "\n")
    return p


def read_hex(arm):
    out = {}
    for ln in open(os.path.join(RAW, f"logits.{arm}.hex"), encoding="ascii"):
        qid, h = ln.split()
        out[qid] = list(struct.unpack(">%df" % (len(h) // 8), bytes.fromhex(h)))
    return out


def load_digests():
    return json.load(open(DIGESTS, encoding="utf-8")) if os.path.isfile(DIGESTS) else {}


def new_scorer():
    return R.OnnxCrossEncoder(pins_path=PINS)


# ----------------------------------------------------------------------------- smoke (3.2, 3.4)
SMOKE_PAIRS = [("how many legs does a spider have", "A spider has eight legs and two main body segments."),
               ("how many legs does a spider have", "The stock market closed higher on Tuesday after strong earnings reports."),
               ("what is the boiling point of water at sea level", "Water boils at 100 degrees Celsius at sea level."),
               ("what is the boiling point of water at sea level", "Mount Everest is the tallest mountain above sea level."),
               ("who wrote the novel 1984", "George Orwell wrote the dystopian novel Nineteen Eighty-Four, published in 1949.")]


def cmd_smoke():
    sc = new_scorer()
    sess = sc.session
    graph = {"inputs": [[i.name, i.type, [str(x) for x in i.shape]] for i in sess.get_inputs()],
             "outputs": [[o.name, o.type, [str(x) for x in o.shape]] for o in sess.get_outputs()],
             "providers": sess.get_providers()}
    oshape = sess.get_outputs()[0].shape
    graph_ok = len(oshape) == 2 and oshape[1] == 1 and sorted(sc.input_names) == ["attention_mask", "input_ids", "token_type_ids"]
    v1 = [sc.score(q, t) for q, t in SMOKE_PAIRS]  # raises on a runtime shape other than (1,1)
    v2 = [sc.score(q, t) for q, t in SMOKE_PAIRS]
    repeat = R.logits_hex(v1) == R.logits_hex(v2)
    sane = v1[0] > v1[1] and v1[2] > v1[3]
    ntok = [len(sc.tok.encode(q, t).ids) for q, t in SMOKE_PAIRS]
    rec = {"graph": graph, "graph_ok": graph_ok, "runtime_output_shape": [1, 1], "pairs": len(SMOKE_PAIRS), "tokens": ntok,
           "logits": [float(format(x, ".7g")) for x in v1], "logits_hex": R.logits_hex(v1), "repeatable_bitwise": repeat,
           "relevant_above_irrelevant": sane, "benchmark_pairs": 0, "truncated_in_smoke": sc.truncated,
           "pass": bool(graph_ok and repeat and sane), "pins": json.load(open(PINS))["sha256"]}
    H.dump1(os.path.join(OUT, "reranker-smoke.json"), rec)
    print(json.dumps({k: rec[k] for k in ("graph_ok", "repeatable_bitwise", "relevant_above_irrelevant", "pass", "logits")}))
    return 0 if rec["pass"] else 1


# ----------------------------------------------------------------------------- scoring
def cmd_score(arm, rescore=False):
    label, mode, uses = ARMS[arm]
    if os.path.exists(rank_path(arm)) and not rescore:
        print(f"rank.{arm}.jsonl exists: single-run policy, refusing to re-score (pass --rescore to override)")
        return 1
    change = selected_change() if uses else "none"
    if arm == "opt12":
        o = json.load(open(os.path.join(OUT, "orthogonality.json"), encoding="utf-8"))
        if not o["pass"]:
            print("1+2 NOT REPORTED: orthogonality failed", o["failed"])
            return 1
    gates = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
    if not gates["all_pass"]:
        print("gates not PASS: STOP")
        return 1
    ctx = H.load_ctx()
    c = H.build_c(ctx)
    scorer = new_scorer() if mode == "on" else None
    t0 = time.perf_counter()
    rows, logits_rows, summ = run_arm(ctx, c, change, mode, scorer)
    secs = time.perf_counter() - t0
    if arm == "opt2":  # the pool of the unmodified c must equal the parity-proved baseline top 20
        base = {r["id"]: r for r in H.read_jsonl(os.path.join(OUT, "baseline.top20.jsonl"))}
        # reranking only permutes the pool: same id set in every question
        bad = [r["id"] for r in rows if sorted(r["top20"]) != sorted(base[r["id"]]["top20"])]
        if bad:
            print("pool differs from baseline top 20:", bad)
            return 1
    H.dump_jsonl(rank_path(arm), rows)
    dg = load_digests()
    entry = {"label": label, "change": change, "rerank": mode, "top20_sha256": top20_digest(rows),
             "rank_file_sha256": H.sha256_file(rank_path(arm)), "scoring_seconds": round(secs, 1), **summ}
    if mode == "on":
        p = write_hex(arm, rows, logits_rows)
        entry.update({"logits_sha256": R.logits_digest(logits_rows), "logits_hex_file_sha256": H.sha256_file(p),
                      "logits_hex_file": "output/raw/" + os.path.basename(p) + " (git-ignored)"})
    dg[arm] = entry
    H.dump1(DIGESTS, dg)
    tot = H.totals(rows, "QHF")
    print(arm, label, "hits", tot["hits"], "mrr", tot["mrr_exact"], "secs", round(secs, 1), summ)
    return 0


# ----------------------------------------------------------------------------- orthogonality (section 4 a-c)
def same_rows(x, y):
    return [(r["id"], r["gold_rank"], r["gold_rank_display"], r["gold_full_rank"], r["top20"]) for r in x] == \
           [(r["id"], r["gold_rank"], r["gold_rank_display"], r["gold_full_rank"], r["top20"]) for r in y]


def orth_result():
    """Section 4 checks (a)-(c) computed from the code path used for scoring (first_stage / run_arm); no file is written."""
    change = selected_change()
    ctx = H.load_ctx()
    c = H.build_c(ctx)
    texts = {r["id"]: r["text"] for r in ctx["records"]}
    out = {"change": change}
    # (a) the two switches are independent config fields: separate signatures; every combination runs; a constant scorer
    #     (ties -> first-stage order) makes rerank=on equal rerank=off for each hybrid_change.
    # R1a M3: the scoring path is first_stage(ctx, c, change, text) -> Engine.hybrid_rows, then run_arm(..., change, mode, scorer);
    # the signatures of those functions (not of HybridRetriever, which scoring does not use) are inspected.
    p_h = set(inspect.signature(first_stage).parameters) | set(inspect.signature(V.Engine.hybrid_rows).parameters)
    p_a = set(inspect.signature(run_arm).parameters)
    p_r = set(inspect.signature(R.rerank).parameters)
    const = R.StubScorer(lambda _q, _t, _n: 0.0)
    combos, ok_combo = {}, True
    for ch in ("none", change):
        off, _ = run_arm(ctx, c, ch, "off", None)[0:2]
        on, _, _ = run_arm(ctx, c, ch, "on", const)
        eq = same_rows(off, on)
        combos[ch] = eq
        ok_combo &= eq
    out["a"] = {"pass": bool("change" in p_h and "mode" not in p_h and "mode" in p_r and "change" not in p_r
                             and {"change", "mode"} <= p_a and ok_combo),
                "scoring_path": "run_arm -> first_stage -> Engine.hybrid_rows",
                "hybrid_params": sorted(p_h), "run_arm_params": sorted(p_a), "rerank_params": sorted(p_r),
                "constant_scorer_on_equals_off": combos}
    # (b) the reranker reads only the pool: ids + texts (+ the query); no first-stage score argument anywhere
    sig_s = list(inspect.signature(R.OnnxCrossEncoder.score).parameters)
    out["b"] = {"pass": bool(sig_s == ["self", "query", "text"] and not [p for p in p_r if "score" in p and p != "scorer"]),
                "scorer_score_params": sig_s, "rerank_params": sorted(p_r)}
    # (c) rerank off: 1+2 == 1-alone exactly; hybrid none: 1+2 == 2-alone exactly (2-alone logits replayed, nothing re-scored)
    off, _, _ = run_arm(ctx, c, change, "off", None)
    r1 = H.read_jsonl(rank_path("opt1"))
    c1 = same_rows(off, r1)
    base = {r["id"]: r for r in H.read_jsonl(os.path.join(OUT, "baseline.top20.jsonl"))}
    lg = read_hex("opt2")
    table = {}
    for _s, q in ctx["ordered"]:
        for i, v in zip(base[q["id"]]["top20"], lg[q["id"]]):
            table[(q["question"], texts[i])] = v
    on_none, _, _ = run_arm(ctx, c, "none", "on", ReplayScorer(table))
    r2 = H.read_jsonl(rank_path("opt2"))
    c2 = same_rows(on_none, r2)
    out["c"] = {"pass": bool(c1 and c2), "off_equals_1alone": c1, "none_equals_2alone": c2}
    out["pass"] = all(out[k]["pass"] for k in "abc")
    out["failed"] = [k for k in "abc" if not out[k]["pass"]]
    return out


def cmd_orth():
    out = orth_result()
    H.dump1(os.path.join(OUT, "orthogonality.json"), out)
    print({k: out[k]["pass"] for k in "abc"}, "pass", out["pass"])
    return 0 if out["pass"] else 1


def overlap_logits_check():
    """Supplementary (after 1+2 is scored): pairs scored in both arms have byte-identical logits (pool-only dependence)."""
    ctx = H.load_ctx()
    texts = {r["id"]: r["text"] for r in ctx["records"]}
    base = {r["id"]: r for r in H.read_jsonl(os.path.join(OUT, "baseline.top20.jsonl"))}
    c = H.build_c(ctx)
    l2, l12 = read_hex("opt2"), read_hex("opt12")
    same = diff = 0
    for _s, q in ctx["ordered"]:
        qid = q["id"]
        pool2 = dict(zip(base[qid]["top20"], l2[qid]))
        pool12 = first_stage(ctx, c, selected_change(), q["question"])[:R.POOL_K]
        for i, v in zip(pool12, l12[qid]):
            if i in pool2:
                same += struct.pack(">f", pool2[i]) == struct.pack(">f", v)
                diff += struct.pack(">f", pool2[i]) != struct.pack(">f", v)
    o = json.load(open(os.path.join(OUT, "orthogonality.json"), encoding="utf-8"))
    o["overlap_pairs_identical"], o["overlap_pairs_different"] = same, diff
    H.dump1(os.path.join(OUT, "orthogonality.json"), o)
    print("overlap pairs identical", same, "different", diff)
    return 0 if diff == 0 else 1


# ----------------------------------------------------------------------------- determinism (3.4), fresh processes
def cmd_verify_one():
    ctx = H.load_ctx()
    c = H.build_c(ctx)
    out = {}
    for arm in ("opt1", "opt2", "opt12"):
        label, mode, uses = ARMS[arm]
        if arm == "opt12" and not os.path.isfile(rank_path("opt12")):
            continue
        rows, lg, _ = run_arm(ctx, c, selected_change() if uses else "none", mode, new_scorer() if mode == "on" else None)
        out[arm] = {"top20_sha256": top20_digest(rows)}
        if mode == "on":
            out[arm]["logits_sha256"] = R.logits_digest(lg)
    print("VERIFY " + json.dumps(out, sort_keys=True))
    return 0


def cmd_determinism():
    runs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "verify-one"], capture_output=True, text=True)
        line = [x for x in r.stdout.splitlines() if x.startswith("VERIFY ")]
        if r.returncode or not line:
            print("verify process failed:", r.stderr[-500:])
            return 1
        runs.append(json.loads(line[0][7:]))
    dg = load_digests()
    committed = {a: {k: dg[a][k] for k in ("top20_sha256", "logits_sha256") if k in dg[a]} for a in runs[0]}
    res = {"processes": 2, "run1": runs[0], "run2": runs[1], "committed": committed, "run1_equals_run2": runs[0] == runs[1],
           "equals_committed": runs[0] == committed == runs[1]}
    res["pass"] = bool(res["run1_equals_run2"] and res["equals_committed"])
    H.dump1(os.path.join(OUT, "determinism.json"), res)
    print("determinism pass", res["pass"], "run1==run2", res["run1_equals_run2"], "==committed", res["equals_committed"])
    return 0 if res["pass"] else 1


# ----------------------------------------------------------------------------- latency / RSS (3.4)
def cmd_latency_one(arm):
    t0 = time.perf_counter()
    state0 = sh.machine_state()
    ordered, _ = sh.load_questions()
    _m, records = H.read_store(H.STORE)
    emb = sh.MergedRecordedEmbedder([sh.SEEN_VECTORS, sh.FRESH_VECTORS])
    dense = H.Retriever(records, emb)
    c = V.fusion.RrfRetriever(dense, V.lexical.Bm25Retriever(records))
    engine = V.Engine(records, H.read_store(H.SMALL_STORE)[1]) if arm == "opt12" else None
    change = selected_change()
    scorer = new_scorer()
    texts = {r["id"]: r["text"] for r in records}
    load_s = time.perf_counter() - t0
    qs = [q["question"] for _s, q in ordered]

    def one(text):
        a = time.perf_counter_ns()
        if arm == "opt2":
            ids = [h["id"] for h in c.retrieve(text, R.POOL_K)]
        else:
            ids = [r[1] for r in engine.hybrid_rows(change, text, dense._raw_cosines(text))[:R.POOL_K]]
        b = time.perf_counter_ns()
        _new, lg = R.rerank("on", ids, texts, text, scorer)
        e = time.perf_counter_ns()
        return (b - a) / 1e6, (e - b) / 1e6, (e - a) / 1e6, lg

    for t in qs:  # warm-up pass, untimed
        one(t)
    ret, rr, tot, digs = [], [], [], []
    for _p in range(5):
        lgs = []
        for t in qs:
            a, b, cc, lg = one(t)
            ret.append(a), rr.append(b), tot.append(cc), lgs.append(lg)
        digs.append(R.logits_digest(lgs))
    rss = sh.peak_rss_self()
    res = {"arm": arm, "retrieve_only": sh.latency_summary(ret), "rerank_added": sh.latency_summary(rr),
           "total_query": sh.latency_summary(tot), "passes_timed": 5, "warmup_passes": 1, "questions": len(qs),
           "samples": len(rr), "peak_rss_bytes": rss, "load_seconds": round(load_s, 2), "pass_logits_sha256": digs,
           "passes_identical": len(set(digs)) == 1, "state_before": state0, "state_after": sh.machine_state()}
    print("LAT " + json.dumps(res, sort_keys=True))
    return 0


def cmd_latency():
    out = {"threads": {"intra_op": 1, "inter_op": 1}, "versions": sh.versions(), "budgets": {"added_p50_ms": 1000, "added_p95_ms": 2000, "rss_bytes": 1073741824},
           "baseline": {"query_scaled_p50_ms": 138.06, "peak_rss_bytes": 375017472,
                        "note": "WP-7 baseline p50 includes live query embedding; WP-8 timings use recorded query vectors (retrieve_only = c with recorded vectors)"},
           "arms": {}}
    for arm in ("opt2", "opt12"):
        if arm == "opt12" and not os.path.isfile(rank_path("opt12")):
            continue
        r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "latency-one", arm], capture_output=True, text=True)
        line = [x for x in r.stdout.splitlines() if x.startswith("LAT ")]
        if r.returncode or not line:
            print("latency process failed:", r.stderr[-500:])
            return 1
        a = json.loads(line[0][4:])
        add = a["rerank_added"]
        a["vs_budget"] = {"p50_ok": add["p50"] <= 1000, "p95_ok": add["p95"] <= 2000, "rss_ok": a["peak_rss_bytes"] <= 1073741824}
        out["arms"][arm] = a
        print(arm, "added p50/p95/max", add["p50"], add["p95"], add["max"], "rss", a["peak_rss_bytes"], a["vs_budget"])
    H.dump1(os.path.join(OUT, "latency-rss.json"), out)
    return 0


# ----------------------------------------------------------------------------- statistics (5.2-5.5, section 4, section 6)
def wording(cls, x, low_power):
    return {"GAIN": "gain distinguishable from 0 on this benchmark (regression benchmark, not held out)",
            "POSSIBLE GAIN": f"gain of +{x} hits, can't tell",
            "NO DELTA": "no delta (reported as no delta, not tuned)" + ("; can't tell" if low_power else ""),
            "NO GAIN / LOSS": f"no gain; point estimate {-x:+d} hits, can't tell",
            "HARM": "harm distinguishable from 0"}[cls]


def cmd_stats():
    ss = H.load_score_stats()
    base = {r["id"]: r for r in H.read_jsonl(os.path.join(OUT, "baseline.top20.jsonl"))}
    l14 = set(H.l14_ids())
    arms, rows_of, md = {}, {}, []
    for arm, (label, _m, _u) in ARMS.items():
        if not os.path.isfile(rank_path(arm)):
            continue
        rows = {r["id"]: r for r in H.read_jsonl(rank_path(arm))}
        rows_of[arm] = rows
        st = H.option_stats(base, rows, ss)
        for name, s in st.items():
            if name != "all 76":
                s["class"] = H.classify(s["delta_hit"], *s["boot_hit"], s["newcombe"][1], s["newcombe"][2], s["lost"] + s["gained"])
        a = st["all 76"]
        net = a["opt_hits"] - a["base_hits"]
        a["wording"] = wording(a["class"]["class"], abs(net), a["class"]["low_power"])
        drows = H.diff_rows(base, rows, l14)
        H.dump_jsonl(os.path.join(OUT, f"diff.{arm}.jsonl"), drows)
        md.append(H.diff_md(f"{arm} ({label})", drows, H.rank_dist(base.values()), H.rank_dist(rows.values())))
        counts = {}
        for r in drows:
            counts[r["status"]] = counts.get(r["status"], 0) + 1
        arms[arm] = {"label": label, "stats": st, "status_counts": counts, "rank_dist": H.rank_dist(rows.values()),
                     "gained": [r["id"] for r in drows if r["status"] == "GAINED"], "lost": [r["id"] for r in drows if r["status"] == "LOST"],
                     "L14_recovered": [r["id"] for r in drows if r["status"] == "GAINED" and r["L14"]],
                     "pool_ceiling_display": sum(1 for r in rows.values() if r["gold_rank_display"] is not None),
                     "q_line": H.q_line(st["Q01-Q16"]["opt_hits"])}
    open(os.path.join(OUT, "diffs.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md))
    orth = json.load(open(os.path.join(OUT, "orthogonality.json"), encoding="utf-8")) if os.path.isfile(os.path.join(OUT, "orthogonality.json")) else None
    if "opt12" in rows_of:
        comb = H.combined_report(base, rows_of["opt1"], rows_of["opt2"], rows_of["opt12"], {k: orth[k]["pass"] for k in "abc"})
        comb["pool_ceiling_1alone_display"] = arms["opt1"]["pool_ceiling_display"]
        comb["gained_1"], comb["gained_2"] = arms["opt1"]["gained"], arms["opt2"]["gained"]
        comb["gained_intersection"] = sorted(set(arms["opt1"]["gained"]) & set(arms["opt2"]["gained"]))
        comb["gained_12"] = arms["opt12"]["gained"]
    else:
        comb = {"reported": False, "reason": ["opt12 not scored"]}
    best = H.best_arm([{"name": v["label"], "hits": v["stats"]["all 76"]["opt_hits"], "lost": v["stats"]["all 76"]["lost"]} for v in arms.values()])
    bh = best["hits"]
    dev9 = {"best_arm": best["name"], "best_hits": bh, "verdict": H.verdict_text(bh, ss), "q_line_best": next(v["q_line"] for v in arms.values() if v["label"] == best["name"]),
            "bar_57_of_76": bh >= 57, "bar_12_of_16": {v["label"]: v["stats"]["Q01-Q16"]["opt_hits"] >= 12 for v in arms.values()},
            "baseline_wilson": list(ss.wilson(40, 76)), "dev9_edited": False}
    preds = {}
    s1, s2 = arms["opt1"], arms["opt2"]
    preds["P1"] = {"predicted": "STATS or DIL", "observed": json.load(open(os.path.join(OUT, "selection.json")))["label"], "holds": json.load(open(os.path.join(OUT, "selection.json")))["label"] in ("STATS", "DIL")}
    preds["P2"] = {"predicted": 42, "band": [38, 48], "observed": s1["stats"]["all 76"]["opt_hits"], "in_band": 38 <= s1["stats"]["all 76"]["opt_hits"] <= 48}
    preds["P3"] = {"predicted": 46, "band": [36, 56], "observed": s2["stats"]["all 76"]["opt_hits"], "in_band": 36 <= s2["stats"]["all 76"]["opt_hits"] <= 56}
    g1, l1 = len(s1["gained"]), len(s1["lost"])
    preds["P4"] = {"rule": "opt1 gains <= 6 and loses <= 3", "gained": g1, "lost": l1, "holds": g1 <= 6 and l1 <= 3}
    preds["P5"] = {"rule": "best arm < 57/76", "best_hits": bh, "holds": bh < 57}
    lat = os.path.join(OUT, "latency-rss.json")
    if os.path.isfile(lat):
        la = json.load(open(lat))["arms"]["opt2"]["rerank_added"]["p50"]
        preds["P6"] = {"predicted_ms": 600, "observed_p50_ms": la, "within_budget": la <= 1000}
    out = {"baseline": {"hits": 40, "mrr_exact": "53/152", "rank_dist": H.rank_dist(base.values()), "pool_ceiling_display": sum(1 for r in base.values() if r["gold_rank_display"] is not None)},
           "selected_change": selected_change(), "arms": arms, "combined": comb, "orthogonality_pass": None if orth is None else orth["pass"],
           "dev9": dev9, "predictions": preds, "bootstrap": {"B": 10000, "seed": 70001, "idx": [250, 9749], "reseed_per_subset": True}}
    H.dump1(os.path.join(OUT, "stats.json"), out)
    for arm, v in arms.items():
        a = v["stats"]["all 76"]
        print(arm, v["label"], a["opt_hits"], "d_hit", round(a["delta_hit"], 4), [round(x, 4) for x in a["boot_hit"]], "newc", [round(x, 4) for x in a["newcombe"]],
              "mrr", round(a["delta_mrr"], 4), "b/c/p", a["lost"], a["gained"], round(a["mcnemar_p"], 4), a["class"]["class"], v["rank_dist"])
    print("combined", comb)
    print("dev9", dev9["verdict"]["row"], dev9["best_arm"], bh)
    return 0


def main(argv=None):
    a = argv or sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "smoke":
        return cmd_smoke()
    if cmd == "score":
        return cmd_score(a[1], "--rescore" in a[2:])
    if cmd == "orth":
        return cmd_orth()
    if cmd == "overlap":
        return overlap_logits_check()
    if cmd == "verify-one":
        return cmd_verify_one()
    if cmd == "determinism":
        return cmd_determinism()
    if cmd == "latency-one":
        return cmd_latency_one(a[1])
    if cmd == "latency":
        return cmd_latency()
    if cmd == "stats":
        return cmd_stats()
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (sh.HarnessError, R.RerankError) as exc:
        print("STOP:", exc)
        sys.exit(1)
