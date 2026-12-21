"""Follow-up tests for WP-4 case log output (wp4-case-logs.jsonl)."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

LAB_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = LAB_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import run_wp4


ADAPTER_RUN_CASE_IDS = (
    "WP3-W01",
    "WP3-W02",
    "WP3-W03",
    "WP3-W04",
    "WP3-S01",
    "WP3-S02",
    "WP3-S03",
    "WP3-S04",
    "WP3-S05",
)


class TestWp4CaseLogs(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(prefix="fu-case-logs-")
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.scratch = root / "scratch"
        self.out_dir = root / "out"
        self.scratch.mkdir()
        run_wp4.run(LAB_DIR, self.scratch, output_dir=self.out_dir)

    def _read_case_logs(self):
        case_log_path = self.out_dir / "wp4-case-logs.jsonl"
        self.assertTrue(case_log_path.is_file(), "wp4-case-logs.jsonl must exist")
        lines = case_log_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines]

    def test_case_logs_file_has_one_row_per_case_in_order(self):
        cases_data = json.loads((LAB_DIR / "tests/wp3-cases.json").read_text(encoding="utf-8"))
        expected_ids = [case["id"] for case in cases_data["cases"]]
        records = self._read_case_logs()
        self.assertEqual([record["case_id"] for record in records], expected_ids)
        for record in records:
            self.assertEqual(set(record.keys()), {"case_id", "events"})
            self.assertIsInstance(record["events"], list)

    def test_adapter_run_cases_have_search_and_fetch_events(self):
        by_id = {record["case_id"]: record["events"] for record in self._read_case_logs()}
        for case_id in ADAPTER_RUN_CASE_IDS:
            with self.subTest(case_id=case_id):
                self.assertIn(case_id, by_id)
                events = by_id[case_id]
                self.assertTrue(events)
                for event in events:
                    self.assertEqual(event.get("question_id"), case_id)
                event_types = [event.get("event") for event in events]
                searches = [e for e in events if e.get("event") in ("search", "search_error")]
                self.assertEqual(len(searches), 1)
                self.assertEqual(searches[0]["event"], "search")
                expected_fetches = list(
                    dict.fromkeys(hit["source"] for hit in searches[0]["results"])
                )
                fetch_sources = [e["source"] for e in events if e.get("event") == "fetch"]
                self.assertGreaterEqual(len(fetch_sources), 1)
                self.assertEqual(fetch_sources, expected_fetches)
                self.assertTrue(all(t in ("search", "fetch") for t in event_types))

    def test_baseline_rows_excluded_from_case_logs(self):
        baseline_lines = (self.out_dir / "wp4-search-fetch-log.jsonl").read_text(
            encoding="utf-8"
        ).splitlines()
        baseline_ids = {json.loads(line)["question_id"] for line in baseline_lines}
        self.assertTrue(baseline_ids)
        for record in self._read_case_logs():
            self.assertNotIn(record["case_id"], baseline_ids)
            for event in record["events"]:
                self.assertNotIn(event.get("question_id"), baseline_ids)

    def test_case_logs_file_byte_identical_to_committed(self):
        produced = (self.out_dir / "wp4-case-logs.jsonl").read_bytes()
        committed = (LAB_DIR / "outputs" / "wp4-case-logs.jsonl").read_bytes()
        self.assertEqual(produced, committed)

    def test_earlier_outputs_stay_byte_identical_to_committed(self):
        for name in ("wp4-search-fetch-log.jsonl", "wp4-drafts.json"):
            with self.subTest(file=name):
                produced = (self.out_dir / name).read_bytes()
                committed = (LAB_DIR / "outputs" / name).read_bytes()
                self.assertEqual(produced, committed)


if __name__ == "__main__":
    unittest.main()
