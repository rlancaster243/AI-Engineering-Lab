#!/usr/bin/env python3
"""Offline acceptance (1-13) and corrected can-fail proofs (14-18) on clean git archive exports.
usage: verify_final.py <head-rev> <out-dir>"""
import hashlib, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

WT = Path("/workspace/swarm/wt/gemini/lab03-lay7-images")
SEAT = Path("/workspace/swarm/wt/gemini/lab03-lay7-images-seat")
BASE = "26fec83fd9d0965ac42d8043325a7f9a960dce12"
HEAD = subprocess.check_output(["git", "-C", str(WT), "rev-parse", sys.argv[1]], text=True).strip()
OUT = Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def export(rev, dest):
    dest.mkdir(parents=True, exist_ok=True)
    a = subprocess.run(["git", "-C", str(WT), "archive", rev], stdout=subprocess.PIPE, check=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=a.stdout, check=True)

def off(cmd, cwd, env_extra=None):
    env = {k: v for k, v in os.environ.items() if k != "GEMINI_API_KEY"}
    if env_extra: env.update(env_extra)
    return subprocess.run(["unshare", "-rn", "--"] + cmd, cwd=str(cwd), env=env, capture_output=True, text=True)

PY = sys.executable
acc, fails = [], []
def log(s):
    print(s, flush=True); acc.append(s)
def need(cond, what):
    if not cond: fails.append(what); log("FAIL: " + what)

with tempfile.TemporaryDirectory(prefix="l03_lay7_final_") as tmp:
    T = Path(tmp); B = T/"base"; H = T/"head"
    export(BASE, B); export(HEAD, H)
    bl, hl = B/"lab-03-invoice-processing", H/"lab-03-invoice-processing"
    log(f"base={BASE} head={HEAD} (clean git archive exports, unshare -rn, GEMINI_API_KEY unset)")

    log("=== A1 WP-1 check_corpus ===")
    r = off([PY, "-B", "tests/check_corpus.py"], hl); log(f"rc={r.returncode} {r.stdout.strip()}")
    need(r.returncode == 0 and "Summary: invoices=32 problems=0" in r.stdout, "A1")

    log("=== A2 WP-2 / WP-3 ===")
    r1 = off([PY, "-B", "src/extractor.py"], hl); r2 = off([PY, "-B", "src/run_validation.py"], hl)
    log(f"extractor rc={r1.returncode} run_validation rc={r2.returncode} {r2.stdout.strip()}")
    need(r1.returncode == 0 and r2.returncode == 0 and "pass=24 fail=8 human-review=0" in r2.stdout, "A2")
    for fn in ("outputs/extracted.json", "outputs/routed.json"):
        log(f"  {fn} base={sha(bl/fn)} head={sha(hl/fn)} identical={sha(bl/fn)==sha(hl/fn)}")
        need(sha(bl/fn) == sha(hl/fn), "A2 " + fn)

    log("=== A3 WP-4 ===")
    r1 = off([PY, "-B", "src/run_wp4.py"], hl); r2 = off([PY, "-B", "tests/compare_wp4.py"], hl)
    log(f"run_wp4 rc={r1.returncode} compare_wp4 rc={r2.returncode} wp4-result.json base={sha(bl/'outputs/wp4-result.json')} head={sha(hl/'outputs/wp4-result.json')}")
    need(r1.returncode == 0 and r2.returncode == 0 and sha(bl/'outputs/wp4-result.json') == sha(hl/'outputs/wp4-result.json'), "A3")

    log("=== A4 WP-5 / fu-signals / layouts ===")
    for c in (["tests/measure_wp5.py"], ["tests/measure_fu_signals.py"], ["tests/run_layouts.py"], ["tests/compare_layouts.py"]):
        r = off([PY, "-B"] + c, hl); log(f"{c[0]} rc={r.returncode}"); need(r.returncode == 0, "A4 " + c[0])
    for fn in ("outputs/wp5-measurement.json", "outputs/fu-signals.json", "outputs/layouts-result.json"):
        log(f"  {fn} base={sha(bl/fn)} head={sha(hl/fn)} identical={sha(bl/fn)==sha(hl/fn)}")
        need(sha(bl/fn) == sha(hl/fn), "A4 " + fn)

    log("=== A5 render_fixtures --check base vs head, and clean image render ===")
    rb = off([PY, "-B", "src/render_fixtures.py", "--check"], bl); rh = off([PY, "-B", "src/render_fixtures.py", "--check"], hl)
    log(f"base rc={rb.returncode} {rb.stdout.strip()!r}"); log(f"head rc={rh.returncode} {rh.stdout.strip()!r}")
    need(rb.returncode == 0 and rh.returncode == 0 and rb.stdout == rh.stdout, "A5 check")
    wb = off([PY, "-B", "src/render_fixtures.py"], bl); wh = off([PY, "-B", "src/render_fixtures.py"], hl)
    log(f"default write base rc={wb.returncode} stdout={wb.stdout.strip()!r}")
    log(f"default write head rc={wh.returncode} stdout={wh.stdout.strip()!r}")
    man = json.loads((hl/"fixtures/manifest.json").read_text())
    same = sum(1 for e in man["images"] if sha(bl/"fixtures/images"/(e["invoice_id"]+".png")) == sha(hl/"fixtures/images"/(e["invoice_id"]+".png")) == e["image_sha256"])
    log(f"clean images identical to base and to fixtures/manifest.json: {same}/32")
    norm = lambda t, d: t.replace(str(d), "<EXPORT>")
    log(f"default write stdout identical after export-path normalization: {norm(wb.stdout, bl) == norm(wh.stdout, hl)}; manifest head={sha(hl/'fixtures/manifest.json')}")
    need(same == 32 and wb.returncode == wh.returncode == 0 and norm(wb.stdout, bl) == norm(wh.stdout, hl), "A5 write")
    need(sha(bl/"fixtures/manifest.json") == sha(hl/"fixtures/manifest.json"), "A5 manifest")

    log("=== A6 LAY-7 --check and --check-disk ===")
    r = off([PY, "-B", "src/render_lay7_images.py", "--check"], hl); log(f"--check rc={r.returncode} {r.stdout.strip()!r}")
    need(r.returncode == 0 and "match=96" in r.stdout and "two_renders_identical=yes" in r.stdout, "A6 check")
    w = off([PY, "-B", "src/render_lay7_images.py"], hl)
    r = off([PY, "-B", "src/render_lay7_images.py", "--check-disk"], hl); log(f"default write rc={w.returncode}; --check-disk rc={r.returncode} {r.stdout.strip()!r}")
    need(r.returncode == 0 and "match=96" in r.stdout, "A6 check-disk")

    log("=== A7 unittest discover ===")
    rb = off([PY, "-B", "-m", "unittest", "discover", "-s", "tests"], bl)
    rh = off([PY, "-B", "-m", "unittest", "discover", "-s", "tests", "-v"], hl)
    log(f"base rc={rb.returncode} {rb.stderr.strip().splitlines()[-3:]}")
    tl = [l for l in rh.stderr.splitlines() if "test_lay7_images" in l]
    ok = sum(1 for l in tl if l.rstrip().endswith("ok"))
    log(f"head rc={rh.returncode} {rh.stderr.strip().splitlines()[-3:]}")
    log(f"head test_lay7_images lines={len(tl)} ok={ok}")
    need(rb.returncode == 0 and rh.returncode == 0 and len(tl) == ok and ok > 0, "A7")
    ci = (H/".github/workflows/ci.yml").read_text()
    log(f"ci.yml contains lab-03-checks: {'lab-03-checks' in ci}; contains 'unittest discover': {'unittest discover' in ci}")

    log("=== A8 runner no key ===")
    for mode in ("clean", "lay7"):
        o = T/f"nokey_{mode}"
        r = off([PY, "-B", "src/run_scope_b_ocr.py", "--image-set", mode, "--out-dir", str(o)], hl)
        log(f"mode={mode} rc={r.returncode} out_dir_exists={o.exists()} stderr={r.stderr.strip()!r}")
        need(r.returncode == 2 and not o.exists(), "A8 " + mode)

    log("=== A9 first commit ===")
    first = subprocess.check_output(["git", "-C", str(WT), "rev-list", "--reverse", f"{BASE}..{HEAD}"], text=True).split()[0]
    parent = subprocess.check_output(["git", "-C", str(WT), "rev-parse", first + "^"], text=True).strip()
    names = subprocess.check_output(["git", "-C", str(WT), "show", "--name-status", "--format=", first], text=True).strip()
    log(f"first={first} parent={parent} files:\n{names}")
    need(parent == BASE and names.startswith("A\t") and len(names.splitlines()) == 1, "A9")

    log("=== A10 protected files ===")
    allowed = {"lab-03-invoice-processing/README.md", "lab-03-invoice-processing/src/gemini_client.py",
               "lab-03-invoice-processing/src/render_fixtures.py", "lab-03-invoice-processing/src/run_scope_b_ocr.py"}
    prot, diffs = [], []
    tracked = set(subprocess.check_output(["git", "-C", str(WT), "ls-tree", "-r", "--name-only", BASE], text=True).splitlines())
    for p in sorted(x for x in B.rglob("*") if x.is_file()):
        rel = p.relative_to(B).as_posix()
        if rel not in tracked: continue
        if rel in allowed: continue
        hb = sha(p); hh = sha(H/rel) if (H/rel).exists() else "MISSING"
        prot.append(f"{hb}  {rel}"); 
        if hb != hh: diffs.append(rel)
    (OUT/"protected-sha256.txt").write_text("\n".join(prot) + "\n")
    log(f"protected files checked={len(prot)} changed={len(diffs)} {diffs}")
    need(not diffs, "A10")

    log("=== A11 default behavior of edited src files ===")
    # gemini_client: valid ledger behavior base vs head
    probe = r'''
import sys, json, os, tempfile
from pathlib import Path
sys.path.insert(0, "src")
import gemini_client
out = {}
with tempfile.TemporaryDirectory() as t:
    led = Path(t)/"l.jsonl"
    rows = [{"event":"call","ok":True,"estimated_usd":0.01,"input_tokens":5,"cached_tokens":0,"output_tokens":7},
            {"event":"cap_stop","estimated_usd":0.0}]
    led.write_text("".join(json.dumps(x)+"\n" for x in rows))
    os.environ["GEMINI_API_KEY"] = "TEST_PLANTED_PROBE_KEY"
    c = gemini_client.GeminiClient(led, cap_usd=25.0, transport=lambda *a: (200, {"modelVersion":"gemini-helium","candidates":[{"content":{"parts":[{"text":"INVOICE\n"}]}}]}))
    out["spent"] = c.spent()
    out["summary"] = gemini_client.ledger_summary(led)
    res = c.generate(gemini_client.build_ocr_body(b"\x89PNG\r\n\x1a\n"), "INV-001")
    out["ok"] = res["ok"]; out["text"] = res["text"]; out["response_model"] = res["response_model"]
    c2 = gemini_client.GeminiClient(led, cap_usd=0.011, transport=lambda *a: (200, {}))
    r2 = c2.generate(gemini_client.build_ocr_body(b"\x89PNG\r\n\x1a\n"), "INV-002")
    out["cap_stopped"] = r2["cap_stopped"]
    out["ledger_after"] = [json.loads(x) for x in led.read_text().splitlines()]
    for x in out["ledger_after"]: x.pop("ts", None); x.pop("latency_s", None)
print(json.dumps(out, sort_keys=True))
'''
    pb = off([PY, "-B", "-c", probe], bl); ph = off([PY, "-B", "-c", probe], hl)
    log(f"gemini_client valid-ledger probe base rc={pb.returncode} head rc={ph.returncode} identical={pb.stdout == ph.stdout}")
    log(f"  head probe: {ph.stdout.strip()[:600]}")
    need(pb.returncode == 0 and ph.returncode == 0 and pb.stdout == ph.stdout, "A11 client")
    # run_scope_b_ocr default clean mode, mocked? no key path compared above; compare --help and no-key output
    hb_ = off([PY, "-B", "src/run_scope_b_ocr.py"], bl); hh_ = off([PY, "-B", "src/run_scope_b_ocr.py"], hl)
    log(f"runner default no key base rc={hb_.returncode} stderr={hb_.stderr.strip()!r}; head rc={hh_.returncode} stderr={hh_.stderr.strip()!r}")
    need(hb_.returncode == hh_.returncode == 2 and hb_.stderr == hh_.stderr, "A11 runner")
    rb2 = off([PY, "-B", "src/render_fixtures.py"], bl)  # already written above, rerun ok
    log(f"render_fixtures default rerun base rc={rb2.returncode}")

    log("=== A12 README ===")
    rb_ = (bl/"README.md").read_text().splitlines(True); rh_ = (hl/"README.md").read_text().splitlines(True)
    log(f"base lines={len(rb_)} head lines={len(rh_)} first157_identical={rh_[:157]==rb_} removed_lines={sum(1 for x in __import__('difflib').ndiff(rb_, rh_) if x.startswith('- '))}")
    need(len(rb_) == 157 and rh_[:157] == rb_, "A12")

    log("=== A13 ground truth scan and audit hook ===")
    hits = [p.name for p in sorted((hl/"src").glob("*.py")) if "ground-truth" in p.read_text() or "ground_truth" in p.read_text()]
    log(f"src/*.py ground-truth hits={len(hits)}")
    r = off([PY, "-B", "-m", "unittest", "-v", "tests.test_lay7_images.TestLay7RunnerCompareAndAudit.test_audit_hook_no_ground_truth_and_no_socket_connect"], hl)
    log(f"audit hook test rc={r.returncode} {r.stderr.strip().splitlines()[-1]}")
    need(not hits and r.returncode == 0, "A13")

    # default-behavior mocked clean run head vs base: use a subprocess-level comparison with a planted key is not possible without transport.
    (OUT/"offline-acceptance.txt").write_text("\n".join(acc) + "\n")

    # ---------------- can-fail ----------------
    cf = []
    def c(s):
        print(s, flush=True); cf.append(s)
    lab = hl
    c("=== CF14(a) planted wrong OCR text ===")
    rc_ = T/"real_copy"; shutil.copytree(SEAT/"real-run-out", rc_)
    rj = rc_/"lay7-result.json"; rd = json.loads(rj.read_text())
    for it in rd["items"]:
        it["ocr_text_file"] = str(rc_/"ocr"/(it["image_id"]+".txt"))
    rj.write_text(json.dumps(rd, indent=2) + "\n")
    wt_ = rc_/"ocr"/"INV-001__rotated.txt"; wt_.write_text("CORRUPTED INVOICE TEXT\n")
    c(f"copied run dir; rewrote ocr_text_file paths to the copy; planted wrong text in {wt_.name}")
    r = off([PY, "-B", "tests/compare_lay7_images.py", "--run-dir", str(rc_), "--ledger", str(SEAT/"real-run-ledger.jsonl"), "--out", str(T/"cf14a.json")], lab)
    m = json.loads((T/"cf14a.json").read_text())
    c(f"rc={r.returncode} overall_exact={m['overall']['transcript_exact']['count']}/96 rotated_exact={m['per_variant']['rotated']['transcript_exact']['count']}/32 mismatch={m['overall']['transcript_mismatch_image_ids']}")
    need(m['overall']['transcript_exact']['count'] == 95 and "INV-001__rotated" in m['overall']['transcript_mismatch_image_ids'], "CF14a")

    c("=== CF14(b) cap below one call ===")
    o = T/"cf14b"
    r = off([PY, "-B", "src/run_scope_b_ocr.py", "--image-set", "lay7", "--cap-usd", "0.01", "--out-dir", str(o), "--ledger", str(o/"ledger.jsonl")], lab, {"GEMINI_API_KEY": "TEST_PLANTED_KEY_14B"})
    d = json.loads((o/"lay7-result.json").read_text())
    c(f"rc={r.returncode} calls={d['summary']['calls']} stopped={d['stopped']}")
    need(d['summary']['calls'] == 0 and d['stopped']['reason'] == "cap_stop", "CF14b")

    c("=== CF14(c) planted ground truth read in LAY-7 renderer ===")
    s = T/"cf14c"; shutil.copytree(lab, s)
    p = s/"src/render_lay7_images.py"; t = p.read_text()
    anchor = "    files = _list_invoice_files(lab_root)\n"
    assert t.count(anchor) >= 1
    t2 = t.replace(anchor, "    (lab_root / 'tests' / ('ground-' + 'truth.json')).read_bytes()\n" + anchor, 1)
    p.write_text(t2)
    r0 = off([PY, "-B", "-m", "unittest", "tests.test_lay7_images.TestLay7RunnerCompareAndAudit.test_audit_hook_no_ground_truth_and_no_socket_connect"], lab)
    r1 = off([PY, "-B", "-m", "unittest", "tests.test_lay7_images.TestLay7RunnerCompareAndAudit.test_audit_hook_no_ground_truth_and_no_socket_connect"], s)
    scan = [x.name for x in (s/"src").glob("*.py") if "ground-truth" in x.read_text() or "ground_truth" in x.read_text()]
    c(f"unmodified head audit test rc={r0.returncode}; with planted read rc={r1.returncode}; static scan hits on planted copy={scan}")
    c("planted audit test tail: " + " | ".join(r1.stderr.strip().splitlines()[-4:]))
    need(r0.returncode == 0 and r1.returncode != 0 and "forbidden ground-truth open" in r1.stderr, "CF14c")

    c("=== CF14(d) changed seed ===")
    r = off([PY, "-B", "src/render_lay7_images.py", "--seed", "999999", "--check"], lab)
    c(f"rc={r.returncode} {r.stdout.strip().splitlines()[-1]!r} match_line={r.stdout.strip().splitlines()[0][:80]!r}")
    need(r.returncode != 0, "CF14d")

    c("=== CF15 (F1) ===")
    f1 = r'''
import sys, json, os, tempfile
from pathlib import Path
sys.path.insert(0, "src")
import gemini_client
n = [0]
def boom(*a, **k):
    n[0] += 1
    return 200, {}
os.environ["GEMINI_API_KEY"] = "TEST_PLANTED_KEY_F1"
body = gemini_client.build_ocr_body(b"\x89PNG\r\n\x1a\n")
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    li = t/"intact.jsonl"
    li.write_text("".join(json.dumps({"event":"call","estimated_usd":1.0})+"\n" for _ in range(25)))
    r = gemini_client.GeminiClient(li, cap_usd=25.0, transport=boom).generate(body, "INV-001")
    print(f"intact 25x$1 cap 25: cap_stopped={r['cap_stopped']} calls={n[0]}")
    cases = {"malformed_json": b"{not json\n", "invalid_utf8": b"\xff\xfe\x00\n", "non_dict": b"[1,2,3]\n",
             "missing_usd": b'{"event":"call"}\n', "string_usd": b'{"event":"call","estimated_usd":"1.0"}\n',
             "bool_usd": b'{"event":"call","estimated_usd":true}\n', "negative_usd": b'{"event":"call","estimated_usd":-1.0}\n',
             "nan_usd": b'{"event":"call","estimated_usd":NaN}\n', "inf_usd": b'{"event":"call","estimated_usd":Infinity}\n',
             "huge_int_usd": b'{"event":"call","estimated_usd":' + b"9"*400 + b'}\n', "truncated_no_lf": b'{"event":"call","ok":'}
    bad = 0
    for k, raw in cases.items():
        p = t/f"{k}.jsonl"; p.write_bytes(raw)
        try:
            r = gemini_client.GeminiClient(p, cap_usd=25.0, transport=boom).generate(body, "INV-001")
            okflag = r["ok"] is False and r.get("ledger_damaged") is True and n[0] == 0
            print(f"damaged {k}: ok={r['ok']} ledger_damaged={r.get('ledger_damaged')} calls={n[0]} refused_ok={okflag}")
        except Exception as e:
            okflag = False; print(f"damaged {k}: RAISED {type(e).__name__}")
        bad += 0 if okflag else 1
    absent = gemini_client.GeminiClient(t/"absent.jsonl").spent()
    print(f"absent ledger spent={absent}")
print("F1_BAD", bad)
'''
    r = off([PY, "-B", "-c", f1], lab)
    c(r.stdout.strip()); c(r.stderr.strip()[-500:] if r.returncode else "")
    need(r.returncode == 0 and "F1_BAD 0" in r.stdout and "cap_stopped=True calls=0" in r.stdout, "CF15")

    c("=== CF16 (F2) ===")
    f2 = r'''
import sys, json, os, tempfile
from pathlib import Path
sys.path.insert(0, "src")
import gemini_client
K = "TEST_PLANTED_KEY_F2_ECHO"
os.environ["GEMINI_API_KEY"] = K
body = gemini_client.build_ocr_body(b"\x89PNG\r\n\x1a\n")
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    lm = t/"mm.jsonl"
    rm = gemini_client.GeminiClient(lm, cap_usd=25.0, transport=lambda *a: (200, {"modelVersion": "bad-"+K, "candidates":[{"content":{"parts":[{"text":"ok"}]}}]})).generate(body, "INV-001")
    print(f"mismatch: model_mismatch={rm['model_mismatch']} key_in_result={K in json.dumps(rm)} key_in_ledger={K in lm.read_text()}")
    lo = t/"ok.jsonl"
    ro = gemini_client.GeminiClient(lo, cap_usd=25.0, transport=lambda *a: (200, {"modelVersion": "gemini-helium", "candidates":[{"content":{"parts":[{"text":"INVOICE "+K}]}}]})).generate(body, "INV-001")
    print(f"success: ok={ro['ok']} key_in_result={K in json.dumps(ro)} key_in_ledger={K in lo.read_text()}")
'''
    r = off([PY, "-B", "-c", f2], lab)
    c(r.stdout.strip())
    need(r.returncode == 0 and r.stdout.count("key_in_result=False key_in_ledger=False") == 2, "CF16")

    c("=== CF17 (F3) remove runner image sha256 guard ===")
    s = T/"cf17"; shutil.copytree(lab, s)
    p = s/"src/run_scope_b_ocr.py"; t = p.read_text()
    cnt = t.count("actual_sha != expected_sha")
    p.write_text(t.replace("actual_sha != expected_sha", "False"))
    tests = ["tests.test_lay7_images.TestF3AndF4ImageIntegrityGuards.test_f3_clean_mode_flipped_byte_exits_2_zero_calls",
             "tests.test_lay7_images.TestF3AndF4ImageIntegrityGuards.test_f3_lay7_mode_flipped_byte_exits_2_zero_calls"]
    r0 = off([PY, "-B", "-m", "unittest"] + tests, lab)
    r1 = off([PY, "-B", "-m", "unittest"] + tests, s)
    c(f"guard comparisons replaced={cnt}; unmodified head F3 tests rc={r0.returncode} {r0.stderr.strip().splitlines()[-1]}; guard removed rc={r1.returncode} {r1.stderr.strip().splitlines()[-1]}")
    need(cnt >= 2 and r0.returncode == 0 and r1.returncode != 0 and "FAILED" in r1.stderr and "ERROR" not in r1.stderr, "CF17")

    c("=== CF18 (F4) ===")
    s = T/"cf18"; shutil.copytree(lab, s)
    off([PY, "-B", "src/render_fixtures.py"], s)
    png = s/"fixtures/images/INV-005.png"; orig = png.read_bytes()
    b = bytearray(orig); b[-1] ^= 0xFF; png.write_bytes(bytes(b))
    a1 = off([PY, "-B", "src/render_fixtures.py", "--check-disk"], s); a2 = off([PY, "-B", "src/render_fixtures.py", "--check"], s)
    png.write_bytes(orig[:10]); a3 = off([PY, "-B", "src/render_fixtures.py", "--check-disk"], s)
    png.unlink(); a4 = off([PY, "-B", "src/render_fixtures.py", "--check-disk"], s)
    c(f"flipped byte: --check-disk rc={a1.returncode}, --check rc={a2.returncode}; truncated: --check-disk rc={a3.returncode}; missing: --check-disk rc={a4.returncode}")
    need(a1.returncode != 0 and a2.returncode == 0 and a3.returncode != 0 and a4.returncode != 0, "CF18")
    (OUT/"can-fail-proofs.txt").write_text("\n".join(cf) + "\n")

print("FAILURES:", fails)
