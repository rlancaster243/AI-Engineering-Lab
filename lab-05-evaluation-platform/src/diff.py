"""l05-diff/1 regression diff. Per-dimension counts and one row per (question, dimension).

CLI: python3 -B diff.py RUN.json BASELINE.json [--out DIR]
The diff covers the union of the dimensions of both records. A pair in only one
record is `added` (run only) or `removed` (baseline only), never dropped. Unchanged
pairs get a row.
"""
import argparse
import json
import os
import sys

import dimensions
import records
from evidence import sha256_bytes

SCHEMA_DIFF = "l05-diff/1"
CHANGES = ("improved", "regressed", "unchanged", "added", "removed")


def classify(dimension, base, run):
    if base is None:
        return "added"
    if run is None:
        return "removed"
    b, r = dimensions.rank(dimension, base), dimensions.rank(dimension, run)
    return "unchanged" if b == r else ("improved" if r > b else "regressed")


def pair_values(record):
    return {(r["question_id"], r["dimension"]): r["value"] for r in record["results"]}


def build_diff(run, baseline, baseline_bytes):
    b, r = pair_values(baseline), pair_values(run)
    dims = sorted({d for _, d in b} | {d for _, d in r})
    rows = []
    for (qid, dim) in sorted(set(b) | set(r), key=lambda p: (p[1], p[0])):
        bv, rv = b.get((qid, dim)), r.get((qid, dim))
        rows.append({"question_id": qid, "dimension": dim, "baseline": bv, "run": rv,
                     "change": classify(dim, bv, rv)})
    per_dim = {d: {c: 0 for c in CHANGES} for d in dims}
    for row in rows:
        per_dim[row["dimension"]][row["change"]] += 1
    return {
        "schema": SCHEMA_DIFF,
        "run_id": run["run_id"],
        "baseline_id": baseline["run_id"],
        "baseline_sha256": sha256_bytes(baseline_bytes),
        "per_dimension": per_dim,
        "per_question": rows,
    }


def diff_filename(run_id, baseline_id):
    return "diff-%s-vs-%s.json" % (run_id, baseline_id)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write an l05-diff/1 record")
    ap.add_argument("run")
    ap.add_argument("baseline")
    ap.add_argument("--out", default=".", help="output directory (default: current directory)")
    a = ap.parse_args(argv)
    try:
        with open(a.run, "rb") as f:
            run = json.loads(f.read().decode("utf-8"))
        with open(a.baseline, "rb") as f:
            bbytes = f.read()
        baseline = json.loads(bbytes.decode("utf-8"))
        d = build_diff(run, baseline, bbytes)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print("ERROR %s" % e, file=sys.stderr)
        return 2
    path = os.path.join(a.out, diff_filename(d["run_id"], d["baseline_id"]))
    records.write_record(d, path)
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
