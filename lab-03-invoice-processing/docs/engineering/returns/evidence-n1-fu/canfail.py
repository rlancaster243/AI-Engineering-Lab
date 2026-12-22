#!/usr/bin/env python3
"""L03-N1-FU can-fail proofs in scratch copies. usage: canfail.py <head-rev> <outdir>"""
import hashlib, os, re, shutil, subprocess, sys
from pathlib import Path
WT = Path("/workspace/swarm/wt/gemini/lab03-n1-fu")
SEAT = Path("/workspace/swarm/wt/gemini/lab03-n1-fu-seat")
PROBES = Path("/workspace/labs-02-05/review/om99-n1-probes")
BASE = "b7b09e1b03453040bc97611fbe5e8e5ea3dcbcb5"
HEAD = subprocess.run(["git", "-C", str(WT), "rev-parse", sys.argv[1]], capture_output=True, text=True, check=True).stdout.strip()
OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
LAB = "lab-03-invoice-processing"
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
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
PY = [sys.executable, "-B"]
lines = []; fails = []
def log(m): lines.append(m); print(m, flush=True)
def check(c, n):
    log(f"  [{'PASS' if c else 'FAIL'}] {n}")
    if not c: fails.append(n)
def summary(r):
    t = r.stderr.strip().splitlines()
    ran = next((x for x in t if x.startswith("Ran ")), "?")
    fb = [x for x in t if x.startswith(("FAIL:", "ERROR:"))]
    return f"rc={r.returncode} {ran} {t[-1] if t else ''}", fb

CF = SEAT / "cf" / HEAD[:8]
if CF.exists(): shutil.rmtree(CF)
CF.mkdir(parents=True)
log(f"L03-N1-FU can-fail proofs. base={BASE} head={HEAD}")
log("Each command: env -u GEMINI_API_KEY PYTHONDONTWRITEBYTECODE=1 unshare -rn -- <cmd>, in scratch copies.")

# (a) base extractor in a scratch copy of the head, with the head tests
a = CF / "a-base-extractor-head-tests"; export(HEAD, a)
base_ext = subprocess.run(["git", "-C", str(WT), "show", f"{BASE}:{LAB}/src/extractor.py"], capture_output=True, check=True).stdout
(a / LAB / "src/extractor.py").write_bytes(base_ext)
log("\n=== (a) scratch copy of head with base src/extractor.py from b7b09e1b ===")
log(f"  scratch src/extractor.py sha256={sha(a / LAB / 'src/extractor.py')} (base blob)")
log(f"  head src/extractor.py sha256={sha(SEAT / 'exports' / ('head-' + HEAD[:8]) / LAB / 'src/extractor.py')}")
r = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py", "-v"], a / LAB)
s, fb = summary(r)
log(f"  command: python3 -B -m unittest discover -s tests -p test_n1_fu.py -v")
log(f"  result: {s}")
for x in fb: log("    " + x)
(OUT / "canfail-a-n1-tests.txt").write_text(r.stdout + r.stderr)
check(r.returncode != 0, "(a) test_n1_fu RED with base extractor")
n1_red = sorted(set(re.findall(r"^(?:FAIL|ERROR): (test_\w+)", r.stderr, re.M)))
log(f"  RED tests: {n1_red}")
check(all(any(t.startswith(p) for t in n1_red) for p in ("test_01", "test_02", "test_03", "test_04", "test_05", "test_06")), "(a) N1 probe tests 01-06 RED")
r2 = run(PY + ["-m", "unittest", "discover", "-s", "tests"], a / LAB)
s2, fb2 = summary(r2)
log(f"  full discover in (a): {s2}")
for x in fb2: log("    " + x)
pr = run(PY + [str(PROBES / "probe.py"), "."], a / LAB)
(OUT / "canfail-a-probe.txt").write_text(pr.stdout + pr.stderr)
same = pr.stdout == (PROBES / "base-probe.txt").read_text()
log(f"  Mesh probe.py in (a): output equals Mesh base-probe.txt = {same}")
check(same, "(a) N1 probes drop the item and route pass, as on the base")

# (b) head
b = CF / "b-head"; export(HEAD, b)
log("\n=== (b) clean export of the head ===")
r = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py", "-v"], b / LAB)
s, fb = summary(r)
log(f"  command: python3 -B -m unittest discover -s tests -p test_n1_fu.py -v")
log(f"  result: {s}")
(OUT / "canfail-b-n1-tests.txt").write_text(r.stdout + r.stderr)
check(r.returncode == 0, "(b) test_n1_fu GREEN on head")
pr = run(PY + [str(PROBES / "probe.py"), "."], b / LAB)
(OUT / "canfail-b-probe.txt").write_text(pr.stdout + pr.stderr)
passes = [l for l in pr.stdout.splitlines() if l.startswith("    item") and "'pass'" in l and not l.startswith("    item after") is False]
probe_lines = [l for l in pr.stdout.splitlines() if l.startswith("    item")]
routed_pass = [l for l in probe_lines if re.search(r", 'pass', \[", l)]
log(f"  Mesh probe.py on head: {len(probe_lines)} layout probe lines, probe lines with route pass: {len(routed_pass)}")
for l in routed_pass: log("    " + l.strip())
check(not routed_pass, "(b) no N1 layout probe routes pass on head")

# (c) mutation proofs on scratch copies of the head
MUT = {
 "c1-no-later-scan": ("        if subtotal_idx is not None:\n", "        if False:\n"),
 "c2-no-lay3-space-form": ('INT_RE.fullmatch(parts[0]):', 'False:'),
 "c3-note-becomes-item": None,
 "c4-scan-before-subtotal": ("        for idx in range(stop_idx, len(lines)):\n            if lines[idx].strip().startswith(\"Subtotal:\"):", None),
}
def mutate(name, fn):
    d = CF / name; export(HEAD, d)
    p = d / LAB / "src/extractor.py"; s = p.read_text()
    s2 = fn(s)
    assert s2 != s, name
    p.write_text(s2)
    return d

log("\n=== (c) mutation proofs on scratch copies of the head ===")
head_src = (b / LAB / "src/extractor.py").read_text()
log("  head extractor later-scan block present: " + str("subtotal_idx" in head_src))

d = mutate("c1-no-later-scan", lambda s: s.replace("        if subtotal_idx is not None:\n", "        if False:\n", 1))
r = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py"], d / LAB)
s, fb = summary(r); log(f"  c1 disable the later scan (if subtotal_idx is not None -> if False): {s}")
for x in fb: log("    " + x)
check(r.returncode != 0, "c1 RED")

d = mutate("c2-no-lay3-space-form", lambda s: s.replace("if len(parts) == 5 and INT_RE.fullmatch(parts[0]):", "if False:", 1))
r = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py"], d / LAB)
s, fb = summary(r); log(f"  c2 drop the LAY-3 space-form rule: {s}")
for x in fb: log("    " + x)
check(r.returncode != 0, "c2 RED")

def c3(s):
    old = '                        raw_rows.append(" | ".join(parts))\n'
    assert old in s
    return s.replace(old, old + '                    else:\n                        raw_rows.append(line)\n', 1)
d = mutate("c3-note-becomes-item", c3)
r = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py"], d / LAB)
s, fb = summary(r); log(f"  c3 turn every other later line into an item (trailing note becomes an item): {s}")
for x in fb: log("    " + x)
check(r.returncode != 0, "c3 RED")

def c4(s):
    old = '''        subtotal_idx = None
        for idx in range(stop_idx, len(lines)):
            if lines[idx].strip().startswith("Subtotal:"):
                subtotal_idx = idx
                break
'''
    assert old in s
    return s.replace(old, "        subtotal_idx = stop_idx\n", 1)
d = mutate("c4-scan-from-stop-label", c4)
r = run(PY + ["-m", "unittest", "discover", "-s", "tests"], d / LAB)
s, fb = summary(r); log(f"  c4 scan from the stop label instead of from Subtotal: (breaks F3), full discover: {s}")
for x in fb: log("    " + x)
check(r.returncode != 0, "c4 RED")

def c5(s):
    old = '                if " | " in line:\n                    raw_rows.append(line)\n'
    assert old in s
    return s.replace(old, '                if " | " in line and len([p for p in line.split(" | ")]) == 5:\n                    raw_rows.append(line)\n', 1)
d = mutate("c5-drop-malformed-pipe-row", c5)
r = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py"], d / LAB)
s, fb = summary(r); log(f"  c5 keep only 5-field later pipe rows (drops the malformed row in silence): {s}")
for x in fb: log("    " + x)
check(r.returncode != 0, "c5 RED")

log(f"\nRESULT: {'ALL CAN-FAIL PROOFS PASS' if not fails else 'FAILURES: ' + '; '.join(fails)}")
(OUT / "can-fail-proofs.txt").write_text("\n".join(lines) + "\n")
