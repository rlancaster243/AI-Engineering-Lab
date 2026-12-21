"""Partial rule scorer: abstain_correct for Q01..Q20 only (WP-6 L05-2). Stdlib only.

Contract: abstain_correct is `pass` when the system abstains on an unanswerable question and
answers an answerable one, else `fail`. One result per question. No blended score.

Flag source (frozen, hash-checked through evidence.Evidence):
  docs/engineering/returns/evidence/harness-output.txt line 23,
  "PASS answerable flags: Q01..Q16 true, Q17..Q20 false".
Answer source (frozen, hash-checked through evidence.Evidence):
  checker/output/wp6/mapping-generate.json, rows with id Q01..Q20, field answer_kind.
  `exact_refusal` means the system abstained. `answer` and `citation_only` mean it answered.

PARTIAL: only Q01..Q20 of one recorded system run. The H and F questions have no frozen
answerable flag. The full-suite abstain_correct stays OPEN. This module is not registered in
dimensions.py, so no WP-2 record and no validator declaration changes. It reports no blended
score and writes no judged row.
"""
import re

DIMENSION = "abstain_correct"
SCORER = "abstain_correct_partial_q01_q20"
VERSION = "1"
VALUES = ["fail", "pass"]  # worst to best
LABEL = "OBSERVED"
KIND = "rule"
SCOPE = "partial: Q01..Q20 only; full-suite abstain_correct stays OPEN"
FLAG_PATH = "docs/engineering/returns/evidence/harness-output.txt"
FLAG_LINE = 23
ANSWER_PATH = "checker/output/wp6/mapping-generate.json"
QUESTIONS = ["Q%02d" % i for i in range(1, 21)]
_FLAG_RE = re.compile(r"^PASS answerable flags: Q01\.\.Q(\d\d) true, Q(\d\d)\.\.Q(\d\d) false$")
_ABSTAIN = ("exact_refusal",)
_ANSWER = ("answer", "citation_only")


def parse_flags(text):
    """{question id: answerable bool} for Q01..Q20 from line 23 of harness-output.txt."""
    lines = text.split("\n")
    if len(lines) < FLAG_LINE:
        raise ValueError("abstain_correct: flag file has fewer than %d lines" % FLAG_LINE)
    m = _FLAG_RE.match(lines[FLAG_LINE - 1].rstrip("\r"))
    if not m:
        raise ValueError("abstain_correct: line %d is not the answerable-flags line" % FLAG_LINE)
    last_true, first_false, last_false = (int(x) for x in m.groups())
    if first_false != last_true + 1 or last_false != 20:
        raise ValueError("abstain_correct: answerable-flags line does not cover Q01..Q20")
    return {q: int(q[1:]) <= last_true for q in QUESTIONS}


def score(flags, rows):
    """flags: {qid: answerable bool}. rows: the mapping-generate rows. One result per question."""
    by_id = {}
    for r in rows:
        qid = r.get("id") if isinstance(r, dict) else None
        if qid in flags:
            if qid in by_id:
                raise ValueError("abstain_correct: duplicate question id %s" % qid)
            by_id[qid] = r
    out = []
    for qid in sorted(flags):
        r = by_id.get(qid)
        if r is None:
            raise ValueError("abstain_correct: no recorded system answer for %s" % qid)
        kind = r.get("answer_kind")
        if kind not in _ABSTAIN + _ANSWER:
            raise ValueError("abstain_correct: unknown answer_kind %r for %s" % (kind, qid))
        abstained = kind in _ABSTAIN
        answerable = flags[qid]
        out.append({
            "question_id": qid,
            "subset": "Q",
            "dimension": DIMENSION,
            "value": "pass" if abstained != answerable else "fail",
            "detail": {"answerable": answerable, "answer_kind": kind, "abstained": abstained},
            "label": LABEL,
        })
    return out


def run(evidence):
    """Score Q01..Q20 from frozen evidence (an evidence.Evidence). Returns a dict with the
    per-question results, the counts, and the sources. No blended score."""
    flags = parse_flags(evidence.read(FLAG_PATH).decode("utf-8"))
    rows = evidence.json(ANSWER_PATH)["rows"]
    results = score(flags, rows)
    counts = {v: sum(1 for r in results if r["value"] == v) for v in VALUES}
    counts["n"] = len(results)
    return {
        "dimension": DIMENSION,
        "scope": SCOPE,
        "flag_source": "frozen/lab-01/%s line %d (sha256 %s)" % (FLAG_PATH, FLAG_LINE, evidence.sha_of(FLAG_PATH)),
        "answer_source": "frozen/lab-01/%s rows Q01..Q20 field answer_kind (sha256 %s)" % (ANSWER_PATH, evidence.sha_of(ANSWER_PATH)),
        "counts": counts,
        "results": results,
        "full_suite": "OPEN",
    }
