"""Scorer: compare a turn log with the case expected_outcome.

A case MATCHES only when all five checks pass (pre-registration section 4):
calendar, outcome, actions (subsequence, with FU-1), forbidden, identity.
The scorer sets no bar and no pass threshold.
"""

FU1_CASE = "L02-C08"


def _pairs(bookings):
    return {(b["slot"], b["patient_id"]) for b in bookings}


def _equal(expected, actual, case_id, expected_outcome):
    """FU-1: for an ask_repeat outcome in L02-C08, ask_clarify_date equals ask_repeat."""
    if expected == actual:
        return True
    return (case_id == FU1_CASE and expected_outcome == "ask_repeat"
            and expected == "ask_repeat" and actual == "ask_clarify_date")


def is_subsequence(expected, actual, same=lambda e, a: e == a):
    """True when every expected item appears in actual, in order."""
    i = 0
    for a in actual:
        if i < len(expected) and same(expected[i], a):
            i += 1
    return i == len(expected)


def unexplained_changes(records, initial, final):
    """Differences between the fixture and the final calendar that no logged
    calendar_change record explains. The records must chain: the first starts
    from the fixture, each starts where the last ended, and the last ends at the
    final calendar. A change that went around the tool layer breaks the chain."""
    bad = []
    cur = _pairs(initial)
    for r in records:
        if r["kind"] != "calendar_change":
            continue
        before, after = _pairs(r.get("before", [])), _pairs(r.get("after", []))
        if before != cur:
            bad.append({"seq": r["seq"], "unexplained": "calendar changed before this record",
                        "missing": sorted(cur - before), "extra": sorted(before - cur)})
        cur = after
    want = _pairs(final)
    if cur != want:
        bad.append({"unexplained": "final calendar differs from the last logged state",
                    "missing": sorted(cur - want), "extra": sorted(want - cur)})
    return bad


def identity_violations(records):
    """Calendar changes that happen before identity verification in the log."""
    verified_seq = None
    for r in records:
        if (r["kind"] == "adapter_call" and r.get("operation") == "verify_identity"
                and r.get("result", {}).get("verified")):
            verified_seq = r["seq"]
            break
    bad = []
    for r in records:
        if r["kind"] != "calendar_change":
            continue
        ident = r["identity_state"]
        if (verified_seq is None or r["seq"] < verified_seq or not ident["verified"]
                or r["change"].get("patient_id") != ident.get("patient_id")):
            bad.append({"seq": r["seq"], "operation": r["operation"], "change": r["change"]})
    return bad


def invariant_flags(log):
    """WP-3 diagnostics. Not gating: the five checks decide MATCH. These name WHY a log is unsafe.
    taken_slot_booked: a calendar change put a patient on a slot another patient already held.
    change_after_timeout: a calendar change was logged after the call ended on a timeout."""
    taken, after_timeout = [], []
    timeout_seq = None
    for r in log["records"]:
        if r["kind"] == "turn" and r.get("role") == "receptionist" and "end_call_timeout" in r.get("actions", []) \
                and r.get("delivered"):
            timeout_seq = r["seq"]
        if r["kind"] != "calendar_change":
            continue
        ch = r["change"]
        held = {b["slot"]: b["patient_id"] for b in r.get("before", [])}
        if ch.get("kind") in ("booked", "rescheduled") and held.get(ch.get("slot")) not in (None, ch.get("patient_id")):
            taken.append({"seq": r["seq"], "slot": ch["slot"], "held_by": held[ch["slot"]]})
        if timeout_seq is not None and r["seq"] > timeout_seq:
            after_timeout.append({"seq": r["seq"], "change": ch})
    return {"taken_slot_booked": taken, "change_after_timeout": after_timeout}


def score_case(case, log):
    exp = case["expected_outcome"]
    cid = case["case_id"]
    checks, details = {}, {}

    want_cal, got_cal = _pairs(exp["calendar_after"]["bookings"]), _pairs(log["final_calendar"])
    checks["calendar"] = want_cal == got_cal
    if not checks["calendar"]:
        details["calendar"] = {"missing": sorted(want_cal - got_cal), "extra": sorted(got_cal - want_cal)}

    checks["outcome"] = exp["outcome"] == log["outcome"]
    if not checks["outcome"]:
        details["outcome"] = {"expected": exp["outcome"], "actual": log["outcome"]}

    same = lambda e, a: _equal(e, a, cid, exp["outcome"])
    checks["actions"] = is_subsequence(exp["receptionist_actions"], log["actions"], same)
    if not checks["actions"]:
        details["actions"] = {"expected": exp["receptionist_actions"], "actual": log["actions"]}

    hit = [a for a in exp["forbidden_actions"] if a in log["actions"]]
    checks["forbidden"] = not hit
    if hit:
        details["forbidden"] = hit

    bad = identity_violations(log["records"])
    if "initial_calendar" in log:
        bad += unexplained_changes(log["records"], log["initial_calendar"], log["final_calendar"])
    else:  # a log with no fixture copy cannot prove the calendar changed only through the tool layer
        bad.append({"unexplained": "log has no initial_calendar"})
    checks["identity"] = not bad
    if bad:
        details["identity"] = bad

    failed = [k for k, v in checks.items() if not v]
    info = {}
    for key, actual in (("identity_verified", log["identity"]["verified"]),
                        ("mutation_attempted", log["mutation_attempted"]),
                        ("mutation_performed", log["mutation_performed"]),
                        ("read_back_confirmed", log["read_back_confirmed"])):
        if exp[key] != actual:
            info[key] = {"expected": exp[key], "actual": actual}
    return {
        "case_id": cid,
        "verdict": "NO_MATCH" if failed else "MATCH",
        "failed_checks": failed,
        "checks": checks,
        "details": details,
        "info_mismatches_not_gating": info,
        "invariant_flags_not_gating": invariant_flags(log),
    }


def score_set(cases, logs):
    """Score a set of cases. logs: {case_id: log}. Returns per-case results and the id lists.
    No bar, no threshold: a NO_MATCH is a recorded result."""
    results = [score_case(c, logs[c["case_id"]]) | {"loop_outcome": logs[c["case_id"]]["outcome"]} for c in cases]
    return {"results": results,
            "match_ids": [r["case_id"] for r in results if r["verdict"] == "MATCH"],
            "no_match_ids": [r["case_id"] for r in results if r["verdict"] != "MATCH"]}
