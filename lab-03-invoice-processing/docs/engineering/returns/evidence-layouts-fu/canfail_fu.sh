#!/bin/bash
# L03-LAYOUTS-FU can-fail proofs in scratch copies. usage: canfail_fu.sh <head> <scratch> <probe-dir>
set -u
HEAD=$1; X=$(realpath -m "$2"); P=$(realpath "$3"); W=/workspace/swarm/wt/gemini/lab03-layouts-fu; B=decf057797390f1067b5d189bb0c8e7b81cbdd59
L=lab-03-invoice-processing
export PYTHONDONTWRITEBYTECODE=1
rm -rf "$X"; mkdir -p "$X/a" "$X/b"
git -C $W archive "$HEAD" | tar -x -C "$X/a"
git -C $W archive "$HEAD" | tar -x -C "$X/b"
echo "scratch copies: git archive $HEAD | tar -x ; head $(git -C $W rev-parse $HEAD)"
echo; echo "== (a) RED: base src/layout_adapter.py from $B in a scratch copy of the head, with the head tests =="
cd "$X/a"
git -C $W show $B:$L/src/layout_adapter.py > $L/src/layout_adapter.py
echo "scratch adapter sha256: $(sha256sum $L/src/layout_adapter.py | cut -c1-64)"
echo "base adapter sha256:    $(git -C $W show $B:$L/src/layout_adapter.py | sha256sum | cut -c1-64)"
echo "head test file sha256:  $(sha256sum $L/tests/test_layouts_fu.py | cut -c1-64)"
echo "\$ python3 -B $P/probes_fu.py $L"; python3 -B $P/probes_fu.py $L | grep -E "^F2 LAY-[135] \+|^F3 'Currency: XXX' \+ extra item|^F3 base|^F2"
echo "\$ python3 -B -m unittest -v $L/tests/test_layouts_fu.py"; python3 -B -m unittest -v $L/tests/test_layouts_fu.py > $X/a-tests.txt 2>&1; rc=$?; grep -E " \.\.\. |^(FAIL|ERROR):|^(Ran|OK|FAILED)" $X/a-tests.txt; echo "exit=$rc"
echo "\$ python3 -B -m unittest discover -s $L/tests"; python3 -B -m unittest discover -s $L/tests > $X/a-disc.txt 2>&1; rc=$?; grep -E '^(FAIL|ERROR):|^(Ran|OK|FAILED)' $X/a-disc.txt; echo "exit=$rc"
echo "\$ python3 -B -m unittest $L/tests/test_layouts.py (earlier layout tests on the base adapter)"; python3 -B -m unittest $L/tests/test_layouts.py 2>&1 | grep -E '^(Ran|OK|FAILED)'
echo; echo "== (b) GREEN: the head, unmodified =="
cd "$X/b"
echo "adapter sha256: $(sha256sum $L/src/layout_adapter.py | cut -c1-64)"
echo "\$ python3 -B $P/probes_fu.py $L"; python3 -B $P/probes_fu.py $L | grep -E "^F2 LAY-[135] \+|^F3 'Currency: XXX' \+ extra item|^F3 base|^F2"
echo "\$ python3 -B -m unittest -v $L/tests/test_layouts_fu.py"; python3 -B -m unittest -v $L/tests/test_layouts_fu.py > $X/b-tests.txt 2>&1; rc=$?; grep -E " \.\.\. |^(FAIL|ERROR):|^(Ran|OK|FAILED)" $X/b-tests.txt; echo "exit=$rc"
echo "\$ python3 -B -m unittest discover -s $L/tests"; python3 -B -m unittest discover -s $L/tests > $X/b-disc.txt 2>&1; rc=$?; grep -E '^(FAIL|ERROR):|^(Ran|OK|FAILED)' $X/b-disc.txt; echo "exit=$rc"
