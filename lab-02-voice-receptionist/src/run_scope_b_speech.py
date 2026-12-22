#!/usr/bin/env python3
"""Opt-in Scope B live speech runner for Lab 02 (WP-1 + WP-3).

Synthesizes caller audio (Kore), replays all 35 cases through GeminiSTT and the
unchanged TurnLoop/ToolLayer, synthesizes receptionist audio (Puck), and runs an
optional receptionist STT sample check. Stdlib Python 3 only. No bar is set.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LAB_DIR = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from adapters import FakeCalendar, FakeTTS  # noqa: E402
from audio_files import MANIFEST_SCHEMA  # noqa: E402
from gemini_speech_adapters import GeminiSTT  # noqa: E402
from gemini_speech_client import (  # noqa: E402
    DEFAULT_CAP_USD,
    DEFAULT_NEXT_CALL_ESTIMATE_USD,
    GeminiSpeechClient,
    SpeechClientError,
    key_is_set,
    scrub,
)
from loop import TurnLoop  # noqa: E402
from speech_models import (  # noqa: E402
    DEFAULT_STT_FALLBACKS,
    DEFAULT_STT_MODEL,
    DEFAULT_TTS_FALLBACKS,
    DEFAULT_TTS_MODEL,
    UnknownModelError,
    resolve_model_chain,
)
import tools  # noqa: E402
from turnlog import Recorder  # noqa: E402

DEFAULT_RUN_DIR = "/workspace/runs/lab02-scope-b-speech"
CALLER_VOICE = "Kore"
RECEP_VOICE = "Puck"
_BRACKET_TAG_RE = re.compile(r"\[[^\]]*\]")
_WS_RE = re.compile(r"\s+")


def spoken_text(text: str) -> str:
    """Remove bracketed stage/noise tags and collapse whitespace for TTS."""
    return _WS_RE.sub(" ", _BRACKET_TAG_RE.sub(" ", text or "")).strip()


def _scrub_obj(obj):
    if isinstance(obj, str):
        return scrub(obj)
    if isinstance(obj, dict):
        return {k: _scrub_obj(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_scrub_obj(v) for v in obj]
    if isinstance(obj, tuple):
        return [_scrub_obj(v) for v in obj]
    return obj


def _parse_csv(raw: str) -> list[str]:
    if not raw or not raw.strip():
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


def _find_worktree_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return parent
    return here.parents[2]


def _is_inside_dir(target: Path, root: Path) -> bool:
    root_real = os.path.realpath(str(root))
    target_real = os.path.realpath(str(target))
    try:
        return os.path.commonpath([root_real, target_real]) == root_real
    except ValueError:
        return False


def _is_valid_wav(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    return len(raw) >= 44 and raw[:4] == b"RIFF" and raw[8:12] == b"WAVE"


def _load_resumed_models(ledger_path: Path) -> dict[tuple[str, str, int], str]:
    """Map (direction, case_id, turn) -> model from ok=True rows in ledger_path."""
    models: dict[tuple[str, str, int], str] = {}
    if not ledger_path.is_file():
        return models
    try:
        text = ledger_path.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return models
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            row = json.loads(s)
        except (ValueError, TypeError):
            continue
        if not isinstance(row, dict) or row.get("ok") is not True:
            continue
        direction = row.get("direction")
        case_id = row.get("case_id")
        turn = row.get("turn")
        model = row.get("model")
        if (
            isinstance(direction, str)
            and isinstance(case_id, str)
            and isinstance(turn, int)
            and not isinstance(turn, bool)
            and isinstance(model, str)
            and model
        ):
            models[(direction, case_id, turn)] = model
    return models


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def _atomic_write_json(path: Path, obj) -> bytes:
    payload = (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    _atomic_write_bytes(path, payload)
    return payload


def _load_set_blind(case_path: Path, patients_path: Path) -> tuple[dict, dict]:
    """Load only dialogue inputs and calendar fixture; drop all reference labels."""
    raw = json.loads(case_path.read_text(encoding="utf-8"))
    cases = [
        {
            "case_id": c["case_id"],
            "case_types": list(c.get("case_types", [])),
            "dialogue": [dict(t) for t in c["dialogue"]],
        }
        for c in raw["cases"]
    ]
    blind_set = {
        "call_date": raw["call_date"],
        "calendar_fixture": raw["calendar_fixture"],
        "cases": cases,
    }
    return blind_set, tools.load_registry(str(patients_path))


def _manifest_entry(relpath: str, wav_bytes: bytes, model: str, direction: str,
                    set_name: str, case_id: str, turn_num: int) -> dict:
    return {
        "path": relpath,
        "bytes": len(wav_bytes),
        "sha256": _sha256_bytes(wav_bytes),
        "model": model,
        "direction": direction,
        "set": set_name,
        "case_id": case_id,
        "turn": turn_num,
    }


def _select_evenly(items: list, count: int) -> list:
    if count <= 0 or not items:
        return []
    if count >= len(items):
        return list(items)
    if count == 1:
        return [items[0]]
    step = (len(items) - 1) / (count - 1)
    return [items[round(i * step)] for i in range(count)]


def _synth_turn(client, tts_models, text: str, voice: str, direction: str,
                run_dir: Path, relpath: str, set_name: str, case_id: str,
                turn_num: int, resume: bool, tts_min_interval_s: float = 0.0,
                last_tts_time: list | None = None,
                resumed_models: dict[tuple[str, str, int], str] | None = None) -> dict:
    out_path = run_dir / relpath
    if resume and _is_valid_wav(out_path):
        wav_bytes = out_path.read_bytes()
        model = (resumed_models or {}).get((direction, case_id, turn_num)) or "resumed"
        return _manifest_entry(relpath, wav_bytes, model, direction, set_name, case_id, turn_num)
    if tts_min_interval_s > 0 and last_tts_time is not None and last_tts_time[0] is not None:
        delay = max(0.0, tts_min_interval_s - (time.monotonic() - last_tts_time[0]))
        if delay > 0:
            time.sleep(delay)
    res = client.synthesize_wav(
        spoken_text(text), tts_models, voice=voice,
        case_id=case_id, turn=turn_num, direction=direction,
    )
    if last_tts_time is not None:
        last_tts_time[0] = time.monotonic()
    wav_bytes = res["wav_bytes"]
    _atomic_write_bytes(out_path, wav_bytes)
    return _manifest_entry(relpath, wav_bytes, res.get("model", ""), direction, set_name, case_id, turn_num)


def _replay_case(case: dict, test_set: dict, registry: dict, set_name: str,
                 caller_wavs: dict[int, str], run_dir: Path, client, stt_models) -> tuple[dict, list[dict]]:
    rec = Recorder()
    calendar = FakeCalendar(test_set["calendar_fixture"])
    initial_calendar = calendar.snapshot()
    tool_layer = ToolLayer_for_case(calendar, registry, rec)
    stt_items = []
    caller_meta: dict[int, dict] = {}
    for item in case["dialogue"]:
        spk = item.get("speaker")
        if spk == "caller":
            tnum = int(item["turn"])
            rel = caller_wavs[tnum]
            stt_items.append({"kind": "caller", "turn": tnum, "wav_path": str(run_dir / rel)})
            caller_meta[tnum] = {"lang": item.get("lang", ""), "script_text": item.get("text", ""), "wav_relpath": rel}
        elif spk == "event":
            stt_items.append({"kind": "event", "event": item["event"]})
    raw_stt = GeminiSTT(stt_items, client, stt_models, case_id=case["case_id"])
    stt = tool_layer.watch_stt(raw_stt)
    tts = FakeTTS()
    call_date = datetime.date.fromisoformat(test_set["call_date"])
    loop = TurnLoop(stt, tts, tool_layer, call_date, rec)
    result = loop.run()
    if raw_stt.fatal_error is not None:
        raise raw_stt.fatal_error
    log = {
        "case_id": case["case_id"],
        "outcome": result["outcome"],
        "actions": result["actions"],
        "identity": result["identity"],
        "mutation_attempted": result["mutation_attempted"],
        "mutation_performed": result["mutation_performed"],
        "read_back_confirmed": result["read_back_confirmed"],
        "end_reason": result["end_reason"],
        "unverified_change": result["unverified_change"],
        "initial_calendar": initial_calendar,
        "final_calendar": tool_layer.final_bookings(),
        "records": rec.records,
        "spoken": tts.spoken,
    }
    rows = []
    for tr in raw_stt.transcripts:
        tnum = int(tr["turn"])
        meta = caller_meta.get(tnum, {"lang": "", "script_text": "", "wav_relpath": ""})
        rows.append({
            "set": set_name,
            "case_id": case["case_id"],
            "turn": tnum,
            "lang": meta["lang"],
            "script_text": meta["script_text"],
            "transcript": scrub(tr["text"]),
            "wav_relpath": meta["wav_relpath"],
            "stt_model": tr.get("model", ""),
            "response_shape": tr.get("response_shape", ""),
        })
    return log, rows


def ToolLayer_for_case(calendar, registry, rec):
    return tools.ToolLayer(calendar, registry, rec, enforce_identity=True, enforce_readback=True)


def _build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Opt-in Scope B live speech runner (Lab 02).")
    ap.add_argument("--stt-model", default=DEFAULT_STT_MODEL)
    ap.add_argument("--tts-model", default=DEFAULT_TTS_MODEL)
    ap.add_argument("--stt-fallback", default=",".join(DEFAULT_STT_FALLBACKS))
    ap.add_argument("--tts-fallback", default=",".join(DEFAULT_TTS_FALLBACKS))
    ap.add_argument("--cap-usd", type=float, default=DEFAULT_CAP_USD)
    ap.add_argument("--next-call-estimate-usd", type=float, default=DEFAULT_NEXT_CALL_ESTIMATE_USD)
    ap.add_argument("--tts-min-interval-s", type=float, default=0.0)
    ap.add_argument("--run-dir", default=DEFAULT_RUN_DIR)
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--sample-recep-check", type=int, default=12)
    ap.add_argument("--resume", action="store_true")
    return ap


def main(argv=None, client_factory=None) -> int:
    args = _build_parser().parse_args(argv)
    if not math.isfinite(args.tts_min_interval_s) or args.tts_min_interval_s < 0:
        print(scrub("error: --tts-min-interval-s must be a non-negative finite number"), file=sys.stderr)
        return 2
    try:
        stt_fallbacks = _parse_csv(args.stt_fallback)
        tts_fallbacks = _parse_csv(args.tts_fallback)
        stt_chain = resolve_model_chain(args.stt_model, stt_fallbacks, kind="stt")
        tts_chain = resolve_model_chain(args.tts_model, tts_fallbacks, kind="tts")
    except UnknownModelError as exc:
        print(scrub(f"error: {exc}"), file=sys.stderr)
        return 2

    run_dir = Path(args.run_dir)
    ledger_path = Path(args.ledger) if args.ledger else (run_dir / "spend-ledger.jsonl")
    wt_root = _find_worktree_root()
    if _is_inside_dir(run_dir, wt_root):
        print(scrub(f"error: --run-dir must be outside the git worktree ({wt_root})"), file=sys.stderr)
        return 2
    if _is_inside_dir(ledger_path, wt_root):
        print(scrub(f"error: --ledger must be outside the git worktree ({wt_root})"), file=sys.stderr)
        return 2
    if not key_is_set():
        print(scrub("error: GEMINI_API_KEY is not set"), file=sys.stderr)
        return 2

    wp1_set, wp1_reg = _load_set_blind(LAB_DIR / "tests" / "caller-test-set.json", HERE / "patients.json")
    wp3_set, wp3_reg = _load_set_blind(LAB_DIR / "tests" / "wp3-failure-cases.json", HERE / "patients-wp3.json")
    datasets = (("wp1", wp1_set, wp1_reg), ("wp3", wp3_set, wp3_reg))

    run_dir.mkdir(parents=True, exist_ok=True)
    factory = client_factory or GeminiSpeechClient
    client = factory(
        ledger_path=ledger_path,
        cap_usd=args.cap_usd,
        next_call_estimate_usd=args.next_call_estimate_usd,
    )

    last_tts_time = [None]
    resumed_models = _load_resumed_models(ledger_path) if args.resume else {}
    manifest_files: list[dict] = []
    caller_wav_map: dict[tuple[str, str], dict[int, str]] = {}
    recep_items: list[dict] = []
    turns_out: list[dict] = []
    replay_logs: dict[str, dict[str, dict]] = {"wp1": {}, "wp3": {}}
    recep_checks: list[dict] = []

    try:
        # Phase 1: caller TTS
        for set_name, ts, _ in datasets:
            for case in ts["cases"]:
                cid = case["case_id"]
                cmap: dict[int, str] = {}
                for item in case["dialogue"]:
                    if item.get("speaker") == "caller":
                        tnum = int(item["turn"])
                        rel = f"caller-audio/{set_name}/{cid}/{tnum:02d}.wav"
                        entry = _synth_turn(
                            client, tts_chain, item.get("text", ""), CALLER_VOICE,
                            "caller_tts", run_dir, rel, set_name, cid, tnum, args.resume,
                            tts_min_interval_s=args.tts_min_interval_s,
                            last_tts_time=last_tts_time,
                            resumed_models=resumed_models,
                        )
                        manifest_files.append(entry)
                        cmap[tnum] = rel
                caller_wav_map[(set_name, cid)] = cmap

        # Phase 2: STT + unchanged TurnLoop replay
        for set_name, ts, reg in datasets:
            for case in ts["cases"]:
                cid = case["case_id"]
                log, rows = _replay_case(
                    case, ts, reg, set_name, caller_wav_map[(set_name, cid)],
                    run_dir, client, stt_chain,
                )
                replay_logs[set_name][cid] = log
                turns_out.extend(rows)

        # Phase 3: receptionist TTS
        for set_name, ts, _ in datasets:
            for case in ts["cases"]:
                cid = case["case_id"]
                for item in case["dialogue"]:
                    if item.get("speaker") == "receptionist":
                        tnum = int(item["turn"])
                        rel = f"receptionist-audio/{set_name}/{cid}/{tnum:02d}.wav"
                        entry = _synth_turn(
                            client, tts_chain, item.get("text", ""), RECEP_VOICE,
                            "receptionist_tts", run_dir, rel, set_name, cid, tnum, args.resume,
                            tts_min_interval_s=args.tts_min_interval_s,
                            last_tts_time=last_tts_time,
                            resumed_models=resumed_models,
                        )
                        manifest_files.append(entry)
                        recep_items.append({
                            "set": set_name, "case_id": cid, "turn": tnum,
                            "wav_relpath": rel, "script_text": item.get("text", ""),
                        })

        # Phase 4: receptionist sample STT check
        for rec_item in _select_evenly(recep_items, max(0, int(args.sample_recep_check))):
            wav_bytes = (run_dir / rec_item["wav_relpath"]).read_bytes()
            res = client.transcribe_wav(
                wav_bytes, stt_chain,
                case_id=rec_item["case_id"], turn=rec_item["turn"], direction="probe",
            )
            recep_checks.append({
                "set": rec_item["set"],
                "case_id": rec_item["case_id"],
                "turn": rec_item["turn"],
                "wav_relpath": rec_item["wav_relpath"],
                "script_text": rec_item["script_text"],
                "transcript": scrub(res["text"]),
                "stt_model": res.get("model", ""),
            })
    except SpeechClientError as exc:
        print(scrub(f"speech run stopped: {exc}"), file=sys.stderr)
        return 1

    manifest_obj = {"schema": MANIFEST_SCHEMA, "files": manifest_files}
    manifest_bytes = _atomic_write_json(run_dir / "audio-manifest.json", manifest_obj)
    scrubbed_turns = _scrub_obj(turns_out)
    scrubbed_logs = _scrub_obj(replay_logs)
    scrubbed_checks = _scrub_obj(recep_checks)
    transcripts_bytes = json.dumps(scrubbed_turns, sort_keys=True, ensure_ascii=False).encode("utf-8")
    run_output = {
        "models": {"stt": stt_chain[0], "tts": tts_chain[0]},
        "fallbacks": {"stt": list(stt_chain[1:]), "tts": list(tts_chain[1:])},
        "run_dir": scrub(str(run_dir)),
        "ledger_path": scrub(str(ledger_path)),
        "turns": scrubbed_turns,
        "replay_logs": scrubbed_logs,
        "recep_sample_checks": scrubbed_checks,
        "audio_manifest_sha256": _sha256_bytes(manifest_bytes),
        "transcripts_sha256": _sha256_bytes(transcripts_bytes),
    }
    _atomic_write_json(run_dir / "run-output.json", run_output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
