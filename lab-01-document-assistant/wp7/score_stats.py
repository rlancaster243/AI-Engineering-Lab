#!/usr/bin/env python3
"""WP-7 Step 2 lane B: benchmark statistics and breakage log (pre-registration 2.3, 2.4, 2.6-2.8, 6).

Standard library only (plus the repo's ``store.read_store``, read-only).

Inputs: two ``scores.*.json`` files (format ``{"label","store","sets":{"Q":evaluate_set result,
"H":...,"F":...}, ...}``; questions are re-grouped by id prefix Q/H/F, so a layout that
carries seen-46 as one set also works) and the scaled store directory.

CLI:
  score_stats.py --small PATH --scaled PATH --store PATH --out-json PATH --out-md PATH
                 [--t5-status PASS|FAIL]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

Z = 1.959964
BOOTSTRAP_B = 10000
BOOTSTRAP_SEED = 70001
LO_IDX, HI_IDX = 250, 9749
K = 4
EXPECTED_N = {"Q": 16, "H": 30, "F": 30}
# (name, set prefixes) in table order of 2.3 / 2.4.
SUBSETS = [
    ("Q01-Q16", ("Q",)),
    ("H01-H30", ("H",)),
    ("F01-F30", ("F",)),
    ("seen-46 (Q+H)", ("Q", "H")),
    ("all 76", ("Q", "H", "F")),
]
H_S, M_S = 54, 0.4934  # frozen small-store values (gate G0), 2.7
TS_LIST_TITLES = {"CONTENTS": 35, "ILLUSTRATIONS": 161}
TS_LIST_TOTAL = 196

TAG_TS = "TS-LIST-FRAGMENT"
TAG_DIST = "DISTRACTOR-BOOK"
TAG_IN = "IN-BOOK"
TAG_CH15 = "IN-BOOK-CH1-5"  # not one of the 3 tags of the brief; needed for P10 (log: lane-B.md)


class StatsError(Exception):
    pass


# ----------------------------------------------------------------------------- loading
def load_scores(path):
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    return normalize_scores(doc, path)


def normalize_scores(doc, label="scores"):
    """Return {qid: question dict} grouped under set prefix, validated."""
    sets = doc.get("sets") if isinstance(doc, dict) else None
    if not isinstance(sets, dict) or not sets:
        raise StatsError(f"{label}: no 'sets' object")
    by_id = {}
    for set_name, res in sets.items():
        qs = res.get("questions") if isinstance(res, dict) else None
        if not isinstance(qs, list):
            raise StatsError(f"{label}: set {set_name!r} has no questions list")
        k = res.get("k", K)
        if k != K:
            raise StatsError(f"{label}: set {set_name!r} has k={k!r}, expected {K}")
        for q in qs:
            qid = q.get("id")
            if not isinstance(qid, str) or not qid or qid[0] not in EXPECTED_N:
                raise StatsError(f"{label}: unexpected question id {qid!r}")
            if qid in by_id:
                raise StatsError(f"{label}: duplicate question id {qid}")
            by_id[qid] = q
        tally = res.get("tally")
        if isinstance(tally, dict) and "hits" in tally:
            h = sum(1 for q in qs if q.get("gold_rank") is not None)
            if tally["hits"] != h:
                raise StatsError(
                    f"{label}: set {set_name!r} tally hits {tally['hits']} != recount {h}"
                )
    for p, n in EXPECTED_N.items():
        got = sum(1 for i in by_id if i[0] == p)
        if got != n:
            raise StatsError(f"{label}: expected {n} {p}-questions, found {got}")
    for qid, q in by_id.items():
        gr, gd = q.get("gold_rank"), q.get("gold_rank_display")
        if gr is not None and (not isinstance(gr, int) or not 1 <= gr <= K):
            raise StatsError(f"{label}: {qid} gold_rank {gr!r} invalid")
        ranking = q.get("ranking")
        gold = (q.get("gold") or {}).get("text_sha256")
        if isinstance(ranking, list) and gold:
            pos = next((i for i, e in enumerate(ranking, 1) if e.get("text_sha256") == gold), None)
            exp_hit = pos if (pos is not None and pos <= K) else None
            if exp_hit != gr or pos != gd:
                raise StatsError(
                    f"{label}: {qid} gold_rank/gold_rank_display inconsistent with ranking "
                    f"({gr!r}/{gd!r} vs {exp_hit!r}/{pos!r})"
                )
    return by_id


def ordered_ids(by_id, prefixes):
    out = []
    for p in prefixes:
        out.extend(sorted(i for i in by_id if i[0] == p))
    return out


# ----------------------------------------------------------------------------- statistics
def wilson(h, n, z=Z):
    if n == 0:
        return (0.0, 0.0)
    p = h / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - half, c + half)


def newcombe(h_l, n_l, h_s, n_s):
    """Newcombe-Wilson (unpaired) interval on p_large - p_small (wp6-record.md L146 form)."""
    pl, ps = h_l / n_l, h_s / n_s
    ll, ul = wilson(h_l, n_l)
    ls, us = wilson(h_s, n_s)
    d = pl - ps
    lo = d - math.sqrt((pl - ll) ** 2 + (us - ps) ** 2)
    hi = d + math.sqrt((ul - pl) ** 2 + (ps - ls) ** 2)
    return d, lo, hi


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    m = min(b, c)
    tail = sum(math.comb(n, i) for i in range(m + 1))
    return min(1.0, 2 * tail / (2 ** n))


def rr_of(q):
    gr = q.get("gold_rank")
    return 1.0 / gr if gr is not None else 0.0


def hit_of(q):
    return 1 if q.get("gold_rank") is not None else 0


def paired_bootstrap(d_hit, d_rr):
    """2.4 primary: random.Random(70001) re-seeded per call; randrange(n); sort; idx 250 and 9749."""
    n = len(d_hit)
    rng = random.Random(BOOTSTRAP_SEED)
    hv, rv = [], []
    for _ in range(BOOTSTRAP_B):
        idx = [rng.randrange(n) for _ in range(n)]
        hv.append(sum(d_hit[i] for i in idx) / n)
        rv.append(math.fsum(d_rr[i] for i in idx) / n)
    hv.sort()
    rv.sort()
    return (hv[LO_IDX], hv[HI_IDX]), (rv[LO_IDX], rv[HI_IDX])


def zero_inside(lo, hi):
    return lo <= 0.0 <= hi


def subset_table(small, large):
    rows = []
    for name, prefixes in SUBSETS:  # re-seeding happens inside paired_bootstrap, per subset
        ids = ordered_ids(small, prefixes)
        n = len(ids)
        s_hit = [hit_of(small[i]) for i in ids]
        l_hit = [hit_of(large[i]) for i in ids]
        s_rr = [rr_of(small[i]) for i in ids]
        l_rr = [rr_of(large[i]) for i in ids]
        hs, hl = sum(s_hit), sum(l_hit)
        b = sum(1 for s, l in zip(s_hit, l_hit) if s and not l)
        c = sum(1 for s, l in zip(s_hit, l_hit) if l and not s)
        d_hit = [l - s for s, l in zip(s_hit, l_hit)]
        d_rr = [l - s for s, l in zip(s_rr, l_rr)]
        (hlo, hhi), (rlo, rhi) = paired_bootstrap(d_hit, d_rr)
        nd, nlo, nhi = newcombe(hl, n, hs, n)
        p_in, s_in = zero_inside(hlo, hhi), zero_inside(nlo, nhi)
        rows.append(
            {
                "subset": name,
                "n": n,
                "small": {"hits": hs, "rate": hs / n, "wilson": list(wilson(hs, n)),
                          "mrr_at_4": math.fsum(s_rr) / n},
                "large": {"hits": hl, "rate": hl / n, "wilson": list(wilson(hl, n)),
                          "mrr_at_4": math.fsum(l_rr) / n},
                "delta_hit": hl / n - hs / n,
                "delta_hit_bootstrap_95": [hlo, hhi],
                "delta_mrr": math.fsum(l_rr) / n - math.fsum(s_rr) / n,
                "delta_mrr_bootstrap_95": [rlo, rhi],
                "b_lost": b,
                "c_gained": c,
                "mcnemar_exact_p": mcnemar_exact(b, c),
                "newcombe_wilson": {"delta": nd, "interval": [nlo, nhi]},
                "zero_inside_primary": p_in,
                "zero_inside_secondary": s_in,
                "cant_tell": p_in != s_in,
            }
        )
    return rows


def score_class(x, m):
    """2.7, evaluated top-down."""
    if x >= H_S + 3:
        return "SUSPICIOUS GAIN"
    if x <= 37 or m < 0.30:
        return "COLLAPSE"
    if x <= 48 or m < 0.44:
        return "DEGRADED"
    return "HOLDS"


def rank_distribution(store_q, display=False):
    dist = {"1": 0, "2": 0, "3": 0, "4": 0, "miss": 0}
    for q in store_q.values():
        gr = q.get("gold_rank")
        if gr is None:
            dist["miss"] += 1
        else:
            dist[str(gr)] += 1
    if display:
        beyond = {"5-20": 0, "not in top 20": 0}
        for q in store_q.values():
            if q.get("gold_rank") is None:
                if q.get("gold_rank_display") is None:
                    beyond["not in top 20"] += 1
                else:
                    beyond["5-20"] += 1
        dist["miss_split"] = beyond
    return dist


# ----------------------------------------------------------------------------- store / tagging
def book_of(rec):
    sid = rec.get("source_id", "")
    return sid[2:] if sid.startswith("pg") else sid


def build_chunk_index(records):
    """id -> {book, section, title, tag_kind}; verifies the 196 Tom Sawyer list fragments."""
    idx = {}
    frag = {"CONTENTS": 0, "ILLUSTRATIONS": 0}
    for r in records:
        sec = r.get("section") or {}
        title = str(sec.get("title", "")).strip()
        book = book_of(r)
        if book == "74" and title.upper() in TS_LIST_TITLES:
            kind = TAG_TS
            frag[title.upper()] += 1
        elif book == "43":
            kind = TAG_IN if isinstance(sec.get("number"), int) and sec["number"] >= 6 else TAG_CH15
        else:
            kind = TAG_DIST
        idx[r["id"]] = {"book": book, "source_id": r.get("source_id"),
                        "section": sec.get("number"), "title": title, "tag": kind}
    total = sum(frag.values())
    check = {"contents": frag["CONTENTS"], "illustrations": frag["ILLUSTRATIONS"],
             "total": total, "expected_total": TS_LIST_TOTAL,
             "expected_contents": TS_LIST_TITLES["CONTENTS"],
             "expected_illustrations": TS_LIST_TITLES["ILLUSTRATIONS"],
             "ok": frag["CONTENTS"] == 35 and frag["ILLUSTRATIONS"] == 161 and total == TS_LIST_TOTAL,
             "records": len(idx)}
    return idx, check


def displacing(question, index, label="scaled"):
    out = []
    for e in (question.get("ranking") or [])[:K]:
        info = index.get(e["id"])
        if info is None:
            raise StatsError(f"{label}: ranking id {e['id']!r} not in the store records")
        out.append({"book": info["book"], "chunk_id": e["id"], "section": info["section"],
                    "title": info["title"], "tag": info["tag"], "rank": e["rank"]})
    return out


def breakage_log(small, large, index, t5_status):
    lost, gained, moved = [], [], []
    for qid in ordered_ids(small, ("Q", "H", "F")):
        s, l = small[qid], large[qid]
        if hit_of(s) and not hit_of(l):
            disp = displacing(l, index)
            tags = [d["tag"] for d in disp]
            lost.append({
                "id": qid,
                "small_gold_rank": s["gold_rank"],
                "gold_rank_display": l.get("gold_rank_display"),
                "displacing_chunks": disp,
                "tags": sorted(set(tags)),
                "ts_list_fragment": TAG_TS in tags,
                "t5_status": t5_status,
                "cause": "TO BE NAMED (human)",
            })
        elif hit_of(l) and not hit_of(s):
            gained.append({"id": qid, "small_gold_rank": s.get("gold_rank"),
                           "small_gold_rank_display": s.get("gold_rank_display"),
                           "large_gold_rank": l["gold_rank"]})
        elif hit_of(l) and hit_of(s) and s["gold_rank"] != l["gold_rank"]:
            moved.append({"id": qid, "small_gold_rank": s["gold_rank"], "large_gold_rank": l["gold_rank"]})
    return lost, gained, moved


# ----------------------------------------------------------------------------- predictions
def predictions(rows, small, large, lost, gained):
    by = {r["subset"]: r for r in rows}
    a = by["all 76"]

    def band(pid, desc, val, lo, hi, point):
        return {"id": pid, "claim": desc, "observed": val, "band": [lo, hi], "point": point,
                "result": "HELD" if lo <= val <= hi else "DID NOT HOLD"}

    out = [
        band("P1", "all-76 hits@4", a["large"]["hits"], 40, 52, 46),
        band("P2", "Q01-Q16 hits", by["Q01-Q16"]["large"]["hits"], 8, 12, 10),
        band("P3", "H01-H30 hits", by["H01-H30"]["large"]["hits"], 16, 23, 20),
        band("P4", "F01-F30 hits", by["F01-F30"]["large"]["hits"], 12, 19, 16),
        band("P5", "all-76 MRR@4", a["large"]["mrr_at_4"], 0.34, 0.47, 0.41),
    ]
    out.append({"id": "P6", "claim": "large hits <= 54 and gains (c) <= 3",
                "observed": {"hits": a["large"]["hits"], "c": a["c_gained"]},
                "result": "HELD" if a["large"]["hits"] <= 54 and a["c_gained"] <= 3 else "DID NOT HOLD"})
    b = len(lost)
    n34 = sum(1 for q in lost if q["small_gold_rank"] in (3, 4))
    out.append({"id": "P7", "claim": ">= 60% of lost questions were rank 3 or 4 on the small store",
                "observed": {"lost": b, "rank_3_or_4": n34},
                "result": "HELD" if b == 0 or n34 * 10 >= 6 * b else "DID NOT HOLD",
                "note": "vacuous" if b == 0 else ""})
    r1 = [i for i in small if small[i].get("gold_rank") == 1]
    stay = [i for i in r1 if hit_of(large[i])]
    out.append({"id": "P8", "claim": ">= 23 of the 27 small-store rank-1 hits stay in the top 4",
                "observed": {"small_rank1": len(r1), "stay_in_top4": len(stay)},
                "result": "HELD" if len(stay) >= 23 else "DID NOT HOLD"})
    hi = a["delta_hit_bootstrap_95"][1]
    out.append({"id": "P9", "claim": "paired bootstrap 95% upper bound of Delta_hit (all 76) < 0",
                "observed": {"delta_hit": a["delta_hit"], "interval": a["delta_hit_bootstrap_95"]},
                "result": "HELD" if hi < 0 else "DID NOT HOLD"})
    pool = [d for q in lost for d in q["displacing_chunks"]]
    non15 = [d for d in pool if d["tag"] != TAG_CH15]
    tag_counts = {}
    for d in pool:
        tag_counts[d["tag"]] = tag_counts.get(d["tag"], 0) + 1
    out.append({"id": "P10", "claim": ">= half of pooled displacing chunks (large top 4 of every lost question) "
                                      "are not from #43 chapters 1-5",
                "observed": {"pooled": len(pool), "not_ch1_5": len(non15), "by_tag": tag_counts},
                "result": "HELD" if not pool or len(non15) * 2 >= len(pool) else "DID NOT HOLD",
                "note": "vacuous" if not pool else ""})
    out.append({"id": "P11", "claim": "Q17-Q20 still UNANSWERABLE after the manual read",
                "observed": None, "result": "NOT EVALUATED HERE (CF-4, lanes F / human read)"})
    return out


# ----------------------------------------------------------------------------- driver
def analyse(small, large, records, t5_status="PENDING"):
    index, frag_check = build_chunk_index(records)
    rows = subset_table(small, large)
    a = next(r for r in rows if r["subset"] == "all 76")
    lost, gained, moved = breakage_log(small, large, index, t5_status)
    cls = score_class(a["large"]["hits"], a["large"]["mrr_at_4"])
    result = {
        "format": "lab01-wp7-score-stats/1",
        "method": {"wilson_z": Z, "continuity_correction": False, "bootstrap_B": BOOTSTRAP_B,
                   "bootstrap_seed": BOOTSTRAP_SEED, "bootstrap_percentile_indices": [LO_IDX, HI_IDX],
                   "reseeded_per_subset": True, "k": K},
        "ts_list_fragment_check": frag_check,
        "subsets": rows,
        "gold_rank_distribution": {
            "small": rank_distribution(small),
            "large": rank_distribution(large, display=True),
        },
        "score_class": {"x_hits": a["large"]["hits"], "mrr_at_4": a["large"]["mrr_at_4"],
                        "h_s": H_S, "m_s": M_S, "class": cls},
        "predictions": predictions(rows, small, large, lost, gained),
        "lost_questions": lost,
        "gained_questions": gained,
        "rank_changed_still_hit": moved,
        "t5_status": t5_status,
    }
    return result


def f4(x):
    return f"{x:.4f}"


def f3(x):
    return f"{x:.3f}"


def render_md(res):
    L = []
    w = L.append
    w("### Benchmark statistics (generated by `wp7/score_stats.py`)")
    w("")
    m = res["method"]
    w(f"Method: Wilson z = {m['wilson_z']}, no continuity correction; paired percentile bootstrap over questions, "
      f"B = {m['bootstrap_B']}, `random.Random({m['bootstrap_seed']})` re-seeded per subset, indices "
      f"{m['bootstrap_percentile_indices'][0]} and {m['bootstrap_percentile_indices'][1]}; exact McNemar; "
      "Newcombe-Wilson secondary. Delta = large minus small. k = 4.")
    w("")
    w("| Subset | n | Small hits (rate) [Wilson] | Large hits (rate) [Wilson] | Delta_hit [paired bootstrap 95%] | "
      "b / c / McNemar p | Small MRR@4 | Large MRR@4 | Delta_MRR [95%] |")
    w("|---|---|---|---|---|---|---|---|---|")
    for r in res["subsets"]:
        s, l = r["small"], r["large"]
        w(f"| {r['subset']} | {r['n']} | {s['hits']} ({f3(s['rate'])}) [{f3(s['wilson'][0])}, {f3(s['wilson'][1])}] "
          f"| {l['hits']} ({f3(l['rate'])}) [{f3(l['wilson'][0])}, {f3(l['wilson'][1])}] "
          f"| {r['delta_hit']:+.4f} [{r['delta_hit_bootstrap_95'][0]:+.4f}, {r['delta_hit_bootstrap_95'][1]:+.4f}] "
          f"| {r['b_lost']} / {r['c_gained']} / {r['mcnemar_exact_p']:.4f} "
          f"| {f4(s['mrr_at_4'])} | {f4(l['mrr_at_4'])} "
          f"| {r['delta_mrr']:+.4f} [{r['delta_mrr_bootstrap_95'][0]:+.4f}, {r['delta_mrr_bootstrap_95'][1]:+.4f}] |")
    w("")
    w("Secondary (Newcombe-Wilson, unpaired) on hit rates:")
    w("")
    w("| Subset | Delta | Newcombe-Wilson 95% | 0 inside primary | 0 inside secondary | reading |")
    w("|---|---|---|---|---|---|")
    for r in res["subsets"]:
        nw = r["newcombe_wilson"]
        reading = "can't tell" if r["cant_tell"] else ("interval includes 0" if r["zero_inside_primary"]
                                                         else "interval excludes 0")
        w(f"| {r['subset']} | {nw['delta']:+.4f} | [{nw['interval'][0]:+.4f}, {nw['interval'][1]:+.4f}] "
          f"| {r['zero_inside_primary']} | {r['zero_inside_secondary']} | {reading} |")
    w("")
    gd = res["gold_rank_distribution"]
    w("Gold rank distribution, all 76 (rank 1 / 2 / 3 / 4 / miss):")
    w("")
    for lab in ("small", "large"):
        d = gd[lab]
        extra = ""
        if "miss_split" in d:
            ms = d["miss_split"]
            extra = f" (misses: gold at rank 5-20 = {ms['5-20']}, not in top 20 = {ms['not in top 20']})"
        w(f"- {lab}: {d['1']} / {d['2']} / {d['3']} / {d['4']} / {d['miss']}{extra}")
    w("")
    sc = res["score_class"]
    w(f"Score class (2.7): x = {sc['x_hits']}, MRR@4 = {f4(sc['mrr_at_4'])} -> **{sc['class']}**.")
    w("")
    w("Predictions (2.6):")
    w("")
    w("| # | Claim | Observed | Result |")
    w("|---|---|---|---|")
    for p in res["predictions"]:
        obs = p["observed"]
        if isinstance(obs, float):
            obs = f4(obs)
        w(f"| {p['id']} | {p['claim']} | {obs} | {p['result']}{(' (' + p['note'] + ')') if p.get('note') else ''} |")
    w("")
    fc = res["ts_list_fragment_check"]
    w(f"Tom Sawyer list-fragment check: CONTENTS {fc['contents']} + ILLUSTRATIONS {fc['illustrations']} = "
      f"{fc['total']} (expected {fc['expected_total']}) -> {'OK' if fc['ok'] else 'MISMATCH'}; store records: {fc['records']}.")
    w("")
    w(f"#### Lost questions ({len(res['lost_questions'])}), T5 status: {res['t5_status']}")
    w("")
    if not res["lost_questions"]:
        w("None.")
    for q in res["lost_questions"]:
        w(f"- **{q['id']}**: small gold_rank {q['small_gold_rank']}; large gold_rank_display "
          f"{q['gold_rank_display'] if q['gold_rank_display'] is not None else 'not in top 20'}; "
          f"tags {', '.join(q['tags'])}; T5 {q['t5_status']}; cause: {q['cause']}")
        for d in q["displacing_chunks"]:
            w(f"  - rank {d['rank']}: #{d['book']} `{d['chunk_id']}` [{d['title']}] {d['tag']}")
    w("")
    w(f"#### Gained questions ({len(res['gained_questions'])})")
    w("")
    if not res["gained_questions"]:
        w("None.")
    for q in res["gained_questions"]:
        w(f"- **{q['id']}**: small rank {q['small_gold_rank']} (display {q['small_gold_rank_display']}) "
          f"-> large rank {q['large_gold_rank']}")
    w("")
    w(f"#### Still hits, rank changed ({len(res['rank_changed_still_hit'])})")
    w("")
    for q in res["rank_changed_still_hit"]:
        w(f"- {q['id']}: {q['small_gold_rank']} -> {q['large_gold_rank']}")
    w("")
    return "\n".join(L)


def _read_records(store_dir):
    lab = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(lab, "store"))
    import store as store_mod  # noqa: E402

    _manifest, records = store_mod.read_store(store_dir)
    return records


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--small", required=True)
    ap.add_argument("--scaled", required=True)
    ap.add_argument("--store", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--out-md", required=True)
    ap.add_argument("--t5-status", choices=["PASS", "FAIL"], default=None)
    args = ap.parse_args(argv)
    try:
        small = load_scores(args.small)
        large = load_scores(args.scaled)
        if set(small) != set(large):
            raise StatsError("small and scaled question id sets differ")
        records = _read_records(args.store)
        res = analyse(small, large, records, args.t5_status or "PENDING")
    except (StatsError, OSError, ValueError, KeyError) as exc:
        print(f"score_stats: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # StoreError etc.
        print(f"score_stats: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    with open(args.out_json, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, indent=2, sort_keys=True)
        fh.write("\n")
    with open(args.out_md, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render_md(res))
    if not res["ts_list_fragment_check"]["ok"]:
        print("score_stats: WARNING Tom Sawyer list-fragment count is not 196 (35+161)", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
