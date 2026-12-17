#!/usr/bin/env python3
"""WP-8 harness: protected-set proof (7.2), gates G0-G4/G1b (8.1), ablation diagnostic + selection (2.1),
and the pure scoring/statistics/decision logic used later (5.2-5.5, section 6, 4, 3.4).

Usage (from anywhere; writes only under wp8/output/):
    harness.py proof-before | proof-after | gates | diagnostic | stats --base F --arm F --name N --outdir D --allow-real
Run with ``/workspace/wenv/bin/python -B``.  No network, no live embedder, no reranker model.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(_HERE)
ROOT = os.path.dirname(LAB)
for _p in (os.path.join(LAB, "wp7"), _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import scale_harness as sh  # noqa: E402  (WP-7 helpers, read-only)
import variants  # noqa: E402
from retriever import Retriever  # noqa: E402
from store import read_store  # noqa: E402

OUT = os.path.join(_HERE, "output")
RAW = os.path.join(OUT, "raw")
STORE = os.path.join(_HERE, "store-copy", "pg500.store")
WP7_WT = "/workspace/swarm/wt/claude/lab01-wp7/lab-01-document-assistant"
REF_SCALED = os.path.join(WP7_WT, "wp7", "output", "scores.scaled.json")
REF_SCALED_SHA = "8e3a46e641dfbad0bf87d1df78e707edd5897379f1324a339f86819c29152aed"
STORE_SHA = {"records.jsonl": "9dc5516061a0209cace73f91060704fdefcee8d3a6a0a708a4746de4b7fd5d1b",
             "manifest.json": "18ec97f9944359dd1fa8eb493355e5ef9b28f013954880823b48a9996c137411"}
SCORE_STATS_SHA = "d8a78e686a70d0f63430c2541cd1c86f2d99456f1c5c0bbd1ccedd1e7e14f627"
BREAKAGE_DIAG = os.path.join(LAB, "wp7", "output", "compact", "breakage-diagnostic.json")
BREAKAGE_DIAG_SHA = "93b8436649a43e867d44850d6cfbf4c40f060a332f6de4cb715892ceca1aba71"
SMALL_STORE = sh.SMALL_STORE
BASE_COMMIT = "cd8e5774df8f610412289dbe0ed0fe833d90d160"
DEV_PREFIX_LINES, DEV_PREFIX_SHA = 385, "fe59464733207b263d22e88599836418fcce2cc228c8bfb0d53dfa792f97f518"
W7_PROOF = os.path.join(LAB, "wp7", "output", "unchanged-proof.txt")
PROOF = os.path.join(OUT, "unchanged-proof.txt")
ALLOWED_PREFIXES = ("lab-01-document-assistant/wp8/", "lab-01-document-assistant/docs/engineering/wp8-preregistration.md",
                    "lab-01-document-assistant/docs/engineering/wp8-record.md",
                    "lab-01-document-assistant/docs/engineering/deviations.md")
SUBSET_NAMES = [("Q01-Q16", "Q"), ("H01-H30", "H"), ("F01-F30", "F"), ("seen-46", "QH"), ("all 76", "QHF")]
EQUIV = 4 / 76

# 7.2 protected table (path relative to repo root, sha256); WP-7 untracked files use absolute paths.
_L = "lab-01-document-assistant/"
PROTECTED_72 = {
    _L + "tests/test-set.json": "5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4",
    _L + "tests/test-set-heldout.json": "9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad",
    _L + "tests/test-set-fresh.json": "f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465",
    _L + "store/output/pg43-chapters-1-5.store/records.jsonl": "eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1",
    _L + "store/output/pg43-chapters-1-5.store/manifest.json": "8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62",
    _L + "candidates/fusion.py": "6dce135ef5a7c2619c0c4f3fab009d6b09a07c73f4e116a0d50c3692a901f8f8",
    _L + "candidates/lexical.py": "dc8ed7843ed9a402ce8030f75fcb826de099c3191a87bc02bb22d319b6c05751",
    _L + "candidates/output/step4/a.seen-query-vectors.jsonl": "9807de3b3b65cc8440b0e83caf1238b85ccc75331a9f775dbc210eb4a8f8ffa0",
    _L + "candidates/output/step5/c.fresh-query-vectors.jsonl": "fdea5b525c88b797fb0a94db520ccf03409d55e74c4666d83167a6a43b6bf6b2",
    _L + "wp7/score_stats.py": SCORE_STATS_SHA,
    _L + "wp7/scale_harness.py": "e547d65df4de5ecb84ca9f1cbc94a45c0d5d6bb8f70f02897269ab4af0d9caa7",
    _L + "wp7/thresholds.py": "a4357c0aa86c227b0656b52889caddac4d611266d2bf9a6838b9bd347622d2af",
    _L + "wp7/canfail_suite.py": "b09f6da011f1ea664a7fe461cdb45259639aecb05c8c77be30030fc936e6491f",
    _L + "wp7/cf4_scan.py": "30742c3ec75625e3831e42ef429cda69f5da1f5c0e83a41fa31342b2143990d9",
    _L + "wp7/output/breakage-log.md": "c0e8be808203fdb009262f6a4b8d14957a31171b3638b6e2bd122363b3154857",
    _L + "wp7/output/compact/breakage-diagnostic.json": BREAKAGE_DIAG_SHA,
    _L + "retriever/retriever.py": "e1259cc6bc342a8eddaeff84765066d2dbe48066d6bcefa496d16c1800bbd5cf",
    _L + "docs/engineering/wp7-preregistration.md": "edaababb6dbe3156b85b3d59bf86fdd05cf99b7eb8d08dc614e7ba97b9cd7913",
    _L + "docs/engineering/wp7-record.md": "849081ae6b002bfc4032cc2f923e2d150eb56e616e04ccadc24e6b0550c6b371",
    _L + "wp7/output/scores.scaled.txt": "a58b1d1b209eae0068f4ac28a70cfc687191f130cdeb26a7e50d9107f5ce806a",
    _L + "wp7/output/scores.small.txt": "1015c39a938e35f381f7892b326c62b1db63c99f74df6bb75ebdaa638c6c0031",
    _L + "wp7/output/untracked-artifacts.sha256": "6109348fee63fa0d91bf8c3d6e7988090326919d9c97eb695db7d01e7470ab3f",
    _L + "wp7/output/score-comparison.md": "0942bf26d131875404cbea6ad9dfb476b485c9472bed99462924f6bbc39177cf",
    REF_SCALED: REF_SCALED_SHA,
    WP7_WT + "/wp7/output/scores.small.json": "33eb0d3926ee39032d699d774257c5107f17ad7f7474404bca69455663a9dce8",
    WP7_WT + "/wp7/output/pg500.store/records.jsonl": STORE_SHA["records.jsonl"],
    WP7_WT + "/wp7/output/pg500.store/manifest.json": STORE_SHA["manifest.json"],
    _L + "wp8/store-copy/pg500.store/records.jsonl": STORE_SHA["records.jsonl"],
    _L + "wp8/store-copy/pg500.store/manifest.json": STORE_SHA["manifest.json"],
}


# ----------------------------------------------------------------------------- small helpers
def sha256_file(p):
    return sh.sha256_file(p)


def dump1(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(obj, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n")


def dump_jsonl(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n")


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(ln) for ln in fh if ln.strip()]


def abspath_of(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def load_score_stats():
    if sha256_file(os.path.join(LAB, "wp7", "score_stats.py")) != SCORE_STATS_SHA:
        raise sh.HarnessError("wp7/score_stats.py sha256 mismatch (STOP)")
    import score_stats
    return score_stats


# ----------------------------------------------------------------------------- scoring primitives
def score_ids(gold_sha, ids_full, sha_of):
    """(gold_rank top4 | None, gold_rank_display top20 | None, gold full rank | None) for an id ranking."""
    full = None
    for n, i in enumerate(ids_full, 1):
        if sha_of[i] == gold_sha:
            full = n
            break
    gr = full if full is not None and full <= 4 else None
    gd = full if full is not None and full <= 20 else None
    return gr, gd, full


def question_row(qid, ids_full, gold_sha, sha_of, **extra):
    gr, gd, full = score_ids(gold_sha, ids_full, sha_of)
    row = {"id": qid, "subset": qid[0], "gold_rank": gr, "gold_rank_display": gd, "gold_full_rank": full,
           "top20": ids_full[:20]}
    row.update(extra)
    return row


def totals(rows, codes):
    sel = [r for r in rows if r["subset"] in codes]
    hits = sum(1 for r in sel if r["gold_rank"] is not None)
    from fractions import Fraction
    s = sum((Fraction(1, r["gold_rank"]) for r in sel if r["gold_rank"] is not None), Fraction(0))
    m = s / len(sel) if sel else Fraction(0)
    return {"n": len(sel), "hits": hits, "mrr_exact": f"{m.numerator}/{m.denominator}", "mrr": float(m)}


# ----------------------------------------------------------------------------- context (store, questions, cosine cache)
class RecordingDense(Retriever):
    """The unmodified dense Retriever, recording raw cosines per question (store order) into ``self.cache``."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.cache = {}

    def _raw_cosines(self, question):
        pairs = super()._raw_cosines(question)
        self.cache[question] = [raw for _r, raw in pairs]
        return pairs


class CachedDense:
    """Replays cosines recorded by RecordingDense (same values, no recomputation)."""

    def __init__(self, records, cache):
        self.records, self.cache = records, cache

    def _raw_cosines(self, question):
        return list(zip(self.records, self.cache[question]))


def store_hash_check():
    bad = [n for n, want in STORE_SHA.items() if sha256_file(os.path.join(STORE, n)) != want]
    if bad:
        raise sh.HarnessError(f"store-copy hash mismatch: {bad} (STOP)")


def cache_path():
    return os.path.join(RAW, "cosines.json")


def load_ctx(genuine=False):
    """Questions, records, small records, Engine, dense (genuine RecordingDense or hash-keyed cache)."""
    store_hash_check()
    ordered, _ = sh.load_questions()
    _m, records = read_store(STORE)
    _m2, small = read_store(SMALL_STORE)
    emb = sh.MergedRecordedEmbedder([sh.SEEN_VECTORS, sh.FRESH_VECTORS])
    key = {"store": STORE_SHA["records.jsonl"], "v1": sha256_file(sh.SEEN_VECTORS), "v2": sha256_file(sh.FRESH_VECTORS)}
    ctx = {"ordered": ordered, "records": records, "small": small, "emb": emb, "key": key,
           "sha_of": {r["id"]: r["text_sha256"] for r in records},
           "gold": {q["id"]: sh.eval_harness.gold_hash(q["gold_passage"]) for _s, q in ordered},
           "qtext": {q["id"]: q["question"] for _s, q in ordered}, "engine": variants.Engine(records, small)}
    if genuine:
        ctx["dense"] = RecordingDense(records, emb)
    else:
        cp = cache_path()
        if not os.path.isfile(cp):
            raise sh.HarnessError("cosine cache absent: run `harness.py gates` first (genuine pass)")
        doc = json.load(open(cp, encoding="utf-8"))
        if doc["key"] != key:
            raise sh.HarnessError("cosine cache key mismatch (STOP)")
        ctx["dense"] = CachedDense(records, doc["cos"])
    return ctx


def save_cache(ctx):
    os.makedirs(RAW, exist_ok=True)
    with open(cache_path(), "w", encoding="utf-8") as fh:
        json.dump({"key": ctx["key"], "cos": ctx["dense"].cache}, fh)


def build_c(ctx):
    """Retriever c: unmodified RrfRetriever over the (recording or cached) dense retriever and Bm25Retriever."""
    return sh.fusion.RrfRetriever(ctx["dense"], sh.lexical.Bm25Retriever(ctx["records"]))


# ----------------------------------------------------------------------------- G0 parity (pure) and gates
def compare_parity(replay, ref):
    """Replay vs reference per-question lists: gold ranks, top-4 and top-20 ids.  Returns problem strings."""
    problems = []
    ref_by = {q["id"]: q for q in ref}
    for q in replay:
        r = ref_by.get(q["id"])
        if r is None:
            problems.append(f"{q['id']}: missing in reference")
            continue
        if (q["gold_rank"], q["gold_rank_display"]) != (r["gold_rank"], r["gold_rank_display"]):
            problems.append(f"{q['id']}: gold rank {q['gold_rank']}/{q['gold_rank_display']} != "
                            f"{r['gold_rank']}/{r['gold_rank_display']}")
        if q["ranking_top4"] != r["ranking_top4"]:
            problems.append(f"{q['id']}: top-4 ids differ")
        if q["ranking_top20"] != r["ranking_top20"]:
            problems.append(f"{q['id']}: top-20 ids differ")
    if len(replay) != len(ref):
        problems.append(f"{len(replay)} replayed vs {len(ref)} reference questions")
    return problems


def gate_g0(ctx, ref_path=REF_SCALED):
    if sha256_file(ref_path) != REF_SCALED_SHA:
        raise sh.HarnessError("scores.scaled.json sha256 mismatch (STOP)")
    ref = json.load(open(ref_path, encoding="utf-8"))
    c = build_c(ctx)
    hashes = sh.seen_set.store_corpus_hashes(ctx["records"])
    _sets, per_q, tot = sh.run_scoring(c, ctx["ordered"], hashes, {"gate": "G0"})
    problems = compare_parity(per_q, ref["per_question"])
    want = {"all": (40, "53/152"), "Q": (9, "37/96"), "H": (16, "7/20"), "F": (15, "59/180")}
    for k, (h, m) in want.items():
        if (tot[k]["hits"], tot[k]["mrr_exact"]) != (h, m):
            problems.append(f"{k}: {tot[k]['hits']} {tot[k]['mrr_exact']} != {h} {m}")
    rows = [question_row(p["id"], p["ranking_top20"], ctx["gold"][p["id"]], ctx["sha_of"]) for p in per_q]
    return {"pass": not problems, "problems": problems, "hits": tot["all"]["hits"], "mrr_exact": tot["all"]["mrr_exact"],
            "subsets": {k: [tot[k]["hits"], tot[k]["mrr_exact"]] for k in ("Q", "H", "F", "seen46", "all")},
            "ref_sha256": REF_SCALED_SHA, "questions": len(per_q)}, rows


def gate_g0b(ctx):
    """Extra: engine arithmetic at c parameters equals the unmodified RrfRetriever on the full ranking (all 76)."""
    c = sh.fusion.RrfRetriever(CachedDense(ctx["records"], ctx["dense"].cache), sh.lexical.Bm25Retriever(ctx["records"]))
    n = len(ctx["records"])
    bad = []
    for qid, text in ctx["qtext"].items():
        full = [h["id"] for h in c.retrieve(text, n)]
        mine = [r[1] for r in ctx["engine"].hybrid_rows("none", text, ctx["dense"]._raw_cosines(text))]
        if full != mine:
            bad.append(qid)
    return {"pass": not bad, "mismatch": bad}


def gate_g1(ctx):
    cnt = {i: sum(1 for h in ctx["sha_of"].values() if h == g) for i, g in ctx["gold"].items()}
    bad = [i for i, c in cnt.items() if c != 1]
    return {"pass": not bad and len(cnt) == 76, "n": len(cnt), "not_unique": bad}


def gate_g1b(ctx):
    pg = {}
    for h in ctx["sha_of"].values():
        pg[h] = pg.get(h, 0) + 1
    small = [r["text_sha256"] for r in ctx["small"]]
    bad = [h[:12] for h in small if pg.get(h, 0) != 1]
    return {"pass": not bad and len(small) == 151 and len(set(small)) == 151, "n_small": len(small),
            "distinct": len(set(small)), "not_exactly_one": bad, "orig_ids_in_engine": len(ctx["engine"].orig)}


def gate_g2(ctx):
    bad = []
    for qid, t in ctx["qtext"].items():
        try:
            v = ctx["emb"].embed(t)
            if len(v) != 512:
                bad.append(qid)
        except Exception:  # noqa: BLE001
            bad.append(qid)
    return {"pass": not bad, "missing_or_wrong_dim": bad}


def hash_check(entries):
    """entries: [(sha, path)] -> list of mismatches (missing file counts)."""
    bad = []
    for want, p in entries:
        fp = abspath_of(p)
        if not os.path.isfile(fp):
            bad.append([p, "missing"])
        elif sha256_file(fp) != want:
            bad.append([p, "sha256 mismatch"])
    return bad


def gate_g3():
    ent = [(h, p) for p, h in PROTECTED_72.items()]
    return {"pass": not (b := hash_check(ent)), "checked": len(ent), "bad": b}


def gate_g4():
    ent = [(h, p) for p, h in PROTECTED_72.items() if "/tests/test-set" in p or p.startswith(_L + "tests/")]
    return {"pass": not (b := hash_check(ent)), "checked": len(ent), "bad": b}


def cmd_gates(_a):
    ctx = load_ctx(genuine=True)
    g0, rows = gate_g0(ctx)
    save_cache(ctx)
    ctx2 = load_ctx()
    gates = {"G0": g0, "G0b_engine_parity": gate_g0b(ctx2), "G1": gate_g1(ctx2), "G1b": gate_g1b(ctx2),
             "G2": gate_g2(ctx2), "G3": gate_g3(), "G4": gate_g4()}
    gates["all_pass"] = all(g["pass"] for g in gates.values())
    dump1(os.path.join(OUT, "gates.json"), gates)
    dump_jsonl(os.path.join(OUT, "baseline.top20.jsonl"), rows)
    for k, v in gates.items():
        if isinstance(v, dict):
            print(k, "PASS" if v["pass"] else "FAIL", {a: b for a, b in v.items() if a in ("hits", "mrr_exact", "subsets", "problems", "mismatch", "bad", "not_unique", "not_exactly_one")})
    print("all_pass", gates["all_pass"])
    return 0 if gates["all_pass"] else 1


# ----------------------------------------------------------------------------- protected-set proof (7.2)
def w7_before_entries():
    sec, out = None, []
    for ln in open(W7_PROOF, encoding="utf-8").read().splitlines():
        if ln.startswith("## "):
            sec = ln
        elif sec and sec.startswith("## before") and len(ln) > 66 and ln[64:66] == "  ":
            out.append((ln[:64], ln[66:]))
    return out


def protected_entries():
    """Ordered [(sha, path)]: every W7 before-list entry plus the 7.2 table plus .github files (current hashes)."""
    seen, ent = set(), []
    for want, p in w7_before_entries():
        seen.add(p)
        alt = os.path.join(os.path.dirname(WP7_WT), p)  # untracked WP-7 files (corpus) live only in the WP-7 worktree
        ent.append((want, alt if not os.path.isfile(os.path.join(ROOT, p)) and os.path.isfile(alt) else p))
    for p, want in PROTECTED_72.items():
        if p not in seen:
            seen.add(p)
            ent.append((want, p))
    gh = subprocess.run(["git", "-C", ROOT, "ls-files", ".github"], capture_output=True, text=True).stdout.split()
    for p in gh:
        if p not in seen:
            ent.append((sha256_file(os.path.join(ROOT, p)), p))
    return ent


def deviations_prefix():
    p = os.path.join(LAB, "docs", "engineering", "deviations.md")
    data = open(p, "rb").read()
    lines = data.split(b"\n")
    pre = b"\n".join(lines[:DEV_PREFIX_LINES]) + b"\n"
    return {"lines_total": data.count(b"\n"), "sha256_total": hashlib.sha256(data).hexdigest(),
            "prefix_sha256": hashlib.sha256(pre).hexdigest(), "prefix_ok": hashlib.sha256(pre).hexdigest() == DEV_PREFIX_SHA}


def git_out(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True).stdout.strip()


def porcelain_outside_allowed():
    out = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"], capture_output=True, text=True).stdout.splitlines()
    return [ln for ln in out if not any(ln[3:].startswith(a) for a in ALLOWED_PREFIXES)]


def render_section(name, ent):
    return f"## {name}\n" + "".join(f"{h}  {p}\n" for h, p in ent)


def sha256sum_check(lines):
    """Run `sha256sum -c` (from the repo root) on 'hash  path' lines; returns list of failing lines."""
    r = subprocess.run(["sha256sum", "-c", "--quiet", "-"], cwd=ROOT, input="\n".join(lines) + "\n",
                       capture_output=True, text=True)
    return [ln for ln in (r.stdout + r.stderr).splitlines() if ln.strip()] if r.returncode else []


def cmd_proof(which):
    os.makedirs(OUT, exist_ok=True)
    ent = protected_entries()
    # hashes recorded in the snapshot are the CURRENT file hashes; pinned values are checked separately
    cur = [(sha256_file(abspath_of(p)) if os.path.isfile(abspath_of(p)) else "MISSING" + "0" * 57, p) for _h, p in ent]
    pinned_bad = [p for (h, p), (w, _p) in zip(cur, ent) if h != w]
    text = open(PROOF, encoding="utf-8").read() if os.path.isfile(PROOF) else ""
    now = [f"git HEAD {git_out('rev-parse', 'HEAD')}", f"base {BASE_COMMIT}",
           f"entries {len(cur)}; pinned-value mismatches at this snapshot: {len(pinned_bad)}"]
    dp = deviations_prefix()
    dev = [f"deviations.md lines={dp['lines_total']} sha256={dp['sha256_total']}",
           f"first {DEV_PREFIX_LINES} lines sha256={dp['prefix_sha256']} expected={DEV_PREFIX_SHA} ok={dp['prefix_ok']}"]
    porc = porcelain_outside_allowed()
    if which == "before":
        head = ("WP-8 Step 2 unchanged-proof.txt\nLayout: '## ' headings; sha256sum lines (64 hex, two spaces, path relative to "
                "the repo root; absolute for the untracked WP-7 worktree files) only under before/after headings.\n\n")
        body = ("## git\n" + "\n".join(now) + "\n\n## deviations.md prefix proof (before)\n" + "\n".join(dev) + "\n\n"
                "## git status --porcelain outside allowed paths (before)\n" + "\n".join(porc) + f"\n({len(porc)} lines)\n\n"
                + render_section("before: sha256sum list of the protected set (7.2 table plus W7/unchanged-proof.txt entries plus .github)", cur))
        open(PROOF, "w", encoding="utf-8", newline="\n").write(head + body)
    else:
        if "## before" not in text:
            raise sh.HarnessError("no before section: run proof-before first")
        base = text.split("\n## deviations.md prefix proof (after)")[0].split("\n## after")[0].rstrip("\n") + "\n\n"
        tail = ("## deviations.md prefix proof (after)\n" + "\n".join(dev) + "\n\n## git status --porcelain outside allowed paths (after)\n"
                + "\n".join(porc) + f"\n({len(porc)} lines)\n\n" + "## git (after)\n" + "\n".join(now) + "\n\n"
                + render_section("after: sha256sum list of the same protected set, same order", cur))
        open(PROOF, "w", encoding="utf-8", newline="\n").write(base + tail)
    print(f"{which}: {len(cur)} entries, pinned mismatches {len(pinned_bad)} {pinned_bad[:5]}, deviations prefix ok {dp['prefix_ok']}, porcelain outside allowed {len(porc)}")
    return 0 if not pinned_bad and dp["prefix_ok"] and not porc else 1


def proof_section_lines(text, name):
    out, on = [], False
    for ln in text.splitlines():
        if ln.startswith("## "):
            on = ln[3:].startswith(name)
        elif on and len(ln) > 66 and ln[64:66] == "  ":
            out.append(ln)
    return out


def u1_check():
    """U1: before and after lists identical in content; `sha256sum -c` of the after list passes; prefix proof; porcelain."""
    text = open(PROOF, encoding="utf-8").read()
    before, after = proof_section_lines(text, "before"), proof_section_lines(text, "after")
    probs = []
    if not before or not after:
        probs.append("before or after section missing")
    if before != after:
        probs.append("before and after lists differ")
    probs += [f"sha256sum -c: {x}" for x in sha256sum_check(before)]
    if not deviations_prefix()["prefix_ok"]:
        probs.append("deviations.md prefix proof failed")
    probs += [f"porcelain outside allowed: {x}" for x in porcelain_outside_allowed()]
    return probs


# ----------------------------------------------------------------------------- diagnostic (2.1) and selection rule
ORDER = ("STATS", "DIL", "GAP")
CHANGE = {"STATS": "H-S", "DIL": "H-D", "GAP": "H-G"}


def decide(e_stats, e_dil, e_gap, tie_order=ORDER):
    counts = {"STATS": e_stats, "DIL": e_dil, "GAP": e_gap}
    emax = max(counts.values())
    pick = next(m for m in tie_order if counts[m] == emax)
    top = sorted(counts.values(), reverse=True)
    mixed = top[0] - top[1] <= 1
    label = (pick + ("-MIXED" if mixed else "")) if emax >= 5 else "UNRESOLVED"
    return {"label": label, "mechanism": pick, "chosen_change": CHANGE[pick], "E_max": emax, "mixed": mixed,
            "E_stats": e_stats, "E_dil": e_dil, "E_gap": e_gap}


def l14_ids():
    if sha256_file(BREAKAGE_DIAG) != BREAKAGE_DIAG_SHA:
        raise sh.HarnessError("breakage-diagnostic.json sha256 mismatch (STOP)")
    return sorted(json.load(open(BREAKAGE_DIAG, encoding="utf-8")))


def ch15(cid):
    p = cid.split(":")
    return p[0] == "pg43" and len(p) > 2 and p[1].isdigit() and 1 <= int(p[1]) <= 5


def outranks(ids, chunk, gold_sha, sha_of):
    """True if ``chunk`` is ranked and ahead of the gold (or the gold is unranked) in this full ranking."""
    cpos = ids.index(chunk) if chunk in ids else None
    if cpos is None:
        return False
    gpos = next((n for n, i in enumerate(ids) if sha_of[i] == gold_sha), None)
    return gpos is None or cpos < gpos


def cmd_diagnostic(_a):
    gates = json.load(open(os.path.join(OUT, "gates.json"), encoding="utf-8"))
    if not gates.get("all_pass"):
        print("gates not all PASS: STOP")
        return 1
    ctx = load_ctx()
    eng, c = ctx["engine"], build_c(ctx)
    L14 = l14_ids()
    base = {r["id"]: r for r in read_jsonl(os.path.join(OUT, "baseline.top20.jsonl"))}
    n = len(ctx["records"])
    per_arm = {a: [] for a in variants.ARMS}
    full = {a: {} for a in variants.ARMS}
    a6b = []
    for subset, q in ctx["ordered"]:
        qid, text = q["id"], q["question"]
        pairs = ctx["dense"]._raw_cosines(text)
        arms = eng.arm_rankings(text, pairs)
        arms["A0"] = [h["id"] for h in c.retrieve(text, n)]
        for a in variants.ARMS:
            extra = {"top20_bm25": arms["A6b"][:20], "gold_rank_bm25": score_ids(ctx["gold"][qid], arms["A6b"], ctx["sha_of"])[0]} if a == "A6" else {}
            per_arm[a].append(question_row(qid, arms[a], ctx["gold"][qid], ctx["sha_of"], **extra))
            full[a][qid] = arms[a]
        a6b.append(question_row(qid, arms["A6b"], ctx["gold"][qid], ctx["sha_of"]))
    for a in variants.ARMS:
        dump_jsonl(os.path.join(OUT, f"rank.{a}.jsonl"), per_arm[a])
    a0_equal = all(r["top20"] == base[r["id"]]["top20"] and r["gold_rank"] == base[r["id"]]["gold_rank"] for r in per_arm["A0"])
    # the 36 (question, displacing ch 1-5 chunk) pairs of the 14 lost questions (baseline top 4)
    pairs36 = [(qid, cid) for qid in L14 for cid in base[qid]["top20"][:4] if ch15(cid)]
    arms_out, R = {}, {}
    for a in variants.ARMS:
        rows = {r["id"]: r for r in per_arm[a]}
        r_ids = sorted(i for i in L14 if rows[i]["gold_rank"] is not None)
        R[a] = set(r_ids)
        arms_out[a] = {"R": len(r_ids), "R_ids": r_ids, "hits_all76": sum(1 for r in rows.values() if r["gold_rank"] is not None),
                       "hits_non_lost62": sum(1 for i, r in rows.items() if i not in L14 and r["gold_rank"] is not None),
                       "D": sum(1 for qid, cid in pairs36 if outranks(full[a][qid], cid, ctx["gold"][qid], ctx["sha_of"]))}
    arms_out["A6"]["hits_bm25_only_orig"] = sum(1 for r in a6b if r["gold_rank"] is not None)
    arms_out["A6"]["R_bm25"] = sum(1 for r in a6b if r["id"] in L14 and r["gold_rank"] is not None)
    e_gap_ids = sorted(R["A5"] - R["A5g"])
    sel = decide(len(R["A4"]), len(R["A5g"]), len(e_gap_ids))
    gold_ranks = {a: {i: next((r["gold_full_rank"] for r in per_arm[a] if r["id"] == i)) for i in L14}
                  for a in ("A1", "A2", "A3b", "A4", "A5", "A5g")}
    diag = {"L14": L14, "pairs36": len(pairs36), "A0_equals_baseline": a0_equal, "arms": arms_out, "L14_gold_full_ranks": gold_ranks,
            "E_stats": sel["E_stats"], "E_dil": sel["E_dil"], "E_gap": sel["E_gap"], "E_gap_ids": e_gap_ids,
            "note": "BM25-only arms rank positive-score chunks only; A6 rank file carries the dense order, top20_bm25 the BM25 order"}
    dump1(os.path.join(OUT, "diagnostic.json"), diag)
    sel["rule"] = "pre-registration 2.1 label rule (E_max>=5; MIXED margin 1; tie order STATS>DIL>GAP; all-zero -> STATS)"
    dump1(os.path.join(OUT, "selection.json"), sel)
    print("A0==baseline", a0_equal, "pairs36", len(pairs36))
    for a in variants.ARMS:
        print(a, {k: v for k, v in arms_out[a].items() if k != "R_ids"})
    print("selection", sel)
    return 0 if a0_equal and len(pairs36) == 36 else 1


# ----------------------------------------------------------------------------- statistics (5.2-5.5), classes, verdicts (pure)
def contains0(lo, hi):
    return lo <= 0.0 <= hi


def classify(point, lo, hi, nlo, nhi, d):
    """5.4 classes with the A1 precedence: GAIN/HARM need both intervals to exclude 0 and d > 5; 'can't tell' only when
    an interval contains 0 or d <= 5; the +/-4/76 margin only gates the words 'no effect'/'equivalent'."""
    half = (hi - lo) / 2
    reasons = [r for r, on in (("primary interval contains 0", contains0(lo, hi)), ("d <= 5", d <= 5),
                               ("half-width > 0.05", half > 0.05)) if on]
    excl = not contains0(lo, hi) and not contains0(nlo, nhi)
    if point > 0:
        cls = "GAIN" if (excl and lo > 0 and nlo > 0 and d > 5) else "POSSIBLE GAIN"
    elif point < 0:
        cls = "HARM" if (excl and hi < 0 and nhi < 0 and d > 5) else "NO GAIN / LOSS"
    else:
        cls = "NO DELTA"
    equiv = lo >= -EQUIV and hi <= EQUIV
    cant = cls in ("POSSIBLE GAIN", "NO GAIN / LOSS", "NO DELTA") and (contains0(lo, hi) or contains0(nlo, nhi) or d <= 5)
    return {"class": cls, "low_power": bool(reasons) and cls not in ("GAIN", "HARM"), "low_power_reasons": reasons,
            "cant_tell": cant, "equivalence_words_allowed": equiv}


def verdict_row(x):
    """Section 6 frozen table; x = all-76 hits of the best arm."""
    if x >= 57:
        return "A:>=57"
    if x >= 54:
        return "B:54-56"
    if x >= 41:
        return "C:41-53"
    return "D:<=40"


def verdict_text(x, ss):
    row = verdict_row(x)
    lo, hi = ss.wilson(x, 76)
    txt = {"A:>=57": f"Reaches the 75% ER-3 line on the 500-page store as a point estimate ({x}/76); Wilson [{lo:.3f}, {hi:.3f}]; "
                     "regression set, not held out; sign-off needed before any change to DEV-9",
           "B:54-56": "Recovers the small-store level (54/76 = 71.1%) but stays below 75%",
           "C:41-53": "Partial recovery of the 14 lost hits; below the small store and below 75%",
           "D:<=40": "No recovery on the 500-page store; below 75%"}[row]
    return {"row": row, "x": x, "text": txt, "wilson": [lo, hi]}


def q_line(y):
    return f"Q01-Q16: {y}/16 (12/16 bar {'met' if y >= 12 else 'not met'}), point estimate; n = 16, can't tell beyond the point estimate."


def best_arm(arms):
    """arms: [{name, hits, lost}] -> best by hits, then fewer lost, then 1-alone, 2-alone, 1+2."""
    pref = {"1-alone": 0, "2-alone": 1, "1+2": 2}
    return sorted(arms, key=lambda a: (-a["hits"], a["lost"], pref.get(a["name"], 9)))[0]


def status_of(b, o):
    """5.5 status from baseline/option rows (gold_rank, gold_rank_display)."""
    bh, oh = b["gold_rank"], o["gold_rank"]
    if bh is None and oh is not None:
        return "GAINED"
    if bh is not None and oh is None:
        return "LOST"
    if bh is not None:
        return "UP" if oh < bh else "DOWN" if oh > bh else "SAME"
    bd, od = b["gold_rank_display"] or 99, o["gold_rank_display"] or 99
    return "DISPLAY-UP" if od < bd else "DISPLAY-DOWN" if od > bd else "SAME"


def tag(cid):
    p = cid.split(":")
    return f"{p[0]}:{p[1]}" if len(p) > 1 else cid


def diff_rows(base, opt, l14):
    out = []
    for q in sorted(base, key=lambda i: (("QHF".index(i[0])), i)):
        b, o = base[q], opt[q]
        st = status_of(b, o)
        row = {"id": q, "subset": q[0], "L14": q in l14, "base_rank": b["gold_rank"], "base_display": b["gold_rank_display"],
               "opt_rank": o["gold_rank"], "opt_display": o["gold_rank_display"], "status": st}
        if st in ("GAINED", "LOST"):
            row["entering"] = [f"{i}[{tag(i)}]" for i in o["top20"][:4] if i not in b["top20"][:4]]
            row["leaving"] = [f"{i}[{tag(i)}]" for i in b["top20"][:4] if i not in o["top20"][:4]]
        out.append(row)
    return out


def rank_dist(rows):
    d = {"1": 0, "2": 0, "3": 0, "4": 0, "miss": 0}
    for r in rows:
        d[str(r["gold_rank"]) if r["gold_rank"] else "miss"] += 1
    return d


def diff_md(name, rows, dist_b, dist_o):
    tot = {}
    for r in rows:
        tot[r["status"]] = tot.get(r["status"], 0) + 1
    lines = [f"# Per-query regression diff: {name}", "", "totals: " + ", ".join(f"{k} {v}" for k, v in sorted(tot.items())),
             f"gold-rank distribution (1/2/3/4/miss): baseline {'/'.join(map(str, dist_b.values()))}, option {'/'.join(map(str, dist_o.values()))}", "",
             "| id | L14 | base | option | status | entering | leaving |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] != "SAME":
            lines.append(f"| {r['id']} | {'*' if r['L14'] else ''} | {r['base_rank'] or '-'}/{r['base_display'] or '-'} | "
                         f"{r['opt_rank'] or '-'}/{r['opt_display'] or '-'} | {r['status']} | {' '.join(r.get('entering', []))} | {' '.join(r.get('leaving', []))} |")
    lines.append(f"\nunchanged (SAME): {tot.get('SAME', 0)} questions")
    return "\n".join(lines) + "\n"


def option_stats(base, opt, ss=None):
    """base/opt: {qid: row with gold_rank}.  Per subset: deltas, paired bootstrap (seed 70001), McNemar, Wilson, Newcombe."""
    ss = ss or load_score_stats()
    res = {}
    for name, codes in SUBSET_NAMES:
        ids = [i for i in sorted(base) if i[0] in codes]
        ids = sorted(ids, key=lambda i: ("QHF".index(i[0]), i))
        n = len(ids)
        bh = [ss.hit_of(base[i]) for i in ids]
        oh = [ss.hit_of(opt[i]) for i in ids]
        dh = [o - b for b, o in zip(bh, oh)]
        dr = [ss.rr_of(opt[i]) - ss.rr_of(base[i]) for i in ids]
        (lo, hi), (mlo, mhi) = ss.paired_bootstrap(dh, dr)
        b_lost = sum(1 for x in dh if x < 0)
        c_gain = sum(1 for x in dh if x > 0)
        d, nlo, nhi = ss.newcombe(sum(oh), n, sum(bh), n)
        res[name] = {"n": n, "base_hits": sum(bh), "opt_hits": sum(oh), "delta_hit": sum(dh) / n, "delta_mrr": sum(dr) / n,
                     "boot_hit": [lo, hi], "boot_mrr": [mlo, mhi], "lost": b_lost, "gained": c_gain,
                     "mcnemar_p": ss.mcnemar_exact(b_lost, c_gain), "wilson_base": list(ss.wilson(sum(bh), n)),
                     "wilson_opt": list(ss.wilson(sum(oh), n)), "newcombe": [d, nlo, nhi]}
    a = res["all 76"]
    a["class"] = classify(a["delta_hit"], *a["boot_hit"], a["newcombe"][1], a["newcombe"][2], a["lost"] + a["gained"])
    return res


def combined_report(base, a1, a2, a12, orth):
    """Section 4: deltas, interaction and overlap of gained sets (all 76); NOT REPORTED unless orthogonality holds."""
    if not all(orth.values()):
        return {"reported": False, "reason": [k for k, v in orth.items() if not v]}
    hits = lambda d: sum(1 for r in d.values() if r["gold_rank"] is not None)  # noqa: E731
    gained = lambda d: {i for i in base if base[i]["gold_rank"] is None and d[i]["gold_rank"] is not None}  # noqa: E731
    d1, d2, d12 = hits(a1) - hits(base), hits(a2) - hits(base), hits(a12) - hits(base)
    g1, g2 = gained(a1), gained(a2)
    ov = len(g1 & g2) / min(len(g1), len(g2)) if g1 and g2 else None
    return {"reported": True, "delta_1": d1, "delta_2": d2, "delta_12": d12, "interaction": d12 - d1 - d2, "overlap": ov}


def determinism(run1, run2, committed=None):
    """run: {'logits_digest':..., 'top20_digest':...}; equal across fresh processes (and equal to committed if given)."""
    ok = run1 == run2 and (committed is None or run1 == committed)
    return {"identical": ok}


def latency_budget(samples_ms, peak_rss, baseline_p50=138.06):
    s = sorted(samples_ms)
    p50, p95 = sh.nearest_rank(s, 50), sh.nearest_rank(s, 95)
    return {"p50_ms": p50, "p95_ms": p95, "peak_rss": peak_rss, "p50_ok": p50 <= 1000, "p95_ok": p95 <= 2000,
            "rss_ok": peak_rss <= 1073741824}


def cmd_stats(a):
    if not a.allow_real:
        print("refusing: stats on benchmark rank files needs --allow-real (B1 lane runs stats on synthetic data only)")
        return 2
    base = {r["id"]: r for r in read_jsonl(a.base)}
    opt = {r["id"]: r for r in read_jsonl(a.arm)}
    st = option_stats(base, opt)
    rows = diff_rows(base, opt, set(l14_ids()))
    dump1(os.path.join(a.outdir, f"stats.{a.name}.json"), st)
    dump_jsonl(os.path.join(a.outdir, f"diff.{a.name}.jsonl"), rows)
    open(os.path.join(a.outdir, f"diff.{a.name}.md"), "w", encoding="utf-8").write(diff_md(a.name, rows, rank_dist(base.values()), rank_dist(opt.values())))
    print(json.dumps(st["all 76"]["class"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("proof-before", "proof-after", "gates", "diagnostic"):
        sub.add_parser(n)
    s = sub.add_parser("stats")
    s.add_argument("--base", required=True)
    s.add_argument("--arm", required=True)
    s.add_argument("--name", required=True)
    s.add_argument("--outdir", required=True)
    s.add_argument("--allow-real", action="store_true")
    a = ap.parse_args(argv)
    try:
        return {"proof-before": lambda: cmd_proof("before"), "proof-after": lambda: cmd_proof("after"),
                "gates": lambda: cmd_gates(a), "diagnostic": lambda: cmd_diagnostic(a), "stats": lambda: cmd_stats(a)}[a.cmd]()
    except sh.HarnessError as exc:
        print("STOP:", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
