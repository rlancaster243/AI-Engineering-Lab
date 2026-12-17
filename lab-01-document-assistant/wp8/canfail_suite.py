#!/usr/bin/env python3
"""WP-8 can-fail suite C1-C12 (pre-registration 7.3 as amended A1) and the U1 row.

Each row breaks something on a scratch copy (wp8/output/scratch/) and expects the check to detect it; a row where
detection does not occur is NOT_AS_EXPECTED.  No network, no model (the reranker is a stub).
    canfail_suite.py run   -> wp8/output/wp8-canfail-record.json (C1-C12)
    canfail_suite.py u1    -> adds / replaces the U1 row (after the 7.2 after-proof)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import importlib.util  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "wp7"))
import scale_harness  # noqa: E402,F401  (puts eval/ first so eval/harness.py keeps the name 'harness')
import check_pr_size  # noqa: E402
import rerank as R  # noqa: E402
import variants as V  # noqa: E402

# wp8/harness.py shares its file name with eval/harness.py: load it under another module name.
_spec = importlib.util.spec_from_file_location("wp8_harness", os.path.join(_HERE, "harness.py"))
H = importlib.util.module_from_spec(_spec)
sys.modules["wp8_harness"] = H
_spec.loader.exec_module(H)

sh = H.sh
SCRATCH = os.path.join(H.OUT, "scratch")
RECORD = os.path.join(H.OUT, "wp8-canfail-record.json")


# ----------------------------------------------------------------------------- fixtures
def fixture(seed=11, n_orig=30, n_new=45):
    """Synthetic corpus: originals (source s1) + new chunks (s1 and s2); token 'zzz' occurs only in new chunks."""
    rng = random.Random(seed)
    vocab = [f"w{i}" for i in range(40)]
    recs = []
    for n in range(n_orig + n_new):
        new = n >= n_orig
        toks = [rng.choice(vocab[:30] if not new else vocab) for _ in range(rng.randint(8, 30))]
        if new and rng.random() < 0.5:
            toks.append("zzz")
        text = " ".join(toks) + f" uniq{n}"
        recs.append({"id": f"{'s2' if n >= n_orig + 15 else 's1'}:{n:03d}", "text": text, "source_id": "s2" if n >= n_orig + 15 else "s1",
                     "text_sha256": hashlib.sha256(text.encode()).hexdigest()})
    qs = [" ".join(rng.choice(vocab) for _ in range(4)) + " zzz" for _ in range(40)]
    cos = {q: [rng.uniform(-1, 1) for _ in recs] for q in qs}
    return recs, recs[:n_orig], qs, cos


class StubDense:
    def __init__(self, recs, cos):
        self.recs, self.cos = recs, cos

    def _raw_cosines(self, q):
        return list(zip(self.recs, self.cos[q]))


def ids20(rows):
    return [r[1] for r in rows][:20]


def row(rid, ok, expected, measured):
    return {"row": rid, "status": "AS_EXPECTED" if ok else "NOT_AS_EXPECTED", "expected": expected, "measured": measured}


# ----------------------------------------------------------------------------- rows
def c1_c2(ctx, base):
    n = len(ctx["records"])
    ids = [r["id"] for r in ctx["records"]]
    rng = random.Random("wp8-c1")
    hits = 0
    for qid in ctx["gold"]:
        sh_ids = ids[:]
        rng.shuffle(sh_ids)
        hits += H.score_ids(ctx["gold"][qid], sh_ids, ctx["sha_of"])[0] is not None
    true_hits = sum(1 for r in base if r["gold_rank"] is not None)
    r1 = row("C1", hits <= 2 and true_hits == 40, "shuffled hits <= 2 while the true baseline scores 40", f"shuffled hits {hits} of {len(ids)} ids; true baseline {true_hits}")
    dq, shift = sh.derange(ctx["ordered"])
    dgold = {q["id"]: sh.eval_harness.gold_hash(q["gold_passage"]) for _s, q in dq}
    dh = sum(1 for r in base if r["top20"][:4] and any(ctx["sha_of"][i] == dgold[r["id"]] for i in r["top20"][:4]))
    r2 = row("C2", dh <= 7, "deranged-gold hits <= 7 [A1]", f"deranged hits {dh} (shift {shift})")
    return [r1, r2]


def indep_boot(dh, dr, lo=250, hi=9749, rng=None):
    n = len(dh)
    rng = rng or random.Random(70001)
    hv, rv = [], []
    for _ in range(10000):
        idx = [rng.randrange(n) for _ in range(n)]
        hv.append(sum(dh[i] for i in idx) / n)
        rv.append(math.fsum(dr[i] for i in idx) / n)
    hv.sort()
    rv.sort()
    return (hv[lo], hv[hi]), (rv[lo], rv[hi])


def mk_rows(hit_ids, ranks=None):
    ids = [f"{c}{n:02d}" for c, k in (("Q", 16), ("H", 30), ("F", 30)) for n in range(1, k + 1)]
    return {i: {"id": i, "subset": i[0], "gold_rank": (ranks or {}).get(i, 1) if i in hit_ids else None,
                "gold_rank_display": (ranks or {}).get(i, 1) if i in hit_ids else None, "top20": []} for i in ids}


def c3():
    ids = sorted(mk_rows(set()), key=lambda i: ("QHF".index(i[0]), i))
    base = mk_rows(set(ids[:40]))
    gained = ids[40:45]
    opt = mk_rows(set(ids[:40]) | set(gained), {g: r for g, r in zip(gained, (1, 2, 3, 4, 2))})
    st = H.option_stats(base, opt)["all 76"]
    gold_hit = (0.013157894736842105, 0.13157894736842105)
    gold_mrr = (0.006578947368421052, 0.0712719298245614)
    ok_a = (abs(st["delta_hit"] - 5 / 76) < 1e-15 and st["lost"] == 0 and st["gained"] == 5 and st["mcnemar_p"] == 0.0625
            and tuple(st["boot_hit"]) == gold_hit and tuple(st["boot_mrr"]) == gold_mrr)
    ra = row("C3a", ok_a, "delta 5/76, b=0, c=5, p=0.0625, golden bootstrap endpoints", f"delta {st['delta_hit']:.6f} b={st['lost']} c={st['gained']} p={st['mcnemar_p']} hit {st['boot_hit']} mrr {st['boot_mrr']}")
    # C3b: sabotage on a continuous-valued synthetic set so that every sabotage moves an endpoint
    g = random.Random(5)
    dr = [g.uniform(-1, 1) for _ in range(40)]
    dh = [1 if a > 0 else 0 for a in dr]
    ss = H.load_score_stats()
    gold = indep_boot(dh, dr)
    same_as_lib = tuple(ss.paired_bootstrap(dh, dr)[1]) == gold[1]
    same_hit = tuple(ss.paired_bootstrap(dh, dr)[0]) == gold[0]  # R1a N1: hit endpoints too, not only MRR
    flipped = indep_boot([-x for x in dh], [-x for x in dr])[1] != gold[1]
    shifted = indep_boot(dh, dr, 251, 9750)[1] != gold[1]
    r = random.Random(70001)
    indep_boot(dh, dr, rng=r)  # no re-seeding between subsets: the second call continues the stream
    unseeded = indep_boot(dh, dr, rng=r)[1] != gold[1]
    swapped = H.option_stats(opt, base)["all 76"]["delta_hit"] == -5 / 76
    rb = row("C3b", same_as_lib and same_hit and flipped and shifted and unseeded and swapped, "each sabotage (swap, idx 251/9750, no reseed) changes the result and is caught",
             f"lib==indep mrr {same_as_lib} hit {same_hit}; swap flips sign {swapped}/{flipped}; idx shift caught {shifted}; no-reseed caught {unseeded}")
    same = H.option_stats(base, base)["all 76"]
    rc = row("C3c", same["delta_hit"] == 0 and same["lost"] == 0 and same["gained"] == 0 and same["mcnemar_p"] == 1.0 and same["class"]["class"] == "NO DELTA",
             "identical arms: delta 0, b=c=0, p=1, NO DELTA", f"delta {same['delta_hit']} b={same['lost']} c={same['gained']} p={same['mcnemar_p']} class {same['class']['class']}")
    return [ra, rb, rc]


def c4(ctx):
    recs, small, qs, cos = fixture()
    eng = V.Engine(recs, small)
    dense = StubDense(recs, cos)
    # (a) real store: none == unmodified RrfRetriever (top 20, every field) on 76 questions; engine arithmetic == c
    c = sh.fusion.RrfRetriever(ctx["dense"], sh.lexical.Bm25Retriever(ctx["records"]))
    none = V.HybridRetriever(ctx["engine"], ctx["dense"], "none")
    same_a = all(none.retrieve(t, 20) == c.retrieve(t, 20) for t in ctx["qtext"].values())
    # R1a M4: HybridRetriever("none") delegates to an RrfRetriever, so also compare the path scoring uses (Engine.hybrid_rows "none")
    def eng_top(t):
        return [(rid, float(format(f, ".9g"))) for f, rid, _r, _w in ctx["engine"].hybrid_rows("none", t, ctx["dense"]._raw_cosines(t))[:20]]
    same_a = same_a and all(eng_top(t) == [(h["id"], h["score"]) for h in c.retrieve(t, 20)] for t in ctx["qtext"].values())
    g0b = H.gate_g0b(ctx)["pass"]
    # (b) each change differs from none on the fixture; frozen stats == small-store BM25 exactly on the 151-only store
    ranks = {ch: [ids20(eng.hybrid_rows(ch, q, dense._raw_cosines(q))) for q in qs] for ch in V.CHANGES}
    differs = {ch: ranks[ch] != ranks["none"] for ch in ("H-S", "H-D", "H-G")}
    es = V.Engine(ctx["small"], ctx["small"])
    bm = sh.lexical.Bm25Retriever(ctx["small"])
    frozen_eq = all(es.bm25_frozen(t) == bm.raw_scores(t) for t in list(ctx["qtext"].values()))
    # (c) sabotage: parameter ignored -> output equals switch off on the fixture (the 'differs' check fails = detected)
    sab = {"H-S": "global_stats", "H-D": "ignore_L", "H-G": "ignore_constant"}
    caught = {ch: [ids20(eng.hybrid_rows(ch, q, dense._raw_cosines(q), s)) for q in qs] == ranks["none"] for ch, s in sab.items()}
    ok = same_a and g0b and all(differs.values()) and frozen_eq and all(caught.values())
    return row("C4", ok, "none==c on 76 (a); each change differs on fixture + frozen stats == small-store BM25 (b); ignored parameter equals none (c)",
               f"(a) none==c {same_a}, engine==c {g0b}; (b) differs {differs}, frozen==small-store BM25 {frozen_eq}; (c) sabotage equals none {caught}")


def c5():
    pool = [f"c{n:02d}" for n in range(1, 21)]
    texts = {i: i for i in pool}
    run = lambda sc, mode="on", k=20, key=R.default_key: R.rerank(mode, pool, texts, "q", sc, k, key)[0]  # noqa: E731
    a = run(R.list_scorer([float(n) for n in range(1, 21)]))[:4] == pool[::-1][:4]
    b = run(R.list_scorer([0.0] * 20)) == pool
    fav = [0.0] * 19 + [5.0]
    c_ = run(R.list_scorer(fav))[0] == "c20"
    d = run(R.list_scorer(fav), k=4)[0] != "c20"  # a pool of 4 cannot promote rank 20 (and 4 logits are consumed)
    e = run(R.list_scorer([0.0] * 20), "off") == pool
    neg = [-3.2, -0.5, -10.0, -1.2345671, -1.2345674]
    p5, t5 = pool[:5], {i: i for i in pool[:5]}
    f_ok = R.rerank("on", p5, t5, "q", R.list_scorer(neg))[0] == ["c02", "c04", "c05", "c01", "c03"]
    str_key = lambda x, n, i: (format(x, ".6g"), n, i)  # noqa: E731  (sabotage: string compare, ascending of negated is wrong too)
    sab_str = R.rerank("on", p5, t5, "q", R.list_scorer(neg), key_fn=lambda x, n, i: (tuple(-ord(ch) for ch in format(x, ".6g")), n, i))[0] != ["c02", "c04", "c05", "c01", "c03"]
    sab_abs = R.rerank("on", p5, t5, "q", R.list_scorer(neg), key_fn=lambda x, n, i: (-abs(x), n, i))[0] != ["c02", "c04", "c05", "c01", "c03"]
    del str_key
    # byte identity of off: the id list serialises identically
    off_bytes = json.dumps(run(R.list_scorer([1.0] * 20), "off")) == json.dumps(pool)
    ok = all((a, b, c_, d, e, f_ok, sab_str, sab_abs, off_bytes))
    return row("C5", ok, "(a) reversed (b) constant=c order (c) rank-20 to 1 (d) pool 4 caught (e) off identical (f) numeric desc + tie by rank; sabotages caught",
               f"a={a} b={b} c={c_} d={d} e={e} f={f_ok} string-sort caught={sab_str} abs-sort caught={sab_abs} off bytes={off_bytes}")


def c6():
    g = random.Random(9)
    rows = [[g.uniform(-4, 4) for _ in range(20)] for _ in range(76)]
    rows2 = [r[:] for r in rows]
    rows2[10][3] = rows2[10][3] + 1e-6
    d1, d2 = R.logits_digest(rows), R.logits_digest(rows)
    d3 = R.logits_digest(rows2)
    ok = d1 == d2 and d1 != d3 and H.determinism({"d": d1}, {"d": d2})["identical"] and not H.determinism({"d": d1}, {"d": d3})["identical"]
    return row("C6", ok, "noise 1e-6 in one logit changes the sha256 of the hex logits", f"same {d1 == d2}; noisy differs {d1 != d3}")


def c7(ctx, base):
    ref = json.load(open(H.REF_SCALED, encoding="utf-8"))["per_question"]
    os.makedirs(SCRATCH, exist_ok=True)
    cp = os.path.join(SCRATCH, "scores.scaled.edit.json")
    json.dump(ref, open(cp, "w"))
    ref2 = json.load(open(cp))
    clean = [{"id": r["id"], "gold_rank": r["gold_rank"], "gold_rank_display": r["gold_rank_display"], "ranking_top4": r["top20"][:4], "ranking_top20": r["top20"]} for r in base]
    ok0 = H.compare_parity(clean, ref2) == []
    ref2[3]["ranking_top20"] = ref2[3]["ranking_top20"][::-1]  # one ranking edited
    ref2[3]["ranking_top4"] = ref2[3]["ranking_top20"][:4]
    p1 = H.compare_parity(clean, ref2)
    ref3 = json.loads(json.dumps(ref))
    ref3[20]["ranking_top20"][7] = "pg43:00:000"  # one chunk id swapped
    p2 = H.compare_parity(clean, ref3)
    return row("C7", ok0 and bool(p1) and bool(p2), "clean passes; an edited ranking and a swapped id each fail G0", f"clean ok {ok0}; edited problems {len(p1)}; swapped problems {len(p2)}")


def c8(ctx):
    recs, small, qs, cos = fixture()
    eng = V.Engine(recs, small)
    arms = lambda s=None: [eng.arm_rankings(q, list(zip(recs, cos[q])), s) for q in qs]  # noqa: E731
    good = arms()
    # 1. A4 with pg500 (natural) stats equals A0 (fixed point) on real data; the proper A4 differs from A0
    a0 = {t: ids20(ctx["engine"].hybrid_rows("none", t, ctx["dense"]._raw_cosines(t))) for t in ctx["qtext"].values()}
    pr = {t: ctx["engine"].arm_rankings(t, ctx["dense"]._raw_cosines(t)) for t in ctx["qtext"].values()}
    sab_nat = {t: ctx["engine"].arm_rankings(t, ctx["dense"]._raw_cosines(t), "natural_stats")["A4"][:20] for t in ctx["qtext"].values()}
    s1 = all(sab_nat[t] == a0[t] for t in a0) and any(pr[t]["A4"][:20] != a0[t] for t in a0)
    # 2. absent-token idf = ln(304) changes A4 on a fixture with a new-chunk-only token; proper A3b == small-store BM25 on originals
    s2 = [g["A4"] for g in good] != [g["A4"] for g in arms("absent_idf")]
    bm = sh.lexical.Bm25Retriever(small)
    s2b = all(all(eng.bm25_frozen(q)[i] == v for i, v in bm.raw_scores(q).items()) for q in qs)
    # 3. A5 not restricted to the 151 contains outside ids; proper A5 does not
    s3 = any(set(g["A5"]) - eng.orig for g in arms("unrestricted")) and all(set(g["A5"]) <= eng.orig for g in good)
    # 4. A5g with ranks recomputed within the 151 equals A5; proper A5g differs from A5 on the fixture
    s4 = all(g["A5g"] == g["A5"] for g in arms("recompute_ranks")) and any(g["A5g"] != g["A5"] for g in good)
    return row("C8", all((s1, s2, s2b, s3, s4)), "each A4/A5/A5g sabotage is detected (fixed point, fixture difference, outside id, gaps lost)",
               f"A4 natural stats == A0 {s1}; absent-idf A4 differs {s2}; A3b == small BM25 {s2b}; A5 unrestricted has outside ids {s3}; A5g recomputed == A5 {s4}")


def c9():
    src = os.path.join(H.LAB, "tests", "test-set.json")
    os.makedirs(SCRATCH, exist_ok=True)
    cp = os.path.join(SCRATCH, "test-set.copy.json")
    shutil.copyfile(src, cp)
    line = f"{H.sha256_file(cp)}  {os.path.relpath(cp, H.ROOT)}"
    ok0 = H.sha256sum_check([line]) == []
    data = bytearray(open(cp, "rb").read())
    data[100] ^= 0x01
    open(cp, "wb").write(bytes(data))
    bad = H.sha256sum_check([line])
    return row("C9", ok0 and bool(bad), "one flipped byte in a scratch copy makes sha256sum -c fail", f"clean ok {ok0}; flipped fails {bool(bad)}")


def c10():
    d = os.path.join(SCRATCH, "size-repo")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    g = lambda *a: subprocess.run(["git", "-C", d, "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True)  # noqa: E731
    g("init", "-q", "-b", "main")
    open(os.path.join(d, "a.txt"), "w").write("base\n")
    g("add", "-A")
    g("commit", "-q", "-m", "base")
    g("update-ref", "refs/remotes/origin/main", "HEAD")
    g("checkout", "-q", "-b", "wp")
    ok0 = check_pr_size.check(d, "origin/main")["ok"]
    open(os.path.join(d, "big.bin"), "wb").write(b"x" * (300 * 1024))
    g("add", "-A")
    r_file = check_pr_size.check(d, "origin/main")
    g("reset", "-q", "--hard")
    os.remove(os.path.join(d, "big.bin")) if os.path.exists(os.path.join(d, "big.bin")) else None
    open(os.path.join(d, "lines.txt"), "w").write("x\n" * 7501)
    g("add", "-A")
    g("commit", "-q", "-m", "lines")
    r_lines = check_pr_size.check(d, "origin/main")
    open(os.path.join(d, "blob.bin"), "wb").write(os.urandom(1100 * 1024))
    g("add", "-A")
    g("commit", "-q", "-m", "blob")
    g("rm", "-q", "blob.bin")
    g("commit", "-q", "-m", "remove blob")
    r_blob = check_pr_size.check(d, "origin/main")
    cli = subprocess.run([sys.executable, "-B", os.path.join(_HERE, "check_pr_size.py"), "--repo", d], capture_output=True, text=True).returncode
    ok = ok0 and not r_file["ok"] and not r_lines["ok"] and not r_blob["ok"] and cli != 0
    return row("C10", ok, "clean passes; 300 KB file, 7,501 added lines and a >1 MB blob in history each fail (non-zero exit)",
               f"clean ok {ok0}; file fails {not r_file['ok']} ({r_file['problems'][:1]}); lines fail {not r_lines['ok']} ({r_lines['added_lines']}); blob in history fails {not r_blob['ok']}; CLI exit {cli}")


C11_CASES = [((8, 3, 2), "STATS", "H-S"), ((2, 9, 3), "DIL", "H-D"), ((1, 2, 7), "GAP", "H-G"), ((6, 6, 0), "STATS-MIXED", "H-S"),
             ((5, 6, 1), "DIL-MIXED", "H-D"), ((7, 3, 3), "STATS", "H-S"), ((4, 3, 2), "UNRESOLVED", "H-S"), ((3, 4, 1), "UNRESOLVED", "H-D"),
             ((0, 0, 0), "UNRESOLVED", "H-S"), ((0, 0, 3), "UNRESOLVED", "H-G"), ((5, 5, 5), "STATS-MIXED", "H-S"), ((2, 6, 6), "DIL-MIXED", "H-D")]


def c11():
    bad = [c for c in C11_CASES if (H.decide(*c[0])["label"], H.decide(*c[0])["chosen_change"]) != (c[1], c[2])]
    sab = [c for c in C11_CASES if (H.decide(*c[0], tie_order=("GAP", "DIL", "STATS"))["label"], H.decide(*c[0], tie_order=("GAP", "DIL", "STATS"))["chosen_change"]) != (c[1], c[2])]
    return row("C11", not bad and len(sab) >= 1, "every case gives the frozen label/change; swapped tie order changes at least one", f"mismatches {bad}; sabotage changes {len(sab)} cases")


def c12():
    ss = H.load_score_stats()
    cases = [  # (point, lo, hi, nlo, nhi, d) -> class, cant_tell
        ((0.08, 0.02, 0.14, 0.01, 0.15, 10), "GAIN", False), ((-0.08, -0.14, -0.02, -0.15, -0.01, 10), "HARM", False),
        ((5 / 76, 0.013, 0.13, 0.002, 0.13, 5), "POSSIBLE GAIN", True), ((-5 / 76, -0.13, -0.013, -0.13, -0.002, 5), "NO GAIN / LOSS", True),
        ((0.05, -0.01, 0.11, 0.01, 0.1, 8), "POSSIBLE GAIN", True), ((0.0, -0.05, 0.05, -0.06, 0.06, 8), "NO DELTA", True),
        ((-0.05, -0.10, -0.01, -0.12, 0.01, 8), "NO GAIN / LOSS", True)]
    bad = [c for c in cases if (lambda r: (r["class"], r["cant_tell"]))(H.classify(*c[0])) != (c[1], c[2])]
    eq = (H.classify(0.0, -0.04, 0.04, -0.05, 0.05, 8)["equivalence_words_allowed"], H.classify(0.0, -0.06, 0.04, -0.06, 0.05, 8)["equivalence_words_allowed"])
    hw = H.classify(0.08, 0.02, 0.14, 0.01, 0.15, 10)["class"] == "GAIN"  # half-width 0.06 > 0.05 does not block GAIN (A1)
    rows = {57: "A:>=57", 56: "B:54-56", 54: "B:54-56", 53: "C:41-53", 41: "C:41-53", 40: "D:<=40"}
    vbad = [x for x, w in rows.items() if H.verdict_row(x) != w]
    sab = lambda x: "A:>=57" if x >= 58 else "B:54-56" if x >= 55 else "C:41-53" if x >= 42 else "D:<=40"  # noqa: E731
    caught = [x for x, w in rows.items() if sab(x) != w]
    q = H.q_line(12).count("bar met") == 1 and "not met" in H.q_line(11)
    vt = H.verdict_text(57, ss)["wilson"]
    ok = not bad and eq == (True, False) and hw and not vbad and {57, 54, 41} <= set(caught) and q and abs(vt[0] - 0.642) < 0.001
    return row("C12", ok, "each 5.4 class (A1 precedence) and each section 6 row; off-by-one at 57/56, 54/53 caught",
               f"class mismatches {bad}; equivalence (in, out) {eq}; GAIN with half-width>0.05 {hw}; verdict mismatches {vbad}; sabotage caught at {sorted(caught)}; Wilson(57/76) {vt}")


def run_all():
    os.makedirs(SCRATCH, exist_ok=True)
    ctx = H.load_ctx()
    base = H.read_jsonl(os.path.join(H.OUT, "baseline.top20.jsonl"))
    rows = []
    for name, fn in (("C1/C2", lambda: c1_c2(ctx, base)), ("C3", c3), ("C4", lambda: [c4(ctx)]), ("C5", lambda: [c5()]), ("C6", lambda: [c6()]),
                     ("C7", lambda: [c7(ctx, base)]), ("C8", lambda: [c8(ctx)]), ("C9", lambda: [c9()]), ("C10", lambda: [c10()]),
                     ("C11", lambda: [c11()]), ("C12", lambda: [c12()])):
        try:
            rows += fn()
        except Exception as exc:  # noqa: BLE001
            rows.append(row(name, False, "row runs", f"ERROR {type(exc).__name__}: {exc}"))
    return rows


def write_record(rows):
    keep = []
    if os.path.isfile(RECORD):
        keep = [r for r in json.load(open(RECORD))["rows"] if r["row"] == "U1" and not any(x["row"] == "U1" for x in rows)]
    allrows = rows + keep
    H.dump1(RECORD, {"suite": "wp8-canfail", "rows": allrows, "all_as_expected": all(r["status"] == "AS_EXPECTED" for r in allrows)})


def main(argv=None):
    mode = (argv or sys.argv[1:] or ["run"])[0]
    if mode == "run":
        rows = run_all()
    elif mode == "u1":
        probs = H.u1_check()
        rows = [row("U1", not probs, "inputs unchanged: before==after, sha256sum -c, deviations prefix, porcelain limited to allowed paths", f"problems {probs}" if probs else "all unchanged")]
        old = json.load(open(RECORD))["rows"] if os.path.isfile(RECORD) else []
        rows = [r for r in old if r["row"] != "U1"] + rows
    else:
        print(__doc__)
        return 2
    write_record(rows) if mode == "run" else H.dump1(RECORD, {"suite": "wp8-canfail", "rows": rows, "all_as_expected": all(r["status"] == "AS_EXPECTED" for r in rows)})
    for r in rows:
        print(r["row"], r["status"], "|", r["measured"][:230])
    return 0 if all(r["status"] == "AS_EXPECTED" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
