"""FU item 1: pin the fresh WP-3 probe rows to the committed WP-6 record.

test_canfail.test_committed_record_matches_a_fresh_record drops the three probe rows from its
comparison, and test_wp6_record_probes lists observed_signal as a changed field. Neither reads the
WP-6 record. This file compares, row by row and field by field, the fresh probe rows (CF-FU3, CF-FU4,
CF-FU6) with canfail_on_head.cases of the committed WP-6 record for `detected`, `observed_signal`,
and `label`. It also checks the case id order and the key sets. No bar, no written file.
"""
import copy
import json
import os
import unittest

import testsupport as ts
import canfail_suite as cs
import evidence as ev
import run_lab05_wp3 as cmd

FROZEN = ev.DEFAULT_ROOT
EVID = os.path.join(ts.LAB, "docs", "engineering", "returns", "evidence")
WP6 = os.path.join(EVID, "wp6-hardening-record.json")
WP3 = os.path.join(EVID, "wp3-canfail-record.json")
PROBES = ("CF-FU3", "CF-FU4", "CF-FU6")
PINNED_FIELDS = ("detected", "observed_signal", "label")


def probe_pin_problems(committed_cases, fresh_cases, committed_wp3, fresh_record):
    """List of problem strings. Empty when the fresh probe rows match the committed WP-6 rows."""
    problems = []
    suite_ids = [c[0] for c in cs.CASES]
    fresh_ids = [c.get("case_id") for c in fresh_cases]
    committed_ids = [c.get("case_id") for c in committed_cases]
    if fresh_ids != committed_ids:
        problems.append("case id order: fresh %r != committed WP-6 %r" % (fresh_ids, committed_ids))
    if fresh_ids != suite_ids:
        problems.append("case id order: fresh %r != suite order %r" % (fresh_ids, suite_ids))
    if set(fresh_record) != set(committed_wp3):
        problems.append("top-level keys: fresh %r != committed WP-3 %r" % (sorted(fresh_record), sorted(committed_wp3)))
    old = {c.get("case_id"): c for c in committed_cases}
    new = {c.get("case_id"): c for c in fresh_cases}
    wp3 = {c.get("case_id"): c for c in committed_wp3.get("cases", [])}
    for p in PROBES:
        if p not in old or p not in new:
            problems.append("%s: missing in the %s rows" % (p, "committed" if p not in old else "fresh"))
            continue
        for k in PINNED_FIELDS:
            if old[p].get(k) != new[p].get(k):
                problems.append("%s.%s: fresh %r != committed WP-6 %r" % (p, k, new[p].get(k), old[p].get(k)))
        if p in wp3 and set(new[p]) != set(wp3[p]):
            problems.append("%s: row keys fresh %r != committed WP-3 %r" % (p, sorted(new[p]), sorted(wp3[p])))
    return problems


def _load(path):
    with open(path, "rb") as f:
        return json.loads(f.read().decode("utf-8"))


class ProbePin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (os.path.exists(WP6) and os.path.exists(WP3)):
            raise unittest.SkipTest("no committed record")
        cls.cases = _load(WP6)["canfail_on_head"]["cases"]
        cls.wp3 = _load(WP3)
        cls.fresh = cs.build_record(cs.run(FROZEN), cmd.wp2.PINNED_MANIFEST_SHA256)

    def test_fresh_probe_rows_match_the_committed_wp6_record(self):
        self.assertEqual(probe_pin_problems(self.cases, self.fresh["cases"], self.wp3, self.fresh), [])

    def test_each_pinned_field_of_each_probe_is_equal(self):
        old = {c["case_id"]: c for c in self.cases}
        new = {c["case_id"]: c for c in self.fresh["cases"]}
        for p in PROBES:
            for k in PINNED_FIELDS:
                self.assertEqual(new[p][k], old[p][k], "%s.%s" % (p, k))

    def test_fresh_case_ids_are_in_suite_order(self):
        self.assertEqual([c["case_id"] for c in self.fresh["cases"]], [c[0] for c in cs.CASES])
        self.assertEqual([c["case_id"] for c in self.cases], [c[0] for c in cs.CASES])


class PinFunctionCanFail(unittest.TestCase):
    """The pure function goes red for each planted change and stays green for none."""

    @classmethod
    def setUpClass(cls):
        if not (os.path.exists(WP6) and os.path.exists(WP3)):
            raise unittest.SkipTest("no committed record")
        cls.cases = _load(WP6)["canfail_on_head"]["cases"]
        cls.wp3 = _load(WP3)
        # an in-memory stand-in for the fresh record: the committed WP-3 record with the probe rows
        # taken from the WP-6 record (the head values), so the unmutated copy is expected to be clean
        cls.fresh = copy.deepcopy(cls.wp3)
        by = {c["case_id"]: c for c in cls.cases}
        for c in cls.fresh["cases"]:
            if c["case_id"] in PROBES:
                c.update({k: by[c["case_id"]][k] for k in PINNED_FIELDS + ("outcome",)})

    def problems(self, cases=None, fresh=None):
        fresh = fresh if fresh is not None else self.fresh
        return probe_pin_problems(self.cases if cases is None else cases, fresh["cases"], self.wp3, fresh)

    def test_unmutated_copies_give_no_problem(self):
        self.assertEqual(self.problems(), [])

    def test_mutation_1_committed_label_to_inferred(self):
        cases = copy.deepcopy(self.cases)
        [c for c in cases if c["case_id"] == "CF-FU4"][0]["label"] = "INFERRED"
        out = self.problems(cases=cases)
        self.assertTrue(any(s.startswith("CF-FU4.label") for s in out), out)

    def test_mutation_2_observed_signal_suffix(self):
        fresh = copy.deepcopy(self.fresh)
        for c in fresh["cases"]:
            if c["case_id"] in PROBES:
                c["observed_signal"] += " SUFFIX"
        out = self.problems(fresh=fresh)
        for p in PROBES:
            self.assertTrue(any(s.startswith(p + ".observed_signal") for s in out), (p, out))

    def test_mutation_3_extra_top_level_key(self):
        fresh = copy.deepcopy(self.fresh)
        fresh["extra_key"] = 1
        out = self.problems(fresh=fresh)
        self.assertTrue(any(s.startswith("top-level keys") for s in out), out)

    def test_mutation_4_probe_rows_reordered(self):
        fresh = copy.deepcopy(self.fresh)
        probes = [c for c in fresh["cases"] if c["case_id"] in PROBES]
        rest = [c for c in fresh["cases"] if c["case_id"] not in PROBES]
        fresh["cases"] = probes[::-1] + rest
        out = self.problems(fresh=fresh)
        self.assertTrue(any(s.startswith("case id order") for s in out), out)

    def test_missing_pinned_field_and_detected_flip_are_problems(self):
        fresh = copy.deepcopy(self.fresh)
        [c for c in fresh["cases"] if c["case_id"] == "CF-FU3"][0]["detected"] = False
        del [c for c in fresh["cases"] if c["case_id"] == "CF-FU6"][0]["label"]
        out = self.problems(fresh=fresh)
        self.assertTrue(any(s.startswith("CF-FU3.detected") for s in out), out)
        self.assertTrue(any(s.startswith("CF-FU6.label") for s in out), out)


if __name__ == "__main__":
    unittest.main()
