#!/usr/bin/env python3
"""L03-MINORS-CLEANUP offline verification on clean git archive exports of base and head.
usage: verify.py <head-rev> <outdir>"""
import hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
WT = Path("/workspace/swarm/wt/gemini/lab03-minors-cleanup")
SEAT = Path("/workspace/swarm/wt/gemini/lab03-minors-cleanup-seat")
PROBES = Path("/workspace/labs-02-05/review/om100-minors-probes")
BASE = "3f6a391e979acf62541d1c48e1ca61a1f541724d"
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
def git(*a): return subprocess.run(["git", "-C", str(WT), *a], capture_output=True, text=True).stdout

EXP = SEAT / "exports"
bd = EXP / ("base-" + HEAD[:8]); hd = EXP / ("head-" + HEAD[:8])
export(BASE, bd); export(HEAD, hd)
bl = bd / LAB; hl = hd / LAB
log(f"L03-MINORS-CLEANUP offline verification. base={BASE} head={HEAD}")
log("Each command: env -u GEMINI_API_KEY PYTHONDONTWRITEBYTECODE=1 unshare -rn -- <cmd>, on clean git archive exports.")
net = run(["python3", "-c", "import socket;s=socket.socket();s.settimeout(2)\ntry:\n s.connect(('1.1.1.1',443));print('NET_OPEN')\nexcept OSError as e:\n print('NET_BLOCKED', type(e).__name__)"], hl)
log(f"Network inside unshare -rn: {net.stdout.strip()}")
check("NET_BLOCKED" in net.stdout, "network namespace has no network")

log("\n=== A1: unittest discover ===")
def ut(d, extra=()):
    return run(PY + ["-m", "unittest", "discover", "-s", "tests", *extra], d)
def summ(r):
    t = r.stderr.strip().splitlines()
    ran = next((x for x in t if x.startswith("Ran ")), "?")
    fb = [x for x in t if x.startswith(("FAIL:", "ERROR:"))]
    return f"rc={r.returncode} {ran} {t[-1] if t else ''}", fb
ub = ut(bl); uh = ut(hl)
sb, _ = summ(ub); sh, fbh = summ(uh)
log(f"  base: {sb}"); log(f"  head: {sh}")
for x in fbh: log("    " + x)
(OUT / "unittest-base.txt").write_text(ub.stdout + ub.stderr)
(OUT / "unittest-head.txt").write_text(uh.stdout + uh.stderr)
check(ub.returncode == 0 and "Ran 242 tests" in ub.stderr, "A1 base 242 OK")
check(uh.returncode == 0 and uh.stderr.strip().endswith("OK"), "A1 head all OK")
nh = run(PY + ["-m", "unittest", "discover", "-s", "tests", "-p", "test_minors_cleanup.py", "-v"], hl)
n_new = len(re.findall(r"\.\.\. ok$", nh.stderr, re.M))
log(f"  head test_minors_cleanup.py: rc={nh.returncode} ok_tests={n_new}")
for l in nh.stderr.splitlines():
    if " ... " in l: log("    " + l.strip())
(OUT / "unittest-head-minors.txt").write_text(nh.stdout + nh.stderr)
check(nh.returncode == 0, "A1 new tests GREEN on head")

log("\n=== A2: WP-1 checker ===")
for nm, d in (("base", bl), ("head", hl)):
    r = run(PY + ["tests/check_corpus.py"], d)
    log(f"  {nm}: rc={r.returncode} {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]}")
    if nm == "head": check(r.returncode == 0 and "Summary: invoices=32 problems=0" in r.stdout, "A2 WP-1 checker head")

log("\n=== WP-2 to WP-5, fu-signals, layouts ===")
for c in (["src/run_pipeline.py"], ["src/run_validation.py"], ["src/run_wp4.py"], ["tests/compare_wp4.py"], ["tests/measure_wp5.py"], ["tests/measure_fu_signals.py"], ["tests/run_layouts.py"], ["tests/compare_layouts.py"], ["tests/wp6_signals.py"]):
    a = run(PY + c, bl); b = run(PY + c, hl)
    log(f"  {' '.join(c)}: base rc={a.returncode} head rc={b.returncode}")
    check(b.returncode == 0, f"{' '.join(c)} exit 0")
rv = run(PY + ["src/run_validation.py"], hl)
log(f"  head run_validation tail: {rv.stdout.strip().splitlines()[-1] if rv.stdout.strip() else ''}")

log("\n=== A3: outputs and fixtures byte-identical ===")
for fn in ("extracted.json", "routed.json", "wp4-result.json", "wp5-measurement.json", "fu-signals.json", "layouts-result.json"):
    hb, hh = sha(bl / "outputs" / fn), sha(hl / "outputs" / fn)
    log(f"  outputs/{fn}: base={hb} head={hh} identical={hb == hh}")
    check(hb == hh, f"outputs/{fn} byte-identical")
for sub in ("outputs", "fixtures"):
    diff = []
    bf = [p for p in sorted((bl / sub).rglob("*")) if p.is_file() and "__pycache__" not in p.parts]
    for p in bf:
        q = hd / p.relative_to(bd)
        if not q.exists() or sha(p) != sha(q): diff.append(str(p.relative_to(bd)))
    extra = [str(q.relative_to(hd)) for q in (hl / sub).rglob("*") if q.is_file() and "__pycache__" not in q.parts and not (bd / q.relative_to(hd)).exists()]
    log(f"  {sub}/: {len(bf)} base files, changed_or_missing={diff}, new_on_head={extra}")
    check(not diff and not extra, f"{sub}/ all files byte-identical")

log("\n=== A4: fixture renders ===")
r = run(PY + ["src/render_fixtures.py", "--check"], hl)
log(f"  render_fixtures.py --check: rc={r.returncode} out={r.stdout.strip()!r}")
check(r.returncode == 0 and "32" in r.stdout, "render_fixtures --check")
for nm, d in (("base", bl), ("head", hl)):
    r = run(PY + ["src/render_lay7_images.py", "--check"], d)
    log(f"  {nm} render_lay7_images.py --check: rc={r.returncode} out={r.stdout.strip()!r}")
    if nm == "head": check(r.returncode == 0 and "match=96" in r.stdout, "A4 --check 96/96")
# --check-disk in scratch copy with rendered images
for nm, src in (("base", bl), ("head", hl)):
    sc = OUT / f"disk-{nm}"
    if sc.exists(): shutil.rmtree(sc)
    shutil.copytree(src, sc, ignore=shutil.ignore_patterns("__pycache__"))
    w = run(PY + ["src/render_lay7_images.py"], sc)
    r = run(PY + ["src/render_lay7_images.py", "--check-disk"], sc)
    log(f"  {nm} scratch render rc={w.returncode}; --check-disk: rc={r.returncode} out={r.stdout.strip()!r}")
    if nm == "head": check(r.returncode == 0 and "match=96" in r.stdout, "A4 --check-disk 96/96")

log("\n=== A14/A15: commits and changed paths ===")
first = git("rev-list", "--reverse", f"{BASE}..{HEAD}").split()[0]
par = git("rev-parse", first + "^").strip()
names = git("show", "--name-status", "--format=", first).strip()
log(f"  first commit {first} parent {par}\n  {names}")
check(par == BASE and names == f"A\t{LAB}/docs/engineering/plans/lab03-minors-cleanup-plan-2026-12-22.md", "A14 first commit plan only")
ns = git("diff", "--name-status", BASE, HEAD).strip()
log("  git diff --name-status base head:\n" + "\n".join("    " + x for x in ns.splitlines()))
allow = {f"{LAB}/docs/engineering/plans/lab03-minors-cleanup-plan-2026-12-22.md", f"{LAB}/src/gemini_client.py", f"{LAB}/src/run_scope_b_ocr.py", f"{LAB}/src/render_lay7_images.py", f"{LAB}/tests/compare_lay7_images.py", f"{LAB}/src/layout_adapter.py", f"{LAB}/src/extractor.py", f"{LAB}/tests/test_minors_cleanup.py", f"{LAB}/tests/test_n1_fu.py", f"{LAB}/tests/test_lay7_images.py", f"{LAB}/docs/engineering/returns/RT-13-lab03-minors-cleanup-return.md"}
bad = []
for x in ns.splitlines():
    p = x.split("\t")[-1]
    if p not in allow and not p.startswith(f"{LAB}/docs/engineering/returns/evidence-minors-cleanup/"): bad.append(p)
check(not bad, f"A15 only allowlisted paths changed (outside: {bad})")
# test_n1_fu diff limited to test_13
d13 = git("diff", "-U0", BASE, HEAD, "--", f"{LAB}/tests/test_n1_fu.py")
chg = [l for l in d13.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
log("  test_n1_fu.py changed lines:\n" + "\n".join("    " + l for l in chg))
check(len(chg) == 4 and all("test_13" in l or "human-review" in l or '"fail"' in l for l in chg), "test_n1_fu.py: only test_13 changed")

# test_lay7_images diff limited to the two C3 subtests
d7 = git("diff", "-U0", BASE, HEAD, "--", f"{LAB}/tests/test_lay7_images.py")
chg7 = [l for l in d7.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
log("  test_lay7_images.py changed lines:" + chr(10) + chr(10).join("    " + l for l in chg7))
check(chg7 == ["+                    if name in ('invalid_utf8', 'non_dict_json'):", "+                        self.assertEqual(raw_after, payload, name)", "+                        continue"], "test_lay7_images.py: only the two C3(a) subtest lines added")
tracked = git("ls-tree", "-r", "--name-only", BASE).split()
prot = []; changed = []
for rel in tracked:
    hb = sha(bd / rel); hh = sha(hd / rel) if (hd / rel).exists() else "MISSING"
    if rel in allow:
        prot.append(f"{hb}  {rel}  head={hh} (allowlisted, {'same' if hb == hh else 'changed'})"); continue
    prot.append(f"{hb}  {rel}  head={hh} {'same' if hb == hh else 'CHANGED'}")
    if hb != hh: changed.append(rel)
(OUT / "protected-sha256.txt").write_text("\n".join(prot) + "\n")
log(f"  protected tracked base files checked: {len(prot) - len([p for p in allow if p in tracked])}, changed: {len(changed)} {changed}")
check(not changed, "A15 protected files unchanged")
for rel in (".github/workflows/ci.yml", "README.md", f"{LAB}/README.md", f"{LAB}/.gitignore", f"{LAB}/src/ocr_adapter.py", f"{LAB}/src/validator.py", f"{LAB}/src/router.py", f"{LAB}/fixtures/manifest.json", f"{LAB}/fixtures/lay7-manifest.json"):
    log(f"  {rel}: base={sha(bd / rel)} head={sha(hd / rel)}")
newsrc = [p.name for p in (hl / "src").glob("*.py") if not (bl / "src" / p.name).exists()]
log(f"  new src files: {newsrc}")
check(not newsrc, "no new src file")

log("\n=== A16: Rule 23 and secret scan ===")
gt = [p.name for p in sorted((hl / "src").glob("*.py")) if "ground-truth" in p.read_text() or "ground_truth" in p.read_text()]
log(f"  src/*.py with ground-truth or ground_truth: {gt}")
check(not gt, "Rule 23: 0 hits in src")
key = os.environ.get("GEMINI_API_KEY", "").encode()
pat = re.compile(rb"AIza[0-9A-Za-z_\-]{35}")
diffb = subprocess.run(["git", "-C", str(WT), "diff", BASE, HEAD], capture_output=True).stdout
files = git("ls-tree", "-r", "--name-only", HEAD).split()
ex = []; pm = []
for f in files:
    b = subprocess.run(["git", "-C", str(WT), "show", f"{HEAD}:{f}"], capture_output=True).stdout
    if key and key in b: ex.append(f)
    if pat.search(b): pm.append(f)
log(f"  key in env for scan: {'yes' if key else 'no'}; committed files scanned: {len(files)}; exact key matches: {len(ex)}; AIza pattern matches: {len(pm)}; diff exact: {bool(key and key in diffb)}; diff pattern: {bool(pat.search(diffb))}")
check(not ex and not pm and not (key and key in diffb) and not pat.search(diffb), "A16 secret scan 0 matches")

log("\n=== A17: no added line sets a bar, floor, threshold ===")
added = [l for l in git("diff", BASE, HEAD).splitlines() if l.startswith("+") and not l.startswith("+++")]
hits = [l for l in added if re.search(r"\b(threshold|floor)\b|measurement bar|set a bar", l, re.I)]
log(f"  added lines: {len(added)}; lines mentioning threshold/floor/bar: {len(hits)}")
for h in hits: log("    " + h[:220])

log("\n=== Item probes (Mesh probe scripts), base vs head ===")
for p in ("probe_layouts", "probe_runtime", "probe_runtime2", "probe_compare"):
    for nm, d in (("base", bl), ("head", hl)):
        r = run(PY + [str(PROBES / f"{p}.py")], d)
        (OUT / f"{p}-{nm}.txt").write_text(r.stdout + r.stderr)
        log(f"  {p} {nm}: rc={r.returncode}")
    if p == "probe_layouts":
        for nm in ("base", "head"):
            log(f"  --- {p} {nm} ---")
            for l in (OUT / f"{p}-{nm}.txt").read_text().splitlines():
                log("    " + re.sub(r"last=\{[^}]*\}", "", l).rstrip())
    else:
        for nm in ("base", "head"):
            log(f"  --- {p} {nm} ---")
            for l in (OUT / f"{p}-{nm}.txt").read_text().splitlines(): log("    " + l)

log(f"\nRESULT: {'ALL PASS' if not fails else 'FAILURES: ' + '; '.join(fails)}")
(OUT / "offline-acceptance.txt").write_text("\n".join(lines) + "\n")
