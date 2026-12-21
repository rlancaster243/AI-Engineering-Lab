#!/usr/bin/env python3
"""Lab 05 WP-2: the one command. Stdlib only.

  python3 -B <path>/run_lab05_wp2.py [--out DIR] [--frozen-root DIR] [--subject-rank REL]

Works from any working directory (paths come from this file's location).
Steps: run frozen/check_frozen.py and refuse (exit 1) unless it exits 0; score
the frozen Lab 01 evidence; write the run record, the baseline records, and the
diffs; validate them; print per-dimension counts. It prints no blended score.
Before running on a clean checkout, restore the 7 untracked frozen files (see
src/README.md). Exit 0 ok, 1 refused or failed, 2 usage.
"""
import argparse
import os
import subprocess
import sys
import tempfile

import baseline as bl
import diff as diffmod
import dimensions
import evidence as ev
import records
import validate
import scorer_retrieval_hit

DEFAULT_SUBJECT = bl.RETRIEVAL_PATH
# sha256 of the committed frozen/lab-01/MANIFEST.sha256. Another tree with its own
# matching manifest must not pass as the frozen evidence.
PINNED_MANIFEST_SHA256 = "3553589507eaf290c83865a9dc54447e45b451eed95548771c2215aa78bd5e57"
RUN_ID = "lab05-wp2-lab01-frozen-best-arm"
RECORDED_STATS = "wp8/output/stats.json"
STATS_KEYS = {"Q": "Q01-Q16", "H": "H01-H30", "F": "F01-F30"}


def run_check_frozen(frozen_root, script=ev.CHECK_SCRIPT):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        p = subprocess.run([sys.executable, "-B", script, "--root", frozen_root],
                           capture_output=True, text=True, env=env)
    except OSError as e:
        return 127, "cannot run %s: %s" % (script, e)
    return p.returncode, (p.stdout + p.stderr).strip()


def fmt_counts(c):
    return " ".join("%s=%d" % (k, c[k]) for k in sorted(c) if k != "n") + " n=%d" % c["n"]


def subset_counts(results, dimension):
    out = {}
    for r in results:
        if r["dimension"] == dimension:
            c = out.setdefault(r["subset"], {v: 0 for v in dimensions.values(dimension)} | {"n": 0})
            c[r["value"]] += 1
            c["n"] += 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the Lab 05 WP-2 suite over frozen Lab 01 evidence")
    ap.add_argument("--out", default=None, help="output directory (default: a new temp directory)")
    ap.add_argument("--frozen-root", default=ev.DEFAULT_ROOT, help="frozen evidence directory (default: frozen/lab-01 in this lab)")
    ap.add_argument("--subject-rank", default=DEFAULT_SUBJECT,
                    help="frozen-relative rank.*.jsonl to score as the run subject (default %s)" % DEFAULT_SUBJECT)
    a = ap.parse_args(argv)

    try:
        with open(os.path.join(a.frozen_root, "MANIFEST.sha256"), "rb") as f:
            got = ev.sha256_bytes(f.read())
    except OSError as e:
        print("REFUSING TO RUN: manifest unreadable: %s" % e, file=sys.stderr)
        return 1
    if got != PINNED_MANIFEST_SHA256:
        print("REFUSING TO RUN: MANIFEST.sha256 of %s has sha256 %s, not the pinned %s (not the frozen Lab 01 tree)"
              % (a.frozen_root, got, PINNED_MANIFEST_SHA256), file=sys.stderr)
        return 1

    rc, text = run_check_frozen(a.frozen_root)
    if rc != 0:
        print(text, file=sys.stderr)
        print("REFUSING TO RUN: check_frozen.py exit %d (need 0). Restore the untracked frozen files, see src/README.md." % rc,
              file=sys.stderr)
        return 1
    print("check_frozen: %s (exit 0)" % (text.splitlines()[-1] if text else "ok"))

    try:
        evidence = ev.Evidence(a.frozen_root)
        base_ret = bl.build_retrieval_baseline(evidence, 0)
        base_grd = bl.build_grounding_baseline(evidence, 0)
        scored = bl.score_wp6(evidence)
        scored[scorer_retrieval_hit.DIMENSION] = bl.score_retrieval(evidence, a.subject_rank)
        paths = [a.subject_rank] + bl.WP6_PATHS
        run_id = RUN_ID if a.subject_rank == DEFAULT_SUBJECT else "lab05-wp2-lab01-frozen-" + \
            a.subject_rank.rsplit("/", 1)[-1].replace(".jsonl", "")
        run = records.build_run_record(
            run_id, "lab01 frozen outputs: retrieval %s and WP-6 generator claims" % a.subject_rank,
            scored, evidence, paths, 0)
        stats = evidence.json(RECORDED_STATS)["arms"]["opt1"]["stats"]
    except (ev.EvidenceError, ValueError, KeyError, OSError, TypeError, AttributeError) as e:
        print("ERROR %s" % e, file=sys.stderr)
        return 1

    out = a.out or tempfile.mkdtemp(prefix="l05-wp2-")
    os.makedirs(out, exist_ok=True)
    written = []
    for rec in (run, base_ret, base_grd):
        p = os.path.join(out, records.run_filename(rec["run_id"]))
        written.append((p, records.write_record(rec, p)))
    bases = {}
    for b in (base_ret, base_grd):
        with open(os.path.join(out, records.run_filename(b["run_id"])), "rb") as f:
            bases[b["run_id"]] = f.read()
    diffs = []
    for b in (base_ret, base_grd):
        d = diffmod.build_diff(run, b, bases[b["run_id"]])
        p = os.path.join(out, diffmod.diff_filename(run["run_id"], b["run_id"]))
        written.append((p, records.write_record(d, p)))
        diffs.append(d)

    failed = 0
    for p, _ in written:
        errs = validate.validate_file(p)
        if errs:
            failed += 1
            print("INVALID %s" % p, file=sys.stderr)
            for e in errs:
                print("  - %s" % e, file=sys.stderr)
    if failed:
        return 1

    print("out: %s" % out)
    for p, sha in written:
        print("wrote %s sha256=%s" % (os.path.basename(p), sha))
    for rec in (run, base_ret, base_grd):
        print("record %s" % rec["run_id"])
        for dim in sorted(rec["per_dimension_counts"]):
            print("  %s: %s" % (dim, fmt_counts(rec["per_dimension_counts"][dim])))
    for d in diffs:
        print("diff %s vs %s" % (d["run_id"], d["baseline_id"]))
        for dim in sorted(d["per_dimension"]):
            print("  %s: %s" % (dim, " ".join("%s=%d" % (k, d["per_dimension"][dim][k]) for k in diffmod.CHANGES)))
    print("retrieval_hit by subset (run subject %s)" % a.subject_rank)
    for s, c in sorted(subset_counts(run["results"], "retrieval_hit").items()):
        rec_hits = stats[STATS_KEYS[s]]["opt_hits"] if s in STATS_KEYS else None
        note = ""
        if a.subject_rank == DEFAULT_SUBJECT and rec_hits is not None:
            note = "  recorded hits in stats.json: %d (%s)" % (rec_hits, "agrees" if rec_hits == c["hit"] else "DIFFERS")
        print("  %s: hit=%d miss=%d n=%d%s" % (s, c["hit"], c["miss"], c["n"], note))
    print("abstain_correct: OPEN (no frozen per-question answerable flag)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
