#!/usr/bin/env python3
"""Lab 05 WP-6: the hardening command. Stdlib only.

  python3 -B <path>/run_lab05_wp6.py [--out DIR] [--frozen-root DIR] [--ingest-dir DIR]

Runs the manifest pin, frozen/check_frozen.py, and the ingest check
(frozen/check_frozen_ingest.py logic) first. It refuses (exit 1, writes nothing) unless all
pass. Then it reruns the WP-3 can-fail suite, runs the partial abstain_correct scorer
(Q01..Q20), writes wp6-hardening-record.json to DIR, and prints the results. Exit 0 when the
record was written, 1 when a check refused or an error stopped the run, 2 usage.
Reads frozen/ only: no live lab folder is opened. Deterministic: no timestamp, absolute path,
or random value in the record. It sets no bar, writes no judged row, no blended score.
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
import scorer_abstain_correct as abstain

FROZEN_DIR = os.path.join(suite.LAB_DIR, "frozen")
if FROZEN_DIR not in sys.path:
    sys.path.insert(0, FROZEN_DIR)
import check_frozen_ingest as ingest  # noqa: E402

RECORD_NAME = "wp6-hardening-record.json"
SCHEMA_WP6 = "l05-wp6/1"
PROBES = ms.PROBE_IDS
BASE_VALUES = {
    "label": "OBSERVED (operator, on the base c9e108bc20bfd83a5a5761248265b3b7c836916f)",
    "probe_catch": {"caught": 0, "n": 3},
    "required_catch": {"caught": 8, "n": 8},
    "control_false_alarms": 0,
    "abstain_correct_partial": "not built",
    "unit_tests": 192,
}
NOTES = [
    "No bar, floor, threshold, or agreement-rate floor is set or registered. Those stay OPEN decisions for Russell.",
    "human_agreement is OPEN with human_n 0. No human label was written. No agent label counts as a human label.",
    "No judged row and no blended score. Counts are per case, per group, and per question.",
    "L05-1 changed src/validate.py and src/scorer_citation_valid.py. The committed WP-3, WP-4, and WP-5 records are not rewritten. After L05-1 the WP-3 rerun differs from the committed WP-3 record in its CF-FU3, CF-FU4, and CF-FU6 rows (grader_gap then, detected now), so the WP-5 command output differs from the committed WP-5 record. That is expected.",
    "CF-FU4 limit: the check is structural (form, section, title, ordinal range). The frozen set holds no full chunk list, so a well-formed id with a wrong ordinal inside the range is not caught.",
    "CF-FU3 limit: the status-name rule covers detail.fail_statuses only. CF-FU6 limit: the registry holds one test set id.",
    "abstain_correct is partial: Q01..Q20 of one recorded system run. The full-suite abstain_correct stays OPEN.",
    "The WP-6 code reads frozen/ only. The ingest copy step read Labs 02, 03, and 04 only with git show at the base commit.",
]


def _group(row):
    if row["case_id"] == ms.CONTROL_ID:
        return "control"
    return "probe" if row["case_id"] in PROBES else "required"


def _catch(rows, group):
    sel = [r for r in rows if _group(r) == group]
    return {"caught": sum(1 for r in sel if r["detected"]), "n": len(sel),
            "not_caught_case_ids": [r["case_id"] for r in sel if not r["detected"]]}


def ingest_summary(frozen_dir):
    """Run the ingest check on frozen_dir. Returns (problems, summary dict)."""
    problems, labs, files = [], {}, []
    for lab in sorted(ingest.LABS):
        out, n, mbytes = ingest.check_lab(frozen_dir, lab)
        problems.extend("%s: %s" % (lab, p) for p in out)
        if mbytes is not None:
            labs[lab] = {"manifest_sha256": ev.sha256_bytes(mbytes), "listed_files": n}
            for line in mbytes.decode("utf-8").split("\n"):
                if line:
                    head, _, src = line.partition("\t")
                    sha, _, rel = head.partition("  ")
                    files.append({"lab": lab, "frozen_path": "frozen/%s/%s" % (lab, rel), "sha256": sha,
                                  "source_path": src})
    return problems, {"check_exit": 1 if problems else 0, "problems": len(problems), "labs": labs, "files": files}


def build_wp6_record(rows, manifest_sha256, check_frozen_exit, ingest_info, ab, wp3_check, wp5_check):
    ctrl = [r for r in rows if r["case_id"] == ms.CONTROL_ID][0]
    return {
        "schema": SCHEMA_WP6,
        "frozen_check": {"check_frozen_exit": check_frozen_exit, "manifest_sha256": manifest_sha256},
        "ingest_check": ingest_info,
        "before_on_base": BASE_VALUES,
        "canfail_on_head": {
            "cases": [{"case_id": r["case_id"], "group": _group(r), "expected_signal": r["expected_signal"],
                       "observed_signal": r["observed_signal"], "detected": r["detected"], "outcome": r["outcome"],
                       "label": "OBSERVED"} for r in rows],
            "required": _catch(rows, "required"),
            "probes": _catch(rows, "probe"),
            "control": {"case_id": ms.CONTROL_ID, "detected": bool(ctrl["detected"]), "outcome": ctrl["outcome"],
                        "false_alarms": ms.false_alarms(ctrl)},
        },
        "wp3_rerun_vs_committed_wp3_record": wp3_check,
        "wp5_command_vs_committed_wp5_record": wp5_check,
        "abstain_correct_partial": {
            "scope": ab["scope"], "flag_source": ab["flag_source"], "answer_source": ab["answer_source"],
            "counts": ab["counts"], "results": ab["results"], "full_suite_abstain_correct": ab["full_suite"],
        },
        "human_agreement": "OPEN",
        "human_n": 0,
        "judged_rows": [],
        "bar": None,
        "notes": NOTES,
    }


def run(frozen_root, manifest_sha256, check_frozen_exit, ingest_info, lab_dir=suite.LAB_DIR):
    rows = suite.run(frozen_root, lab_dir)
    wp3_check = ms.wp3_rerun_check(rows, manifest_sha256, lab_dir)
    m5 = ms.build_measurement(rows, manifest_sha256, check_frozen_exit, wp3_check)
    try:
        with open(os.path.join(lab_dir, *"docs/engineering/returns/evidence/wp5-measurement-record.json".split("/")), "rb") as f:
            committed5 = ev.sha256_bytes(f.read())
    except OSError:
        committed5 = None
    rerun5 = ev.sha256_bytes(records.canonical_bytes(m5))
    wp5_check = {"committed_sha256": committed5, "command_output_sha256": rerun5, "bytes_equal": committed5 == rerun5}
    ab = abstain.run(ev.Evidence(frozen_root))
    return build_wp6_record(rows, manifest_sha256, check_frozen_exit, ingest_info, ab, wp3_check, wp5_check)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the Lab 05 WP-6 hardening command")
    ap.add_argument("--out", default=None, help="output directory (default: a new temp directory)")
    ap.add_argument("--frozen-root", default=ev.DEFAULT_ROOT, help="frozen Lab 01 directory (default: frozen/lab-01)")
    ap.add_argument("--ingest-dir", default=FROZEN_DIR, help="directory holding lab-02, lab-03, lab-04 (default: frozen/)")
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
    problems, info = ingest_summary(a.ingest_dir)
    if problems:
        for p in problems:
            print(p, file=sys.stderr)
        print("REFUSING TO RUN: the ingest check found %d problem(s). Restore the ingest copies (frozen/restore_ingest.py), "
              "see src/README.md." % len(problems), file=sys.stderr)
        return 1
    print("check_frozen_ingest: OK: %d listed files in %d labs, 0 problem(s) (exit 0)" % (len(info["files"]), len(info["labs"])))

    try:
        rec = run(a.frozen_root, got, rc, info)
    except (ev.EvidenceError, suite.PlantError, RuntimeError, OSError, ValueError, KeyError) as e:
        print("ERROR %s: %s" % (type(e).__name__, e), file=sys.stderr)
        return 1

    out = a.out or tempfile.mkdtemp(prefix="l05-wp6-out-")
    os.makedirs(out, exist_ok=True)
    sha = records.write_record(rec, os.path.join(out, RECORD_NAME))
    print("out: %s" % out)
    print("wrote %s sha256=%s" % (RECORD_NAME, sha))
    for r in rec["canfail_on_head"]["cases"]:
        print("%s | %s | detected: %s | %s" % (r["case_id"], r["group"], str(r["detected"]).lower(), r["outcome"]))
    c = rec["canfail_on_head"]
    for key in ("required", "probes"):
        print("%s: caught %d/%d; not caught: %s" % (key, c[key]["caught"], c[key]["n"],
                                                    ", ".join(c[key]["not_caught_case_ids"]) or "none"))
    print("control %s: false alarms %d; control detected (stayed green): %s" % (
        c["control"]["case_id"], c["control"]["false_alarms"], str(c["control"]["detected"]).lower()))
    ab = rec["abstain_correct_partial"]
    print("abstain_correct (%s): pass %d, fail %d, n %d" % (ab["scope"], ab["counts"]["pass"], ab["counts"]["fail"], ab["counts"]["n"]))
    print("  flag source: %s" % ab["flag_source"])
    print("  answer source: %s" % ab["answer_source"])
    for r in ab["results"]:
        print("  %s | answerable: %s | answer_kind: %s | %s" % (r["question_id"], str(r["detail"]["answerable"]).lower(),
                                                              r["detail"]["answer_kind"], r["value"]))
    print("abstain_correct full suite: %s" % ab["full_suite_abstain_correct"])
    print("wp3 rerun equals committed wp3 record: %s; wp5 command output equals committed wp5 record: %s" % (
        str(rec["wp3_rerun_vs_committed_wp3_record"]["bytes_equal"]).lower(),
        str(rec["wp5_command_vs_committed_wp5_record"]["bytes_equal"]).lower()))
    print("human_agreement: %s (human_n %d); no bar set" % (rec["human_agreement"], rec["human_n"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
