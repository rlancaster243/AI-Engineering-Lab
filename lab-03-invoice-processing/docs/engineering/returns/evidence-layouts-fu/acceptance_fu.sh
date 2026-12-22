#!/bin/bash
# L03-LAYOUTS-FU acceptance on clean exports. usage: acceptance_fu.sh <head> <scratch> <probe-dir>
set -u
HEAD=$1; X=$(realpath -m "$2"); P=$(realpath "$3"); W=/workspace/swarm/wt/gemini/lab03-layouts-fu; B=decf057797390f1067b5d189bb0c8e7b81cbdd59
L=lab-03-invoice-processing
rm -rf "$X"; mkdir -p "$X/head" "$X/base"
git -C $W archive "$HEAD" | tar -x -C "$X/head"
git -C $W archive "$B" | tar -x -C "$X/base"
echo "clean export: git archive $HEAD | tar -x -C $X/head ; head $(git -C $W rev-parse $HEAD)"
echo "base export: $B"
export PYTHONDONTWRITEBYTECODE=1
run() { echo; echo "\$ $*"; "$@" 2>&1; echo "exit=$?"; }
echo; echo "== base discover =="
(cd "$X/base" && python3 -B -m unittest discover -s $L/tests 2>&1 | grep -E '^(Ran|OK|FAILED)')
cd "$X/head"
echo; echo "== A1 WP-1 checker =="
run python3 -B $L/tests/check_corpus.py
echo; echo "== A2 WP-2 and WP-3 =="
cp "$X/base/$L/outputs/extracted.json" $X/extracted.base
cp "$X/base/$L/outputs/routed.json" $X/routed.base
run python3 -B $L/src/run_pipeline.py
cmp $L/outputs/extracted.json $X/extracted.base && echo "extracted.json byte-identical to base: yes" || echo "extracted.json byte-identical to base: NO"
run python3 -B $L/src/run_validation.py
cmp $L/outputs/routed.json $X/routed.base && echo "routed.json byte-identical to base: yes" || echo "routed.json byte-identical to base: NO"
sha256sum $L/outputs/extracted.json $L/outputs/routed.json
echo; echo "== A3 WP-4 =="
cp "$X/base/$L/outputs/wp4-result.json" $X/wp4.base
run python3 -B $L/src/run_wp4.py
cmp $L/outputs/wp4-result.json $X/wp4.base && echo "wp4-result.json byte-identical to base: yes" || echo "wp4-result.json byte-identical to base: NO"
sha256sum $L/outputs/wp4-result.json
run python3 -B $L/tests/compare_wp4.py
echo; echo "== A4 WP-5 and FU signals =="
cp "$X/base/$L/outputs/wp5-measurement.json" $X/wp5.base
run python3 -B $L/tests/measure_wp5.py
cmp $L/outputs/wp5-measurement.json $X/wp5.base && echo "wp5-measurement.json byte-identical to base: yes" || echo "wp5-measurement.json byte-identical to base: NO"
sha256sum $L/outputs/wp5-measurement.json
echo "(measure_fu_signals.py writes to --out; the committed outputs/fu-signals.json is compared by hash)"
run python3 -B $L/tests/measure_fu_signals.py --out $X/fu-head.json
(cd "$X/base" && python3 -B $L/tests/measure_fu_signals.py --out $X/fu-base.json >/dev/null; echo "base measure_fu_signals exit=$?")
sha256sum $X/fu-head.json $X/fu-base.json $L/outputs/fu-signals.json "$X/base/$L/outputs/fu-signals.json"
cmp $X/fu-head.json $X/fu-base.json && echo "fu-signals regenerated head equals base: yes" || echo "fu-signals regenerated differ"
cmp $L/outputs/fu-signals.json "$X/base/$L/outputs/fu-signals.json" && echo "committed fu-signals.json equal: yes" || echo "committed fu-signals differ"
echo; echo "== A5 tests =="
for t in test_check_corpus test_wp2_pipeline test_wp3_validation test_wp4_ocr test_wp5_measurement test_wp6_hardening test_fu_signals test_layouts test_layouts_fu; do
  echo "\$ python3 -B -m unittest $L/tests/$t.py"; python3 -B -m unittest $L/tests/$t.py > $X/t.txt 2>&1; rc=$?; grep -E '^(Ran|OK|FAILED)' $X/t.txt; echo "exit=$rc"
done
python3 -B -m unittest -v $L/tests/test_layouts_fu.py 2>&1 | grep -E " \.\.\. "
run python3 -B -m unittest discover -s $L/tests
echo "from lab folder:"; (cd $L && python3 -B -m unittest discover -s tests 2>&1 | grep -E '^(Ran|OK|FAILED)')
echo "unittest discover from the root, verbose, test_layouts_fu lines (as lab-03-checks runs it):"
python3 -B -m unittest discover -s $L/tests -v 2>&1 | grep -c 'test_layouts_fu' | sed 's/^/test_layouts_fu lines: /'
echo; echo "== A5b committed files unchanged after tests (hash of export before vs after) =="
echo "(see separate check in evidence)"
echo; echo "== A6 protected files sha256 base vs head =="
for f in corpus tests/ground-truth.json tests/golden-subset.json tests/golden-subset.sha256 tests/check_corpus.py cases fixtures outputs src/extractor.py src/validator.py src/router.py src/run_pipeline.py src/run_validation.py src/run_wp4.py src/fake_ocr.py src/ocr_adapter.py src/render_fixtures.py; do :; done
git -C $W ls-tree -r --name-only $B | while read p; do
  case $p in
    .github/*|README.md|$L/corpus/*|$L/tests/*|$L/cases/*|$L/fixtures/*|$L/outputs/*|$L/src/*|$L/docs/*) ;;
    lab-0[1245]-*) ;;
    *) continue;;
  esac
  [ "$p" = "$L/src/layout_adapter.py" ] && continue
  [ "$p" = "$L/README.md" ] && continue
  [ "$p" = "$L/tests/test_layouts_fu.py" ] && continue
  bs=$(git -C $W show "$B:$p" | sha256sum | cut -c1-64); hs=$(git -C $W show "$HEAD:$p" 2>/dev/null | sha256sum | cut -c1-64)
  [ "$bs" = "$hs" ] && st=same || st=DIFFERENT
  echo "$p base=$bs head=$hs $st"
done > $X/protected.txt
echo "protected files checked: $(wc -l < $X/protected.txt); different: $(grep -c DIFFERENT $X/protected.txt)"
grep DIFFERENT $X/protected.txt
echo "earlier returns RT-1 to RT-8:"; for i in 1 2 3 4 5 6 7 8; do git -C $W diff --quiet $B $HEAD -- $L/docs/engineering/returns/RT-$i-* && echo "RT-$i unchanged" || echo "RT-$i CHANGED"; done
echo "git diff --name-status $B $HEAD:"; git -C $W diff --name-status $B $HEAD
echo "numstat:"; git -C $W diff --numstat $B $HEAD
echo; echo "== A7 first commit after base =="
FIRST=$(git -C $W rev-list --reverse $B..$HEAD | head -1); echo "first commit: $FIRST parent $(git -C $W rev-parse $FIRST^)"
git -C $W show --name-status --format= $FIRST
echo "commit list:"; git -C $W log --format='%H %ad %s' --date=iso $B..$HEAD
echo; echo "== A8 runner and compare =="
cp $L/outputs/layouts-result.json $X/lr.committed
run python3 -B $L/tests/run_layouts.py
cmp $L/outputs/layouts-result.json $X/lr.committed && echo "regenerated layouts-result.json equals committed: yes" || echo "NO"
sha256sum $L/outputs/layouts-result.json
run python3 -B $L/tests/compare_layouts.py
echo "\$ python3 -B $L/tests/compare_layouts.py --strict-exit"; python3 -B $L/tests/compare_layouts.py --strict-exit > /dev/null; echo "exit=$?"
echo; echo "== A9 README lines =="
git -C $W diff $B $HEAD --numstat -- $L/README.md
head -135 "$X/head/$L/README.md" | sha256sum; head -135 "$X/base/$L/README.md" | sha256sum
cmp <(head -135 "$X/head/$L/README.md") <(head -135 "$X/base/$L/README.md") && echo "README first 135 lines equal base: yes" || echo "README first 135 lines equal base: NO"
echo "base README lines: $(wc -l < $X/base/$L/README.md) head README lines: $(wc -l < $L/README.md)"
echo "appended lines:"; sed -n '136,$p' $L/README.md
git -C $W diff $B $HEAD -- $L/README.md | grep -E '^-' | grep -v '^---' | wc -l | sed 's/^/removed lines: /'
echo; echo "== A10 _clean_money =="
python3 - "$X/base/$L/src/layout_adapter.py" "$L/src/layout_adapter.py" <<'PY'
import sys
def fn(p):
    s = open(p).read().splitlines()
    i = next(k for k, l in enumerate(s) if l.startswith("def _clean_money"))
    j = i + 1
    while j < len(s) and (s[j].startswith((" ", "\t")) or not s[j].strip()):
        j += 1
    while not s[j-1].strip(): j -= 1
    return s[i:j]
a, b = fn(sys.argv[1]), fn(sys.argv[2])
print("_clean_money source lines base", len(a), "head", len(b), "equal:", a == b)
PY
for side in base head; do
  d=$X/$side/$L; [ $side = head ] && d=$X/head/$L
  python3 -B -c "
import sys; sys.path.insert(0, '$d/src'); import layout_adapter as a
print('$side', [(t, a._clean_money(t)) for t in ('\$0,018.90', '\$0,112.00', '\$0018.90')])"
done
echo "money format regex lines:"; diff <(grep "_MONEY_FMT_RE\|_PLAIN_MONEY_RE\|_LEADING_ZERO_THOUSANDS_RE\|_THOUSANDS_MONEY_RE" "$X/base/$L/src/layout_adapter.py") <(grep "_MONEY_FMT_RE\|_PLAIN_MONEY_RE\|_LEADING_ZERO_THOUSANDS_RE\|_THOUSANDS_MONEY_RE" "$L/src/layout_adapter.py") && echo "money format regex definitions equal: yes"
echo; echo "== A11 F2 probes =="
echo "--- base ---"; python3 -B $P/probes_fu.py "$X/base/$L"
echo "--- head ---"; python3 -B $P/probes_fu.py "$X/head/$L"
echo; echo "== edge probes =="
echo "--- base ---"; python3 -B $P/edges_fu.py "$X/base/$L"
echo "--- head ---"; python3 -B $P/edges_fu.py "$X/head/$L"
echo; echo "== A14 ground truth reads and network =="
mkdir -p $X/audit && cd $X/audit
python3 - "$X/head" <<PY
import sys, os
from pathlib import Path
root = Path(sys.argv[1]); L = root / "$L"
opened = []; socks = []
def hook(ev, args):
    if ev == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        opened.append(os.fsdecode(args[0]))
    if ev.startswith("socket."):
        socks.append(ev)
sys.addaudithook(hook)
sys.path.insert(0, str(L/"src")); sys.path.insert(0, str(L/"tests"))
import layout_adapter, validator, router, fake_ocr
import run_layouts
FX = L/"fixtures/layouts"
reg = validator.load_registry(L/"corpus/vendor-registry.json"); dr = validator.load_date_range(L/"corpus/date-range.json")
def rt(t):
    lid, rec = layout_adapter.adapt(t)
    return lid, router.route_record(rec, validator.validate_record(rec, reg, dr))["route"]
for p in sorted(FX.glob("*.txt")):
    rt(fake_ocr.fake_ocr(p))
b3 = fake_ocr.fake_ocr(FX/"LAY-3-INV-003.txt")
rt(b3 + "Total: 999.99\n")
rt(fake_ocr.fake_ocr(FX/"LAY-5-INV-005.txt") + "Vendor ID: V-999\n")
i = b3.index("Subtotal:"); rt(b3[:i] + "Currency: XXX\n4   Extra item                     1        30.00    30.00\n" + b3[i:])
run_layouts.run_layouts(FX, Path("$X/audit/audit-run.json"))
gt = [o for o in opened if "ground-truth" in o or "ground_truth" in o]
print("distinct files opened by adapter, validator, router, and runner (fixtures, probes, runner):", len(set(opened)))
for o in sorted(set(opened)): print("  ", o)
print("ground truth files opened:", gt)
print("socket audit events:", socks)
PY
cd "$X/head"
echo "source scan:"
for f in src/layout_adapter.py tests/run_layouts.py tests/test_layouts_fu.py; do echo "$f ground-truth/ground_truth mentions: $(grep -c 'ground.truth' $L/$f)"; done
echo "layout_adapter.py vendor-registry/date-range mentions: $(grep -cE 'vendor-registry|date-range' $L/src/layout_adapter.py)"
grep -nE '^\s*(import|from)\s+(socket|urllib|http|requests|ftplib|smtplib)' $L/src/layout_adapter.py $L/tests/test_layouts_fu.py && echo "network import FOUND" || echo "no network import in layout_adapter.py or test_layouts_fu.py"
grep -nE '\bopen\(|read_text|read_bytes|Path\(' $L/src/layout_adapter.py
unshare -rn python3 -B $L/tests/run_layouts.py --out $X/nonet.json && echo "runner exit 0 with no network namespace"; unshare -rn python3 -B $L/tests/compare_layouts.py > /dev/null && echo "compare exit 0 with no network namespace"
unshare -rn python3 -B -m unittest discover -s $L/tests > $X/nonet-tests.txt 2>&1; echo "discover exit=$? with no network namespace"; grep -E '^(Ran|OK|FAILED)' $X/nonet-tests.txt
echo; echo "== A15 bar/threshold words in added lines =="
git -C $W diff $B $HEAD | grep -E '^\+' | grep -v '^+++' | grep -inE '\b(bar|floor|threshold)\b'
echo "(end of list; lines that say none is set are not settings)"
echo; echo "== A16/A17 ci.yml =="
git -C $W diff --quiet $B $HEAD -- .github && echo ".github unchanged: yes" || echo ".github changed"
sha256sum .github/workflows/ci.yml
grep -n "lab-03-checks\|unittest discover" .github/workflows/ci.yml
echo "jobs:"; grep -cE '^  [a-z0-9-]+:$' .github/workflows/ci.yml
echo; echo "== export integrity after all runs =="
git -C $W archive "$HEAD" | tar -x -C $X/../verify-head-$$ 2>/dev/null || { mkdir -p $X/verify2; git -C $W archive "$HEAD" | tar -x -C $X/verify2; }
V=$X/verify2
(cd $V && find . -type f | sort | xargs sha256sum) > $X/v.txt
(cd $X/head && find . -type f | sort | xargs sha256sum) > $X/h.txt
diff $X/v.txt $X/h.txt && echo "head export files equal a fresh export after all runs: yes"
