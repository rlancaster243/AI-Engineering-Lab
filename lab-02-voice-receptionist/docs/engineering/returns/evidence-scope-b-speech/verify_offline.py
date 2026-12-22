#!/usr/bin/env python3
"""Offline acceptance verifier on a clean git archive export under unshare -rn with GEMINI_API_KEY unset."""
import hashlib, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

WT = Path("/workspace/swarm/wt/gemini/lab02-scope-b-speech")
BASE = "da5b28c116b22ef1180185dae58a376639a2537a"
HEAD = subprocess.check_output(["git", "-C", str(WT), "rev-parse", "HEAD"], text=True).strip()

PROTECTED = {
    ".github/workflows/ci.yml": "b270aba220c433ff85255db1b14680e40f363492d5ba6319bd4aa12084fe8b83",
    "README.md": "2df70b48b4cdcee3557f475324a8767b1afe267bf3ec9ba592a3f8f268093bc3",
    "lab-02-voice-receptionist/audio/fixtures/manifest.json": "1fde4039841d102afb0ca7577ada33f223391bca21aa833d86c3f7d380562b07",
    "lab-02-voice-receptionist/tests/caller-test-set.json": "7220c56e8a42ec0fbf72d9ffa5b2378f54af0e853e6ae839e1526da660f80089",
    "lab-02-voice-receptionist/tests/golden-subset.lock.json": "4aac1734af50653c17f642508ef571b5a355120619ada4a381931895d75754d4",
    "lab-02-voice-receptionist/tests/wp3-failure-cases.json": "25e3566419a16904ab1da45845957049ca23f03e311552a79a68ed57ed67ed6a",
    "lab-02-voice-receptionist/src/patients.json": "22ef946173861acb21cc4390ca8924505c1fc407dd04ba1266b1e6c47bb19ea5",
    "lab-02-voice-receptionist/src/patients-wp3.json": "6fcaae996df400527b2cb1b55f6fad8bd0e54ada7413c0ea4cbc382c665e095a",
}

def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run_offline(cmd, cwd):
    env = dict(os.environ)
    env.pop("GEMINI_API_KEY", None)
    return subprocess.run(["unshare", "-rn"] + cmd, cwd=cwd, env=env, capture_output=True, text=True)

with tempfile.TemporaryDirectory(prefix="l02-verify-") as td:
    exp = Path(td) / "export"
    exp.mkdir()
    tar = subprocess.check_output(["git", "-C", str(WT), "archive", HEAD])
    subprocess.run(["tar", "-x", "-C", str(exp)], input=tar, check=True)
    tmp_out = Path(td) / "out"
    tmp_out.mkdir()

    print(f"HEAD={HEAD}")
    print(f"BASE={BASE}")

    # 1. Protected files
    prot_ok = True
    for rel, expected in PROTECTED.items():
        got = sha256(exp / rel)
        ok = (got == expected)
        if not ok:
            prot_ok = False
        print(f"PROTECTED {rel}: {'OK' if ok else 'MISMATCH'} ({got})")
    assert prot_ok, "Protected file mismatch"

    # 2. Diff check (only added files under lab-02-voice-receptionist/)
    ns = subprocess.check_output(["git", "-C", str(WT), "diff", "--name-status", f"{BASE}..{HEAD}"], text=True).strip()
    print("DIFF_NAME_STATUS:")
    print(ns)
    for line in ns.splitlines():
        st, p = line.split("\t", 1)
        assert st == "A", f"Non-addition change: {line}"
        assert p.startswith("lab-02-voice-receptionist/"), f"Out-of-scope path: {p}"

    # 3. Offline test suites & runners
    steps = [
        ("src_tests", ["python3", "-B", "-m", "unittest", "discover", "-s", "lab-02-voice-receptionist/src/tests"]),
        ("tests_tests", ["python3", "-B", "-m", "unittest", "discover", "-s", "lab-02-voice-receptionist/tests/tests"]),
        ("check_caller", ["python3", "-B", "lab-02-voice-receptionist/tests/check_caller_test_set.py"]),
        ("wp3", ["python3", "-B", "lab-02-voice-receptionist/src/run_lab02_wp3.py", "--out", str(tmp_out / "wp3")]),
        ("wp4_fake", ["python3", "-B", "lab-02-voice-receptionist/src/run_lab02_wp4.py", "--out", str(tmp_out / "wp4-fake")]),
        ("wp4_file", ["python3", "-B", "lab-02-voice-receptionist/src/run_lab02_wp4.py", "--tts", "file", "--out", str(tmp_out / "wp4-file")]),
        ("wp5", ["python3", "-B", "lab-02-voice-receptionist/src/run_lab02_wp5.py", "--out", str(tmp_out / "wp5"), "--record", str(tmp_out / "wp5-rec.json")]),
    ]
    for name, cmd in steps:
        r = run_offline(cmd, exp)
        tail = (r.stdout + "\n" + r.stderr).strip().splitlines()[-3:]
        print(f"STEP {name}: rc={r.returncode} | {' // '.join(tail)}")
        assert r.returncode == 0, f"Step {name} failed:\n{r.stdout}\n{r.stderr}"

    # 4. Secret scan of diff
    diff_text = subprocess.check_output(["git", "-C", str(WT), "diff", f"{BASE}..{HEAD}"], text=True)
    key_env = os.environ.get("GEMINI_API_KEY", "")
    aiza_hits = re.findall(r"AIza[0-9A-Za-z_\-]{10,}", diff_text)
    env_hits = diff_text.count(key_env) if key_env else 0
    print(f"SECRET_SCAN: aiza_hits={len(aiza_hits)} env_hits={env_hits}")
    assert len(aiza_hits) == 0 and env_hits == 0, f"Secret scan failed: {aiza_hits}"

    print("ALL_OFFLINE_CHECKS_PASSED")
