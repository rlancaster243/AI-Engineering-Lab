"""Validator for l05-run/1 and l05-diff/1 records (library and CLI).

CLI: python3 -B validate.py FILE [FILE ...] [--run RUN.json] [--baseline BASELINE.json]
For a diff, the run record and the baseline record are looked up next to the
diff (run-<run_id>.json, run-<baseline_id>.json) unless --run/--baseline say
otherwise. Exit 0 all valid, 1 any invalid (a malformed record, or a diff whose run or baseline
record is missing, is INVALID), 2 usage or an unreadable named file.

Accepts any UTF-8 JSON whose object keys are sorted at every level (any whitespace).
Rejects: a blended score (any undeclared key, or a structural key named like a
combined score; a detail key the dimension's scorer does not declare in DETAIL_KEYS), a diff without per-question rows, a diff missing a per-question row for
a (question, dimension) pair, a diff against a baseline whose sha256 differs
from baseline_sha256, undeclared keys in per_dimension_counts, undeclared values.
"""
import argparse
import json
import os
import re
import sys

import diff as diffmod
import dimensions
import records
from evidence import sha256_bytes

HEX64 = re.compile(r"^[0-9a-f]{64}$")
# WP-6 L05-1 (CF-FU3): keys of a detail map that holds recorded script statuses must be
# script-status names (PASS_* or FAIL_*), the shape of the real frozen keys. Any other key
# is rejected as a place to hide a combined score. Limit: only the maps listed here.
STATUS_KEY = re.compile(r"^(PASS|FAIL)_[A-Z0-9_]+$")
STATUS_KEYED_DETAILS = {("grounding", "fail_statuses")}
# WP-6 L05-1 (CF-FU6): the registered test set ids. A new id needs a dated amendment.
REGISTERED_TEST_SET_IDS = ("lab01-frozen-evidence-question-ids",)
LABELS = {"CONFIRMED", "OBSERVED", "HELD", "INFERRED", "OPEN", "BLOCKED"}
BLENDED = re.compile(r"blend|overall|composite|aggregate|weighted|average|mean|total|combined|(^|_)scores?($|_)|grade", re.I)
RUN_KEYS = {"schema", "run_id", "scorer_set", "evidence", "test_set", "subject", "results", "per_dimension_counts"}
ROW_KEYS = {"question_id", "subset", "dimension", "value", "detail", "label"}
JUDGE_KEYS = {"kind", "judge_id", "agreement_rate", "agreement_n"}
DIFF_KEYS = {"schema", "run_id", "baseline_id", "baseline_sha256", "per_dimension", "per_question"}
DIFFROW_KEYS = {"question_id", "dimension", "baseline", "run", "change"}


def _names(keys, where, errs):
    for k in keys:
        if isinstance(k, str) and BLENDED.search(k):
            errs.append("blended or combined score key %r at %s" % (k, where))


def _structural_names(obj, kind, errs):
    """Name check on structural keys only. Keys inside detail maps are checked
    in _detail_errors. Not applied to data-derived keys (evidence paths)."""
    if not isinstance(obj, dict):
        return
    _names(obj, "/", errs)
    if kind == "run":
        for name in ("evidence", "test_set", "subject"):
            if isinstance(obj.get(name), dict):
                _names(obj[name], "/" + name, errs)
        for e in obj.get("scorer_set") if isinstance(obj.get("scorer_set"), list) else []:
            if isinstance(e, dict):
                _names(e, "/scorer_set[]", errs)
        for r in obj.get("results") if isinstance(obj.get("results"), list) else []:
            if isinstance(r, dict):
                _names(r, "/results[] (outside detail)", errs)
        pdc = obj.get("per_dimension_counts")
    else:
        for r in obj.get("per_question") if isinstance(obj.get("per_question"), list) else []:
            if isinstance(r, dict):
                _names(r, "/per_question[]", errs)
        pdc = obj.get("per_dimension")
    if isinstance(pdc, dict):
        _names(pdc, "/per_dimension*", errs)
        for d, c in pdc.items():
            if isinstance(c, dict):
                _names(c, "/per_dimension*/%s" % d, errs)


def _sorted_json_errors(raw):
    """Contract 4: UTF-8 JSON with sorted keys. Any whitespace is accepted."""
    state = {"bad": False}

    def hook(pairs):
        keys = [k for k, _ in pairs]
        if keys != sorted(keys) or len(set(keys)) != len(keys):
            state["bad"] = True
        return dict(pairs)
    try:
        json.loads(raw.decode("utf-8"), object_pairs_hook=hook)
    except (UnicodeDecodeError, ValueError):
        return ["not UTF-8 JSON"]
    return ["object keys are not in sorted order (or repeated)"] if state["bad"] else []


def _isint(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _isstr(v):
    return isinstance(v, str) and v != ""


def _is_count(v):
    return _isint(v) and v >= 0


_TYPE_CHECKS = {
    "count": _is_count,
    "bool": lambda v: isinstance(v, bool),
    "int_or_null": lambda v: v is None or _isint(v),
    "rank_or_null": lambda v: v is None or (_isint(v) and v >= 1),
    "str": lambda v: isinstance(v, str),
    "str_or_null": lambda v: v is None or isinstance(v, str),
    "list_str": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
    "dict_count": lambda v: isinstance(v, dict) and all(isinstance(k, str) and _is_count(x) for k, x in v.items()),
}


def _detail_errors(detail, module, where):
    """Key names and value types of a detail map, per the scorer's DETAIL_TYPES.
    The blended-name check also covers keys inside detail maps."""
    errs = []
    types = getattr(module, "DETAIL_TYPES", {})
    declared = set(getattr(module, "DETAIL_KEYS", ()))
    for k in sorted(set(detail) - declared):
        errs.append("%s: detail key %r is not declared by the %s scorer" % (where, k, module.DIMENSION))
    for k in sorted(set(detail) & declared):
        check = _TYPE_CHECKS.get(types.get(k))
        if check is None or not check(detail[k]):
            errs.append("%s: detail.%s is not of the declared type %s" % (where, k, types.get(k)))
        if isinstance(detail[k], dict):
            _names(detail[k], "%s detail.%s" % (where, k), errs)
            if (module.DIMENSION, k) in STATUS_KEYED_DETAILS:
                for sk in sorted(x for x in detail[k] if isinstance(x, str) and not STATUS_KEY.match(x)):
                    errs.append("blended or combined score key %r at %s detail.%s (not a script status name)"
                                % (sk, where, k))
    return errs


def _keys(obj, expected, where, errs, optional=()):
    if not isinstance(obj, dict):
        errs.append("%s is not an object" % where)
        return False
    allowed = set(expected) | set(optional)
    for k in sorted(set(obj) - allowed):
        errs.append("%s: undeclared key %r" % (where, k))
    for k in sorted(set(expected) - set(obj)):
        errs.append("%s: missing key %r" % (where, k))
    return set(expected) <= set(obj) <= allowed


def validate_run(obj, raw=None):
    errs = []
    if raw is not None:
        errs.extend(_sorted_json_errors(raw))
    _structural_names(obj, "run", errs)
    if not _keys(obj, RUN_KEYS, "record", errs):
        return errs
    if obj["schema"] != records.SCHEMA_RUN:
        errs.append("schema is not %s" % records.SCHEMA_RUN)
    if not _isstr(obj["run_id"]):
        errs.append("run_id empty")
    ev = obj["evidence"]
    if _keys(ev, {"manifest_sha256", "check_frozen_exit"}, "evidence", errs):
        if not (isinstance(ev["manifest_sha256"], str) and HEX64.match(ev["manifest_sha256"])):
            errs.append("evidence.manifest_sha256 is not hex64")
        if type(ev["check_frozen_exit"]) is not int or ev["check_frozen_exit"] != 0:
            errs.append("evidence.check_frozen_exit is not 0")
    ts = obj["test_set"]
    if _keys(ts, {"id", "sha256", "golden_sha256"}, "test_set", errs, optional=("regression_only",)):
        if not _isstr(ts["id"]) or not (isinstance(ts["sha256"], str) and HEX64.match(ts["sha256"])):
            errs.append("test_set.id or test_set.sha256 invalid")
        g = ts["golden_sha256"]
        if g is not None and not (isinstance(g, str) and HEX64.match(g)):
            errs.append("test_set.golden_sha256 is neither null nor hex64")
        if "regression_only" in ts and not isinstance(ts["regression_only"], bool):
            errs.append("test_set.regression_only is not a boolean")
    sj = obj["subject"]
    if _keys(sj, {"label", "evidence_paths"}, "subject", errs, optional=("evidence_sha256",)):
        if not _isstr(sj["label"]) or not isinstance(sj["evidence_paths"], list) or not sj["evidence_paths"] \
                or not all(_isstr(p) for p in sj["evidence_paths"]):
            errs.append("subject.label or subject.evidence_paths invalid")
        elif "evidence_sha256" in sj and (not isinstance(sj["evidence_sha256"], dict)
                                          or set(sj["evidence_sha256"]) != set(sj["evidence_paths"])
                                          or not all(isinstance(v, str) and HEX64.match(v) for v in sj["evidence_sha256"].values())):
            errs.append("subject.evidence_sha256 must hold a hex64 for each evidence path")
    # scorer_set
    set_dims = []
    set_kinds = {}
    if not isinstance(obj["scorer_set"], list) or not obj["scorer_set"]:
        errs.append("scorer_set empty")
    else:
        for e in obj["scorer_set"]:
            if _keys(e, {"dimension", "scorer", "version", "code_sha256", "kind"}, "scorer_set entry", errs):
                if not _isstr(e["dimension"]) or e["dimension"] not in dimensions.DIMENSIONS:
                    errs.append("scorer_set: undeclared dimension %r" % (e["dimension"],))
                if not (isinstance(e["code_sha256"], str) and HEX64.match(e["code_sha256"])):
                    errs.append("scorer_set: code_sha256 is not hex64 for %r" % (e["dimension"],))
                if e["kind"] not in ("rule", "judge"):
                    errs.append("scorer_set: kind must be rule or judge")
                elif isinstance(e["dimension"], str) and e["dimension"] in dimensions.DIMENSIONS and \
                        e["kind"] != getattr(dimensions.DIMENSIONS[e["dimension"]], "KIND", "rule"):
                    errs.append("scorer_set: kind %s does not match the scorer kind for %s"
                                % (e["kind"], e["dimension"]))
                if not _isstr(e["scorer"]) or not _isstr(e["version"]):
                    errs.append("scorer_set: scorer or version empty")
                if _isstr(e["dimension"]):
                    set_dims.append(e["dimension"])
                    set_kinds[e["dimension"]] = e["kind"]
        if len(set(set_dims)) != len(set_dims):
            errs.append("scorer_set: duplicate dimension")
    # results
    res = obj["results"]
    ok_rows = []
    if not isinstance(res, list) or not res:
        errs.append("results empty")
        res = []
    seen = set()
    for i, r in enumerate(res):
        if not isinstance(r, dict):
            errs.append("results[%d] is not an object" % i)
            continue
        expected = ROW_KEYS | (JUDGE_KEYS if r.get("kind") == "judge" else set())
        if not _keys(r, expected, "results[%d]" % i, errs):
            continue
        if r.get("kind") == "judge":
            rate = r["agreement_rate"]
            if not (_isstr(r["judge_id"]) and isinstance(rate, (int, float)) and not isinstance(rate, bool)
                    and _isint(r["agreement_n"])):
                errs.append("results[%d]: judged row without judge_id, agreement_rate, agreement_n" % i)
            elif not (0 <= rate <= 1) or r["agreement_n"] < 1:
                errs.append("results[%d]: agreement_rate must be within 0..1 and agreement_n at least 1" % i)
        if not _isstr(r["question_id"]) or not _isstr(r["subset"]):
            errs.append("results[%d]: question_id or subset empty" % i)
        if not _isstr(r["dimension"]) or r["dimension"] not in dimensions.DIMENSIONS:
            errs.append("results[%d]: undeclared dimension %r" % (i, r["dimension"]))
            continue
        if not _isstr(r["question_id"]):
            continue
        if r["value"] not in dimensions.values(r["dimension"]):
            errs.append("results[%d]: value %r is not declared for %s" % (i, r["value"], r["dimension"]))
            continue
        row_kind = "judge" if r.get("kind") == "judge" else "rule"
        if row_kind == "judge" and getattr(dimensions.DIMENSIONS[r["dimension"]], "KIND", "rule") == "rule":
            errs.append("results[%d]: judge row on the rule dimension %s" % (i, r["dimension"]))
        if r["dimension"] in set_kinds and set_kinds[r["dimension"]] != row_kind:
            errs.append("results[%d]: row kind %s does not match the scorer_set kind %s for %s"
                        % (i, row_kind, set_kinds[r["dimension"]], r["dimension"]))
        if not isinstance(r["label"], str) or r["label"] not in LABELS:
            errs.append("results[%d]: label %r not allowed" % (i, r["label"]))
        if not isinstance(r["detail"], dict):
            errs.append("results[%d]: detail is not an object" % i)
        else:
            errs.extend(_detail_errors(r["detail"], dimensions.DIMENSIONS[r["dimension"]], "results[%d]" % i))
        key = (r["question_id"], r["dimension"])
        if key in seen:
            errs.append("results: duplicate row for %s %s" % key)
        seen.add(key)
        ok_rows.append(r)
    if set(d for _, d in seen) != set(set_dims):
        errs.append("results dimensions do not match scorer_set dimensions")
    # counts
    pdc = obj["per_dimension_counts"]
    if not isinstance(pdc, dict):
        errs.append("per_dimension_counts is not an object")
    else:
        for d, c in pdc.items():
            if d not in dimensions.DIMENSIONS:
                errs.append("per_dimension_counts: undeclared dimension %r" % d)
                continue
            allowed = set(dimensions.values(d)) | {"n"}
            if not isinstance(c, dict):
                errs.append("per_dimension_counts.%s is not an object" % d)
                continue
            for k in sorted(set(c) - allowed):
                errs.append("per_dimension_counts.%s: undeclared key %r" % (d, k))
            for k, v in c.items():
                if not _isint(v) or v < 0:
                    errs.append("per_dimension_counts.%s.%s is not a count" % (d, k))
        if not errs:
            if pdc != records.count_results(ok_rows):
                errs.append("per_dimension_counts do not match the result rows")
            ts = obj["test_set"]
            if isinstance(ts, dict):
                if ts.get("id") not in REGISTERED_TEST_SET_IDS:
                    errs.append("test_set.id %r is not a registered test set id" % (ts.get("id"),))
                if ts.get("sha256") != records.test_set_block(ok_rows)["sha256"]:
                    errs.append("test_set.sha256 does not match the (question_id, subset) pairs in results")
    return errs


def validate_diff(obj, raw=None, run=None, baseline=None, baseline_bytes=None):
    errs = []
    if raw is not None:
        errs.extend(_sorted_json_errors(raw))
    _structural_names(obj, "diff", errs)
    if isinstance(obj, dict) and "per_question" not in obj:
        errs.append("diff has no per_question rows")
    if not _keys(obj, DIFF_KEYS, "diff", errs):
        return errs
    if obj["schema"] != diffmod.SCHEMA_DIFF:
        errs.append("schema is not %s" % diffmod.SCHEMA_DIFF)
    if not (isinstance(obj["baseline_sha256"], str) and HEX64.match(obj["baseline_sha256"])):
        errs.append("baseline_sha256 is not hex64")
    pq, pd = obj["per_question"], obj["per_dimension"]
    if not isinstance(pq, list) or not pq:
        errs.append("diff has no per_question rows")
        pq = []
    seen = set()
    for i, r in enumerate(pq):
        if not _keys(r, DIFFROW_KEYS, "per_question[%d]" % i, errs):
            continue
        if r["change"] not in diffmod.CHANGES:
            errs.append("per_question[%d]: change %r not allowed" % (i, r["change"]))
        d = r["dimension"]
        if not _isstr(d) or d not in dimensions.DIMENSIONS:
            errs.append("per_question[%d]: undeclared dimension %r" % (i, d))
            continue
        if not _isstr(r["question_id"]):
            errs.append("per_question[%d]: question_id empty" % i)
            continue
        for side in ("baseline", "run"):
            if r[side] is not None and r[side] not in dimensions.values(d):
                errs.append("per_question[%d]: %s value %r not declared for %s" % (i, side, r[side], d))
        key = (r["question_id"], d)
        if key in seen:
            errs.append("per_question: duplicate row for %s %s" % key)
        seen.add(key)
    if not isinstance(pd, dict):
        errs.append("per_dimension is not an object")
    else:
        for d, c in pd.items():
            if d not in dimensions.DIMENSIONS:
                errs.append("per_dimension: undeclared dimension %r" % d)
            elif _keys(c, diffmod.CHANGES, "per_dimension.%s" % d, errs):
                if not all(_isint(v) and v >= 0 for v in c.values()):
                    errs.append("per_dimension.%s: counts must be non-negative integers" % d)
                    continue
                tally = sum(1 for r in pq if isinstance(r, dict) and r.get("dimension") == d)
                if sum(c.values()) != tally:
                    errs.append("per_dimension.%s counts do not match the per_question rows" % d)
    if run is None or baseline is None or baseline_bytes is None:
        errs.append("cannot cross-check: run record and baseline record are required")
        return errs
    if not isinstance(run, dict) or not isinstance(baseline, dict):
        errs.append("run record or baseline record is not an object")
        return errs
    if sha256_bytes(baseline_bytes) != obj["baseline_sha256"]:
        errs.append("baseline sha256 differs from baseline_sha256")
    if obj["run_id"] != run.get("run_id"):
        errs.append("run_id does not match the run record")
    if obj["baseline_id"] != baseline.get("run_id"):
        errs.append("baseline_id does not match the baseline record")
    if errs:
        return errs
    for name, rec in (("run record", run), ("baseline record", baseline)):
        errs.extend("%s: %s" % (name, e) for e in validate_run(rec))
    if errs:
        return errs
    brun, bbase = _pairs(run, "run record", errs), _pairs(baseline, "baseline record", errs)
    if errs:
        return errs
    # Expected pairs from both records' results, on this module's own logic.
    exp_rows = {}
    for (qid, d) in set(brun) | set(bbase):
        bv, rv = bbase.get((qid, d)), brun.get((qid, d))
        if bv is None:
            ch = "added"
        elif rv is None:
            ch = "removed"
        else:
            x, y = dimensions.rank(d, bv), dimensions.rank(d, rv)
            ch = "unchanged" if x == y else ("improved" if y > x else "regressed")
        exp_rows[(qid, d)] = {"question_id": qid, "dimension": d, "baseline": bv, "run": rv, "change": ch}
    got_rows = {(r["question_id"], r["dimension"]): r for r in pq}
    order = sorted(exp_rows, key=lambda p: (p[1], p[0]))
    for k in order:
        if k not in got_rows:
            kind = "run-only" if k not in bbase else ("baseline-only" if k not in brun else "shared")
            errs.append("diff is missing a per-question row for %s %s (%s pair)" % (k + (kind,)))
    for k in sorted(set(got_rows) - set(exp_rows), key=lambda p: (p[1], p[0])):
        errs.append("diff has a per-question row for %s %s that is in neither record" % k)
    for k in order:
        if k in got_rows and exp_rows[k] != got_rows[k]:
            errs.append("per-question row for %s %s does not match the records" % k)
    exp_pd = {d: {c: 0 for c in diffmod.CHANGES} for d in {d for _, d in exp_rows}}
    for (qid, d), row in exp_rows.items():
        exp_pd[d][row["change"]] += 1
    if pd != exp_pd:
        errs.append("per_dimension does not match the records")
    return errs


def _pairs(record, name, errs):
    """{(question_id, dimension): value} from a record's results, type-checked."""
    res = record.get("results") if isinstance(record, dict) else None
    if not isinstance(res, list):
        errs.append("%s has no results list" % name)
        return {}
    out = {}
    for r in res:
        if not isinstance(r, dict) or not _isstr(r.get("question_id")) or not _isstr(r.get("dimension")) \
                or r["dimension"] not in dimensions.DIMENSIONS or not isinstance(r.get("value"), str) \
                or r["value"] not in dimensions.values(r["dimension"]):
            errs.append("%s has a malformed result row" % name)
            return {}
        out[(r["question_id"], r["dimension"])] = r["value"]
    return out


def _load(path):
    with open(path, "rb") as f:
        raw = f.read()
    return json.loads(raw.decode("utf-8")), raw


def validate_file(path, run_path=None, baseline_path=None):
    obj, raw = _load(path)
    schema = obj.get("schema") if isinstance(obj, dict) else None
    try:
        return _validate_loaded(path, obj, raw, schema, run_path, baseline_path)
    except (KeyError, TypeError, AttributeError) as e:
        return ["malformed record: %s: %s" % (type(e).__name__, e)]


def _validate_loaded(path, obj, raw, schema, run_path, baseline_path):
    if schema == records.SCHEMA_RUN:
        return validate_run(obj, raw)
    if schema == diffmod.SCHEMA_DIFF:
        d = os.path.dirname(os.path.abspath(path))
        if not isinstance(obj.get("run_id"), str) or not isinstance(obj.get("baseline_id"), str):
            return ["diff run_id or baseline_id is not a string"]
        try:
            rp = run_path or os.path.join(d, records.run_filename(obj["run_id"]))
            bp = baseline_path or os.path.join(d, records.run_filename(obj["baseline_id"]))
            run, _ = _load(rp)
            baseline, bbytes = _load(bp)
        except (OSError, KeyError, TypeError, ValueError) as e:
            return ["cannot load the run or baseline record: %s" % e]
        return validate_diff(obj, raw, run, baseline, bbytes)
    return ["unknown schema %r" % (schema,)]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate l05-run/1 and l05-diff/1 records")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--run", default=None, help="run record for a diff (default: next to the diff)")
    ap.add_argument("--baseline", default=None, help="baseline record for a diff (default: next to the diff)")
    a = ap.parse_args(argv)
    bad = 0
    for f in a.files:
        try:
            errs = validate_file(f, a.run, a.baseline)
        except (OSError, ValueError) as e:
            print("ERROR %s: %s" % (f, e), file=sys.stderr)
            return 2
        if errs:
            bad += 1
            print("INVALID %s" % f)
            for e in errs:
                print("  - %s" % e)
        else:
            print("OK %s" % f)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
