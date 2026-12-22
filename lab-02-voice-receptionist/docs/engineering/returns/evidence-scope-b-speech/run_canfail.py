#!/usr/bin/env python3
"""Can-fail proofs (a) through (e) in scratch copies."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

WT = Path("/workspace/swarm/wt/gemini/lab02-scope-b-speech")
BASE = "da5b28c116b22ef1180185dae58a376639a2537a"
HEAD = subprocess.check_output(["git", "-C", str(WT), "rev-parse", "HEAD"], text=True).strip()

def export_rev(rev: str, dest: Path):
    dest.mkdir(parents=True, exist_ok=True)
    tar = subprocess.check_output(["git", "-C", str(WT), "archive", rev])
    subprocess.run(["tar", "-x", "-C", str(dest)], input=tar, check=True)

with tempfile.TemporaryDirectory(prefix="l02-canfail-") as td:
    td_p = Path(td)
    exp_head = td_p / "head"
    exp_base = td_p / "base"
    export_rev(HEAD, exp_head)
    export_rev(BASE, exp_base)

    src_dir = exp_head / "lab-02-voice-receptionist" / "src"
    tests_dir = exp_head / "lab-02-voice-receptionist" / "tests"
    sys.path.insert(0, str(src_dir))
    sys.path.insert(0, str(tests_dir))

    import gemini_speech_client as gsc
    import compare_scope_b_speech as cmp_mod

    # (a) Plant a wrong transcript for one turn -> compare script reports mismatch
    run_a = td_p / "run-a"
    run_a.mkdir()
    lab_dir = exp_head / "lab-02-voice-receptionist"
    wp1 = json.loads((lab_dir / "tests" / "caller-test-set.json").read_text("utf-8"))
    wp3 = json.loads((lab_dir / "tests" / "wp3-failure-cases.json").read_text("utf-8"))
    turns = []
    for sname, data in [("wp1", wp1), ("wp3", wp3)]:
        for c in data["cases"]:
            for t in c["dialogue"]:
                if t["speaker"] == "caller":
                    tr = t["text"]
                    if c["case_id"] == "L02-C01" and len(turns) == 0:
                        tr = "WRONG PLANTED TRANSCRIPT"
                    turns.append({"set": sname, "case_id": c["case_id"], "turn": t["turn"], "lang": t.get("lang", "en"),
                                  "script_text": t["text"], "transcript": tr, "wav_relpath": f"caller-audio/{sname}/{c['case_id']}/{t['turn']:02d}.wav",
                                  "stt_model": "gemini-3.5-flash", "response_shape": "text"})
    # Replay logs: use Scope A baseline except plant wrong outcome on L02-C01
    (run_a / "audio-manifest.json").write_text(json.dumps({"schema": "lab02-wp4-audio-manifest-v1", "files": []}), "utf-8")
    (run_a / "spend-ledger.jsonl").write_text("", "utf-8")
    replay_logs = {"wp1": {}, "wp3": {}}
    # Run Scope A for all cases, then corrupt L02-C01 outcome
    for sname, (setf, regf) in [("wp1", ("tests/caller-test-set.json", "src/patients.json")), ("wp3", ("tests/wp3-failure-cases.json", "src/patients-wp3.json"))]:
        ts = json.loads((lab_dir / setf).read_text("utf-8"))
        import harness, tools
        reg = tools.load_registry(str(lab_dir / regf))
        for c in ts["cases"]:
            res = harness.run_case(c, ts, reg)
            if c["case_id"] == "L02-C01":
                res["outcome"] = "refused_identity"
            replay_logs[sname][c["case_id"]] = res
    (run_a / "run-output.json").write_text(json.dumps({
        "stt_models": ["gemini-3.5-flash"], "tts_models": ["gemini-3.1-flash-tts-preview"],
        "turns": turns, "replay_logs": replay_logs, "recep_sample_checks": [],
        "audio_manifest_sha256": "0"*64, "transcripts_sha256": "0"*64,
    }), "utf-8")
    m = cmp_mod.compare_run(run_a, lab_dir, ledger_path=run_a / "spend-ledger.jsonl")
    c01 = next(r for r in m["case_rows"] if r["case_id"] == "L02-C01")
    assert m["transcripts"]["exact_match"] == 123, f"Expected 123/124 exact, got {m['transcripts']['exact_match']}"
    assert c01["scope_b_verdict"] == "NO_MATCH", f"Expected NO_MATCH on L02-C01, got {c01}"
    print(f"CANFAIL (a) RED CONFIRMED: exact_match={m['transcripts']['exact_match']}/124, L02-C01 verdict={c01['scope_b_verdict']}")

    # (b) Cap below one call -> stops with 0 transport calls
    calls_b = [0]
    os.environ["GEMINI_API_KEY"] = "synthetic-canfail-key-0123456789"
    try:
        client_b = gsc.GeminiSpeechClient(
            ledger_path=td_p / "b.jsonl", cap_usd=0.005, next_call_estimate_usd=0.02,
            transport=lambda u, h, b, t: (calls_b.__setitem__(0, calls_b[0] + 1) or (200, b"{}")),
            sleep_fn=lambda s: None,
        )
        try:
            client_b.transcribe_wav(b"RIFF", models=("gemini-3.5-flash",), case_id="CF-B", turn=1)
            raise AssertionError("Expected SpendCapReachedError")
        except gsc.SpendCapReachedError as exc:
            assert calls_b[0] == 0
            print(f"CANFAIL (b) RED CONFIRMED: SpendCapReachedError ({exc}), calls={calls_b[0]}")

        # (c) Remove fallback -> mocked 429 stops run instead of moving to next model
        calls_c = [0]
        def t429(u, h, b, t):
            calls_c[0] += 1
            return 429, b'{"error": {"message": "daily quota exceeded"}}'
        client_c = gsc.GeminiSpeechClient(
            ledger_path=td_p / "c.jsonl", cap_usd=25.0, transport=t429, sleep_fn=lambda s: None,
        )
        try:
            client_c.transcribe_wav(b"RIFF", models=("gemini-3.5-flash",), case_id="CF-C", turn=1)
            raise AssertionError("Expected AllModelsExhaustedError")
        except gsc.AllModelsExhaustedError as exc:
            assert calls_c[0] == 1 and "gemini-3.5-flash" in client_c.exhausted_models
            print(f"CANFAIL (c) RED CONFIRMED: AllModelsExhaustedError ({exc}), calls={calls_c[0]}")

        # (d) Duplicate estimated_usd key -> refused with 0 transport calls
        calls_d = [0]
        led_d = td_p / "d.jsonl"
        led_d.write_text('{"event":"call","estimated_usd":0.01,"estimated_usd":0.02}\n', "utf-8")
        client_d = gsc.GeminiSpeechClient(
            ledger_path=led_d, cap_usd=25.0,
            transport=lambda u, h, b, t: (calls_d.__setitem__(0, calls_d[0] + 1) or (200, b"{}")),
            sleep_fn=lambda s: None,
        )
        try:
            client_d.transcribe_wav(b"RIFF", models=("gemini-3.5-flash",), case_id="CF-D", turn=1)
            raise AssertionError("Expected LedgerCorruptedError")
        except gsc.LedgerCorruptedError as exc:
            assert calls_d[0] == 0
            print(f"CANFAIL (d) RED CONFIRMED: LedgerCorruptedError ({exc}), calls={calls_d[0]}")
    finally:
        os.environ.pop("GEMINI_API_KEY", None)

    # (e) Copy new tests to base -> RED; on head -> GREEN
    shutil.copy2(
        exp_head / "lab-02-voice-receptionist/src/tests/test_scope_b_speech.py",
        exp_base / "lab-02-voice-receptionist/src/tests/test_scope_b_speech.py",
    )
    env = dict(os.environ)
    env.pop("GEMINI_API_KEY", None)
    r_base = subprocess.run(["unshare", "-rn", "python3", "-B", "-m", "unittest", "discover", "-s", "lab-02-voice-receptionist/src/tests", "-p", "test_scope_b_speech.py"], cwd=exp_base, env=env, capture_output=True, text=True)
    r_head = subprocess.run(["unshare", "-rn", "python3", "-B", "-m", "unittest", "discover", "-s", "lab-02-voice-receptionist/src/tests", "-p", "test_scope_b_speech.py"], cwd=exp_head, env=env, capture_output=True, text=True)
    assert r_base.returncode != 0, "Expected RED on base"
    assert r_head.returncode == 0, f"Expected GREEN on head: {r_head.stderr}"
    print(f"CANFAIL (e) CONFIRMED: base rc={r_base.returncode} (RED), head rc={r_head.returncode} (GREEN)")
    print("ALL_5_CANFAIL_PROOFS_PASSED")
