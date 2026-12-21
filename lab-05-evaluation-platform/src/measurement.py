"""Lab 05 WP-5 measurement. Stdlib only.

Reruns the WP-3 can-fail suite (canfail_suite.run) and builds the measurement: the
catch count per group with a 95% Wilson interval, the false alarms of the control, and
a novelty score per seeded case. It sets no bar, writes no blended score, no judged
row, and no human label. Definitions: docs/engineering/wp5-preregistration.md.
"""
import math
import os
import re

import canfail_suite as suite
import evidence as ev
import records

SCHEMA_MEASUREMENT = "l05-measurement/1"
Z95 = 1.959963984540054
CONTROL_ID = "CF-CTRL"
PROBE_IDS = ("CF-FU3", "CF-FU4", "CF-FU6")
WP3_RECORD_REL = "docs/engineering/returns/evidence/wp3-canfail-record.json"
TOKEN = re.compile(r"[a-z0-9_]+")

NOVELTY_DEFINITION = (
    "For each case c, F(c) is the set of distinct case-folded word tokens (maximal runs of [a-z0-9_]) in the case "
    "fields group, planted_change, and expected_signal of the WP-3 case table (canfail_suite.CASES). "
    "novelty(c) = |F(c) minus the union of F(o) over all other cases o| / |F(c)|, rounded to 6 decimals. "
    "It measures how much of a case description is unique to that case among the seeded cases. It uses no model "
    "call and sets no threshold. It borrows only the idea of previously unseen content from arXiv:2612.29384v1; it "
    "does not follow that paper's progress monitor, line test, or character and percent conditions."
)
INTERVAL_METHOD = (
    "95% Wilson score interval, z = 1.959963984540054. With p = k/n: centre = (p + z^2/(2n)) / (1 + z^2/n); "
    "half = z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n); low = centre - half; high = centre + half; each rounded "
    "to 6 decimals. For n = 0 the interval is null."
)
CATCH_DEFINITION = (
    "A seeded case is caught when the WP-3 suite marks it detected (its observed signal matches its expected "
    "signal). A probe that stays a grader gap is not caught. The control CF-CTRL is not a regression: its caught "
    "is null, and it measures false alarms (the regressed rows it shows)."
)
NOTES = [
    "No new seeds were added. The seed set is the WP-3 suite only, so the new-seed comparison does not apply.",
    "Not blind: the builder knew the committed WP-3 record (8 required detected, 3 probes as grader gaps) before this measurement. The seeds were written after the grader behaviour was visible, so they are not independent of the grader.",
    "The catch count reports how many of these 12 known seeds the grader catches. It makes no quality claim about a system, and it sets no bar.",
    "human_agreement is OPEN with human_n 0. No human label exists. No agent label is used or counted as a human label.",
    "No judged row and no blended score are written. Catch counts, false alarms, novelty scores, and agreement values stay separate.",
    "DEV-W3-4 carries over: the WP-3 evidence cases score scratch copies through the scorer modules, not through the WP-2 command.",
]


# ------------------------------------------------------------------- interval
def _r6(x):
    return round(x, 6) + 0.0  # + 0.0 turns -0.0 into 0.0


def wilson(k, n, z=Z95):
    """95% Wilson score interval for k successes in n trials. None when n is 0."""
    if n == 0:
        return None
    if not (0 <= k <= n):
        raise ValueError("need 0 <= k <= n, got k=%r n=%r" % (k, n))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return {"low": _r6(max(0.0, centre - half)), "high": _r6(min(1.0, centre + half))}


# -------------------------------------------------------------------- novelty
def feature_set(case):
    """case: a WP-3 case tuple (id, group, required, planted_change, expected_signal)."""
    text = " ".join((case[1], case[3], case[4])).lower()
    return set(TOKEN.findall(text))


def novelty_scores(cases):
    """{case id: novelty} over the given case tuples."""
    feats = {c[0]: feature_set(c) for c in cases}
    out = {}
    for cid, f in feats.items():
        others = set()
        for oid, of in feats.items():
            if oid != cid:
                others |= of
        out[cid] = _r6(len(f - others) / len(f)) if f else 0.0
    return out


# ---------------------------------------------------------------- catch counts
def group_of(row):
    if row["case_id"] == CONTROL_ID:
        return "control"
    return "required" if row["required"] else "probe"


_REG = re.compile(r"^regressed rows: (.*?); rows not unchanged: ")


def false_alarms(control_row):
    """Number of regressed rows that the control row shows (parsed from its observed signal)."""
    m = _REG.match(control_row["observed_signal"])
    if not m:
        raise ValueError("control observed signal has no 'regressed rows' field")
    text = m.group(1)
    return 0 if text == "none" else len(text.split("; "))


def proportion(rows, group):
    sel = [r for r in rows if group_of(r) == group]
    k = sum(1 for r in sel if r["detected"])
    return {"caught": k, "n": len(sel), "wilson_95": wilson(k, len(sel)),
            "case_ids": [r["case_id"] for r in sel],
            "not_caught_case_ids": [r["case_id"] for r in sel if not r["detected"]]}


def build_measurement(rows, manifest_sha256, check_frozen_exit, wp3_check, cases=None):
    """rows: WP-3 suite rows in case order. wp3_check: the rerun-vs-committed record check."""
    cases = cases or suite.CASES
    nov = novelty_scores(cases)
    ids = [r["case_id"] for r in rows]
    if ids != [c[0] for c in cases]:
        raise ValueError("suite rows do not match the case table")
    out_rows = []
    for r in rows:
        g = group_of(r)
        out_rows.append({
            "case_id": r["case_id"], "group": g, "seed_source": "wp3",
            "expected_signal": r["expected_signal"], "observed_signal": r["observed_signal"],
            "detected": r["detected"], "caught": None if g == "control" else bool(r["detected"]),
            "outcome": r["outcome"], "label": "OBSERVED", "novelty": nov[r["case_id"]],
        })
    ctrl = [r for r in rows if r["case_id"] == CONTROL_ID][0]
    return {
        "schema": SCHEMA_MEASUREMENT,
        "frozen_check": {"check_frozen_exit": check_frozen_exit, "manifest_sha256": manifest_sha256},
        "seed_set": {"source": "WP-3 can-fail suite (src/canfail_suite.py CASES)", "n_cases": len(rows),
                     "new_seeds": 0, "new_seed_comparison": "not applicable: no new seeds were added"},
        "catch_definition": CATCH_DEFINITION,
        "cases": out_rows,
        "required": proportion(rows, "required"),
        "probes": proportion(rows, "probe"),
        "control": {"case_id": CONTROL_ID, "detected": bool(ctrl["detected"]), "outcome": ctrl["outcome"],
                    "false_alarms": false_alarms(ctrl)},
        "wp3_rerun_check": wp3_check,
        "human_agreement": "OPEN",
        "human_n": 0,
        "catch_rate_bar": None,
        "judged_rows": [],
        "novelty_definition": NOVELTY_DEFINITION,
        "interval_method": INTERVAL_METHOD,
        "notes": NOTES,
    }


def wp3_rerun_check(rows, manifest_sha256, lab_dir):
    """Compare the bytes of the rebuilt WP-3 record with the committed WP-3 record."""
    rerun = ev.sha256_bytes(records.canonical_bytes(suite.build_record(rows, manifest_sha256, 0)))
    try:
        with open(os.path.join(lab_dir, *WP3_RECORD_REL.split("/")), "rb") as f:
            committed = ev.sha256_bytes(f.read())
    except OSError:
        committed = None
    return {"committed_record": WP3_RECORD_REL, "committed_sha256": committed, "rerun_sha256": rerun,
            "bytes_equal": committed == rerun}


def run(frozen_root, manifest_sha256, check_frozen_exit=0, lab_dir=suite.LAB_DIR):
    """Rerun the WP-3 suite and build the measurement record (a dict)."""
    rows = suite.run(frozen_root, lab_dir)
    check = wp3_rerun_check(rows, manifest_sha256, lab_dir)
    return build_measurement(rows, manifest_sha256, check_frozen_exit, check)
