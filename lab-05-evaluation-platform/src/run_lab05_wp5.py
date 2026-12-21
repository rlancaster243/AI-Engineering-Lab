#!/usr/bin/env python3
"""Lab 05 WP-5: the measurement command. Stdlib only.

  python3 -B <path>/run_lab05_wp5.py [--out DIR] [--frozen-root DIR]

Runs the manifest pin and frozen/check_frozen.py first. It refuses (exit 1, writes
nothing) unless both pass. Then it reruns the WP-3 suite, builds the measurement,
writes wp5-measurement-record.json to DIR, and prints one line per case and the
summary counts. Exit 0 when the record was written, 1 when the check refused or an
error stopped the run, 2 usage. Deterministic: no timestamp, absolute path, or random
value in the record. It sets no bar.
"""
import argparse
import os
import sys
import tempfile

import canfail_suite as suite
import evidence as ev
import measurement as ms
import records
import run_lab05_wp2 as wp2

RECORD_NAME = "wp5-measurement-record.json"


def _ci(w):
    return "n/a" if w is None else "[%.6f, %.6f]" % (w["low"], w["high"])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the Lab 05 WP-5 measurement")
    ap.add_argument("--out", default=None, help="output directory (default: a new temp directory)")
    ap.add_argument("--frozen-root", default=ev.DEFAULT_ROOT,
                    help="frozen evidence directory (default: frozen/lab-01 in this lab)")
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
        rec = ms.run(a.frozen_root, got, rc)
    except (ev.EvidenceError, suite.PlantError, RuntimeError, OSError, ValueError, KeyError) as e:
        print("ERROR %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1

    out = a.out or tempfile.mkdtemp(prefix="l05-wp5-out-")
    os.makedirs(out, exist_ok=True)
    sha = records.write_record(rec, os.path.join(out, RECORD_NAME))
    print("out: %s" % out)
    print("wrote %s sha256=%s" % (RECORD_NAME, sha))
    for r in rec["cases"]:
        print("%s | %s | detected: %s | caught: %s | novelty: %.6f | %s" % (
            r["case_id"], r["group"], str(r["detected"]).lower(),
            "n/a" if r["caught"] is None else str(r["caught"]).lower(), r["novelty"], r["outcome"]))
    for key in ("required", "probes"):
        g = rec[key]
        print("%s: caught %d/%d, 95%% Wilson %s; not caught: %s" % (
            key, g["caught"], g["n"], _ci(g["wilson_95"]), ", ".join(g["not_caught_case_ids"]) or "none"))
    c = rec["control"]
    print("control %s: false alarms %d; control detected (stayed green): %s" % (
        c["case_id"], c["false_alarms"], str(c["detected"]).lower()))
    print("wp3 rerun record bytes equal committed record: %s" % str(rec["wp3_rerun_check"]["bytes_equal"]).lower())
    print("human_agreement: %s (human_n %d); catch_rate_bar: null; no bar set" % (rec["human_agreement"], rec["human_n"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
