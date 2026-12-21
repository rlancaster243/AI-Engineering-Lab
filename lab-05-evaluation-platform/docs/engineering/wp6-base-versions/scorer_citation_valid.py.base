"""Rule scorer: citation_valid. Stdlib only.

Input: `rows` of frozen checker/output/wp6/mapping-*.json. Uses the recorded
per-claim fields `valid_citations`, `invalid_citations`, `has_invalid_citation`
and `mapping_status`. The frozen check validates each cited id against the
question's retrieved chunks and section header, and flags an unclosed
citation. So "exists in the evidence set" means that retrieved set (INFERRED).

Per question: `pass` when no claim has an invalid citation, else `fail`.
A question with no claim to check (exact refusal, citation-only answer) is a
vacuous `pass` (detail.vacuous true). For such a row `pass` means "no invalid
citation recorded", not "checked" (INFERRED). detail.unchecked_citations counts
the ids cited in units[].citations that no claim check covered. An uncited claim has no id to validate;
the grounding dimension covers it. Direction: pass is better than fail.
"""
import re

DIMENSION = "citation_valid"
SCORER = "citation_valid_rule"
VERSION = "1"
VALUES = ["fail", "pass"]  # worst to best
LABEL = "OBSERVED"
DETAIL_KEYS = ("citation_only_answer", "citations_checked", "claims_checked", "claims_with_invalid_citation",
               "invalid_reasons", "uncited_claims", "unchecked_citations", "vacuous")
KIND = "rule"
# Types the validator enforces: count = int >= 0, dict_count = {string: int >= 0}.
DETAIL_TYPES = {"citation_only_answer": "bool", "citations_checked": "count", "claims_checked": "count",
                "claims_with_invalid_citation": "count", "invalid_reasons": "dict_count",
                "uncited_claims": "count", "unchecked_citations": "count", "vacuous": "bool"}


def subset_of(qid):
    m = re.match(r"^([A-Za-z]+)", qid)
    if not m:
        raise ValueError("citation_valid: cannot map id to a subset: %r" % (qid,))
    return m.group(1)


def score(rows):
    out = []
    seen = set()
    for r in rows:
        qid = r.get("id")
        if not isinstance(qid, str) or not qid:
            raise ValueError("citation_valid: row without id")
        if qid in seen:
            raise ValueError("citation_valid: duplicate question id %s" % qid)
        seen.add(qid)
        claims = r.get("claims")
        if not isinstance(claims, list) or not isinstance(r.get("citation_only_answer"), bool):
            raise ValueError("citation_valid: missing claims or citation_only_answer for %s" % qid)
        bad = 0
        checked_ids = 0
        uncited = 0
        reasons = {}
        for c in claims:
            if not isinstance(c, dict):
                raise ValueError("citation_valid: claim is not an object in %s" % qid)
            inv, val, flag = c.get("invalid_citations"), c.get("valid_citations"), c.get("has_invalid_citation")
            if not isinstance(inv, list) or not isinstance(val, list) or not isinstance(flag, bool):
                raise ValueError("citation_valid: claim without citation fields in %s" % qid)
            if flag != bool(inv):
                raise ValueError("citation_valid: has_invalid_citation disagrees with invalid_citations in %s" % qid)
            checked_ids += len(inv) + len(val)
            if c.get("mapping_status") == "uncited":
                uncited += 1
            if flag:
                bad += 1
                for i in inv:
                    if not isinstance(i, dict) or not isinstance(i.get("reason"), str):
                        raise ValueError("citation_valid: invalid citation without reason in %s" % qid)
                    reasons[i["reason"]] = reasons.get(i["reason"], 0) + 1
        vacuous = not claims
        # Rows without claims (citation_only answers) cite ids in units[].citations that
        # no claim check covered. Counted, not validated.
        unchecked = 0
        if vacuous:
            units = r.get("units")
            for u in units if isinstance(units, list) else []:
                cites = u.get("citations") if isinstance(u, dict) else None
                unchecked += len(cites) if isinstance(cites, list) else 0
        out.append({
            "question_id": qid,
            "subset": subset_of(qid),
            "dimension": DIMENSION,
            "value": "fail" if bad else "pass",
            "detail": {
                "citation_only_answer": r["citation_only_answer"],
                "citations_checked": checked_ids,
                "claims_checked": len(claims),
                "claims_with_invalid_citation": bad,
                "invalid_reasons": reasons,
                "uncited_claims": uncited,
                "unchecked_citations": unchecked,
                "vacuous": vacuous,
            },
            "label": LABEL,
        })
    return out
