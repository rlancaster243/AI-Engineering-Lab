#!/usr/bin/env python3
"""Can-fail proof of the WP-3 suite itself (acceptance 10). Stdlib only.

  python3 -B <path>/selfproof_lab05_wp3.py

Copies the lab folder (with the restored frozen files) into a scratch directory and
disables one detection in the scratch copy only: diff.classify reports `unchanged`
for every pair, so a planted miss is no longer reported as `regressed`. It then
runs the scratch copy's WP-3 command. The proof holds when the scratch record
reports CF-EV-RH, CF-EV-GR and CF-EV-CV as not detected with outcome grader_gap and
lists them in gap_case_ids and not_matched_case_ids, and CF-CTRL stays detected. The scratch command's exit
code is not required to be non-zero. Nothing in this lab folder is changed. Exit 0 when the proof holds.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
GOOD = '    return "unchanged" if b == r else ("improved" if r > b else "regressed")'
FAULT = '    return "unchanged"  # FAULT INJECTED in the scratch copy: detection disabled'
MUST_MISS = ("CF-EV-RH", "CF-EV-GR", "CF-EV-CV")


def main():
    scratch = tempfile.mkdtemp(prefix="l05-wp3-selfproof-")
    try:
        lab = os.path.join(scratch, "lab")
        shutil.copytree(LAB, lab, ignore=lambda d, n: [x for x in n if x in ("__pycache__", ".git") or x.endswith(".pyc")])
        dp = os.path.join(lab, "src", "diff.py")
        with open(dp, encoding="utf-8") as f:
            text = f.read()
        if text.count(GOOD) != 1:
            print("SELF-PROOF ERROR: the line to disable was not found once in the scratch diff.py")
            return 2
        with open(dp, "w", encoding="utf-8") as f:
            f.write(text.replace(GOOD, FAULT))
        out = os.path.join(scratch, "out")
        p = subprocess.run([sys.executable, "-B", os.path.join(lab, "src", "run_lab05_wp3.py"), "--out", out],
                           capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        print("scratch command (diff detection disabled): exit %d" % p.returncode)
        try:
            with open(os.path.join(out, "wp3-canfail-record.json"), encoding="utf-8") as f:
                rec = json.load(f)
            cases = {c["case_id"]: c for c in rec["cases"]}
            gaps = rec["gap_case_ids"]
        except (OSError, ValueError, KeyError) as e:
            print("SELF-PROOF ERROR: no record: %s" % e)
            return 2
        for cid in ("CF-CTRL",) + MUST_MISS:
            print("%s detected: %s | %s" % (cid, str(cases[cid]["detected"]).lower(), cases[cid]["observed_signal"]))
        print("gap_case_ids: %s" % gaps)
        nm = rec["not_matched_case_ids"]
        print("not_matched_case_ids: %s" % nm)
        holds = (all(not cases[c]["detected"] and cases[c]["outcome"] == "grader_gap" and c in gaps and c in nm
                     for c in MUST_MISS)
                 and cases["CF-CTRL"]["detected"] and "CF-CTRL" not in gaps and "CF-CTRL" not in nm)
        print("SELF-PROOF %s" % ("HOLDS: the suite reports the planted misses as not matched (not detected)"
                                 if holds else "FAILS"))
        return 0 if holds else 1
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
