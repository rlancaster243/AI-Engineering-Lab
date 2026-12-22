#!/usr/bin/env python3
"""L03-N1-FU offline verification on clean git archive exports of base and head.
usage: verify.py <head-rev> <outdir>
Every check runs with GEMINI_API_KEY unset under unshare -rn. Read-only on the worktree."""
import hashlib, json, os, re, shutil, subprocess, sys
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
    assert "GEMINI_API_KEY" not in env
    return subprocess.run(["unshare", "-rn", "--"] + cmd, cwd=str(cwd), env=env, capture_output=True, text=True)

PY = [sys.executable, "-B"]
lines = []; fails = []
def log(m): lines.append(m); print(m, flush=True)
def check(cond, name):
    log(f"  [{'PASS' if cond else 'FAIL'}] {name}")
    if not cond: fails.append(name)

EXP = SEAT / "exports"
base_dir = EXP / ("base-" + HEAD[:8]); head_dir = EXP / ("head-" + HEAD[:8])
export(BASE, base_dir); export(HEAD, head_dir)
bl = base_dir / LAB; hl = head_dir / LAB
log(f"L03-N1-FU offline verification. base={BASE} head={HEAD}")
log("Each command: env -u GEMINI_API_KEY PYTHONDONTWRITEBYTECODE=1 unshare -rn -- <cmd>, on clean git archive exports.")
net = run(["python3", "-c", "import socket;s=socket.socket();s.settimeout(2);\ntry:\n s.connect(('1.1.1.1',443));print('NET_OPEN')\nexcept OSError as e:\n print('NET_BLOCKED', type(e).__name__)"], hl)
log(f"Network inside unshare -rn: {net.stdout.strip()}")
check("NET_BLOCKED" in net.stdout, "network namespace has no network")

log("\n=== A1: WP-1 checker ===")
for nm, d in (("base", bl), ("head", hl)):
    r = run(PY + ["tests/check_corpus.py"], d)
    log(f"  {nm}: rc={r.returncode} {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]}")
    if nm == "head": check(r.returncode == 0 and "Summary: invoices=32 problems=0" in r.stdout, "A1 WP-1 checker head")

log("\n=== A2: WP-2 run_pipeline and WP-3 run_validation ===")
rb = [run(PY + [c], bl) for c in ("src/run_pipeline.py", "src/run_validation.py")]
rh = [run(PY + [c], hl) for c in ("src/run_pipeline.py", "src/run_validation.py")]
log(f"  base rc={[x.returncode for x in rb]} head rc={[x.returncode for x in rh]}")
log(f"  head run_validation stdout: {rh[1].stdout.strip()[-300:]!r}")
check(all(x.returncode == 0 for x in rh), "A2 WP-2/WP-3 exit 0")
routed = json.loads((hl / "outputs/routed.json").read_text())
def count_routes(o):
    c = {}
    def walk(x):
        if isinstance(x, dict):
            if "route" in x and isinstance(x["route"], str): c[x["route"]] = c.get(x["route"], 0) + 1
            else:
                for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(o); return c
rc_counts = count_routes(routed)
log(f"  head routed.json route counts: {rc_counts}")
check("pass=24 fail=8 human-review=0" in rh[1].stdout, "A2 run_validation pass=24 fail=8 human-review=0")

log("\n=== A3: WP-4 ===")
r1 = run(PY + ["src/run_wp4.py"], hl); r2 = run(PY + ["tests/compare_wp4.py"], hl)
log(f"  run_wp4 rc={r1.returncode} compare_wp4 rc={r2.returncode}")
check(r1.returncode == 0 and r2.returncode == 0, "A3 WP-4 exit 0")

log("\n=== A4: WP-5, fu-signals, layouts runner and compare ===")
tmpout = OUT / "fu-signals-tmp.json"
for c in (["tests/measure_wp5.py"], ["tests/measure_fu_signals.py"], ["tests/run_layouts.py"], ["tests/compare_layouts.py"], ["tests/wp6_signals.py"]):
    a = run(PY + c, bl); b = run(PY + c, hl)
    log(f"  {' '.join(c)}: base rc={a.returncode} head rc={b.returncode}")
    check(b.returncode == 0, f"A4 {' '.join(c)} exit 0")

log("\n=== Outputs byte-identical to base ===")
for fn in ("extracted.json", "routed.json", "wp4-result.json", "wp5-measurement.json", "fu-signals.json", "layouts-result.json"):
    hb, hh = sha(bl / "outputs" / fn), sha(hl / "outputs" / fn)
    log(f"  outputs/{fn}: base={hb} head={hh} identical={hb == hh}")
    check(hb == hh, f"outputs/{fn} byte-identical")
# every file under outputs/ and fixtures/ byte-identical
for sub in ("outputs", "fixtures"):
    diff = []
    for p in sorted((bl / sub).rglob("*")):
        if p.is_file():
            q = head_dir / p.relative_to(base_dir)
            if not q.exists() or sha(p) != sha(q): diff.append(str(p.relative_to(base_dir)))
    extra = [str(q.relative_to(hl / sub)) for q in (hl / sub).rglob("*") if q.is_file() and not (bl / sub / q.relative_to(hl / sub)).exists()]
    n = sum(1 for p in (bl / sub).rglob("*") if p.is_file())
    log(f"  {sub}/: {n} base files, changed_or_missing={diff}, new_on_head={extra}")
    check(not diff and not extra, f"{sub}/ all files byte-identical")

log("\n=== A5: fixture renders ===")
for c in (["src/render_fixtures.py", "--check"], ["src/render_lay7_images.py", "--check"]):
    a = run(PY + c, bl); b = run(PY + c, hl)
    log(f"  {' '.join(c)}: base rc={a.returncode} out={a.stdout.strip()!r}")
    log(f"  {' '.join(c)}: head rc={b.returncode} out={b.stdout.strip()!r}")
    check(a.returncode == 0 and b.returncode == 0 and a.stdout == b.stdout, f"A5 {' '.join(c)} same output as base")

log("\n=== A6: unittest discover ===")
ub = run(PY + ["-m", "unittest", "discover", "-s", "tests"], bl)
uh = run(PY + ["-m", "unittest", "discover", "-s", "tests"], hl)
def summary(r):
    t = r.stderr.strip().splitlines()
    ran = next((x for x in t if x.startswith("Ran ")), "?")
    return f"rc={r.returncode} {ran} {t[-1] if t else ''}"
log(f"  base: {summary(ub)}")
log(f"  head: {summary(uh)}")
(OUT / "unittest-base.txt").write_text(ub.stdout + ub.stderr)
(OUT / "unittest-head.txt").write_text(uh.stdout + uh.stderr)
check(ub.returncode == 0 and "Ran 227 tests" in ub.stderr, "A6 base 227 OK")
check(uh.returncode == 0 and uh.stderr.strip().endswith("OK"), "A6 head OK")
nh = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_n1_fu.py", "-v"], hl)
n_new = len(re.findall(r"\.\.\. ok$", nh.stderr, re.M))
log(f"  head test_n1_fu.py: rc={nh.returncode} ok_tests={n_new}")
(OUT / "unittest-head-n1.txt").write_text(nh.stdout + nh.stderr)
check(nh.returncode == 0 and n_new > 0, "A6 new N1 tests GREEN on head")

log("\n=== A7: first commit after base adds only the packet plan ===")
first = subprocess.run(["git", "-C", str(WT), "rev-list", "--reverse", f"{BASE}..{HEAD}"], capture_output=True, text=True).stdout.split()[0]
par = subprocess.run(["git", "-C", str(WT), "rev-parse", first + "^"], capture_output=True, text=True).stdout.strip()
names = subprocess.run(["git", "-C", str(WT), "show", "--name-status", "--format=", first], capture_output=True, text=True).stdout.strip()
log(f"  first commit {first} parent {par}\n  {names}")
check(par == BASE and names == "A\tlab-03-invoice-processing/docs/engineering/lab03-n1-fu-plan-2026-12-22.md", "A7 first commit plan only")

log("\n=== A8: changed paths and protected files ===")
ns = subprocess.run(["git", "-C", str(WT), "diff", "--name-status", BASE, HEAD], capture_output=True, text=True).stdout.strip()
log("  git diff --name-status base head:\n" + "\n".join("    " + x for x in ns.splitlines()))
allowed = {f"{LAB}/src/extractor.py", f"{LAB}/README.md"}
tracked = subprocess.run(["git", "-C", str(WT), "ls-tree", "-r", "--name-only", BASE], capture_output=True, text=True).stdout.split()
prot = []; changed = []
for rel in tracked:
    if rel in allowed: continue
    hb = sha(base_dir / rel); hh = sha(head_dir / rel) if (head_dir / rel).exists() else "MISSING"
    prot.append(f"{hb}  {rel}  head={hh} {'same' if hb == hh else 'CHANGED'}")
    if hb != hh: changed.append(rel)
(OUT / "protected-sha256.txt").write_text("\n".join(prot) + "\n")
log(f"  protected tracked base files checked: {len(prot)}, changed: {len(changed)} {changed}")
check(not changed, "A8 protected files unchanged")
for rel in (f"{LAB}/src/layout_adapter.py", ".github/workflows/ci.yml", "README.md", f"{LAB}/.gitignore"):
    log(f"  {rel}: base={sha(base_dir / rel)} head={sha(head_dir / rel)}")
new_paths = [x.split("\t")[1] for x in ns.splitlines() if x.startswith("A")]
log(f"  new paths on head: {new_paths}")
outside = [x for x in ns.splitlines() if not x.split("\t")[1].startswith(LAB + "/")]
check(not outside, "A8 all changes under lab-03-invoice-processing/")

log("\n=== A9: README ===")
rb_ = (bl / "README.md").read_text().splitlines(True); rh_ = (hl / "README.md").read_text().splitlines(True)
log(f"  base lines={len(rb_)} head lines={len(rh_)} first 175 identical={rh_[:175] == rb_[:175]}")
check(len(rb_) == 175 and rh_[:175] == rb_[:175] and len(rh_) >= 175, "A9 README lines 1-175 unchanged, additions only")
rd = subprocess.run(["git", "-C", str(WT), "diff", "--numstat", BASE, HEAD, "--", f"{LAB}/README.md"], capture_output=True, text=True).stdout.strip()
log(f"  README numstat (added removed): {rd or 'no change'}")

log("\n=== A10/A11: N1 probes, controls, trailing note, malformed row (base vs head) ===")
for nm, d in (("base", bl), ("head", hl)):
    p = run(PY + [str(PROBES / "probe.py"), "."], d)
    c = run(PY + [str(PROBES / "control.py"), "."], d)
    (OUT / f"probe-{nm}.txt").write_text(p.stdout + p.stderr)
    (OUT / f"control-{nm}.txt").write_text(c.stdout + c.stderr)
    log(f"  {nm}: probe rc={p.returncode} control rc={c.returncode}")
check(sha(OUT / "probe-base.txt") == sha(PROBES / "base-probe.txt"), "base probe output equals Mesh base-probe.txt")
check(sha(OUT / "control-base.txt") == sha(PROBES / "base-control.txt"), "base control output equals Mesh base-control.txt")

log("\n=== A13: extractor reads no ground truth, opens no network ===")
src = (hl / "src/extractor.py").read_text()
imports = sorted(set(re.findall(r"^(?:from|import)\s+([\w.]+)", src, re.M)))
log(f"  src/extractor.py imports: {imports}")
log(f"  contains ground-truth or ground_truth: {'ground-truth' in src or 'ground_truth' in src}")
log(f"  contains open(: {'open(' in src}; socket/urllib/http: {any(w in src for w in ('socket', 'urllib', 'http'))}")
check(not ('ground-truth' in src or 'ground_truth' in src) and 'open(' not in src and not any(w in src for w in ('socket', 'urllib', 'http')), "A13 no ground truth read, no network")
gt = [p.name for p in sorted((hl / 'src').glob('*.py')) if 'ground-truth' in p.read_text() or 'ground_truth' in p.read_text()]
log(f"  src/*.py ground truth text hits: {gt}")

log("\n=== A14: no added line sets a bar, floor, threshold ===")
added = [l for l in subprocess.run(["git", "-C", str(WT), "diff", BASE, HEAD], capture_output=True, text=True).stdout.splitlines() if l.startswith("+") and not l.startswith("+++")]
hits = [l for l in added if re.search(r"\b(threshold|floor)\b|measurement bar|set a bar", l, re.I) and not re.search(r"no bar|sets no bar|no floor|no routing threshold|Pick no|Set no", l, re.I)]
log(f"  added lines: {len(added)}; candidate hits: {len(hits)}")
for h in hits: log("    " + h[:200])

log(f"\nRESULT: {'ALL PASS' if not fails else 'FAILURES: ' + '; '.join(fails)}")
(OUT / "offline-acceptance.txt").write_text("\n".join(lines) + "\n")
