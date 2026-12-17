"""WP-7 can-fail suite (pre-registration section 5, amended by A1): B1-B5 + control; U1 separately.

Usage (run from the worktree root; paths below are repo-relative defaults):
    canfail_suite.py [run] [--only B1,B2,...] [--out-root DIR] [--store DIR]
                     [--python EXE] [--thresholds-direct] [--skip-g2]
    canfail_suite.py u1  [--out-root DIR]      # run LAST; appends the U1 row

``scale_harness.py`` is invoked by subprocess with the CLI of CONTEXT.md (guard, gates,
check, score, check-thresholds). Scratch stores are written under <out-root>/canfail/.
The record is <out-root>/wp7-canfail-record.json: one row per check with
id, result (AS_EXPECTED | NOT_AS_EXPECTED), evidence, command, exit_code, measured, expected.

Standard library + existing repo modules only.
"""

import hashlib
import json
import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
ROOT = os.path.dirname(LAB)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LAB, "store"))

import thresholds  # noqa: E402
from store import StoreError, dumps_record, read_store, write_store  # noqa: E402

BASELINE = "7ce687cab340017c4e2ef4f5389217d24532a711"
HARNESS = os.path.join(HERE, "scale_harness.py")
SMALL_STORE = os.path.join(LAB, "store", "output", "pg43-chapters-1-5.store")
TEST_FILES = {
    "tests/test-set.json": "5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4",
    "tests/test-set-heldout.json": "9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad",
    "tests/test-set-fresh.json": "f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465",
}
PINNED = dict(TEST_FILES)
PINNED.update({
    "store/output/pg43-chapters-1-5.store/records.jsonl":
        "eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1",
    "store/output/pg43-chapters-1-5.store/manifest.json":
        "8df9f49c541c8e6f0970d1717779d16571186bb0bf065579645ab854b58f5e62",
    "candidates/output/d1/store/records.jsonl":
        "f43541123af9d99f8ab40c8e8a5a65670e769e9340c71ed6050fc730a3c681a3",
    "candidates/output/d1/store/manifest.json":
        "78dc00ff81de67b5e531ed025a3bca84e0a5654c944815320f4d14185808686c",
    "candidates/output/wp2b/mrg50.store/records.jsonl":
        "d4311ed37db39a781222625e189701f2474efee0ff7005972834035230399dc4",
    "candidates/output/wp2b/mrg50.store/manifest.json":
        "c4c67ba0e6a96f976f0bc9df4ee455e789752f5888d354ba173730fc63fa00e2",
})
PREREG = os.path.join(LAB, "docs", "engineering", "wp7-preregistration.md")


# ----------------------------------------------------------------------------- helpers

class Ctx:
    def __init__(self, out_root, store, python, direct, skip_g2):
        self.out = os.path.abspath(out_root)
        self.cf = os.path.join(self.out, "canfail")
        self.store = os.path.abspath(store) if store else os.path.join(self.out, "pg500.store")
        self.python = python
        self.direct = direct
        self.skip_g2 = skip_g2
        self.record_path = os.path.join(self.out, "wp7-canfail-record.json")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, cwd=ROOT):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, errors="replace")
    return p.returncode, p.stdout, p.stderr


def harness(ctx, *args):
    cmd = [ctx.python, "-B", HARNESS] + [str(a) for a in args]
    rc, out, err = run(cmd)
    return {"cmd": " ".join(cmd), "rc": rc, "out": out, "err": err}


def check_thresholds(ctx, input_json, out_json):
    """Run check-thresholds through the harness (or thresholds.py directly) -> (rc, lines, cmd)."""
    if ctx.direct:
        cmd = [ctx.python, "-B", os.path.join(HERE, "thresholds.py"), input_json, "--out", out_json]
    else:
        cmd = [ctx.python, "-B", HARNESS, "check-thresholds", input_json, "--out", out_json]
    rc, out, err = run(cmd)
    return rc, out.splitlines(), " ".join(cmd), err


def tail(text, n=400):
    text = (text or "").strip()
    return text if len(text) <= n else "..." + text[-n:]


def row(rid, ok, evidence, command="", exit_code=None, measured=None, expected=""):
    return {"id": rid, "result": "AS_EXPECTED" if ok else "NOT_AS_EXPECTED", "evidence": evidence,
            "command": command, "exit_code": exit_code, "measured": measured, "expected": expected}


def gold_hashes():
    """Ordered (qid, sha256 of gold text) for the 76 answerable questions, file order."""
    out = []
    for rel in TEST_FILES:
        with open(os.path.join(LAB, rel), "r", encoding="utf-8") as fh:
            for q in json.load(fh)["questions"]:
                if q.get("answerable") is True:
                    out.append((q["id"], hashlib.sha256(q["gold_passage"]["text"].encode("utf-8")).hexdigest()))
    return out


def chance_limit(n, questions=76, threshold=1e-4):
    """Smallest L with P(hits > L) < threshold, hits ~ Bin(questions, 4/n) (5, chance model)."""
    p = 4.0 / n
    for limit in range(questions + 1):
        tail_p = sum(math.comb(questions, i) * p ** i * (1 - p) ** (questions - i)
                     for i in range(limit + 1, questions + 1))
        if tail_p < threshold:
            return limit, tail_p
    return questions, 0.0


def load_scores(path):
    with open(path, "r", encoding="utf-8") as fh:
        d = json.load(fh)
    t = d["totals"]
    return int(t["hits"]), float(t["mrr_at_4"]), d


def score_run(ctx, store, label, out_dir, *extra):
    os.makedirs(out_dir, exist_ok=True)
    r = harness(ctx, "score", "--store", store, "--label", label, "--out-dir", out_dir, "--no-latency", *extra)
    path = os.path.join(out_dir, f"scores.{label}.json")
    hits = mrr = None
    if r["rc"] == 0 and os.path.isfile(path):
        hits, mrr, _ = load_scores(path)
    return r, hits, mrr


def fresh_dir(path):
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(path)
    return path


# ----------------------------------------------------------------------------- control

def run_control(ctx):
    d = fresh_dir(os.path.join(ctx.cf, "control"))
    gates_args = ["gates", "--g0", "--g3", "--g4"] + ([] if ctx.skip_g2 else ["--g2"])
    g = harness(ctx, *gates_args, "--out-json", os.path.join(d, "gates.json"))
    r, hits, mrr = score_run(ctx, ctx.store, "control", d)
    ok = g["rc"] == 0 and r["rc"] == 0 and hits is not None and "HarnessError" not in (r["out"] + r["err"])
    cls = thresholds.score_class(hits, mrr) if hits is not None else None
    extra = ""
    real = os.path.join(ctx.out, "scores.scaled.json")
    if hits is not None and os.path.isfile(real):
        h2, m2, _ = load_scores(real)
        extra = f"; real scores.scaled.json hits={h2} mrr={m2} (same={h2 == hits and abs(m2 - mrr) < 1e-9})"
    ev = (f"gates{'(g2 skipped)' if ctx.skip_g2 else ''} exit={g['rc']}; score exit={r['rc']}; "
          f"hits={hits} mrr_at_4={mrr} class={cls} (class and A-4 do not decide the suite){extra}")
    if not ok:
        ev += " | gates: " + tail(g["out"] + g["err"]) + " | score: " + tail(r["out"] + r["err"])
    return row("control", ok, ev, g["cmd"] + " ; " + r["cmd"], r["rc"],
               {"hits": hits, "mrr_at_4": mrr, "class": cls, "gates_exit": g["rc"]},
               "gates exit 0, score exit 0, no HarnessError"), hits


# ----------------------------------------------------------------------------- B1

def run_b1(ctx):
    golds = gold_hashes()
    gold_set = {h for _q, h in golds}
    manifest, records = read_store(ctx.store)
    kept = [r for r in records if r["text_sha256"] not in gold_set]
    removed = len(records) - len(kept)
    d = fresh_dir(os.path.join(ctx.cf, "b1"))
    scratch = os.path.join(d, "b1.store")
    write_store(scratch, kept, manifest["embedder"], manifest.get("failed_inputs", []))
    ra, ha, _ = score_run(ctx, scratch, "B1a", d)
    msg_a = (ra["out"] + ra["err"])
    mentions = any(h[:12] in msg_a for h in gold_set) or "gold" in msg_a.lower()
    a_ok = ra["rc"] != 0 and mentions and not os.path.isfile(os.path.join(d, "scores.B1a.json"))
    rb, hb, mb = score_run(ctx, scratch, "B1b", d, "--corpus-hashes-from", ctx.store)
    cls = thresholds.score_class(hb, mb) if hb is not None else None
    b_ok = rb["rc"] == 0 and hb == 0 and mb == 0.0 and cls == "COLLAPSE"
    count_ok = removed == len(gold_set) == 76
    ok = a_ok and b_ok and count_ok
    ev = (f"canfail.B1.removed_records={removed} (distinct gold hashes={len(gold_set)}, store {len(records)}->{len(kept)}); "
          f"(a) guard on: exit={ra['rc']} names-missing-gold={mentions} scores-file-absent="
          f"{not os.path.isfile(os.path.join(d, 'scores.B1a.json'))} msg='{tail(msg_a, 200)}'; "
          f"(b) guard bypassed: exit={rb['rc']} hits={hb} mrr_at_4={mb} class={cls}")
    return row("B1", ok, ev, ra["cmd"] + " ; " + rb["cmd"], ra["rc"],
               {"removed_records": removed, "distinct_gold_hashes": len(gold_set), "a_exit": ra["rc"],
                "b_hits": hb, "b_mrr_at_4": mb, "b_class": cls},
               "(a) non-zero exit naming the missing gold; (b) hits==0, mrr==0.0, COLLAPSE")


# ----------------------------------------------------------------------------- B2

def run_b2(ctx, control_hits):
    manifest, _records = read_store(ctx.store)
    n = manifest["record_count"]
    limit, tail_p = chance_limit(n)
    d = fresh_dir(os.path.join(ctx.cf, "b2"))
    r, hits, mrr = score_run(ctx, ctx.store, "B2", d, "--shuffle-seed", "wp7-b2", "--shuffle-pool", n)
    cls = thresholds.score_class(hits, mrr) if hits is not None else None
    if control_hits is None:
        cmp_ok, cmp_txt = False, "control hits unavailable"
    elif control_hits > limit:
        cmp_ok, cmp_txt = hits is not None and hits < control_hits, f"B2 {hits} < scaled {control_hits}"
    else:
        cmp_ok, cmp_txt = True, f"clause n/a (scaled hits {control_hits} <= {limit})"
    ok = r["rc"] == 0 and hits is not None and hits <= limit and cls == "COLLAPSE" and cmp_ok
    ev = (f"record_count={n}; L={limit} (P(hits>L)={tail_p:.3g}); seed wp7-b2 pool={n}; hits={hits} "
          f"mrr_at_4={mrr} class={cls}; {cmp_txt}")
    if r["rc"] != 0:
        ev += " | " + tail(r["out"] + r["err"])
    return row("B2", ok, ev, r["cmd"], r["rc"], {"L": limit, "hits": hits, "mrr_at_4": mrr, "class": cls},
               f"hits <= {limit}, COLLAPSE, and < scaled hits when scaled hits > {limit}")


# ----------------------------------------------------------------------------- B3

def run_b3(ctx):
    d = fresh_dir(os.path.join(ctx.cf, "b3"))
    r, hits, mrr = score_run(ctx, ctx.store, "B3", d, "--derange-golds")
    s, shits, smrr = score_run(ctx, SMALL_STORE, "B3small", d, "--derange-golds")
    ok = r["rc"] == 0 and hits is not None and hits <= 7 and s["rc"] == 0 and shits == 4
    ev = (f"scaled deranged hits={hits} (limit 7) mrr_at_4={mrr}; small-store re-measure hits={shits} "
          f"(must be 4; any other value is a G0 failure, not a reason to change the limit)")
    if r["rc"] != 0 or s["rc"] != 0:
        ev += " | " + tail(r["out"] + r["err"] + s["out"] + s["err"])
    return row("B3", ok, ev, r["cmd"] + " ; " + s["cmd"], r["rc"],
               {"scaled_hits": hits, "small_hits": shits}, "scaled hits <= 7 and small-store hits == 4")


# ----------------------------------------------------------------------------- B5 logs

def base_log():
    return {
        "store": {"record_count": 4076, "total_bytes": 33400000, "bytes_per_record": 8196},
        "baseline": {"query": {"latency_ms": {"p50": 100}}},
        "query": {"latency_ms": {"p50": 100, "p95": 300}, "load_seconds": 10,
                  "peak_rss_bytes": 1073741824},
        "ingest": {"wall_seconds": 162, "peak_rss_bytes": 1073741824, "exit_code": 0, "failed_inputs": []},
        "t5": {"read_store_ok": True, "records_lines": 4076, "record_rule_failures": 0,
               "store_scan_problems": 0, "books_without_records": 0, "sample_below_count": 0,
               "small_below_count": 0},
        "scores": {"scaled": {"hits": 54, "mrr_at_4": 0.50}},
    }


def set_field(d, dotted, value):
    parts = dotted.split(".")
    for p in parts[:-1]:
        d = d[p]
    d[parts[-1]] = value


def del_field(d, dotted):
    parts = dotted.split(".")
    for p in parts[:-1]:
        d = d[p]
    del d[parts[-1]]


_THRESHOLD_OF = {"T1": "T1", "T2": "T2", "T3": "T3", "T4": "T4", "T5": "T5"}
_ORDER = {"PASS": 0, "WATCH": 1, "FAIL": 2}


def b5_cases():
    """List of (name, mutations[(op,field,value)], field_state_overrides, a4_line, class_line)."""
    cases = []
    rc = 4076
    H = "CLASS: HOLDS"
    P = "A4: PASS"

    def add(name, muts, states, a4=P, cls=H, missing=()):
        cases.append({"name": name, "muts": muts, "states": states, "a4": a4, "class": cls,
                      "missing": list(missing)})

    def S(*pairs):
        return dict(pairs)

    # T1
    add("T1_fail_at_1800", [("set", "ingest.wall_seconds", 1800)], S(("T1.ingest_wall", "WATCH")))
    add("T1_fail_over_1801", [("set", "ingest.wall_seconds", 1801)], S(("T1.ingest_wall", "FAIL")), "A4: FAIL (T1)")
    w = 3 * (rc / 151) * 6.0
    add("T1_watch_at", [("set", "ingest.wall_seconds", w)], {})
    add("T1_watch_over", [("set", "ingest.wall_seconds", w + 0.001)], S(("T1.ingest_wall", "WATCH")))
    # T2
    for fld, tid in (("ingest.peak_rss_bytes", "T2.ingest_rss"), ("query.peak_rss_bytes", "T2.query_rss")):
        short = tid.split(".")[1]
        add(f"T2_{short}_fail_at", [("set", fld, 8 * 1024 ** 3)], S((tid, "WATCH")))
        add(f"T2_{short}_fail_over", [("set", fld, 8 * 1024 ** 3 + 1)], S((tid, "FAIL")), "A4: FAIL (T2)")
        add(f"T2_{short}_watch_at", [("set", fld, 2 * 1024 ** 3)], {})
        add(f"T2_{short}_watch_over", [("set", fld, 2 * 1024 ** 3 + 1)], S((tid, "WATCH")))
    # T3
    add("T3_total_fail_at", [("set", "store.total_bytes", 268435456)], S(("T3.total_bytes", "WATCH")))
    add("T3_total_fail_over", [("set", "store.total_bytes", 268435457)], S(("T3.total_bytes", "FAIL")), "A4: FAIL (T3)")
    add("T3_total_watch_at", [("set", "store.total_bytes", 67108864)], {})
    add("T3_total_watch_over", [("set", "store.total_bytes", 67108865)], S(("T3.total_bytes", "WATCH")))
    add("T3_bpr_fail_at", [("set", "store.bytes_per_record", 16392)], {})
    add("T3_bpr_fail_over", [("set", "store.bytes_per_record", 16393)], S(("T3.bytes_per_record", "FAIL")), "A4: FAIL (T3)")
    # T4
    add("T4_p95_fail_at", [("set", "query.latency_ms.p95", 2000)], S(("T4.p95", "WATCH")))
    add("T4_p95_fail_over", [("set", "query.latency_ms.p95", 2000.1)], S(("T4.p95", "FAIL")), "A4: FAIL (T4)")
    add("T4_p95_watch_at", [("set", "query.latency_ms.p95", 500)], {})
    add("T4_p95_watch_over", [("set", "query.latency_ms.p95", 500.1)], S(("T4.p95", "WATCH")))
    lim = 2 * (rc / 151) * 100
    add("T4_ratio_fail_at", [("set", "query.latency_ms.p50", lim)], {})
    add("T4_ratio_fail_over", [("set", "query.latency_ms.p50", lim + 0.001)], S(("T4.p50_ratio", "FAIL")), "A4: FAIL (T4)")
    add("T4_load_watch_at", [("set", "query.load_seconds", 60)], {})
    add("T4_load_watch_over", [("set", "query.load_seconds", 60.1)], S(("T4.load_seconds", "WATCH")))
    add("T4_load_fail_at", [("set", "query.load_seconds", 300)], S(("T4.load_seconds", "WATCH")))
    add("T4_load_fail_over", [("set", "query.load_seconds", 300.1)], S(("T4.load_seconds", "FAIL")), "A4: FAIL (T4)")
    # T5 failed items alone
    f5 = "A4: FAIL (T5)"
    add("T5_read_store", [("set", "t5.read_store_ok", False)], S(("T5.read_store", "FAIL")), f5)
    add("T5_line_count", [("set", "t5.records_lines", 4075)], S(("T5.line_count", "FAIL")), f5)
    add("T5_record_rules", [("set", "t5.record_rule_failures", 1)], S(("T5.record_rules", "FAIL")), f5)
    add("T5_store_scan", [("set", "t5.store_scan_problems", 1)], S(("T5.store_scan", "FAIL")), f5)
    add("T5_failed_inputs", [("set", "ingest.failed_inputs", ["bad.txt"])], S(("T5.failed_inputs", "FAIL")), f5)
    add("T5_empty_books", [("set", "t5.books_without_records", 1)], S(("T5.empty_books", "FAIL")), f5)
    add("T5_dry_run_count", [("set", "store.record_count", 4077), ("set", "t5.records_lines", 4077)],
        S(("T5.dry_run_count", "FAIL")), f5)
    add("T5_sample_cosine", [("set", "t5.sample_below_count", 1)], S(("T5.sample_cosine", "FAIL")), f5)
    add("T5_small_cosine", [("set", "t5.small_below_count", 1)], S(("T5.small_cosine", "FAIL")), f5)
    for code in (5, 6, -9):
        add(f"T5_exit_code_{code}", [("set", "ingest.exit_code", code)], S(("T5.exit_code", "FAIL")), f5)
    # exits 1-4: exactly two lines
    for code in (1, 2, 3, 4):
        cases.append({"name": f"exit_{code}_not_evaluated", "muts": [("set", "ingest.exit_code", code)],
                      "two_lines": [f"ingest.exit_code value={code}", f"A4: NOT EVALUATED (ingest exit {code})"]})
    # 19 missing-field logs
    missing = [
        ("store.record_count", ["T1.ingest_wall", "T4.p50_ratio", "T5.line_count", "T5.dry_run_count"], "A4: FAIL (T1,T4,T5)"),
        ("ingest.wall_seconds", ["T1.ingest_wall"], "A4: FAIL (T1)"),
        ("ingest.peak_rss_bytes", ["T2.ingest_rss"], "A4: FAIL (T2)"),
        ("query.peak_rss_bytes", ["T2.query_rss"], "A4: FAIL (T2)"),
        ("store.total_bytes", ["T3.total_bytes"], "A4: FAIL (T3)"),
        ("store.bytes_per_record", ["T3.bytes_per_record"], "A4: FAIL (T3)"),
        ("query.latency_ms.p95", ["T4.p95"], "A4: FAIL (T4)"),
        ("query.latency_ms.p50", ["T4.p50_ratio"], "A4: FAIL (T4)"),
        ("baseline.query.latency_ms.p50", ["T4.p50_ratio"], "A4: FAIL (T4)"),
        ("query.load_seconds", ["T4.load_seconds"], "A4: FAIL (T4)"),
        ("t5.read_store_ok", ["T5.read_store"], f5),
        ("t5.records_lines", ["T5.line_count"], f5),
        ("t5.record_rule_failures", ["T5.record_rules"], f5),
        ("t5.store_scan_problems", ["T5.store_scan"], f5),
        ("ingest.exit_code", ["T5.exit_code"], f5),
        ("ingest.failed_inputs", ["T5.failed_inputs"], f5),
        ("t5.books_without_records", ["T5.empty_books"], f5),
        ("t5.sample_below_count", ["T5.sample_cosine"], f5),
        ("t5.small_below_count", ["T5.small_cosine"], f5),
    ]
    for fld, ids, a4 in missing:
        add("missing_" + fld, [("del", fld, None)], {i: "FAIL" for i in ids}, a4, missing=ids)
    # 20th: scores.scaled.hits removed (Amendment A1): CLASS: NOT COMPUTED then A4: PASS
    add("missing_scores.scaled.hits", [("del", "scores.scaled.hits", None)], {}, P,
        "CLASS: NOT COMPUTED (missing scores.*)")
    # 13 class cases
    for x, m, cls in ((49, 0.50, "HOLDS"), (56, 0.50, "HOLDS"), (57, 0.50, "SUSPICIOUS GAIN"),
                      (48, 0.50, "DEGRADED"), (38, 0.50, "DEGRADED"), (37, 0.45, "COLLAPSE"),
                      (54, 0.44, "HOLDS"), (54, 0.4399, "DEGRADED"), (54, 0.30, "DEGRADED"),
                      (54, 0.2999, "COLLAPSE"), (57, 0.20, "SUSPICIOUS GAIN"), (45, 0.20, "COLLAPSE"),
                      (37, 0.40, "COLLAPSE")):
        add(f"class_x{x}_M{m}", [("set", "scores.scaled.hits", x), ("set", "scores.scaled.mrr_at_4", m)], {},
            P, f"CLASS: {cls}")
    return cases


def apply_muts(log, muts):
    for op, fld, val in muts:
        if op == "set":
            set_field(log, fld, val)
        else:
            del_field(log, fld)
    return log


def parse_states(lines):
    """[(id, state)] for field and threshold lines (other lines map to None state)."""
    out = []
    for ln in lines:
        tok = ln.split()
        if tok and tok[0] in ("A4:", "CLASS:"):
            out.append((ln, None))
        else:
            out.append((tok[0], tok[1]) if len(tok) > 1 and tok[1] in _ORDER else (ln, None))
    return out


def expected_lines_check(case, lines, base_states):
    """Return (ok, why). base_states = parsed lines of the passing base log (25 lines)."""
    if "two_lines" in case:
        return (lines == case["two_lines"], f"lines={lines}")
    if len(lines) != len(base_states):
        return False, f"line count {len(lines)} != {len(base_states)}"
    states = dict(case["states"])
    # threshold lines: worst of the overridden field lines of that threshold
    for fid, st in case["states"].items():
        t = fid.split(".")[0]
        if _ORDER[st] > _ORDER[states.get(t, "PASS")]:
            states[t] = st
    for (bid, bst), line in zip(base_states, lines):
        if bst is None:
            continue
        tok = line.split()
        if tok[0] != bid:
            return False, f"id order: expected {bid} got {tok[0]}"
        exp = states.get(bid, "PASS")
        if tok[1] != exp:
            return False, f"{bid}: expected {exp} got {tok[1]}"
        if bid in case.get("missing", ()) and "value=missing" not in line:
            return False, f"{bid}: no value=missing in '{line}'"
    if lines[-2] != case["class"]:
        return False, f"class line '{lines[-2]}' != '{case['class']}'"
    if lines[-1] != case["a4"]:
        return False, f"last line '{lines[-1]}' != '{case['a4']}'"
    return True, ""


def run_b5(ctx):
    d = fresh_dir(os.path.join(ctx.cf, "b5"))

    def go(name, log):
        p = os.path.join(d, name + ".json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(log, fh, indent=2, sort_keys=True)
            fh.write("\n")
        rc, lines, cmd, err = check_thresholds(ctx, p, os.path.join(d, name + ".result.json"))
        with open(os.path.join(d, name + ".out.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
        return rc, lines, cmd, err

    rc, base_lines, cmd0, err0 = go("base", base_log())
    base_states = parse_states(base_lines)
    base_ok = (rc == 0 and len(base_lines) == 25 and base_lines[-1] == "A4: PASS"
               and base_lines[-2] == "CLASS: HOLDS"
               and all(st == "PASS" for _i, st in base_states if st is not None))
    results = []
    cases = b5_cases()
    for c in cases:
        log = apply_muts(base_log(), c["muts"])
        rc, lines, cmd, err = go(c["name"], log)
        ok, why = expected_lines_check(c, lines, base_states) if rc == 0 else (False, f"exit {rc}: {tail(err)}")
        results.append({"case": c["name"], "ok": ok, "why": why,
                        "a4": lines[-1] if lines else None, "class": lines[-2] if lines and len(lines) > 2 else None,
                        "n_lines": len(lines)})
    n_missing = sum(1 for c in cases if c["name"].startswith("missing_"))
    n_class = sum(1 for c in cases if c["name"].startswith("class_"))
    bad = [r for r in results if not r["ok"]]
    ok = base_ok and not bad and n_missing == 20 and n_class == 13
    ev = (f"{len(results)} synthetic logs + base: base_ok={base_ok}; missing-field logs={n_missing} (19+1); "
          f"class cases={n_class}; failures={len(bad)}")
    if bad:
        ev += ": " + "; ".join(f"{r['case']}: {r['why']}" for r in bad[:8])
    return row("B5", ok, ev, cmd0, rc, {"cases": results, "base_ok": base_ok},
               "every log prints the pre-registered lines (4.2 / 5 B5 as amended by A1)")


# ----------------------------------------------------------------------------- B4

def run_b4(ctx):
    d = fresh_dir(os.path.join(ctx.cf, "b4"))
    manifest, records = read_store(ctx.store)
    sub = []
    base_rc, base_lines, _c, _e = None, None, None, None

    def make_copy(n):
        dst = os.path.join(d, f"copy{n}.store")
        shutil.copytree(ctx.store, dst)
        return dst

    # copy 1: flip one byte mid-file
    c1 = make_copy(1)
    p = os.path.join(c1, "records.jsonl")
    data = bytearray(open(p, "rb").read())
    data[len(data) // 2] ^= 0x01
    open(p, "wb").write(bytes(data))
    # copy 2: delete manifest.json
    c2 = make_copy(2)
    os.remove(os.path.join(c2, "manifest.json"))
    # copy 3: 511-float vector + records_sha256 rewritten
    c3 = make_copy(3)
    p3 = os.path.join(c3, "records.jsonl")
    lines = open(p3, "rb").read().decode("utf-8").split("\n")
    trailing = lines[-1] == ""
    if trailing:
        lines.pop()
    k = len(lines) // 2
    rec = json.loads(lines[k])
    rec["vector"] = rec["vector"][:-1]
    lines[k] = dumps_record(rec)
    body = "\n".join(lines) + ("\n" if trailing else "")
    open(p3, "wb").write(body.encode("utf-8"))
    m3 = json.load(open(os.path.join(c3, "manifest.json"), encoding="utf-8"))
    m3["records_sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    with open(os.path.join(c3, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(m3, fh, indent=2, sort_keys=True)
        fh.write("\n")

    specs = [
        (1, c1, "read_store", "manifest.json records_sha256 does not match file"),
        (2, c2, "read_store", "missing manifest.json: "),
        (3, c3, "store_scan", None),
    ]
    all_ok = True
    for n, path, item, msg in specs:
        info = {"copy": n, "item": item}
        # in-process read_store
        try:
            read_store(path)
            err = None
        except StoreError as exc:
            err = str(exc)
        info["read_store_error"] = err
        rs_ok = (err is not None and err.startswith(msg)) if msg else err is None
        # store_scan.py
        scan_rc, scan_out, _se = run([sys.executable, "-B", os.path.join(LAB, "store", "store_scan.py"), path])
        info["scan_exit"] = scan_rc
        scan_ok = True
        if n == 3:
            probs = [ln for ln in scan_out.splitlines() if ln.startswith("PROBLEM")]
            # store_scan.py names a record by its 1-based line number ("PROBLEM 2039: ..."), not by id
            scan_ok = any("vector must have 512 components, got 511" in ln
                          and (rec["id"] in ln or ln.startswith(f"PROBLEM {k + 1}:")) for ln in probs)
            info["scan_problem"] = probs[0][:200] if probs else None
        # harness check on the copy
        chk = os.path.join(d, f"copy{n}.check.json")
        h = harness(ctx, "check", "--store", path, "--out", chk, "--no-model")
        info["check_exit"] = h["rc"]
        # B5 base log with the four model-free T5 inputs from the check output
        log = base_log()
        got = {}
        chk_ok = h["rc"] != 0 and os.path.isfile(chk)
        if os.path.isfile(chk):
            cj = json.load(open(chk, encoding="utf-8"))
            for fld in ("t5.read_store_ok", "t5.records_lines", "t5.record_rule_failures", "t5.store_scan_problems"):
                v = thresholds.get_field(cj, fld)
                if v is thresholds._MISSING:
                    chk_ok = False
                    got[fld] = "ABSENT in check output"
                else:
                    got[fld] = v
                    set_field(log, fld, v)
        info["t5_inputs"] = got
        ip = os.path.join(d, f"copy{n}.thresholds-input.json")
        with open(ip, "w", encoding="utf-8") as fh:
            json.dump(log, fh, indent=2, sort_keys=True)
            fh.write("\n")
        trc, tl, tcmd, terr = check_thresholds(ctx, ip, os.path.join(d, f"copy{n}.thresholds.json"))
        t5_line = next((ln for ln in tl if ln.startswith(f"T5.{item} ")), "")
        thr_ok = (trc == 0 and t5_line.split()[1:2] == ["FAIL"] and "T5 FAIL" in tl
                  and tl and tl[-1] == "A4: FAIL (T5)")
        info.update({"read_store_ok_as_expected": rs_ok, "scan_ok": scan_ok, "check_ok": chk_ok,
                     "thresholds_ok": thr_ok, "t5_item_line": t5_line, "last_line": tl[-1] if tl else None})
        info["ok"] = rs_ok and scan_ok and chk_ok and thr_ok
        all_ok = all_ok and info["ok"]
        sub.append(info)
    ev = "; ".join(f"copy{s['copy']}: read_store={s['read_store_error'] or 'OK'} scan_exit={s['scan_exit']} "
                   f"check_exit={s['check_exit']} {s['t5_item_line'][:60]!r} last={s['last_line']} ok={s['ok']}"
                   for s in sub)
    return row("B4", all_ok, ev, "harness check --store copyN --no-model (x3); check-thresholds on B5 base log + copy T5 inputs",
               None, {"copies": sub}, "copies 1-2: T5.read_store FAIL, copy 3: T5.store_scan FAIL; last line A4: FAIL (T5); harness exits non-zero")


# ----------------------------------------------------------------------------- U1

def _parse_proof(text):
    import re
    before, after, cur = {}, {}, None
    for ln in text.splitlines():
        m = re.match(r"^([0-9a-f]{64})\s+\*?(.+?)\s*$", ln)
        if m:
            if cur == "before":
                before[m.group(2)] = m.group(1)
            elif cur == "after":
                after[m.group(2)] = m.group(1)
            continue
        if not ln.startswith("## "):
            continue
        low = ln.lower()
        if "before" in low and "after" not in low:
            cur = "before"
        elif "after" in low and "before" not in low:
            cur = "after"
    return before, after


def run_u1(ctx):
    import re
    notes, ok = [], True

    def note(cond, msg):
        nonlocal ok
        ok = ok and bool(cond)
        notes.append(("OK: " if cond else "FAIL: ") + msg)

    # pinned hashes (test files, small store, candidate stores, corpus) re-computed now
    pinned = dict(PINNED)
    try:
        text = open(PREREG, encoding="utf-8").read()
        for bid, name in (("43", "pg43.txt"), ("74", "pg74.txt"), ("2814", "pg2814.txt")):
            m = re.search(r"^\| %s \| `[0-9a-f]{64}` \| `([0-9a-f]{64})` \|" % bid, text, re.M)
            if m:
                pinned["wp7/corpus/" + name] = m.group(1)
    except OSError as exc:
        note(False, f"cannot read pre-registration: {exc}")
    bad = []
    for rel, want in pinned.items():
        pth = os.path.join(LAB, rel)
        if not os.path.isfile(pth) or sha256_file(pth) != want:
            bad.append(rel)
    note(not bad, f"{len(pinned)} pinned sha256 (tests, small store, d1/mrg50 stores, corpus) equal now; mismatches={bad}")

    # unchanged-proof.txt before/after lists
    proof = os.path.join(ctx.out, "unchanged-proof.txt")
    if not os.path.isfile(proof):
        note(False, "unchanged-proof.txt missing")
    else:
        ptext = open(proof, encoding="utf-8").read()
        before, after = _parse_proof(ptext)
        note(before and after, f"proof lists parsed: before={len(before)} after={len(after)} entries "
             "(format assumed: sha256sum lines under a 'before' / 'after' heading)")
        if before and after:
            diff = sorted(set(before) ^ set(after)) + sorted(k for k in before if k in after and before[k] != after[k])
            note(not diff, f"before and after lists identical (differences: {diff[:5]})")
            live_bad = []
            for rel, want in after.items():
                for cand in (os.path.join(LAB, rel), os.path.join(ROOT, rel)):
                    if os.path.isfile(cand):
                        if sha256_file(cand) != want:
                            live_bad.append(rel)
                        break
                else:
                    live_bad.append(rel + " (missing)")
            note(not live_bad, f"sha256sum -c of the 'after' list against live files; failures={live_bad[:5]}")
        m = re.search(r"baseline[^\n]*?([0-9a-f]{40})", ptext, re.I)
        if m:
            note(m.group(1) == BASELINE, f"proof baseline {m.group(1)[:12]} == {BASELINE[:12]}")

    def git(*a):
        return run(["git"] + list(a), cwd=ROOT)

    rc, top, _ = git("rev-parse", "--show-toplevel")
    rel_lab = os.path.relpath(LAB, top.strip()) if rc == 0 else "lab-01-document-assistant"
    prereg = f"{rel_lab}/docs/engineering/wp7-preregistration.md"
    dev = f"{rel_lab}/docs/engineering/deviations.md"
    rc, out, _ = git("diff", BASELINE, "--", prereg)
    note(rc == 0 and out.strip() == "", "git diff <baseline> -- wp7-preregistration.md is empty")
    rc, base_dev, _ = run(["git", "show", f"{BASELINE}:{dev}"], cwd=ROOT)
    cur = open(os.path.join(LAB, "docs", "engineering", "deviations.md"), encoding="utf-8").read()
    note(rc == 0 and cur.startswith(base_dev), "deviations.md at baseline is an unchanged prefix of the current file")
    # Step 1 bytes (9dcaa1e), as recorded in the proof's own 'deviations.md prefix proof' section
    step1_commit = "9dcaa1e"
    pm = re.search(r"deviations\.md at %s sha256=([0-9a-f]{64}) bytes=(\d+)" % step1_commit,
                   open(proof, encoding="utf-8").read() if os.path.isfile(proof) else "")
    p1 = subprocess.run(["git", "show", f"{step1_commit}:{dev}"], cwd=ROOT, capture_output=True)
    cur_b = open(os.path.join(LAB, "docs", "engineering", "deviations.md"), "rb").read()
    if p1.returncode != 0 or not pm:
        note(False, f"Step 1 deviations.md ({step1_commit}) or its proof record not available")
    else:
        n1 = len(p1.stdout)
        note(cur_b.startswith(p1.stdout), f"deviations.md at {step1_commit} ({n1} B) is an unchanged byte prefix of the current file")
        note(hashlib.sha256(p1.stdout).hexdigest() == pm.group(1) and n1 == int(pm.group(2))
             and hashlib.sha256(cur_b[:n1]).hexdigest() == pm.group(1),
             f"proof-recorded sha256/bytes of the {step1_commit} version equal git's and the current file's first {pm.group(2)} bytes")
    rc, out, _ = git("diff", BASELINE, "--", dev)
    minus = [ln for ln in out.splitlines() if ln.startswith("-") and not ln.startswith("---")]
    note(rc == 0 and not minus, f"git diff <baseline> -- deviations.md has only '+' lines (removed lines: {len(minus)})")

    allowed_prefix = f"{rel_lab}/wp7/"
    allowed_files = {f"{rel_lab}/docs/engineering/wp7-record.md", dev}
    rc1, st, _ = git("status", "--porcelain", "--untracked-files=all")
    rc2, dn, _ = git("diff", "--name-only", BASELINE)
    paths = []
    for ln in st.splitlines():
        pth = ln[3:]
        if " -> " in pth:
            pth = pth.split(" -> ")[-1]
        paths.append(pth.strip('"'))
    names = [ln.strip() for ln in dn.splitlines() if ln.strip()]
    stray = sorted({p for p in paths + names if not (p.startswith(allowed_prefix) or p in allowed_files)})
    under_tests = sorted({p for p in paths + names if p.startswith(f"{rel_lab}/tests/")})
    note(rc1 == 0 and rc2 == 0 and not stray, f"git status --porcelain ({len(paths)} paths) and diff --name-only <baseline> "
         f"({len(names)} paths) only allowed paths; stray={stray[:8]}")
    note(not under_tests, f"no path under tests/ in either list ({under_tests[:3]})")
    ev = " | ".join(notes)
    return row("U1", ok, ev, "7.3 method: pinned sha256 + unchanged-proof.txt before/after + git path checks (baseline "
               + BASELINE[:12] + ")", None, {"checks": notes}, "all hashes equal; prefix proof holds; only allowed paths; none under tests/")


# ----------------------------------------------------------------------------- record + main

def load_record(ctx):
    if os.path.isfile(ctx.record_path):
        return json.load(open(ctx.record_path, encoding="utf-8"))
    return {"rows": []}


def save_record(ctx, rec, new_rows):
    ids = {r["id"] for r in new_rows}
    rows = [r for r in rec.get("rows", []) if r["id"] not in ids] + new_rows
    order = ["control", "B1", "B2", "B3", "B4", "B5", "U1"]
    rows.sort(key=lambda r: order.index(r["id"]) if r["id"] in order else 99)
    have = {r["id"]: r["result"] for r in rows}
    need = ["B1", "B2", "B3", "B4", "B5", "U1", "control"]
    rec = {"rows": rows,
           "can_fail_pass": all(have.get(i) == "AS_EXPECTED" for i in need),
           "pending": [i for i in need if i not in have],
           "note": "passes only if B1-B5 and U1 are AS_EXPECTED and the control is green (pre-registration section 5)"}
    os.makedirs(ctx.out, exist_ok=True)
    with open(ctx.record_path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2, sort_keys=True, default=str)
        fh.write("\n")
    return rec


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    mode = "run"
    if args and args[0] in ("run", "u1"):
        mode = args.pop(0)
    opts = {"--out-root": os.path.join(LAB, "wp7", "output"), "--store": None, "--python": sys.executable,
            "--only": "control,B1,B2,B3,B4,B5"}
    flags = {"--thresholds-direct": False, "--skip-g2": False}
    i = 0
    while i < len(args):
        if args[i] in opts and i + 1 < len(args):
            opts[args[i]] = args[i + 1]
            i += 2
        elif args[i] in flags:
            flags[args[i]] = True
            i += 1
        else:
            print(__doc__, file=sys.stderr)
            return 2
    ctx = Ctx(opts["--out-root"], opts["--store"], opts["--python"], flags["--thresholds-direct"], flags["--skip-g2"])
    rec = load_record(ctx)
    if mode == "u1":
        rows = [run_u1(ctx)]
    else:
        only = [s.strip() for s in opts["--only"].split(",") if s.strip()]
        rows, control_hits = [], None
        if "control" in only or "B2" in only:
            crow, control_hits = run_control(ctx)
            if "control" in only:
                rows.append(crow)
        for rid, fn in (("B1", lambda: run_b1(ctx)), ("B2", lambda: run_b2(ctx, control_hits)),
                        ("B3", lambda: run_b3(ctx)), ("B4", lambda: run_b4(ctx)), ("B5", lambda: run_b5(ctx))):
            if rid in only:
                rows.append(fn())
    rec = save_record(ctx, rec, rows)
    for r in rows:
        print(f"{r['id']}: {r['result']}  {r['evidence'][:300]}")
    print(f"can_fail_pass={rec['can_fail_pass']} pending={rec['pending']}")
    return 0 if all(r["result"] == "AS_EXPECTED" for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
