#!/bin/bash
S=/workspace/swarm/wt/gemini/lab04-wp5-seat
WT=/workspace/swarm/wt/gemini/lab04-wp5
HEAD=$1
L=lab-04-research-assistant
echo "# Can-fail proofs in scratch copies of git archive $HEAD, run $(date '+%F %T %Z')"
newcopy() { rm -rf "$1"; mkdir -p "$1"; git -C $WT archive $HEAD | tar -x -C "$1"; }

echo "## Proof (a): remove the support of one claim in a scratch baseline draft"
C=$S/scratch-canfail-a; newcopy $C; cd $C
python3 -B - <<'PY'
import json
src=json.load(open("lab-04-research-assistant/outputs/wp4-drafts.json"))
t=next(d for d in src if d["id"]=="L04-Q04")
t["answer"]="unsupported claim value"
t["citations"][0]["quote"]="Unsupported fabricated quote."
json.dump(src, open("/workspace/swarm/wt/gemini/lab04-wp5-seat/scratch-canfail-a/drafts-a.json","w"), indent=2, ensure_ascii=False)
print("changed L04-Q04 answer and citation quote in scratch drafts-a.json")
PY
echo "\$ python3 -B $L/src/measure_wp5.py . --baseline-drafts drafts-a.json --output out-a.json"
python3 -B $L/src/measure_wp5.py . --baseline-drafts drafts-a.json --output out-a.json > /dev/null; echo "exit=$?"
python3 -B -c "
import json
b=json.load(open('$L/outputs/wp5-measurement.json'))['groups']['baseline']['claims']
a=json.load(open('out-a.json'))
print('before baseline claims', b['supported'], '/', b['total'])
print('after  baseline claims', a['groups']['baseline']['claims']['supported'], '/', a['groups']['baseline']['claims']['total'], a['groups']['baseline']['claims']['interval'])
print('drop', b['supported']-a['groups']['baseline']['claims']['supported'])
print('L04-Q04 row', [(r['supported'], r['total'], r['mismatch_fields']) for r in a['rows'] if r['id']=='L04-Q04'])
"

echo "## Proof (b): remove one side of a conflict in a scratch baseline draft"
C=$S/scratch-canfail-b; newcopy $C; cd $C
python3 -B - <<'PY'
import json
src=json.load(open("lab-04-research-assistant/outputs/wp4-drafts.json"))
t=next(d for d in src if d["id"]=="L04-Q01")
side=t["conflicts"][0]["sides"][0]
t["conflicts"][0]["sides"]=[side]
t["citations"]=[c for c in t["citations"] if c["source"]==side["source"] and c["start_line"]==side["start_line"]]
t["message"]="Sources disagree. "+side["source"]+" reports \u201c"+side["value"]+"\u201d."
json.dump(src, open("drafts-b.json","w"), indent=2, ensure_ascii=False)
print("kept one side of the L04-Q01 conflict in scratch drafts-b.json")
PY
echo "\$ python3 -B $L/src/measure_wp5.py . --baseline-drafts drafts-b.json --output out-b.json"
python3 -B $L/src/measure_wp5.py . --baseline-drafts drafts-b.json --output out-b.json > /dev/null; echo "exit=$?"
python3 -B -c "
import json
b=json.load(open('$L/outputs/wp5-measurement.json'))['groups']['baseline']['conflicts']
a=json.load(open('out-b.json'))
print('before baseline conflicts found/present', b['found'], '/', b['present'], 'complete', b['complete'])
c=a['groups']['baseline']['conflicts']
print('after  baseline conflicts found/present', c['found'], '/', c['present'], 'complete', c['complete'], c['interval'])
print('L04-Q01 row', [(r['conflict_present'], r['conflict_complete'], r['mismatch_fields']) for r in a['rows'] if r['id']=='L04-Q01'])
"

echo "## Proof (c): remove one fetch record from a scratch baseline log"
C=$S/scratch-canfail-c; newcopy $C; cd $C
python3 -B - <<'PY'
import json
p="lab-04-research-assistant/outputs/wp4-search-fetch-log.jsonl"
rows=[json.loads(l) for l in open(p)]
d=json.load(open("lab-04-research-assistant/outputs/wp4-drafts.json"))
t=next(x for x in d if x["id"]=="L04-Q04")
src=t["citations"][0]["source"]
kept=[r for r in rows if not (r["question_id"]=="L04-Q04" and r["event"]=="fetch" and r["source"]==src)]
open("log-c.jsonl","w").write("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in kept))
print("removed fetch record: L04-Q04", src, "removed", len(rows)-len(kept))
PY
echo "\$ python3 -B $L/src/measure_wp5.py . --baseline-log log-c.jsonl --output out-c.json"
python3 -B $L/src/measure_wp5.py . --baseline-log log-c.jsonl --output out-c.json > /dev/null; echo "exit=$?"
python3 -B -c "
import json
b=json.load(open('$L/outputs/wp5-measurement.json'))['provenance']
a=json.load(open('out-c.json'))['provenance']
print('before citations_without_fetch', b['counts']['citations_without_fetch'], b['citations_without_fetch'])
print('after  citations_without_fetch', a['counts']['citations_without_fetch'], json.dumps(a['citations_without_fetch']))
print('after baseline counts', a['baseline']['counts'], 'cases counts', a['cases']['counts'])
"

echo "## Proof (c2): remove one fetch record from a scratch in-memory case log (F4 path)"
C=$S/scratch-canfail-c2; newcopy $C; cd $C
python3 -B - <<'PY'
import sys, json
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, "lab-04-research-assistant/src")
from measure_wp5 import rerun_wp4
with TemporaryDirectory() as t:
    r = rerun_wp4(Path("lab-04-research-assistant"), Path(t))
drafts, logs = r["case_drafts"], r["case_logs"]
i = next(i for i, d in enumerate(drafts) if d["id"] == "WP3-W03")
src = drafts[i]["citations"][0]["source"]
before = len(logs[i])
logs[i] = [x for x in logs[i] if not (x["event"] == "fetch" and x["source"] == src)]
print("removed fetch record from case log: WP3-W03", src, "removed", before - len(logs[i]))
json.dump(drafts, open("case-drafts-c2.json", "w"), indent=2, ensure_ascii=False)
json.dump(logs, open("case-logs-c2.json", "w"), indent=2, ensure_ascii=False)
PY
echo "\$ python3 -B $L/src/measure_wp5.py . --case-drafts case-drafts-c2.json --case-logs case-logs-c2.json --output out-c2.json"
python3 -B $L/src/measure_wp5.py . --case-drafts case-drafts-c2.json --case-logs case-logs-c2.json --output out-c2.json > /dev/null; echo "exit=$?"
python3 -B -c "
import json
a=json.load(open('out-c2.json'))['provenance']
print('after cases citations_without_fetch', a['cases']['counts']['citations_without_fetch'], json.dumps(a['cases']['citations_without_fetch']))
print('after counts', a['counts'])
"

echo "## Proof (d): Wilson function against hand-computed values"
C=$S/scratch-canfail-d; newcopy $C; cd $C
echo "\$ python3 -B -c 'from measure_wp5 import wilson_interval; ...' (in $L/src)"
( cd $L/src && python3 -B -c "
from measure_wp5 import wilson_interval
for k, n in ((8, 10), (18, 18), (3, 3), (0, 3), (0, 0)):
    print('wilson', k, '/', n, wilson_interval(k, n))
" ); echo "exit=$?"
python3 -B - <<'PY'
import math
z = 1.959963984540054
def w(k, n):
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    m = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return round(p, 6), [round(max(0.0, c-m), 6), round(min(1.0, c+m), 6)]
for k, n in ((8, 10), (18, 18), (3, 3), (0, 3)):
    print("hand  ", k, "/", n, w(k, n))
print("hand-computed reference in pre-registration: 8/10 [0.490162, 0.943318]; 18/18 [0.824121, 1.000000]")
PY
echo "## Proof (e): committed files unchanged in the worktree"
git -C $WT status --short; echo "(end of git status)"
