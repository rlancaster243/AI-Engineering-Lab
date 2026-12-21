#!/usr/bin/env python3
"""Lab 05 follow-up packet: mutation measurement and can-fail proofs (a) and (b). Stdlib only.

  python3 -B canfail_lab05_fu.py

Every change goes in a scratch copy of the lab under a temp directory. Nothing in the lab folder is
written. The base calibration.py comes from the committed copy docs/engineering/fu-base-versions/calibration.py.base
(sha256-pinned below, a byte copy of `git show b986f9e9...:lab-05-evaluation-platform/src/calibration.py`), so the
script needs no repository. Measurement: the four mutations of plan section 3.2, run against the pair
(test_canfail, test_wp6_record_probes) and against the pair plus test_fu_probe_pin. Proof (a): remove the pin
logic. Proof (b): restore the base backstop. Exit 0 when the measurement and both proofs came out as expected.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

import evidence as ev
import records

LAB = ev.LAB_DIR
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
BASE_CAL = "docs/engineering/fu-base-versions/calibration.py.base"
BASE_CAL_SHA = "50afb352ae027dd65094698235d6bc1ed606a87400cb599ce2db9d1c35f198ac"
WP6_REC = "docs/engineering/returns/evidence/wp6-hardening-record.json"
SUITE = "src/canfail_suite.py"
PIN = "src/tests/test_fu_probe_pin.py"
PAIR = ["test_canfail", "test_wp6_record_probes"]
PIN_MOD = ["test_fu_probe_pin"]
BACKSTOP_MOD = ["test_fu_backstop"]
MUTATIONS = ["1 committed CF-FU4 label to INFERRED", "2 fresh probe observed_signal with a suffix",
             "3 extra top-level key in the fresh record", "4 reordered probe rows"]


def _ignore(_d, names):
    return [n for n in names if n in ("__pycache__", ".git") or n.endswith(".pyc")]


def _copy_lab(work, name):
    lab = os.path.join(work, name, "lab")
    shutil.copytree(LAB, lab, ignore=_ignore)
    return lab


def _replace(lab, rel, old, new):
    path = os.path.join(lab, *rel.split("/"))
    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit("plant anchor not found exactly once in %s: %r" % (rel, old))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(old, new))


def mutate(lab, n):
    """Apply mutation n (1 to 4) in the scratch copy."""
    if n == 1:
        path = os.path.join(lab, *WP6_REC.split("/"))
        with open(path, "rb") as f:
            rec = json.loads(f.read().decode("utf-8"))
        hit = [c for c in rec["canfail_on_head"]["cases"] if c["case_id"] == "CF-FU4"]
        hit[0]["label"] = "INFERRED"
        with open(path, "wb") as f:
            f.write(records.canonical_bytes(rec))
    elif n == 2:
        _replace(lab, SUITE, '"observed_signal": observed,',
                 '"observed_signal": observed + (" SUFFIX" if case_id in ("CF-FU3", "CF-FU4", "CF-FU6") else ""),')
    elif n == 3:
        _replace(lab, SUITE, '        "schema": SCHEMA_CANFAIL,\n', '        "schema": SCHEMA_CANFAIL,\n        "extra_key": 1,\n')
    elif n == 4:
        _replace(lab, SUITE, '        "cases": rows,\n',
                 '        "cases": [r for r in rows if r["case_id"] in ("CF-FU3", "CF-FU4", "CF-FU6")][::-1]'
                 ' + [r for r in rows if r["case_id"] not in ("CF-FU3", "CF-FU4", "CF-FU6")],\n')


def remove_pin_logic(lab):
    """Remove the pin logic in the scratch copy: the function returns [] at once, and the two direct live tests
    (field by field, suite order) do nothing."""
    _replace(lab, PIN, "    problems = []\n", "    return []  # planted: pin logic removed (scratch copy only)\n    problems = []\n")
    path = os.path.join(lab, *PIN.split("/"))
    with open(path, "a", encoding="utf-8", newline="") as f:
        f.write("\n\nfor _n in (\"test_each_pinned_field_of_each_probe_is_equal\", \"test_fresh_case_ids_are_in_suite_order\"):"
                "\n    setattr(ProbePin, _n, lambda self: None)  # planted (scratch copy only)\n")


def run_tests(lab, modules):
    """(ok, summary line) of `python3 -B -m unittest <modules>` run from the scratch src/tests."""
    p = subprocess.run([sys.executable, "-B", "-m", "unittest"] + modules, capture_output=True, text=True, env=ENV,
                       cwd=os.path.join(lab, "src", "tests"))
    lines = [x for x in (p.stdout + p.stderr).strip().splitlines() if x.startswith(("Ran ", "OK", "FAILED"))]
    return p.returncode == 0, " ".join(lines)


def failing_names(lab, modules, kinds=("FAIL: ", "ERROR: ")):
    """Each failing test once. A test with any FAIL line counts as FAIL, even if it also has an ERROR line (a
    subTest can do both); a test that only has ERROR lines counts as ERROR. kinds picks which label to return."""
    p = subprocess.run([sys.executable, "-B", "-m", "unittest"] + modules, capture_output=True, text=True, env=ENV,
                       cwd=os.path.join(lab, "src", "tests"))
    lines = (p.stdout + p.stderr).splitlines()
    fails = {x.split(" ", 2)[1] for x in lines if x.startswith("FAIL: ")}
    errors = {x.split(" ", 2)[1] for x in lines if x.startswith("ERROR: ")} - fails
    out = set()
    if "FAIL: " in kinds:
        out |= fails
    if "ERROR: " in kinds:
        out |= errors
    return sorted(out)


def count_set_a(lab):
    code = "import test_fu_backstop as t; print(t.count_set_a_passing(), len(t.SET_A))"
    p = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=ENV,
                       cwd=os.path.join(lab, "src", "tests"))
    a, n = (p.stdout.split() + ["?", "?"])[:2]
    return a, n


def measurement(work):
    print("MEASUREMENT: four mutations, each in its own scratch copy (the pair is test_canfail + test_wp6_record_probes)")
    pair_fail = both_fail = 0
    ok = True
    lab = _copy_lab(work, "m0")
    base_ok, base_line = run_tests(lab, PAIR + PIN_MOD)
    print("control (no mutation): pair + pin: %s -> %s" % (base_line, "green" if base_ok else "RED"))
    ok = ok and base_ok
    for n in range(1, 5):
        lab = _copy_lab(work, "m%d" % n)
        mutate(lab, n)
        pair_ok, pair_line = run_tests(lab, PAIR)
        pin_ok, pin_line = run_tests(lab, PIN_MOD)
        pair_fail += 0 if pair_ok else 1
        both_fail += 0 if (pair_ok and pin_ok) else 1
        print("mutation %s" % MUTATIONS[n - 1])
        print("   command: python3 -B -m unittest %s   (scratch copy) -> %s" % (" ".join(PAIR), pair_line))
        if not pair_ok:
            print("   pair failing tests: %s" % "; ".join(failing_names(lab, PAIR)))
        print("   command: python3 -B -m unittest %s   (scratch copy) -> %s" % (" ".join(PIN_MOD), pin_line))
        if not pin_ok:
            print("   pin failing tests: %s" % "; ".join(failing_names(lab, PIN_MOD)))
        ok = ok and not pin_ok
    print("counts: the pair fails %d of 4 mutations; the pair plus the new test fails %d of 4" % (pair_fail, both_fail))
    return ok and both_fail == 4, pair_fail, both_fail


def proof_a(work):
    print("(a) remove the new pin logic (probe_pin_problems returns [] and the two direct live tests do nothing): "
          "the missed mutations pass again")
    ok = True
    for n in range(1, 5):
        lab = _copy_lab(work, "a%d" % n)
        mutate(lab, n)
        remove_pin_logic(lab)
        pair_ok, pair_line = run_tests(lab, PAIR)
        pin_ok, pin_line = run_tests(lab, PIN_MOD)
        names = failing_names(lab, PIN_MOD)
        live = [x for x in ("test_fresh_probe_rows_match_the_committed_wp6_record",
                            "test_each_pinned_field_of_each_probe_is_equal",
                            "test_fresh_case_ids_are_in_suite_order") if x in names]
        print("mutation %s" % MUTATIONS[n - 1])
        print("   command: python3 -B -m unittest %s   (scratch copy, logic removed) -> %s" % (" ".join(PIN_MOD), pin_line))
        print("   live pin tests that failed: %s; in-memory mutation tests that failed: %s" % (
            ", ".join(live) or "none", ", ".join(x for x in names if x not in live) or "none"))
        print("   command: python3 -B -m unittest %s   (scratch copy) -> %s" % (" ".join(PAIR), pair_line))
        caught = bool(live) or not pair_ok
        print("   mutation %s with the pin logic removed" % ("still caught (by the pair)" if caught else "PASSES again (not caught)"))
        ok = ok and not live and (pair_ok if n != 4 else not pair_ok) and not pin_ok
    print("expected: with the logic removed the live pin tests pass for every mutation (mutations 1, 2, 3 pass again in the "
          "pair too; mutation 4 stays caught by the pair), and the in-memory tests go red -> %s"
          % ("RED as expected" if ok else "NOT as expected (gap)"))
    return ok


def proof_b(work):
    print("(b) restore the base backstop (calibration.py from the committed base copy): the WP-4 example names pass again")
    with open(os.path.join(LAB, *BASE_CAL.split("/")), "rb") as f:
        data = f.read()
    if hashlib.sha256(data).hexdigest() != BASE_CAL_SHA:
        print("output: committed base copy does not match its pinned sha256")
        return False
    head = _copy_lab(work, "b_head")
    h_pass, n = count_set_a(head)
    h_ok, h_line = run_tests(head, BACKSTOP_MOD)
    print("head: command: python3 -B -m unittest test_fu_backstop -> %s; set A names that pass: %s of %s" % (h_line, h_pass, n))
    lab = _copy_lab(work, "b_base")
    with open(os.path.join(lab, "src", "calibration.py"), "wb") as f:
        f.write(data)
    print("planted: in the scratch copy, src/calibration.py is the base version (%s, sha256-pinned)" % BASE_CAL)
    b_pass, n = count_set_a(lab)
    bk_ok, bk_line = run_tests(lab, BACKSTOP_MOD)
    cal_ok, cal_line = run_tests(lab, ["test_calibration"])
    print("base: command: python3 -B -m unittest test_fu_backstop -> %s" % bk_line)
    print("base: tests with a FAIL line (the base accepts names these tests reject, or lacks the compact-seat check; a test is listed once, here or below): %s"
          % "; ".join(failing_names(lab, BACKSTOP_MOD, ("FAIL: ",))))
    print("base: tests that only ERROR (no FAIL line; the base has no agent_rule, _tokens, or _simp to call): %s"
          % "; ".join(failing_names(lab, BACKSTOP_MOD, ("ERROR: ",))))
    print("base: set A names that pass: %s of %s" % (b_pass, n))
    print("base: command: python3 -B -m unittest test_calibration -> %s" % cal_line)
    ok = h_ok and h_pass == "0" and b_pass == "21" and not bk_ok and cal_ok
    print("expected: head 0 of 22 pass and test_fu_backstop green; base 21 of 22 pass and test_fu_backstop red; "
          "test_calibration green on both -> %s" % ("RED as expected" if ok else "NOT as expected (gap)"))
    return ok


def main():
    with tempfile.TemporaryDirectory(prefix="l05-fu-proof-") as work:
        m_ok, pair_fail, both_fail = measurement(work)
        print()
        a_ok = proof_a(work)
        print()
        b_ok = proof_b(work)
    print()
    print("measurement: pair fails %d of 4, pair plus new test fails %d of 4 -> %s" % (pair_fail, both_fail, "as expected" if m_ok else "GAP"))
    print("proof (a): %s" % ("red as expected" if a_ok else "GAP"))
    print("proof (b): %s" % ("red as expected" if b_ok else "GAP"))
    return 0 if (m_ok and a_ok and b_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
