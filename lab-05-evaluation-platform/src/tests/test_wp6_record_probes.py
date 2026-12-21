"""WP-6: the committed WP-3 record differs from a fresh record only in the three probe rows, and only in four fields."""
import json
import os
import unittest

import testsupport as ts
import canfail_suite as cs
import evidence as ev
import records
import run_lab05_wp3 as cmd

FROZEN = ev.DEFAULT_ROOT
COMMITTED = os.path.join(ts.LAB, "docs", "engineering", "returns", "evidence", "wp3-canfail-record.json")
PROBES = ["CF-FU3", "CF-FU4", "CF-FU6"]
CHANGED = {"detected", "outcome", "observed_signal", "label"}


class ProbeRows(unittest.TestCase):
    def test_probe_rows_differ_only_in_the_four_result_fields(self):
        if not os.path.exists(COMMITTED):
            self.skipTest("no committed record")
        with open(COMMITTED, "rb") as f:
            raw = f.read()
        old = json.loads(raw.decode("utf-8"))
        self.assertEqual(raw, records.canonical_bytes(old))
        fresh = cs.build_record(cs.run(FROZEN), cmd.wp2.PINNED_MANIFEST_SHA256)
        self.assertEqual(old["not_matched_case_ids"], PROBES)
        self.assertEqual(fresh["not_matched_case_ids"], [])
        o = {c["case_id"]: c for c in old["cases"]}
        n = {c["case_id"]: c for c in fresh["cases"]}
        for p in PROBES:
            self.assertEqual(set(o[p]), set(n[p]), p)
            for k in set(o[p]) - CHANGED:
                self.assertEqual(o[p][k], n[p][k], "%s.%s" % (p, k))


if __name__ == "__main__":
    unittest.main()
