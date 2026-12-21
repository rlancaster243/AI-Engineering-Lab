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

    def test_test_set_sha256_must_match_result_rows(self):
        r = copy.deepcopy(self.run)
        r["test_set"]["sha256"] = "0" * 64
        errs = validate.validate_run(r)
        self.assertTrue(any("test_set.sha256 does not match" in e for e in errs), errs)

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
        self.assertTrue(any("sorted" in e for e in validate.validate_run(self.run, raw)))

    def test_check_frozen_exit_must_be_zero(self):
        for bad in (1, 0.0, False, "0"):
            r = copy.deepcopy(self.run)
            r["evidence"]["check_frozen_exit"] = bad
            self.assertTrue(validate.validate_run(r), bad)

    def test_compact_sorted_key_record_passes_and_unsorted_fails(self):
        compact = json.dumps(self.run, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self.assertEqual(validate.validate_run(self.run, compact), [])
        unsorted = json.dumps(self.run, separators=(",", ":")).encode("utf-8")
        self.assertTrue(any("sorted" in e for e in validate.validate_run(self.run, unsorted)))

    def test_judge_on_a_rule_dimension_is_rejected(self):
        def judged(rate, n):
            r = copy.deepcopy(self.run)
            for row in r["results"]:
                row.update({"kind": "judge", "judge_id": "j", "agreement_rate": rate, "agreement_n": n})
            return r
        errs = validate.validate_run(judged(0.8, 5))
        self.assertTrue(any("judge row on the rule dimension" in e for e in errs), errs)
        self.assertTrue(any("does not match the scorer_set kind" in e for e in errs), errs)
        self.assertTrue(validate.validate_run(judged(1.5, 5)))
        self.assertTrue(validate.validate_run(judged(0.8, 0)))
        r = copy.deepcopy(self.run)
        r["scorer_set"][0]["kind"] = "judge"
        errs = validate.validate_run(r)
        self.assertTrue(any("scorer kind" in e for e in errs), errs)
        self.assertTrue(any("scorer_set kind" in e for e in errs), errs)

    def test_reordered_rows_pass(self):
        r = copy.deepcopy(self.run)
        r["results"].reverse()
        self.assertEqual(validate.validate_run(r, ts.encode(r)), [])
        d = copy.deepcopy(self.diff)
        d["per_question"].reverse()
        self.assertEqual(self.vd(d), [])

    def test_detail_value_types_are_enforced(self):
        def with_detail(dim, **kw):
            r = copy.deepcopy(self.run)
            row = next(x for x in r["results"] if x["dimension"] == dim)
            row["detail"] = dict(row["detail"], **kw)
            return validate.validate_run(r)
        self.assertTrue(any("declared type" in e for e in with_detail("retrieval_hit", gold_rank=0.73)))
        self.assertTrue(any("declared type" in e for e in with_detail("retrieval_hit", gold_rank=True)))
        self.assertEqual(with_detail("retrieval_hit", gold_rank=3), [])

    def test_observed_detail_value_cases_are_rejected(self):
        import scorer_citation_valid as cv
        import scorer_grounding as gr
        good = {"citation_only_answer": False, "citations_checked": 2, "claims_checked": 1,
                "claims_with_invalid_citation": 0, "invalid_reasons": {}, "uncited_claims": 0,
                "unchecked_citations": 0, "vacuous": False}
        self.assertEqual(validate._detail_errors(good, cv, "r"), [])
        bad = dict(good, invalid_reasons={"overall_blended_score": 0.73})
        errs = validate._detail_errors(bad, cv, "r")
        self.assertTrue(any("declared type" in e for e in errs), errs)
        self.assertTrue(any("blended" in e for e in errs), errs)
        bad = dict(good, invalid_reasons={"overall_blended_score": 1})  # type ok, name blended
        self.assertTrue(any("blended" in e for e in validate._detail_errors(bad, cv, "r")))
        bad = dict(good, claims_checked=0.73)
        self.assertTrue(any("declared type" in e for e in validate._detail_errors(bad, cv, "r")))
        g = {"answer_kind": "answer", "citation_only_answer": False, "claims_checked": 1, "claims_cut_by_action": 0,
             "fail_statuses": {}, "needs_read_claims": 0, "recorded_claims_supported": None,
             "unsupported_claims": 0, "vacuous": False}
        self.assertEqual(validate._detail_errors(g, gr, "r"), [])
        self.assertTrue(validate._detail_errors(dict(g, fail_statuses=[1]), gr, "r"))
        self.assertTrue(validate._detail_errors(dict(g, vacuous=1), gr, "r"))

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

    def test_diff_validates_companion_records(self):
        run2 = copy.deepcopy(self.run)
        run2["results"].append(copy.deepcopy(run2["results"][0]))
        run2["results"][-1]["value"] = "miss" if run2["results"][0]["value"] == "hit" else "hit"
        errs = self.vd(self.diff, run=run2)
        self.assertTrue(any(e.startswith("run record:") and "duplicate" in e for e in errs), errs)
        base2 = copy.deepcopy(self.base)
        base2["schema"] = "l05-run/9"
        errs = self.vd(self.diff, base=base2)
        self.assertTrue(any(e.startswith("baseline record:") and "schema" in e for e in errs), errs)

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


def _row(q, dim, value):
    return {"question_id": q, "subset": "Q", "dimension": dim, "value": value, "detail": {}, "label": "OBSERVED"}


def _add_grounding(rec, rows):
    import scorer_grounding
    rec["scorer_set"].append(records.scorer_entry(scorer_grounding))
    rec["results"] = records.sort_results(rec["results"] + rows)
    rec["per_dimension_counts"] = records.count_results(rec["results"])


class UnionAndStructure(ValidatorBase):
    def test_run_only_dimension_gives_added_rows(self):
        run2 = copy.deepcopy(self.run)
        _add_grounding(run2, [_row("Q01", "grounding", "pass"), _row("Q02", "grounding", "fail")])
        d = diff.build_diff(run2, self.base, self.bb)
        added = [r for r in d["per_question"] if r["dimension"] == "grounding"]
        self.assertEqual([(r["question_id"], r["change"], r["baseline"]) for r in added],
                         [("Q01", "added", None), ("Q02", "added", None)])
        self.assertEqual(d["per_dimension"]["grounding"]["added"], 2)
        self.assertEqual(self.vd(d, run=run2), [])

    def test_baseline_only_dimension_gives_removed_rows(self):
        base2 = copy.deepcopy(self.base)
        _add_grounding(base2, [_row("Q01", "grounding", "pass")])
        bb2 = ts.encode(base2)
        d = diff.build_diff(self.run, base2, bb2)
        rem = [r for r in d["per_question"] if r["dimension"] == "grounding"]
        self.assertEqual([(r["question_id"], r["change"], r["run"]) for r in rem], [("Q01", "removed", None)])
        self.assertEqual(self.vd(d, base=base2, bb=bb2), [])

    def test_diff_dropping_run_only_rows_is_rejected(self):
        run2 = copy.deepcopy(self.run)
        _add_grounding(run2, [_row("Q01", "grounding", "pass")])
        d = diff.build_diff(run2, self.base, self.bb)
        d["per_question"] = [r for r in d["per_question"] if r["dimension"] != "grounding"]
        del d["per_dimension"]["grounding"]
        errs = self.vd(d, run=run2)
        self.assertTrue(any("missing a per-question row for Q01 grounding" in e for e in errs), errs)

    def test_undeclared_detail_key_fails_and_top_level_blended_score_fails(self):
        r = copy.deepcopy(self.run)
        r["results"][0]["detail"]["overall_score_all_dimensions"] = 0.73
        self.assertTrue(any("not declared" in e for e in validate.validate_run(r)))
        r = copy.deepcopy(self.run)
        r["results"][0]["detail"] = {"claims_total": 2, "nested": {"overall_mean": 1}}
        self.assertTrue(any("not declared" in e for e in validate.validate_run(r)))
        r = copy.deepcopy(self.run)
        self.assertEqual(validate.validate_run(r), [])
        r["blended_score"] = 0.5
        self.assertTrue(any("blended" in e for e in validate.validate_run(r)))
        r = copy.deepcopy(self.run)
        r["results"][0]["total"] = 3
        self.assertTrue(validate.validate_run(r))

    def test_contract_shaped_record_without_extra_fields_passes(self):
        r = copy.deepcopy(self.run)
        del r["test_set"]["regression_only"]
        del r["subject"]["evidence_sha256"]
        self.assertEqual(validate.validate_run(r, ts.encode(r)), [])
        r["test_set"]["regression_only"] = "yes"
        self.assertTrue(validate.validate_run(r))
        r = copy.deepcopy(self.run)
        r["subject"]["evidence_sha256"] = {"other": "0" * 64}
        self.assertTrue(validate.validate_run(r))

    def test_malformed_inputs_give_errors_not_crashes(self):
        r = copy.deepcopy(self.run)
        r["results"][0]["dimension"] = ["retrieval_hit"]
        self.assertTrue(validate.validate_run(r))
        r = copy.deepcopy(self.run)
        r["scorer_set"][0]["dimension"] = ["x"]
        self.assertTrue(validate.validate_run(r))
        d = copy.deepcopy(self.diff)
        d["per_question"][0]["dimension"] = ["retrieval_hit"]
        self.assertTrue(self.vd(d))
        d = copy.deepcopy(self.diff)
        d["per_question"][0]["question_id"] = ["Q01"]
        self.assertTrue(self.vd(d))
        base2 = {"run_id": "base"}  # no results, no per_dimension_counts
        self.assertTrue(any("baseline record" in e and "results" in e for e in self.vd(self.diff, base=base2)))
        self.assertTrue(self.vd(self.diff, run=[1]))

    def test_file_level_malformed_does_not_crash(self):
        p = os.path.join(self.tmp.name, "run-x.json")
        for obj in ([1, 2], {"schema": "l05-run/1", "results": 5}, {"schema": "l05-run/1", "run_id": ["a"]}):
            with open(p, "wb") as f:
                f.write(ts.encode(obj))
            self.assertTrue(validate.validate_file(p))
            self.assertEqual(validate.main([p]), 1)


class Cli(ValidatorBase):
    def write(self, name, obj):
        p = os.path.join(self.tmp.name, name)
        with open(p, "wb") as f:
            f.write(ts.encode(obj) if not isinstance(obj, bytes) else obj)
        return p

    def test_diff_with_missing_companion_records_is_invalid_exit_1(self):
        p = self.write(diff.diff_filename("run", "base"), self.diff)
        self.assertEqual(validate.main([p]), 1)
        self.assertEqual(validate.main([os.path.join(self.tmp.name, "absent.json")]), 2)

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
