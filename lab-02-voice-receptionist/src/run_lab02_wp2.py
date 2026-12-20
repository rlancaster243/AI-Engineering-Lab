#!/usr/bin/env python3
"""Run the Lab 02 WP-2 turn loop and scorer on all cases of the WP-1 test set.

  PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp2.py [--out DIR]

Exit 0 when the run completes, whatever the per-case results. Exit 2 when the
run cannot start (unreadable or invalid input). No network, no audio.
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import harness  # noqa: E402
import scorer  # noqa: E402
import tools  # noqa: E402

DEFAULT_TEST_SET = os.path.join(HERE, "..", "tests", "caller-test-set.json")
DEFAULT_PATIENTS = os.path.join(HERE, "patients.json")


def _dump(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def _sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def run_all(test_set, registry, out_dir, unsafe=False):
    log_dir = os.path.join(out_dir, "turn-logs")
    os.makedirs(log_dir, exist_ok=True)
    results = []
    for case in test_set["cases"]:
        log = harness.run_case(case, test_set, registry, unsafe_mutate_before_identity=unsafe)
        _dump(os.path.join(log_dir, case["case_id"] + ".json"), log)
        results.append(scorer.score_case(case, log) | {"loop_outcome": log["outcome"]})
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", help="output directory (default: a new temp dir)")
    ap.add_argument("--test-set", default=DEFAULT_TEST_SET)
    ap.add_argument("--patients", default=DEFAULT_PATIENTS)
    ap.add_argument("--unsafe-mutate-before-identity", action="store_true",
                    help="CAN-FAIL PROOF ONLY. Turns the tool-layer guards off and makes the loop "
                         "mutate before identity. Requires --out. Never use for a real run.")
    args = ap.parse_args(argv)
    if args.unsafe_mutate_before_identity and not args.out:
        print("refusing: --unsafe-mutate-before-identity needs an explicit scratch --out DIR", file=sys.stderr)
        return 2
    try:
        with open(args.test_set, encoding="utf-8") as fh:
            test_set = json.load(fh)
        registry = tools.load_registry(args.patients)
        cases = test_set["cases"]
        test_set["call_date"], test_set["calendar_fixture"]
    except (OSError, ValueError, KeyError) as exc:
        print("cannot run: %s" % exc, file=sys.stderr)
        return 2

    out_dir = args.out or tempfile.mkdtemp(prefix="lab02-wp2-")
    results = run_all(test_set, registry, out_dir, unsafe=args.unsafe_mutate_before_identity)
    for r in results:
        extra = "" if r["verdict"] == "MATCH" else " failed=" + ",".join(r["failed_checks"])
        print("%s %-8s outcome=%s%s" % (r["case_id"], r["verdict"], r["loop_outcome"], extra))
    match = [r["case_id"] for r in results if r["verdict"] == "MATCH"]
    no_match = [r["case_id"] for r in results if r["verdict"] != "MATCH"]
    print("SUMMARY: %d/%d MATCH, %d NO_MATCH (recorded results, no bar set)" % (len(match), len(results), len(no_match)))
    print("MATCH: " + " ".join(match))
    print("NO_MATCH: " + " ".join(no_match))
    summary = {
        "unsafe_mutate_before_identity": args.unsafe_mutate_before_identity,
        "test_set_sha256": _sha256(args.test_set),
        "match_ids": match,
        "no_match_ids": no_match,
        "cases": results,
        "turn_log_sha256": {r["case_id"]: _sha256(os.path.join(out_dir, "turn-logs", r["case_id"] + ".json"))
                            for r in results},
    }
    _dump(os.path.join(out_dir, "scorer-results.json"), summary)
    print("OUT: " + out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
