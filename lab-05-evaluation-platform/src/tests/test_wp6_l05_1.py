"""WP-6 L05-1 tests: CF-FU3 (validator), CF-FU6 (validator), CF-FU4 (citation_valid scorer)."""
import ast
import copy
import json
import os
import tempfile
import unittest

import testsupport as ts
import canfail_suite as cs
import evidence as ev
import scorer_citation_valid as cv
import scorer_grounding as gr
import validate

FROZEN = ev.DEFAULT_ROOT
GOOD = "[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:005]"
PLANTED = "[pg43-chapters-1-5 | NO SUCH SECTION | pg43-chapters-1-5:99:999]"


def cite_row(qid, cites):
    return {"id": qid, "answer_kind": "citation_only", "citation_only_answer": True, "claims": [],
            "units": [{"kind": "citation_only", "text": "x", "paragraph_index": 0, "citations": list(cites)}]}


class RecordProbes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.recs = os.path.join(cls.tmp.name, "recs")
        rc, err = cs.build_wp2_records(FROZEN, cls.recs)
        assert rc == 0, err

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _copy(self, name):
        d = os.path.join(self.tmp.name, name)
        cs._copy_records(self.recs, d)
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        return d

    def test_valid_wp2_records_still_validate(self):
        for n in sorted(os.listdir(self.recs)):
            self.assertEqual(validate.validate_file(os.path.join(self.recs, n)), [], n)

    def test_fu3_note_under_fail_statuses_is_rejected_as_blended_key(self):
        d = self._copy("fu3")
        cs._plant_fu3(d)
        errs = validate.validate_file(os.path.join(d, cs.RUN_JSON))
        self.assertTrue(any("blended or combined score key" in e and "'note'" in e for e in errs), errs)

    def test_fu3_suite_case_is_detected(self):
        row = cs.case_probe_record("CF-FU3", self.recs, os.path.join(self.tmp.name, "w3"), cs._plant_fu3, "blended or combined score key")
        self.assertTrue(row["detected"], row["observed_signal"])
        self.assertEqual(row["outcome"], "detected")

    def test_real_status_keys_are_accepted(self):
        d = {"answer_kind": "answer", "citation_only_answer": False, "claims_checked": 3, "claims_cut_by_action": 0,
             "fail_statuses": {"FAIL_NO_VALID_CITATION": 1, "FAIL_LEXICAL_LOW": 1, "FAIL_TRUNCATED": 1},
             "needs_read_claims": 0, "recorded_claims_supported": None, "unsupported_claims": 3, "vacuous": False}
        self.assertEqual(validate._detail_errors(d, gr, "r"), [])

    def test_free_text_status_keys_are_rejected(self):
        for key in ("note", "score", "Fail_low", "FAIL", "fail_x", "PASS lower", ""):
            d = {"fail_statuses": {key: 75}}
            errs = validate._detail_errors(d, gr, "r")
            self.assertTrue(any("blended or combined score key" in e for e in errs), (key, errs))

    def test_fu6_other_id_and_wrong_sha_is_rejected_with_test_set_reason(self):
        d = self._copy("fu6")
        cs._plant_fu6(d)
        errs = validate.validate_file(os.path.join(d, cs.RUN_JSON))
        self.assertTrue(any("test_set" in e for e in errs), errs)
        self.assertTrue(any("test_set.id" in e for e in errs), errs)

    def test_fu6_other_id_with_right_sha_is_rejected(self):
        d = self._copy("fu6b")
        p = os.path.join(d, cs.RUN_JSON)
        obj = cs._load_json(p)
        obj["test_set"]["id"] = "other-test-set-id"
        cs.records.write_record(obj, p)
        errs = validate.validate_file(p)
        self.assertTrue(any("test_set.id 'other-test-set-id' is not a registered" in e for e in errs), errs)

    def test_fu6_registered_id_with_wrong_sha_is_rejected(self):
        d = self._copy("fu6c")
        p = os.path.join(d, cs.RUN_JSON)
        obj = cs._load_json(p)
        obj["test_set"]["sha256"] = "0" * 64
        cs.records.write_record(obj, p)
        self.assertTrue(any("test_set.sha256 does not match" in e for e in validate.validate_file(p)))

    def test_fu6_suite_case_is_detected(self):
        row = cs.case_probe_record("CF-FU6", self.recs, os.path.join(self.tmp.name, "w6"), cs._plant_fu6, "test_set")
        self.assertTrue(row["detected"], row["observed_signal"])


class Fu4Structural(unittest.TestCase):
    def test_planted_id_is_structurally_invalid_and_real_id_is_not(self):
        self.assertTrue(cv.structurally_invalid(PLANTED))
        self.assertFalse(cv.structurally_invalid(GOOD))

    def test_each_structural_rule(self):
        src = "pg43-chapters-1-5"
        t = cv.SECTION_TITLES
        self.assertTrue(cv.structurally_invalid("[%s | %s | %s:06:001]" % (src, t[1], src)))   # section outside 1..5
        self.assertTrue(cv.structurally_invalid("[%s | %s | %s:00:001]" % (src, t[1], src)))
        self.assertTrue(cv.structurally_invalid("[%s | %s | %s:01:000]" % (src, t[1], src)))   # ordinal 0
        self.assertTrue(cv.structurally_invalid("[%s | %s | %s:01:029]" % (src, t[1], src)))   # past 28
        self.assertFalse(cv.structurally_invalid("[%s | %s | %s:01:028]" % (src, t[1], src)))
        self.assertTrue(cv.structurally_invalid("[%s | %s | %s:03:018]" % (src, t[3], src)))   # past 17
        self.assertTrue(cv.structurally_invalid("[%s | %s | %s:02:003]" % (src, t[1], src)))   # title of another section
        self.assertTrue(cv.structurally_invalid("[%s | %s | other:01:001]" % (src, t[1])))     # source differs

    def test_not_lab01_form_is_counted_only(self):
        for c in ("[a]", "[b]", "no brackets", "", None, 7):
            self.assertFalse(cv.structurally_invalid(c), c)

    def test_table_matches_frozen_chunk_stats(self):
        text = ev.Evidence(FROZEN).read("docs/engineering/returns/evidence/wp2-chunk-stats.txt").decode("utf-8")
        line = [x for x in text.split("\n") if x.startswith("chunks per section:")][0]
        pairs = ast.literal_eval(line.split(":", 1)[1].strip())  # a literal list of tuples from the frozen file
        self.assertEqual(dict(pairs), cv.SECTION_CHUNKS)

    def test_section_titles_match_frozen_mapping_files(self):
        evidence = ev.Evidence(FROZEN)
        seen = {}
        def walk(o):
            if isinstance(o, dict):
                if "section_number" in o and "section" in o:
                    seen.setdefault(o["section_number"], set()).add(o["section"])
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        for name in ("generate", "descriptive"):
            walk(json.loads(evidence.read("checker/output/wp6/mapping-%s.json" % name).decode("utf-8")))
        self.assertEqual(sorted(seen), sorted(cv.SECTION_TITLES))
        for n, title in cv.SECTION_TITLES.items():
            self.assertEqual(seen[n], {title}, n)

    def test_limit_in_range_id_that_no_chunk_holds_is_not_caught(self):
        # Documented limit: structure only. An id inside the range is accepted even if no such chunk exists.
        out = cv.score([cite_row("F01", ["[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:028]"])])
        self.assertEqual(out[0]["value"], "pass")

    def test_scorer_fails_the_planted_row_and_passes_the_real_one(self):
        bad = cv.score([cite_row("F01", [PLANTED])])[0]
        good = cv.score([cite_row("F01", [GOOD])])[0]
        self.assertEqual((bad["value"], bad["detail"]["structurally_invalid_citations"], bad["detail"]["unchecked_citations"]),
                         ("fail", 1, 1))
        self.assertEqual((good["value"], good["detail"]["structurally_invalid_citations"]), ("pass", 0))
        self.assertEqual(validate._detail_errors(bad["detail"], cv, "r"), [])

    def test_baseline_f01_and_f02_stay_pass(self):
        rows = ev.Evidence(FROZEN).json("checker/output/wp6/mapping-descriptive.json")["rows"]
        out = {r["question_id"]: r for r in cv.score(rows)}
        for q in ("F01", "F02"):
            self.assertEqual(out[q]["value"], "pass")
            self.assertEqual(out[q]["detail"]["structurally_invalid_citations"], 0)
        self.assertEqual(sum(r["detail"]["structurally_invalid_citations"] for r in out.values()), 0)

    def test_fu4_suite_case_is_detected_with_regressed_f01(self):
        evidence = ev.Evidence(FROZEN)
        with tempfile.TemporaryDirectory() as work:
            row = cs.case_fu4(evidence, cs._baselines(evidence), work)
        self.assertTrue(row["detected"], row["observed_signal"])
        self.assertIn("(F01, citation_valid) regressed", row["observed_signal"])

    def test_claims_rows_ignore_unit_citation_structure(self):
        r = cite_row("Q01", [PLANTED])
        r.update(answer_kind="answer", citation_only_answer=False,
                 claims=[{"valid_citations": [GOOD], "invalid_citations": [], "has_invalid_citation": False}])
        self.assertEqual(cv.score([r])[0]["value"], "pass")


class Controls(unittest.TestCase):
    def test_suite_required_probes_control_on_head(self):
        rows = cs.run(FROZEN)
        by = {r["case_id"]: r for r in rows}
        self.assertTrue(all(r["detected"] for r in rows), [r["case_id"] for r in rows if not r["detected"]])
        for cid in ("CF-FU3", "CF-FU4", "CF-FU6"):
            self.assertEqual(by[cid]["outcome"], "detected")
        self.assertEqual(by["CF-CTRL"]["outcome"], "detected")
        # expected signals of the cases are unchanged by L05-1
        with open(os.path.join(ts.LAB, "docs", "engineering", "returns", "evidence", "wp3-canfail-record.json"), "rb") as f:
            old = {c["case_id"]: c["expected_signal"] for c in json.loads(f.read().decode("utf-8"))["cases"]}
        self.assertEqual({k: v["expected_signal"] for k, v in by.items()}, old)


if __name__ == "__main__":
    unittest.main()
