#!/usr/bin/env python3
"""WP-6 hardening tests: L03-1 recursive/AST source scan and L03-2 signal detector."""

import ast
import copy
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

LAB_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = LAB_ROOT / "src"
TESTS_DIR = LAB_ROOT / "tests"
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import wp6_signals

ALWAYS_WORDS = ("ground" + "-truth", "ground" + "_truth")
REF_WORDS = ("vendor" + "-registry", "date" + "-range")
REF_ALLOW = frozenset({"validator.py", "run_validation.py", "run_wp4.py"})
_MAX_REPEAT = 1024
_UNRESOLVED = object()


def _eval_int_binop(op: ast.operator, left: int, right: int):
    if isinstance(op, ast.Add):
        return left + right
    if isinstance(op, ast.Sub):
        return left - right
    if isinstance(op, ast.Mult):
        return left * right
    if isinstance(op, ast.FloorDiv) and right != 0:
        return left // right
    if isinstance(op, ast.Mod) and right != 0:
        return left % right
    if isinstance(op, ast.LShift) and 0 <= right <= 64:
        return left << right
    if isinstance(op, ast.RShift) and 0 <= right <= 64:
        return left >> right
    if isinstance(op, ast.BitOr):
        return left | right
    if isinstance(op, ast.BitAnd):
        return left & right
    if isinstance(op, ast.BitXor):
        return left ^ right
    return _UNRESOLVED


def _fold_const(node: ast.AST):
    """Fold constant Python expressions to primitive values, or _UNRESOLVED."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (str, int, float, bool)) or node.value is None:
            return node.value
        return _UNRESOLVED
    if isinstance(node, ast.UnaryOp):
        val = _fold_const(node.operand)
        if type(val) is int:
            if isinstance(node.op, ast.UAdd):
                return +val
            if isinstance(node.op, ast.USub):
                return -val
            if isinstance(node.op, ast.Invert):
                return ~val
        return _UNRESOLVED
    if isinstance(node, ast.Tuple):
        vals = [_fold_const(e) for e in node.elts]
        return tuple(vals) if all(v is not _UNRESOLVED for v in vals) else _UNRESOLVED
    if isinstance(node, ast.List):
        vals = [_fold_const(e) for e in node.elts]
        return vals if all(v is not _UNRESOLVED for v in vals) else _UNRESOLVED
    if isinstance(node, ast.Dict):
        out = {}
        for k, v in zip(node.keys, node.values):
            if k is None:
                return _UNRESOLVED
            fk, fv = _fold_const(k), _fold_const(v)
            if fk is _UNRESOLVED or fv is _UNRESOLVED or not isinstance(fk, (str, int)):
                return _UNRESOLVED
            out[fk] = fv
        return out
    if isinstance(node, ast.BinOp):
        left = _fold_const(node.left)
        right = _fold_const(node.right)
        if isinstance(node.op, ast.Add) and isinstance(left, str) and isinstance(right, str):
            return left + right
        if isinstance(node.op, ast.Mult):
            if isinstance(left, str) and type(right) is int and abs(right) <= _MAX_REPEAT:
                return left * right
            if isinstance(right, str) and type(left) is int and abs(left) <= _MAX_REPEAT:
                return right * left
        if isinstance(node.op, ast.Mod) and isinstance(left, str) and right is not _UNRESOLVED:
            try:
                return left % right
            except (TypeError, ValueError, KeyError, OverflowError):
                return _UNRESOLVED
        if type(left) is int and type(right) is int:
            return _eval_int_binop(node.op, left, right)
        return _UNRESOLVED
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id == "chr":
            if len(node.args) == 1 and not node.keywords:
                code = _fold_const(node.args[0])
                if type(code) is int and 0 <= code <= 0x10FFFF:
                    return chr(code)
            return _UNRESOLVED
        if isinstance(node.func, ast.Attribute) and node.func.attr == "join":
            sep = _fold_const(node.func.value)
            if isinstance(sep, str) and len(node.args) == 1 and not node.keywords:
                seq = node.args[0]
                if isinstance(seq, (ast.List, ast.Tuple)):
                    parts = [_fold_const(e) for e in seq.elts]
                    if all(isinstance(p, str) for p in parts):
                        return sep.join(parts)
            return _UNRESOLVED
        if isinstance(node.func, ast.Attribute) and node.func.attr == "format":
            tmpl = _fold_const(node.func.value)
            if not isinstance(tmpl, str):
                return _UNRESOLVED
            args = [_fold_const(a) for a in node.args]
            if any(a is _UNRESOLVED for a in args):
                return _UNRESOLVED
            kwargs = {}
            for kw in node.keywords:
                if kw.arg is None:
                    return _UNRESOLVED
                fv = _fold_const(kw.value)
                if fv is _UNRESOLVED:
                    return _UNRESOLVED
                kwargs[kw.arg] = fv
            try:
                return tmpl.format(*args, **kwargs)
            except (IndexError, KeyError, ValueError, TypeError, AttributeError):
                return _UNRESOLVED
        return _UNRESOLVED
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for val_node in node.values:
            if isinstance(val_node, ast.Constant) and isinstance(val_node.value, str):
                parts.append(val_node.value)
            elif isinstance(val_node, ast.FormattedValue):
                fv = _fold_const(val_node.value)
                if fv is _UNRESOLVED:
                    parts.append("\x00")
                else:
                    if val_node.conversion == 114:
                        fv = repr(fv)
                    elif val_node.conversion == 97:
                        fv = ascii(fv)
                    elif val_node.conversion == 115:
                        fv = str(fv)
                    spec = ""
                    if val_node.format_spec is not None:
                        fs = _fold_const(val_node.format_spec)
                        spec = fs if isinstance(fs, str) else ""
                    try:
                        parts.append(format(fv, spec))
                    except (ValueError, TypeError):
                        parts.append("\x00")
            else:
                parts.append("\x00")
        return "".join(parts)
    return _UNRESOLVED


def _flatten_add(node: ast.AST) -> list[ast.AST]:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _flatten_add(node.left) + _flatten_add(node.right)
    return [node]


def _collect_folded_strings(tree: ast.AST) -> list[str]:
    out: list[str] = []
    child_adds: set[ast.AST] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if isinstance(node.left, ast.BinOp) and isinstance(node.left.op, ast.Add):
                child_adds.add(node.left)
            if isinstance(node.right, ast.BinOp) and isinstance(node.right.op, ast.Add):
                child_adds.add(node.right)
    for node in ast.walk(tree):
        val = _fold_const(node)
        if isinstance(val, str):
            out.append(val)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add) and node not in child_adds:
            run: list[str] = []
            for operand in _flatten_add(node):
                fv = _fold_const(operand)
                if isinstance(fv, str):
                    run.append(fv)
                else:
                    if len(run) >= 2:
                        out.append("".join(run))
                    run = []
            if len(run) >= 2:
                out.append("".join(run))
    return out


def scan_src(src_dir: Path, recursive: bool = True, built_names: bool = True) -> list[str]:
    """Scan Python files in src_dir for forbidden reference names."""
    src_root = Path(src_dir).resolve()
    if recursive:
        files = sorted(p for p in src_root.rglob("*.py") if p.is_file())
    else:
        files = sorted(p for p in src_root.iterdir() if p.is_file() and p.suffix == ".py")
    if not files:
        return ["no .py files found"]
    findings: list[str] = []
    for path in files:
        rel = path.relative_to(src_root).as_posix()
        is_allowlisted = path.parent == src_root and path.name in REF_ALLOW
        words = ALWAYS_WORDS if is_allowlisted else ALWAYS_WORDS + REF_WORDS
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            findings.append(f"{rel}: read error: {exc}")
            continue
        try:
            tree = ast.parse(source, filename=rel)
        except (SyntaxError, ValueError) as exc:
            findings.append(f"{rel}: parse error (ast.parse): {exc}")
            continue
        for word in words:
            if word in source:
                findings.append(f"{rel}: literal {word}")
        if built_names:
            folded = _collect_folded_strings(tree)
            for word in words:
                if any(word in s for s in folded):
                    msg = f"{rel}: built {word}"
                    if msg not in findings:
                        findings.append(msg)
    return findings


PLANTS = {
    "P1": ("helper_p1.py", 'REG = "corpus/vendor-" + "registry.json"\n'),
    "P2": ("helper_p2.py", 'REG = "corpus/vendor" + chr(45) + "registry.json"\n'),
    "P3": ("helper_p3.py", 'GT = "tests/ground-" + "truth.json"\n'),
    "P4": ("sub/helper_p4.py", 'GT = "tests/ground-truth.json"\n'),
    "P5": ("sub/helper_p5.py", 'GT = "tests/ground_" + "truth.json"\n'),
    "P6": ("helper_p6.py", 'GT = "-".join(["ground", "truth"])\n'),
    "P7": ("helper_p7.py", 'GT = "tests/ground-" "truth.json"\n'),
    "P8": ("sub/helper_p8.py", 'DR = "corpus/date-range.json"\n'),
}


class TestWP6Scan(unittest.TestCase):
    def _copy_src(self, tmp: str) -> Path:
        dst = Path(tmp) / "src"
        shutil.copytree(SRC_DIR, dst)
        return dst

    def test_committed_src_is_clean(self) -> None:
        self.assertTrue(any(p.is_file() for p in SRC_DIR.rglob("*.py")))
        self.assertEqual(scan_src(SRC_DIR), [])

    def test_all_plan_plants_detected(self) -> None:
        for pid, (rel, code) in PLANTS.items():
            with self.subTest(plant=pid), tempfile.TemporaryDirectory() as tmp:
                dst = self._copy_src(tmp)
                target = dst / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(code, encoding="utf-8")
                findings = scan_src(dst)
                self.assertTrue(findings, f"plant {pid} was not detected")

    def test_extra_folded_forms_detected(self) -> None:
        extras = {
            "pct": 'X = "corpus/%s-%s.json" % ("vendor", "registry")\n',
            "fmt": 'X = "tests/{}_{}.json".format("ground", "truth")\n',
            "fstr": 'X = f"corpus/{\'date\'}-{\'range\'}.json"\n',
            "fstr_prefix": 'X = f"{prefix}/ground-{\'truth\'}.json"\n',
            "mult": 'X = "vendor" + "-" * 1 + "registry"\n',
            "chr_expr": 'X = "ground" + chr(40 + 5) + "truth"\n',
            "nested": 'X = "-".join(["ve" + "ndor", "reg" + "istry"])\n',
            "add_chain_vendor": 'X = base_dir + "/vendor-" + "registry.json"\n',
            "add_chain_chr": 'X = root + "/ground" + chr(45) + "truth.json"\n',
        }
        for name, code in extras.items():
            with self.subTest(form=name), tempfile.TemporaryDirectory() as tmp:
                dst = self._copy_src(tmp)
                (dst / f"extra_{name}.py").write_text(code, encoding="utf-8")
                self.assertTrue(scan_src(dst), f"form {name} was not detected")

    def test_fstring_unresolved_variable_does_not_join_across(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = self._copy_src(tmp)
            (dst / "safe_fstr.py").write_text(
                'A = f"ground{x}-truth"\nB = f"vendor{kind}-registry"\n',
                encoding="utf-8",
            )
            self.assertEqual(scan_src(dst), [])
        with tempfile.TemporaryDirectory() as tmp:
            dst = self._copy_src(tmp)
            (dst / "bad_fstr.py").write_text(
                'C = f"{prefix}/ground-{\'truth\'}.json"\n',
                encoding="utf-8",
            )
            self.assertTrue(scan_src(dst))

    def test_empty_src_dir_reports_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty_src"
            empty.mkdir()
            self.assertEqual(scan_src(empty), ["no .py files found"])

    def test_clean_helper_passes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = self._copy_src(tmp)
            (dst / "clean_helper.py").write_text('MSG = "hello " + "world"\n', encoding="utf-8")
            self.assertEqual(scan_src(dst), [])

    def test_allow_list_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = self._copy_src(tmp)
            (dst / "validator.py").write_text(
                f'R = "{REF_WORDS[0]}.json"\n', encoding="utf-8"
            )
            self.assertEqual(scan_src(dst), [])

            sub_val = dst / "sub" / "validator.py"
            sub_val.parent.mkdir(parents=True, exist_ok=True)
            sub_val.write_text(f'R = "{REF_WORDS[0]}.json"\n', encoding="utf-8")
            findings = scan_src(dst)
            self.assertTrue(any("sub/validator.py" in f for f in findings))

        for name in sorted(REF_ALLOW):
            with self.subTest(file=name), tempfile.TemporaryDirectory() as tmp:
                dst = self._copy_src(tmp)
                (dst / name).write_text(f'G = "{ALWAYS_WORDS[0]}.json"\n', encoding="utf-8")
                findings = scan_src(dst)
                self.assertTrue(any(name in f for f in findings))

    def test_parse_error_is_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dst = self._copy_src(tmp)
            (dst / "broken.py").write_text("def oops(:\n", encoding="utf-8")
            findings = scan_src(dst)
            self.assertTrue(any("broken.py" in f for f in findings))

    def test_can_fail_non_recursive(self) -> None:
        for pid in ("P4", "P5"):
            rel, code = PLANTS[pid]
            with self.subTest(plant=pid), tempfile.TemporaryDirectory() as tmp:
                dst = self._copy_src(tmp)
                target = dst / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(code, encoding="utf-8")
                self.assertEqual(scan_src(dst, recursive=False), [])
                self.assertTrue(scan_src(dst, recursive=True))

    def test_can_fail_without_built_names(self) -> None:
        for pid in ("P1", "P2", "P3", "P5"):
            rel, code = PLANTS[pid]
            with self.subTest(plant=pid), tempfile.TemporaryDirectory() as tmp:
                dst = self._copy_src(tmp)
                target = dst / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(code, encoding="utf-8")
                self.assertEqual(scan_src(dst, built_names=False), [])
                self.assertTrue(scan_src(dst, built_names=True))


class TestWP6Detector(unittest.TestCase):
    def _load_wp4(self) -> tuple[list[dict], list[dict]]:
        data = json.loads((LAB_ROOT / "outputs" / "wp4-result.json").read_text(encoding="utf-8"))
        return copy.deepcopy(data["records"]), copy.deepcopy(data["routed"])

    def test_committed_wp4_has_no_signals(self) -> None:
        records, routed = self._load_wp4()
        self.assertEqual(
            wp6_signals.detect_threshold_signals_wp6(records, routed),
            {"status": "no per-invoice routing signal on this path"},
        )

    def test_nested_plants_listed_by_path(self) -> None:
        records, routed = self._load_wp4()
        records[0]["scores"] = [0.5]
        records[1]["meta"] = {"score": 0.7}
        records[2]["missing"].append({"score": 0.4})
        records[3]["line_items"][0]["amount"] = 12.5
        records[3]["line_items"][0]["quantity"] = 1.5
        records[3]["line_items"][0]["confidence"] = 0.8
        routed[2]["details"] = {"signals": [0.3]}
        res = wp6_signals.detect_threshold_signals_wp6(records, routed)
        self.assertEqual(
            res,
            {
                "signals": [
                    "records[0].scores[0]",
                    "records[1].meta.score",
                    f"records[2].missing[{len(records[2]['missing']) - 1}].score",
                    "records[3].line_items[0].amount",
                    "records[3].line_items[0].confidence",
                    "records[3].line_items[0].quantity",
                    "routed[2].details.signals[0]",
                ],
                "routing_threshold": None,
            },
        )

    def test_nested_false_does_not_list_nested_plants(self) -> None:
        records, routed = self._load_wp4()
        records[0]["confidence"] = 0.9
        records[0]["scores"] = [0.5]
        records[1]["meta"] = {"score": 0.7}
        routed[2]["details"] = {"signals": [0.3]}
        res = wp6_signals.detect_threshold_signals_wp6(records, routed, nested=False)
        self.assertEqual(
            res,
            {"signals": ["records[0].confidence"], "routing_threshold": None},
        )

    def test_compared_field_type_rule(self) -> None:
        records, routed = self._load_wp4()
        records[3]["total"] = 97.2
        records[4]["quantity"] = 5
        res = wp6_signals.detect_threshold_signals_wp6(records, routed)
        self.assertEqual(
            res,
            {
                "signals": ["records[3].total", "records[4].quantity"],
                "routing_threshold": None,
            },
        )

    def test_nan_inf_bool_ignored_and_non_dict_line_items_detected(self) -> None:
        records, routed = self._load_wp4()
        records[0]["flag"] = True
        records[0]["bad_nan"] = math.nan
        records[0]["bad_inf"] = math.inf
        num_idx = len(records[0]["line_items"])
        records[0]["line_items"].append(42)
        list_idx = len(records[0]["line_items"])
        records[0]["line_items"].append([0.5])
        self.assertEqual(
            wp6_signals.detect_threshold_signals_wp6(records, routed),
            {
                "signals": [
                    f"records[0].line_items[{num_idx}]",
                    f"records[0].line_items[{list_idx}][0]",
                ],
                "routing_threshold": None,
            },
        )

    def test_cli_prints_no_signal_status_on_committed_result(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(TESTS_DIR / "wp6_signals.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            json.loads(proc.stdout),
            {"status": "no per-invoice routing signal on this path"},
        )

    def test_cli_missing_file_returns_2_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "does-not-exist.json"
            proc = subprocess.run(
                [sys.executable, str(TESTS_DIR / "wp6_signals.py"), "--result", str(missing)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertTrue(proc.stdout.startswith("error: "), proc.stdout)
            self.assertNotIn("Traceback", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
