import copy
import json
import os
import tempfile
import unittest

import testsupport as ts
import diff
import records
import validate


class ValidatorBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.base = ts.small_run(a, "base", {"Q01": 1, "Q02": None, "Q03": 1})
            self.run = ts.small_run(b, "run", {"Q01": 1, "Q02": 1, "Q03": None})
        self.bb = ts.encode(self.base)
        self.diff = diff.build_diff(self.run, self.base, self.bb)

    def vd(self, d, run=None, base=None, bb=None):
        return validate.validate_diff(d, ts.encode(d), run or self.run, base or self.base, bb or self.bb)


class RunRecords(ValidatorBase):
    def test_good_run_record_passes(self):
        self.assertEqual(validate.validate_run(self.run, ts.encode(self.run)), [])

    def test_blended_score_at_top_level_is_rejected(self):
        r = copy.deepcopy(self.run)
        r["blended_score"] = 0.8
        errs = validate.validate_run(r)
        self.assertTrue(any("blended" in e or "undeclared key" in e for e in errs), errs)

    def test_blended_score_in_counts_is_rejected(self):
        r = copy.deepcopy(self.run)
        r["per_dimension_counts"]["overall"] = {"hit": 1, "miss": 0, "n": 1}
        self.assertTrue(validate.validate_run(r))
        r = copy.deepcopy(self.run)
        r["per_dimension_counts"]["retrieval_hit"]["score"] = 0.66
        errs = validate.validate_run(r)
        self.assertTrue(any("score" in e for e in errs), errs)

    def test_undeclared_inner_key_and_value(self):
        r = copy.deepcopy(self.run)
        r["per_dimension_counts"]["retrieval_hit"]["maybe"] = 1
        self.assertTrue(any("undeclared key 'maybe'" in e for e in validate.validate_run(r)))
        r = copy.deepcopy(self.run)
        r["results"][0]["value"] = "pass"
        self.assertTrue(any("not declared" in e for e in validate.validate_run(r)))

    def test_counts_must_match_rows(self):
        r = copy.deepcopy(self.run)
        r["per_dimension_counts"]["retrieval_hit"]["hit"] += 1
        self.assertTrue(any("do not match" in e for e in validate.validate_run(r)))

    def test_duplicate_row_and_unsorted_keys(self):
        r = copy.deepcopy(self.run)
        r["results"].append(copy.deepcopy(r["results"][-1]))
        self.assertTrue(any("duplicate" in e for e in validate.validate_run(r)))
        raw = json.dumps(self.run, indent=2).encode() + b"\n"  # keys in insertion order, not sorted
        self.assertTrue(any("canonical" in e for e in validate.validate_run(self.run, raw)))

    def test_check_frozen_exit_must_be_zero(self):
        r = copy.deepcopy(self.run)
        r["evidence"]["check_frozen_exit"] = 1
        self.assertTrue(validate.validate_run(r))

    def test_judged_row_needs_agreement_fields(self):
        r = copy.deepcopy(self.run)
        r["results"][0]["kind"] = "judge"
        self.assertTrue(validate.validate_run(r))


class DiffRecords(ValidatorBase):
    def test_good_diff_passes(self):
        self.assertEqual(self.vd(self.diff), [])

    def test_diff_without_per_question_rows_is_rejected(self):
        d = copy.deepcopy(self.diff)
        del d["per_question"]
        self.assertTrue(any("no per_question" in e for e in self.vd(d)))
        d = copy.deepcopy(self.diff)
        d["per_question"] = []
        self.assertTrue(any("no per_question" in e for e in self.vd(d)))

    def test_diff_with_only_a_total_is_rejected(self):
        d = {"schema": "l05-diff/1", "run_id": "run", "baseline_id": "base", "total": 3}
        self.assertTrue(self.vd(d))

    def test_diff_missing_a_pair_is_rejected(self):
        d = copy.deepcopy(self.diff)
        d["per_question"].pop(1)
        d["per_dimension"]["retrieval_hit"]["unchanged"] -= 1  # keep counts self-consistent
        errs = self.vd(d)
        self.assertTrue(any("missing a per-question row for Q02" in e for e in errs), errs)

    def test_baseline_sha256_mismatch_is_rejected(self):
        errs = self.vd(self.diff, bb=self.bb + b" ")
        self.assertTrue(any("differs from baseline_sha256" in e for e in errs), errs)
        d = copy.deepcopy(self.diff)
        d["baseline_sha256"] = "0" * 64
        self.assertTrue(any("differs from baseline_sha256" in e for e in self.vd(d)))

    def test_wrong_change_and_counts(self):
        d = copy.deepcopy(self.diff)
        d["per_question"][0]["change"] = "regressed"
        self.assertTrue(self.vd(d))
        d = copy.deepcopy(self.diff)
        d["per_dimension"]["retrieval_hit"]["added"] = 5
        self.assertTrue(self.vd(d))

    def test_undeclared_change_value(self):
        d = copy.deepcopy(self.diff)
        d["per_question"][0]["change"] = "better"
        self.assertTrue(any("not allowed" in e for e in self.vd(d)))

    def test_blended_key_in_diff(self):
        d = copy.deepcopy(self.diff)
        d["per_dimension"]["retrieval_hit"]["overall"] = 1
        self.assertTrue(self.vd(d))


class Cli(ValidatorBase):
    def write(self, name, obj):
        p = os.path.join(self.tmp.name, name)
        with open(p, "wb") as f:
            f.write(ts.encode(obj) if not isinstance(obj, bytes) else obj)
        return p

    def test_cli_exit_codes(self):
        self.write(records.run_filename("run"), self.run)
        self.write(records.run_filename("base"), self.base)
        good = self.write(diff.diff_filename("run", "base"), self.diff)
        self.assertEqual(validate.main([good]), 0)
        bad = copy.deepcopy(self.diff)
        bad["baseline_sha256"] = "1" * 64
        p = self.write("diff-run-vs-base.json", bad)
        self.assertEqual(validate.main([p]), 1)
        blended = copy.deepcopy(self.run)
        blended["blended_score"] = 1
        self.assertEqual(validate.main([self.write("blended.json", blended)]), 1)
        self.assertEqual(validate.main([os.path.join(self.tmp.name, "nope.json")]), 2)


if __name__ == "__main__":
    unittest.main()
