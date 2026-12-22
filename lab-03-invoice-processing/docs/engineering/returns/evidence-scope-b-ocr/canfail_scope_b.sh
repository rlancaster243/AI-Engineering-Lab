#!/bin/bash
# L03-SCOPE-B-OCR can-fail proofs in scratch copies. usage: canfail_scope_b.sh <head> <scratch> <real-run-dir>
set -u
HEAD=$1; X=$(realpath -m "$2"); R=$(realpath "$3"); W=/workspace/swarm/wt/gemini/lab03-scope-b-ocr
L=lab-03-invoice-processing
export PYTHONDONTWRITEBYTECODE=1
rm -rf "$X"; mkdir -p "$X"
for c in a b c d g; do mkdir -p "$X/$c"; git -C $W archive "$HEAD" | tar -x -C "$X/$c"; done
echo "scratch copies: git archive $HEAD | tar -x ; head $(git -C $W rev-parse $HEAD)"
echo "real run outputs copied from $R (ledger, result, OCR texts). No key is set for any command (env -u GEMINI_API_KEY)."

echo; echo "== (a) plant a wrong OCR text for one invoice: compare reports the mismatch (RED) =="
cd "$X/a/$L"; mkdir -p fixtures/images/scope-b/ocr
cp "$R/scope-b-result.json" fixtures/images/scope-b/; cp "$R"/ocr/*.txt fixtures/images/scope-b/ocr/; cp "$R/ledger-try1.jsonl" fixtures/images/scope-b/ledger.jsonl
echo "\$ env -u GEMINI_API_KEY python3 -B tests/compare_scope_b_ocr.py --ledger fixtures/images/scope-b/ledger.jsonl   (unmodified real run copy, control)"
env -u GEMINI_API_KEY python3 -B tests/compare_scope_b_ocr.py --ledger fixtures/images/scope-b/ledger.jsonl; echo "exit=$?"
echo "plant: change 'Total: 97.20' to 'Total: 97.21' in fixtures/images/scope-b/ocr/INV-001.txt"
sed -i 's/^Total: 97.20$/Total: 97.21/' fixtures/images/scope-b/ocr/INV-001.txt
grep -n "^Total" fixtures/images/scope-b/ocr/INV-001.txt
echo "\$ env -u GEMINI_API_KEY python3 -B tests/compare_scope_b_ocr.py --ledger fixtures/images/scope-b/ledger.jsonl"
env -u GEMINI_API_KEY python3 -B tests/compare_scope_b_ocr.py --ledger fixtures/images/scope-b/ledger.jsonl; echo "exit=$?"

echo; echo "== (b) cap below one call: run stops with 0 calls =="
cd "$X/b/$L"; python3 -B src/render_fixtures.py > /dev/null
cat > "$X/b/cap_probe.py" <<'PY'
import sys, os, io, contextlib
from pathlib import Path
from unittest import mock
lab = Path(sys.argv[1]); sys.path.insert(0, str(lab / "src"))
import run_scope_b_ocr
calls = [0]
def transport(url, body, headers):
    calls[0] += 1
    return 200, {"modelVersion": "gemini-helium", "candidates": [{"content": {"parts": [{"text": "x"}]}}], "usageMetadata": {}}
out = lab / "fixtures/images/scope-b-cap"
led = lab / "fixtures/images/scope-b-cap/ledger.jsonl"
with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-test-key-not-real"}, clear=True):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = run_scope_b_ocr.run(lab, out_dir=out, ledger=led, cap_usd=0.001, transport=transport)
print("runner exit:", code)
print("summary:", buf.getvalue().strip())
print("transport calls:", calls[0])
import json
rows = [json.loads(l) for l in led.read_text().splitlines()] if led.exists() else []
print("ledger lines:", len(rows), "events:", [r["event"] for r in rows])
res = json.loads((out / "scope-b-result.json").read_text())
print("stopped:", res.get("stopped"))
PY
echo "\$ python3 -B $X/b/cap_probe.py $X/b/$L   (cap_usd=0.001, below the 0.05 next-call estimate, mocked transport, fake key)"
python3 -B "$X/b/cap_probe.py" "$X/b/$L"

echo; echo "== (c) add a ground truth read to the new runner: scan or audit test fails (RED) =="
cd "$X/c/$L"
printf '\n_PLANTED = "tests/ground-truth.json"\n' >> src/run_scope_b_ocr.py
echo "planted line: _PLANTED = \"tests/ground-truth.json\" appended to src/run_scope_b_ocr.py"
echo "\$ env -u GEMINI_API_KEY python3 -B -m unittest $L/tests/test_scope_b_ocr.py  (from repo root)"
cd "$X/c"; env -u GEMINI_API_KEY python3 -B -m unittest $L/tests/test_scope_b_ocr.py > "$X/c-t.txt" 2>&1; rc=$?; grep -E "^(FAIL|ERROR):|^(Ran|OK|FAILED)" "$X/c-t.txt"; echo "exit=$rc"
echo "\$ env -u GEMINI_API_KEY python3 -B -m unittest discover -s $L/tests"
env -u GEMINI_API_KEY python3 -B -m unittest discover -s $L/tests > "$X/c-d.txt" 2>&1; rc=$?; grep -E "^(FAIL|ERROR):|^(Ran|OK|FAILED)" "$X/c-d.txt"; echo "exit=$rc"
echo "WP-6 scan_src findings:"; (cd $L && python3 -B -c "
import sys; sys.path.insert(0,'tests'); import test_wp6_hardening as t; from pathlib import Path; print(t.scan_src(Path('src')))")

echo; echo "== (c2) runtime read of the ground truth file added to the runner: audit hook test fails (RED) =="
cd "$X/d/$L"
python3 - <<'PY'
from pathlib import Path
p = Path("src/run_scope_b_ocr.py"); s = p.read_text()
needle = "    ocr_dir = target_out_dir / \"ocr\"\n"
assert needle in s
s = s.replace(needle, needle + "    (lab_path / \"tests\" / (\"ground\" + \"-truth.json\")).read_bytes()\n", 1)
p.write_text(s)
PY
echo "planted: a runtime read of tests/<ground-truth file> inside run(), built from two strings so the text scan does not see it"
grep -n 'ground' src/run_scope_b_ocr.py
cd "$X/d"; env -u GEMINI_API_KEY python3 -B -m unittest $L/tests/test_scope_b_ocr.py > "$X/d-t.txt" 2>&1; rc=$?; grep -E "^(FAIL|ERROR):|^(Ran|OK|FAILED)" "$X/d-t.txt"; echo "exit=$rc"

echo; echo "== (d) change one byte of a fixture image: manifest check fails (RED) =="
cd "$X/g/$L"; python3 -B src/render_fixtures.py > /dev/null
echo "\$ python3 -B src/render_fixtures.py --check   (control)"; python3 -B src/render_fixtures.py --check
python3 - <<'PY'
from pathlib import Path
p = Path("fixtures/images/INV-005.png"); b = bytearray(p.read_bytes()); b[-1] ^= 0x01; p.write_bytes(bytes(b))
PY
echo "plant: flipped the last bit of the last byte of fixtures/images/INV-005.png"
echo "\$ python3 -B src/render_fixtures.py --check"; python3 -B src/render_fixtures.py --check; echo "exit=$?"
cat > "$X/g/runner_probe.py" <<'PY'
import sys, os, io, contextlib
from pathlib import Path
from unittest import mock
lab = Path(sys.argv[1]); sys.path.insert(0, str(lab / "src"))
import run_scope_b_ocr
calls = [0]
def transport(url, body, headers):
    calls[0] += 1
    return 500, {}
out = lab / "fixtures/images/scope-b-d"
with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-test-key-not-real"}, clear=True):
    err = io.StringIO()
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        code = run_scope_b_ocr.run(lab, out_dir=out, transport=transport)
print("runner exit:", code, "stderr:", err.getvalue().strip())
print("transport calls:", calls[0], "output dir exists:", out.exists())
PY
echo "\$ python3 -B $X/g/runner_probe.py $X/g/$L   (runner must refuse before any call)"
python3 -B "$X/g/runner_probe.py" "$X/g/$L"

echo; echo "== GREEN control: unmodified head tests =="
cd "$X/b"; env -u GEMINI_API_KEY python3 -B -m unittest $L/tests/test_scope_b_ocr.py 2>&1 | grep -E '^(Ran|OK|FAILED)'
