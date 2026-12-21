"""WP-5 tests: catch counts, novelty score, Wilson interval, record format. Stdlib only."""
import json
import math
import os
import unittest

import testsupport  # noqa: F401  (sets sys.path)
import canfail_suite as suite
import measurement as ms
import records

COMMITTED = os.path.join(testsupport.LAB, *"docs/engineering/returns/evidence/wp5-measurement-record.json".split("/"))
OBS_OK = "regressed rows: none; rows not unchanged: none; more"


def fake_rows(not_detected=(), control_obs=OBS_OK):
    rows = []
    for c in suite.CASES:
        det = c[0] not in not_detected
        rows.append({"case_id": c[0], "group": c[1], "required": c[2], "planted_change": c[3],
                     "expected_signal": c[4], "observed_signal": control_obs if c[0] == "CF-CTRL" else "obs",
                     "detected": det, "label": "OBSERVED", "outcome": "detected" if det else "grader_gap"})
    return rows


def build(rows):
    chk = {"committed_record": "x", "committed_sha256": "a", "rerun_sha256": "a", "bytes_equal": True}
    return ms.build_measurement(rows, "m" * 64, 0, chk)


class WilsonTests(unittest.TestCase):
    def test_hand_computed_8_of_8(self):
        w = ms.wilson(8, 8)
        self.assertAlmostEqual(w["low"], 0.6756, places=4)
        self.assertAlmostEqual(w["high"], 1.0, places=4)

    def test_hand_computed_0_of_3(self):
        w = ms.wilson(0, 3)
        self.assertAlmostEqual(w["low"], 0.0, places=4)
        self.assertAlmostEqual(w["high"], 0.5615, places=4)

    def test_closed_forms(self):
        z2 = ms.Z95 ** 2
        self.assertEqual(ms.wilson(8, 8)["low"], round(8 / (8 + z2), 6))
        self.assertEqual(ms.wilson(0, 3)["high"], round(z2 / (3 + z2), 6))

    def test_z_is_the_975_quantile(self):
        self.assertAlmostEqual(ms.Z95, 1.959963984540054, places=12)

    def test_n_zero_is_null(self):
        self.assertIsNone(ms.wilson(0, 0))

    def test_bad_k(self):
        with self.assertRaises(ValueError):
            ms.wilson(4, 3)

    def test_bounds_and_order(self):
        for n in range(1, 13):
            for k in range(n + 1):
                w = ms.wilson(k, n)
                self.assertTrue(0.0 <= w["low"] <= k / n <= w["high"] <= 1.0)
                self.assertNotEqual(repr(w["low"]), "-0.0")

    def test_symmetry(self):
        a, b = ms.wilson(2, 8), ms.wilson(6, 8)
        self.assertAlmostEqual(a["low"], 1 - b["high"], places=6)
        self.assertAlmostEqual(a["high"], 1 - b["low"], places=6)

    def test_formula_literal(self):
        k, n, z = 5, 11, ms.Z95
        p = k / n
        d = 1 + z * z / n
        c = (p + z * z / (2 * n)) / d
        h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
        self.assertEqual(ms.wilson(k, n), {"low": round(c - h, 6), "high": round(c + h, 6)})


class NoveltyTests(unittest.TestCase):
    def test_tokens(self):
        f = ms.feature_set(("X", "Grp A", True, "Set gold_rank to NULL.", "Q01-x"))
        self.assertEqual(f, {"grp", "a", "set", "gold_rank", "to", "null", "q01", "x"})

    def test_small_example(self):
        cases = [("A", "g", True, "alpha beta", "gamma"), ("B", "g", True, "alpha", "delta delta")]
        nov = ms.novelty_scores(cases)
        # F(A) = {g, alpha, beta, gamma}; F(B) = {g, alpha, delta}; unique to A: beta, gamma
        self.assertEqual(nov["A"], 0.5)
        self.assertEqual(nov["B"], round(1 / 3, 6))

    def test_identical_cases_score_zero(self):
        cases = [("A", "g", True, "x y", "z"), ("B", "g", True, "x y", "z")]
        self.assertEqual(ms.novelty_scores(cases), {"A": 0.0, "B": 0.0})

    def test_wp3_scores_in_range_and_deterministic(self):
        a = ms.novelty_scores(suite.CASES)
        self.assertEqual(a, ms.novelty_scores(suite.CASES))
        self.assertEqual(len(a), 12)
        for v in a.values():
            self.assertTrue(0.0 <= v <= 1.0)
            self.assertEqual(v, round(v, 6))


class CatchTests(unittest.TestCase):
    def test_all_detected(self):
        rec = build(fake_rows(not_detected=("CF-FU3", "CF-FU4", "CF-FU6")))
        self.assertEqual((rec["required"]["caught"], rec["required"]["n"]), (8, 8))
        self.assertEqual((rec["probes"]["caught"], rec["probes"]["n"]), (0, 3))
        self.assertEqual(rec["probes"]["not_caught_case_ids"], ["CF-FU3", "CF-FU4", "CF-FU6"])
        self.assertEqual(rec["control"]["false_alarms"], 0)
        self.assertTrue(rec["control"]["detected"])

    def test_one_required_missed(self):
        rec = build(fake_rows(not_detected=("CF-EV-RH",)))
        self.assertEqual(rec["required"]["caught"], 7)
        self.assertEqual(rec["required"]["not_caught_case_ids"], ["CF-EV-RH"])
        self.assertEqual(rec["probes"]["caught"], 3)

    def test_control_is_not_counted(self):
        rec = build(fake_rows(not_detected=("CF-CTRL",)))
        self.assertEqual((rec["required"]["caught"], rec["required"]["n"]), (8, 8))
        row = [r for r in rec["cases"] if r["case_id"] == "CF-CTRL"][0]
        self.assertIsNone(row["caught"])
        self.assertFalse(rec["control"]["detected"])

    def test_false_alarm_count(self):
        obs = "regressed rows: Q01/retrieval_hit vs b1; Q02/grounding vs b2; rows not unchanged: x"
        self.assertEqual(ms.false_alarms({"observed_signal": obs}), 2)
        self.assertEqual(ms.false_alarms({"observed_signal": OBS_OK}), 0)
        with self.assertRaises(ValueError):
            ms.false_alarms({"observed_signal": "other"})
        rec = build(fake_rows(not_detected=("CF-CTRL",), control_obs=obs))
        self.assertEqual(rec["control"]["false_alarms"], 2)

    def test_row_order_mismatch_rejected(self):
        rows = fake_rows()
        rows[0], rows[1] = rows[1], rows[0]
        with self.assertRaises(ValueError):
            build(rows)


class RecordFormatTests(unittest.TestCase):
    def setUp(self):
        self.rec = build(fake_rows(not_detected=("CF-FU3", "CF-FU4", "CF-FU6")))

    def test_fixed_fields(self):
        r = self.rec
        self.assertEqual(r["schema"], "l05-measurement/1")
        self.assertEqual(r["human_agreement"], "OPEN")
        self.assertEqual(r["human_n"], 0)
        self.assertIn("catch_rate_bar", r)
        self.assertIsNone(r["catch_rate_bar"])
        self.assertEqual(r["judged_rows"], [])
        self.assertEqual(r["seed_set"]["new_seeds"], 0)

    def test_rows(self):
        self.assertEqual([c["case_id"] for c in self.rec["cases"]], [c[0] for c in suite.CASES])
        for c in self.rec["cases"]:
            self.assertEqual(set(c), {"case_id", "group", "seed_source", "expected_signal", "observed_signal",
                                      "detected", "caught", "outcome", "label", "novelty"})
            self.assertEqual(c["seed_source"], "wp3")
            self.assertIn(c["group"], ("control", "required", "probe"))
        groups = [c["group"] for c in self.rec["cases"]]
        self.assertEqual((groups.count("control"), groups.count("required"), groups.count("probe")), (1, 8, 3))

    def test_no_blended_key(self):
        def keys(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    yield k
                    yield from keys(v)
            elif isinstance(o, list):
                for v in o:
                    yield from keys(v)
        for k in keys(self.rec):
            self.assertFalse(any(w in k for w in ("blend", "combined", "overall", "total_score")), k)

    def test_deterministic_bytes(self):
        a = records.canonical_bytes(self.rec)
        b = records.canonical_bytes(build(fake_rows(not_detected=("CF-FU3", "CF-FU4", "CF-FU6"))))
        self.assertEqual(a, b)
        self.assertTrue(a.endswith(b"\n"))

    def test_committed_record(self):
        with open(COMMITTED, "rb") as f:
            data = f.read()
        rec = json.loads(data.decode("utf-8"))
        self.assertEqual(data, records.canonical_bytes(rec))
        self.assertEqual(rec["schema"], "l05-measurement/1")
        self.assertIsNone(rec["catch_rate_bar"])
        self.assertEqual((rec["human_agreement"], rec["human_n"], rec["judged_rows"]), ("OPEN", 0, []))
        self.assertEqual((rec["required"]["caught"], rec["required"]["n"]), (8, 8))
        self.assertEqual((rec["probes"]["caught"], rec["probes"]["n"]), (0, 3))
        self.assertEqual(rec["control"]["false_alarms"], 0)
        self.assertEqual(rec["wp3_rerun_check"]["committed_sha256"],
                         "f9effa35598d1652f40d1548eb78db14f4c699350eef750305ade981d837dc4e")
        self.assertTrue(rec["wp3_rerun_check"]["bytes_equal"])
        self.assertEqual(rec["required"]["wilson_95"], ms.wilson(8, 8))
        self.assertEqual(rec["probes"]["wilson_95"], ms.wilson(0, 3))
        nov = ms.novelty_scores(suite.CASES)
        for c in rec["cases"]:
            self.assertEqual(c["novelty"], nov[c["case_id"]])


if __name__ == "__main__":
    unittest.main()
