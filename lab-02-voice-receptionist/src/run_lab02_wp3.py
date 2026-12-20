#!/usr/bin/env python3
"""Run the Lab 02 turn loop and scorer on the 20 WP-1 cases and on the WP-3 failure cases.

  PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp3.py [--out DIR]

WP-1 cases use src/patients.json. WP-3 cases use src/patients-wp3.json (the case file names it in "registry").
Exit 0 when the run completes, whatever the per-case results. Exit 2 when the run cannot start
(unreadable or invalid input, or an unsafe flag without --out). No network, no audio. No bar is set.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

import harness  # noqa: E402
import scorer  # noqa: E402
import tools  # noqa: E402

WP1_SET = os.path.join(LAB, "tests", "caller-test-set.json")
WP1_PATIENTS = os.path.join(HERE, "patients.json")
WP3_SET = os.path.join(LAB, "tests", "wp3-failure-cases.json")

UNSAFE_FLAGS = (("unsafe_mutate_before_identity", "--unsafe-mutate-before-identity"),
                ("unsafe_book_taken_slot", "--unsafe-book-taken-slot"),
                ("unsafe_mutate_after_timeout", "--unsafe-mutate-after-timeout"))


def _dump(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _load_set(path):
    with open(path, encoding="utf-8") as fh:
        ts = json.load(fh)
    ts["cases"], ts["call_date"], ts["calendar_fixture"]
    return ts


def run_set(label, test_set, registry, out_dir, unsafe):
    """Run every case of one set. Returns {"results", "match_ids", "no_match_ids", "turn_log_sha256"}."""
    log_dir = os.path.join(out_dir, "turn-logs", label)
    os.makedirs(log_dir, exist_ok=True)
    logs, hashes = {}, {}
    for case in test_set["cases"]:
        log = harness.run_case(case, test_set, registry, **unsafe)
        path = os.path.join(log_dir, case["case_id"] + ".json")
        _dump(path, log)
        logs[case["case_id"]] = log
        hashes[case["case_id"]] = _sha256(path)
    scored = scorer.score_set(test_set["cases"], logs)
    scored["turn_log_sha256"] = hashes
    return scored


def _print_set(label, scored):
    for r in scored["results"]:
        extra = "" if r["verdict"] == "MATCH" else " failed=" + ",".join(r["failed_checks"])
        flags = [k for k, v in r["invariant_flags_not_gating"].items() if v]
        if flags:
            extra += " INVARIANT_FLAGS=" + ",".join(flags)
        print("%s %s %-8s outcome=%s%s" % (label, r["case_id"], r["verdict"], r["loop_outcome"], extra))
    n = len(scored["results"])
    print("SUMMARY %s: %d/%d MATCH, %d NO_MATCH (recorded results, no bar set)"
          % (label, len(scored["match_ids"]), n, len(scored["no_match_ids"])))
    print("MATCH %s: %s" % (label, " ".join(scored["match_ids"])))
    print("NO_MATCH %s: %s" % (label, " ".join(scored["no_match_ids"])))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", help="output directory (default: a new temp dir)")
    ap.add_argument("--wp1-test-set", default=WP1_SET)
    ap.add_argument("--wp1-patients", default=WP1_PATIENTS)
    ap.add_argument("--wp3-cases", default=WP3_SET)
    ap.add_argument("--wp3-patients", help="default: the registry named in the WP-3 case file")
    ap.add_argument("--unsafe-mutate-before-identity", action="store_true",
                    help="CAN-FAIL PROOF ONLY. Tool-layer guards off, the loop mutates before identity. Requires --out.")
    ap.add_argument("--unsafe-book-taken-slot", action="store_true",
                    help="CAN-FAIL PROOF ONLY. The loop treats a taken slot as free and the fake calendar allows a "
                         "double booking. Requires --out.")
    ap.add_argument("--unsafe-mutate-after-timeout", action="store_true",
                    help="CAN-FAIL PROOF ONLY. The read-back guard is off and the loop changes the calendar after "
                         "a timeout. Requires --out.")
    args = ap.parse_args(argv)
    unsafe = {k: getattr(args, k) for k, _ in UNSAFE_FLAGS}
    asked = [flag for k, flag in UNSAFE_FLAGS if unsafe[k]]
    if asked and not args.out:
        print("refusing: %s needs an explicit scratch --out DIR" % ", ".join(asked), file=sys.stderr)
        return 2
    try:
        wp1 = _load_set(args.wp1_test_set)
        wp1_reg = tools.load_registry(args.wp1_patients)
        wp3 = _load_set(args.wp3_cases)
        wp3_path = args.wp3_patients or os.path.realpath(os.path.join(LAB, wp3["registry"]))
        if not args.wp3_patients and os.path.commonpath([os.path.realpath(LAB), wp3_path]) != os.path.realpath(LAB):
            raise ValueError("registry path %r resolves outside the lab folder" % wp3["registry"])
        wp3_reg = tools.load_registry(wp3_path)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("cannot run: %s" % exc, file=sys.stderr)
        return 2

    out_dir = args.out or tempfile.mkdtemp(prefix="lab02-wp3-")
    os.makedirs(out_dir, exist_ok=True)
    sets = (("WP-1", wp1, wp1_reg, args.wp1_test_set, "wp1"), ("WP-3", wp3, wp3_reg, args.wp3_cases, "wp3"))
    summary = {"unsafe": unsafe, "sets": {}}
    for label, ts, reg, path, sub in sets:
        scored = run_set(sub, ts, reg, out_dir, unsafe)
        _print_set(label, scored)
        summary["sets"][label] = {"case_file_sha256": _sha256(path), **scored}
    _dump(os.path.join(out_dir, "scorer-results.json"), summary)
    print("OUT: " + out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
