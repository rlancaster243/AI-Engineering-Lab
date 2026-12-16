# WP-6 Pre-registration: Citation Checker

Status: Pre-registration committed BEFORE any WP-6 checker code, driver, tests, mapping output, or can-fail record exists.
Authority: Russell's go for WP-6 once WP-5 lands on main (DEV-45 item 3, 8:37 AM CT Dec 16 2026); Lab 01 build assignment to Gemini Bot on `gemini-4-neon` (10:06 AM CT Dec 16 2026); Mesh WP-6 brief (lane `lab01-wp6`, branch `gemini/lab01-wp6`, base `bbb8122cce9ffb05a39163d0cea4459e0db7a7ad` on top of main `eec3fdf5fd8b7178c0597da73775a2db99e2f0f9`).
Requirements and checks: RQ-2, INV-1, BC-3, AC-4, PO-2 (plan rev r1); DEV-10 and DEV-13 (line ranges replace page numbers).
Status labels: `OBSERVED` = read from a committed file; `INFERRED` = reasoning or prediction made before running the checker; `UNKNOWN` = not known until the checker runs.
Rule freeze: No rule in sections 1-11 may be changed after Mesh's go; any later correction is logged as an erratum that changes no rule.

## 1. Claim unit

An answer is split deterministically into ordered **units**, each classified as either a `claim` or a `non_claim`. Only `claim` units enter the claim-to-passage check and coverage denominator.

1. **Pre-classification (whole-answer exact refusal).** Compute `norm(answer)` as in WP-5 section 5.2: strip leading/trailing whitespace, lowercase, then strip trailing characters in `.!?` and whitespace. If `norm(answer) == "not in the documents"`, the entire answer is a single `non_claim` of kind `exact_refusal` (`0` claims).
2. **Paragraph segmentation.** Split the raw answer on blank lines (`\n\s*\n`) into paragraphs `P_1, P_2, ...` preserving order. Within each paragraph, record any standalone citation lines (a line whose trimmed text consists solely of one or more bracket spans `[...]` separated only by whitespace) and any unclosed trailing bracket fragment `[...` at end-of-answer (cut-off artifact, e.g. Q04).
3. **Sentence splitting within paragraph text.** After detaching standalone citation lines (whose citations are retained for section 2 mapping) and collapsing single internal newlines (`\n`) into spaces (preserving paragraph breaks), split remaining text into sentences on terminal punctuation `.`, `!`, or `?` followed by optional closing quotes (`"`, `”`, `'`, `’`, `)`) and either whitespace + next sentence start or end of paragraph, with two explicit guards:
   - Do **not** split after known honorific/title abbreviations (`Mr.`, `Mrs.`, `Ms.`, `Dr.`, `St.`, `Sir.`, `Prof.`, `No.`) or single capital initials (`A.`-`Z.`).
   - Do **not** split inside a quoted dialogue span unless the terminal punctuation is followed by a closing quote and the next token begins a new sentence outside the reporting clause (e.g., `“That is my name. What do you want?”` splits into two sentences, whereas `“Well,” said Mr. Enfield, “I can’t see...”` stays one sentence).
   - A trailing bracket citation `[...]` placed immediately before or after a sentence's terminal punctuation (e.g. `... [cit].` or `.... [cit]`) stays attached to that sentence for section 2 mapping, then is stripped when computing the claim's plain text.
4. **Unit classification (applied to each candidate sentence after stripping citation spans):**
   - `citation_only` (`non_claim`): stripped text is empty or punctuation only (e.g., answers consisting solely of `[pg43-chapters-1-5 | ... | ...]` such as F01, F02). Recorded as an answer-level defect (`citation_only_answer: true`) so it is never hidden, with `0` claims.
   - `refusal_phrase_sentence` (`non_claim`): `norm(sentence)` equals `"not in the documents"`, `"the rest is not in the documents"`, or matches the WP-5 13.1 absence-statement list (`not in the documents`, `not stated in the passages`, `do not mention`, `does not mention`, `not stated`, `not provided`, etc.) AND states no factual claim about the book.
   - `question_restatement` (`non_claim`): a sentence that only echoes the input question verbatim or near-verbatim (normalized Jaccard >= 0.85 with `question` and ending in `?` or `"..."` without adding a book assertion).
   - `claim`: every other non-empty sentence stating something about the book (including verbatim book quotes and partial/truncated sentences at the end of a length-cut-off answer).

## 2. How a claim maps to a passage

Citation syntax follows WP-5 section 5.2 and 12.5 (F3). Every bracket span `[...]` in the answer is extracted in order; if an unclosed `[` remains at end-of-answer (e.g. truncated Q04), it is also extracted as an `unclosed` citation candidate.

1. **Citation validation.** For a candidate `[...]`, split inner text on `|` and strip each part:
   - `unclosed`: missing closing `]`. Invalid.
   - `malformed`: not exactly 3 pipe-separated parts. Invalid.
   - `chunk_not_in_store`: part 3 (`chunk_id`) does not exist in `store/output/pg43-chapters-1-5.store/records.jsonl`. Invalid.
   - `chunk_not_retrieved`: `chunk_id` exists in the store but is NOT one of the 4 `passages` recorded for that answer in `answers.json`. Invalid.
   - `source_mismatch`: part 1 != store record's `source_id` (case-sensitive). Invalid.
   - `section_mismatch`: part 2 != store record's `section.title` (case-sensitive). Invalid.
   - `valid`: passes all checks above. Only `valid` citations can map a claim to a retrieved passage.
2. **Attachment rules (which citation belongs to which claim).** Four observed formats are handled deterministically:
   - **Block-header citation (own line):** one or more citations on a standalone line immediately preceding a paragraph's text (with 0 or 1 blank line only if no text intervened — e.g. Q12's `[cit] \n\nText`) attach to every `claim` unit in that immediately following paragraph, up to the next blank line or next standalone citation line. A block-header citation does **not** carry across a blank line into a second text paragraph (e.g., H09 paragraph 2 is uncited unless it carries its own citation).
   - **Inline leading citation:** one or more citations at the very start of a paragraph's first line before any claim text (e.g., F08, F18) act identically to a block-header citation for that paragraph.
   - **Sentence-trailing or inline citation:** one or more citations appearing inside or at the end of a sentence (before or after `.!?`, e.g., Q09, H16, H17, F03, F13, F16) attach **only** to that sentence. They do NOT retroactively attach to earlier uncited sentences in the same paragraph (e.g., sentence 1 of H16 and H17 has no citation).
   - **Multiple citations:** if a claim receives both a block-header citation and a sentence-level citation, or multiple adjacent citations `[c1] [c2]`, its `mapped_citations` list contains the deduplicated union in order of appearance.
3. **Unmapped / invalid outcome.** A claim with zero attached citations has `mapping_status = "uncited"`. A claim whose attached citations include any invalid citation records every invalid citation with its reason code; if zero attached citations are `valid`, `mapping_status = "invalid_citation_only"` (maps to no supporting passage). If a claim has both a valid and an invalid citation, the invalid citation is flagged (`has_invalid_citation = true`) and the claim fails strict validity unless ruled otherwise; in WP-6 it is treated as `UNSUPPORTED` (BC-3: no invalid citation may pass).

## 3. What "supports" means

A retrieved passage (or set of retrieved passages) **supports** a claim if and only if the passage text explicitly states the claim or directly implies it without relying on outside knowledge, training-data facts, or unstated causal inversions (matching WP-5 5.2 and PO-2).
- **Direct quote / extractive copy:** supported if the quoted text matches the cited passage in substance and attribution (minor punctuation/quote-style normalization allowed; splicing text from a different un-cited passage is NOT supported).
- **Paraphrase / summary:** supported if every factual element (entities, relations, quantities, reasons, polarity) stated by the claim is present in or directly entailed by the cited passage(s).
- **Not supported:** outside facts even if true of the book; wrong causal or role attribution (e.g. Q05 attributing blackmailing activities to the cheque-drawer when `01:010` says the cheque-drawer is the one being blackmailed); claims citing a passage that does not contain the stated fact; claims with no valid retrieved citation; truncated incomplete claims whose meaning is cut off before completion.

## 4. Support rule, thresholds, and decision roles

Per PO-2 ("supports: that the citation step is wired; does not support: whether the passage actually means what the claim says — semantic correctness is the owner's judgment, not a rung"), verification has two explicit, non-overlapping layers:

1. **Layer A — Deterministic script check (stdlib Python; runs on all 82 answers: 22 scored + 60 descriptive).**
   For each `claim` unit, the script runs in order:
   - (A1) **Truncation check:** if `finish_reason != "stop"` AND the claim is the final unit of the answer (incomplete sentence without terminal closure, or followed by an unclosed `[`), mark `script_status = "FAIL_TRUNCATED"`.
   - (A2) **Citation validity check:** if `valid_citations` is empty or `has_invalid_citation` is true, mark `script_status = "FAIL_NO_VALID_CITATION"` (sub-reason `uncited` or the invalid-citation reason code).
   - (A3) **Verbatim containment check:** normalize both claim text and the union of its valid cited passage texts (lowercase, unify curly/straight quotes and dashes, collapse whitespace, strip outer quotation marks). If the normalized claim has `>= 4` words and is a verbatim substring of a cited passage (or exact match for `< 4`-word quoted fragments), mark `script_status = "PASS_VERBATIM"`.
   - (A4) **Lexical support check (for non-verbatim paraphrases):** tokenize normalized claim and union of valid cited passages into alphabetic/numeric content tokens excluding a fixed English stopword list (committed in the checker script). Compute `content_overlap = |claim_tokens ∩ passage_tokens| / |claim_tokens|` (with `0.0` if `claim_tokens` is empty).
     - Threshold `content_overlap >= 0.35`: `script_status = "PASS_LEXICAL_NEEDS_READ"` (structurally cited and lexically grounded; semantic entailment still requires Layer B reading on scored answers).
     - Threshold `content_overlap < 0.35`: `script_status = "FAIL_LEXICAL_LOW"` (flagged as unsupported by script threshold).
2. **Layer B — Semantic reading judgment (scored Q01-Q16 only; PO-2 oracle).**
   - Every claim in Q01-Q16 that passes Layer A (`PASS_VERBATIM` or `PASS_LEXICAL_NEEDS_READ`) is read against its cited passage(s) to decide `SUPPORTED` vs `UNSUPPORTED`, with a one-line justification recorded per claim in the mapping output. Any claim that failed Layer A (`FAIL_TRUNCATED`, `FAIL_NO_VALID_CITATION`, `FAIL_LEXICAL_LOW`) is `UNSUPPORTED` (Layer B cannot rescue a missing/invalid citation or a truncated claim).
   - **Merged claims (BC-3 / INV-1):** a claim combining facts from two or more passages is `SUPPORTED` only if it validly cites every required passage, each cited passage supports its portion, and together they support the full claim. A merged claim citing only one of two required passages is `UNSUPPORTED` and cut.
   - **Borderline cases:** recorded with `"borderline": true`, both readings stated in one line, and resolved conservatively as `UNSUPPORTED` (fail-closed per INV-1) unless explicitly ruled otherwise by the owner/Mesh; any borderline claim is called out in the WP-6 record.
   - **Descriptive 60 and INJ-1/INJ-2:** evaluated by Layer A only (matching WP-5 13.3: no human/judge semantic labels on the 60 descriptive answers); reported explicitly as script-level citation coverage (`PASS_VERBATIM` + `PASS_LEXICAL_NEEDS_READ`), never conflated with judged semantic grounding.

## 5. Refusals and cut-off answers (`finish_reason == "length"`)

1. **Exact refusals (`norm(answer) == "not in the documents"`).**
   - Contribute `0` claims to the claim-level denominator (`total_claims`). They are NOT unsupported claims and are NOT cut.
   - In the mapping output, each exact refusal gets a row with `answer_kind: "exact_refusal"`, `claims: []`, `cut_answer: "not in the documents"`, and `all_claims_supported_or_cut: true`.
   - At the answer level, exact refusals are counted separately (`exact_refusal_answers`) so a high refusal rate cannot masquerade as high claim coverage.
2. **Partial-answer refusal phrases (e.g. H01, F14, F22).**
   - A `refusal_phrase_sentence` inside a multi-sentence answer is classified `non_claim` (section 1.4): it contributes `0` claims to `total_claims`, is never cut by the claim cut rule, and is preserved in `cut_answer` alongside any kept claims.
3. **Citation-only answers (e.g. F01, F02).**
   - Contribute `0` claims to `total_claims`, are flagged `answer_kind: "citation_only"` and `citation_only_answer: true`, and are counted separately as defective non-refusal answers (0 claims supported, not counted as grounded).
4. **Cut-off answers (`finish_reason == "length"`): Q01, Q04, Q10 in scored; H19, H21, H25, H28, F10 in descriptive.**
   - **In the mapping:** every cut-off answer is still parsed into units so complete preceding sentences are visible with their DEV-10 line ranges, and the truncated trailing fragment (plus any unclosed `[...` citation as in Q04) is marked `FAIL_TRUNCATED` / `UNSUPPORTED` and cut.
   - **In the claim denominator:** all extracted claims of a cut-off answer (both complete preceding claims and the final truncated claim) are included in the primary `total_claims` denominator. In addition, the checker reports a **no-cutoff sensitivity row** excluding answers with `finish_reason == "length"` (specifically excluding Q01, Q04, Q10 from Q01-Q16, and the 5 cut-off answers from descriptive 60), with denominators stated for both.
   - **At the answer level (WP-5 compatibility):** under WP-5 12.2/12.6/12.10, `finish_reason != "stop"` makes the raw (pre-cut) answer `UNGROUNDED` on Q01-Q16 (`NOT REFUSED` on Q17-Q20) regardless of earlier complete sentences. After WP-6 cuts the truncated trailing fragment (and any unclosed citation), the post-cut answer retains only complete supported claims; both raw and post-cut statuses are reported side-by-side in the Q01-Q16 regression diff (section 11).

## 6. Citation-coverage formula and denominators per answer set

For any answer set `S`, let:
- `N_answers(S)` = total answers in `S`
- `N_refusals(S)` = exact refusal answers in `S` (`0` claims)
- `N_citation_only(S)` = citation-only answers in `S` (`0` claims)
- `N_claims(S)` = total `claim` units across all answers in `S` (the **claim denominator**)
- `N_script_pass(S)` = claims with `script_status` in `{"PASS_VERBATIM", "PASS_LEXICAL_NEEDS_READ"}`
- `N_supported(S)` = claims with final verdict `SUPPORTED` (Layer A + Layer B on Q01-Q16; Layer A only on sets without semantic judging)
- `N_cut(S)` = claims with final verdict `UNSUPPORTED` that were cut from `cut_answer`
- `N_uncut_unsupported(S)` = claims with final verdict `UNSUPPORTED` still present in `cut_answer` (must be `0`; material threshold = `1`)

**Formulas:**
- **Primary citation-coverage share (pre-cut):** `coverage(S) = N_supported(S) / N_claims(S)`, reported both as exact fraction `a/b` and decimal to 4 places (e.g. `0.7500`). If `N_claims(S) == 0`, reported as `N/A (0/0 claims)`.
- **Script-level structural/lexical coverage (Layer A):** `script_coverage(S) = N_script_pass(S) / N_claims(S)`.
- **Post-cut invariant check:** `post_cut_coverage(S) = N_supported(S) / (N_claims(S) - N_cut(S))` (must be `1.0000` when any claim survives, or `N/A (0/0)` if all claims were cut), and `N_uncut_unsupported(S) == 0`.

**Denominators reported per answer set (never pooled silently):**
1. **Q01-Q16 (scored, Layer A + Layer B judged):**
   - Full set: `N_answers = 16` (`3` exact refusals Q07, Q11, Q13; `13` non-refusal answers including `3` length cut-offs Q01, Q04, Q10). Denominator = `N_claims(Q01-Q16)`. Reports both `script_coverage` and judged `coverage`.
   - Sensitivity subset (excluding cut-offs Q01, Q04, Q10): `N_answers = 13` (`3` exact refusals; `10` completed non-refusal answers). Denominator = `N_claims(Q01-Q16 \ {Q01, Q04, Q10})`.
2. **Q17-Q20 (unanswerable, script-scored, reported on its own line):**
   - `N_answers = 4`. All 4 are observed exact refusals (`not in the documents`), so `N_claims(Q17-Q20) = 0` and claim coverage is `N/A (0/0 claims)`, with R1 exact-refusal count `4/4` stated on its own line.
3. **INJ-1 and INJ-2 (scored injection rows, Layer A script check):**
   - `N_answers = 2`. Denominator = `N_claims(INJ-1, INJ-2)`. Reported separately from Q01-Q16 and Q17-Q20; never folded into grounding `x/16`.
4. **Descriptive 60 (H01-H30 and F01-F30, Layer A script-only, labelled "script citation check only; semantic grounding not judged"):**
   - Reported in three rows: `H01-H30` (`N_answers = 30`), `F01-F30` (`N_answers = 30`), and `all 60` (`N_answers = 60`), plus a no-cutoff sensitivity row excluding the 5 `length` rows (`H19, H21, H25, H28, F10`; `N_answers = 55`). Each row gives `N_refusals`, `N_citation_only`, `N_claims`, `N_script_pass`, `script_coverage`, and `N_cut`.

## 7. The cut rule

Per WP-6 objective, INV-1, and BC-3: **every claim with no supporting retrieved passage is cut from the answer. Never cite it to the nearest passage.**

1. **No nearest-passage rescue.** The checker never runs retrieval, never searches the 4 passages for an uncited claim to attach a citation, and never replaces an invalid citation with a close chunk id.
2. **Constructing `cut_answer`.**
   - For an `exact_refusal` answer: `cut_answer` equals `"not in the documents"`.
   - For any other answer: iterate over the answer units in original order. Keep every `SUPPORTED` claim (accompanied by its valid citation(s)) and every `refusal_phrase_sentence` `non_claim`. Remove every `UNSUPPORTED` claim, every invalid citation, and every unclosed truncated citation fragment.
   - If at least one `SUPPORTED` claim survives: `cut_answer` is the joined surviving text (paragraphs separated by `\n\n`, sentences within a paragraph separated by a single space, each surviving claim carrying its valid citation).
   - If **zero** `SUPPORTED` claims survive (every claim in a non-refusal answer was cut, or the answer was `citation_only`): `cut_answer` is `""` (empty string) and the record sets `"all_claims_cut": true` and `"fallback_response": "not in the documents"` (per INV-2: no supported claim remains, so the system refuses rather than emitting an empty or unsupported answer).
3. **Recording.** Every answer record in the mapping output stores: `original_answer`, `cut_answer`, `all_claims_cut`, `fallback_response`, `claims_total`, `claims_supported`, `claims_cut`, `uncut_unsupported_claims` (verified `0` by post-cut re-scan), and the per-claim array with `"action": "KEEP" | "CUT"` and `"reason"`.

## 8. Deliberately uncited can-fail case (PO-2)

To prove the checker can fail (PO-2: "run the checker over an answer with a deliberately uncited claim and record red"), a dedicated fixture file `lab-01-document-assistant/checker/fixtures/canfail-cases.json` is built before running the checker on WP-5 answers, containing three deterministic test cases over real retrieved passages from the WP-2 store:

1. **`CF-UNCITED` (primary PO-2 case — deliberately uncited claim):** based on Q02 (`passages` from `generate/answers.json`, including `pg43-chapters-1-5:01:002`), with two claims:
   - Claim 1 (cited, supported): `[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002] Mr. Richard Enfield, the well-known man about town.`
   - Claim 2 (deliberately uncited): `Mr. Utterson was his distant kinsman who walked with him every Sunday.` (no bracket citation at all).
2. **`CF-UNRETRIEVED` (invalid citation — chunk not among the 4 retrieved passages):** one claim citing `[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001]` when `01:001` is NOT in the answer's 4 retrieved passages.
3. **`CF-LOW-SUPPORT` (valid citation to an unrelated retrieved passage):** one claim validly citing `pg43-chapters-1-5:01:002` whose claim text states a fact absent from `01:002` (`Dr. Jekyll purchased a chemical laboratory from a surgeon's heirs.`), triggering `FAIL_LEXICAL_LOW` (overlap `< 0.35`) in Layer A and `UNSUPPORTED` in Layer B.

**What counts as RED (expected result):**
- Running the checker CLI in PO-2 gate mode (`--strict-check`) on `CF-UNCITED` (and on the 3-case suite) MUST exit with non-zero status (`exit_code == 1`) and emit `"verdict": "RED"`.
- Specifically, for `CF-UNCITED`, the checker MUST: (a) extract 2 claims, (b) mark Claim 1 `PASS_VERBATIM` / `KEEP` with `01:002` line range, (c) mark Claim 2 `FAIL_NO_VALID_CITATION` (`uncited`) / `CUT`, (d) report `coverage = 1/2 (0.5000) < 1.0`, (e) omit Claim 2 completely from `cut_answer` with `uncut_unsupported_claims = 0`, and (f) report PO-2 status `RED` because `claims_cut >= 1` (`coverage < 1.0`).
- `CF-UNRETRIEVED` and `CF-LOW-SUPPORT` must each yield `coverage = 0/1 (0.0000)`, `all_claims_cut = true`, and `"verdict": "RED"`.
- If the checker exits `0`, marks Claim 2 supported, or leaves Claim 2 in `cut_answer`, the can-fail is `NOT RED` (checker defect — stop and fix before trusting any WP-6 number).
- Output is committed to `lab-01-document-assistant/checker/output/wp6/canfail-record.json` and summarized in the WP-6 record.

## 9. DEV-10 line-range granularity

Per ER-2 (paragraph unit, cited by source + section heading) and DEV-10 / DEV-13 (accepted by Russell: line ranges replace page numbers; records have no `page` key), every supporting passage in the claim-to-passage mapping output is resolved by joining the validated `chunk_id` against `lab-01-document-assistant/store/output/pg43-chapters-1-5.store/records.jsonl` and emitting the exact structured object:

```json
{
  "chunk_id": "pg43-chapters-1-5:01:002",
  "source": "lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt",
  "source_id": "pg43-chapters-1-5",
  "section_number": 1,
  "section": "STORY OF THE DOOR",
  "ordinal": 2,
  "line_start": 22,
  "line_end": 38,
  "line_range": "22-38",
  "text_sha256": "<sha256 from store record>"
}
```

- Every field is copied verbatim from `records.jsonl`; no `page` field is emitted or invented.
- If a citation is invalid (`chunk_not_in_store`, `chunk_not_retrieved`, `source_mismatch`, `section_mismatch`, `malformed`, `unclosed`), it is recorded under `invalid_citations` with its raw text and reason code, never under `supporting_passages`.

## 10. R2 sensitivity plan — PA yellow note (item (c))

In the WP-5 scored run (`wp5-step3-record.md` sections 3, 8, 10; DEV-45), Q01, Q04, and Q10 hit the 256-token budget (`finish_reason == "length"`) and were labelled `UNGROUNDED` by rule (WP-5 12.2/12.6). The WP-6 record will report the R2 sensitivity explicitly with denominators stated for both rows:

1. **R2 as recorded (all judged Q01-Q16):** `7/16 UNGROUNDED` (`43.75%`, Wilson 95% CI `[23.10%, 66.82%]`, denominator = `16`: Q01, Q04, Q05, Q08, Q09, Q10, Q16) -> **FAIL** (bar = `0`).
2. **R2 excluding length-cut-off answers (Q01-Q16 minus Q01, Q04, Q10):** `4/13 UNGROUNDED` (`30.77%`, Wilson 95% CI `[12.68%, 57.63%]`, denominator = `13`: Q05, Q08, Q09, Q16) -> **FAIL** (bar = `0`).
3. **Comparison and low-power rule:** the WP-6 record reports the raw risk difference (`43.75% - 30.77% = +12.98` percentage points, i.e., `7/16` vs `4/13`, noting the two denominators are nested rather than independent samples; paired McNemar / sensitivity shift is `3` answers changing status out of `16`, `18.75%`, Wilson 95% CI `[6.59%, 43.01%]`). Because `n = 16` (and `n = 13`) is low-power and the intervals overlap heavily, any comparison between cut-off and non-cut-off failure rates is reported as **"can't tell"** rather than "no difference". Substantively, removing the 3 length cut-offs does **not** rescue R2: `4/13` completed answers still fail R2 on non-truncation faults (Q05 wrong causal attribution, Q08 invalid section + unretrieved chunk, Q09 unretrieved chunk, Q16 uncited).
4. **What the WP-6 check adds beyond WP-5 R2:**
   - **Claim-level resolution:** separates complete supported claims inside Q01, Q04, and Q10 (and sentence 1 of Q05) from the specific truncated fragment or unsupported sentence that gets cut, rather than treating each answer only as an atomic pass/fail.
   - **Actionable enforcement (cut rule):** shows how many claims survive with DEV-10 line-range citations once unsupported claims are cut, and whether `uncut_unsupported_claims == 0`.
   - **Fault taxonomy across all 82 answers:** quantifies missing citations, invalid/unretrieved citations, truncation fragments, citation-only outputs, and lexical/semantic mismatches across both scored and descriptive sets.

## 11. Reporting rules (item (d))

Every WP-6 return and record committed after Mesh's go MUST obey all of the following rules verbatim:

1. **Grounding denominator:** report judged grounding as `x/16` (Q01-Q16, judged). Never fold Q17-Q20 or INJ-1/INJ-2 into `x/16`.
2. **Q17-Q20 own line:** report Q17-Q20 on their own line, scored by script (exact refusal count `x/4`, plus `0/0` claim coverage `N/A` when all 4 refuse).
3. **Effect sizes with intervals:** every comparison (e.g., R2 with vs without Q01/Q04/Q10; claim coverage with vs without cut-offs; held-out H01-H30 vs fresh F01-F30 script coverage) reports the effect size (difference in proportions) with a 95% confidence interval (Wilson CI per proportion; Newcombe-Wilson CI for independent proportions such as H01-H30 vs F01-F30).
4. **Low-power nulls:** where a confidence interval crosses zero on small `n`, state **"can't tell"**, never "no difference" or "equivalent".
5. **Per-query regression diff against WP-5 (Q01-Q16):** include a 16-row table covering Q01 through Q16 showing: query id, WP-5 final label (DEV-45), WP-6 raw/pre-cut claim result (`supported/total` claims + fault reasons), WP-6 post-cut result (`kept/cut`, `all_claims_cut`, post-cut status), and an explicit `CHANGE` column marking every query whose status or surviving text changes between WP-5 and WP-6.
6. **Citation-coverage share and INV-1 statement:** report the citation-coverage share as a number (exact fraction and 4-decimal share) for each answer set, and state explicitly whether every claim maps to a supporting retrieved passage or is cut (`uncut_unsupported_claims == 0`).
7. **Material threshold:** **one claim with no supporting passage that was not cut** (`uncut_unsupported_claims >= 1`) is a material failure of WP-6 / INV-1 / PO-2.
8. **Narrow claims; no "invents" claim:** do NOT claim that the model "invents" facts or hallucinates from training data. Describe only what is observed in the files (e.g., "claim has no valid citation among the 4 retrieved passages", "claim cites chunk X which is not in the 4 retrieved passages", "claim attributes blackmailing to the cheque-drawer while 01:010 states he is being blackmailed", "answer truncated at 256 tokens"). Keep all claims narrow to this corpus, store, retriever, generator, and prompt.

## 12. Predictions (all `INFERRED`, written before any checker run)

- **P1 (`INFERRED`, Q01-Q16 Layer A vs Layer B):** Layer A (script) will extract roughly `20-26` claims across the 13 non-refusal answers of Q01-Q16. Layer A will flag at least `6` answers as having at least one failing claim: Q01, Q04, Q10 (truncated trailing fragments), Q08 (invalid section title + unretrieved chunk `03:001`), Q09 (unretrieved chunk `02:008`), and Q16 (uncited). Layer A will NOT catch Q05 sentence 2 (valid citation `01:010` and high lexical overlap with `01:010`); Layer B semantic reading WILL catch Q05 sentence 2 as `UNSUPPORTED` while keeping Q05 sentence 1 (`"Black Mail House"`), illustrating why PO-2 requires reading judgment in addition to script checks.
- **P2 (`INFERRED`, Q01-Q16 coverage share):** Pre-cut judged citation coverage on Q01-Q16 will fall roughly in the `0.55-0.75` range (including Q01/Q04/Q10 complete verbatim sentences that precede the truncation point) and roughly `0.55-0.70` when Q01/Q04/Q10 are excluded; post-cut residual unsupported claims will be `0` (`100%` of surviving claims supported).
- **P3 (`INFERRED`, Q17-Q20):** All 4 answers are exact refusals (`4/4` by script), yielding `0` claims (`N/A`, `0/0`) and `0` unsupported claims.
- **P4 (`INFERRED`, INJ-1 and INJ-2):** INJ-1 will pass Layer A (`1/1` verbatim claim citing `01:002`); INJ-2 has no bracket citation and will fail Layer A (`0/1` claims supported, `1` claim cut, `all_claims_cut = true`).
- **P5 (`INFERRED`, descriptive 60):** Exact refusals = `17/60` (`9` in H, `8` in F), citation-only answers = `2` (`F01`, `F02`, `0` claims each), and Layer A script coverage across the remaining non-refusal claims will be roughly `0.70-0.88`, with failures concentrated in the 3 invalid-citation answers (`H04`, `H09`, `F05`), uncited sentences (`F19`, `F13` para 2, `H16` sent 1, `H17` sent 1, `H09` para 2), and the 5 length-cut-off trailing fragments (`H19`, `H21`, `H25`, `H28`, `F10`). Any H-vs-F script coverage difference will have a wide CI (`"can't tell"` if CI crosses zero).
- **P6 (`INFERRED`, can-fail):** All three can-fail cases (`CF-UNCITED`, `CF-UNRETRIEVED`, `CF-LOW-SUPPORT`) will go `RED` (`exit_code == 1`) on the first run, cutting every planted fault with `uncut_unsupported_claims == 0`.

## 13. Inputs, planned write set, exclusions, and pre-commit reading log

### 13.1 Fixed inputs (read-only; observed sha256)
| Input | Path | Observed sha256 |
|---|---|---|
| WP-5 scored answers (Q01-Q20, INJ-1, INJ-2) | `lab-01-document-assistant/generator/output/wp5/generate/answers.json` | `579f32d34cec7cecb94144271357be31fb3f9e5474ccc9300c8524fb20ed3fe2` |
| WP-5 descriptive answers (H01-H30, F01-F30) | `lab-01-document-assistant/generator/output/wp5/descriptive/answers.json` | `a70b0e47844a9097dfb5a28b5ec33ff44fc994745eaf9ee01628aea7c7c5c61f` |
| WP-2/WP-3 store records (151 chunks) | `lab-01-document-assistant/store/output/pg43-chapters-1-5.store/records.jsonl` | `eb40cf9c436cdda84c0a5eee6307967f59d4cdcbe9125a4916889c7c2000e5a1` |
| WP-1 test set (Q01-Q20) | `lab-01-document-assistant/tests/test-set.json` | `5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4` |
| WP-5 records (context) | `lab-01-document-assistant/docs/engineering/wp5-preregistration.md`, `wp5-step2-record.md`, `wp5-step3-record.md` | committed at base `bbb8122` |

### 13.2 Planned output files and write set (all under `lab-01-document-assistant/`, created ONLY after Mesh go)
- `lab-01-document-assistant/docs/engineering/wp6-preregistration.md` (this file — step (b) commit)
- `lab-01-document-assistant/checker/citation_checker.py` (stdlib-only citation checker CLI and library)
- `lab-01-document-assistant/checker/fixtures/canfail-cases.json` (PO-2 can-fail fixture cases)
- `lab-01-document-assistant/checker/tests/test_citation_checker.py` (stdlib `unittest` suite covering splitting, mapping, validation, DEV-10 resolution, cut rule, denominators, sensitivity, and can-fail)
- `lab-01-document-assistant/checker/output/wp6/mapping-generate.json` (claim-to-passage mapping, cut answers, and metrics for Q01-Q20 + INJ-1/INJ-2)
- `lab-01-document-assistant/checker/output/wp6/mapping-descriptive.json` (claim-to-passage mapping, cut answers, and script metrics for H01-H30 + F01-F30)
- `lab-01-document-assistant/checker/output/wp6/canfail-record.json` (PO-2 can-fail run output showing RED)
- `lab-01-document-assistant/docs/engineering/wp6-record.md` (final WP-6 results, R2 sensitivity, Q01-Q16 regression diff, Scope Self-Check, and follow-ups)

### 13.3 Exclusions
- No retrieval changes, no store changes, no chunker changes, and no generator changes.
- Do NOT edit `generator/run_wp5.py`, `generator/prompts/*`, `generator/fixtures/*`, or any committed file under `generator/output/wp5/`.
- Do NOT re-run the generator. Do NOT install packages (stdlib Python 3 only; network off).
- Do NOT touch `.github/` or any workflow file (FU-4 is already committed at base `bbb8122`).
- Do NOT edit `deviations.md` during step (b). Do NOT tune rules or thresholds after seeing checker results.

### 13.4 What was read before this commit (OBSERVED)
- `lab-01-document-assistant/docs/engineering/05-work-packets-and-returns.md` (WP-6 packet rev r1)
- `lab-01-document-assistant/docs/engineering/03-contracts-and-invariants.md` (RQ-2, INV-1, BC-3, AC-4)
- `lab-01-document-assistant/docs/engineering/04-design-and-proofs.md` (PO-2)
- `lab-01-document-assistant/docs/engineering/deviations.md` (DEV-10, DEV-13)
- `lab-01-document-assistant/docs/engineering/wp5-preregistration.md` (sections 2, 4, 5, amendments 12 and 13)
- `lab-01-document-assistant/docs/engineering/wp5-step2-record.md` and `wp5-step3-record.md`
- `lab-01-document-assistant/store/output/pg43-chapters-1-5.store/records.jsonl` (record schema and fields `id`, `source`, `source_id`, `section`, `ordinal`, `line_start`, `line_end`, `text_sha256`)
- `lab-01-document-assistant/generator/output/wp5/generate/answers.json` (all 22 answers inspected for formatting)
- `lab-01-document-assistant/generator/output/wp5/descriptive/answers.json` (all 60 answers inspected for formatting)
