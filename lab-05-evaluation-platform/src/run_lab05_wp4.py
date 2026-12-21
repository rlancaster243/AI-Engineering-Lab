#!/usr/bin/env python3
"""Lab 05 WP-4: the judge calibration command. Stdlib only.

  python3 -B <path>/run_lab05_wp4.py [--out DIR] [--frozen-root DIR] [--register FILE]

Runs the manifest pin and frozen/check_frozen.py first. It refuses (exit 1, writes
nothing) unless both pass. Then it runs the calibration harness (a recorded judge
label file against the agent reference; no model call), writes the calibration record
to DIR, and prints a summary. Human agreement is OPEN while no human label file exists.
It prints no blended score. Exit 0 ok, 1 refused or failed, 2 usage.
Deterministic: no timestamp, absolute path, or random value in the record.
"""
import argparse
import os
import sys
import tempfile

import calibration as cal
import evidence as ev
import run_lab05_wp2 as wp2

RECORD_NAME = "wp4-calibration-record.json"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the Lab 05 WP-4 judge calibration")
    ap.add_argument("--out", default=None, help="output directory (default: a new temp directory)")
    ap.add_argument("--frozen-root", default=ev.DEFAULT_ROOT,
                    help="frozen evidence directory (default: frozen/lab-01 in this lab)")
    ap.add_argument("--register", default=cal.DEFAULT_REGISTER, help="label register (default: the committed one)")
    a = ap.parse_args(argv)

    try:
        with open(os.path.join(a.frozen_root, "MANIFEST.sha256"), "rb") as f:
            got = ev.sha256_bytes(f.read())
    except OSError as e:
        print("REFUSING TO RUN: manifest unreadable: %s" % e, file=sys.stderr)
        return 1
    if got != wp2.PINNED_MANIFEST_SHA256:
        print("REFUSING TO RUN: MANIFEST.sha256 has sha256 %s, not the pinned %s" % (got, wp2.PINNED_MANIFEST_SHA256),
              file=sys.stderr)
        return 1
    rc, text = wp2.run_check_frozen(a.frozen_root)
    if rc != 0:
        print(text, file=sys.stderr)
        print("REFUSING TO RUN: check_frozen.py exit %d (need 0). Restore the untracked frozen files, see src/README.md." % rc,
              file=sys.stderr)
        return 1
    print("check_frozen: %s (exit 0)" % (text.splitlines()[-1] if text else "ok"))

    try:
        rec = cal.run(a.frozen_root, a.register, rc)
    except (cal.CalibrationError, ev.EvidenceError, OSError, ValueError, KeyError) as e:
        print("ERROR %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1
    out = a.out or tempfile.mkdtemp(prefix="l05-wp4-out-")
    os.makedirs(out, exist_ok=True)
    sha = cal.write_record(rec, os.path.join(out, RECORD_NAME))
    ag, js = rec["agent_agreement"], rec["judge_self_agreement"]
    print("out: %s" % out)
    print("wrote %s sha256=%s" % (RECORD_NAME, sha))
    print("dimension: %s | judge: %s (%s, writer kind %s)" % (rec["dimension"], rec["judge"]["judge_id"],
                                                             rec["judge"]["path"], rec["judge"]["writer_kind"]))
    print("human_agreement: %s | human_n: %d" % (rec["human_agreement"], rec["human_n"]))
    print("agent_agreement: %d/%d (%s)" % (ag["agree"], ag["n"], ag["kind"]))
    print("judge_self_agreement: %d/%d (independent: false, the same labels)" % (js["agree"], js["n"]))
    print("judged rows written: %d" % len(rec["judged_rows"]))
    for r in rec["items"]:
        print("%s %s judge=%s agent_reference=%s human=%s agree=%s" % (
            r["item_id"], r["claim_id"], r["judge_label"], r["reference_labels"]["agent_reference"],
            r["reference_labels"]["human"] or "OPEN", str(r["agreement"]["agent_reference"]).lower()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
