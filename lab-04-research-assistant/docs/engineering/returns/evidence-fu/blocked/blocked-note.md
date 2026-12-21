[register: ste-core]
# L0205-W7-L04-FU blocked note

Brief sha256 `2f5977615425599b23b44381a94369e87de47ffe8ec6a307a9d5da814ccf155f` matches. All listed input hashes match.
Branch `gemini/lab04-fu` is at the base `8acdc9937c8488b28061f2bc06aacf20b1936ec9`. No commit. No push. No Gemini API call.

## Blocker
Item "Negated conflict question" (item definition 2, acceptance 8) conflicts with an earlier WP-6 assertion.

- Acceptance 8: on the head, a conflict draft from outside keeps `complete` true for the probe "Who was not the first librarian?".
- `lab-04-research-assistant/tests/wp6/test_wp6.py` line 200, `test_conflict_side_positive_claim_for_negated_query_is_not_supports`. It checks an outside conflict draft on the conflict field `opening_year` with the negated query "When did the library open? Do not guess." (line 226).
  - line 251: `self.assertEqual(summary["supported"], 0)`
  - lines 253-255: a row has the reason "question is negated and the claim is positive"
  - line 256: `self.assertIn("side_citation_does_not_support_value", summary["conflicts"]["defects"])`
- Both queries are negated by the same lexical rule. Both fields have two values in the fetched inventory. The verifier does not know the draft origin.
- Rule 18: do not edit an earlier test. Item definition 8: if an item needs a change to an earlier test, stop and report to Mesh.

## Scratch evidence (not committed)
- `probe-base.txt`: base probe. Abstained draft: `missing_conflict_report`. Outside conflict draft: `complete` false.
- `proto2-src.diff`: the drafter reports the conflict for a negated conflict-field question, and the verifier skips `missing_conflict_report` for a negated abstained draft. WP-6 tests OK (`wp6-tests-proto2.txt`). The outside conflict draft still has `complete` false (`probe-proto2.txt`).
- `proto4-src.diff`: proto2 plus a verifier exemption from the negation downgrade on a conflict field, plus the lexical negation change. The probe meets acceptance 8 (`probe-proto4.txt`). WP-6 fails at line 251, `2 != 0` (`wp6-tests-proto4.txt`).
- The lexical negation change alone does not cause this failure. INFERRED from proto2, where WP-6 passes.

## Options for Mesh (not decided here)
1. Amend the earlier WP-6 assertion, as amendments 1 and 2 did for WP-5.
2. Change acceptance 8 for the outside conflict draft.
3. Drop the negated conflict question item from this packet.
