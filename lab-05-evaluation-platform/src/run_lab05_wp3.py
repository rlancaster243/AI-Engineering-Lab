#!/usr/bin/env python3
"""Lab 05 WP-3: the can-fail command. Stdlib only.

  python3 -B <path>/run_lab05_wp3.py [--out DIR] [--frozen-root DIR]

Runs frozen/check_frozen.py and the manifest pin first. It refuses (exit 1, writes
nothing) unless both pass. Then it runs the can-fail suite in scratch copies, writes
the can-fail record to DIR, and prints one line per case. Exit 0 when every required
case ran and the record was written, even if a case is a grader gap (printed as
GRADER GAP <case id>; other not-matched rows print NOT MATCHED <case id> (<outcome>));
1 when the check refused or an error stopped the suite, 2 usage.
Deterministic: no timestamp, absolute path, or random value in the record.
"""
import argparse
import os
import sys
import tempfile

import canfail_suite as suite
import evidence as ev
import records
import run_lab05_wp2 as wp2

RECORD_NAME = "wp3-canfail-record.json"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the Lab 05 WP-3 can-fail suite")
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

    if os.environ.get(suite.NESTED_ENV):
        # Guard: a copy run by CF-FROZEN refuses at check_frozen. If it got past that check, the
        # refusal failed; do not start a nested suite (CF-FROZEN then reads not detected).
        print("NESTED RUN: %s is set and check_frozen passed; not starting a nested suite" % suite.NESTED_ENV,
              file=sys.stderr)
        return 1
    try:
        rows = suite.run(a.frozen_root)
    except (ev.EvidenceError, suite.PlantError, RuntimeError, OSError, ValueError, KeyError) as e:
        print("ERROR %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1
    rec = suite.build_record(rows, got, rc)

    out = a.out or tempfile.mkdtemp(prefix="l05-wp3-out-")
    os.makedirs(out, exist_ok=True)
    path = os.path.join(out, RECORD_NAME)
    sha = records.write_record(rec, path)
    print("out: %s" % out)
    print("wrote %s sha256=%s" % (RECORD_NAME, sha))
    for r in rows:
        print("%s | expected: %s | observed: %s | detected: %s | %s | %s" % (
            r["case_id"], r["expected_signal"], r["observed_signal"], str(r["detected"]).lower(), r["label"], r["outcome"]))
    outcome = {r["case_id"]: r["outcome"] for r in rows}
    for cid in rec["not_matched_case_ids"]:
        if cid in rec["gap_case_ids"]:
            print("GRADER GAP %s" % cid)
        else:
            print("NOT MATCHED %s (%s)" % (cid, outcome[cid]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
