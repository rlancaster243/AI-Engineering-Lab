"""Tests for Lab 03 follow-up L03-2 measurement path (measure_fu_signals.py)."""

import ast
import copy
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

TESTS_DIR = Path(__file__).resolve().parent
LAB_ROOT = TESTS_DIR.parent
RESULT_PATH = LAB_ROOT / "outputs" / "wp4-result.json"
FU_OUT_PATH = LAB_ROOT / "outputs" / "fu-signals.json"
WP5_OUT_PATH = LAB_ROOT / "outputs" / "wp5-measurement.json"
MEASURE_FU_PATH = TESTS_DIR / "measure_fu_signals.py"
MEASURE_WP5_PATH = TESTS_DIR / "measure_wp5.py"

if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import measure_fu_signals  # noqa: E402
from wp6_signals import detect_threshold_signals_wp6  # noqa: E402


def _load_committed_result() -> dict:
    return json.loads(RESULT_PATH.read_text(encoding="utf-8"))


class TestFuSignals(unittest.TestCase):
    def test_committed_inputs_match_wp6_and_honor_out(self) -> None:
        data = _load_committed_result()
        expected_signals = {"status": "no per-invoice routing signal on this path"}
        wp6_result = detect_threshold_signals_wp6(data["records"], data["routed"])
        self.assertEqual(wp6_result, expected_signals)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "custom-dir" / "fu-signals.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = measure_fu_signals.main(["--out", str(out_path)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())
            self.assertEqual(json.loads(buf.getvalue()), expected_signals)

            written_text = out_path.read_text(encoding="utf-8")
            self.assertTrue(written_text.endswith("\n"))
            written = json.loads(written_text)
            self.assertEqual(written["schema_version"], "1")
            self.assertEqual(written["packet"], "L0205-W7-L03-FU")
            self.assertEqual(
                written["detector"],
                "tests/wp6_signals.py:detect_threshold_signals_wp6",
            )
            self.assertEqual(
                written["source_result"]["sha256"],
                hashlib.sha256(RESULT_PATH.read_bytes()).hexdigest(),
            )
            self.assertEqual(written["threshold_signals"], wp6_result)
            self.assertEqual(written["threshold_signals"], expected_signals)
            self.assertIsNone(written["routing_threshold"])

            self.assertTrue(FU_OUT_PATH.is_file(), "committed outputs/fu-signals.json is missing")
            self.assertEqual(out_path.read_bytes(), FU_OUT_PATH.read_bytes())

    def test_nested_plants_listed_3_of_3_and_wp5_misses_them(self) -> None:
        planted = copy.deepcopy(_load_committed_result())
        planted["records"][0]["scores"] = [0.5]
        planted["records"][1]["meta"] = {"score": 0.7}
        planted["routed"][2]["details"] = {"signals": [0.3]}

        expected_paths = [
            "records[0].scores[0]",
            "records[1].meta.score",
            "routed[2].details.signals[0]",
        ]
        wp6_result = detect_threshold_signals_wp6(planted["records"], planted["routed"])
        self.assertEqual(wp6_result["signals"], expected_paths)
        self.assertIsNone(wp6_result["routing_threshold"])

        with tempfile.TemporaryDirectory() as tmp:
            planted_path = Path(tmp) / "planted-nested.json"
            fu_out = Path(tmp) / "fu-nested.json"
            wp5_out = Path(tmp) / "wp5-nested.json"
            planted_path.write_text(json.dumps(planted, indent=2) + "\n", encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = measure_fu_signals.main(
                    ["--result", str(planted_path), "--out", str(fu_out)]
                )
            self.assertEqual(rc, 0)
            fu_doc = json.loads(fu_out.read_text(encoding="utf-8"))
            self.assertEqual(fu_doc["threshold_signals"], wp6_result)
            self.assertEqual(fu_doc["threshold_signals"]["signals"], expected_paths)

            proc = subprocess.run(
                [
                    sys.executable,
                    str(MEASURE_WP5_PATH),
                    "--result",
                    str(planted_path),
                    "--out",
                    str(wp5_out),
                ],
                cwd=LAB_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            wp5_doc = json.loads(wp5_out.read_text(encoding="utf-8"))
            self.assertEqual(
                wp5_doc["threshold_signals"],
                {"status": "no per-invoice routing signal on this path"},
            )

    def test_can_fail_nested_plants_old_flat_detector_misses_them(self) -> None:
        import measure_wp5

        planted = copy.deepcopy(_load_committed_result())
        planted["records"][0]["scores"] = [0.5]
        planted["records"][1]["meta"] = {"score": 0.7}
        planted["routed"][2]["details"] = {"signals": [0.3]}

        expected_paths = [
            "records[0].scores[0]",
            "records[1].meta.score",
            "routed[2].details.signals[0]",
        ]

        with tempfile.TemporaryDirectory() as tmp:
            planted_path = Path(tmp) / "planted-nested.json"
            patched_out = Path(tmp) / "fu-patched.json"
            unpatched_out = Path(tmp) / "fu-unpatched.json"
            planted_path.write_text(json.dumps(planted, indent=2) + "\n", encoding="utf-8")

            buf = io.StringIO()
            with patch.object(
                measure_fu_signals,
                "detect_threshold_signals_wp6",
                measure_wp5._detect_threshold_signals,
            ):
                with redirect_stdout(buf):
                    rc = measure_fu_signals.main(
                        ["--result", str(planted_path), "--out", str(patched_out)]
                    )
            self.assertEqual(rc, 0)
            patched_doc = json.loads(patched_out.read_text(encoding="utf-8"))
            self.assertEqual(
                patched_doc["threshold_signals"],
                {"status": "no per-invoice routing signal on this path"},
            )

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = measure_fu_signals.main(
                    ["--result", str(planted_path), "--out", str(unpatched_out)]
                )
            self.assertEqual(rc, 0)
            unpatched_doc = json.loads(unpatched_out.read_text(encoding="utf-8"))
            self.assertEqual(unpatched_doc["threshold_signals"]["signals"], expected_paths)

    def test_numeric_plants_listed_2_of_2(self) -> None:
        planted = copy.deepcopy(_load_committed_result())
        planted["records"][3]["total"] = 97.2
        planted["records"][4]["quantity"] = 5

        expected_paths = ["records[3].total", "records[4].quantity"]
        wp6_result = detect_threshold_signals_wp6(planted["records"], planted["routed"])
        self.assertEqual(wp6_result["signals"], expected_paths)

        with tempfile.TemporaryDirectory() as tmp:
            planted_path = Path(tmp) / "planted-numeric.json"
            fu_out = Path(tmp) / "fu-numeric.json"
            planted_path.write_text(json.dumps(planted, indent=2) + "\n", encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = measure_fu_signals.main(
                    ["--result", str(planted_path), "--out", str(fu_out)]
                )
            self.assertEqual(rc, 0)
            fu_doc = json.loads(fu_out.read_text(encoding="utf-8"))
            self.assertEqual(fu_doc["threshold_signals"], wp6_result)
            self.assertEqual(fu_doc["threshold_signals"]["signals"], expected_paths)

    def test_leaves_wp5_measurement_unchanged_and_refuses_overwrite(self) -> None:
        before_bytes = WP5_OUT_PATH.read_bytes()

        with tempfile.TemporaryDirectory() as tmp:
            fu_out = Path(tmp) / "fu-signals.json"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = measure_fu_signals.main(["--out", str(fu_out)])
            self.assertEqual(rc, 0)
        self.assertEqual(WP5_OUT_PATH.read_bytes(), before_bytes)

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_refuse = measure_fu_signals.main(["--out", str(WP5_OUT_PATH)])
        self.assertEqual(rc_refuse, 2)
        self.assertIn("error:", buf.getvalue())
        self.assertEqual(WP5_OUT_PATH.read_bytes(), before_bytes)

    def test_source_has_no_ground_reference_or_forbidden_imports(self) -> None:
        source = MEASURE_FU_PATH.read_text(encoding="utf-8")
        self.assertNotIn("ground", source.lower())

        forbidden = {"socket", "urllib", "http", "requests", "subprocess", "measure_wp5"}
        tree = ast.parse(source)
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module is not None:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported & forbidden, set())

    def test_bad_input_exits_2_and_writes_no_output(self) -> None:
        cases = (
            ("missing_file", None),
            ("invalid_json", "{not valid json\n"),
            ("non_object_json", "[1, 2, 3]\n"),
            ("non_list_records", '{"records": "not-a-list", "routed": []}\n'),
            ("non_list_routed", '{"records": [], "routed": {}}\n'),
        )
        with tempfile.TemporaryDirectory() as tmp:
            for name, content in cases:
                with self.subTest(case=name):
                    bad_path = Path(tmp) / f"{name}.json"
                    out_path = Path(tmp) / f"should-not-exist-{name}.json"
                    if content is not None:
                        bad_path.write_text(content, encoding="utf-8")

                    buf = io.StringIO()
                    with redirect_stdout(buf):
                        rc = measure_fu_signals.main(
                            ["--result", str(bad_path), "--out", str(out_path)]
                        )
                    self.assertEqual(rc, 2)
                    self.assertIn("error:", buf.getvalue())
                    self.assertFalse(out_path.exists())

    def test_can_fail_flipped_byte_fails_comparison(self) -> None:
        original = FU_OUT_PATH.read_bytes()
        letter_idx = next(i for i, b in enumerate(original) if ord("a") <= b <= ord("z"))
        letter_flipped = bytearray(original)
        letter_flipped[letter_idx] = ord("Z")

        newline_idx = original.index(b"\n")
        newline_flipped = bytearray(original)
        newline_flipped[newline_idx] = ord("\r")

        this_module = sys.modules[__name__]
        cases = (
            ("flipped_letter", bytes(letter_flipped)),
            ("newline_to_cr", bytes(newline_flipped)),
        )
        for name, mutated in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as tmp:
                tampered_path = Path(tmp) / "fu-signals.json"
                tampered_path.write_bytes(mutated)
                with patch.object(this_module, "FU_OUT_PATH", tampered_path):
                    with self.assertRaises(AssertionError):
                        self.test_committed_inputs_match_wp6_and_honor_out()


if __name__ == "__main__":
    unittest.main()
