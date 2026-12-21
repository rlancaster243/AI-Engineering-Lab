#!/usr/bin/env python3
"""Unit tests for Lab 03 WP-5 measurement gate (tests/measure_wp5.py)."""

import copy
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
LAB_ROOT = TESTS_DIR.parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import measure_wp5 as wp5  # noqa: E402

REQUIRED_TOP_KEYS = {
    "schema_version",
    "packet",
    "adapter",
    "source_result",
    "ground_truth",
    "bar",
    "routing_threshold",
    "rows",
    "per_field_accuracy",
    "all_fields_match",
    "routing_split",
    "confusion_table",
    "wrong_route_invoices",
    "failure_list_mismatch_invoices",
    "human_queue_precision",
    "human_queue_recall",
    "failure_type_counts",
    "comparison",
    "threshold_signals",
    "limits",
}
REQUIRED_ROW_KEYS = {
    "invoice_id",
    "field_matches",
    "all_fields_match",
    "route",
    "expected_validation",
    "expected_failures",
    "failures",
    "route_correct",
    "failure_list_match",
}


def _make_record(inv_id: str, total: str = "10.00") -> dict:
    return {
        "invoice_id": inv_id,
        "vendor_id": "V-001",
        "vendor_name": "Test Vendor",
        "invoice_date": "2026-01-05",
        "currency": "USD",
        "line_items": [
            {
                "line_no": 1,
                "description": "Item",
                "quantity": 1,
                "unit_price": "10.00",
                "amount": "10.00",
            }
        ],
        "subtotal": "10.00",
        "tax": "0.00",
        "total": total,
        "missing": [],
    }


def _make_synthetic_pair() -> tuple[dict, dict]:
    r1 = _make_record("INV-1", "10.00")
    r2 = _make_record("INV-2", "11.00")
    r3 = _make_record("INV-3", "10.00")
    result = {
        "schema_version": "1",
        "packet": "L0205-W4-L03-WP4",
        "scope": "A",
        "adapter": "fake_ocr",
        "ocr_errors": 0,
        "records": [r3, r1, r2],
        "routed": [
            {"invoice_id": "INV-1", "route": "pass", "failures": []},
            {"invoice_id": "INV-2", "route": "fail", "failures": ["wrong_total"]},
            {"invoice_id": "INV-3", "route": "pass", "failures": []},
        ],
    }
    gt = {
        "schema_version": "1",
        "invoices": [
            {**_make_record("INV-1", "10.00"), "expected_validation": "pass", "expected_failures": []},
            {**_make_record("INV-2", "11.00"), "expected_validation": "fail", "expected_failures": ["wrong_total"]},
            {**_make_record("INV-3", "12.00"), "expected_validation": "fail", "expected_failures": ["wrong_total"]},
        ],
    }
    return result, gt


def _write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _run_quiet(args: list[str]) -> int:
    with redirect_stdout(io.StringIO()):
        return wp5.main(args)


class TestWP5Measurement(unittest.TestCase):
    def test_wilson_known_values_and_validation(self) -> None:
        cases = [
            (8, 10, [0.490162, 0.943318]),
            (0, 32, [0.000000, 0.107179]),
            (32, 32, [0.892821, 1.000000]),
        ]
        for k, n, expected in cases:
            got = wp5.wilson_95(k, n)
            self.assertIsNotNone(got)
            self.assertAlmostEqual(got[0], expected[0], delta=1e-6)
            self.assertAlmostEqual(got[1], expected[1], delta=1e-6)
        self.assertIsNone(wp5.wilson_95(0, 0))
        for bad_k, bad_n in [(11, 10), (-1, 10), (0, -1), (True, 1), (0, False)]:
            with self.assertRaises(ValueError):
                wp5.wilson_95(bad_k, bad_n)

    def test_synthetic_counts_and_format(self) -> None:
        result, gt = _make_synthetic_pair()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_p = root / "res.json"
            gt_p = root / "gt.json"
            out_p = root / "out.json"
            _write_json(res_p, result)
            _write_json(gt_p, gt)

            rc = _run_quiet(["--lab-root", str(root), "--result", str(res_p), "--ground-truth", str(gt_p), "--out", str(out_p)])
            self.assertEqual(rc, 0)
            rec = json.loads(out_p.read_text(encoding="utf-8"))

            self.assertTrue(REQUIRED_TOP_KEYS.issubset(rec.keys()))
            self.assertIsNone(rec["bar"])
            self.assertIsNone(rec["routing_threshold"])
            self.assertEqual(rec["comparison"], "no comparison")
            self.assertEqual(len(rec["rows"]), 3)
            self.assertEqual([r["invoice_id"] for r in rec["rows"]], ["INV-1", "INV-2", "INV-3"])
            for row in rec["rows"]:
                self.assertTrue(REQUIRED_ROW_KEYS.issubset(row.keys()))

            self.assertEqual(rec["per_field_accuracy"]["total"]["matches"], 2)
            self.assertEqual(rec["all_fields_match"]["matches"], 2)
            self.assertEqual(rec["routing_split"]["pass"]["count"], 2)
            self.assertEqual(rec["routing_split"]["fail"]["count"], 1)
            self.assertEqual(rec["routing_split"]["human-review"]["count"], 0)
            self.assertEqual(rec["confusion_table"]["pass"]["fail"], 1)
            self.assertEqual([x["invoice_id"] for x in rec["wrong_route_invoices"]], ["INV-3"])
            self.assertEqual([x["invoice_id"] for x in rec["failure_list_mismatch_invoices"]], ["INV-3"])
            self.assertEqual(rec["failure_type_counts"]["wrong_total"]["found"], 1)
            self.assertEqual(rec["failure_type_counts"]["wrong_total"]["expected"], 2)
            self.assertEqual(rec["failure_type_counts"]["wrong_total"]["found_and_expected"], 1)
            self.assertEqual(rec["failure_type_counts"]["wrong_total"]["expected_not_found"], 1)
            self.assertEqual(rec["human_queue_precision"]["value"], "undefined")
            self.assertEqual(rec["human_queue_precision"]["n"], 0)
            self.assertIsNone(rec["human_queue_precision"]["wilson_95"])
            self.assertEqual(rec["human_queue_recall"]["value"], "undefined")
            self.assertIsNone(rec["human_queue_recall"]["wilson_95"])
            self.assertEqual(
                rec["threshold_signals"],
                {"status": "no per-invoice routing signal on this path"},
            )

    def test_human_queue_defined_when_routed_and_marked(self) -> None:
        result, gt = _make_synthetic_pair()
        result["routed"][2]["route"] = "human-review"
        gt["invoices"][2]["expected_route"] = "human-review"
        rec = wp5.measure(result, gt, "r.json", "a", "g.json", "b")
        self.assertEqual(rec["human_queue_precision"]["numerator"], 1)
        self.assertEqual(rec["human_queue_precision"]["denominator"], 1)
        self.assertEqual(rec["human_queue_precision"]["value"], 1.0)
        self.assertIsInstance(rec["human_queue_precision"]["wilson_95"], list)
        self.assertEqual(rec["human_queue_recall"]["numerator"], 1)
        self.assertEqual(rec["human_queue_recall"]["denominator"], 1)
        self.assertEqual(rec["human_queue_recall"]["value"], 1.0)

    def test_synthetic_found_not_expected_and_fractional_human_queue(self) -> None:
        result, gt = _make_synthetic_pair()
        # INV-1 is expected pass with no failures; add unexpected tax_mismatch and route to human-review
        result["routed"][0]["route"] = "human-review"
        result["routed"][0]["failures"] = ["tax_mismatch"]
        # INV-2 is expected fail; route to human-review
        result["routed"][1]["route"] = "human-review"
        # Mark two ground-truth invoices for review using both expected_route and review=True
        gt["invoices"][1]["expected_route"] = "human-review"
        gt["invoices"][2]["review"] = True
        rec = wp5.measure(result, gt, "r.json", "a", "g.json", "b")

        self.assertGreater(rec["failure_type_counts"]["tax_mismatch"]["found_not_expected"], 0)
        self.assertEqual(rec["failure_type_counts"]["tax_mismatch"]["found_not_expected"], 1)

        hqp = rec["human_queue_precision"]
        self.assertEqual(hqp["numerator"], 1)
        self.assertEqual(hqp["denominator"], 2)
        self.assertEqual(hqp["n"], 2)
        self.assertEqual(hqp["value"], 0.5)
        self.assertNotIsInstance(hqp["value"], bool)

        hqr = rec["human_queue_recall"]
        self.assertEqual(hqr["numerator"], 1)
        self.assertEqual(hqr["denominator"], 2)
        self.assertEqual(hqr["n"], 2)
        self.assertEqual(hqr["value"], 0.5)
        self.assertNotIsInstance(hqr["value"], bool)

    def test_detect_threshold_signals_finite_and_skips_compare_fields(self) -> None:
        records = [
            {"invoice_id": "INV-1", "total": 12.5, "tax": 1.0, "line_no": 1, "confidence": 0.85, "bad": float("nan")},
        ]
        routed = [
            {"invoice_id": "INV-1", "route": "pass", "failures": [], "score": 0.42, "inf_val": float("inf")},
        ]
        got = wp5._detect_threshold_signals(records, routed)
        self.assertEqual(
            got,
            {"signals": ["records.confidence", "routed.score"], "routing_threshold": None},
        )

        # Only skipped numeric record fields and non-finite values -> no signal status
        got_none = wp5._detect_threshold_signals(
            [{"invoice_id": "INV-1", "total": 10.0, "quantity": 2, "nan_sig": float("nan")}],
            [{"invoice_id": "INV-1", "route": "pass", "neg_inf": float("-inf"), "flag": True}],
        )
        self.assertEqual(got_none, {"status": "no per-invoice routing signal on this path"})

    def test_can_fail_mutations_on_temp_copies(self) -> None:
        base_res = json.loads((LAB_ROOT / "outputs" / "wp4-result.json").read_text(encoding="utf-8"))
        base_gt_path = LAB_ROOT / "tests" / "ground-truth.json"
        base_rec = wp5.measure(
            base_res,
            json.loads(base_gt_path.read_text(encoding="utf-8")),
            "outputs/wp4-result.json",
            "x",
            "tests/ground-truth.json",
            "y",
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # (a) change one extracted field
            mut_a = copy.deepcopy(base_res)
            mut_a["records"][0]["vendor_name"] = "Changed Vendor"
            p_a, o_a = root / "a.json", root / "oa.json"
            _write_json(p_a, mut_a)
            self.assertEqual(_run_quiet(["--lab-root", str(LAB_ROOT), "--result", str(p_a), "--ground-truth", str(base_gt_path), "--out", str(o_a)]), 0)
            rec_a = json.loads(o_a.read_text(encoding="utf-8"))
            self.assertEqual(
                rec_a["per_field_accuracy"]["vendor_name"]["matches"],
                base_rec["per_field_accuracy"]["vendor_name"]["matches"] - 1,
            )

            # (b) change one fail route to pass
            mut_b = copy.deepcopy(base_res)
            target = next(r for r in mut_b["routed"] if r["route"] == "fail")
            target_id = target["invoice_id"]
            target["route"] = "pass"
            p_b, o_b = root / "b.json", root / "ob.json"
            _write_json(p_b, mut_b)
            self.assertEqual(_run_quiet(["--lab-root", str(LAB_ROOT), "--result", str(p_b), "--ground-truth", str(base_gt_path), "--out", str(o_b)]), 0)
            rec_b = json.loads(o_b.read_text(encoding="utf-8"))
            self.assertIn(target_id, [x["invoice_id"] for x in rec_b["wrong_route_invoices"]])

            # (c) change one route to human-review
            mut_c = copy.deepcopy(base_res)
            mut_c["routed"][0]["route"] = "human-review"
            p_c, o_c = root / "c.json", root / "oc.json"
            _write_json(p_c, mut_c)
            self.assertEqual(_run_quiet(["--lab-root", str(LAB_ROOT), "--result", str(p_c), "--ground-truth", str(base_gt_path), "--out", str(o_c)]), 0)
            rec_c = json.loads(o_c.read_text(encoding="utf-8"))
            hqp_c = rec_c["human_queue_precision"]
            self.assertEqual(hqp_c["numerator"], 0)
            self.assertEqual(hqp_c["denominator"], 1)
            self.assertEqual(hqp_c["n"], 1)
            self.assertEqual(hqp_c["value"], 0.0)
            self.assertNotIsInstance(hqp_c["value"], bool)

    def test_input_errors_exit_2_and_write_no_file(self) -> None:
        script = TESTS_DIR / "measure_wp5.py"
        result, gt = _make_synthetic_pair()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gt_p = root / "gt.json"
            res_p = root / "res.json"
            _write_json(gt_p, gt)
            _write_json(res_p, result)

            # missing file
            out_p = root / "out_missing.json"
            self.assertEqual(_run_quiet(["--result", str(root / "nope.json"), "--ground-truth", str(gt_p), "--out", str(out_p)]), 2)
            self.assertFalse(out_p.exists())

            # bad json
            bad_p = root / "bad.json"
            bad_p.write_text("{not json", encoding="utf-8")
            self.assertEqual(_run_quiet(["--result", str(bad_p), "--ground-truth", str(gt_p), "--out", str(out_p)]), 2)
            self.assertFalse(out_p.exists())

            # non-standard JSON constants in an extra unchecked field
            for const in ("NaN", "Infinity", "-Infinity"):
                bad_const = copy.deepcopy(result)
                bad_const["records"][0]["confidence"] = "__BAD_CONST__"
                const_p = root / f"const_{const.lower()}.json"
                const_p.write_text(
                    json.dumps(bad_const).replace('"__BAD_CONST__"', const),
                    encoding="utf-8",
                )
                proc = subprocess.run(
                    [sys.executable, str(script), "--lab-root", str(root), "--result", str(const_p), "--ground-truth", str(gt_p), "--out", str(out_p)],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 2)
                self.assertFalse(out_p.exists())
                self.assertIn("invalid JSON constant", proc.stdout)

            # duplicate id
            dup = copy.deepcopy(result)
            dup["records"].append(copy.deepcopy(dup["records"][0]))
            dup_p = root / "dup.json"
            _write_json(dup_p, dup)
            self.assertEqual(_run_quiet(["--result", str(dup_p), "--ground-truth", str(gt_p), "--out", str(out_p)]), 2)
            self.assertFalse(out_p.exists())

            # missing id
            miss = copy.deepcopy(result)
            miss["records"].pop()
            miss_p = root / "miss.json"
            _write_json(miss_p, miss)
            self.assertEqual(_run_quiet(["--result", str(miss_p), "--ground-truth", str(gt_p), "--out", str(out_p)]), 2)
            self.assertFalse(out_p.exists())

            # unknown route
            unk = copy.deepcopy(result)
            unk["routed"][0]["route"] = "maybe"
            unk_p = root / "unk.json"
            _write_json(unk_p, unk)
            self.assertEqual(_run_quiet(["--result", str(unk_p), "--ground-truth", str(gt_p), "--out", str(out_p)]), 2)
            self.assertFalse(out_p.exists())

            # ground-truth missing required field
            gt_missing_field = copy.deepcopy(gt)
            del gt_missing_field["invoices"][0]["vendor_name"]
            gt_mf_p = root / "gt_missing_field.json"
            _write_json(gt_mf_p, gt_missing_field)
            self.assertEqual(_run_quiet(["--result", str(res_p), "--ground-truth", str(gt_mf_p), "--out", str(out_p)]), 2)
            self.assertFalse(out_p.exists())

    def test_out_path_directory_exits_2_without_traceback(self) -> None:
        script = TESTS_DIR / "measure_wp5.py"
        result, gt = _make_synthetic_pair()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res_p = root / "res.json"
            gt_p = root / "gt.json"
            out_dir = root / "existing_dir"
            out_dir.mkdir()
            _write_json(res_p, result)
            _write_json(gt_p, gt)

            proc = subprocess.run(
                [sys.executable, str(script), "--lab-root", str(root), "--result", str(res_p), "--ground-truth", str(gt_p), "--out", str(out_dir)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("Traceback", proc.stdout + proc.stderr)
            self.assertIn(f"error: cannot write {out_dir}:", proc.stdout)

    def test_deterministic_and_real_lab_temp_out(self) -> None:
        script = TESTS_DIR / "measure_wp5.py"
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "m1.json"
            out2 = Path(tmp) / "m2.json"
            r1 = subprocess.run([sys.executable, str(script), "--out", str(out1)], capture_output=True, text=True)
            r2 = subprocess.run([sys.executable, str(script), "--out", str(out2)], capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            b1 = out1.read_bytes()
            b2 = out2.read_bytes()
            self.assertEqual(b1, b2)
            rec = json.loads(b1.decode("utf-8"))
            self.assertIsNone(rec["bar"])
            self.assertIsNone(rec["routing_threshold"])
            self.assertEqual(len(rec["rows"]), 32)

    def test_src_does_not_reference_ground_truth(self) -> None:
        src_files = sorted((LAB_ROOT / "src").glob("*.py"))
        self.assertTrue(src_files)
        for path in src_files:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("ground-truth", text, f"{path.name} mentions ground-truth")


if __name__ == "__main__":
    unittest.main()
