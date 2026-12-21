#!/bin/bash
S=/workspace/swarm/wt/gemini/lab04-wp4-seat
WT=/workspace/swarm/wt/gemini/lab04-wp4
HEAD=d6dd8e527bcf7472084e44b278e9b94b0f00eb3d
L=lab-04-research-assistant
echo "# Can-fail proofs in scratch copies of git archive $HEAD, run $(date '+%F %T %Z')"
echo "## Proof 1: one draft cites a source that the log does not show as fetched for that question"
C=$S/scratch-canfail-1; rm -rf $C; mkdir -p $C; git -C $WT archive $HEAD | tar -x -C $C; cd $C
python3 -B - <<'PY'
import json
p="lab-04-research-assistant/outputs/wp4-search-fetch-log.jsonl"
rows=[json.loads(l) for l in open(p)]
d=json.load(open("lab-04-research-assistant/outputs/wp4-drafts.json"))
target=next(x for x in d if x["citations"])
src=target["citations"][0]["source"]
kept=[r for r in rows if not (r["question_id"]==target["id"] and r["event"]=="fetch" and r["source"]==src)]
open(p,"w").write("".join(json.dumps(r, ensure_ascii=False)+"\n" for r in kept))
print("removed fetch record:", target["id"], src, "removed", len(rows)-len(kept))
PY
echo "\$ python3 -B (score_wp4.check_citation_fetches on the scratch drafts and log)"
( cd $L/src && python3 -B -c "
import json
from score_wp4 import check_citation_fetches
d=json.load(open('../outputs/wp4-drafts.json'))
log=[json.loads(l) for l in open('../outputs/wp4-search-fetch-log.jsonl')]
print(json.dumps(check_citation_fetches(d, log)))
" ); echo "exit=$?"
echo "## Proof 1b: the same scratch log through the unchanged WP-3 verifier"
( cd $L/src && python3 -B -c "
import json
from pathlib import Path
from corpus import Corpus
from verify_wp3 import verify_draft
d=json.load(open('../outputs/wp4-drafts.json'))
log=[{k:v for k,v in json.loads(l).items() if k!='adapter'} for l in open('../outputs/wp4-search-fetch-log.jsonl')]
c=Corpus(Path('../corpus'))
for x in d:
    s,rows=verify_draft(x,c,log)
    bad=[r['reason'] for r in rows if r['verdict']!='supports']
    if bad or s['diagnostics']: print(x['id'], s['supported'], s['total'], s['diagnostics'], sorted(set(bad)))
" ); echo "exit=$?"
echo "## Proof 1c: unit tests with the citation fetch check disabled (scratch copy)"
C3=$S/scratch-canfail-1c; rm -rf $C3; mkdir -p $C3; git -C $WT archive $HEAD | tar -x -C $C3; cd $C3
python3 -B - <<'PY'
from pathlib import Path
p=Path("lab-04-research-assistant/src/score_wp4/__init__.py"); s=p.read_text()
old='        valid_sources = fetched_by_qid.get(qid, set())\n'
assert s.count(old)==1
p.write_text(s.replace(old,'        valid_sources = {c.get("source") for dd in drafts for c in (dd.get("citations") or []) if isinstance(c, dict)}\n'))
print("disabled: every cited source now counts as fetched")
PY
echo "\$ PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/wp4"
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/wp4 > /tmp/l04wp4-canfail-1c.txt 2>&1; echo "exit=$?"
grep -E '^(FAIL|ERROR):|^Ran|^OK|FAILED' /tmp/l04wp4-canfail-1c.txt
echo "## Proof 2: one corpus source fails the manifest check"
C2=$S/scratch-canfail-2; rm -rf $C2; mkdir -p $C2; git -C $WT archive $HEAD | tar -x -C $C2; cd $C2
echo "\$ printf ... >> $L/corpus/charter.txt"; printf 'Added line that breaks the manifest hash.\n' >> $L/corpus/charter.txt
echo "\$ PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp4.py . --output-dir $S/scratch-canfail-2-out"
rm -rf $S/scratch-canfail-2-out
PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp4.py . --output-dir $S/scratch-canfail-2-out; echo "exit=$?"
python3 -B -c "
import json
log=[json.loads(l) for l in open('$S/scratch-canfail-2-out/wp4-search-fetch-log.jsonl')]
bad=[(r['question_id'], r['source'], r['manifest_ok'], r.get('reason')) for r in log if r['event']=='fetch' and r['manifest_ok'] is not True]
print('failed fetch records:', len(bad)); print(bad[:3])
d=json.load(open('$S/scratch-canfail-2-out/wp4-drafts.json'))
print('drafts citing charter.txt:', [x['id'] for x in d if any(c['source']=='charter.txt' for c in x['citations'])])
r=json.load(open('$S/scratch-canfail-2-out/wp4-results.json'))
print('baseline claims', r['baseline']['claims'], 'conflicts', r['baseline']['conflicts'], 'mismatch_ids', r['baseline']['mismatch_ids'])
print('citations_without_fetch', len(r['citations_without_fetch']))
"
echo "## Proof 2b: WP-1 checker on the tampered corpus (scratch copy)"
PYTHONDONTWRITEBYTECODE=1 python3 -B $L/tests/check_question_set.py | tail -2; echo "exit=$?"
