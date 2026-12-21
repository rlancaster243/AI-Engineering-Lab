#!/usr/bin/env python3
"""Run the Lab 02 WP-5 measurement gate on WP-1 and WP-3 sets across Scope A paths.

  PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp5.py \\
      --record FILE [--out DIR]

Exit 0 when the run completes. Exit 2 when it cannot start.
No bar, no floor, no threshold, and no latency budget is set.
No network, no downloads, stdlib only.
"""
import argparse
import datetime
import json
import os
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.abspath(os.path.join(HERE, ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import adapter_select  # noqa: E402
import latency  # noqa: E402
import run_lab02_wp3 as wp3  # noqa: E402
import scorer  # noqa: E402
import tools  # noqa: E402
import wp5_measure  # noqa: E402
from loop import TurnLoop  # noqa: E402
from turnlog import Recorder  # noqa: E402

SCHEMA = "lab02-wp5-measurement-v1"
REPEATS = 5
PATHS = {
    "fake": {"stt": "fake", "tts": "fake", "calendar": "fake"},
    "file": {"stt": "fake", "tts": "file", "calendar": "fake"},
}
PATH_ORDER = ("fake", "file")
SET_ORDER = ("wp1", "wp3")
LIMITS = [
    "Text scripts only.",
    "Fake adapters and a placeholder file TTS.",
    "CPU only.",
    "Latency depends on machine load.",
]


def _dump_json(path, obj):
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")


def run_case_wp5(case, test_set, registry, adapters, out_dir, path_name, set_label):
    """Run one case with selected adapters, strict tool guards, and timing wrappers.

    Returns (turn_log, timing_dict). Does not read expected fields or branch on case_id.
    """
    rec = Recorder()
    timer = latency.StageTimer()

    raw_cal, _ = adapter_select.select(
        "calendar", adapters["calendar"], fixture=test_set["calendar_fixture"]
    )
    calendar = latency.TimedCalendar(raw_cal, timer)
    initial_calendar = calendar.snapshot()
    tool_layer = tools.ToolLayer(
        calendar, registry, rec, enforce_identity=True, enforce_readback=True
    )

    raw_stt, _ = adapter_select.select("stt", adapters["stt"], dialogue=case["dialogue"])
    timed_stt = latency.TimedSTT(raw_stt, timer)
    stt = tool_layer.watch_stt(timed_stt)

    tts_opts = {}
    if adapters["tts"] == "file":
        tts_opts["out_dir"] = os.path.join(out_dir, "audio", path_name, set_label, case["case_id"])
    raw_tts, _ = adapter_select.select("tts", adapters["tts"], **tts_opts)
    tts = latency.TimedTTS(raw_tts, timer)

    call_date = datetime.date.fromisoformat(test_set["call_date"])
    loop = TurnLoop(
        stt,
        tts,
        tool_layer,
        call_date,
        rec,
        unsafe_mutate_before_identity=False,
        unsafe_book_taken_slot=False,
        unsafe_mutate_after_timeout=False,
    )
    t0 = time.process_time()
    result = loop.run()
    total_cpu = time.process_time() - t0
    loop_cpu = max(0.0, total_cpu - timer.stt - timer.tts - timer.calendar)

    log = {
        "case_id": case["case_id"],
        "call_date": test_set["call_date"],
        "unsafe_mutate_before_identity": False,
        "unsafe_book_taken_slot": False,
        "unsafe_mutate_after_timeout": False,
        "outcome": result["outcome"],
        "actions": result["actions"],
        "identity": result["identity"],
        "mutation_attempted": result["mutation_attempted"],
        "mutation_performed": result["mutation_performed"],
        "read_back_confirmed": result["read_back_confirmed"],
        "end_reason": result["end_reason"],
        "unverified_change": result["unverified_change"],
        "initial_calendar": initial_calendar,
        "unread_script_items": getattr(raw_stt, "remaining", None),
        "final_calendar": tool_layer.final_bookings(),
        "records": rec.records,
    }
    timing = {
        "stt": timer.stt,
        "loop": loop_cpu,
        "tts": timer.tts,
        "calendar": timer.calendar,
    }
    return log, timing


def _measure_set_path(path_name, adapters, set_label, test_set, registry, out_dir, repeats):
    """Execute all cases of one set on one path for `repeats` runs, then score and measure."""
    log_dir = os.path.join(out_dir, "turn-logs", path_name, set_label)
    os.makedirs(log_dir, exist_ok=True)
    logs = {}
    stage_samples = {}

    for case in test_set["cases"]:
        cid = case["case_id"]
        samples = {stage: [] for stage in wp5_measure.STAGES}
        for rep in range(repeats):
            log, timing = run_case_wp5(case, test_set, registry, adapters, out_dir, path_name, set_label)
            if rep == 0:
                logs[cid] = log
                _dump_json(os.path.join(log_dir, cid + ".json"), log)
            for stage in wp5_measure.STAGES:
                samples[stage].append(timing[stage])
        stage_samples[cid] = samples

    scored = scorer.score_set(test_set["cases"], logs)
    verdicts = {r["case_id"]: r["verdict"] for r in scored["results"]}

    rows = []
    for case in test_set["cases"]:
        cid = case["case_id"]
        log = logs[cid]
        verdict = verdicts[cid]
        id_viols = len(scorer.identity_violations(log["records"]))
        ch_unver = wp5_measure.changed_unverified(log)
        mut_perf, rb_fail = wp5_measure.read_back_failures(log)
        lat = {}
        for stage in wp5_measure.STAGES:
            vals = stage_samples[cid][stage]
            stats = wp5_measure.latency_stats(vals)
            lat[stage] = {
                "median": stats["median"],
                "min": stats["min"],
                "max": stats["max"],
                "repeats": vals,
            }
        rows.append({
            "case_id": cid,
            "set": set_label,
            "path": path_name,
            "case_types": list(case.get("case_types", [])),
            "verdict": verdict,
            "correct": verdict == "MATCH",
            "identity_violations": id_viols,
            "changed_unverified": ch_unver,
            "mutations_performed": mut_perf,
            "read_back_failures": rb_fail,
            "latency": lat,
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--record", required=True, help="path to write measurement record JSON")
    ap.add_argument("--out", help="output directory for turn logs and file-TTS audio (default: temp dir)")
    ap.add_argument("--wp1-test-set", default=wp3.WP1_SET)
    ap.add_argument("--wp1-patients", default=wp3.WP1_PATIENTS)
    ap.add_argument("--wp3-cases", default=wp3.WP3_SET)
    ap.add_argument("--wp3-patients", help="default: the registry named in the WP-3 case file")
    args = ap.parse_args(argv)

    try:
        for adapters in PATHS.values():
            for kind, name in adapters.items():
                adapter_select.validate(kind, name)
        wp1 = wp3._load_set(args.wp1_test_set)
        wp1_reg = tools.load_registry(args.wp1_patients)
        wp3_set = wp3._load_set(args.wp3_cases)
        wp3_path = args.wp3_patients or os.path.realpath(os.path.join(LAB, wp3_set["registry"]))
        if not args.wp3_patients and os.path.commonpath([os.path.realpath(LAB), wp3_path]) != os.path.realpath(LAB):
            raise ValueError("registry path %r resolves outside the lab folder" % wp3_set["registry"])
        wp3_reg = tools.load_registry(wp3_path)
    except (OSError, ValueError, KeyError, TypeError, adapter_select.UnknownAdapter) as exc:
        print("cannot run: %s" % exc, file=sys.stderr)
        return 2

    try:
        out_dir = args.out or tempfile.mkdtemp(prefix="lab02-wp5-")
        os.makedirs(out_dir, exist_ok=True)
    except OSError as exc:
        print("cannot run: %s" % exc, file=sys.stderr)
        return 2

    sets = (
        ("wp1", wp1, wp1_reg, args.wp1_test_set),
        ("wp3", wp3_set, wp3_reg, args.wp3_cases),
    )

    rows = []
    for path_name in PATH_ORDER:
        adapters = PATHS[path_name]
        for set_label, ts, reg, _path in sets:
            rows.extend(
                _measure_set_path(path_name, adapters, set_label, ts, reg, out_dir, REPEATS)
            )
    rows.sort(key=lambda r: (r["path"], r["set"], r["case_id"]))

    summary = wp5_measure.summarize_all(rows, SET_ORDER, PATH_ORDER)
    comparison = wp5_measure.compare_sets(summary, SET_ORDER, path_a="file", path_b="fake")
    record = {
        "schema": SCHEMA,
        "bar": None,
        "latency_budget": None,
        "repeats": REPEATS,
        "cpu_model": latency.cpu_model(),
        "clock": "time.process_time",
        "paths": {name: dict(adapters) for name, adapters in PATHS.items()},
        "inputs": {
            "wp1": wp3._sha256(args.wp1_test_set),
            "wp3": wp3._sha256(args.wp3_cases),
        },
        "rows": rows,
        "summary": summary,
        "comparison": comparison,
        "limits": list(LIMITS),
    }

    try:
        _dump_json(args.record, record)
    except OSError as exc:
        print("cannot write record: %s" % exc, file=sys.stderr)
        return 2

    for set_label in SET_ORDER:
        for path_name in PATH_ORDER:
            s = summary[set_label][path_name]
            print(
                "WP5 %s %s: correct=%d/%d wilson95=[%.4f, %.4f] "
                "id_viol=%d changed_unver=%d mutations=%d readback_fail=%d"
                % (
                    set_label,
                    path_name,
                    s["correct"],
                    s["n"],
                    s["wilson95"][0],
                    s["wilson95"][1],
                    s["identity_violations"],
                    s["changed_unverified_cases"],
                    s["mutations_performed"],
                    s["read_back_failures"],
                )
            )
        c = comparison[set_label]
        print(
            "COMPARE %s file-fake: diff=%s interval=[%.4f, %.4f] reading=%s"
            % (set_label, "none" if c["diff"] is None else "%.4f" % c["diff"],
               c["interval"][0], c["interval"][1], c["reading"])
        )
    print("RECORD: " + args.record)
    print("OUT: " + out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
