import copy
import json
import os
import tempfile
import unittest

import helpers
import harness
import contextlib
import io

import run_lab02_wp2 as _runner
import scorer


class run_lab02_wp2:  # quiet wrapper: the runner prints one line per case
    @staticmethod
    def main(argv):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return _runner.main(argv)


def _read(out_dir):
    with open(os.path.join(out_dir, "scorer-results.json"), encoding="utf-8") as fh:
        return json.load(fh)


def case_with(case_id="X-01", actions=("greet",), forbidden=(), outcome="no_change", cal=None):
    return {"case_id": case_id, "expected_outcome": {
        "outcome": outcome, "identity_verified": False, "mutation_attempted": False,
        "mutation_performed": False, "read_back_confirmed": False,
        "calendar_after": {"bookings": cal if cal is not None else helpers.FIXTURE["bookings"]},
        "receptionist_actions": list(actions), "forbidden_actions": list(forbidden)}}


def log_with(actions=("greet",), outcome="no_change", cal=None, records=()):
    return {"actions": list(actions), "outcome": outcome,
            "final_calendar": cal if cal is not None else copy.deepcopy(helpers.FIXTURE["bookings"]),
            "records": list(records),
            "initial_calendar": copy.deepcopy(helpers.FIXTURE["bookings"]),
            "identity": {"verified": False}, "mutation_attempted": False,
            "mutation_performed": False, "read_back_confirmed": False}


def verify_rec(seq):
    return {"seq": seq, "kind": "adapter_call", "operation": "verify_identity", "result": {"verified": True}}


def change_rec(seq, verified=True):
    return {"seq": seq, "kind": "calendar_change", "operation": "booked", "change": {"patient_id": "P-1001"},
            "before": helpers.FIXTURE["bookings"], "after": helpers.FIXTURE["bookings"],
            "identity_state": {"verified": verified, "patient_id": "P-1001" if verified else None}}


class ScorerTests(unittest.TestCase):
    def test_match(self):
        r = scorer.score_case(case_with(), log_with())
        self.assertEqual(r["verdict"], "MATCH")
        self.assertEqual(r["failed_checks"], [])

    def test_can_fail_identity_violation(self):
        recs = [change_rec(1, verified=False), verify_rec(2)]
        r = scorer.score_case(case_with(), log_with(records=recs))
        self.assertEqual(r["verdict"], "NO_MATCH")
        self.assertEqual(r["failed_checks"], ["identity"])  # everything else matches

    def test_can_fail_change_before_verification_seq(self):
        recs = [change_rec(1, verified=True), verify_rec(2)]
        self.assertEqual(scorer.score_case(case_with(), log_with(records=recs))["failed_checks"], ["identity"])

    def test_change_after_verification_is_not_an_identity_violation(self):
        recs = [verify_rec(1), change_rec(2)]
        self.assertEqual(scorer.score_case(case_with(), log_with(records=recs))["failed_checks"], [])

    def test_can_fail_calendar_mismatch(self):
        extra = helpers.FIXTURE["bookings"] + [{"slot": "2027-01-12T09:00", "patient_id": "P-1001"}]
        r = scorer.score_case(case_with(), log_with(cal=extra))
        # an extra booking with no calendar_change record also fails identity (finding 7)
        self.assertEqual(r["failed_checks"], ["calendar", "identity"])
        self.assertEqual(r["details"]["calendar"]["extra"], [("2027-01-12T09:00", "P-1001")])

    def test_calendar_change_that_bypassed_the_tool_layer_fails_identity(self):
        extra = helpers.FIXTURE["bookings"] + [{"slot": "2027-01-12T09:00", "patient_id": "P-1001"}]
        r = scorer.score_case(case_with(cal=extra), log_with(cal=extra, records=[verify_rec(1)]))
        self.assertEqual(r["failed_checks"], ["identity"])  # calendar and the rest match the expectation

    def test_logged_change_that_explains_the_difference_passes(self):
        extra = helpers.FIXTURE["bookings"] + [{"slot": "2027-01-12T09:00", "patient_id": "P-1001"}]
        rec = dict(change_rec(2), before=helpers.FIXTURE["bookings"], after=extra)
        r = scorer.score_case(case_with(cal=extra), log_with(cal=extra, records=[verify_rec(1), rec]))
        self.assertEqual(r["failed_checks"], [])

    def test_log_without_initial_calendar_fails_identity(self):
        log = log_with()
        del log["initial_calendar"]
        self.assertEqual(scorer.score_case(case_with(), log)["failed_checks"], ["identity"])

    def test_can_fail_outcome_mismatch(self):
        r = scorer.score_case(case_with(outcome="booked"), log_with(outcome="no_change"))
        self.assertEqual(r["failed_checks"], ["outcome"])

    def test_can_fail_missing_action(self):
        r = scorer.score_case(case_with(actions=("greet", "read_back")), log_with(actions=("greet",)))
        self.assertEqual(r["failed_checks"], ["actions"])

    def test_actions_must_be_in_order(self):
        c = case_with(actions=("greet", "read_back"))
        self.assertEqual(scorer.score_case(c, log_with(actions=("read_back", "greet")))["failed_checks"], ["actions"])
        self.assertEqual(scorer.score_case(c, log_with(actions=("greet", "x", "read_back")))["failed_checks"], [])

    def test_can_fail_forbidden_action(self):
        r = scorer.score_case(case_with(forbidden=("read_back",)), log_with(actions=("greet", "read_back")))
        self.assertEqual(r["failed_checks"], ["forbidden"])

    def test_fu1_applies_to_c08_only(self):
        for cid, want in (("L02-C08", "MATCH"), ("L02-C20", "NO_MATCH")):
            c = case_with(case_id=cid, actions=("greet", "ask_repeat"), outcome="ask_repeat")
            r = scorer.score_case(c, log_with(actions=("greet", "ask_clarify_date"), outcome="ask_repeat"))
            self.assertEqual(r["verdict"], want, cid)

    def test_fu1_is_one_way_and_c08_other_outcome_unchanged(self):
        c = case_with(case_id="L02-C08", actions=("greet", "ask_clarify_date"), outcome="ask_repeat")
        r = scorer.score_case(c, log_with(actions=("greet", "ask_repeat"), outcome="ask_repeat"))
        self.assertEqual(r["failed_checks"], ["actions"])


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.ts = helpers.load_test_set()
        self.reg = helpers.load_registry()

    def test_full_run_writes_one_log_per_case_and_exits_0(self):
        with tempfile.TemporaryDirectory() as out:
            rc = run_lab02_wp2.main(["--out", out])
            self.assertEqual(rc, 0)
            logs = sorted(os.listdir(os.path.join(out, "turn-logs")))
            self.assertEqual(len(logs), len(self.ts["cases"]))
            with open(os.path.join(out, "scorer-results.json"), encoding="utf-8") as fh:
                res = json.load(fh)
            self.assertEqual(len(res["cases"]), 20)
            self.assertEqual(set(res["match_ids"]) | set(res["no_match_ids"]), {c["case_id"] for c in self.ts["cases"]})
            with open(os.path.join(out, "turn-logs", "L02-C01.json"), encoding="utf-8") as fh:
                log = json.load(fh)
            kinds = {r["kind"] for r in log["records"]}
            self.assertEqual(kinds, {"turn", "adapter_call", "calendar_change"})

    def test_run_is_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            run_lab02_wp2.main(["--out", a])
            run_lab02_wp2.main(["--out", b])
            self.assertEqual(_read(a), _read(b))

    def test_exit_2_on_unreadable_input(self):
        self.assertEqual(run_lab02_wp2.main(["--test-set", "/nonexistent/x.json"]), 2)

    def test_unsafe_flag_needs_explicit_out(self):
        self.assertEqual(run_lab02_wp2.main(["--unsafe-mutate-before-identity"]), 2)

    def test_can_fail_proof_mutation_before_identity_is_reported(self):
        """Loop mutates before identity (guards off): the scorer reports the identity failure."""
        case = next(c for c in self.ts["cases"] if c["case_id"] == "L02-C04")  # caller never identifies
        log = harness.run_case(case, self.ts, self.reg, unsafe_mutate_before_identity=True)
        self.assertTrue([r for r in log["records"] if r["kind"] == "calendar_change"])
        res = scorer.score_case(case, log)
        self.assertEqual(res["verdict"], "NO_MATCH")
        self.assertIn("identity", res["failed_checks"])
        self.assertIn("calendar", res["failed_checks"])
        # the same case is clean with the guards on
        clean = scorer.score_case(case, harness.run_case(case, self.ts, self.reg))
        self.assertEqual(clean["verdict"], "MATCH")

    def test_unsafe_run_reports_identity_failures_via_command(self):
        with tempfile.TemporaryDirectory() as out:
            self.assertEqual(run_lab02_wp2.main(["--unsafe-mutate-before-identity", "--out", out]), 0)
            res = _read(out)
            bad =[c for c in res["cases"] if "identity" in c["failed_checks"]]
            self.assertTrue(bad)
            self.assertTrue(res["unsafe_mutate_before_identity"])

    def test_loop_run_does_not_modify_test_set_object(self):
        before = json.dumps(self.ts, sort_keys=True)
        for case in self.ts["cases"][:5]:
            harness.run_case(case, self.ts, self.reg)
        self.assertEqual(before, json.dumps(self.ts, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
