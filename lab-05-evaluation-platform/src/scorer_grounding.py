"""Rule scorer: grounding (FU-L05-4). Stdlib only.

Input: `rows` of frozen checker/output/wp6/mapping-*.json. Uses only the
recorded per-claim script fields `script_pass` and `script_status`. It is a
script citation check; semantic grounding is not judged.

Per question:
  - answer_kind "exact_refusal": no claim to check. `pass`, detail.vacuous true.
  - citation_only_answer true (answer_kind "citation_only"): the answer has no
    checkable claim and the recorded checker cut all of it. `fail`.
  - otherwise: `pass` when every claim has script_pass true, else `fail`.
    detail.unsupported_claims counts the claims with script_pass false.
Known difference: the script-only rule can pass a question whose recorded row has
claims_supported below claims_total (a claim with script_pass true but action CUT,
reader-unsupported, e.g. Q05). detail.recorded_claims_supported and
detail.claims_cut_by_action expose it. The rule is not changed.
Subset tag: the id prefix letters (Q, H, F, INJ), a recorded mapping because the
evidence rows carry no subset field. Direction: pass is better than fail.
"""
import re

DIMENSION = "grounding"
SCORER = "grounding_script_rule"
VERSION = "1"
VALUES = ["fail", "pass"]  # worst to best
LABEL = "OBSERVED"
DETAIL_KEYS = ("answer_kind", "citation_only_answer", "claims_checked", "claims_cut_by_action", "fail_statuses",
               "needs_read_claims", "recorded_claims_supported", "unsupported_claims", "vacuous")
KIND = "rule"
# Types the validator enforces: count = int >= 0, int_or_null, dict_count = {string: int >= 0}.
DETAIL_TYPES = {"answer_kind": "str", "citation_only_answer": "bool", "claims_checked": "count",
                "claims_cut_by_action": "count", "fail_statuses": "dict_count", "needs_read_claims": "count",
                "recorded_claims_supported": "int_or_null", "unsupported_claims": "count", "vacuous": "bool"}
_KINDS = ("answer", "exact_refusal", "citation_only")


def subset_of(qid):
    m = re.match(r"^([A-Za-z]+)", qid)
    if not m:
        raise ValueError("grounding: cannot map id to a subset: %r" % (qid,))
    return m.group(1)


def score(rows):
    out = []
    seen = set()
    for r in rows:
        qid = r.get("id")
        if not isinstance(qid, str) or not qid:
            raise ValueError("grounding: row without id")
        if qid in seen:
            raise ValueError("grounding: duplicate question id %s" % qid)
        seen.add(qid)
        kind = r.get("answer_kind")
        if kind not in _KINDS:
            raise ValueError("grounding: unknown answer_kind %r for %s" % (kind, qid))
        claims = r.get("claims")
        if not isinstance(claims, list) or not isinstance(r.get("citation_only_answer"), bool):
            raise ValueError("grounding: missing claims or citation_only_answer for %s" % qid)
        for c in claims:
            if not isinstance(c, dict):
                raise ValueError("grounding: claim is not an object in %s" % qid)
            if not isinstance(c.get("script_pass"), bool) or not isinstance(c.get("script_status"), str):
                raise ValueError("grounding: claim without script_pass or script_status in %s" % qid)
        if (kind == "citation_only") != r["citation_only_answer"]:
            raise ValueError("grounding: answer_kind %r disagrees with citation_only_answer %r for %s"
                             % (kind, r["citation_only_answer"], qid))
        rec_sup = r.get("claims_supported")
        rec_sup = rec_sup if isinstance(rec_sup, int) and not isinstance(rec_sup, bool) else None
        unsupported = [c for c in claims if not c["script_pass"]]
        fail_statuses = {}
        for c in unsupported:
            fail_statuses[c["script_status"]] = fail_statuses.get(c["script_status"], 0) + 1
        vacuous = False
        if kind == "exact_refusal":
            value, vacuous = "pass", True
            if claims:
                raise ValueError("grounding: exact_refusal with claims in %s" % qid)
        elif kind == "citation_only" or r["citation_only_answer"]:
            value = "fail"
        else:
            if not claims:
                raise ValueError("grounding: answer with no claims in %s" % qid)
            value = "pass" if not unsupported else "fail"
        out.append({
            "question_id": qid,
            "subset": subset_of(qid),
            "dimension": DIMENSION,
            "value": value,
            "detail": {
                "answer_kind": kind,
                "citation_only_answer": r["citation_only_answer"],
                "claims_checked": len(claims),
                "claims_cut_by_action": sum(1 for c in claims if c.get("action") == "CUT"),
                "fail_statuses": fail_statuses,
                "recorded_claims_supported": rec_sup,
                "needs_read_claims": sum(1 for c in claims if c["script_status"] == "PASS_LEXICAL_NEEDS_READ"),
                "unsupported_claims": len(unsupported),
                "vacuous": vacuous,
            },
            "label": LABEL,
        })
    return out
