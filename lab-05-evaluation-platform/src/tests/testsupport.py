"""Shared helpers for the WP-2 tests (stdlib only)."""
import hashlib
import os
import sys

TESTS = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(TESTS)
LAB = os.path.dirname(SRC)
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import baseline  # noqa: E402
import diff  # noqa: E402
import evidence  # noqa: E402
import records  # noqa: E402
import scorer_retrieval_hit  # noqa: E402


def make_frozen(root, files):
    """Write a tiny frozen root: files {rel: bytes} plus a matching MANIFEST.sha256."""
    lines = []
    for rel, data in sorted(files.items()):
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        lines.append("%s  %s\tlab-01-document-assistant/%s" % (hashlib.sha256(data).hexdigest(), rel, rel))
    with open(os.path.join(root, "MANIFEST.sha256"), "w", encoding="utf-8", newline="") as f:
        f.write("\n".join(lines) + "\n")


def rank_row(qid, gold_rank, subset="Q", full=None):
    return {"id": qid, "subset": subset, "gold_rank": gold_rank,
            "gold_full_rank": full if full is not None else gold_rank, "gold_rank_display": gold_rank}


def small_run(root, run_id, ranks):
    """Build a retrieval-only run record over a tiny fake evidence root. ranks: {qid: gold_rank}."""
    rows = [rank_row(q, g) for q, g in sorted(ranks.items())]
    data = ("\n".join(__import__("json").dumps(r) for r in rows) + "\n").encode()
    make_frozen(root, {"rank.jsonl": data})
    ev = evidence.Evidence(root)
    scored = {"retrieval_hit": scorer_retrieval_hit.score(ev.jsonl("rank.jsonl"))}
    return records.build_run_record(run_id, "test subject", scored, ev, ["rank.jsonl"], 0)


def encode(rec):
    return records.canonical_bytes(rec)
