#!/bin/bash
# usage: acceptance.sh <head> <export dir> <disposable copy dir> <run2 dir>
HEAD=$1; EX=$2; CP=$3; R2=$4
WT=/workspace/swarm/wt/gemini/lab04-wp6
BASE=c9e108bc20bfd83a5a5761248265b3b7c836916f
PRE=debf8ae5b47e7b7465dd5bd42738a858b6d117dd
L=lab-04-research-assistant
rm -rf "$EX" "$CP" "$R2"; mkdir -p "$EX" "$R2"
git -C $WT archive "$HEAD" | tar -x -C "$EX"
cp -a "$EX" "$CP"
echo "# Clean git archive export of $(git -C $WT rev-parse $HEAD), run $(date '+%F %T %Z')"
echo "# export: git archive $HEAD | tar -x -C $EX"
cd "$EX" || exit 9
export PYTHONDONTWRITEBYTECODE=1
echo "## A1 WP-1 checker"
echo "\$ python3 -B $L/tests/check_question_set.py"; python3 -B $L/tests/check_question_set.py; echo "exit=$?"
for d in tests/tests wp2 wp3 wp4 wp5 wp6; do
  case $d in tests/tests) p=$L/tests/tests;; *) p=$L/tests/$d;; esac
  echo "## A2 unittest discover -s $p"; python3 -B -m unittest discover -s $p 2>&1 | tail -n 3
done
echo "## A3 WP-2 run, A4 WP-3 and WP-4 runs (disposable copy of the export)"
cd "$CP"
python3 -B $L/src/run_wp2.py . > /dev/null; echo "run_wp2 exit=$?"
python3 -B $L/src/run_wp3.py . > /tmp/l04wp6-wp3.out; echo "run_wp3 exit=$?"; cat /tmp/l04wp6-wp3.out
python3 -B $L/src/run_wp4.py . > /tmp/l04wp6-wp4.out; echo "run_wp4 exit=$?"; cat /tmp/l04wp6-wp4.out
for f in wp2-drafts.json wp2-search-fetch-log.jsonl wp3-results.json wp3-verifier.json wp4-drafts.json wp4-results.json wp4-verifier.json wp4-search-fetch-log.jsonl; do
  git -C $WT show "$BASE:$L/outputs/$f" | cmp -s - $L/outputs/$f && echo "$f regenerated == base committed" || echo "$f regenerated DIFFERS from base committed"
done
python3 - "$L" <<'PY'
import json, subprocess, sys
L = sys.argv[1]
WT = "/workspace/swarm/wt/gemini/lab04-wp6"
def base(f):
    return json.loads(subprocess.run(["git", "-C", WT, "show", "c9e108bc:" + L + "/outputs/" + f], capture_output=True, text=True, check=True).stdout)
def walk(a, b, p, out):
    if type(a) != type(b): out.append(p); return
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out.append(p + "/" + k)
            else: walk(a[k], b[k], p + "/" + k, out)
    elif isinstance(a, list):
        if len(a) != len(b): out.append(p + "[len %d->%d]" % (len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)): walk(x, y, p + "[%d]" % i, out)
    elif a != b: out.append(p)
for f in ("wp3-results.json", "wp3-verifier.json", "wp4-results.json", "wp4-verifier.json"):
    b, n = base(f), json.load(open(L + "/outputs/" + f))
    out = []; walk(b, n, "", out)
    print(f, "diff paths:", len(out))
    for d in out: print("   ", d)
    for grp in ("cases",):
        if grp in b:
            for cid in ("WP3-W03", "WP3-W04"):
                q0, q1 = b[grp]["questions"].get(cid), n[grp]["questions"].get(cid)
                if q0: print("   ", cid, "before", q0["status"], json.dumps(q0.get("answer")), q0.get("wording"), "after", q1["status"], json.dumps(q1.get("answer")), q1.get("wording"))
    if "verdicts" in b:
        from collections import Counter
        cb = Counter(v["id"] for v in b["verdicts"]); cn = Counter(v["id"] for v in n["verdicts"])
        print("    verdict rows removed by id:", {k: cb[k] - cn.get(k, 0) for k in cb if cb[k] != cn.get(k, 0)})
        print("    other verdict rows identical and in order:", [v for v in b["verdicts"] if v["id"] not in ("WP3-W03", "WP3-W04")] == n["verdicts"])
PY
cd "$EX"
echo "## A5 committed WP-5 record"
sha256sum $L/outputs/wp5-measurement.json
git -C $WT diff --quiet $BASE $HEAD -- $L/outputs/wp5-measurement.json && echo "wp5-measurement.json unchanged vs base" || echo "wp5-measurement.json CHANGED"
echo "## WP-5 command on the export, output to the new WP-6 file path in a temp dir"
echo "\$ python3 -B $L/src/measure_wp5.py . --output $R2/wp6-rerun.json"; python3 -B $L/src/measure_wp5.py . --output "$R2/wp6-rerun.json"; echo "exit=$?"
cmp -s "$R2/wp6-rerun.json" $L/outputs/wp6-measurement.json && echo "rerun == committed outputs/wp6-measurement.json" || echo "rerun DIFFERS from outputs/wp6-measurement.json"
echo "\$ python3 -B $L/src/measure_wp5.py . --output $R2/wp6-rerun2.json"; python3 -B $L/src/measure_wp5.py . --output "$R2/wp6-rerun2.json" > /dev/null; echo "exit=$?"
cmp -s "$R2/wp6-rerun.json" "$R2/wp6-rerun2.json" && echo "two reruns byte-identical" || echo "two reruns DIFFER"
sha256sum $L/outputs/wp6-measurement.json
sha256sum $L/outputs/wp5-measurement.json
echo "## A6 A7 A8 negated rows, claims, consistency, inputs: committed WP-5 record vs new WP-6 file"
python3 - "$L" <<'PY'
import json, sys
L = sys.argv[1]
a = json.load(open(L + "/outputs/wp5-measurement.json")); b = json.load(open(L + "/outputs/wp6-measurement.json"))
for name, d in (("WP-5 committed", a), ("WP-6 new", b)):
    print(name, "bar", json.dumps(d["bar"]), "| comparison", d["comparison"])
    for g in ("baseline", "cases"):
        G = d["groups"][g]
        print("  ", g, "claims", {k: G["claims"][k] for k in ("supported", "total", "n", "interval")}, "conflicts", {k: G["conflicts"][k] for k in ("found", "complete", "present")}, "mismatch_ids", G["mismatch_ids"])
    for x in d["negated_questions"]:
        print("  ", x["id"], x["kind"], x["status"], json.dumps(x["answer"]), x["wording"], x["supported"], "/", x["total"], [v["verdict"] for v in x["verdicts"]])
    c = d["consistency"]; print("   consistency", {k: c[k] for k in c if k not in ("committed", "measured")})
print("inputs equal:", a["inputs"] == b["inputs"])
for k in a["inputs"]: print("   ", k, a["inputs"][k] == b["inputs"][k])
print("provenance", a["provenance"]["counts"], b["provenance"]["counts"])
# non-negated check: every row other than WP3-W03/W04
ra = {r["id"]: r for r in a["rows"]}; rb = {r["id"]: r for r in b["rows"]}
changed = [i for i in ra if ra[i] != rb.get(i)]
print("rows", len(ra), len(rb), "changed rows:", changed)
for i in changed:
    keys = sorted(k for k in set(ra[i]) | set(rb[i]) if ra[i].get(k) != rb[i].get(k))
    print("   ", i, "changed keys", keys)
neg = 0
for d in (a,):
    for x in d["negated_questions"]:
        if x["id"] in ("WP3-W03", "WP3-W04") and x["status"] == "answered" and any(v["verdict"] == "supports" for v in x["verdicts"]): neg += 1
negb = sum(1 for x in b["negated_questions"] if x["id"] in ("WP3-W03", "WP3-W04") and x["status"] == "answered" and any(v["verdict"] == "supports" for v in x["verdicts"]))
print("negated cases with a positive answer marked supports: base", neg, "head", negb)
PY
echo "## A9 case-id search in changed code"
git -C $WT diff $BASE $HEAD -- $L/src | grep -nE '^\+' | grep -nE 'WP3-W0[34]|WP3-' ; echo "grep exit=$? (1 means no match)"
git -C $WT diff $BASE $HEAD -- $L/src | grep -E '^\+' | grep -nE 'W0[34]' ; echo "grep exit=$? (1 means no match)"
echo "## A10 L04-2 literal name"
grep -n "BASELINE_QUESTIONS_FILE" $L/src/measure_wp5.py
grep -nE '"[^"]*"\s*\+\s*"' $L/src/measure_wp5.py; echo "concat grep exit=$? (1 means no match)"
sed -n 129,131p $L/tests/wp2/test_wp2.py
echo "## A16 diff lines that mention bar, floor, threshold"
git -C $WT diff $BASE $HEAD | grep -E '^\+' | grep -niE 'bar|floor|threshold' | sed -E 's/^(.{220}).*/\1/'
echo "## A14 ground truth reads"
( cd $L
echo "-- top-level src files that name question-set.json:"; grep -ln 'question-set.json' src/*.py
echo "-- files under src/ that name ground_truth:"; grep -ln 'ground_truth' src/*.py src/*/*.py
echo "-- loop and drafter imports:"; grep -nE '^(from|import) ' src/wp4_loop.py src/drafter.py src/wp2_loop.py src/search_adapter.py src/fake_search.py src/verify_wp3.py
echo "-- wp6 tests open question-set:"; grep -n 'question-set' tests/wp6/test_wp6.py )
echo "## A15 scope"
git -C $WT diff --name-status $BASE $HEAD
for f in tests/question-set.json tests/golden-subset.lock.json tests/check_question_set.py tests/wp3-cases.json; do git -C $WT diff --quiet $BASE $HEAD -- $L/$f && echo "unchanged $f" || echo "CHANGED $f"; done
git -C $WT diff --quiet $BASE $HEAD -- $L/corpus && echo "unchanged corpus/" || echo "CHANGED corpus/"
for f in docs/engineering/lab04-wp1-preregistration.md docs/engineering/lab04-wp2-preregistration.md docs/engineering/lab04-wp3-preregistration.md docs/engineering/lab04-wp4-preregistration.md docs/engineering/lab04-wp5-preregistration.md docs/engineering/returns/RT-L04-WP1-return.md docs/engineering/returns/RT-L04-WP2-return.md docs/engineering/returns/RT-L04-WP3-return.md docs/engineering/returns/RT-L04-WP4-return.md docs/engineering/returns/RT-L04-WP5-return.md; do git -C $WT diff --quiet $BASE $HEAD -- $L/$f && echo "unchanged $f" || echo "CHANGED $f"; done
git -C $WT diff --quiet $BASE $HEAD -- $L/docs/engineering/returns/evidence $L/docs/engineering/returns/evidence-wp2 $L/docs/engineering/returns/evidence-wp3 $L/docs/engineering/returns/evidence-wp4 $L/docs/engineering/returns/evidence-wp5 && echo "unchanged earlier evidence folders" || echo "CHANGED earlier evidence"
git -C $WT diff --quiet $BASE $HEAD -- $L/outputs/wp2-drafts.json $L/outputs/wp2-search-fetch-log.jsonl $L/outputs/wp3-results.json $L/outputs/wp3-verifier.json $L/outputs/wp4-drafts.json $L/outputs/wp4-results.json $L/outputs/wp4-verifier.json $L/outputs/wp4-search-fetch-log.jsonl $L/outputs/wp5-measurement.json && echo "unchanged earlier committed outputs" || echo "CHANGED earlier outputs"
echo "pre-registration unchanged since its commit:"; git -C $WT diff --quiet $PRE $HEAD -- $L/docs/engineering/lab04-wp6-preregistration.md && echo yes || echo NO
echo "## amendments: tests/wp5 diff vs base"
git -C $WT diff $BASE $HEAD -- $L/tests/wp5/test_wp5.py
echo "## tests/wp2 diff vs base"
git -C $WT diff $BASE $HEAD -- $L/tests/wp2/test_wp2.py
git -C $WT diff --numstat $BASE $HEAD | awk '{a+=$1} END {print "added lines", a}'
git -C $WT diff --name-only $BASE $HEAD | while read f; do git -C $WT cat-file -s "$HEAD:$f" | awk -v f="$f" '{print $1, f}'; done
echo "## commit order"
git -C $WT log --format='%H %ad %s' --date=iso $BASE..$HEAD
