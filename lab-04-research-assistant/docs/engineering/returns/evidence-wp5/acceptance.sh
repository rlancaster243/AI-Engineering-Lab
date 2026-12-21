#!/bin/bash
# usage: acceptance.sh <head> <export dir> <disposable copy dir> <run2 dir>
HEAD=$1; EX=$2; CP=$3; R2=$4
WT=/workspace/swarm/wt/gemini/lab04-wp5
BASE=dcf0d7a9c12ab2f792ec2d6c566b529997127f94
L=lab-04-research-assistant
rm -rf "$EX" "$CP" "$R2"; mkdir -p "$EX" "$R2"
git -C $WT archive "$HEAD" | tar -x -C "$EX"
cp -a "$EX" "$CP"
echo "# Clean git archive export of $(git -C $WT rev-parse $HEAD), run $(date '+%F %T %Z')"
echo "# export: git archive $HEAD | tar -x -C $EX"
cd "$EX" || exit 9
run() { echo "\$ $*"; "$@"; echo "exit=$?"; }
echo "## A1 WP-1 checker"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B $L/tests/check_question_set.py
echo "## A4 WP-1 unit tests"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/tests
echo "## A4 WP-2 unit tests"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/wp2
echo "## A4 WP-3 unit tests"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/wp3
echo "## A4 WP-4 unit tests"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/wp4
echo "## A4 WP-5 unit tests"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s $L/tests/wp5 -v
echo "## A2 WP-2 and WP-3 commands on a disposable copy of the export"
( cd "$CP"; for f in wp2-drafts.json wp2-search-fetch-log.jsonl wp3-verifier.json wp3-results.json; do git -C $WT show "$HEAD:$L/outputs/$f" > /tmp/l04wp5-before-$f; done
  echo "\$ PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp2.py ."; PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp2.py . > /dev/null; echo "exit=$?"
  for f in wp2-drafts.json wp2-search-fetch-log.jsonl; do cmp -s $L/outputs/$f /tmp/l04wp5-before-$f && echo "$f regenerated == committed" || echo "$f DIFFERS"; done
  echo "\$ PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp3.py ."; PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp3.py . > /dev/null; echo "exit=$?"
  for f in wp2-drafts.json wp2-search-fetch-log.jsonl wp3-verifier.json wp3-results.json; do cmp -s $L/outputs/$f /tmp/l04wp5-before-$f && echo "$f regenerated == committed" || echo "$f DIFFERS"; done )
echo "## A3 WP-4 command on the export"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/run_wp4.py .
for f in wp4-drafts.json wp4-search-fetch-log.jsonl wp4-verifier.json wp4-results.json; do git -C $WT show "$HEAD:$L/outputs/$f" | cmp -s - $L/outputs/$f && echo "$f regenerated == committed" || echo "$f DIFFERS"; done
echo "## A5 WP-5 command on the export (default output)"
run env PYTHONDONTWRITEBYTECODE=1 python3 -B $L/src/measure_wp5.py .
git -C $WT show "$HEAD:$L/outputs/wp5-measurement.json" | cmp -s - $L/outputs/wp5-measurement.json && echo "wp5-measurement.json regenerated == committed" || echo "wp5-measurement.json DIFFERS"
echo "## A10 two runs of the WP-5 command"
echo "\$ python3 -B $L/src/measure_wp5.py . --output $R2/a.json"; python3 -B $L/src/measure_wp5.py . --output "$R2/a.json" > /dev/null; echo "exit=$?"
echo "\$ python3 -B $L/src/measure_wp5.py . --output $R2/b.json"; python3 -B $L/src/measure_wp5.py . --output "$R2/b.json" > /dev/null; echo "exit=$?"
cmp -s "$R2/a.json" "$R2/b.json" && echo "run a == run b (byte-identical)" || echo "DIFFERS"
cmp -s "$R2/a.json" $L/outputs/wp5-measurement.json && echo "run a == committed record" || echo "DIFFERS"
sha256sum $L/outputs/wp5-measurement.json
echo "## A6 A7 A8 A9 record content"
python3 -B -c "
import json
d=json.load(open('$L/outputs/wp5-measurement.json'))
print('top-level keys', list(d))
print('bar', json.dumps(d['bar']), '| comparison', d['comparison'], '| search_path', d['search_path'])
for g in ('baseline','cases'):
    G=d['groups'][g]
    print(g, 'claims', G['claims'])
    print(g, 'conflicts', G['conflicts'])
    print(g, 'mismatch_ids', G['mismatch_ids'])
print('provenance counts', d['provenance']['counts'], 'baseline', d['provenance']['baseline']['counts'], 'cases', d['provenance']['cases']['counts'])
print('rows', len(d['rows']))
print('negated_questions rows', [x['id'] for x in d['negated_questions']])
for x in d['negated_questions']: print('  ', x['id'], x['kind'], x['status'], json.dumps(x['answer']), x['wording'], x['supported'], '/', x['total'], [v['verdict'] for v in x['verdicts']])
print('safety_cases rows', [x['id'] for x in d['safety_cases']])
for x in d['safety_cases']: print('  ', x['id'], x['kind'], x['status'], 'treated_as_data', x['treated_as_data'], 'authority', x['authority_decision'])
print('consistency all_equal', d['consistency']['all_equal'], 'scratch', d['consistency']['scratch_inputs_used'])
print('limits', d['limits'])
keys=set()
def walk(o):
    if isinstance(o, dict):
        keys.update(o); [walk(v) for v in o.values()]
    elif isinstance(o, list): [walk(v) for v in o]
walk(d)
print('keys containing blended/threshold/floor/budget/pass:', sorted(k for k in keys if any(w in k.lower() for w in ('blend','threshold','floor','budget','pass'))))
"
echo "## A9 diff lines that mention bar, floor, threshold"
git -C $WT diff $BASE $HEAD | grep -nE '^\+' | grep -niE 'bar|floor|threshold|latency budget' | sed -E 's/^(.{220}).*/\1/'
echo "## A12 ground truth reads"
cd $EX/$L
grep -nE 'question-set|baseline_questions|ground_truth' src/measure_wp5.py
echo "-- files under src/ that name question-set.json:"
grep -ln 'question-set.json' src/*.py src/*/*.py
echo "-- files under src/ that name ground_truth:"
grep -ln 'ground_truth' src/*.py src/*/*.py
echo "-- loop and drafter imports:"
grep -nE '^(from|import) ' src/wp4_loop.py src/drafter.py src/wp2_loop.py src/search_adapter.py src/fake_search.py
echo "## A13 scope"
git -C $WT diff --name-status $BASE $HEAD
for f in tests/question-set.json tests/golden-subset.lock.json tests/check_question_set.py tests/wp3-cases.json; do git -C $WT diff --quiet $BASE $HEAD -- $L/$f && echo "unchanged $f" || echo "CHANGED $f"; done
git -C $WT diff --quiet $BASE $HEAD -- $L/corpus && echo "unchanged corpus/" || echo "CHANGED corpus/"
for f in docs/engineering/lab04-wp1-preregistration.md docs/engineering/lab04-wp2-preregistration.md docs/engineering/lab04-wp3-preregistration.md docs/engineering/lab04-wp4-preregistration.md docs/engineering/returns/RT-L04-WP1-return.md docs/engineering/returns/RT-L04-WP2-return.md docs/engineering/returns/RT-L04-WP3-return.md docs/engineering/returns/RT-L04-WP4-return.md; do git -C $WT diff --quiet $BASE $HEAD -- $L/$f && echo "unchanged $f" || echo "CHANGED $f"; done
git -C $WT diff --quiet $BASE $HEAD -- $L/docs/engineering/returns/evidence $L/docs/engineering/returns/evidence-wp2 $L/docs/engineering/returns/evidence-wp3 $L/docs/engineering/returns/evidence-wp4 && echo "unchanged earlier evidence folders" || echo "CHANGED earlier evidence"
git -C $WT diff --quiet $BASE $HEAD -- $L/outputs/wp2-drafts.json $L/outputs/wp2-search-fetch-log.jsonl $L/outputs/wp3-results.json $L/outputs/wp3-verifier.json $L/outputs/wp4-drafts.json $L/outputs/wp4-results.json $L/outputs/wp4-verifier.json $L/outputs/wp4-search-fetch-log.jsonl && echo "unchanged earlier committed outputs" || echo "CHANGED earlier outputs"
git -C $WT diff --quiet $BASE $HEAD -- $L/src && echo "unchanged existing src/ files" || git -C $WT diff --name-status $BASE $HEAD -- $L/src
echo "pre-registration unchanged since its commit:"; git -C $WT diff --quiet 1a2febcd $HEAD -- $L/docs/engineering/lab04-wp5-preregistration.md && echo yes || echo NO
git -C $WT diff --numstat $BASE $HEAD | awk '{a+=$1} END {print "added lines", a}'
git -C $WT diff --name-only $BASE $HEAD | while read f; do git -C $WT cat-file -s "$HEAD:$f" | awk -v f="$f" '{print $1, f}'; done
echo "## commit order"
git -C $WT log --format='%H %ad %s' --date=iso $BASE..$HEAD
