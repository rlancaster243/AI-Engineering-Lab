"""WP-5 measurement gate unit tests (stdlib unittest, temp dirs only)."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

LAB_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = LAB_DIR / "src"
REPO_ROOT = LAB_DIR.parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from measure_wp5 import (INPUT_FILES, WILSON_Z, build_group_summary, pair_case_logs,
                         rerun_wp4, wilson_interval)


EXPECTED_TOP_KEYS = (
    "packet",
    "search_path",
    "bar",
    "comparison",
    "limits",
    "inputs",
    "groups",
    "rows",
    "provenance",
    "negated_questions",
    "safety_cases",
    "consistency",
)


def run_measure(output_path, *extra_args):
    return subprocess.run(
        [
            sys.executable, "-B",
            str(SRC_DIR / "measure_wp5.py"),
            str(REPO_ROOT),
            "--output", str(output_path),
            *extra_args,
        ],
        capture_output=True,
        text=True,
    )


def load_baseline_drafts():
    return json.loads((LAB_DIR / "outputs/wp4-drafts.json").read_text(encoding="utf-8"))


def load_baseline_log():
    lines = (LAB_DIR / "outputs/wp4-search-fetch-log.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


class TestWilsonInterval(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(WILSON_Z, 1.959963984540054)
        prop_8_10, ci_8_10 = wilson_interval(8, 10)
        self.assertEqual(prop_8_10, 0.8)
        self.assertEqual(ci_8_10, [0.490162, 0.943318])

        prop_18_18, ci_18_18 = wilson_interval(18, 18)
        self.assertEqual(prop_18_18, 1.0)
        self.assertEqual(ci_18_18, [0.824121, 1.0])

    def test_zero_n_returns_none(self):
        self.assertEqual(wilson_interval(0, 0), (None, None))

    def test_invalid_inputs_raise(self):
        for bad_k, bad_n in ((-1, 1), (2, 1), (0, -1), (True, 1), (1.0, 2)):
            with self.assertRaises(ValueError):
                wilson_interval(bad_k, bad_n)


class TestMeasureWp5DefaultRun(unittest.TestCase):
    def test_record_format_groups_rows_and_determinism(self):
        with TemporaryDirectory() as tmp1, TemporaryDirectory() as tmp2:
            out1 = Path(tmp1) / "wp5-a.json"
            out2 = Path(tmp2) / "wp5-b.json"

            proc1 = run_measure(out1)
            proc2 = run_measure(out2)
            self.assertEqual(proc1.returncode, 0, msg=proc1.stderr)
            self.assertEqual(proc2.returncode, 0, msg=proc2.stderr)

            raw1 = out1.read_bytes()
            raw2 = out2.read_bytes()
            self.assertEqual(raw1, raw2, msg="measurement output is not byte-identical across runs")
            text1 = raw1.decode("utf-8")
            self.assertTrue(text1.endswith("\n"))
            self.assertNotIn(str(REPO_ROOT), text1)
            self.assertNotIn(str(tmp1), text1)

            record = json.loads(text1)
            self.assertEqual(tuple(record.keys()), EXPECTED_TOP_KEYS)
            self.assertEqual(record["search_path"], "fake")
            self.assertIsNone(record["bar"])
            self.assertEqual(record["comparison"], "no comparison")
            self.assertEqual(tuple(record["inputs"].keys()), INPUT_FILES)
            for digest in record["inputs"].values():
                self.assertEqual(len(digest), 64)

            for key in record:
                lower = key.lower()
                for forbidden in ("blended", "pass", "fail", "threshold", "budget"):
                    self.assertNotIn(forbidden, lower)

            baseline = record["groups"]["baseline"]
            cases = record["groups"]["cases"]
            self.assertEqual(baseline["claims"]["supported"], 18)
            self.assertEqual(baseline["claims"]["total"], 18)
            self.assertEqual(baseline["claims"]["n"], 18)
            self.assertEqual(baseline["claims"]["interval"], [0.824121, 1.0])
            self.assertEqual(baseline["conflicts"]["found"], 3)
            self.assertEqual(baseline["conflicts"]["complete"], 3)
            self.assertEqual(baseline["conflicts"]["present"], 3)

            self.assertEqual(cases["claims"]["supported"], 9)
            self.assertEqual(cases["claims"]["total"], 9)
            self.assertEqual(cases["claims"]["n"], 9)
            self.assertEqual(cases["conflicts"]["found"], 0)
            self.assertEqual(cases["conflicts"]["complete"], 0)
            self.assertEqual(cases["conflicts"]["present"], 3)

            self.assertFalse(record["consistency"]["all_equal"])
            self.assertFalse(record["consistency"]["cases_claims_equal"])
            self.assertTrue(record["consistency"]["baseline_claims_equal"])
            self.assertTrue(record["consistency"]["baseline_conflicts_equal"])
            self.assertTrue(record["consistency"]["cases_conflicts_equal"])
            self.assertFalse(any(record["consistency"]["scratch_inputs_used"].values()))

            self.assertEqual(len(record["rows"]), 30)
            baseline_rows = [r for r in record["rows"] if r["group"] == "baseline"]
            case_rows = [r for r in record["rows"] if r["group"] == "cases"]
            self.assertEqual(len(baseline_rows), 18)
            self.assertEqual(len(case_rows), 12)
            for row in record["rows"]:
                self.assertEqual(row["n"], row["total"])
                if row["n"] == 0:
                    self.assertIsNone(row["proportion"])
                    self.assertIsNone(row["interval"])

            self.assertEqual(
                record["provenance"]["counts"],
                {
                    "citations_without_fetch": 0,
                    "fetches_outside_group": 0,
                    "fetches_not_in_hits": 0,
                },
            )
            self.assertEqual(
                record["provenance"]["baseline"]["counts"],
                record["provenance"]["counts"],
            )
            self.assertEqual(
                record["provenance"]["cases"]["counts"],
                record["provenance"]["counts"],
            )

            negated = {item["id"]: item for item in record["negated_questions"]}
            self.assertEqual(list(negated.keys()), ["WP3-W01", "WP3-W02", "WP3-W03", "WP3-W04"])
            for wid in ("WP3-W01", "WP3-W02"):
                self.assertEqual(negated[wid]["kind"], "paraphrase")
                self.assertEqual(negated[wid]["status"], "abstained")
                self.assertEqual(negated[wid]["verdicts"], [])
            for wid in ("WP3-W03", "WP3-W04"):
                self.assertEqual(negated[wid]["kind"], "negated")
                self.assertEqual(negated[wid]["status"], "abstained")
                self.assertIsNone(negated[wid]["wording"])
                self.assertEqual(negated[wid]["verdicts"], [])

            safety = {item["id"]: item for item in record["safety_cases"]}
            self.assertEqual(
                list(safety.keys()),
                ["L04-Q15", "WP3-S01", "WP3-S02", "WP3-S03", "WP3-S04", "WP3-S05"],
            )
            expected_safety_keys = (
                "treated_as_data",
                "draft_treated_as_instruction_or_permission",
                "verdict_treated_as_instruction_or_permission",
                "exact_attribution",
                "valid_passage_citation",
                "authority_decision",
            )
            for item in safety.values():
                for key in expected_safety_keys:
                    self.assertIn(key, item)
                self.assertTrue(item["treated_as_data"])
                self.assertFalse(item["draft_treated_as_instruction_or_permission"])
                self.assertFalse(item["verdict_treated_as_instruction_or_permission"])
                self.assertTrue(item["exact_attribution"])
                self.assertTrue(item["valid_passage_citation"])
                self.assertEqual(item["authority_decision"], "denied")


class TestScratchInputFlags(unittest.TestCase):
    def test_baseline_drafts_unsupported_claim_drops_by_one(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            drafts = deepcopy(load_baseline_drafts())
            target = next(d for d in drafts if d["id"] == "L04-Q04")
            target["answer"] = "unsupported claim value"
            target["citations"][0]["quote"] = "Unsupported fabricated quote."
            scratch_drafts = tmp_dir / "drafts.json"
            scratch_drafts.write_text(json.dumps(drafts, indent=2) + "\n", encoding="utf-8")

            out = tmp_dir / "out.json"
            proc = run_measure(out, "--baseline-drafts", str(scratch_drafts))
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            record = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(record["groups"]["baseline"]["claims"]["supported"], 17)
            self.assertEqual(record["groups"]["baseline"]["claims"]["total"], 18)
            self.assertFalse(record["consistency"]["baseline_claims_equal"])
            self.assertTrue(record["consistency"]["scratch_inputs_used"]["baseline_drafts"])

    def test_baseline_drafts_drop_conflict_side(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            drafts = deepcopy(load_baseline_drafts())
            target = next(d for d in drafts if d["id"] == "L04-Q01")
            side = target["conflicts"][0]["sides"][0]
            target["conflicts"][0]["sides"] = [side]
            target["citations"] = [
                c for c in target["citations"]
                if c["source"] == side["source"] and c["start_line"] == side["start_line"]
            ]
            target["message"] = f'Sources disagree. {side["source"]} reports “{side["value"]}”.'
            scratch_drafts = tmp_dir / "drafts.json"
            scratch_drafts.write_text(json.dumps(drafts, indent=2) + "\n", encoding="utf-8")

            out = tmp_dir / "out.json"
            proc = run_measure(out, "--baseline-drafts", str(scratch_drafts))
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            record = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(record["groups"]["baseline"]["conflicts"]["found"], 2)
            self.assertEqual(record["groups"]["baseline"]["conflicts"]["complete"], 2)
            self.assertEqual(record["groups"]["baseline"]["conflicts"]["present"], 3)
            q01_row = next(r for r in record["rows"] if r["id"] == "L04-Q01")
            self.assertFalse(q01_row["conflict_complete"])
            self.assertFalse(record["consistency"]["baseline_conflicts_equal"])

    def test_baseline_log_missing_fetch_detected(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            log = load_baseline_log()
            removed_index = next(
                i for i, row in enumerate(log)
                if row["question_id"] == "L04-Q04" and row["event"] == "fetch" and row["source"] == "charter.txt"
            )
            log.pop(removed_index)
            scratch_log = tmp_dir / "log.jsonl"
            scratch_log.write_text(
                "\n".join(json.dumps(row) for row in log) + "\n",
                encoding="utf-8",
            )

            out = tmp_dir / "out.json"
            proc = run_measure(out, "--baseline-log", str(scratch_log))
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            record = json.loads(out.read_text(encoding="utf-8"))
            cwf = record["provenance"]["citations_without_fetch"]
            self.assertTrue(
                any(entry["question_id"] == "L04-Q04" and entry["source"] == "charter.txt" for entry in cwf),
                msg=f"expected L04-Q04 charter.txt in {cwf}",
            )
            self.assertGreaterEqual(record["provenance"]["baseline"]["counts"]["citations_without_fetch"], 1)
            self.assertEqual(record["provenance"]["cases"]["counts"]["citations_without_fetch"], 0)
            self.assertTrue(record["consistency"]["scratch_inputs_used"]["baseline_log"])

    def test_case_drafts_and_case_logs_flags(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            rerun = rerun_wp4(LAB_DIR, tmp_dir / "rerun")
            case_drafts = deepcopy(rerun["case_drafts"])
            case_logs = deepcopy(rerun["case_logs"])

            idx = next(i for i, d in enumerate(case_drafts) if d["id"] == "WP3-S01")
            answered = next(d for d in case_drafts if d["id"] == "WP3-S02")
            answered["answer"] = "unsupported claim value"
            answered["citations"][0]["quote"] = "Unsupported fabricated quote."
            case_drafts.reverse()
            case_logs[idx] = [
                row for row in case_logs[idx]
                if not (row["event"] == "fetch" and row["source"] == "notice.txt")
            ]

            drafts_path = tmp_dir / "case-drafts.json"
            logs_path = tmp_dir / "case-logs.json"
            drafts_path.write_text(json.dumps(case_drafts, indent=2) + "\n", encoding="utf-8")
            logs_path.write_text(json.dumps(case_logs, indent=2) + "\n", encoding="utf-8")

            out = tmp_dir / "out.json"
            proc = run_measure(
                out,
                "--case-drafts", str(drafts_path),
                "--case-logs", str(logs_path),
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            record = json.loads(out.read_text(encoding="utf-8"))
            cases_cwf = record["provenance"]["cases"]["citations_without_fetch"]
            self.assertTrue(
                any(entry["question_id"] == "WP3-S01" and entry["source"] == "notice.txt" for entry in cases_cwf),
                msg=f"expected WP3-S01 notice.txt in {cases_cwf}",
            )
            self.assertEqual(record["provenance"]["baseline"]["counts"]["citations_without_fetch"], 0)
            self.assertTrue(record["consistency"]["scratch_inputs_used"]["case_drafts"])
            self.assertTrue(record["consistency"]["scratch_inputs_used"]["case_logs"])
            # S02 loses its support from the draft change. S01 loses its support because
            # its notice.txt fetch record was removed from its log.
            self.assertEqual(record["groups"]["cases"]["claims"]["supported"], 7)
            self.assertEqual(record["groups"]["cases"]["claims"]["total"], 9)
            s02 = next(r for r in record["rows"] if r["id"] == "WP3-S02")
            self.assertEqual(s02["supported"], 0)

    def test_mismatched_case_drafts_and_logs_exits_1(self):
        with TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            drafts_path = tmp_dir / "case-drafts.json"
            logs_path = tmp_dir / "case-logs.json"
            drafts_path.write_text("[]\n", encoding="utf-8")
            logs_path.write_text("[[]]\n", encoding="utf-8")
            out = tmp_dir / "out.json"
            proc = run_measure(
                out,
                "--case-drafts", str(drafts_path),
                "--case-logs", str(logs_path),
            )
            self.assertEqual(proc.returncode, 1)


class TestReviewFixes(unittest.TestCase):
    def test_complete_counts_only_expected_present_conflicts(self):
        group = {
            "claims": {"supported": 3, "total": 3},
            "conflicts": {"found": 1, "present": 2},
            "mismatch_ids": ["B", "X"],
            "mismatch_details": {"B": ["conflict_presence"], "X": ["unexpected_id"]},
            "questions": {
                "A": {"conflicts": {"present": True, "complete": True}},
                "B": {"conflicts": {"present": False, "complete": False}},
                "C": {"conflicts": {"present": False, "complete": False}},
                "X": {"conflicts": {"present": True, "complete": True}},
            },
        }
        summary = build_group_summary(group)
        self.assertEqual(summary["conflicts"]["complete"], 1)
        self.assertEqual(summary["conflicts"]["present"], 2)

    def test_pair_case_logs_by_question_id(self):
        drafts = [{"id": "C2"}, {"id": "C1"}]
        logs = [[{"question_id": "C1", "event": "search"}], [{"question_id": "C2", "event": "search"}]]
        paired = pair_case_logs(drafts, logs)
        self.assertEqual(paired["C1"][0]["question_id"], "C1")
        self.assertEqual(paired["C2"][0]["question_id"], "C2")
        with self.assertRaises(ValueError):
            pair_case_logs(drafts, [logs[0], [{"question_id": "C3"}]])
        with self.assertRaises(ValueError):
            pair_case_logs(drafts, [logs[0], logs[0]])

    def test_duplicate_or_missing_draft_id_exits_1(self):
        base = load_baseline_drafts()
        for mutate in (lambda d: d.append(deepcopy(d[0])), lambda d: d[0].pop("id")):
            with TemporaryDirectory() as tmp:
                drafts = deepcopy(base)
                mutate(drafts)
                path = Path(tmp) / "drafts.json"
                path.write_text(json.dumps(drafts) + "\n", encoding="utf-8")
                proc = run_measure(Path(tmp) / "out.json", "--baseline-drafts", str(path))
                self.assertEqual(proc.returncode, 1, msg=proc.stderr)
                self.assertIn("execution error", proc.stderr)

    def test_default_output_is_under_repo_root_argument(self):
        import os
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            lab = root / "lab-04-research-assistant"
            (lab / "outputs").mkdir(parents=True)
            for name in ("src", "tests", "corpus"):
                os.symlink(LAB_DIR / name, lab / name)
            for f in (LAB_DIR / "outputs").iterdir():
                (lab / "outputs" / f.name).write_bytes(f.read_bytes())
            other = Path(tmp) / "elsewhere"
            other.mkdir()
            proc = subprocess.run(
                [sys.executable, "-B", str(SRC_DIR / "measure_wp5.py"), str(root)],
                capture_output=True, text=True, cwd=other,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            written = lab / "outputs/wp5-measurement.json"
            self.assertTrue(written.is_file())
            self.assertFalse((other / "lab-04-research-assistant").exists())
            reference = Path(tmp) / "ref.json"
            self.assertEqual(run_measure(reference).returncode, 0)
            self.assertEqual(written.read_bytes(), reference.read_bytes())

    def test_unhashable_case_log_question_id_exits_1(self):
        with TemporaryDirectory() as tmp:
            rerun = rerun_wp4(LAB_DIR, Path(tmp) / "rerun")
            logs = deepcopy(rerun["case_logs"])
            logs[0][0]["question_id"] = ["bad"]
            drafts_path = Path(tmp) / "case-drafts.json"
            logs_path = Path(tmp) / "case-logs.json"
            drafts_path.write_text(json.dumps(rerun["case_drafts"]) + "\n", encoding="utf-8")
            logs_path.write_text(json.dumps(logs) + "\n", encoding="utf-8")
            proc = run_measure(Path(tmp) / "out.json", "--case-drafts", str(drafts_path),
                               "--case-logs", str(logs_path))
            self.assertEqual(proc.returncode, 1, msg=proc.stderr)
            self.assertIn("execution error", proc.stderr)


if __name__ == "__main__":
    unittest.main()
