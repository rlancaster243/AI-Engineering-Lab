import hashlib
import json
import os
import tempfile
import unittest

import testsupport as ts
import dimensions
import diff
import records
import scorer_retrieval_hit


class Records(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_run_record_shape(self):
        rec = ts.small_run(self.tmp.name, "r1", {"Q01": 1, "Q02": None, "Q03": 2})
        self.assertEqual(rec["schema"], "l05-run/1")
        self.assertEqual(rec["per_dimension_counts"], {"retrieval_hit": {"hit": 2, "miss": 1, "n": 3}})
        self.assertEqual([(r["dimension"], r["question_id"]) for r in rec["results"]],
                         [("retrieval_hit", "Q01"), ("retrieval_hit", "Q02"), ("retrieval_hit", "Q03")])
        self.assertEqual(rec["evidence"]["check_frozen_exit"], 0)
        self.assertNotIn("score", json.dumps(rec).replace("scorer", ""))

    def test_scorer_set_holds_code_sha(self):
        rec = ts.small_run(self.tmp.name, "r1", {"Q01": 1})
        with open(scorer_retrieval_hit.__file__, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        e = rec["scorer_set"][0]
        self.assertEqual((e["dimension"], e["code_sha256"], e["kind"]), ("retrieval_hit", sha, "rule"))

    def test_canonical_bytes_deterministic_sorted_no_volatile_fields(self):
        a = ts.encode(ts.small_run(self.tmp.name, "r1", {"Q01": 1, "Q02": None}))
        with tempfile.TemporaryDirectory() as t2:
            b = ts.encode(ts.small_run(t2, "r1", {"Q01": 1, "Q02": None}))
        self.assertEqual(a, b)
        text = a.decode()
        self.assertNotIn(self.tmp.name, text)
        self.assertNotIn(ts.LAB, text)
        obj = json.loads(text)
        self.assertEqual(text, json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n")


class Diff(unittest.TestCase):
    def build(self, base_ranks, run_ranks):
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            base = ts.small_run(t1, "base", base_ranks)
            run = ts.small_run(t2, "run", run_ranks)
        return run, base, ts.encode(base)

    def test_every_change_kind_and_every_pair_has_a_row(self):
        run, base, bb = self.build({"Q01": None, "Q02": 1, "Q03": 1, "Q04": 1},
                                   {"Q01": 1, "Q02": None, "Q03": 1, "Q05": 2})
        d = diff.build_diff(run, base, bb)
        changes = {r["question_id"]: r["change"] for r in d["per_question"]}
        self.assertEqual(changes, {"Q01": "improved", "Q02": "regressed", "Q03": "unchanged",
                                   "Q04": "removed", "Q05": "added"})
        self.assertEqual(d["per_dimension"]["retrieval_hit"],
                         {"improved": 1, "regressed": 1, "unchanged": 1, "added": 1, "removed": 1})
        removed = [r for r in d["per_question"] if r["change"] == "removed"][0]
        self.assertEqual((removed["baseline"], removed["run"]), ("hit", None))
        self.assertEqual(d["baseline_sha256"], hashlib.sha256(bb).hexdigest())

    def test_unchanged_rows_are_kept(self):
        run, base, bb = self.build({"Q01": 1, "Q02": None}, {"Q01": 1, "Q02": None})
        d = diff.build_diff(run, base, bb)
        self.assertEqual(len(d["per_question"]), 2)
        self.assertEqual({r["change"] for r in d["per_question"]}, {"unchanged"})

    def test_dimension_direction(self):
        self.assertEqual(diff.classify("grounding", "fail", "pass"), "improved")
        self.assertEqual(diff.classify("grounding", "pass", "fail"), "regressed")
        self.assertEqual(diff.classify("citation_valid", "pass", "pass"), "unchanged")
        self.assertTrue(dimensions.rank("retrieval_hit", "hit") > dimensions.rank("retrieval_hit", "miss"))


if __name__ == "__main__":
    unittest.main()
