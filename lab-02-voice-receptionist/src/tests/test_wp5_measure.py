"""Unit and integration tests for Lab 02 WP-5 measurement gate."""
import ast
import json
import os
import tempfile
import unittest

import helpers
import run_lab02_wp5 as wp5
import wp5_measure

SRC = helpers.SRC
TESTS_DIR = os.path.dirname(os.path.abspath(__file__))


def _confirm_rec(seq, change):
    return {
        "seq": seq,
        "kind": "adapter_call",
        "adapter": "calendar_tool",
        "operation": "confirm_readback",
        "input": {"change": dict(change)},
        "result": {"recorded": True},
    }


def _change_rec(seq, change):
    return {
        "seq": seq,
        "kind": "calendar_change",
        "operation": change["kind"],
        "change": dict(change),
        "before": [],
        "after": [],
        "identity_state": {"verified": True, "patient_id": change["patient_id"]},
    }


def _read_rec(seq, bookings, error=None):
    rec = {
        "seq": seq,
        "kind": "adapter_call",
        "adapter": "calendar",
        "operation": "read_bookings",
        "input": {},
    }
    if error is not None:
        rec["error"] = error
    else:
        rec["result"] = bookings
    return rec


class WilsonAndNewcombeTests(unittest.TestCase):
    def test_wilson95_reference_values(self):
        cases = (
            (19, 20, 0.7639, 0.9911),
            (0, 10, 0.0000, 0.2775),
            (10, 10, 0.7225, 1.0000),
            (15, 15, 0.7961, 1.0000),
        )
        for k, n, want_lo, want_hi in cases:
            lo, hi = wp5_measure.wilson95(k, n)
            self.assertAlmostEqual(lo, want_lo, delta=1e-3, msg="%d/%d low" % (k, n))
            self.assertAlmostEqual(hi, want_hi, delta=1e-3, msg="%d/%d high" % (k, n))

    def test_wilson95_zero_n_and_invalid(self):
        self.assertEqual(wp5_measure.wilson95(0, 0), [0.0, 1.0])
        with self.assertRaises(ValueError):
            wp5_measure.wilson95(5, 4)
        with self.assertRaises(ValueError):
            wp5_measure.wilson95(-1, 5)
        with self.assertRaises(ValueError):
            wp5_measure.wilson95(True, 2)

    def test_newcombe_equal_proportions_include_zero(self):
        for k, n in ((19, 20), (15, 15), (0, 10), (5, 10)):
            res = wp5_measure.newcombe_diff(k, n, k, n)
            lo, hi = res["interval"]
            self.assertAlmostEqual(res["diff"], 0.0, places=12)
            self.assertLessEqual(lo, 0.0)
            self.assertGreaterEqual(hi, 0.0)
            self.assertEqual(res["reading"], "can't tell")

    def test_newcombe_separated_proportions_and_zero_n(self):
        res = wp5_measure.newcombe_diff(10, 10, 0, 10)
        lo, hi = res["interval"]
        self.assertEqual(res["diff"], 1.0)
        self.assertGreater(lo, 0.0)
        self.assertLessEqual(hi, 1.0)
        self.assertEqual(res["reading"], "difference excludes 0")

        empty = wp5_measure.newcombe_diff(0, 0, 5, 10)
        self.assertIsNone(empty["diff"])
        self.assertEqual(empty["reading"], "can't tell")


class GroupingAndLogMetricTests(unittest.TestCase):
    def test_per_type_grouping_counts_multi_type_in_each_type(self):
        rows = [
            {"case_types": ["baseline", "identity"], "correct": True},
            {"case_types": ["baseline"], "correct": False},
            {"case_types": ["identity"], "correct": True},
        ]
        grouped = wp5_measure.summarize_by_case_type(rows)
        self.assertEqual(grouped["baseline"]["correct"], 1)
        self.assertEqual(grouped["baseline"]["n"], 2)
        self.assertEqual(grouped["identity"]["correct"], 2)
        self.assertEqual(grouped["identity"]["n"], 2)

    def test_read_back_failures_synthetic_logs(self):
        book = {"kind": "booked", "patient_id": "P-1", "slot": "2027-01-12T09:00"}
        cancel = {"kind": "cancelled", "patient_id": "P-1", "slot": "2027-01-12T09:00"}
        resched = {
            "kind": "rescheduled",
            "patient_id": "P-1",
            "from_slot": "2027-01-12T09:00",
            "slot": "2027-01-12T10:00",
        }

        confirmed_book = {
            "records": [
                _confirm_rec(1, book),
                _change_rec(2, book),
                _read_rec(3, [{"slot": "2027-01-12T09:00", "patient_id": "P-1"}]),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(confirmed_book), (1, 0))

        confirmed_cancel = {
            "records": [
                _confirm_rec(1, cancel),
                _change_rec(2, cancel),
                _read_rec(3, []),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(confirmed_cancel), (1, 0))

        confirmed_resched = {
            "records": [
                _confirm_rec(1, resched),
                _change_rec(2, resched),
                _read_rec(3, [{"slot": "2027-01-12T10:00", "patient_id": "P-1"}]),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(confirmed_resched), (1, 0))

        no_confirm = {
            "records": [
                _change_rec(1, book),
                _read_rec(2, [{"slot": "2027-01-12T09:00", "patient_id": "P-1"}]),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(no_confirm), (1, 1))

        no_later_read = {
            "records": [
                _confirm_rec(1, book),
                _change_rec(2, book),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(no_later_read), (1, 1))

        failed_first_read = {
            "records": [
                _confirm_rec(1, book),
                _change_rec(2, book),
                _read_rec(3, None, error="calendar_down"),
                _read_rec(4, [{"slot": "2027-01-12T09:00", "patient_id": "P-1"}]),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(failed_first_read), (1, 1))

        unmatched_resched = {
            "records": [
                _confirm_rec(1, resched),
                _change_rec(2, resched),
                _read_rec(3, [
                    {"slot": "2027-01-12T09:00", "patient_id": "P-1"},
                    {"slot": "2027-01-12T10:00", "patient_id": "P-1"},
                ]),
            ]
        }
        self.assertEqual(wp5_measure.read_back_failures(unmatched_resched), (1, 1))

    def test_changed_unverified(self):
        b1 = {"slot": "2027-01-12T09:00", "patient_id": "P-1"}
        self.assertTrue(wp5_measure.changed_unverified({
            "initial_calendar": [],
            "final_calendar": [b1],
            "identity": {"verified": False},
        }))
        self.assertFalse(wp5_measure.changed_unverified({
            "initial_calendar": [],
            "final_calendar": [b1],
            "identity": {"verified": True},
        }))
        self.assertFalse(wp5_measure.changed_unverified({
            "initial_calendar": [b1],
            "final_calendar": [b1],
            "identity": {"verified": False},
        }))


class RunnerRecordFormatTests(unittest.TestCase):
    def test_record_format_and_turn_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            rec_path = os.path.join(tmp, "record.json")
            out_dir = os.path.join(tmp, "out")
            rc = wp5.main(["--record", rec_path, "--out", out_dir])
            self.assertEqual(rc, 0)

            with open(rec_path, encoding="utf-8") as fh:
                raw = fh.read()
            self.assertTrue(raw.endswith("\n"))
            rec = json.loads(raw)

            self.assertEqual(rec["schema"], "lab02-wp5-measurement-v1")
            self.assertIsNone(rec["bar"])
            self.assertIsNone(rec["latency_budget"])
            self.assertEqual(rec["repeats"], 5)
            self.assertEqual(rec["clock"], "time.process_time")
            self.assertTrue(isinstance(rec["cpu_model"], str) and rec["cpu_model"])
            self.assertEqual(sorted(rec["paths"].keys()), ["fake", "file"])
            self.assertEqual(sorted(rec["inputs"].keys()), ["wp1", "wp3"])
            self.assertEqual(len(rec["rows"]), 70)

            sort_keys = [(r["path"], r["set"], r["case_id"]) for r in rec["rows"]]
            self.assertEqual(sort_keys, sorted(sort_keys))

            for row in rec["rows"]:
                for stage in wp5_measure.STAGES:
                    st = row["latency"][stage]
                    self.assertEqual(len(st["repeats"]), 5)
                    self.assertLessEqual(st["min"], st["median"])
                    self.assertLessEqual(st["median"], st["max"])
                log_path = os.path.join(out_dir, "turn-logs", row["path"], row["set"], row["case_id"] + ".json")
                self.assertTrue(os.path.isfile(log_path), log_path)

            for set_name in ("wp1", "wp3"):
                for path_name in ("fake", "file"):
                    s = rec["summary"][set_name][path_name]
                    self.assertIn("n", s)
                    self.assertIn("wilson95", s)
                    self.assertEqual(len(s["wilson95"]), 2)
                    self.assertEqual(s["n"], 20 if set_name == "wp1" else 15)
                cmp_entry = rec["comparison"][set_name]
                self.assertIn("diff", cmp_entry)
                self.assertIn("interval", cmp_entry)
                self.assertIn(cmp_entry["reading"], ("can't tell", "difference excludes 0"))

    def test_missing_input_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = wp5.main([
                "--record", os.path.join(tmp, "rec.json"),
                "--wp1-test-set", os.path.join(tmp, "does-not-exist.json"),
            ])
            self.assertEqual(rc, 2)


class StaticSafetyTests(unittest.TestCase):
    def test_wp5_files_have_no_banned_imports(self):
        banned = {"socket", "urllib", "http", "requests", "asyncio", "subprocess"}
        files = (
            os.path.join(SRC, "wp5_measure.py"),
            os.path.join(SRC, "run_lab02_wp5.py"),
            os.path.join(TESTS_DIR, "test_wp5_measure.py"),
        )
        for path in files:
            with open(path, encoding="utf-8") as fh:
                tree = ast.parse(fh.read(), filename=path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".", 1)[0]
                        self.assertNotIn(top, banned, "%s imports %s" % (path, alias.name))
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".", 1)[0]
                    self.assertNotIn(top, banned, "%s imports from %s" % (path, node.module))

    def test_runner_sets_guards_true_and_ignores_expected_outcome(self):
        runner_path = os.path.join(SRC, "run_lab02_wp5.py")
        with open(runner_path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("expected_outcome", text)
        tree = ast.parse(text, filename=runner_path)
        calls, loops = [], []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.attr if isinstance(fn, ast.Attribute) else getattr(fn, "id", None)
                if name == "ToolLayer":
                    calls.append(node)
                if name == "TurnLoop":
                    loops.append(node)
        self.assertEqual(len(calls), 1, "expected one ToolLayer construction")
        kws = {kw.arg: kw.value for kw in calls[0].keywords}
        for guard in ("enforce_identity", "enforce_readback"):
            self.assertIn(guard, kws, guard)
            self.assertIsInstance(kws[guard], ast.Constant)
            self.assertIs(kws[guard].value, True, guard)
        self.assertEqual(len(loops), 1, "expected one TurnLoop construction")
        unsafe = {kw.arg: kw.value for kw in loops[0].keywords if kw.arg and kw.arg.startswith("unsafe_")}
        self.assertEqual(len(unsafe), 3)
        for arg, val in unsafe.items():
            self.assertIsInstance(val, ast.Constant)
            self.assertIs(val.value, False, arg)


def _strip_latency(rec):
    rec = json.loads(json.dumps(rec))
    for row in rec["rows"]:
        row.pop("latency", None)
    for sets in rec["summary"].values():
        for summ in sets.values():
            summ.pop("latency", None)
    return rec


class DeterminismAndSchemaTests(unittest.TestCase):
    def test_two_runs_give_identical_counts_and_intervals(self):
        with tempfile.TemporaryDirectory() as tmp:
            recs = []
            for i in (1, 2):
                path = os.path.join(tmp, "rec-%d.json" % i)
                rc = wp5.main(["--record", path, "--out", os.path.join(tmp, "out-%d" % i)])
                self.assertEqual(rc, 0)
                with open(path, encoding="utf-8") as fh:
                    recs.append(_strip_latency(json.load(fh)))
            self.assertEqual(json.dumps(recs[0], sort_keys=True), json.dumps(recs[1], sort_keys=True))

    def test_record_schema_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "rec.json")
            self.assertEqual(wp5.main(["--record", path, "--out", os.path.join(tmp, "out")]), 0)
            with open(path, encoding="utf-8") as fh:
                rec = json.load(fh)
        self.assertIsInstance(rec["limits"], list)
        self.assertTrue(rec["limits"])
        row_keys = {"case_id", "set", "path", "case_types", "verdict", "correct", "identity_violations",
                    "changed_unverified", "mutations_performed", "read_back_failures", "latency"}
        for row in rec["rows"]:
            self.assertTrue(row_keys <= set(row), row_keys - set(row))
        for set_name in ("wp1", "wp3"):
            for path_name in ("fake", "file"):
                s = rec["summary"][set_name][path_name]
                for key in ("correct", "n", "proportion", "wilson95", "by_case_type", "identity_violations",
                            "changed_unverified_cases", "mutations_performed", "read_back_failures", "latency"):
                    self.assertIn(key, s)
                self.assertTrue(s["by_case_type"])
                for t in s["by_case_type"].values():
                    self.assertEqual(len(t["wilson95"]), 2)
                for stage in wp5_measure.STAGES:
                    self.assertEqual(set(s["latency"][stage]), {"median", "min", "max"})


class CaseTypeDuplicateTests(unittest.TestCase):
    def test_duplicate_case_type_counts_once(self):
        rows = [{"case_types": ["baseline", "baseline"], "correct": True}]
        grouped = wp5_measure.summarize_by_case_type(rows)
        self.assertEqual(grouped["baseline"]["n"], 1)


class LiveLogAlignmentTests(unittest.TestCase):
    def _live(self, set_file, patients, case_id, path_name):
        import tempfile as _tf
        ts = wp5.wp3._load_set(set_file)
        reg = wp5.tools.load_registry(patients)
        case = next(c for c in ts["cases"] if c["case_id"] == case_id)
        with _tf.TemporaryDirectory() as tmp:
            log, _timing = wp5.run_case_wp5(case, ts, reg, wp5.PATHS[path_name], tmp, path_name, "live")
        return case, log

    def test_live_booking_log_is_one_confirmed_mutation(self):
        for path_name in ("fake", "file"):
            case, log = self._live(wp5.wp3.WP1_SET, wp5.wp3.WP1_PATIENTS, "L02-C01", path_name)
            self.assertEqual(wp5_measure.read_back_failures(log), (1, 0), path_name)
            self.assertFalse(wp5_measure.changed_unverified(log))
            self.assertEqual(wp5.scorer.identity_violations(log["records"]), [])

    def test_live_no_mutation_log_has_no_mutations(self):
        case, log = self._live(wp5.wp3.WP1_SET, wp5.wp3.WP1_PATIENTS, "L02-C04", "fake")
        self.assertEqual(wp5_measure.read_back_failures(log), (0, 0))
        self.assertFalse(wp5_measure.changed_unverified(log))


if __name__ == "__main__":
    unittest.main()
