#!/usr/bin/env python3
"""L03-MINORS-CLEANUP can-fail proofs in scratch copies. usage: canfail_mc.py <head-rev> <outdir>"""
import os, re, shutil, subprocess, sys
from pathlib import Path
WT = Path("/workspace/swarm/wt/gemini/lab03-minors-cleanup")
SEAT = Path("/workspace/swarm/wt/gemini/lab03-minors-cleanup-seat")
BASE = "3f6a391e979acf62541d1c48e1ca61a1f541724d"
HEAD = subprocess.run(["git", "-C", str(WT), "rev-parse", sys.argv[1]], capture_output=True, text=True, check=True).stdout.strip()
OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
LAB = "lab-03-invoice-processing"
def export(rev, dest):
    if dest.exists(): shutil.rmtree(dest)
    dest.mkdir(parents=True)
    p1 = subprocess.Popen(["git", "-C", str(WT), "archive", rev], stdout=subprocess.PIPE)
    p2 = subprocess.Popen(["tar", "-x", "-C", str(dest)], stdin=p1.stdout)
    p1.stdout.close(); assert p2.wait() == 0 and p1.wait() == 0
def run(cmd, cwd):
    env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(["unshare", "-rn", "--"] + cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
def show(rev, rel): return subprocess.run(["git", "-C", str(WT), "show", f"{rev}:{LAB}/{rel}"], capture_output=True, check=True).stdout
PY = [sys.executable, "-B"]
lines = []; fails = []
def log(m): lines.append(m); print(m, flush=True)
def check(c, n):
    log(f"  [{'PASS' if c else 'FAIL'}] {n}")
    if not c: fails.append(n)
def summary(r):
    t = r.stderr.strip().splitlines()
    ran = next((x for x in t if x.startswith("Ran ")), "?")
    fb = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+)", r.stderr, re.M)))
    return f"rc={r.returncode} {ran} {t[-1] if t else ''}", fb
CF = SEAT / "cf" / HEAD[:8]
if CF.exists(): shutil.rmtree(CF)
CF.mkdir(parents=True)
T = ["-m", "unittest", "discover", "-s", "tests", "-p", "test_minors_cleanup.py"]
log(f"L03-MINORS-CLEANUP can-fail proofs. base={BASE} head={HEAD}")
log("Each command: env -u GEMINI_API_KEY PYTHONDONTWRITEBYTECODE=1 unshare -rn -- python3 -B -m unittest discover -s tests -p test_minors_cleanup.py, in scratch copies.")

log("\n=== (a) Acceptance 13: head tests/test_minors_cleanup.py copied into a scratch copy of the base 3f6a391e ===")
a = CF / "a-base-plus-head-tests"; export(BASE, a)
(a / LAB / "tests/test_minors_cleanup.py").write_bytes(show(HEAD, "tests/test_minors_cleanup.py"))
(a / LAB / "tests/test_n1_fu.py").write_bytes(show(HEAD, "tests/test_n1_fu.py"))
log("  also copied head tests/test_n1_fu.py (C1 test_13 asserts fail) to show test_13 is RED on the base")
r = run(PY + T + ["-v"], a / LAB)
s, fb = summary(r)
log(f"  result: {s}")
for x in fb: log("    RED: " + x)
(OUT / "canfail-a-base-plus-head-tests.txt").write_text(r.stdout + r.stderr)
check(r.returncode != 0, "(a) new tests RED on base")
for item, pat in (("F1-A", "f1a"), ("CB-1", "cb1"), ("R-A", "_ra_"), ("G-A", "_ga_"), ("K-A", "_ka_"), ("LAY-5", "lay5"), ("O2", "_o2_"), ("N1-FU-09", "n1_fu_09")):
    check(any(pat in x for x in fb), f"(a) {item} test RED on base")
r13 = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py"], a / LAB)
s13, fb13 = summary(r13)
log(f"  test_n1_fu.py (head version) on base: {s13} RED={fb13}")

log("\n=== (b) head: new tests GREEN ===")
b = CF / "b-head"; export(HEAD, b)
r = run(PY + T, b / LAB)
s, fb = summary(r); log(f"  result: {s}")
(OUT / "canfail-b-head-tests.txt").write_text(r.stdout + r.stderr)
check(r.returncode == 0, "(b) new tests GREEN on head")

log("\n=== (c) per-item reverts: one fixed file replaced by its base version in a scratch copy of the head ===")
REVERTS = {
 "F1-A+CB-1": ["src/gemini_client.py"],
 "R-A": ["src/run_scope_b_ocr.py"],
 "G-A": ["src/render_lay7_images.py"],
 "K-A": ["tests/compare_lay7_images.py"],
 "LAY-5+O2": ["src/layout_adapter.py"],
 "N1-FU-09": ["src/extractor.py"],
}
for item, files in REVERTS.items():
    d = CF / ("c-" + item.replace("+", "-")); export(HEAD, d)
    for f in files: (d / LAB / f).write_bytes(show(BASE, f))
    r = run(PY + T, d / LAB)
    s, fb = summary(r)
    log(f"  {item}: revert {files} to base: {s}")
    for x in fb: log("    RED: " + x)
    (OUT / f"canfail-c-{item.replace('+', '-')}.txt").write_text(r.stdout + r.stderr)
    check(r.returncode != 0, f"(c) {item} revert RED")

log("\n=== (d) CB-1 suffix rule (the helium build version) in a scratch copy of the head ===")
d = CF / "d-cb1-suffix"; export(HEAD, d)
gc = subprocess.run(["git", "-C", str(WT), "show", f"60c579ff992fb9cd9e931082ad02bf66cb6100e8:{LAB}/src/gemini_client.py"], capture_output=True, check=True).stdout
(d / LAB / "src/gemini_client.py").write_bytes(gc)
r = run(PY + T, d / LAB)
s, fb = summary(r)
log(f"  gemini_client.py from 60c579ff (suffix rule): {s}")
for x in fb: log("    RED: " + x)
check(r.returncode != 0, "(d) suffix rule RED")

log(f"\nRESULT: {'ALL CAN-FAIL PROOFS PASS' if not fails else 'FAILURES: ' + '; '.join(fails)}")
(OUT / "can-fail-proofs.txt").write_text("\n".join(lines) + "\n")
