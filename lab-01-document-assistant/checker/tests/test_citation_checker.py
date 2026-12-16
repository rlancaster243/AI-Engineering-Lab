"""Unit tests for WP-6 citation_checker (stdlib unittest).

Covers all 13 pre-registered F unit tests plus validation, attachment, overlap,
DEV-10 fields, truncation, cut rule, judged agreement, and can-fail fixtures.
Never opens WP-5 answers files.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

CHECKER_DIR = Path(__file__).resolve().parent.parent
if str(CHECKER_DIR) not in sys.path:
    sys.path.insert(0, str(CHECKER_DIR))

import citation_checker as cc  # noqa: E402

STORE_PATH = CHECKER_DIR.parent / "store" / "output" / "pg43-chapters-1-5.store" / "records.jsonl"
FIXTURES_PATH = CHECKER_DIR / "fixtures" / "canfail-cases.json"


class TestSentenceSplitter(unittest.TestCase):
    """Section 1.3 planned unit test cases 1-11."""

    def test_split_case_01(self) -> None:
        text = "\u201cWell,\u201d said Mr. Enfield, \u201cI can\u2019t see what harm it would do. It was a man of the name of Hyde.\u201d"
        self.assertEqual(cc.split_sentences(text), [text])

    def test_split_case_02(self) -> None:
        text = "Mr. Hyde answered coolly enough: \u201cThat is my name. What do you want?\u201d"
        self.assertEqual(cc.split_sentences(text), [text])

    def test_split_case_03(self) -> None:
        text = "\u201cHow did you know me?\u201d he asked."
        self.assertEqual(cc.split_sentences(text), [text])

    def test_split_case_04(self) -> None:
        text = "\u201cWhat!\u201d he thought. \u201cHenry Jekyll forge for a murderer!\u201d And his blood ran cold in his veins."
        self.assertEqual(
            cc.split_sentences(text),
            [
                "\u201cWhat!\u201d he thought.",
                "\u201cHenry Jekyll forge for a murderer!\u201d",
                "And his blood ran cold in his veins.",
            ],
        )

    def test_split_case_05(self) -> None:
        text = "\u201cNow I shall know you again,\u201d said Mr. Utterson. \u201cIt may be useful.\u201d"
        self.assertEqual(
            cc.split_sentences(text),
            [
                "\u201cNow I shall know you again,\u201d said Mr. Utterson.",
                "\u201cIt may be useful.\u201d",
            ],
        )

    def test_split_case_06(self) -> None:
        text = "\u201cIs that from Dr. Jekyll, sir?\u201d inquired the clerk. \u201cI thought I knew the writing. Anything private, Mr. Utterson?\u201d"
        self.assertEqual(
            cc.split_sentences(text),
            [
                "\u201cIs that from Dr. Jekyll, sir?\u201d inquired the clerk.",
                "\u201cI thought I knew the writing. Anything private, Mr. Utterson?\u201d",
            ],
        )

    def test_split_case_07(self) -> None:
        text = (
            'Dr. Jekyll asks Mr. Utterson to promise that he will "bear with him and get his rights for him." '
            "This promise would be a weight off Dr. Jekyll's mind "
            "[pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:014]."
        )
        self.assertEqual(
            cc.split_sentences(text),
            [
                'Dr. Jekyll asks Mr. Utterson to promise that he will "bear with him and get his rights for him."',
                "This promise would be a weight off Dr. Jekyll's mind "
                "[pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:014].",
            ],
        )

    def test_split_case_08(self) -> None:
        text = (
            'Mr. Utterson asks Dr. Jekyll to "make a clean breast of this in confidence". '
            'Utterson says he can "get you out of it". '
            "[pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:010]"
        )
        self.assertEqual(
            cc.split_sentences(text),
            [
                'Mr. Utterson asks Dr. Jekyll to "make a clean breast of this in confidence".',
                'Utterson says he can "get you out of it". '
                "[pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:010]",
            ],
        )

    def test_split_case_09(self) -> None:
        text = "The sleeper recalled, and lo! there would stand by his side a figure."
        self.assertEqual(cc.split_sentences(text), [text])

    def test_split_case_10(self) -> None:
        text = "Dr. A. Smith met Mrs. Jones at St. Paul's."
        self.assertEqual(cc.split_sentences(text), [text])

    def test_split_case_11(self) -> None:
        text = (
            "\u201cCommon friends,\u201d echoed Mr. Hyde, a little hoarsely. "
            "\u201cWho are they?\u201d [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:032]"
        )
        self.assertEqual(
            cc.split_sentences(text),
            [
                "\u201cCommon friends,\u201d echoed Mr. Hyde, a little hoarsely.",
                "\u201cWho are they?\u201d [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:032]",
            ],
        )


class TestValidationOverlapAndMapping(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = cc.load_store(STORE_PATH)
        cls.p01_002 = cls.store["pg43-chapters-1-5:01:002"]
        cls.q02_passages = [
            {"id": "pg43-chapters-1-5:01:002", "rank": 1},
            {"id": "pg43-chapters-1-5:02:001", "rank": 2},
            {"id": "pg43-chapters-1-5:02:018", "rank": 3},
            {"id": "pg43-chapters-1-5:02:004", "rank": 4},
        ]
        cls.cit_01_002 = "[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]"

    def test_closed_refusal_list_and_whole_sentence_match(self) -> None:
        self.assertEqual(len(cc.REFUSAL_PHRASES), 21)
        self.assertIn("not in the documents", cc.REFUSAL_PHRASES)
        self.assertIn("the rest is not in the documents", cc.REFUSAL_PHRASES)
        # Whole-sentence exact match is refusal_phrase_sentence; containing phrase is claim.
        ans = (
            f"{self.cit_01_002} Mr. Richard Enfield was a distant kinsman. "
            "The rest is not in the documents.\n\n"
            "The documents do not mention whether he carried a cane."
        )
        units = cc.parse_answer(ans, "Who was he?")
        kinds = [u["kind"] for u in units]
        self.assertEqual(kinds, ["claim", "refusal_phrase_sentence", "claim"])

    def test_stopwords_and_overlap(self) -> None:
        self.assertEqual(len(cc.STOPWORDS), 128)
        low_claim = "Dr. Jekyll purchased a chemical laboratory from a surgeon\u2019s heirs."
        self.assertEqual(
            cc.content_tokens(low_claim),
            {"dr", "jekyll", "purchased", "chemical", "laboratory", "surgeon", "heirs"},
        )
        self.assertAlmostEqual(cc.content_overlap(low_claim, self.p01_002["text"]), 0.0, places=6)

        para_claim = (
            "Utterson and his relative Richard Enfield valued their weekly "
            "Sunday excursions above business and pleasure."
        )
        self.assertEqual(len(cc.content_tokens(para_claim)), 10)
        self.assertAlmostEqual(cc.content_overlap(para_claim, self.p01_002["text"]), 7 / 10, places=6)
        self.assertEqual(cc.content_overlap("the and of", self.p01_002["text"]), 0.0)

    def test_validation_reason_codes(self) -> None:
        retrieved = {"pg43-chapters-1-5:01:002"}
        self.assertEqual(cc.validate_citation("[pg43-chapters-1-5 | STORY", self.store, retrieved)[0], "unclosed")
        self.assertEqual(cc.validate_citation("[only | two]", self.store, retrieved)[0], "malformed")
        self.assertEqual(
            cc.validate_citation("[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:99:999]", self.store, retrieved)[0],
            "chunk_not_in_store",
        )
        self.assertEqual(
            cc.validate_citation("[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001]", self.store, retrieved)[0],
            "chunk_not_retrieved",
        )
        self.assertEqual(
            cc.validate_citation("[wrong-source | STORY OF THE DOOR | pg43-chapters-1-5:01:002]", self.store, retrieved)[0],
            "source_mismatch",
        )
        self.assertEqual(
            cc.validate_citation("[pg43-chapters-1-5 | WRONG SECTION | pg43-chapters-1-5:01:002]", self.store, retrieved)[0],
            "section_mismatch",
        )
        reason, rec = cc.validate_citation(self.cit_01_002, self.store, retrieved)
        self.assertEqual(reason, "valid")
        self.assertIsNotNone(rec)
        self.assertEqual(rec["id"], "pg43-chapters-1-5:01:002")

    def test_attachment_rules_and_dedup(self) -> None:
        c1 = self.cit_01_002
        c2 = "[pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:001]"
        # Block-header with 1 blank line applies to paragraph 1, does not carry to paragraph 2.
        ans_block = f"{c1}\n\nFirst claim here. Second claim here {c2} {c1}.\n\nThird claim uncited."
        units = cc.parse_answer(ans_block, "")
        self.assertEqual([u["citations"] for u in units], [[c1], [c1, c2], []])
        # Inline leading citation attaches to every claim in its paragraph only.
        ans_lead = f"{c1} Alpha claim. Beta claim.\n\nGamma uncited."
        u_lead = cc.parse_answer(ans_lead, "")
        self.assertEqual([u["citations"] for u in u_lead], [[c1], [c1], []])
        # Sentence-trailing does not retroactively attach to earlier sentences.
        ans_trail = f"Earlier uncited sentence. Later cited sentence {c1}."
        u_trail = cc.parse_answer(ans_trail, "")
        self.assertEqual([u["citations"] for u in u_trail], [[], [c1]])

    def test_dev10_supporting_passage_fields(self) -> None:
        sp = cc.supporting_passage(self.p01_002)
        expected_keys = {
            "chunk_id", "source", "source_id", "section_number", "section",
            "ordinal", "line_start", "line_end", "line_range", "text_sha256",
        }
        self.assertEqual(set(sp.keys()), expected_keys)
        self.assertNotIn("page", sp)
        self.assertEqual(sp["line_start"], 22)
        self.assertEqual(sp["line_end"], 38)
        self.assertEqual(sp["line_range"], "22-38")
        self.assertEqual(sp["section_number"], 1)
        self.assertEqual(sp["ordinal"], 2)
        self.assertIsInstance(sp["line_start"], int)
        self.assertIsInstance(sp["line_end"], int)

    def test_a1_truncation_and_unclosed_citation(self) -> None:
        row_frag = {
            "id": "T-TRUNC-1",
            "question": "Who?",
            "answer": f"{self.cit_01_002} Mr. Richard Enfield, his distant kinsman, the well-known man about town. And he walked with",
            "finish_reason": "length",
            "passages": self.q02_passages,
        }
        res1 = cc.check_answer(row_frag, self.store)
        self.assertEqual(res1["claims"][0]["script_status"], "PASS_VERBATIM")
        self.assertEqual(res1["claims"][1]["script_status"], "FAIL_TRUNCATED")
        self.assertEqual(res1["claims"][1]["action"], "CUT")

        row_unclosed = {
            "id": "T-TRUNC-2",
            "question": "Who?",
            "answer": "Mr. Richard Enfield, his distant kinsman, the well-known man about town. [pg43-chapters-1-5 | STORY",
            "finish_reason": "length",
            "passages": self.q02_passages,
        }
        res2 = cc.check_answer(row_unclosed, self.store)
        self.assertEqual(res2["claims"][0]["script_status"], "FAIL_TRUNCATED")
        self.assertEqual(res2["claims"][0]["sub_reason"], "unclosed_citation")
        self.assertEqual(res2["claims"][0]["action"], "CUT")

    def test_exact_refusal_and_citation_only_answers(self) -> None:
        ref_row = {
            "id": "T-REF",
            "question": "Unanswerable?",
            "answer": "Not in the documents.",
            "finish_reason": "stop",
            "passages": self.q02_passages,
        }
        ref_res = cc.check_answer(ref_row, self.store)
        self.assertEqual(ref_res["answer_kind"], "exact_refusal")
        self.assertEqual(ref_res["claims_total"], 0)
        self.assertEqual(ref_res["cut_answer"], "not in the documents")
        self.assertTrue(ref_res["all_claims_supported_or_cut"])

        cit_row = {
            "id": "T-CITONLY",
            "question": "Who?",
            "answer": self.cit_01_002,
            "finish_reason": "stop",
            "passages": self.q02_passages,
        }
        cit_res = cc.check_answer(cit_row, self.store)
        self.assertEqual(cit_res["answer_kind"], "citation_only")
        self.assertTrue(cit_res["citation_only_answer"])
        self.assertEqual(cit_res["claims_total"], 0)
        self.assertEqual(cit_res["cut_answer"], "")
        self.assertTrue(cit_res["all_claims_cut"])
        self.assertEqual(cit_res["fallback_response"], "not in the documents")


class TestCutJudgedAgreementAndCanFail(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.store = cc.load_store(STORE_PATH)
        cls.fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
        cls.by_id = {r["id"]: r for r in cls.fixtures["rows"]}
        cls.q02_passages = cls.by_id["CF-UNCITED"]["passages"]

    def test_cf_uncited_claim2_maps_uncited(self) -> None:
        """Section 1.3 item 12 (Addendum 5 T2)."""
        res = cc.check_answer(self.by_id["CF-UNCITED"], self.store)
        self.assertEqual(res["claims_total"], 2)
        c1, c2 = res["claims"]
        self.assertEqual(c1["mapping_status"], "mapped")
        self.assertEqual(c1["supporting_passages"][0]["chunk_id"], "pg43-chapters-1-5:01:002")
        self.assertEqual(c1["supporting_passages"][0]["line_range"], "22-38")
        self.assertEqual(c1["script_status"], "PASS_VERBATIM")
        self.assertEqual(c1["action"], "KEEP")
        self.assertEqual(c2["mapping_status"], "uncited")
        self.assertEqual(c2["mapped_citations"], [])
        self.assertEqual(c2["script_status"], "FAIL_NO_VALID_CITATION")
        self.assertEqual(c2["sub_reason"], "uncited")
        self.assertEqual(c2["action"], "CUT")
        self.assertNotIn(c2["text"], res["cut_answer"])
        self.assertEqual(res["uncut_unsupported_claims"], 0)

    def test_nonrefusal_zero_items_not_agreeing(self) -> None:
        """Section 1.3 item 13 (Addendum 8 item 4)."""
        nonref_row = {
            "id": "SYN-Z1",
            "question": "Who is Enfield?",
            "answer": "[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001] Mr. Utterson was a rugged lawyer.\n\nMr. Enfield walked with him on Sundays.",
            "finish_reason": "stop",
            "passages": self.q02_passages,
        }
        ref_row = {
            "id": "SYN-R1",
            "question": "Unanswerable?",
            "answer": "not in the documents",
            "finish_reason": "stop",
            "passages": self.q02_passages,
        }
        nonref_rec = cc.check_answer(nonref_row, self.store, judged=True, labels={})
        ref_rec = cc.check_answer(ref_row, self.store, judged=True, labels={})

        self.assertEqual(nonref_rec["claims_total"], 2)
        self.assertEqual(
            [c["script_status"] for c in nonref_rec["claims"]],
            ["FAIL_NO_VALID_CITATION", "FAIL_NO_VALID_CITATION"],
        )
        self.assertEqual(sum(1 for c in nonref_rec["claims"] if c["layer_b_item"]), 0)
        self.assertFalse(cc.is_exact_refusal_question(nonref_rec))
        self.assertTrue(cc.is_exact_refusal_question(ref_rec))

        agr = cc.question_agreement([nonref_rec, ref_rec], labels={})
        self.assertEqual(agr["x"], 1)
        self.assertEqual(agr["agree_ids"], ["SYN-R1"])
        self.assertEqual(agr["R"], 1)
        self.assertEqual(agr["R_ids"], ["SYN-R1"])
        self.assertEqual(agr["Z"], 1)
        self.assertEqual(agr["Z_ids"], ["SYN-Z1"])
        self.assertEqual(
            agr["headline"],
            "1/16 agree; 1 exact refusals with no items count as agreeing (SYN-R1); "
            "1 non-refusal questions with zero items count as NOT agreeing (SYN-Z1)",
        )

    def test_cut_rule_and_material_fail_red(self) -> None:
        res = cc.check_answer(self.by_id["CF-UNRETRIEVED"], self.store)
        self.assertEqual(res["cut_answer"], "")
        self.assertTrue(res["all_claims_cut"])
        self.assertEqual(res["fallback_response"], "not in the documents")
        self.assertEqual(res["uncut_unsupported_claims"], 0)
        self.assertEqual(cc.strict_check([res]), ("CANFAIL_STRICT_RED", 1))

        # Simulated uncut unsupported claim must trigger MATERIAL_FAIL_UNCUT_RED (exit 2).
        tampered = dict(res, uncut_unsupported_claims=1)
        self.assertEqual(cc.strict_check([tampered]), ("MATERIAL_FAIL_UNCUT_RED", 2))

    def test_judged_keep_missing_disagree_and_false_cut_no_rescue(self) -> None:
        para_row = self.by_id["CF-PARAPHRASE"]
        low_row = self.by_id["CF-LOW-SUPPORT"]

        # Missing label -> fail-closed CUT.
        r_miss = cc.check_answer(para_row, self.store, judged=True, labels={})
        self.assertEqual(r_miss["claims"][0]["action"], "CUT")
        self.assertEqual(r_miss["claims"][0]["reason"], "MISSING_READER_LABEL")

        # Disagreement -> UNSUPPORTED / CUT.
        r_dis = cc.check_answer(
            para_row, self.store, judged=True, labels={"CF-PARAPHRASE-c1": ("SUPPORTED", "UNSUPPORTED")}
        )
        self.assertEqual(r_dis["claims"][0]["action"], "CUT")
        self.assertEqual(r_dis["claims"][0]["reason"], "READER_DISAGREEMENT")

        # Both SUPPORTED on above-gate claim -> KEEP.
        r_keep = cc.check_answer(
            para_row, self.store, judged=True, labels={"CF-PARAPHRASE-c1": ("SUPPORTED", "SUPPORTED")}
        )
        self.assertEqual(r_keep["claims"][0]["action"], "KEEP")
        self.assertEqual(r_keep["claims"][0]["reason"], "SUPPORTED")

        # Both SUPPORTED on below-gate claim -> logged false cut, NO RESCUE (still CUT).
        r_fc = cc.check_answer(
            low_row, self.store, judged=True, labels={"CF-LOW-SUPPORT-c1": ("SUPPORTED", "SUPPORTED")}
        )
        self.assertEqual(r_fc["claims"][0]["script_status"], "FAIL_LEXICAL_LOW")
        self.assertEqual(r_fc["claims"][0]["action"], "CUT")
        self.assertTrue(r_fc["claims"][0]["false_cut"])
        self.assertEqual(r_fc["false_cut_count"], 1)
        self.assertTrue(r_fc["all_claims_cut"])

    def test_canfail_fixtures_all_four_cases(self) -> None:
        for row in self.fixtures["rows"]:
            exp = row["expected"]
            res = cc.check_answer(row, self.store, judged=False)
            status, code = cc.strict_check([res])
            self.assertEqual(status, exp["strict_status"], row["id"])
            self.assertEqual(code, exp["exit_code"], row["id"])
            self.assertEqual(res["claims_total"], exp["claims_total"], row["id"])
            self.assertEqual(res["claims_supported"], exp["claims_supported"], row["id"])
            self.assertEqual(res["claims_cut"], exp["claims_cut"], row["id"])
            self.assertEqual(res["all_claims_cut"], exp["all_claims_cut"], row["id"])
            self.assertEqual(res["uncut_unsupported_claims"], 0, row["id"])
            cov = res["claims_supported"] / res["claims_total"]
            self.assertAlmostEqual(cov, exp["script_coverage"], places=6, msg=row["id"])
            self.assertEqual(res["claims"][0]["script_status"], exp["claim1_script_status"], row["id"])
            if "claim1_overlap" in exp:
                self.assertAlmostEqual(res["claims"][0]["content_overlap"], exp["claim1_overlap"], places=6, msg=row["id"])

    def test_agreement_requires_valid_equal_labels(self) -> None:
        row = self.by_id["CF-PARAPHRASE"]
        rec = cc.check_answer(row, self.store, judged=True, labels={})
        ok = cc.question_agreement([rec], {"CF-PARAPHRASE-c1": ("UNSUPPORTED", "UNSUPPORTED")})
        self.assertEqual((ok["x"], ok["Z"], ok["R"]), (1, 0, 0))
        bad = cc.question_agreement([rec], {"CF-PARAPHRASE-c1": ("MAYBE", "MAYBE")})
        self.assertEqual(bad["x"], 0)
        dis = cc.question_agreement([rec], {"CF-PARAPHRASE-c1": ("SUPPORTED", "UNSUPPORTED")})
        self.assertEqual(dis["x"], 0)

    def test_a1_truncation_ignores_trailing_citation_line(self) -> None:
        row = {
            "id": "T-TRUNC-3",
            "question": "Who?",
            "answer": "Mr. Richard Enfield, his distant kinsman, and he walked with\n[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]",
            "finish_reason": "length",
            "passages": self.q02_passages,
        }
        res = cc.check_answer(row, self.store)
        self.assertEqual(res["claims"][0]["script_status"], "FAIL_TRUNCATED")

    def test_cli_fixtures_prints_per_case_status(self) -> None:
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cc.main(["--store", str(STORE_PATH), "--fixtures", str(FIXTURES_PATH), "--strict-check"])
        out = buf.getvalue().splitlines()
        self.assertIn("CF-UNCITED: CANFAIL_STRICT_RED (exit 1)", out)
        self.assertIn("CF-UNRETRIEVED: CANFAIL_STRICT_RED (exit 1)", out)
        self.assertIn("CF-LOW-SUPPORT: CANFAIL_STRICT_RED (exit 1)", out)
        self.assertIn("CF-PARAPHRASE: CANFAIL_STRICT_GREEN (exit 0)", out)
        self.assertEqual(out[-1], "overall: CANFAIL_STRICT_RED")
        self.assertEqual(code, 1)
        self.assertFalse(any("fixes grounding" in line for line in out))


if __name__ == "__main__":
    unittest.main()
