"""Rule scorer: retrieval_hit (pre-registration section 2 item 1). Stdlib only.

A row is `hit` when its recorded `gold_rank` is not null, `miss` when it is
null. The scorer uses the recorded field. It does not see the gold chunk ids
(outside the frozen set). Direction: hit is better than miss.
"""

DIMENSION = "retrieval_hit"
SCORER = "retrieval_hit_rule"
VERSION = "1"
VALUES = ["miss", "hit"]  # worst to best
LABEL = "OBSERVED"
KIND = "rule"
DETAIL_KEYS = ("gold_full_rank", "gold_rank", "gold_rank_display")
# Types the validator enforces: rank_or_null = null or int >= 1.
DETAIL_TYPES = {"gold_full_rank": "rank_or_null", "gold_rank": "rank_or_null", "gold_rank_display": "rank_or_null"}


def _is_rank(v):
    return v is None or (isinstance(v, int) and not isinstance(v, bool) and v >= 1)


def score(rows):
    """rows: list of dicts from rank.*.jsonl. Returns result rows (unsorted)."""
    out = []
    seen = set()
    for r in rows:
        for k in ("id", "subset", "gold_rank", "gold_full_rank", "gold_rank_display"):
            if k not in r:
                raise ValueError("retrieval_hit: row missing field %r: %r" % (k, r.get("id")))
        qid = r["id"]
        if not isinstance(qid, str) or not qid or not isinstance(r["subset"], str) or not r["subset"]:
            raise ValueError("retrieval_hit: bad id or subset in row %r" % (qid,))
        if qid in seen:
            raise ValueError("retrieval_hit: duplicate question id %s" % qid)
        seen.add(qid)
        for k in ("gold_rank", "gold_full_rank", "gold_rank_display"):
            if not _is_rank(r[k]):
                raise ValueError("retrieval_hit: %s is not null or a positive int for %s" % (k, qid))
        out.append({
            "question_id": qid,
            "subset": r["subset"],
            "dimension": DIMENSION,
            "value": "miss" if r["gold_rank"] is None else "hit",
            "detail": {
                "gold_rank": r["gold_rank"],
                "gold_full_rank": r["gold_full_rank"],
                "gold_rank_display": r["gold_rank_display"],
            },
            "label": LABEL,
        })
    return out
