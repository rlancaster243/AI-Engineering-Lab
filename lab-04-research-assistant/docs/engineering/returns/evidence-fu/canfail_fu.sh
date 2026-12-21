#!/bin/bash
# Can-fail proofs in scratch copies of a clean export of <head>.
H=$1
WT=/workspace/swarm/wt/gemini/lab04-fu
BASE=8acdc9937c8488b28061f2bc06aacf20b1936ec9
L=lab-04-research-assistant
SEAT=/workspace/swarm/wt/gemini/lab04-fu-seat
CF=$SEAT/cf
export PYTHONDONTWRITEBYTECODE=1
rm -rf $CF; mkdir -p $CF
fresh() { rm -rf "$CF/$1"; mkdir -p "$CF/$1"; git -C $WT archive "$H" | tar -x -C "$CF/$1"; }
echo "# Can-fail proofs, clean export of $(git -C $WT rev-parse $H), run $(date '+%F %T %Z')"
echo "## (a) restore the base drafter.py and verify_wp3.py"
fresh a; cd $CF/a
git -C $WT show $BASE:$L/src/drafter.py > $L/src/drafter.py
git -C $WT show $BASE:$L/src/verify_wp3.py > $L/src/verify_wp3.py
echo "\$ python3 -B -m unittest discover -s $L/tests/fu"; python3 -B -m unittest discover -s $L/tests/fu 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:|AssertionError)'
echo "## (a2) restore only the base drafter.py"
fresh a2; cd $CF/a2; git -C $WT show $BASE:$L/src/drafter.py > $L/src/drafter.py
python3 -B -m unittest discover -s $L/tests/fu 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
echo "## (a3) restore only the base verify_wp3.py"
fresh a3; cd $CF/a3; git -C $WT show $BASE:$L/src/verify_wp3.py > $L/src/verify_wp3.py
python3 -B -m unittest discover -s $L/tests/fu 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
echo "## (b1) L04-3 plant: adapter that raises (safe_search lets the exception escape is not planted; the adapter raises)"
fresh b1; cd $CF/b1
python3 - $L <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "src/search_adapter.py"
t = p.read_text()
old = '    def search(self, query):\n        return self._search.search(query)'
assert t.count(old) == 1
t = t.replace(old, '    def search(self, query):\n        raise RuntimeError("planted")')
p.write_text(t)
PY
git -C $WT diff --no-index $(git -C $WT rev-parse $H >/dev/null; echo /dev/null) /dev/null >/dev/null; sed -n 67,71p $L/src/search_adapter.py
echo "\$ python3 -B -m unittest discover -s $L/tests/wp4"; python3 -B -m unittest discover -s $L/tests/wp4 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
echo "## (b2) L04-3 plant: adapter that returns a malformed hit"
fresh b2; cd $CF/b2
python3 - $L <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "src/search_adapter.py"
t = p.read_text()
old = '    def search(self, query):\n        return self._search.search(query)'
assert t.count(old) == 1
t = t.replace(old, '    def search(self, query):\n        return [{"source": "alpha.txt"}]')
p.write_text(t)
PY
sed -n 67,71p $L/src/search_adapter.py
python3 -B -m unittest discover -s $L/tests/wp4 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
echo "## (b3) L04-3 plant: safe_search does not catch exceptions"
fresh b3; cd $CF/b3
python3 - $L <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "src/search_adapter.py"
t = p.read_text()
old = '''    try:
        hits = adapter.search(query)
    except Exception as exc:
        return [], f"{type(exc).__name__}: {exc}"'''
assert t.count(old) == 1
t = t.replace(old, '''    hits = adapter.search(query)''')
p.write_text(t)
PY
python3 -B -m unittest discover -s $L/tests/wp4 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
echo "## (b4) L04-3 plant: safe_search accepts malformed hits"
fresh b4; cd $CF/b4
python3 - $L <<'PY'
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "src/search_adapter.py"
t = p.read_text()
old = '''    error = validate_hits(hits, manifest_sources)
    if error is not None:
        return [], error'''
assert t.count(old) == 1
p.write_text(t.replace(old, '''    error = None'''))
PY
python3 -B -m unittest discover -s $L/tests/wp4 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
echo "## (c) remove the case log write"
fresh c; cd $CF/c
rm -f $L/outputs/wp4-case-logs.jsonl
python3 - $L <<'PY'
import sys, re
from pathlib import Path
p = Path(sys.argv[1]) / "src/run_wp4.py"
t = p.read_text()
i = t.index("    write_log(\n        out_dir / CASE_LOGS_FILE,")
j = t.index("    return results", i)
p.write_text(t[:i] + t[j:])
PY
git -C $WT diff --no-index --stat /dev/null /dev/null >/dev/null
diff <(git -C $WT show $H:$L/src/run_wp4.py) $L/src/run_wp4.py
python3 -B $L/src/run_wp4.py . >/dev/null; echo "run_wp4 exit=$?"
[ -f $L/outputs/wp4-case-logs.jsonl ] && echo "wp4-case-logs.jsonl exists" || echo "wp4-case-logs.jsonl MISSING"
echo "## (d) L04-5 plant: one opposing passage verdict changed to supports"
fresh d; cd $CF/d
python3 - $L <<'PY'
import json, sys
L = sys.argv[1]
v = json.load(open(L + "/outputs/wp4-verifier.json"))
n = 0
for r in v["verdicts"]:
    if r["id"] == "L04-Q01" and r["claim"] == "1913" and r["citation"]["source"] == "charter.txt" and r["verdict"] == "contradicts":
        r["verdict"] = "supports"; n += 1
print("rows changed:", n)
json.dump(v, open("/tmp/l04fu-planted-verifier.json", "w"))
PY
python3 -B $L/tests/fu/check_fu_opposing.py --verifier /tmp/l04fu-planted-verifier.json | python3 -c "import json,sys; d=json.load(sys.stdin); print('opposing_count', d['opposing_count'], 'contradicts_count', d['contradicts_count'])"
mkdir -p /tmp/l04fu-d-lab && rm -rf /tmp/l04fu-d-lab && cp -a . /tmp/l04fu-d-lab
cp /tmp/l04fu-planted-verifier.json $L/outputs/wp4-verifier.json
echo "\$ python3 -B -m unittest discover -s $L/tests/fu"; python3 -B -m unittest discover -s $L/tests/fu 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:|AssertionError)'
echo "## control: unplanted head, new suites"
fresh h; cd $CF/h
python3 -B -m unittest discover -s $L/tests/fu 2>&1 | grep -E '^(Ran|OK|FAILED)'
python3 -B -m unittest discover -s $L/tests/wp4 2>&1 | grep -E '^(Ran|OK|FAILED)'
