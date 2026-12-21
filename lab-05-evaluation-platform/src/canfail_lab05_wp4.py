#!/usr/bin/env python3
"""Lab 05 WP-4: can-fail proofs (a) to (d) of the calibration slice. Stdlib only.

  python3 -B canfail_lab05_wp4.py

Each proof plants one change in a scratch copy under a temp directory and prints the
command and its output. It never writes to frozen/lab-01/ in the worktree. It changes no
scorer, diff, validator, or harness. Exit 0 when every proof went red as expected,
1 otherwise (a proof that does not go red is a gap, printed with its id).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import calibration as cal
import evidence as ev

LAB = ev.LAB_DIR
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
PLANT_FILE = cal.PACKET


def _ignore(_d, names):
    return [n for n in names if n in ("__pycache__", ".git") or n.endswith(".pyc")]


def _copy_lab(work, name):
    lab = os.path.join(work, name, "lab")
    shutil.copytree(LAB, lab, ignore=_ignore)
    return lab


def _say(s=""):
    print(s)


def proof_a():
    _say("(a) a judged row without agreement_rate is rejected")
    good = {"kind": "judge", "judge_id": cal.JUDGE_ID, "agreement_rate": 0.5, "agreement_n": 4,
            "question_id": "Q05", "subset": "Q", "dimension": cal.DIMENSION, "value": "supported", "label": "OBSERVED",
            "detail": {"label_source": "human", "human_n": 4, "human_agreement": "2/4"}}  # synthetic shape check, not a label
    proxy = dict(good, agreement_rate=1.0, agreement_n=19,
                 detail={"label_source": "agent_reference", "human_n": 0, "human_agreement": "19/19",
                             "agreement_kind": "human agreement"})
    bad = {k: v for k, v in good.items() if k != "agreement_rate"}
    _say("command: calibration.check_judged_rows([row with agreement_rate])")
    e_good = cal.check_judged_rows([good])
    _say("output: %s" % (e_good or "no errors"))
    _say("command: calibration.check_judged_rows([same row, agreement_rate removed])")
    e_bad = cal.check_judged_rows([bad])
    _say("output: %s" % e_bad)
    _say("command: calibration.check_judged_rows([row with human_n 0 that presents the agent proxy 19/19 as a human agreement])")
    e_proxy = cal.check_judged_rows([proxy])
    _say("output: %s" % e_proxy)
    return not e_good and any("agreement_rate" in e for e in e_bad) and any("OPEN" in e for e in e_proxy)


def proof_b(work):
    _say("(b) a label file marked human whose writer is an agent seat is rejected")
    reg, _ = cal.load_register()
    lab = _copy_lab(work, "b")
    scratch = os.path.join(lab, "docs", "engineering", "wp4-label-register.json")
    bad = json.loads(json.dumps(reg))
    # Everything else is valid: a human entry with a valid path under human-labels/, a sha256, writer_kind human,
    # the writer on human_reviewers, and the human_label_files list matching. Only the writer is an agent seat.
    human_path = cal.HUMAN_DIR + "scratch-agent-writer.txt"
    bad["files"].append({"path": human_path, "role": "human", "writer": "Debug Examiner", "writer_kind": "human",
                         "sha256": "4" * 64})
    bad["human_label_files"] = [human_path]
    bad["human_reviewers"] = ["Debug Examiner"]
    with open(scratch, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(bad, sort_keys=True, indent=2) + "\n")
    _say("command: calibration.check_register(<scratch register with one human entry, valid path, writer Debug Examiner>)")
    errs = cal.check_register(bad)
    _say("output: %s" % errs)
    cmd = [sys.executable, "-B", os.path.join(LAB, "src", "run_lab05_wp4.py"), "--register", scratch,
           "--out", os.path.join(work, "b", "out")]
    _say("command: python3 -B src/run_lab05_wp4.py --register <scratch register> --out <scratch out>")
    p = subprocess.run(cmd, capture_output=True, text=True, env=ENV)
    wrote = os.path.exists(os.path.join(work, "b", "out", "wp4-calibration-record.json"))
    _say("output: exit %d; stderr: %s; record written: %s" % (p.returncode, p.stderr.strip().splitlines()[-1] if p.stderr.strip() else "", wrote))
    # The agent writer is the reason. The allowlist error is the same cause (an agent name on the list); no
    # error is about the path, the sha256, the role/kind pair, or the human_label_files list.
    other = [e for e in errs if "agent" not in e]
    only = any("files[2]" in e and "agent seat" in e for e in errs) and not other
    _say("agent-writer error present and no other kind of error: %s" % only)
    return only and p.returncode != 0 and not wrote


def proof_c(work):
    _say("(c) one changed judge label lowers the agreement count by one")
    _say("note: proof (c) runs the harness directly (calibration.run), not the WP-4 command, because an edited manifest "
         "fails the command's manifest pin. The scratch copy gets a matching edited manifest and register sha256.")
    root = os.path.join(work, "c", "frozen")
    shutil.copytree(ev.DEFAULT_ROOT, root)
    jpath = os.path.join(root, *cal.CLAUDEBOT.split("/"))
    with open(jpath, "rb") as f:
        data = f.read()
    changed = data.replace(b"I001 SUPPORTED", b"I001 UNSUPPORTED", 1)
    with open(jpath, "wb") as f:
        f.write(changed)
    sha = ev.sha256_bytes(changed)
    mpath = os.path.join(root, "MANIFEST.sha256")
    with open(mpath, "r", encoding="utf-8", newline="") as f:
        lines = f.read().split("\n")
    old = ev.sha256_bytes(data)
    lines = [(sha + l[64:]) if l.startswith(old) else l for l in lines]
    with open(mpath, "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines))
    reg, _ = cal.load_register()
    for fl in reg["files"]:
        if fl["role"] == "judge":
            fl["sha256"] = sha
    base = cal.run()
    _say("command: calibration.run() on the real frozen root")
    _say("output: agent_agreement %d/%d" % (base["agent_agreement"]["agree"], base["agent_agreement"]["n"]))
    rpath = os.path.join(work, "c", "register.json")
    with open(rpath, "w", encoding="utf-8") as f:
        f.write(json.dumps(reg, sort_keys=True, indent=2) + "\n")
    rec = cal.run(root, rpath)
    miss = [r["item_id"] for r in rec["items"] if r["agreement"]["agent_reference"] is False]
    _say("command: calibration.run() on a scratch frozen copy with I001 changed to UNSUPPORTED in the judge file")
    _say("output: agent_agreement %d/%d; items not agreeing: %s; judge_self_agreement %d/%d"
         % (rec["agent_agreement"]["agree"], rec["agent_agreement"]["n"], miss,
            rec["judge_self_agreement"]["agree"], rec["judge_self_agreement"]["n"]))
    return (rec["agent_agreement"]["agree"] == base["agent_agreement"]["agree"] - 1
            and rec["agent_agreement"]["n"] == base["agent_agreement"]["n"] and miss == ["I001"])


def proof_d(work):
    _say("(d) a changed frozen Layer B file makes check_frozen.py fail and the WP-4 command refuses to run")
    lab = _copy_lab(work, "d")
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
    out = os.path.join(work, "d", "out")
    p2 = subprocess.run([sys.executable, "-B", os.path.join(lab, "src", "run_lab05_wp4.py"), "--out", out],
                        capture_output=True, text=True, env=ENV)
    wrote = os.path.exists(out) and bool(os.listdir(out))
    _say("command: python3 -B src/run_lab05_wp4.py --out <scratch out>   (in the scratch copy)")
    _say("output: exit %d; stderr last line: %s; record written: %s"
         % (p2.returncode, p2.stderr.strip().splitlines()[-1] if p2.stderr.strip() else "", wrote))
    return p1.returncode != 0 and p2.returncode != 0 and not wrote and "REFUSING TO RUN" in p2.stderr


def main():
    work = tempfile.mkdtemp(prefix="l05-wp4-canfail-")
    results = {}
    try:
        results["a"] = proof_a()
        _say()
        results["b"] = proof_b(work)
        _say()
        results["c"] = proof_c(work)
        _say()
        results["d"] = proof_d(work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    _say()
    for k in sorted(results):
        _say("proof (%s): %s" % (k, "went red as expected" if results[k] else "GAP: did not go red"))
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
