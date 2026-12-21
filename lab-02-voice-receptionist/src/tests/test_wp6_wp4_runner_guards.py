"""WP-6 (L02-1) AST guard tests for run_lab02_wp4.py."""
import ast
import os
import unittest

import helpers

GUARDS = ("enforce_identity", "enforce_readback")
BLOCKED_GETATTR_NAMES = ("ToolLayer", "__dict__", "__setattr__", "__delattr__")
RUNNER_PATH = os.path.join(helpers.SRC, "run_lab02_wp4.py")


def _is_const_true(node):
    return isinstance(node, ast.Constant) and node.value is True


def _is_tool_layer_ref(node):
    return (
        (isinstance(node, ast.Name) and node.id == "ToolLayer")
        or (isinstance(node, ast.Attribute) and node.attr == "ToolLayer")
    )


def _is_tools_module(module):
    return bool(module) and (module == "tools" or module.endswith(".tools"))


def _check_call(call, problems):
    if any(isinstance(a, ast.Starred) for a in call.args):
        problems.append("ToolLayer called with *args")
    if len(call.args) > 5:
        problems.append("ToolLayer called with unexpected positional args")
    if any(kw.arg is None for kw in call.keywords):
        problems.append("ToolLayer called with **kwargs")

    seen = {}
    if len(call.args) >= 4:
        seen["enforce_identity"] = call.args[3]
    if len(call.args) >= 5:
        seen["enforce_readback"] = call.args[4]
    for kw in call.keywords:
        if kw.arg in GUARDS:
            if kw.arg in seen:
                problems.append("ToolLayer sets %s more than once" % kw.arg)
            seen[kw.arg] = kw.value

    for guard in GUARDS:
        if guard not in seen:
            problems.append("ToolLayer missing %s" % guard)
        elif not _is_const_true(seen[guard]):
            problems.append("ToolLayer %s is not constant True" % guard)


def _check_mutation_after_construction(tree, problems):
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            if node.attr == "__dict__":
                problems.append("attribute __dict__ accessed")
            elif node.attr in GUARDS and isinstance(node.ctx, (ast.Store, ast.Del)):
                problems.append("attribute %s modified after construction" % node.attr)
        elif isinstance(node, ast.Call):
            fn = node.func
            fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else None)
            if fn_name == "vars":
                problems.append("call to vars is not allowed")
            elif fn_name in ("setattr", "delattr"):
                if any(isinstance(a, ast.Starred) for a in node.args) or len(node.args) < 2:
                    problems.append("%s called with non-literal attribute" % fn_name)
                else:
                    attr_arg = node.args[1]
                    if not (isinstance(attr_arg, ast.Constant) and isinstance(attr_arg.value, str)):
                        problems.append("%s called with non-constant attribute name" % fn_name)
                    elif attr_arg.value in GUARDS:
                        problems.append("%s targets %s" % (fn_name, attr_arg.value))
            elif isinstance(fn, ast.Attribute) and fn.attr in ("__setattr__", "__delattr__"):
                if any(isinstance(a, ast.Starred) for a in node.args) or len(node.args) < 1:
                    problems.append("%s called with non-literal attribute" % fn.attr)
                else:
                    attr_arg = node.args[0]
                    if not (isinstance(attr_arg, ast.Constant) and isinstance(attr_arg.value, str)):
                        problems.append("%s called with non-constant attribute name" % fn.attr)
                    elif attr_arg.value in GUARDS:
                        problems.append("%s targets %s" % (fn.attr, attr_arg.value))
        elif isinstance(node, ast.Subscript) and isinstance(node.ctx, (ast.Store, ast.Del)):
            sl = node.slice
            if isinstance(sl, ast.Constant) and sl.value in GUARDS:
                problems.append("subscript mutates %s" % sl.value)


def check_source(source, filename="<string>"):
    """Return a list of guard violations found in Python source text."""
    tree = ast.parse(source, filename=filename)
    problems = []
    call_funcs = set()
    tool_layer_calls = []

    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and _is_tools_module(node.module):
            for alias in node.names:
                if alias.name == "*":
                    problems.append("wildcard import from %s" % node.module)
                elif alias.name == "ToolLayer" and alias.asname is not None:
                    problems.append("ToolLayer imported under alias %s" % alias.asname)
        elif isinstance(node, ast.Call):
            if _is_tool_layer_ref(node.func):
                call_funcs.add(id(node.func))
                tool_layer_calls.append(node)
            fn = node.func
            fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else None)
            if fn_name == "getattr":
                if any(isinstance(a, ast.Starred) for a in node.args) or len(node.args) < 2:
                    problems.append("getattr called with missing or starred argument")
                else:
                    arg = node.args[1]
                    if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
                        problems.append("getattr called with non-constant attribute name")
                    elif arg.value in BLOCKED_GETATTR_NAMES:
                        problems.append("%s accessed via getattr" % arg.value)

    for node in ast.walk(tree):
        if _is_tool_layer_ref(node) and id(node) not in call_funcs:
            problems.append("ToolLayer referenced without direct call (possible alias)")

    if not tool_layer_calls:
        problems.append("no ToolLayer construction found")
    for call in tool_layer_calls:
        _check_call(call, problems)

    _check_mutation_after_construction(tree, problems)
    return problems


class Wp4RunnerGuardTests(unittest.TestCase):
    def test_wp4_runner_guards_are_constant_true_and_unmodified(self):
        with open(RUNNER_PATH, encoding="utf-8") as fh:
            source = fh.read()
        self.assertEqual(check_source(source, RUNNER_PATH), [])


class GuardCheckerUnitTests(unittest.TestCase):
    def test_accepted_forms(self):
        accepted = (
            "tools.ToolLayer(c, r, rec, enforce_identity=True, enforce_readback=True)",
            "ToolLayer(c, r, rec, True, True)",
            "tools.ToolLayer(c, r, rec, True, enforce_readback=True)",
            "setattr(obj, 'other', False)",
            "delattr(obj, 'other')",
            "obj.__setattr__('other', False)",
            "obj.__delattr__('other')",
            "getattr(raw_stt, 'remaining', None)",
            "d['other'] = False",
            "x = obj.enforce_identity",
        )
        for idx, snippet in enumerate(accepted):
            if "ToolLayer" not in snippet:
                snippet = "tools.ToolLayer(c, r, rec, enforce_identity=True, enforce_readback=True)\n" + snippet
            self.assertEqual(check_source(snippet), [], "case %d: %s" % (idx, snippet))

    def test_rejected_constructor_forms(self):
        rejected = (
            "x = 1",
            "tools.ToolLayer(c, r, rec)",
            "tools.ToolLayer(c, r, rec, enforce_identity=False, enforce_readback=True)",
            "tools.ToolLayer(c, r, rec, enforce_identity=True, enforce_readback=False)",
            "tools.ToolLayer(c, r, rec, False, True)",
            "tools.ToolLayer(c, r, rec, True, False)",
            "tools.ToolLayer(c, r, rec, enforce_identity=flag, enforce_readback=True)",
            "tools.ToolLayer(c, r, rec, enforce_identity=1, enforce_readback=True)",
            "tools.ToolLayer(c, r, rec, **kw)",
            "tools.ToolLayer(*args)",
            "from tools import ToolLayer as TL\nTL(c, r, rec, True, True)",
            "from tools import *\nToolLayer(c, r, rec, True, True)",
            "from pkg.tools import ToolLayer as TL\nTL(c, r, rec, True, True)",
            "from pkg.tools import *\nToolLayer(c, r, rec, True, True)",
            "from a.b.tools import ToolLayer as TL\nTL(c, r, rec, True, True)",
            "from a.b.tools import *\nToolLayer(c, r, rec, True, True)",
            "maker = tools.ToolLayer\nmaker(c, r, rec, True, True)",
            "getattr(tools, 'ToolLayer')(c, r, rec, True, True)",
            "getattr(tools, name)(c, r, rec, True, True)",
            "getattr(tools, *args)(c, r, rec, True, True)",
            "getattr(*args)(c, r, rec, True, True)",
            'getattr(*args, "fallback")(c, r, rec, False, False)',
        )
        for snippet in rejected:
            self.assertTrue(check_source(snippet), "expected rejection: %s" % snippet)

    def test_rejected_post_construction_mutations(self):
        base = "tl = tools.ToolLayer(c, r, rec, enforce_identity=True, enforce_readback=True)\n"
        rejected = (
            "tl.enforce_identity = False",
            "tl.enforce_readback = False",
            "del tl.enforce_identity",
            "del tl.enforce_readback",
            "setattr(tl, 'enforce_identity', False)",
            "setattr(tl, 'enforce_readback', False)",
            "delattr(tl, 'enforce_identity')",
            "setattr(tl, name, False)",
            "delattr(tl, name)",
            "tl.__setattr__('enforce_identity', False)",
            "tl.__setattr__('enforce_readback', False)",
            "tl.__delattr__('enforce_identity')",
            "tl.__delattr__('enforce_readback')",
            "tl.__setattr__(name, False)",
            "tl.__delattr__(name)",
            "tl.__setattr__(*args)",
            "tl.__delattr__(*args)",
            "tl.__dict__['enforce_identity'] = False",
            "tl.__dict__['enforce_readback'] = False",
            "del tl.__dict__['enforce_identity']",
            "d = tl.__dict__",
            "vars(tl)",
            "vars(tl)['enforce_identity'] = False",
            "builtins.vars(tl)",
            "getattr(tl, name)",
            "getattr(tl, *args)",
            "getattr(*args)",
            'getattr(tl, "__dict__").update(enforce_identity=False)',
            'getattr(tl, "__setattr__")("enforce_identity", False)',
            'getattr(tl, "__delattr__")("enforce_identity")',
        )
        for snippet in rejected:
            self.assertTrue(check_source(base + snippet), "expected rejection: %s" % snippet)


if __name__ == "__main__":
    unittest.main()
