"""WP-7 check-thresholds evaluator (pre-registration 4.2 + class rule 2.7).

Pure function of one merged JSON (``a4-input.json``): ``evaluate(data)`` returns the
exact output lines, in order. No store, no model, no clock.

Output order (4.2): field lines, then ``Tn`` lines (worst of their field lines),
then ``CLASS: ...``, then the last line ``A4: ...``. If ``ingest.exit_code`` is
1-4 the output is exactly two lines (``ingest.exit_code value=n`` and
``A4: NOT EVALUATED (ingest exit n)``).

Standard library only.
"""

import json
import math
import sys

DRY_RUN_COUNT = 4076  # section 1.3
SMALL_STORE_RECORDS = 151
GIB = 1024 ** 3
H_S = 54  # small-store hits, frozen by G0

USAGE = "usage: thresholds.py INPUT_JSON [--out PATH]"

_MISSING = object()


def get_field(data, dotted):
    """Return the value of a dotted field, or _MISSING.

    A flat key with the dots in it wins; otherwise nested objects are walked.
    A JSON null counts as missing.
    """
    if isinstance(data, dict) and dotted in data:
        value = data[dotted]
        return _MISSING if value is None else value
    node = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return _MISSING
        node = node[part]
    return _MISSING if node is None else node


def _num(value):
    """Finite real number (not bool) or _MISSING."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return _MISSING
    if isinstance(value, float) and not math.isfinite(value):
        return _MISSING
    return value


def _fmt(value):
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, list):
        return "[" + ",".join(str(v) for v in value) + "]"
    return str(value)


def _line(ident, state, value, fail_limit, watch_limit):
    v = "missing" if value is _MISSING else _fmt(value)
    def lim(x):
        if x is None:
            return "none"
        return "missing" if x is _MISSING else _fmt(x)

    f = lim(fail_limit)
    w = lim(watch_limit)
    return (ident, state, f"{ident} {state} value={v} fail_limit={f} watch_limit={w}")


def _numeric_test(ident, value, fail_limit, watch_limit):
    """FAIL above fail_limit, WATCH above watch_limit (either may be None)."""
    if value is _MISSING:
        return _line(ident, "FAIL", _MISSING, fail_limit, watch_limit)
    if fail_limit is not None and value > fail_limit:
        state = "FAIL"
    elif watch_limit is not None and value > watch_limit:
        state = "WATCH"
    else:
        state = "PASS"
    return _line(ident, state, value, fail_limit, watch_limit)


def score_class(x, m):
    """2.7, evaluated top-down: SUSPICIOUS GAIN, COLLAPSE, DEGRADED, HOLDS."""
    if x >= H_S + 3:
        return "SUSPICIOUS GAIN"
    if x <= 37 or m < 0.30:
        return "COLLAPSE"
    if x <= 48 or m < 0.44:
        return "DEGRADED"
    return "HOLDS"


def _field_lines(data):
    g = lambda name: get_field(data, name)  # noqa: E731
    rc = _num(g("store.record_count"))
    out = []

    # T1
    wall = _num(g("ingest.wall_seconds"))
    if rc is _MISSING:
        out.append(_line("T1.ingest_wall", "FAIL", _MISSING, 1800, _MISSING))
    else:
        out.append(_numeric_test("T1.ingest_wall", wall, 1800, 3 * (rc / 151) * 6.0))
    # T2
    out.append(_numeric_test("T2.ingest_rss", _num(g("ingest.peak_rss_bytes")), 8 * GIB, 2 * GIB))
    out.append(_numeric_test("T2.query_rss", _num(g("query.peak_rss_bytes")), 8 * GIB, 2 * GIB))
    # T3
    out.append(_numeric_test("T3.total_bytes", _num(g("store.total_bytes")), 268435456, 67108864))
    out.append(_numeric_test("T3.bytes_per_record", _num(g("store.bytes_per_record")), 16392, None))
    # T4
    out.append(_numeric_test("T4.p95", _num(g("query.latency_ms.p95")), 2000, 500))
    p50 = _num(g("query.latency_ms.p50"))
    base = _num(g("baseline.query.latency_ms.p50"))
    if rc is _MISSING or p50 is _MISSING or base is _MISSING:
        fl = _MISSING if rc is _MISSING else 2 * (rc / 151)
        out.append(_line("T4.p50_ratio", "FAIL", _MISSING, fl, None))
    else:
        limit = 2 * (rc / 151)
        if base <= 0:
            out.append(_line("T4.p50_ratio", "FAIL", "invalid_baseline", limit, None))
        else:
            # compare with the evaluator's own expression (B5 at-limit logs use it)
            state = "FAIL" if p50 > 2 * (rc / 151) * base else "PASS"
            out.append(_line("T4.p50_ratio", state, p50 / base, limit, None))
    out.append(_numeric_test("T4.load_seconds", _num(g("query.load_seconds")), 300, 60))

    # T5 (PASS/FAIL only)
    def t5(item, state, value, fail_limit):
        return _line("T5." + item, state, value, fail_limit, None)

    v = g("t5.read_store_ok")
    if v is _MISSING:
        out.append(t5("read_store", "FAIL", _MISSING, "false"))
    else:
        out.append(t5("read_store", "PASS" if v is True else "FAIL", v, "false"))

    lines = _num(g("t5.records_lines"))
    if lines is _MISSING or rc is _MISSING:
        out.append(t5("line_count", "FAIL", _MISSING, "!=store.record_count"))
    else:
        out.append(t5("line_count", "PASS" if lines == rc else "FAIL", lines, "!=" + _fmt(rc)))

    def count_item(item, field):
        c = _num(g(field))
        if c is _MISSING:
            out.append(t5(item, "FAIL", _MISSING, 0))
        else:
            out.append(t5(item, "FAIL" if c > 0 else "PASS", c, 0))

    count_item("record_rules", "t5.record_rule_failures")
    count_item("store_scan", "t5.store_scan_problems")

    ec = g("ingest.exit_code")
    if ec is _MISSING:
        out.append(t5("exit_code", "FAIL", _MISSING, "5_or_outside_0-5"))
    else:
        ok = isinstance(ec, int) and not isinstance(ec, bool) and 0 <= ec <= 4
        out.append(t5("exit_code", "PASS" if ok else "FAIL", ec, "5_or_outside_0-5"))

    fi = g("ingest.failed_inputs")
    if not isinstance(fi, list):
        out.append(t5("failed_inputs", "FAIL", _MISSING, 0))
    else:
        out.append(t5("failed_inputs", "FAIL" if len(fi) > 0 else "PASS", len(fi), 0))

    count_item("empty_books", "t5.books_without_records")

    if rc is _MISSING:
        out.append(t5("dry_run_count", "FAIL", _MISSING, "!=" + str(DRY_RUN_COUNT)))
    else:
        out.append(t5("dry_run_count", "PASS" if rc == DRY_RUN_COUNT else "FAIL", rc,
                      "!=" + str(DRY_RUN_COUNT)))
    count_item("sample_cosine", "t5.sample_below_count")
    count_item("small_cosine", "t5.small_below_count")
    return out


def evaluate_full(data):
    """Return {"lines": [...], "a4": str, "class": str|None}."""
    ec = get_field(data, "ingest.exit_code")
    if isinstance(ec, int) and not isinstance(ec, bool) and 1 <= ec <= 4:
        a4 = f"NOT EVALUATED (ingest exit {ec})"
        return {"lines": [f"ingest.exit_code value={ec}", f"A4: {a4}"], "a4": a4, "class": None}

    fields = _field_lines(data)
    lines = [text for (_i, _s, text) in fields]
    order = {"PASS": 0, "WATCH": 1, "FAIL": 2}
    worst = {f"T{n}": "PASS" for n in range(1, 6)}
    for ident, state, _t in fields:
        t = ident.split(".")[0]
        if order[state] > order[worst[t]]:
            worst[t] = state
    for n in range(1, 6):
        lines.append(f"T{n} {worst[f'T{n}']}")

    x = _num(get_field(data, "scores.scaled.hits"))
    m = _num(get_field(data, "scores.scaled.mrr_at_4"))
    if x is _MISSING or m is _MISSING:
        cls = None
        lines.append("CLASS: NOT COMPUTED (missing scores.*)")
    else:
        cls = score_class(x, m)
        lines.append(f"CLASS: {cls}")

    failed = [f"T{n}" for n in range(1, 6) if worst[f"T{n}"] == "FAIL"]
    a4 = "PASS" if not failed else "FAIL (" + ",".join(failed) + ")"
    lines.append(f"A4: {a4}")
    return {"lines": lines, "a4": a4, "class": cls}


def evaluate(data):
    return evaluate_full(data)["lines"]


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    path = None
    out = None
    i = 0
    while i < len(args):
        if args[i] == "--out" and i + 1 < len(args) and out is None:
            out = args[i + 1]
            i += 2
        elif not args[i].startswith("-") and path is None:
            path = args[i]
            i += 1
        else:
            print(USAGE, file=sys.stderr)
            return 2
    if path is None:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        print(f"cannot read {path}: {exc}", file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print(f"{path}: not a JSON object", file=sys.stderr)
        return 2
    result = evaluate_full(data)
    for line in result["lines"]:
        print(line)
    if out is not None:
        try:
            with open(out, "w", encoding="utf-8") as fh:
                json.dump(result, fh, indent=2, sort_keys=True)
                fh.write("\n")
        except OSError as exc:
            print(f"cannot write {out}: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
