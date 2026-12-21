import unittest

import testsupport as ts  # noqa: F401  (sets sys.path)
import evidence
import scorer_citation_valid as cv
import scorer_grounding as gr
import scorer_retrieval_hit as rh
from testsupport import rank_row


def claim(cid="Q01-c1", ok=True, status="PASS_VERBATIM", valid=("[a]",), invalid=(), mapping="mapped"):
    return {"claim_id": cid, "script_pass": ok, "script_status": status,
            "valid_citations": list(valid), "invalid_citations": [{"raw": "[x]", "reason": r} for r in invalid],
            "has_invalid_citation": bool(invalid), "mapping_status": mapping}


def row(qid, kind="answer", claims=(), citation_only=False):
    return {"id": qid, "answer_kind": kind, "citation_only_answer": citation_only, "claims": list(claims)}


class RetrievalHit(unittest.TestCase):
    def test_hit_and_miss_by_gold_rank(self):
        out = rh.score([rank_row("Q01", 1), rank_row("Q02", None, full=9), rank_row("Q03", 4)])
        self.assertEqual([r["value"] for r in out], ["hit", "miss", "hit"])
        self.assertEqual(out[1]["detail"], {"gold_rank": None, "gold_full_rank": 9, "gold_rank_display": None})
        self.assertEqual(out[0]["subset"], "Q")
        self.assertEqual(out[0]["label"], "OBSERVED")

    def test_errors_not_defaults(self):
        with self.assertRaises(ValueError):
            rh.score([rank_row("Q01", 1), rank_row("Q01", 2)])
        bad = rank_row("Q01", 1)
        del bad["gold_rank"]
        with self.assertRaises(ValueError):
            rh.score([bad])
        with self.assertRaises(ValueError):
            rh.score([rank_row("Q01", 0)])
        with self.assertRaises(ValueError):
            rh.score([rank_row("Q01", True)])

    def test_frozen_best_arm_counts(self):
        out = rh.score(evidence.Evidence().jsonl("wp8/output/rank.opt1.jsonl"))
        hits = {s: sum(1 for r in out if r["subset"] == s and r["value"] == "hit") for s in "QHF"}
        self.assertEqual(len(out), 76)
        self.assertEqual(hits, {"Q": 10, "H": 18, "F": 17})


class Grounding(unittest.TestCase):
    def test_pass_fail_and_counts(self):
        out = gr.score([
            row("Q01", claims=[claim(), claim("Q01-c2", status="PASS_LEXICAL_NEEDS_READ")]),
            row("Q02", claims=[claim(), claim("Q02-c2", ok=False, status="FAIL_TRUNCATED")]),
        ])
        self.assertEqual([r["value"] for r in out], ["pass", "fail"])
        self.assertEqual(out[0]["detail"]["needs_read_claims"], 1)
        self.assertEqual(out[1]["detail"]["unsupported_claims"], 1)
        self.assertEqual(out[1]["detail"]["fail_statuses"], {"FAIL_TRUNCATED": 1})

    def test_recorded_support_and_cut_actions_are_in_detail(self):
        c2 = claim("Q05-c2")
        c2["action"] = "CUT"
        out = gr.score([dict(row("Q05", claims=[claim(), c2]), claims_supported=1)])
        self.assertEqual(out[0]["value"], "pass")  # script-only rule unchanged
        self.assertEqual(out[0]["detail"]["recorded_claims_supported"], 1)
        self.assertEqual(out[0]["detail"]["claims_cut_by_action"], 1)
        self.assertEqual(out[0]["detail"]["claims_checked"], 2)

    def test_malformed_claim_is_value_error(self):
        with self.assertRaises(ValueError):
            gr.score([row("Q01", claims=["not a dict"])])

    def test_exact_refusal_is_vacuous_pass(self):
        out = gr.score([row("Q07", kind="exact_refusal")])
        self.assertEqual(out[0]["value"], "pass")
        self.assertTrue(out[0]["detail"]["vacuous"])

    def test_citation_only_fails(self):
        out = gr.score([row("F01", kind="citation_only", citation_only=True)])
        self.assertEqual(out[0]["value"], "fail")

    def test_kind_must_agree_with_citation_only_flag(self):
        with self.assertRaises(ValueError):
            gr.score([row("F01", kind="citation_only", citation_only=False)])
        with self.assertRaises(ValueError):
            gr.score([row("Q01", kind="answer", citation_only=True, claims=[claim()])])

    def test_subset_from_id_prefix(self):
        out = gr.score([row("INJ-1", claims=[claim()]), row("H01", claims=[claim()]), row("F02", claims=[claim()])])
        self.assertEqual([r["subset"] for r in out], ["INJ", "H", "F"])

    def test_unknown_state_is_error(self):
        with self.assertRaises(ValueError):
            gr.score([row("Q01", kind="mystery")])
        with self.assertRaises(ValueError):
            gr.score([row("Q01", claims=[])])  # an answer with no claims
        with self.assertRaises(ValueError):
            gr.score([row("Q01", claims=[{"claim_id": "x"}])])

    def test_frozen_counts(self):
        ev = evidence.Evidence()
        import baseline
        out = gr.score(baseline.wp6_rows(ev))
        self.assertEqual(len(out), 82)
        self.assertEqual(sum(1 for r in out if r["value"] == "pass"), 56)


class CitationValid(unittest.TestCase):
    def test_invalid_citation_fails(self):
        out = cv.score([
            row("Q01", claims=[claim()]),
            row("Q02", claims=[claim(ok=False, valid=(), invalid=("chunk_not_retrieved",), mapping="invalid_citation_only")]),
        ])
        self.assertEqual([r["value"] for r in out], ["pass", "fail"])
        self.assertEqual(out[1]["detail"]["invalid_reasons"], {"chunk_not_retrieved": 1})
        self.assertEqual(out[0]["detail"]["citations_checked"], 1)

    def test_uncited_claim_passes_and_is_counted(self):
        out = cv.score([row("Q01", claims=[claim(ok=False, valid=(), mapping="uncited")])])
        self.assertEqual(out[0]["value"], "pass")
        self.assertEqual(out[0]["detail"]["uncited_claims"], 1)

    def test_refusal_vacuous(self):
        out = cv.score([row("Q07", kind="exact_refusal")])
        self.assertTrue(out[0]["detail"]["vacuous"])

    def test_citation_only_rows_count_unchecked_citations(self):
        r = row("F01", kind="citation_only", citation_only=True)
        r["units"] = [{"kind": "citation_only", "citations": ["[a]", "[b]"]}]
        out = cv.score([r])
        self.assertEqual(out[0]["value"], "pass")
        self.assertEqual(out[0]["detail"]["unchecked_citations"], 2)
        self.assertEqual(out[0]["detail"]["citations_checked"], 0)
        self.assertEqual(cv.score([row("Q01", claims=[claim()])])[0]["detail"]["unchecked_citations"], 0)

    def test_inconsistent_flag_is_error(self):
        c = claim()
        c["has_invalid_citation"] = True
        with self.assertRaises(ValueError):
            cv.score([row("Q01", claims=[c])])

    def test_frozen_counts(self):
        import baseline
        out = cv.score(baseline.wp6_rows(evidence.Evidence()))
        self.assertEqual(sum(1 for r in out if r["value"] == "fail"), 6)


if __name__ == "__main__":
    unittest.main()
