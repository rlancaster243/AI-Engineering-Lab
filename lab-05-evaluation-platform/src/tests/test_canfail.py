import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import testsupport as ts
import canfail_suite as cs
import diff as diffmod
import evidence as ev
import run_lab05_wp3 as cmd
import validate

SCRIPT = os.path.join(ts.SRC, "run_lab05_wp3.py")
SELFPROOF = os.path.join(ts.SRC, "selfproof_lab05_wp3.py")
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
FROZEN = ev.DEFAULT_ROOT
COMMITTED = os.path.join(ts.LAB, "docs", "engineering", "returns", "evidence", "wp3-canfail-record.json")
IDS = ["CF-CTRL", "CF-EV-RH", "CF-EV-GR", "CF-EV-CV", "CF-REC-BLEND", "CF-REC-NOPQ", "CF-REC-MISSPAIR",
       "CF-REC-BASE", "CF-FROZEN", "CF-FU3", "CF-FU4", "CF-FU6"]


def tree_hashes(root):
    out = {}
    for d, _, files in os.walk(root):
        for n in files:
            p = os.path.join(d, n)
            with open(p, "rb") as f:
                out[os.path.relpath(p, root)] = hashlib.sha256(f.read()).hexdigest()
    return out


def run_cmd(out, *extra):
    return subprocess.run([sys.executable, "-B", SCRIPT, "--out", out] + list(extra),
                          capture_output=True, text=True, env=ENV)


class Suite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = tree_hashes(FROZEN)
        cls.rows = cs.run(FROZEN)
        cls.by = {r["case_id"]: r for r in cls.rows}
        cls.after = tree_hashes(FROZEN)

    def test_every_preregistered_case_runs_in_order(self):
        self.assertEqual([r["case_id"] for r in self.rows], IDS)
        self.assertEqual([c[0] for c in cs.CASES], IDS)

    def test_row_fields(self):
        for r in self.rows:
            self.assertEqual(set(r), {"case_id", "group", "required", "planted_change", "expected_signal",
                                      "observed_signal", "detected", "label", "outcome"})
            self.assertIsInstance(r["detected"], bool)

    def test_control_is_green(self):
        r = self.by["CF-CTRL"]
        self.assertTrue(r["detected"])
        self.assertIn("regressed rows: none", r["observed_signal"])

    def test_evidence_plants_regress_exactly_the_planted_pair(self):
        for cid, pair in (("CF-EV-RH", "Q01/retrieval_hit vs lab01-wp8-retrieval-best-arm"),
                          ("CF-EV-GR", "Q02/grounding vs lab01-wp6-generator-grounding"),
                          ("CF-EV-CV", "Q01/citation_valid vs lab01-wp6-generator-grounding")):
            r = self.by[cid]
            self.assertTrue(r["detected"], cid)
            self.assertIn("regressed rows: %s;" % pair, r["observed_signal"])
            self.assertEqual(r["label"], "OBSERVED")

    REASONS = {"CF-REC-BLEND": "blended or combined score key", "CF-REC-NOPQ": "no per_question rows",
               "CF-REC-MISSPAIR": "missing a per-question row", "CF-REC-BASE": "baseline sha256 differs"}

    def test_record_plants_are_rejected_for_the_expected_reason(self):
        for cid in ("CF-REC-BLEND", "CF-REC-NOPQ", "CF-REC-MISSPAIR", "CF-REC-BASE"):
            self.assertTrue(self.by[cid]["detected"], cid)
            self.assertIn("validator rejected", self.by[cid]["observed_signal"])
            self.assertNotIn("not among the errors", self.by[cid]["observed_signal"])
            self.assertIn(self.REASONS[cid], self.by[cid]["observed_signal"])

    def test_frozen_case_refuses(self):
        r = self.by["CF-FROZEN"]
        self.assertTrue(r["detected"])
        self.assertIn("record written: no", r["observed_signal"])
        self.assertIn("REFUSING TO RUN: check_frozen.py exit", r["observed_signal"])
        self.assertIn("MISMATCH checker/output/wp6/mapping-generate.json", r["observed_signal"])
        self.assertIn("checker/output/wp6/mapping-generate.json", r["planted_change"])
        self.assertNotIn("rank.opt1", r["planted_change"])

    def test_frozen_case_uses_the_passed_frozen_root(self):
        with tempfile.TemporaryDirectory() as t:
            lab = os.path.join(t, "lab")
            shutil.copytree(ts.LAB, lab, ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"))
            shutil.rmtree(os.path.join(lab, "frozen", "lab-01"))  # the lab's own tree is not restored
            os.makedirs(os.path.join(lab, "frozen", "lab-01"))
            r = cs.case_frozen(os.path.join(t, "w"), FROZEN, lab)
            self.assertTrue(r["detected"], r["observed_signal"])
            self.assertIn("MISMATCH checker/output/wp6/mapping-generate.json", r["observed_signal"])

    def test_frozen_case_not_detected_for_another_refusal(self):
        with tempfile.TemporaryDirectory() as t:
            root = os.path.join(t, "root")
            ts.make_frozen(root, {"a.txt": b"one\n"})  # wrong manifest: refuses, but not via check_frozen
            os.makedirs(os.path.join(root, *"checker/output/wp6".split("/")))
            with open(os.path.join(root, *cs.FROZEN_PLANT.split("/")), "wb") as f:
                f.write(b"x\n")
            r = cs.case_frozen(os.path.join(t, "w"), root)
            self.assertFalse(r["detected"])

    def test_rejected_exception_is_not_a_rejection(self):
        with mock.patch.object(validate, "validate_file", side_effect=OSError("boom")):
            ok, obs, raised = cs._rejected("x", "some reason")
            self.assertFalse(ok)
            self.assertTrue(raised)
            self.assertIn("OSError", obs)
            self.assertIn("boom", obs)
            self.assertFalse(cs._rejected("x")[0])

    def test_probes_are_recorded_not_required(self):
        for cid in ("CF-FU3", "CF-FU4", "CF-FU6"):
            r = self.by[cid]
            self.assertFalse(r["required"])
            self.assertEqual(r["label"], "OBSERVED")
            self.assertEqual(r["outcome"], "detected" if r["detected"] else "grader_gap")

    def test_label_outcomes(self):
        self.assertEqual(cs._label("CF-EV-RH", True), "detected")
        for cid in ("CF-EV-RH", "CF-EV-GR", "CF-EV-CV", "CF-REC-BLEND", "CF-REC-NOPQ", "CF-REC-MISSPAIR",
                    "CF-REC-BASE", "CF-FU3", "CF-FU4", "CF-FU6"):
            self.assertEqual(cs._label(cid, False), "grader_gap", cid)
            self.assertEqual(cs._label(cid, False, True), "error", cid)
        self.assertEqual(cs._label("CF-CTRL", False), "control_red")
        self.assertEqual(cs._label("CF-FROZEN", False), "guard_failed")

    def test_base_plant_changes_content_not_length_only(self):
        with tempfile.TemporaryDirectory() as t:
            recs = os.path.join(t, "r")
            self.assertEqual(cs.build_wp2_records(FROZEN, recs)[0], 0)
            p = os.path.join(recs, cs.RET_JSON)
            before = json.load(open(p))
            cs._plant_base(recs)
            after = json.load(open(p))
            self.assertNotEqual(before, after)
            self.assertEqual(len(before["results"]), len(after["results"]))

    def test_control_red_outcome(self):
        # a control that goes red is a false alarm, not a grader gap
        with mock.patch.object(cs, "_regressed", lambda diffs: [(cs.RET_ID, "Q01", "retrieval_hit")]):
            ev_ = cs.ev.Evidence(FROZEN)
            with tempfile.TemporaryDirectory() as w:
                r = cs.case_control(ev_, cs._baselines(ev_), w)
        self.assertFalse(r["detected"])
        self.assertEqual(r["outcome"], "control_red")

    def test_guard_failed_outcome(self):
        # the planted change is not made, so the copy does not refuse and CF-FROZEN does not match
        with tempfile.TemporaryDirectory() as t, mock.patch.object(cs, "FROZEN_PLANT", "checker/output/wp6/mapping-generate.json"), \
                mock.patch.object(cs, "_wr", lambda *a, **k: None):
            r = cs.case_frozen(os.path.join(t, "w"), FROZEN)
        self.assertFalse(r["detected"])
        self.assertEqual(r["outcome"], "guard_failed")

    def test_validator_exception_is_error_outcome(self):
        with tempfile.TemporaryDirectory() as work:
            recs = os.path.join(work, "recs")
            self.assertEqual(cs.build_wp2_records(FROZEN, recs)[0], 0)
            with mock.patch.object(validate, "validate_file", side_effect=OSError("boom")):
                row = cs._record_case("CF-REC-BLEND", recs, work, cs._plant_blend, cs.RUN_JSON, "blended")
                probe = cs.case_probe_record("CF-FU3", recs, work, cs._plant_blend, "blended")
                ev_ = cs.ev.Evidence(FROZEN)
                evrow = cs.case_ev_rh(ev_, cs._baselines(ev_), work)
        for r in (row, probe, evrow):
            self.assertFalse(r["detected"])
            self.assertEqual(r["outcome"], "error")
            self.assertIn("boom", r["observed_signal"])
        rec = cs.build_record([row, probe, evrow], "0" * 64)
        self.assertEqual(rec["gap_case_ids"], [])
        self.assertEqual(rec["not_matched_case_ids"], [row["case_id"], probe["case_id"], evrow["case_id"]])

    def test_probe_other_reason_is_not_detected(self):
        with tempfile.TemporaryDirectory() as t:
            recs = os.path.join(t, "r")
            self.assertEqual(cs.build_wp2_records(FROZEN, recs)[0], 0)
            r = cs.case_probe_record("CF-FU3", recs, os.path.join(t, "w"), cs._plant_blend, "test_set")
            self.assertFalse(r["detected"])
            self.assertEqual(r["outcome"], "rejected_other_reason")
            self.assertIn("rejected for another reason", r["observed_signal"])

    def test_worktree_frozen_files_unchanged_after_suite(self):
        self.assertEqual(self.before, self.after)

    def test_no_blended_score_in_record(self):
        rec = cs.build_record(self.rows, "0" * 64)
        errs = []
        def walk(o):
            if isinstance(o, dict):
                validate._names(o, "canfail", errs)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(rec)
        self.assertEqual(errs, [])

    def test_committed_record_matches_a_fresh_record(self):
        if not os.path.exists(COMMITTED):
            self.skipTest("no committed record")
        # WP-6 L05-1 closed the three probe gaps. The committed WP-3 record is not rewritten (brief
        # rule 23), so a fresh record equals it for every case except CF-FU3, CF-FU4, and CF-FU6,
        # which are now detected. The WP-6 record holds the new values.
        fresh = cs.build_record(self.rows, cmd.wp2.PINNED_MANIFEST_SHA256)
        with open(COMMITTED, "rb") as f:
            old = json.loads(f.read().decode("utf-8"))
        probes = {"CF-FU3", "CF-FU4", "CF-FU6"}
        self.assertEqual([c for c in old["cases"] if c["case_id"] not in probes],
                         [c for c in fresh["cases"] if c["case_id"] not in probes])
        self.assertEqual({c["case_id"]: c["outcome"] for c in old["cases"] if c["case_id"] in probes},
                         {p: "grader_gap" for p in probes})
        self.assertEqual({c["case_id"]: c["outcome"] for c in fresh["cases"] if c["case_id"] in probes},
                         {p: "detected" for p in probes})
        for k in ("frozen_check", "method", "required_cases_all_detected", "schema"):
            self.assertEqual(old[k], fresh[k], k)
        self.assertEqual(old["gap_case_ids"], sorted(probes))
        self.assertEqual(fresh["gap_case_ids"], [])


class SuiteCanFail(unittest.TestCase):
    """The suite itself can go red: with a detection disabled, a planted miss is not detected."""

    def test_disabled_diff_detection_is_reported_as_not_detected(self):
        evidence = ev.Evidence(FROZEN)
        baselines = cs._baselines(evidence)
        with tempfile.TemporaryDirectory() as work, mock.patch.object(diffmod, "classify", lambda d, b, r: "unchanged"):
            for fn in (cs.case_ev_rh, cs.case_ev_gr, cs.case_ev_cv):
                row = fn(evidence, baselines, work)
                self.assertFalse(row["detected"], row["case_id"])
                self.assertEqual(row["label"], "OBSERVED")
                self.assertEqual(row["outcome"], "grader_gap")

    def test_scratch_scoring_that_drops_a_question_makes_control_not_detected(self):
        evidence = ev.Evidence(FROZEN)
        baselines = cs._baselines(evidence)
        real = cs.records.build_run_record

        def dropping(run_id, desc, scored, *a, **k):
            scored = {d: dict(v) if isinstance(v, dict) else v for d, v in scored.items()}
            rec = real(run_id, desc, scored, *a, **k)
            rec["results"] = [r for r in rec["results"] if not (r["question_id"] == "Q01" and r["dimension"] == "retrieval_hit")]
            return rec
        with tempfile.TemporaryDirectory() as work, mock.patch.object(cs.records, "build_run_record", dropping):
            row = cs.case_control(evidence, baselines, work)
        self.assertFalse(row["detected"], row["observed_signal"])
        self.assertEqual(row["outcome"], "control_red")
        self.assertIn("removed", row["observed_signal"])

    def test_scratch_scoring_that_changes_another_pair_is_not_an_evidence_hit(self):
        evidence = ev.Evidence(FROZEN)
        baselines = cs._baselines(evidence)
        # An extra improved/changed pair (not a regression) must still stop the evidence case from counting.
        orig_shape = cs._shape

        def shape_with_extra(b, d):
            out = orig_shape(b, d)
            out["not_unchanged"] = out["not_unchanged"] + [("x", "Q99", "grounding", "improved")]
            return out
        with tempfile.TemporaryDirectory() as work, mock.patch.object(cs, "_shape", shape_with_extra):
            row = cs.case_ev_rh(evidence, baselines, work)
        self.assertFalse(row["detected"], row["observed_signal"])

    def test_control_and_evidence_record_row_facts(self):
        by = {r["case_id"]: r["observed_signal"] for r in cs.run(FROZEN)}
        self.assertIn("rows not unchanged: none;", by["CF-CTRL"])
        self.assertIn("240 rows (240 expected)", by["CF-CTRL"])
        self.assertIn("rows not unchanged: Q01/retrieval_hit", by["CF-EV-RH"])

    def test_build_record_lists_gaps_and_flags_required(self):
        rec = cs.build_record([
            {"case_id": "A", "required": True, "detected": False, "outcome": "grader_gap"},
            {"case_id": "B", "required": False, "detected": False, "outcome": "rejected_other_reason"},
            {"case_id": "C", "required": True, "detected": True, "outcome": "detected"},
            {"case_id": "D", "required": True, "detected": False, "outcome": "control_red"},
            {"case_id": "E", "required": True, "detected": False, "outcome": "guard_failed"},
            {"case_id": "F", "required": True, "detected": False, "outcome": "error"}], "0" * 64)
        self.assertEqual(rec["gap_case_ids"], ["A", "B"])
        self.assertEqual(rec["not_matched_case_ids"], ["A", "B", "D", "E", "F"])
        self.assertFalse(rec["required_cases_all_detected"])

    def test_gap_in_required_case_exits_zero_via_command(self):
        with tempfile.TemporaryDirectory() as t:
            lab = os.path.join(t, "lab")
            shutil.copytree(ts.LAB, lab, ignore=shutil.ignore_patterns("__pycache__", ".git", "*.pyc"))
            dp = os.path.join(lab, "src", "diff.py")
            with open(dp, encoding="utf-8") as f:
                text = f.read()
            good = '    return "unchanged" if b == r else ("improved" if r > b else "regressed")'
            self.assertEqual(text.count(good), 1)
            with open(dp, "w", encoding="utf-8") as f:
                f.write(text.replace(good, '    return "unchanged"'))
            out = os.path.join(t, "out")
            p = subprocess.run([sys.executable, "-B", os.path.join(lab, "src", "run_lab05_wp3.py"), "--out", out],
                               capture_output=True, text=True, env=ENV)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(os.path.join(out, "wp3-canfail-record.json"), encoding="utf-8") as f:
                rec = json.load(f)
            self.assertFalse(rec["required_cases_all_detected"])
            for cid in ("CF-EV-RH", "CF-EV-GR", "CF-EV-CV"):
                self.assertIn(cid, rec["gap_case_ids"])
                self.assertIn("GRADER GAP " + cid, p.stdout)
                self.assertIn(cid, rec["not_matched_case_ids"])
            self.assertNotIn("CF-CTRL", rec["not_matched_case_ids"])

    def test_nested_guard_refuses_to_start_suite(self):
        with tempfile.TemporaryDirectory() as out:
            p = subprocess.run([sys.executable, "-B", SCRIPT, "--out", out], capture_output=True, text=True,
                               env=dict(ENV, **{cs.NESTED_ENV: "1"}))
            self.assertEqual(p.returncode, 1)
            self.assertIn("NESTED RUN", p.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_disabled_validator_is_reported_as_not_detected(self):
        with tempfile.TemporaryDirectory() as work, mock.patch.object(validate, "validate_file", lambda *a, **k: []):
            recs = os.path.join(work, "recs")
            rc, err = cs.build_wp2_records(FROZEN, recs)
            self.assertEqual(rc, 0, err)
            row = cs._record_case("CF-REC-BLEND", recs, work, cs._plant_blend, cs.RUN_JSON, "blended")
            self.assertFalse(row["detected"])
            self.assertEqual(row["outcome"], "grader_gap")

    def test_selfproof_script_holds(self):
        p = subprocess.run([sys.executable, "-B", SELFPROOF], capture_output=True, text=True, env=ENV)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("SELF-PROOF HOLDS", p.stdout)


class Command(unittest.TestCase):
    def test_refuses_when_check_frozen_fails(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out:
            root = os.path.join(tmp, "lab-01")
            shutil.copytree(FROZEN, root)
            target = os.path.join(root, "wp8", "output", "rank.opt1.jsonl")
            with open(target, "ab") as f:
                f.write(b" ")
            p = run_cmd(out, "--frozen-root", root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("REFUSING TO RUN: check_frozen.py exit", p.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_refuses_another_tree_with_its_own_manifest(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as out:
            ts.make_frozen(root, {"a.txt": b"one\n"})
            p = run_cmd(out, "--frozen-root", root)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("pinned", p.stderr)
            self.assertEqual(os.listdir(out), [])

    def test_two_runs_are_byte_identical_and_exit_zero(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            p1, p2 = run_cmd(a), run_cmd(b)
            self.assertEqual((p1.returncode, p2.returncode), (0, 0), p1.stderr + p2.stderr)
            with open(os.path.join(a, cmd.RECORD_NAME), "rb") as f1, open(os.path.join(b, cmd.RECORD_NAME), "rb") as f2:
                d1, d2 = f1.read(), f2.read()
            self.assertEqual(d1, d2)
            rec = json.loads(d1)
            self.assertEqual([c["case_id"] for c in rec["cases"]], IDS)
            self.assertTrue(rec["required_cases_all_detected"])
            gaps = [c["case_id"] for c in rec["cases"] if c["outcome"] in ("grader_gap", "rejected_other_reason")]
            self.assertEqual(rec["gap_case_ids"], gaps)
            nm = [c["case_id"] for c in rec["cases"] if c["outcome"] != "detected"]
            self.assertEqual(rec["not_matched_case_ids"], nm)
            self.assertEqual(p1.stdout.count("GRADER GAP "), len(gaps))
            self.assertEqual(p1.stdout.count("NOT MATCHED "), len(nm) - len(gaps))
            for g in gaps:
                self.assertIn("GRADER GAP %s\n" % g, p1.stdout)
            self.assertEqual(p1.stdout.count(" | detected: "), len(IDS))

    def test_works_from_another_working_directory(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as cwd:
            p = subprocess.run([sys.executable, "-B", SCRIPT, "--out", out], capture_output=True, text=True,
                               env=ENV, cwd=cwd)
            self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == "__main__":
    unittest.main()
