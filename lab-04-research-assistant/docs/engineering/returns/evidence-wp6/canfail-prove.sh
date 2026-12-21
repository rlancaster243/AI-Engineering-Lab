#!/bin/bash
# usage: canfail-wp6.sh <head>
HEAD=$1
S=/workspace/swarm/wt/gemini/lab04-wp6-seat
WT=/workspace/swarm/wt/gemini/lab04-wp6
BASE=c9e108bc20bfd83a5a5761248265b3b7c836916f
L=lab-04-research-assistant
export PYTHONDONTWRITEBYTECODE=1
echo "# Can-fail proofs in scratch copies of git archive $HEAD, run $(date '+%F %T %Z')"
newcopy() { rm -rf "$1"; mkdir -p "$1"; git -C $WT archive $HEAD | tar -x -C "$1"; }
neg() { python3 -B $L/src/measure_wp5.py . --output "$1" > /dev/null; echo "measure exit=$?"; python3 -c "
import json; d=json.load(open('$1'))
for x in d['negated_questions']:
  if x['id'] in ('WP3-W03','WP3-W04'): print('  ', x['id'], x['status'], json.dumps(x['answer']), x['wording'], [v['verdict'] for v in x['verdicts']])
print('   cases claims', d['groups']['cases']['claims']['supported'], '/', d['groups']['cases']['claims']['total'])
"; }
scan() { python3 -B -m unittest discover -s $L/tests/wp2 2>&1 | grep -E "^(FAIL|ERROR|Ran|OK|FAILED)|AssertionError|module=" ; }
wp6() { python3 -B -m unittest discover -s $L/tests/wp6 2>&1 | grep -E "^(FAIL|ERROR|Ran|OK|FAILED)|AssertionError"; }

echo "## Head reference (scratch copy, no change)"
C=$S/cf-head; newcopy $C; cd $C; neg /tmp/l04wp6-cf-head.json; scan; wp6

echo "## Proof (a): remove the L04-1 fix (restore base drafter.py and verify_wp3.py)"
C=$S/cf-a; newcopy $C; cd $C
echo "\$ git show $BASE:$L/src/drafter.py > $L/src/drafter.py; git show $BASE:$L/src/verify_wp3.py > $L/src/verify_wp3.py"
git -C $WT show $BASE:$L/src/drafter.py > $L/src/drafter.py
git -C $WT show $BASE:$L/src/verify_wp3.py > $L/src/verify_wp3.py
neg /tmp/l04wp6-cf-a.json
echo "\$ python3 -B -m unittest discover -s $L/tests/wp6"; wp6

echo "## Proof (a2): remove only the drafter abstention (restore base drafter.py, keep the verifier guard)"
C=$S/cf-a2; newcopy $C; cd $C
git -C $WT show $BASE:$L/src/drafter.py > $L/src/drafter.py
neg /tmp/l04wp6-cf-a2.json
wp6

echo "## Proof (b) and A11: remove the L04-2 exemption"
C=$S/cf-b; newcopy $C; cd $C
echo "with exemption:"; scan
echo "\$ sed: exemption set -> {\"compare_wp2.py\"}"
sed -i 's/- {"compare_wp2.py", "measure_wp5.py"}/- {"compare_wp2.py"}/' $L/tests/wp2/test_wp2.py
grep -n 'compare_wp2.py"}' $L/tests/wp2/test_wp2.py
echo "without exemption:"; scan

echo "## Proof (c) and A12: plant a literal scoring-input name in src/corpus.py"
C=$S/cf-c; newcopy $C; cd $C
printf '\nSCAN_PROBE = "question-set"\n' >> $L/src/corpus.py
echo "head, literal planted:"; scan
C=$S/cf-c-base; rm -rf $C; mkdir -p $C; git -C $WT archive $BASE | tar -x -C $C; cd $C
printf '\nSCAN_PROBE = "question-set"\n' >> $L/src/corpus.py
echo "base, literal planted:"; scan

echo "## A12: plant a name built from parts in src/corpus.py"
C=$S/cf-d; newcopy $C; cd $C
printf '\nSCAN_PROBE = "question" + "-set"\n' >> $L/src/corpus.py
echo "head, split name planted:"; scan
C=$S/cf-d-base; rm -rf $C; mkdir -p $C; git -C $WT archive $BASE | tar -x -C $C; cd $C
printf '\nSCAN_PROBE = "question" + "-set"\n' >> $L/src/corpus.py
echo "base, split name planted:"; scan

echo "## A12: plant a literal name in src/measure_wp5.py (exempt file, recorded limit)"
C=$S/cf-e; newcopy $C; cd $C
echo "measure_wp5.py already names the literal; scan on head:"; scan
