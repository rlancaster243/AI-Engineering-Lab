#!/usr/bin/env python3
"""Lab 05 WP-6: can-fail proofs (a) to (d). Stdlib only.

  python3 -B canfail_lab05_wp6.py

Each plant goes in a scratch copy of the lab under a temp directory; the command and its
output are printed. Nothing under frozen/ of the worktree is written, and no file of the
worktree changes. Proof (a) needs the base versions of validate.py and scorer_citation_valid.py:
they are committed as data files under docs/engineering/wp6-base-versions/ (byte copies of
`git show c9e108bc...:./src/<name>.py`, pinned by sha256 below), so no repository is needed.
Exit 0 when every proof went red as expected, 1 otherwise.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

import evidence as ev

LAB = ev.LAB_DIR
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
BASE_DIR = "docs/engineering/wp6-base-versions"
BASE_SHA = {
    "src/validate.py": "993b22e4264d387ed637a3f3e935df3361f2d5fdfd096d989e35e7232ce96532",
    "src/scorer_citation_valid.py": "a1d1c87b4f05c83d3dc13ac4e060f928616f5499175c9dc773c04c699a3adae8",
}
PROBES = ("CF-FU3", "CF-FU4", "CF-FU6")
INGEST_FILE = "frozen/lab-03/outputs/wp5-measurement.json"


def _ignore(_d, names):
    return [n for n in names if n in ("__pycache__", ".git") or n.endswith(".pyc")]


def _copy_lab(work, name):
    lab = os.path.join(work, name, "lab")
    shutil.copytree(LAB, lab, ignore=_ignore)
    return lab


def _run(lab, rel_script, *args):
    cmd = [sys.executable, "-B", os.path.join(lab, rel_script)] + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=os.path.dirname(lab))


def _json(path):
    with open(path, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


def _probe_line(rec):
    by = {c["case_id"]: c["outcome"] for c in rec["cases"]}
    req = [c for c in rec["cases"] if c["required"] and c["case_id"] != "CF-CTRL"]
    return "probes: %s; probes caught %d of 3; required detected %d of %d; control outcome %s" % (
        ", ".join("%s=%s" % (p, by[p]) for p in PROBES), sum(1 for p in PROBES if by[p] == "detected"),
        sum(1 for c in req if c["detected"]), len(req), by["CF-CTRL"])


def proof_a(work):
    print("(a) remove the L05-1 fix: the three probes are not caught again")
    head = _copy_lab(work, "a_head")
    p = _run(head, "src/run_lab05_wp3.py", "--out", os.path.join(work, "a_head", "out"))
    head_rec = _json(os.path.join(work, "a_head", "out", "wp3-canfail-record.json"))
    print("command: python3 -B src/run_lab05_wp3.py --out <scratch out>   (head files, scratch copy)  exit %d" % p.returncode)
    print("output: %s" % _probe_line(head_rec))
    lab = _copy_lab(work, "a_base")
    for rel, sha in BASE_SHA.items():
        src = os.path.join(LAB, *BASE_DIR.split("/"), os.path.basename(rel) + ".base")
        try:
            with open(src, "rb") as f:
                data = f.read()
        except OSError as e:
            print("output: cannot read committed base copy %s: %s" % (src, e))
            return False
        if hashlib.sha256(data).hexdigest() != sha:
            print("output: committed base copy of %s does not match its pinned sha256" % rel)
            return False
        with open(os.path.join(lab, *rel.split("/")), "wb") as f:
            f.write(data)
    print("planted: in the scratch copy, src/validate.py and src/scorer_citation_valid.py are the base versions (%s/*.base, sha256-pinned, copies of c9e108bc)" % BASE_DIR)
    p = _run(lab, "src/run_lab05_wp3.py", "--out", os.path.join(work, "a_base", "out"))
    rec = _json(os.path.join(work, "a_base", "out", "wp3-canfail-record.json"))
    print("command: python3 -B src/run_lab05_wp3.py --out <scratch out>   (planted scratch copy)  exit %d" % p.returncode)
    print("output: %s" % _probe_line(rec))
    by = {c["case_id"]: c["outcome"] for c in rec["cases"]}
    ok = all(by[x] == "grader_gap" for x in PROBES) and all(c["outcome"] == "detected" for c in head_rec["cases"])
    print("expected: head 3 of 3 caught, planted copy 0 of 3 caught -> %s" % ("RED as expected" if ok else "NOT RED (gap)"))
    return ok


def _wp6(lab, out):
    p = _run(lab, "src/run_lab05_wp6.py", "--out", out)
    rec = None
    path = os.path.join(out, "wp6-hardening-record.json")
    if os.path.exists(path):
        rec = _json(path)
    return p, rec


def proof_b(work):
    print("(b) make the L05-2 scorer treat an unanswerable question as answerable: the count changes")
    base_p, base_rec = _wp6(_copy_lab(work, "b_head"), os.path.join(work, "b_head", "out"))
    c0 = base_rec["abstain_correct_partial"]["counts"]
    print("command: python3 -B src/run_lab05_wp6.py --out <scratch out>   (head files, scratch copy)  exit %d" % base_p.returncode)
    print("output: abstain_correct pass %d, fail %d, n %d" % (c0["pass"], c0["fail"], c0["n"]))
    lab = _copy_lab(work, "b_plant")
    path = os.path.join(lab, "src", "scorer_abstain_correct.py")
    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    old = "    return {q: int(q[1:]) <= last_true for q in QUESTIONS}"
    if text.count(old) != 1:
        print("output: plant anchor not found")
        return False
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(old, "    return {q: True for q in QUESTIONS}  # planted (scratch copy only)"))
    print("planted: in the scratch copy's parse_flags, every question is answerable (Q17..Q20 are treated as answerable)")
    p, rec = _wp6(lab, os.path.join(work, "b_plant", "out"))
    c1 = rec["abstain_correct_partial"]["counts"]
    print("command: python3 -B src/run_lab05_wp6.py --out <scratch out>   (planted scratch copy)  exit %d" % p.returncode)
    print("output: abstain_correct pass %d, fail %d, n %d" % (c1["pass"], c1["fail"], c1["n"]))
    ok = c1 != c0
    print("expected: the pass and fail counts change -> %s" % ("RED as expected" if ok else "NOT RED (gap)"))
    return ok


def proof_c(work):
    print("(c) change one byte of one ingested frozen file: the ingest check exits non-zero")
    lab = _copy_lab(work, "c")
    path = os.path.join(lab, *INGEST_FILE.split("/"))
    with open(path, "rb") as f:
        data = bytearray(f.read())
    data[0] ^= 1
    with open(path, "wb") as f:
        f.write(bytes(data))
    print("planted: in the scratch copy, one byte of %s is changed" % INGEST_FILE)
    p = _run(lab, "frozen/check_frozen_ingest.py")
    print("command: python3 -B frozen/check_frozen_ingest.py   (scratch copy)  exit %d" % p.returncode)
    for line in (p.stdout + p.stderr).strip().splitlines():
        print("output: %s" % line)
    q, _ = _wp6(lab, os.path.join(work, "c", "out"))
    print("command: python3 -B src/run_lab05_wp6.py --out <scratch out>   (scratch copy)  exit %d" % q.returncode)
    print("output: %s" % (q.stderr.strip().splitlines() or [""])[-1])
    ok = p.returncode == 1 and "MISMATCH outputs/wp5-measurement.json" in p.stdout and q.returncode == 1
    print("expected: exit non-zero, MISMATCH named, WP-6 command refuses -> %s" % ("RED as expected" if ok else "NOT RED (gap)"))
    return ok


def proof_d(work):
    print("(d) remove one ingested frozen file: the ingest check exits non-zero")
    lab = _copy_lab(work, "d")
    os.remove(os.path.join(lab, *INGEST_FILE.split("/")))
    print("planted: in the scratch copy, %s is removed" % INGEST_FILE)
    p = _run(lab, "frozen/check_frozen_ingest.py")
    print("command: python3 -B frozen/check_frozen_ingest.py   (scratch copy)  exit %d" % p.returncode)
    for line in (p.stdout + p.stderr).strip().splitlines():
        print("output: %s" % line)
    ok = p.returncode == 1 and "MISSING outputs/wp5-measurement.json" in p.stdout
    print("expected: exit non-zero, MISSING named -> %s" % ("RED as expected" if ok else "NOT RED (gap)"))
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lab 05 WP-6 can-fail proofs (a) to (d)")
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="l05-wp6-proof-") as work:
        results = {"a": proof_a(work)}
        print()
        results["b"] = proof_b(work)
        print()
        results["c"] = proof_c(work)
        print()
        results["d"] = proof_d(work)
    print()
    for k in sorted(results):
        print("proof (%s): %s" % (k, "red as expected" if results[k] else "GAP"))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
