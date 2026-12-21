#!/usr/bin/env python3
"""Lab 05 WP-5: can-fail proofs (a) to (d) of the measurement. Stdlib only.

  python3 -B canfail_lab05_wp5.py

Each plant goes in a scratch copy of the lab under a temp directory; the command and its
output are printed. Nothing in frozen/lab-01/ of the worktree is written. No scorer, diff,
validator, or harness file of the worktree changes. Exit 0 when every proof went red as
expected, 1 otherwise (a proof that does not go red is a gap, printed with its id).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import evidence as ev
import measurement as ms

LAB = ev.LAB_DIR
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
PLANT_FILE = "checker/output/wp6/mapping-generate.json"
REC = "wp5-measurement-record.json"


def _ignore(_d, names):
    return [n for n in names if n in ("__pycache__", ".git") or n.endswith(".pyc")]


def _copy_lab(work, name):
    lab = os.path.join(work, name, "lab")
    shutil.copytree(LAB, lab, ignore=_ignore)
    return lab


def _say(s=""):
    print(s)


def _run_cmd(lab, out):
    cmd = [sys.executable, "-B", os.path.join(lab, "src", "run_lab05_wp5.py"), "--out", out]
    p = subprocess.run(cmd, capture_output=True, text=True, env=ENV, cwd=os.path.dirname(lab))
    rec = None
    path = os.path.join(out, REC)
    if os.path.exists(path):
        with open(path, "rb") as f:
            rec = json.loads(f.read().decode("utf-8"))
    return p, rec


def _edit(lab, old, new):
    path = os.path.join(lab, "src", "canfail_suite.py")
    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    if text.count(old) != 1:
        raise RuntimeError("plant anchor not found once: %r" % old)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(old, new))


def _summary(rec):
    return "required %d/%d; probes %d/%d; control false_alarms %d, detected %s; rerun bytes equal committed: %s" % (
        rec["required"]["caught"], rec["required"]["n"], rec["probes"]["caught"], rec["probes"]["n"],
        rec["control"]["false_alarms"], str(rec["control"]["detected"]).lower(), str(rec["wp3_rerun_check"]["bytes_equal"]).lower())


def proof_a(work, base):
    _say("(a) disabling the detection of one required seeded regression lowers the required catch count by one")
    lab = _copy_lab(work, "a")
    _edit(lab, "    return [rows[c[0]] for c in CASES]",
          '    rows["CF-EV-RH"]["detected"] = False  # planted (scratch copy only)\n    rows["CF-EV-RH"]["outcome"] = "grader_gap"\n'
          "    return [rows[c[0]] for c in CASES]")
    _say("planted: in the scratch copy's src/canfail_suite.py, CF-EV-RH is forced to detected false")
    _say("command: python3 -B src/run_lab05_wp5.py --out <scratch out>   (unplanted, for the base count)")
    _say("output: %s" % _summary(base))
    p, rec = _run_cmd(lab, os.path.join(work, "a", "out"))
    _say("command: python3 -B src/run_lab05_wp5.py --out <scratch out>   (in the planted scratch copy)")
    if rec is None:
        _say("output: exit %d; no record; stderr: %s" % (p.returncode, p.stderr.strip()[-300:]))
        return False
    _say("output: exit %d; %s; not caught (required): %s" % (p.returncode, _summary(rec), rec["required"]["not_caught_case_ids"]))
    return (p.returncode == 0 and rec["required"]["caught"] == base["required"]["caught"] - 1
            and rec["required"]["n"] == base["required"]["n"] and rec["required"]["not_caught_case_ids"] == ["CF-EV-RH"])


def proof_b(work):
    _say("(b) a control that shows a regressed row gives a false-alarm count above 0")
    lab = _copy_lab(work, "b")
    _edit(lab, '_eval_case("CF-CTRL", evidence, baselines, work, lambda s: None)',
          '_eval_case("CF-CTRL", evidence, baselines, work, _plant_rh)')
    _say("planted: in the scratch copy's src/canfail_suite.py, the control plants the CF-EV-RH change (Q01 gold_rank null) in its scratch evidence")
    p, rec = _run_cmd(lab, os.path.join(work, "b", "out"))
    _say("command: python3 -B src/run_lab05_wp5.py --out <scratch out>   (in the planted scratch copy)")
    if rec is None:
        _say("output: exit %d; no record; stderr: %s" % (p.returncode, p.stderr.strip()[-300:]))
        return False
    _say("output: exit %d; %s; control outcome: %s" % (p.returncode, _summary(rec), rec["control"]["outcome"]))
    return p.returncode == 0 and rec["control"]["false_alarms"] > 0 and not rec["control"]["detected"]


def proof_c(work):
    _say("(c) one changed byte in a restored frozen file makes check_frozen.py fail and the WP-5 command refuse to run")
    lab = _copy_lab(work, "c")
    target = os.path.join(lab, "frozen", "lab-01", *PLANT_FILE.split("/"))
    with open(target, "rb") as f:
        data = f.read()
    with open(target, "wb") as f:
        f.write(data[:-1] + bytes([data[-1] ^ 0x01]))
    _say("planted: one byte changed in the scratch copy of frozen/lab-01/%s" % PLANT_FILE)
    p1 = subprocess.run([sys.executable, "-B", os.path.join(lab, "frozen", "check_frozen.py")],
                        capture_output=True, text=True, env=ENV)
    _say("command: python3 -B frozen/check_frozen.py   (in the scratch copy)")
    _say("output: exit %d; %s" % (p1.returncode, " | ".join((p1.stdout + p1.stderr).strip().splitlines()[-2:])))
    out = os.path.join(work, "c", "out")
    p2, _ = _run_cmd(lab, out)
    wrote = os.path.exists(out) and bool(os.listdir(out))
    _say("command: python3 -B src/run_lab05_wp5.py --out <scratch out>   (in the scratch copy)")
    _say("output: exit %d; stderr last line: %s; record written: %s"
         % (p2.returncode, p2.stderr.strip().splitlines()[-1] if p2.stderr.strip() else "", wrote))
    return p1.returncode != 0 and p2.returncode != 0 and not wrote and "REFUSING TO RUN" in p2.stderr


def proof_d():
    _say("(d) the Wilson function matches the hand-computed values (registered before the code existed)")
    hand = {(8, 8): (0.6756, 1.0000), (0, 3): (0.0000, 0.5615)}
    ok = True
    for (k, n), (lo, hi) in sorted(hand.items(), reverse=True):
        _say("command: measurement.wilson(%d, %d)" % (k, n))
        w = ms.wilson(k, n)
        good = abs(w["low"] - lo) < 5e-5 and abs(w["high"] - hi) < 5e-5
        _say("output: %s; hand-computed [%.4f, %.4f]; match to 4 decimals: %s" % (w, lo, hi, good))
        ok = ok and good
    return ok


def main():
    work = tempfile.mkdtemp(prefix="l05-wp5-canfail-")
    results = {}
    try:
        _say("base run (no plant), scratch output")
        bp, base = _run_cmd(LAB, os.path.join(work, "base"))
        _say("command: python3 -B src/run_lab05_wp5.py --out <scratch out>")
        if base is None:
            _say("output: exit %d; no record; stderr: %s" % (bp.returncode, bp.stderr.strip()[-300:]))
            return 1
        _say("output: exit %d; %s" % (bp.returncode, _summary(base)))
        _say()
        results["a"] = proof_a(work, base)
        _say()
        results["b"] = proof_b(work)
        _say()
        results["c"] = proof_c(work)
        _say()
        results["d"] = proof_d()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    _say()
    for k in sorted(results):
        _say("proof (%s): %s" % (k, "went red as expected" if results[k] else "GAP: did not go red"))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
