#!/bin/bash
# usage: acceptance_fu.sh <commit> <fresh export dir> <run copy dir> <base rerun dir>
C=$1; EX=$2; CP=$3; BR=$4
WT=/workspace/swarm/wt/gemini/lab04-fu
BASE=8acdc9937c8488b28061f2bc06aacf20b1936ec9
L=lab-04-research-assistant
SEAT=/workspace/swarm/wt/gemini/lab04-fu-seat
for v in EX CP BR; do eval "case \"$$v\" in /*) ;; *) eval "$v=\$SEAT/\$$v";; esac"; done; rm -rf "$EX" "$CP" "$BR"; mkdir -p "$EX" "$BR"
git -C $WT archive "$C" | tar -x -C "$EX"
git -C $WT archive $BASE | tar -x -C "$BR"
cp -a "$EX" "$CP"
echo "# Clean git archive export of $(git -C $WT rev-parse $C), run $(date '+%F %T %Z')"
export PYTHONDONTWRITEBYTECODE=1
cd "$EX" || exit 9
echo "## A1 WP-1 checker"
python3 -B $L/tests/check_question_set.py; echo "exit=$?"
echo "## A2 tests on the fresh export, before the WP-3 and WP-4 runs"
for d in tests/tests wp2 wp3 wp4 wp5 wp6 fu; do
  case $d in tests/tests) p=$L/tests/tests;; *) p=$L/tests/$d;; esac
  [ -d "$p" ] || { echo "## $p missing"; continue; }
  echo "## unittest discover -s $p"; python3 -B -m unittest discover -s $p 2>&1 | grep -E '^(Ran|OK|FAILED|FAIL:|ERROR:)'
done
echo "## A3 A4 runs on a disposable copy of the export, and the base rerun"
( cd "$BR" && python3 -B $L/src/run_wp2.py . >/dev/null; echo "base run_wp2 exit=$?"; python3 -B $L/src/run_wp3.py . >/dev/null; echo "base run_wp3 exit=$?"; python3 -B $L/src/run_wp4.py . >/dev/null; echo "base run_wp4 exit=$?" )
cd "$CP"
python3 -B $L/src/run_wp2.py . >/dev/null; echo "run_wp2 exit=$?"
python3 -B $L/src/run_wp3.py . >/dev/null; echo "run_wp3 exit=$?"
python3 -B $L/src/run_wp4.py . >/dev/null; echo "run_wp4 exit=$?"
for f in wp2-drafts.json wp2-search-fetch-log.jsonl wp4-drafts.json wp3-results.json wp3-verifier.json wp4-results.json wp4-verifier.json wp4-search-fetch-log.jsonl; do
  cmp -s "$BR/$L/outputs/$f" $L/outputs/$f && echo "$f == base rerun" || echo "$f DIFFERS from base rerun"
  git -C $WT show "$BASE:$L/outputs/$f" | cmp -s - $L/outputs/$f && echo "$f == base committed" || echo "$f differs from base committed"
done
ls $L/outputs
if [ -f $L/outputs/wp4-case-logs.jsonl ]; then
  echo "## A11 case logs"
  cmp -s $L/outputs/wp4-case-logs.jsonl "$EX/$L/outputs/wp4-case-logs.jsonl" && echo "regenerated wp4-case-logs.jsonl == committed" || echo "regenerated wp4-case-logs.jsonl differs from committed (or not committed)"
  sha256sum $L/outputs/wp4-case-logs.jsonl
  python3 - $L <<'PY'
import json, sys
L = sys.argv[1]
recs = [json.loads(l) for l in open(L + "/outputs/wp4-case-logs.jsonl")]
print("case log lines:", len(recs), [r["case_id"] for r in recs])
nine = ["WP3-W01","WP3-W02","WP3-W03","WP3-W04","WP3-S01","WP3-S02","WP3-S03","WP3-S04","WP3-S05"]
by = {r["case_id"]: r["events"] for r in recs}
for c in nine:
    ev = by.get(c, [])
    print("  ", c, "searches", sum(e["event"] == "search" for e in ev), "fetches", sum(e["event"] == "fetch" for e in ev))
PY
else
  echo "## A11 case logs: wp4-case-logs.jsonl MISSING"
fi
echo "## A6 WP3-W03 and WP3-W04"
python3 - $L <<'PY'
import json, sys
L = sys.argv[1]
for f in ("wp3-results.json", "wp4-results.json"):
    d = json.load(open(L + "/outputs/" + f))
    for c in ("WP3-W03", "WP3-W04"):
        q = d["cases"]["questions"][c]
        print(f, c, q["status"], json.dumps(q["answer"]), q.get("wording"))
v = json.load(open(L + "/outputs/wp4-verifier.json"))
print("verdict rows for WP3-W03/W04:", [r for r in v["verdicts"] if r["id"] in ("WP3-W03", "WP3-W04")])
PY
cd "$EX"
echo "## A5 committed records"
sha256sum $L/outputs/wp5-measurement.json $L/outputs/wp6-measurement.json
for f in wp5-measurement.json wp6-measurement.json; do git -C $WT show "$BASE:$L/outputs/$f" | cmp -s - $L/outputs/$f && echo "$f unchanged vs base" || echo "$f CHANGED"; done
echo "## A8 negated conflict probe (carried state)"
python3 -B $SEAT/probe/probe_conflict.py $L
echo "## A9 lexical probes"
python3 -B $SEAT/probe/lexical_probe.py $L
if [ -f $L/tests/fu/check_fu_opposing.py ]; then echo "## A12 L04-5 check"; python3 -B $L/tests/fu/check_fu_opposing.py | python3 -c "import json,sys; d=json.load(sys.stdin); print('opposing_count', d['opposing_count'], 'contradicts_count', d['contradicts_count'])"; fi
echo "## A14 scope"
git -C $WT diff --name-status $BASE $C
for f in tests/question-set.json tests/golden-subset.lock.json tests/check_question_set.py tests/wp3-cases.json; do git -C $WT diff --quiet $BASE $C -- $L/$f && echo "unchanged $f" || echo "CHANGED $f"; done
git -C $WT diff --quiet $BASE $C -- $L/corpus && echo "unchanged corpus/" || echo "CHANGED corpus/"
git -C $WT diff --quiet $BASE $C -- $L/docs/engineering/returns $L/docs/engineering/lab04-wp1-preregistration.md $L/docs/engineering/lab04-wp2-preregistration.md $L/docs/engineering/lab04-wp3-preregistration.md $L/docs/engineering/lab04-wp4-preregistration.md $L/docs/engineering/lab04-wp5-preregistration.md $L/docs/engineering/lab04-wp6-preregistration.md && echo "unchanged earlier returns, evidence, pre-registrations" || echo "CHANGED earlier records"
git -C $WT diff --quiet $BASE $C -- $L/outputs/wp2-drafts.json $L/outputs/wp2-search-fetch-log.jsonl $L/outputs/wp3-results.json $L/outputs/wp3-verifier.json $L/outputs/wp4-drafts.json $L/outputs/wp4-results.json $L/outputs/wp4-verifier.json $L/outputs/wp4-search-fetch-log.jsonl $L/outputs/wp5-measurement.json $L/outputs/wp6-measurement.json && echo "unchanged earlier committed outputs" || echo "CHANGED earlier outputs"
git -C $WT diff --quiet $BASE $C -- $L/tests/tests $L/tests/wp2 $L/tests/wp3 $L/tests/wp4/test_adapter_contract.py $L/tests/wp4/test_wp4.py $L/tests/wp5 $L/tests/wp6 && echo "unchanged earlier tests" || echo "CHANGED earlier tests"
git -C $WT diff --quiet $BASE $C -- $L/src/score_wp3 $L/src/score_wp4 && echo "unchanged scorers" || echo "CHANGED scorers"
git -C $WT diff --quiet $BASE $C -- .github README.md lab-01-document-assistant lab-02-voice-receptionist lab-03-invoice-processing lab-05-evaluation-platform && echo "unchanged paths outside lab-04" || echo "CHANGED outside lab-04"
echo "## A9 case ids in changed src lines"
git -C $WT diff $BASE $C -- $L/src | grep -E '^\+' | grep -nE 'WP3-|W0[34]'; echo "grep exit=$? (1 means no match)"
echo "## A15 diff lines that mention bar, floor, threshold"
git -C $WT diff $BASE $C | grep -E '^\+' | grep -niE 'bar|floor|threshold' | sed -E 's/^(.{220}).*/\1/'
git -C $WT diff --numstat $BASE $C | awk '{a+=$1} END {print "added lines", a}'
git -C $WT diff --name-only $BASE $C | while read f; do git -C $WT cat-file -s "$C:$f" | awk -v f="$f" '{print $1, f}'; done
echo "## commit order"
git -C $WT log --format='%H %ad %s' --date=iso $BASE..$C
