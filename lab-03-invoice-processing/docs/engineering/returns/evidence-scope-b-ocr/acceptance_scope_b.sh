#!/bin/bash
# L03-SCOPE-B-OCR offline acceptance on clean git archive exports. usage: acceptance_scope_b.sh <head> <scratch>
set -u
HEAD=$1; X=$(realpath -m "$2"); W=/workspace/swarm/wt/gemini/lab03-scope-b-ocr; B=03de110dfcf384999ebe3354efaf06bb2004f3a2
L=lab-03-invoice-processing
rm -rf "$X"; mkdir -p "$X/head" "$X/base"
git -C $W archive "$HEAD" | tar -x -C "$X/head"
git -C $W archive "$B" | tar -x -C "$X/base"
echo "clean export: git archive $HEAD | tar -x -C $X/head ; head $(git -C $W rev-parse $HEAD)"
echo "base export: git archive $B"
echo "GEMINI_API_KEY is unset for every command below (env -u GEMINI_API_KEY). Network namespace: unshare -rn."
export PYTHONDONTWRITEBYTECODE=1
N="env -u GEMINI_API_KEY unshare -rn"
run() { echo; echo "\$ $*"; "$@" 2>&1; echo "exit=$?"; }
echo; echo "== base discover =="
(cd "$X/base" && $N python3 -B -m unittest discover -s $L/tests 2>&1 | grep -E '^(Ran|OK|FAILED)')
cd "$X/head"
echo; echo "== A1 WP-1 checker =="
run $N python3 -B $L/tests/check_corpus.py
echo; echo "== A2 WP-2 and WP-3 =="
cp "$X/base/$L/outputs/extracted.json" $X/extracted.base
cp "$X/base/$L/outputs/routed.json" $X/routed.base
run $N python3 -B $L/src/run_pipeline.py
cmp $L/outputs/extracted.json $X/extracted.base && echo "extracted.json byte-identical to base: yes" || echo "extracted.json byte-identical to base: NO"
run $N python3 -B $L/src/run_validation.py
cmp $L/outputs/routed.json $X/routed.base && echo "routed.json byte-identical to base: yes" || echo "routed.json byte-identical to base: NO"
sha256sum $L/outputs/extracted.json $L/outputs/routed.json
echo; echo "== A3 WP-4 =="
cp "$X/base/$L/outputs/wp4-result.json" $X/wp4.base
run $N python3 -B $L/src/run_wp4.py
cmp $L/outputs/wp4-result.json $X/wp4.base && echo "wp4-result.json byte-identical to base: yes" || echo "wp4-result.json byte-identical to base: NO"
sha256sum $L/outputs/wp4-result.json
run $N python3 -B $L/tests/compare_wp4.py
echo; echo "== A4 WP-5, FU signals, layouts =="
cp "$X/base/$L/outputs/wp5-measurement.json" $X/wp5.base
run $N python3 -B $L/tests/measure_wp5.py
cmp $L/outputs/wp5-measurement.json $X/wp5.base && echo "wp5-measurement.json byte-identical to base: yes" || echo "wp5-measurement.json byte-identical to base: NO"
sha256sum $L/outputs/wp5-measurement.json
run $N python3 -B $L/tests/measure_fu_signals.py --out $X/fu-head.json
(cd "$X/base" && $N python3 -B $L/tests/measure_fu_signals.py --out $X/fu-base.json >/dev/null; echo "base measure_fu_signals exit=$?")
cmp $X/fu-head.json $X/fu-base.json && echo "fu-signals regenerated head equals base: yes" || echo "fu-signals regenerated differ"
sha256sum $X/fu-head.json $X/fu-base.json $L/outputs/fu-signals.json
cp $L/outputs/layouts-result.json $X/lr.committed
run $N python3 -B $L/tests/run_layouts.py
cmp $L/outputs/layouts-result.json $X/lr.committed && echo "regenerated layouts-result.json equals committed: yes" || echo "NO"
sha256sum $L/outputs/layouts-result.json
run $N python3 -B $L/tests/compare_layouts.py
echo; echo "== A5 render_fixtures --check =="
run $N python3 -B $L/src/render_fixtures.py --check
echo; echo "== A6 tests =="
for t in test_check_corpus test_wp2_pipeline test_wp3_validation test_wp4_ocr test_wp5_measurement test_wp6_hardening test_fu_signals test_layouts test_layouts_fu test_scope_b_ocr; do
  echo "\$ $N python3 -B -m unittest $L/tests/$t.py"; $N python3 -B -m unittest $L/tests/$t.py > $X/t.txt 2>&1; rc=$?; grep -E '^(Ran|OK|FAILED)' $X/t.txt; echo "exit=$rc"
done
echo "\$ $N python3 -B -m unittest -v $L/tests/test_scope_b_ocr.py"
$N python3 -B -m unittest -v $L/tests/test_scope_b_ocr.py 2>&1 | grep -E " \.\.\. |^(Ran|OK|FAILED)"
run $N python3 -B -m unittest discover -s $L/tests
echo "from lab folder:"; (cd $L && $N python3 -B -m unittest discover -s tests 2>&1 | grep -E '^(Ran|OK|FAILED)')
echo "unittest discover verbose, as lab-03-checks runs it, test_scope_b_ocr lines:"
$N python3 -B -m unittest discover -s $L/tests -v 2>&1 | grep -c 'test_scope_b_ocr' | sed 's/^/test_scope_b_ocr lines: /'
echo; echo "== A6b network audit: unittest discover with an audit hook that counts socket events =="
mkdir -p $X/netaudit
cat > $X/netaudit/sitecustomize.py <<'PY'
import sys, os
LOG = os.environ.get("NETAUDIT_LOG")
def hook(ev, args):
    if ev.startswith("socket.") or ev in ("urllib.Request", "http.client.connect"):
        with open(LOG, "a") as f:
            f.write(ev + "\n")
sys.addaudithook(hook)
PY
: > $X/netaudit/log.txt
echo "\$ PYTHONPATH=$X/netaudit NETAUDIT_LOG=$X/netaudit/log.txt env -u GEMINI_API_KEY python3 -B -m unittest discover -s $L/tests"
PYTHONPATH=$X/netaudit NETAUDIT_LOG=$X/netaudit/log.txt env -u GEMINI_API_KEY python3 -B -m unittest discover -s $L/tests > $X/netaudit/out.txt 2>&1; echo "exit=$?"
grep -E '^(Ran|OK|FAILED)' $X/netaudit/out.txt
echo "socket/network audit events during discover: $(wc -l < $X/netaudit/log.txt)"
# control: the hook records a socket when one is made
: > $X/netaudit/ctl.txt
PYTHONPATH=$X/netaudit NETAUDIT_LOG=$X/netaudit/ctl.txt python3 -B -c "import socket; s=socket.socket(); s.close()"
echo "control (socket created on purpose) events: $(wc -l < $X/netaudit/ctl.txt)"
echo; echo "== A6c runner with no key exits 2 and writes nothing =="
echo "\$ env -u GEMINI_API_KEY python3 -B $L/src/run_scope_b_ocr.py --out-dir $X/nokey-out"; env -u GEMINI_API_KEY python3 -B $L/src/run_scope_b_ocr.py --out-dir $X/nokey-out; echo "exit=$?"
[ -e $X/nokey-out ] && echo "nokey-out exists: YES" || echo "nokey-out exists: no"
[ -e $L/fixtures/images/scope-b ] && echo "default scope-b dir exists: YES" || echo "default scope-b dir exists: no"
echo; echo "== A8 first commit after base =="
FIRST=$(git -C $W rev-list --reverse $B..$HEAD | head -1); echo "first commit: $FIRST parent $(git -C $W rev-parse $FIRST^)"
git -C $W show --name-status --format= $FIRST
echo "commit list:"; git -C $W log --format='%H %ad %s' --date=iso $B..$HEAD
echo; echo "== A9 protected files sha256 base vs head =="
git -C $W ls-tree -r --name-only $B | while read p; do
  bs=$(git -C $W show "$B:$p" | sha256sum | cut -c1-64); hs=$(git -C $W show "$HEAD:$p" 2>/dev/null | sha256sum | cut -c1-64)
  if [ "$p" = "$L/README.md" ]; then st=EDITED_ALLOWED; elif [ "$bs" = "$hs" ]; then st=same; else st=DIFFERENT; fi
  echo "$p base=$bs head=$hs $st"
done > $X/protected.txt
echo "base files checked: $(wc -l < $X/protected.txt); different: $(grep -c DIFFERENT $X/protected.txt); edited allowed: $(grep -c EDITED_ALLOWED $X/protected.txt)"
grep -E "DIFFERENT|EDITED_ALLOWED" $X/protected.txt
echo "key protected files:"
grep -E "\.github/workflows/ci.yml|^README.md|fixtures/manifest.json|layouts/ground-truth.json|outputs/|\.gitignore|src/(ocr_adapter|run_wp4|extractor|layout_adapter)\.py|tests/ocr_contract.py|returns/RT-" $X/protected.txt
echo "earlier returns RT-1 to RT-9:"; for i in 1 2 3 4 5 6 7 8 9; do git -C $W diff --quiet $B $HEAD -- $L/docs/engineering/returns/RT-$i-* && echo "RT-$i unchanged" || echo "RT-$i CHANGED"; done
echo "layout fixtures count: $(git -C $W ls-tree -r --name-only $HEAD $L/fixtures/layouts | wc -l)"
echo "git diff --name-status $B $HEAD:"; git -C $W diff --name-status $B $HEAD
echo "numstat:"; git -C $W diff --numstat $B $HEAD
echo; echo "== A10 README lines =="
git -C $W diff $B $HEAD --numstat -- $L/README.md
cmp <(head -139 "$X/head/$L/README.md") <(head -139 "$X/base/$L/README.md") && echo "README first 139 lines equal base: yes" || echo "README first 139 lines equal base: NO"
echo "base README lines: $(wc -l < $X/base/$L/README.md) head README lines: $(wc -l < $L/README.md)"
echo "appended lines:"; sed -n '140,$p' $L/README.md
git -C $W diff $B $HEAD -- $L/README.md | grep -E '^-' | grep -v '^---' | wc -l | sed 's/^/removed lines: /'
echo; echo "== A11 ground truth scan and runtime audit =="
for f in src/gemini_client.py src/gemini_ocr_adapter.py src/run_scope_b_ocr.py; do echo "$f ground-truth/ground_truth mentions: $(grep -ci 'ground.truth' $L/$f)"; done
echo "WP-6 scan_src findings: $(cd $L && python3 -B -c "
import sys; sys.path.insert(0,'tests'); import test_wp6_hardening as t; from pathlib import Path; print(t.scan_src(Path('src')))")"
mkdir -p $X/audit
cat > $X/audit/audit_runner.py <<'PY'
import sys, os, io, json, base64, contextlib, tempfile, shutil
from pathlib import Path
from unittest import mock
root = Path(sys.argv[1]); L = root / "lab-03-invoice-processing"
sys.path.insert(0, str(L / "src"))
import render_fixtures, run_scope_b_ocr
tmp = Path(tempfile.mkdtemp())
lab = tmp / "lab"
shutil.copytree(L / "corpus", lab / "corpus"); shutil.copytree(L / "tests", lab / "tests")
(lab / "fixtures").mkdir(); shutil.copy2(L / "fixtures/manifest.json", lab / "fixtures/manifest.json")
with contextlib.redirect_stdout(io.StringIO()):
    render_fixtures.render_all(lab, lab / "fixtures/images")
texts = {p.stem: p.read_text() for p in (lab / "corpus/invoices").glob("INV-*.txt")}
imgs = {p.stem: p.read_bytes() for p in (lab / "fixtures/images").glob("INV-*.png")}
calls = [0]
def transport(url, body, headers):
    calls[0] += 1
    raw = base64.b64decode(json.loads(body)["contents"][0]["parts"][1]["inlineData"]["data"])
    for k, v in imgs.items():
        if v == raw:
            return 200, {"modelVersion": "gemini-helium", "candidates": [{"content": {"parts": [{"text": texts[k]}]}}], "usageMetadata": {"promptTokenCount": 1100, "candidatesTokenCount": 600}}
    return 404, {}
opened = []; socks = []
def hook(ev, args):
    if ev == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        opened.append(os.fsdecode(args[0]))
    if ev.startswith("socket."):
        socks.append(ev)
sys.addaudithook(hook)
out = lab / "fixtures/images/scope-b"
with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "fake-test-key-not-real"}, clear=True):
    with contextlib.redirect_stdout(io.StringIO()) as buf:
        code = run_scope_b_ocr.run(lab, out_dir=out, transport=transport)
print("mocked runner exit:", code, "transport calls:", calls[0])
gt = sorted({o for o in opened if "ground-truth" in o or "ground_truth" in o})
print("open events during mocked runner:", len(opened), "distinct:", len(set(opened)))
print("ground truth files opened by runner:", gt)
print("socket audit events during mocked runner:", socks)
print("temp lab tests/ground-truth.json exists (so a read would be possible):", (lab / "tests/ground-truth.json").exists())
PY
echo "\$ python3 -B $X/audit/audit_runner.py $X/head"; python3 -B $X/audit/audit_runner.py $X/head
echo; echo "== A16 bar/threshold words in added lines =="
git -C $W diff $B $HEAD | grep -E '^\+' | grep -v '^+++' | grep -inE '\b(bar|floor|threshold)\b'
echo "(end of list; lines that say none is set are not settings)"
echo; echo "== A18 workflow =="
git -C $W diff --quiet $B $HEAD -- .github && echo ".github unchanged: yes" || echo ".github changed"
sha256sum .github/workflows/ci.yml
grep -n "unittest discover" .github/workflows/ci.yml
echo "jobs: $(grep -cE '^  [a-z0-9-]+:$' .github/workflows/ci.yml)"
echo; echo "== export integrity after all runs =="
mkdir -p $X/verify2; git -C $W archive "$HEAD" | tar -x -C $X/verify2
(cd $X/verify2 && find . -type f | sort | xargs sha256sum) > $X/v.txt
(cd $X/head && find . -type f | sort | xargs sha256sum) > $X/h.txt
diff $X/v.txt $X/h.txt && echo "head export tracked files equal a fresh export after all runs: yes"
(cd $X/head && git status 2>/dev/null); ls -a $L/fixtures
