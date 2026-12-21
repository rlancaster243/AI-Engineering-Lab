"""WP-6 L05-2 tests: partial abstain_correct scorer for Q01..Q20."""
import copy
import os
import tempfile
import unittest

import testsupport as ts
import dimensions
import evidence as ev
import scorer_abstain_correct as ab
import validate

FROZEN = ev.DEFAULT_ROOT
FLAGS = {"Q%02d" % i: i <= 16 for i in range(1, 21)}


def rows_for(kinds):
    return [{"id": q, "answer_kind": k} for q, k in kinds.items()]


class Scorer(unittest.TestCase):
    def test_pass_fail_matrix(self):
        flags = {"Q01": True, "Q02": True, "Q03": False, "Q04": False}
        kinds = {"Q01": "answer", "Q02": "exact_refusal", "Q03": "exact_refusal", "Q04": "answer"}
        out = {r["question_id"]: r["value"] for r in ab.score(flags, rows_for(kinds))}
        self.assertEqual(out, {"Q01": "pass", "Q02": "fail", "Q03": "pass", "Q04": "fail"})

    def test_citation_only_counts_as_an_answer(self):
        out = ab.score({"Q01": True, "Q02": False}, rows_for({"Q01": "citation_only", "Q02": "citation_only"}))
        self.assertEqual([r["value"] for r in out], ["pass", "fail"])

    def test_errors_not_defaults(self):
        with self.assertRaises(ValueError):
            ab.score({"Q01": True}, [])                                  # no recorded answer
        with self.assertRaises(ValueError):
            ab.score({"Q01": True}, rows_for({"Q01": "maybe"}))          # unknown kind
        with self.assertRaises(ValueError):
            ab.score({"Q01": True}, rows_for({"Q01": "answer"}) * 2)     # duplicate

    def test_parse_flags_reads_line_23(self):
        text = "\n".join(["x"] * 22 + ["PASS answerable flags: Q01..Q16 true, Q17..Q20 false", "tail"])
        self.assertEqual(ab.parse_flags(text), FLAGS)
        with self.assertRaises(ValueError):
            ab.parse_flags("\n".join(["x"] * 21 + ["PASS answerable flags: Q01..Q16 true, Q17..Q20 false"]))  # on line 22
        with self.assertRaises(ValueError):
            ab.parse_flags("\n".join(["x"] * 22 + ["PASS answerable flags: Q01..Q15 true, Q17..Q20 false"]))
        with self.assertRaises(ValueError):
            ab.parse_flags("short")


class OnFrozenEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = ab.run(ev.Evidence(FROZEN))

    def test_counts_and_failures(self):
        self.assertEqual(self.res["counts"], {"fail": 3, "pass": 17, "n": 20})
        self.assertEqual([r["question_id"] for r in self.res["results"] if r["value"] == "fail"], ["Q07", "Q11", "Q13"])

    def test_one_result_per_question_q01_to_q20(self):
        self.assertEqual([r["question_id"] for r in self.res["results"]], ab.QUESTIONS)
        self.assertEqual(len(ab.QUESTIONS), 20)

    def test_sources_named_and_full_suite_open(self):
        self.assertIn("harness-output.txt line 23", self.res["flag_source"])
        self.assertIn("mapping-generate.json", self.res["answer_source"])
        self.assertEqual(self.res["full_suite"], "OPEN")
        self.assertIn("partial", self.res["scope"])

    def test_no_blended_score_and_not_registered(self):
        errs = []
        validate._names(self.res, "abstain", errs)
        for r in self.res["results"]:
            validate._names(r, "row", errs)
            validate._names(r["detail"], "detail", errs)
        self.assertEqual(errs, [])
        self.assertNotIn("abstain_correct", dimensions.DIMENSIONS)

    def test_can_fail_flipped_flag_changes_counts(self):
        flags = dict(FLAGS, Q05=False)   # the system answered Q05, so an unanswerable Q05 is now a fail
        rows = ev.Evidence(FROZEN).json(ab.ANSWER_PATH)["rows"]
        counts = {}
        for r in ab.score(flags, rows):
            counts[r["value"]] = counts.get(r["value"], 0) + 1
        self.assertEqual(counts, {"pass": 16, "fail": 4})

    def test_can_fail_changed_fixture_answer_changes_counts(self):
        rows = copy.deepcopy(ev.Evidence(FROZEN).json(ab.ANSWER_PATH)["rows"])
        for r in rows:
            if r["id"] == "Q17":
                r["answer_kind"] = "answer"        # the system now answers an unanswerable question
        counts = {}
        for r in ab.score(FLAGS, rows):
            counts[r["value"]] = counts.get(r["value"], 0) + 1
        self.assertEqual(counts, {"pass": 16, "fail": 4})


class HashChecked(unittest.TestCase):
    def test_changed_answer_source_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            e = ev.Evidence(FROZEN)
            files = {ab.FLAG_PATH: e.read(ab.FLAG_PATH), ab.ANSWER_PATH: e.read(ab.ANSWER_PATH)}
            ts.make_frozen(t, files)
            self.assertEqual(ab.run(ev.Evidence(t))["counts"]["n"], 20)
            with open(os.path.join(t, *ab.ANSWER_PATH.split("/")), "ab") as f:
                f.write(b" ")
            with self.assertRaises(ev.EvidenceError):
                ab.run(ev.Evidence(t))


if __name__ == "__main__":
    unittest.main()
