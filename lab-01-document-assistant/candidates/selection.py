#!/usr/bin/env python3
"""WP-4c step-4 candidate selection (pre-registration section 4).

Standard library only.

``select_winner(tally)`` takes a mapping from candidate code (one of
``a``, ``b``, ``c``, ``d1``, ``d2``) to::

    {
        "status": "RAN" | "NOT_RUN",
        "hits": int,                     # for a RAN candidate
        "ranks": [gold_rank or None],    # one entry per seen-set question;
                                         # gold_rank is 1..4 or None
    }

NOT_RUN candidates are excluded from selection.  MRR@4 is computed exactly
with ``fractions.Fraction`` from the ranks (the average of 1/rank over the
questions, 0 for a miss).  The winner is chosen by pre-registration section 4:

1. most hits at k = 4;
2. tie: strictly higher exact MRR@4;
3. tie: fixed order a, b, c, d1, d2 (the simpler candidate wins).

The baseline (``a``) wins unless another candidate has strictly more hits,
or at equal hits strictly higher exact MRR@4.  The returned dict is::

    {
        "winner": code,
        "rule": "hits" | "mrr" | "order" | "baseline",
        "table": [
            {
                "candidate": code,
                "status": status,
                "hits": int or None,
                "mrr": 9-significant-digit float or None,
                "mrr_fraction": exact fraction string or None,
            },
            ...
        ],
    }

Rule meanings:
- ``baseline``: the winner is ``a`` (the baseline wins unless strictly beaten);
- ``hits``: a non-baseline winner had strictly more hits than every rival;
- ``mrr``: a non-baseline winner tied on hits and had strictly higher MRR@4;
- ``order``: a non-baseline winner tied on hits and MRR@4 and was earlier in
  the fixed order a, b, c, d1, d2.

Rows in ``table`` are emitted in the fixed candidate order for every code
present in ``tally``; NOT_RUN rows keep their status with ``hits``,
``mrr`` and ``mrr_fraction`` set to ``None``.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

CANDIDATE_ORDER = ("a", "b", "c", "d1", "d2")
VALID_STATUSES = ("RAN", "NOT_RUN")


class SelectionError(ValueError):
    """Invalid selection input."""


def _exact_mrr(ranks: Any, code: str) -> Fraction:
    """Return exact MRR@4 from a list of gold ranks (1..4 or None)."""
    if not isinstance(ranks, list):
        raise SelectionError(
            f"candidate {code!r}: ranks must be a list, got {type(ranks).__name__}"
        )
    total = Fraction(0, 1)
    for index, rank in enumerate(ranks):
        if rank is None:
            continue
        if isinstance(rank, bool) or not isinstance(rank, int):
            raise SelectionError(
                f"candidate {code!r}: ranks[{index}] must be an int 1..4 or "
                f"None, got {rank!r}"
            )
        if rank < 1 or rank > 4:
            raise SelectionError(
                f"candidate {code!r}: ranks[{index}]={rank} is outside 1..4"
            )
        total += Fraction(1, rank)
    if not ranks:
        return Fraction(0, 1)
    return total / len(ranks)


def _round9(value: Fraction) -> float:
    """Return the 9-significant-digit float of a Fraction."""
    return float(f"{float(value):.9g}")


def select_winner(tally: dict[str, dict]) -> dict:
    """Select the WP-4c winner from per-candidate seen-set tallies.

    Raises ``SelectionError`` for malformed input or when no candidate ran.
    """
    if not isinstance(tally, dict):
        raise SelectionError(
            f"tally must be a mapping, got {type(tally).__name__}"
        )
    unknown = sorted(set(tally) - set(CANDIDATE_ORDER))
    if unknown:
        raise SelectionError(
            f"unknown candidate code(s) in tally: {', '.join(map(str, unknown))}"
        )
    if not tally:
        raise SelectionError("tally is empty")

    rows: list[dict] = []
    entries: dict[str, dict] = {}
    for code in CANDIDATE_ORDER:
        if code not in tally:
            continue
        raw = tally[code]
        if not isinstance(raw, dict):
            raise SelectionError(
                f"candidate {code!r}: entry must be a mapping, got "
                f"{type(raw).__name__}"
            )
        status = raw.get("status")
        if status not in VALID_STATUSES:
            raise SelectionError(
                f"candidate {code!r}: status must be one of "
                f"{VALID_STATUSES}, got {status!r}"
            )
        if status == "NOT_RUN":
            rows.append(
                {
                    "candidate": code,
                    "status": status,
                    "hits": None,
                    "mrr": None,
                    "mrr_fraction": None,
                }
            )
            entries[code] = {"status": status}
            continue

        hits = raw.get("hits")
        if isinstance(hits, bool) or not isinstance(hits, int) or hits < 0:
            raise SelectionError(
                f"candidate {code!r}: hits must be a non-negative int (not "
                f"bool), got {hits!r}"
            )
        mrr = _exact_mrr(raw.get("ranks"), code)
        rows.append(
            {
                "candidate": code,
                "status": status,
                "hits": hits,
                "mrr": _round9(mrr),
                "mrr_fraction": str(mrr),
            }
        )
        entries[code] = {"status": status, "hits": hits, "mrr": mrr}

    ran = [code for code in CANDIDATE_ORDER if entries.get(code, {}).get("status") == "RAN"]
    if not ran:
        raise SelectionError("no candidate has status RAN; cannot select a winner")

    best_hits = max(entries[code]["hits"] for code in ran)
    top_hits = [code for code in ran if entries[code]["hits"] == best_hits]
    best_mrr = max(entries[code]["mrr"] for code in top_hits)
    top_mrr = [code for code in top_hits if entries[code]["mrr"] == best_mrr]
    # ``ran`` is already in the fixed order a, b, c, d1, d2.
    winner = top_mrr[0]

    if winner == "a":
        rule = "baseline"
    elif len(top_hits) == 1:
        rule = "hits"
    elif len(top_mrr) == 1:
        rule = "mrr"
    else:
        rule = "order"

    return {"winner": winner, "rule": rule, "table": rows}
