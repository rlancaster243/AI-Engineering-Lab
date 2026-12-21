"""Follow-up tests for opposing conflict passage verdict checks."""

import copy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

FU_DIR = Path(__file__).resolve().parent
LAB_DIR = FU_DIR.parents[1]
if str(FU_DIR) not in sys.path:
    sys.path.insert(0, str(FU_DIR))

import check_fu_opposing


def check_all_contradicts(result):
    if result["contradicts_count"] != result["opposing_count"]:
        raise AssertionError(
            f"expected all {result['opposing_count']} opposing passages to be contradicts, "
            f"got {result['contradicts_count']}"
        )


class TestOpposingConflictPassages(unittest.TestCase):
    def setUp(self):
        self.verifier_path = LAB_DIR / "outputs" / "wp4-verifier.json"
        self.results_path = LAB_DIR / "outputs" / "wp4-results.json"
        self.verifier = json.loads(self.verifier_path.read_text(encoding="utf-8"))
        self.results = json.loads(self.results_path.read_text(encoding="utf-8"))

    def test_committed_outputs_have_eight_opposing_all_contradicts(self):
        report = check_fu_opposing.check_opposing(self.verifier, self.results)
        self.assertEqual(report["opposing_count"], 8)
        self.assertEqual(report["contradicts_count"], 8)
        self.assertEqual(len(report["rows"]), 8)
        for row in report["rows"]:
            self.assertEqual(
                set(row.keys()), {"id", "claim", "source", "start_line", "verdict"}
            )
            self.assertEqual(row["verdict"], "contradicts")
        check_all_contradicts(report)

    def test_planted_supports_on_opposing_row_drops_contradicts_count(self):
        mutated = copy.deepcopy(self.verifier)
        changed = False
        for row in mutated["verdicts"]:
            if (
                row.get("id") == "L04-Q01"
                and row.get("claim") == "1913"
                and row.get("citation", {}).get("source") == "charter.txt"
                and row.get("citation", {}).get("start_line") == 2
            ):
                row["verdict"] = "supports"
                changed = True
                break
        self.assertTrue(changed)

        with TemporaryDirectory(prefix="fu-opp-") as tmp:
            verifier_copy = Path(tmp) / "wp4-verifier.json"
            out_path = Path(tmp) / "report.json"
            verifier_copy.write_text(json.dumps(mutated), encoding="utf-8")
            proc = subprocess.run(
                [
                    sys.executable, "-B",
                    str(FU_DIR / "check_fu_opposing.py"),
                    "--verifier", str(verifier_copy),
                    "--results", str(self.results_path),
                    "--out", str(out_path),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            report = json.loads(proc.stdout)
            self.assertEqual(report, json.loads(out_path.read_text(encoding="utf-8")))
            self.assertEqual(report["opposing_count"], 8)
            self.assertEqual(report["contradicts_count"], 7)
            with self.assertRaises(AssertionError):
                check_all_contradicts(report)

    def test_same_value_supports_row_is_not_counted_as_opposing(self):
        same_value_verifier = {
            "verdicts": [
                {
                    "id": "L04-Q01",
                    "claim": "1912",
                    "citation": {"source": "charter.txt", "start_line": 2, "end_line": 2},
                    "verdict": "supports",
                }
            ]
        }
        report = check_fu_opposing.check_opposing(same_value_verifier, self.results)
        self.assertEqual(report["opposing_count"], 0)
        self.assertEqual(report["contradicts_count"], 0)
        self.assertEqual(report["rows"], [])


if __name__ == "__main__":
    unittest.main()
