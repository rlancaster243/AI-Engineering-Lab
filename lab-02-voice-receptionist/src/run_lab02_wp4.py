#!/usr/bin/env python3
"""Run the Lab 02 WP-4 (Scope A) adapter layer, loop, and scorer on WP-1 and WP-3 sets.

  PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/src/run_lab02_wp4.py \\
      [--stt fake] [--tts fake|file] [--calendar fake] \\
      [--out DIR] [--latency-out FILE] [--audio-manifest PATH]

Exit 0 when the run completes, whatever the per-case results. Exit 2 when it cannot start.
No network, no downloads, no subprocess audio tools. No bar or latency budget is set.
"""
import argparse
import datetime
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
import audio_files  # noqa: E402
import latency  # noqa: E402
import run_lab02_wp3 as wp3  # noqa: E402
import scorer  # noqa: E402
import tools  # noqa: E402
from loop import TurnLoop  # noqa: E402
from turnlog import Recorder  # noqa: E402

DEFAULT_AUDIO_MANIFEST = os.path.join(LAB, "audio", "fixtures", "manifest.json")


def run_case_wp4(case, test_set, registry, adapters, out_dir, set_label):
    """Mirror harness.run_case using selected adapters and external timing wrappers.

    Returns (turn_log, case_timing, written_audio_rel_paths).
    Never passes expected_outcome to the loop.
    """
    rec = Recorder()
    timer = latency.StageTimer()

    raw_cal, _ = adapter_select.select(
        "calendar", adapters["calendar"], fixture=test_set["calendar_fixture"]
    )
    calendar = latency.TimedCalendar(raw_cal, timer)
    initial_calendar = calendar.snapshot()
    tool_layer = tools.ToolLayer(calendar, registry, rec, enforce_identity=True, enforce_readback=True)

    raw_stt, _ = adapter_select.select("stt", adapters["stt"], dialogue=case["dialogue"])
    timed_stt = latency.TimedSTT(raw_stt, timer)
    stt = tool_layer.watch_stt(timed_stt)

    tts_opts = {}
    if adapters["tts"] == "file":
        tts_opts["out_dir"] = os.path.join(out_dir, "audio", set_label, case["case_id"])
    raw_tts, _ = adapter_select.select("tts", adapters["tts"], **tts_opts)
    tts = latency.TimedTTS(raw_tts, timer)

    call_date = datetime.date.fromisoformat(test_set["call_date"])
    t0 = time.process_time()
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
    result = loop.run()
    total_cpu = time.process_time() - t0
    loop_cpu = max(0.0, total_cpu - timer.stt - timer.tts)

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
        "calls": dict(timer.calls),
    }

    written_rels = []
    if adapters["tts"] == "file":
        for entry in raw_tts.written:
            full = os.path.join(tts_opts["out_dir"], entry["file"])
            rel = os.path.relpath(full, out_dir).replace(os.sep, "/")
            written_rels.append(rel)
    return log, timing, written_rels


def run_set_wp4(label, test_set, registry, out_dir, adapters):
    """Run every case of one set with WP-4 adapters."""
    log_dir = os.path.join(out_dir, "turn-logs", label)
    os.makedirs(log_dir, exist_ok=True)
    logs, hashes, timings, audio_rels = {}, {}, {}, []
    for case in test_set["cases"]:
        log, timing, rels = run_case_wp4(case, test_set, registry, adapters, out_dir, label)
        path = os.path.join(log_dir, case["case_id"] + ".json")
        wp3._dump(path, log)
        cid = case["case_id"]
        logs[cid] = log
        hashes[cid] = wp3._sha256(path)
        timings[cid] = timing
        audio_rels.extend(rels)
    scored = scorer.score_set(test_set["cases"], logs)
    scored["turn_log_sha256"] = hashes
    return scored, timings, audio_rels


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stt", default=adapter_select.DEFAULTS["stt"],
                    help="STT adapter name (default: fake)")
    ap.add_argument("--tts", default=adapter_select.DEFAULTS["tts"],
                    help="TTS adapter name: fake or file (default: fake)")
    ap.add_argument("--calendar", default=adapter_select.DEFAULTS["calendar"],
                    help="Calendar adapter name (default: fake)")
    ap.add_argument("--out", help="output directory (default: a new temp dir)")
    ap.add_argument("--latency-out", help="optional path to write separate CPU latency JSON")
    ap.add_argument("--audio-manifest", default=DEFAULT_AUDIO_MANIFEST,
                    help="path to audio fixture manifest JSON")
    ap.add_argument("--wp1-test-set", default=wp3.WP1_SET)
    ap.add_argument("--wp1-patients", default=wp3.WP1_PATIENTS)
    ap.add_argument("--wp3-cases", default=wp3.WP3_SET)
    ap.add_argument("--wp3-patients", help="default: the registry named in the WP-3 case file")
    args = ap.parse_args(argv)

    adapters = {"stt": args.stt, "tts": args.tts, "calendar": args.calendar}
    try:
        for kind, name in adapters.items():
            adapter_select.validate(kind, name)
    except adapter_select.UnknownAdapter as exc:
        print("cannot run: %s" % exc, file=sys.stderr)
        return 2

    try:
        wp1 = wp3._load_set(args.wp1_test_set)
        wp1_reg = tools.load_registry(args.wp1_patients)
        wp3_set = wp3._load_set(args.wp3_cases)
        wp3_path = args.wp3_patients or os.path.realpath(os.path.join(LAB, wp3_set["registry"]))
        if not args.wp3_patients and os.path.commonpath([os.path.realpath(LAB), wp3_path]) != os.path.realpath(LAB):
            raise ValueError("registry path %r resolves outside the lab folder" % wp3_set["registry"])
        wp3_reg = tools.load_registry(wp3_path)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("cannot run: %s" % exc, file=sys.stderr)
        return 2

    out_dir = args.out or tempfile.mkdtemp(prefix="lab02-wp4-")
    os.makedirs(out_dir, exist_ok=True)
    print("ADAPTERS: stt=%s tts=%s calendar=%s" % (adapters["stt"], adapters["tts"], adapters["calendar"]))

    unsafe = {k: False for k, _ in wp3.UNSAFE_FLAGS}
    sets = (
        ("WP-1", wp1, wp1_reg, args.wp1_test_set, "wp1"),
        ("WP-3", wp3_set, wp3_reg, args.wp3_cases, "wp3"),
    )
    scorer_summary = {"unsafe": unsafe, "sets": {}}
    wp4_sets = {}
    all_audio_rels = []
    stage_totals = {"stt": 0.0, "loop": 0.0, "tts": 0.0, "calendar": 0.0}
    case_timings = {}

    for label, ts, reg, path, sub in sets:
        scored, timings, audio_rels = run_set_wp4(sub, ts, reg, out_dir, adapters)
        wp3._print_set(label, scored)
        scorer_summary["sets"][label] = {"case_file_sha256": wp3._sha256(path), **scored}
        wp4_sets[label] = {
            "match_ids": list(scored["match_ids"]),
            "no_match_ids": list(scored["no_match_ids"]),
            "match_count": len(scored["match_ids"]),
            "case_count": len(scored["results"]),
        }
        all_audio_rels.extend(audio_rels)
        for cid, t in timings.items():
            case_timings[cid] = t
            for stage in stage_totals:
                stage_totals[stage] += t[stage]

    wp3._dump(os.path.join(out_dir, "scorer-results.json"), scorer_summary)

    audio_manifest = audio_files.build_manifest(out_dir, all_audio_rels)
    if adapters["tts"] == "file":
        wp3._dump(os.path.join(out_dir, "audio-manifest.json"), audio_manifest)

    manifest_check = audio_files.check_manifest(args.audio_manifest)
    if manifest_check["ok"]:
        print("AUDIO_MANIFEST: ok (checked=%d)" % manifest_check["checked"])
    else:
        print("AUDIO_MANIFEST: FAIL (%s)" % "; ".join(manifest_check["problems"]))

    wp4_results = {
        "adapters": dict(adapters),
        "sets": wp4_sets,
        "audio_files": audio_manifest["files"],
        "audio_manifest_check": manifest_check,
    }
    wp3._dump(os.path.join(out_dir, "wp4-results.json"), wp4_results)

    if args.latency_out:
        lat_parent = os.path.dirname(os.path.abspath(args.latency_out))
        if lat_parent:
            os.makedirs(lat_parent, exist_ok=True)
        latency_report = {
            "cpu_model": latency.cpu_model(),
            "clock": "time.process_time",
            "unit": "seconds",
            "adapters": dict(adapters),
            "stages": stage_totals,
            "cases": case_timings,
            "budget": None,
        }
        wp3._dump(args.latency_out, latency_report)

    print("OUT: " + out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
