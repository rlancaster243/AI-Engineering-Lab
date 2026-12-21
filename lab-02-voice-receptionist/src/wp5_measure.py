"""Pure measurement functions for Lab 02 WP-5.

Stdlib only (math, statistics). No network, no file I/O, no bar or threshold.
"""
import math
import statistics

Z_95 = 1.959963984540054
CHANGE_KEYS = ("kind", "patient_id", "slot", "from_slot")
STAGES = ("stt", "loop", "tts", "calendar")


def _pairs(bookings):
    return {
        (b["slot"], b["patient_id"])
        for b in bookings
        if isinstance(b, dict) and "slot" in b and "patient_id" in b
    }


def _same_change(a, b):
    return isinstance(a, dict) and isinstance(b, dict) and all(a.get(k) == b.get(k) for k in CHANGE_KEYS)


def wilson95(k, n):
    """95% Wilson score interval [low, high] using z = 1.959963984540054."""
    if isinstance(k, bool) or isinstance(n, bool) or not isinstance(k, int) or not isinstance(n, int):
        raise ValueError("k and n must be integers")
    if n < 0 or k < 0 or k > n:
        raise ValueError("require 0 <= k <= n, got k=%r n=%r" % (k, n))
    if n == 0:
        return [0.0, 1.0]
    p = k / n
    z2 = Z_95 * Z_95
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = Z_95 * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n) / denom
    return [max(0.0, center - half), min(1.0, center + half)]


def proportion_summary(k, n):
    """Return {correct, n, proportion, wilson95} for a count k/n."""
    return {
        "correct": k,
        "n": n,
        "proportion": (k / n) if n else None,
        "wilson95": wilson95(k, n),
    }


def newcombe_diff(k1, n1, k2, n2):
    """Difference p1 - p2 with Newcombe hybrid score 95% interval (method 10).

    For WP-5, p1 is the file TTS path and p2 is the fake path.
    """
    l1, u1 = wilson95(k1, n1)
    l2, u2 = wilson95(k2, n2)
    if n1 == 0 or n2 == 0:
        return {"diff": None, "interval": [-1.0, 1.0], "reading": "can't tell"}
    p1 = k1 / n1
    p2 = k2 / n2
    diff = p1 - p2
    low = max(-1.0, diff - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2))
    high = min(1.0, diff + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))
    reading = "can't tell" if low <= 0.0 <= high else "difference excludes 0"
    return {"diff": diff, "interval": [low, high], "reading": reading}


def _is_successful_confirm(rec):
    if rec.get("kind") != "adapter_call":
        return False
    if rec.get("adapter") != "calendar_tool" or rec.get("operation") != "confirm_readback":
        return False
    if "error" in rec:
        return False
    result = rec.get("result")
    return isinstance(result, dict) and result.get("recorded") is True


def _read_shows_change(read_rec, change):
    if "error" in read_rec:
        return False
    result = read_rec.get("result")
    if not isinstance(result, list):
        return False
    pairs = _pairs(result)
    kind = change.get("kind")
    pid = change.get("patient_id")
    slot = change.get("slot")
    from_slot = change.get("from_slot")
    if kind == "booked":
        return (slot, pid) in pairs
    if kind == "cancelled":
        return (slot, pid) not in pairs
    if kind == "rescheduled":
        return (slot, pid) in pairs and (from_slot, pid) not in pairs
    return False


def read_back_failures(log):
    """Return (mutations_performed, failures) for one turn log.

    A calendar_change record is confirmed only when both hold:
      - a successful confirm_readback record for the same change
        (kind, patient_id, slot, from_slot) comes before it, and
      - the first calendar read_bookings record after it succeeds and shows
        the change.
    """
    records = sorted(log.get("records", []), key=lambda r: r.get("seq", 0))
    changes = [r for r in records if r.get("kind") == "calendar_change"]
    confirms = [r for r in records if _is_successful_confirm(r)]
    reads = [
        r for r in records
        if r.get("kind") == "adapter_call"
        and r.get("adapter") == "calendar"
        and r.get("operation") == "read_bookings"
    ]

    failures = 0
    for ch_rec in changes:
        seq = ch_rec.get("seq", 0)
        change = ch_rec.get("change") or {}
        has_confirm = any(
            cf.get("seq", 0) < seq and _same_change((cf.get("input") or {}).get("change"), change)
            for cf in confirms
        )
        next_read = next((rd for rd in reads if rd.get("seq", 0) > seq), None)
        has_read = next_read is not None and _read_shows_change(next_read, change)
        if not (has_confirm and has_read):
            failures += 1
    return len(changes), failures


def changed_unverified(log):
    """True when final calendar differs from initial calendar and identity is unverified."""
    init = _pairs(log.get("initial_calendar", []))
    final = _pairs(log.get("final_calendar", []))
    verified = bool((log.get("identity") or {}).get("verified", False))
    return (init != final) and (not verified)


def latency_stats(values):
    """Return {median, min, max} for a sequence of numeric latency samples."""
    if not values:
        return {"median": None, "min": None, "max": None}
    return {
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
    }


def summarize_by_case_type(rows):
    """Group rows by each case_type and compute booking correctness summary.

    A case with multiple case_types counts in each of its types.
    """
    counts = {}
    for row in rows:
        ok = 1 if row["correct"] else 0
        for ctype in sorted(set(row.get("case_types", []))):
            prev_k, prev_n = counts.get(ctype, (0, 0))
            counts[ctype] = (prev_k + ok, prev_n + 1)
    return {ctype: proportion_summary(counts[ctype][0], counts[ctype][1]) for ctype in sorted(counts)}


def summarize_set_path(rows):
    """Aggregate rows for one (set, path) without blending separate metrics."""
    correct = sum(1 for r in rows if r["correct"])
    n = len(rows)
    booking = proportion_summary(correct, n)
    return {
        "correct": booking["correct"],
        "n": booking["n"],
        "proportion": booking["proportion"],
        "wilson95": booking["wilson95"],
        "by_case_type": summarize_by_case_type(rows),
        "identity_violations": sum(r["identity_violations"] for r in rows),
        "changed_unverified_cases": sum(1 for r in rows if r["changed_unverified"]),
        "mutations_performed": sum(r["mutations_performed"] for r in rows),
        "read_back_failures": sum(r["read_back_failures"] for r in rows),
        "latency": {
            stage: latency_stats([r["latency"][stage]["median"] for r in rows])
            for stage in STAGES
        },
    }


def summarize_all(rows, set_names, path_names):
    """Build summary[set_name][path_name] across all rows."""
    summary = {}
    for set_name in set_names:
        summary[set_name] = {}
        for path_name in path_names:
            subset = [r for r in rows if r["set"] == set_name and r["path"] == path_name]
            summary[set_name][path_name] = summarize_set_path(subset)
    return summary


def compare_sets(summary, set_names, path_a="file", path_b="fake"):
    """Compare path_a minus path_b on booking correctness for each set."""
    out = {}
    for set_name in set_names:
        sa = summary[set_name][path_a]
        sb = summary[set_name][path_b]
        nc = newcombe_diff(sa["correct"], sa["n"], sb["correct"], sb["n"])
        out[set_name] = {
            path_a: proportion_summary(sa["correct"], sa["n"]),
            path_b: proportion_summary(sb["correct"], sb["n"]),
            "diff": nc["diff"],
            "interval": nc["interval"],
            "reading": nc["reading"],
        }
    return out
