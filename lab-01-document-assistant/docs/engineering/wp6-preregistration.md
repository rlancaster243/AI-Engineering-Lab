# WP-6 Pre-registration: Citation Checker

Status: Pre-registration (revised per Mesh Addenda 1-6, 2026-12-16 11:18-11:40 AM CT) committed BEFORE any WP-6 checker code, driver, tests, mapping output, or can-fail record exists.
Authority: Russell's go for WP-6 once WP-5 lands on main (DEV-45 item 3, 8:37 AM CT Dec 16 2026); Lab 01 build assignment to Gemini Bot on `gemini-4-neon` (10:06 AM CT Dec 16 2026); Russell's pre-reg gate rulings R-A, R-B, R-C (11:17 AM CT Dec 16 2026); Mesh WP-6 brief and pre-reg fix addenda 1-6 (lane `lab01-wp6`, branch `gemini/lab01-wp6`, base `bbb8122cce9ffb05a39163d0cea4459e0db7a7ad` on top of main `eec3fdf5fd8b7178c0597da73775a2db99e2f0f9`, prior drafts at `24ca921`, `938600b`, and `c88f151`).
Requirements and checks: RQ-2, INV-1, BC-3, AC-4, PO-2 (plan rev r1); DEV-10 and DEV-13 (line ranges replace page numbers).
Status labels: `OBSERVED` = read from a committed file; `INFERRED` = reasoning or prediction made before running the checker; `UNKNOWN` = not known until the checker runs.
Rule freeze: No rule in sections 1-14 may be changed after Mesh's go; any later correction is logged as an erratum that changes no rule.

## 1. Claim unit

An answer is split deterministically into ordered **units**, each classified as either a `claim` or a `non_claim`. Only `claim` units enter the claim-to-passage check and coverage denominator.

1. **Pre-classification (whole-answer exact refusal).** Compute `norm(text)` by: (i) stripping leading/trailing whitespace, (ii) lowercasing, (iii) replacing Unicode curly right/left apostrophes `’` (U+2019) and `‘` (U+2018) with ASCII `'`, (iv) collapsing any internal whitespace run to a single ASCII space, and (v) stripping trailing characters in `.!?` and trailing whitespace. If `norm(answer) == "not in the documents"`, the entire answer is a single `non_claim` of kind `exact_refusal` (`0` claims).
2. **Paragraph segmentation.** Split the raw answer on blank lines (`\n\s*\n`) into paragraphs `P_1, P_2, ...` preserving order. Within each paragraph, detach any standalone citation lines (a line whose trimmed text consists solely of one or more complete bracket spans `[...]` separated only by whitespace; retained for section 2 mapping) and extract any unclosed trailing bracket fragment `[...` (a `[` with no matching `]` before end-of-answer, e.g., truncated Q04; retained as an `unclosed` citation candidate for section 2).
3. **Mechanical sentence splitting within paragraph text.** After detaching standalone citation lines and any unclosed trailing bracket fragment, collapse single internal newlines (`[ \t]*\n[ \t]*`) into a single ASCII space and strip outer whitespace. Scan left-to-right maintaining two deterministic state variables: `in_double_quote` (boolean, initially `False`) and `bracket_depth` (integer, initially `0`).
   - **State transitions:**
     - `[` increments `bracket_depth += 1`; `]` decrements `bracket_depth = max(0, bracket_depth - 1)`. While `bracket_depth > 0`, no quote toggle and no sentence split may occur (so periods inside citations like `MR. HYDE` or `DR. JEKYLL` never split).
     - Double-quote delimiters ONLY (single quotes `'` and `’` never affect `in_double_quote`):
       - Opening curly double quote `“` (U+201C): sets `in_double_quote = True`.
       - Closing curly double quote `”` (U+201D): sets `in_double_quote = False`.
       - Straight double quote `"` (U+0022): toggles `in_double_quote = not in_double_quote`.
   - **Abbreviation guard (applies to `.` only):** Do NOT split at `.` if the alphabetic token immediately preceding `.` (preceded by start-of-sentence, whitespace, `(`, `“`, or `"`) is in the frozen set `{"Mr", "Mrs", "Ms", "Dr", "St", "Sir", "Prof", "No"}` (case-sensitive) OR is a single uppercase ASCII letter `A`-`Z`.
   - **Exact split locations (only when `bracket_depth == 0`, at `text[i]` in `{'.', '!', '?'}` not blocked by the abbreviation guard):**
     - **Outside double quotes (`in_double_quote == False`):** advance past `text[i]` and zero or more immediately following `)` characters to `end_pos`.
     - **Inside double quotes (`in_double_quote == True`):** a split MAY occur **only** if `text[i + 1]` is a closing double quote (`”` or `"`). If not (for example, `text[i + 1]` is a space inside a multi-sentence quotation), do NOT split and keep scanning inside the quote. If `text[i + 1]` IS `”` or `"`, set `in_double_quote = False` and advance past that closing double quote and zero or more immediately following `)` characters to `end_pos`.
     - **Trailing bracket-citation attachment:** starting at `end_pos`, repeatedly consume any sequence of whitespace followed by a complete `[...]` span (a `[` with a matching `]`), advancing `k` to just after the closing `]` of the last such adjacent citation span.
     - **Split trigger at `k`:** emit the sentence `text[start:k].strip()` and start the next sentence at the next non-whitespace character if and only if: (a) `k == len(text)` (end of paragraph), OR (b) `text[k]` is whitespace AND the next non-whitespace character is an uppercase letter (`A`-`Z`), an ASCII digit (`0`-`9`), or an opening delimiter (`“`, `"`, `(`). Otherwise (for example, `text[k]` is whitespace followed by a lowercase letter `a`-`z` such as a reporting clause `he asked.` or interjection `lo! there`, or `text[k]` is `,`/`;`), do NOT split and continue scanning from `end_pos`.
   - **Worked example (verified step by step against the rule above):**
     - Input: `“What!” he thought. “Henry Jekyll forge for a murderer!” And his blood ran cold in his veins.`
     - Step 1: `“` sets `in_double_quote = True`. At `!` in `“What!”`, `in_double_quote == True` and `text[i+1]` is `”` -> closes quote (`in_double_quote = False`), `end_pos` after `”`, `k` at space before `he`. Next non-whitespace character is lowercase `h` -> **no split**.
     - Step 2: At `.` in `thought.`, `in_double_quote == False`, `thought` not in abbreviation set, `k` at space before `“Henry`. Next non-whitespace character is `“` -> **SPLIT**. Sentence 1: `“What!” he thought.`
     - Step 3: `“` sets `in_double_quote = True`. At `!` in `murderer!”`, `in_double_quote == True` and `text[i+1]` is `”` -> closes quote (`in_double_quote = False`), `k` at space before `And`. Next non-whitespace character is uppercase `A` -> **SPLIT**. Sentence 2: `“Henry Jekyll forge for a murderer!”`
     - Step 4: At `.` in `veins.`, `in_double_quote == False`, `k == len(text)` -> **SPLIT**. Sentence 3: `And his blood ran cold in his veins.`
     - Contrast example (dialogue kept together): Input `“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a man of the name of Hyde.”` -> `,` is not terminal; `Mr.` blocked by abbreviation guard; `.` after `do` has `in_double_quote == True` and `text[i+1]` is space (not closing quote) -> **no split**; `.` after `Hyde` followed by `”` at end of paragraph -> emits **1 sentence**.
   - **Planned unit test cases for the sentence-splitting rule (tests written after Mesh go):**
     1. `“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a man of the name of Hyde.”` -> `["“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a man of the name of Hyde.”"]`
     2. `Mr. Hyde answered coolly enough: “That is my name. What do you want?”` -> `["Mr. Hyde answered coolly enough: “That is my name. What do you want?”"]`
     3. `“How did you know me?” he asked.` -> `["“How did you know me?” he asked."]`
     4. `“What!” he thought. “Henry Jekyll forge for a murderer!” And his blood ran cold in his veins.` -> `["“What!” he thought.", "“Henry Jekyll forge for a murderer!”", "And his blood ran cold in his veins."]`
     5. `“Now I shall know you again,” said Mr. Utterson. “It may be useful.”` -> `["“Now I shall know you again,” said Mr. Utterson.", "“It may be useful.”"]`
     6. `“Is that from Dr. Jekyll, sir?” inquired the clerk. “I thought I knew the writing. Anything private, Mr. Utterson?”` -> `["“Is that from Dr. Jekyll, sir?” inquired the clerk.", "“I thought I knew the writing. Anything private, Mr. Utterson?”"]`
     7. `Dr. Jekyll asks Mr. Utterson to promise that he will "bear with him and get his rights for him." This promise would be a weight off Dr. Jekyll's mind [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:014].` -> `["Dr. Jekyll asks Mr. Utterson to promise that he will \"bear with him and get his rights for him.\"", "This promise would be a weight off Dr. Jekyll's mind [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:014]."]`
     8. `Mr. Utterson asks Dr. Jekyll to "make a clean breast of this in confidence". Utterson says he can "get you out of it". [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:010]` -> `["Mr. Utterson asks Dr. Jekyll to \"make a clean breast of this in confidence\".", "Utterson says he can \"get you out of it\". [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:010]"]`
     9. `The sleeper recalled, and lo! there would stand by his side a figure.` -> `["The sleeper recalled, and lo! there would stand by his side a figure."]`
     10. `Dr. A. Smith met Mrs. Jones at St. Paul's.` -> `["Dr. A. Smith met Mrs. Jones at St. Paul's."]`
     11. `“Common friends,” echoed Mr. Hyde, a little hoarsely. “Who are they?” [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:032]` -> `["“Common friends,” echoed Mr. Hyde, a little hoarsely.", "“Who are they?” [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:032]"]`
   - **Additional required unit test (can-fail citation mapping, written later with the checker code after Mesh go — Addendum 5 T2):**
     12. `test_cf_uncited_claim2_maps_uncited`: runs the checker over the pinned raw `CF-UNCITED` answer string of section 8 (Claim 1 ending with `[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]`, followed by a blank line and Claim 2) and asserts that Claim 1 maps to `pg43-chapters-1-5:01:002` and **Claim 2 maps as `uncited`** (does not inherit `01:002` under section 2.2).
     13. `test_nonrefusal_zero_items_not_agreeing` (addendum 8 item 4, written with the checker code): a non-refusal answer whose claims all fail A2 yields zero Layer B items, is counted as NOT agreeing in the `x/16` computation, and appears in the `Z` id list.
4. **Unit classification (applied to each candidate sentence after stripping complete `[...]` citation spans):**
   - `citation_only` (`non_claim`): stripped text is empty or punctuation/whitespace only (e.g., answers consisting solely of `[pg43-chapters-1-5 | ... | ...]` such as F01, F02). Recorded as an answer-level defect (`citation_only_answer: true`) so it is never hidden, with `0` claims.
   - `refusal_phrase_sentence` (`non_claim`): **pure exact string match** on a **closed list** (fail-closed; no substring match, no "etc.", and no judgment about whether a sentence states a factual claim). Compute `norm(stripped_sentence)` using the exact normalization in 1.1 (strip whitespace, lowercase, replace `’`/`‘` with `'`, collapse internal whitespace to single space, strip trailing `.!?` and whitespace). Classify as `refusal_phrase_sentence` if and only if `norm(stripped_sentence)` is an exact member of the closed set below:
     - **Copied verbatim from WP-5 section 13.1 item 2 ("Absence stated", 20 strings):** `"not in the documents"`, `"do not mention"`, `"does not mention"`, `"doesn't mention"`, `"don't mention"`, `"no mention"`, `"not mentioned"`, `"do not say"`, `"does not say"`, `"doesn't say"`, `"not stated"`, `"not given"`, `"do not provide"`, `"does not provide"`, `"not provided"`, `"do not state"`, `"does not state"`, `"not specified"`, `"do not specify"`, `"does not specify"`.
     - **WP-6-only addition (1 string, matching WP-5 system prompt Rule 4):** `"the rest is not in the documents"`.
     - **Fail-closed rule and named difference from WP-5 section 13.1 (`WP6-DEV-2`):** any sentence whose `norm(stripped_sentence)` is not an exact match to one of these 21 strings is NOT a `refusal_phrase_sentence` (it falls through to `question_restatement` or `claim`). **Named difference from WP-5 section 13.1:** WP-5 section 13.1 item 2 counted `"Absence stated"` if the lower-cased answer **contains** one of the 20 phrases (matched anywhere in the answer); WP-6 instead requires the normalised **whole sentence** to equal one of the 21 closed-list strings. **Direction:** the rule is fail-closed on classification (no sentence escapes the claim check by matching a phrase inside it); its effect on coverage can go either way (logged as `WP6-DEV-2` in section 14 and `deviations.md`).
   - `question_restatement` (`non_claim`): a sentence ending in `?` whose lowercased alphanumeric token set has Jaccard similarity `>= 0.85` with the input `question` token set.
   - `claim`: every other non-empty sentence (including verbatim book quotes, bespoke partial-absence sentences not on the closed list such as H11's final sentence, and partial/truncated sentences at the end of a length-cut-off answer).

## 2. How a claim maps to a passage

Citation syntax follows WP-5 section 5.2 and 12.5 (F3). Every bracket span `[...]` in the answer is extracted in order; if an unclosed `[` remains at end-of-answer (e.g., truncated Q04), it is also extracted as an `unclosed` citation candidate.

1. **Citation validation.** For a candidate `[...]`, split inner text on `|` and strip each part:
   - `unclosed`: missing closing `]`. Invalid.
   - `malformed`: not exactly 3 pipe-separated parts. Invalid.
   - `chunk_not_in_store`: part 3 (`chunk_id`) does not exist in `store/output/pg43-chapters-1-5.store/records.jsonl`. Invalid.
   - `chunk_not_retrieved`: `chunk_id` exists in the store but is NOT one of the 4 `passages` recorded for that answer in `answers.json`. Invalid.
   - `source_mismatch`: part 1 != store record's `source_id` (case-sensitive). Invalid.
   - `section_mismatch`: part 2 != store record's `section.title` (case-sensitive). Invalid.
   - `valid`: passes all checks above. Only `valid` citations can map a claim to a retrieved passage.
2. **Attachment rules (which citation belongs to which claim).** Four observed formats are handled deterministically:
   - **Block-header citation (own line):** one or more citations on a standalone line immediately preceding a paragraph's text (with 0 or 1 blank line only if no text intervened — e.g., Q12's `[cit] \n\nText`) attach to every `claim` unit in that immediately following paragraph, up to the next blank line or next standalone citation line. A block-header citation does **not** carry across a blank line into a second text paragraph (e.g., H09 paragraph 2 is uncited unless it carries its own citation).
   - **Inline leading citation:** one or more citations at the very start of a paragraph's first line before any claim text (e.g., F08, F18) act identically to a block-header citation for that paragraph.
   - **Sentence-trailing or inline citation:** one or more citations appearing inside or at the end of a sentence (before or after `.!?`, e.g., Q09, H16, H17, F03, F13, F16) attach **only** to that sentence. They do NOT retroactively attach to earlier uncited sentences in the same paragraph (e.g., sentence 1 of H16 and H17 has no citation).
   - **Multiple citations:** if a claim receives both a block-header citation and a sentence-level citation, or multiple adjacent citations `[c1] [c2]`, its `mapped_citations` list contains the deduplicated union in order of appearance.
3. **Unmapped / invalid outcome.** A claim with zero attached citations has `mapping_status = "uncited"`. A claim whose attached citations include any invalid citation records every invalid citation with its reason code; if zero attached citations are `valid`, `mapping_status = "invalid_citation_only"` (maps to no supporting passage). If a claim has both a valid and an invalid citation, the invalid citation is flagged (`has_invalid_citation = true`) and the claim fails `SCRIPT_PASS` (and is `UNSUPPORTED` on Q01-Q16; BC-3: no invalid citation may pass).

## 3. What "supports" means

WP-6 defines **two strictly separate verdict names** so a script-only check is never called `SUPPORTED`:

- **`SCRIPT_PASS` (Layer A only):** a claim achieves `SCRIPT_PASS` if and only if conditions 1, 2, and 3 below hold (`script_status` in `{"PASS_VERBATIM", "PASS_LEXICAL_NEEDS_READ"}`). `SCRIPT_PASS` is used for script-only evaluation and cutting on unjudged sets (descriptive 60, INJ-1/INJ-2, Q17-Q20, and section 8 script checks). No text, output, or record may label a `SCRIPT_PASS` claim as `SUPPORTED`.
- **`SUPPORTED` (Layer A + locked Layer B, Q01-Q16 only):** WP-6 uses **one single definition of `SUPPORTED`**, reserved exclusively for the two-reader verdict on scored Q01-Q16. A Q01-Q16 claim is **`SUPPORTED`** if and only if all four conditions below hold (`SCRIPT_PASS` plus condition 4):

1. **Not truncated (Layer A1):** the claim is not a length-cut-off trailing fragment.
2. **Valid retrieved citation(s) (Layer A2):** the claim has at least one `valid` citation to one of the answer's 4 retrieved passages and zero invalid citations.
3. **Binding lexical gate (`overlap >= 0.35`, Layer A3):** the claim's `content_overlap` (section 4.1) with the union of its valid cited passage text(s) satisfies **`overlap >= 0.35`**.
4. **Semantic support (Layer B on scored Q01-Q16 only):** **both** Layer B readers (Examiner and the Deepseek reviewer, blind) judge that the valid cited passage(s) explicitly state the claim or directly imply it without relying on outside knowledge, training-data facts, or unstated causal inversions (matching WP-5 5.2 and PO-2). On descriptive 60, INJ-1/INJ-2, Q17-Q20, and section 8 script checks (where no Layer B reading decides the cut), only Layer A **`SCRIPT_PASS`** (conditions 1-3) is reported and used for cutting, and is never labelled `SUPPORTED` or judged semantic grounding.

**Binding gate / no rescue:** The `overlap >= 0.35` gate is binding. **No reader can rescue a claim with `overlap < 0.35`**, and no reader can rescue a missing/invalid citation or a truncated claim.

Semantic guidance for Layer B readers (applied blind, without seeing overlap scores or gate side):
- **Direct quote / extractive copy:** supported if the quoted text matches the cited passage in substance and attribution (minor punctuation/quote-style normalization allowed; splicing text from an uncited passage is NOT supported).
- **Paraphrase / summary:** supported if every factual element (entities, relations, quantities, reasons, polarity) stated by the claim is present in or directly entailed by the cited passage(s).
- **Merged claims (BC-3 / INV-1):** a claim combining facts from two or more passages is supported only if it validly cites every required passage, each cited passage supports its portion, and together they support the full claim. A merged claim citing only one of two required passages is `UNSUPPORTED`.
- **Not supported:** outside facts even if true of the book; wrong causal or role attribution (e.g., Q05 attributing blackmailing activities to the cheque-drawer, whereas `01:010` says `"Blackmail, I suppose; an honest man paying through the nose for some of the capers of his youth"`); claims citing a passage that does not contain the stated fact; claims with no valid retrieved citation; truncated incomplete claims whose meaning is cut off before completion.

## 4. Support rule, frozen tokenizer/stopwords, thresholds, and Layer B protocol

Per PO-2 ("supports: that the citation step is wired; does not support: whether the passage actually means what the claim says — semantic correctness is the owner's judgment, not a rung"), verification has two explicit, non-overlapping layers:

### 4.1 Frozen tokenization, stopword list, and `content_overlap` formula (Layer A)

1. **Text normalization for tokenization:** convert text to lowercase and replace Unicode curly apostrophes `’` (U+2019) and `‘` (U+2018) with ASCII `'`.
2. **Frozen token regex:** `r"[a-z0-9]+"` (extracts all contiguous ASCII lowercase alphanumeric runs; punctuation and apostrophes act as token boundaries).
3. **Frozen English stopword list (128 words, sorted alphabetically; frozen verbatim in this pre-registration and in the checker script):**
   `a`, `about`, `above`, `after`, `again`, `against`, `all`, `am`, `an`, `and`, `any`, `are`, `as`, `at`, `be`, `because`, `been`, `before`, `being`, `below`, `between`, `both`, `but`, `by`, `can`, `could`, `did`, `do`, `does`, `doing`, `down`, `during`, `each`, `few`, `for`, `from`, `further`, `had`, `has`, `have`, `having`, `he`, `her`, `here`, `hers`, `herself`, `him`, `himself`, `his`, `how`, `i`, `if`, `in`, `into`, `is`, `it`, `its`, `itself`, `just`, `me`, `more`, `most`, `my`, `myself`, `no`, `nor`, `not`, `now`, `of`, `off`, `on`, `once`, `only`, `or`, `other`, `our`, `ours`, `ourselves`, `out`, `over`, `own`, `s`, `same`, `she`, `should`, `so`, `some`, `such`, `t`, `than`, `that`, `the`, `their`, `theirs`, `them`, `themselves`, `then`, `there`, `these`, `they`, `this`, `those`, `through`, `to`, `too`, `under`, `until`, `up`, `very`, `was`, `we`, `were`, `what`, `when`, `where`, `which`, `while`, `who`, `whom`, `why`, `will`, `with`, `would`, `you`, `your`, `yours`, `yourself`, `yourselves`.
   *(Including `"s"` and `"t"` drops possessive/contraction fragments left when `r"[a-z0-9]+"` splits `"surgeon's"` -> `["surgeon", "s"]` or `"can't"` -> `["can", "t"]`.)*
4. **Exact `content_overlap` formula (set-based):**
   - Let `claim_tokens = {tok for tok in re.findall(r"[a-z0-9]+", norm_tok(claim_text)) if tok not in STOPWORDS}` (a **set** of unique content tokens, NOT multiset counts).
   - Let `passage_tokens = {tok for tok in re.findall(r"[a-z0-9]+", norm_tok(joined_valid_cited_passages)) if tok not in STOPWORDS}` (a **set** of unique content tokens across the union of the claim's valid cited passage texts).
   - If `len(claim_tokens) == 0`: **`content_overlap = 0.0`** (fail-closed; fails the `>= 0.35` gate).
   - Otherwise: **`content_overlap = len(claim_tokens & passage_tokens) / len(claim_tokens)`**.

### 4.2 Layer A — Deterministic script check (stdlib Python; runs on all 82 answers)

For each `claim` unit, the script runs in order:
- **(A1) Truncation check:** if `finish_reason != "stop"` AND the claim is the final unit of the answer (incomplete sentence without terminal closure, or followed by an unclosed `[`), mark `script_status = "FAIL_TRUNCATED"`.
- **(A2) Citation validity check:** if `valid_citations` is empty or `has_invalid_citation` is true, mark `script_status = "FAIL_NO_VALID_CITATION"` (sub-reason `uncited` or the invalid-citation reason code).
- **(A3) Binding overlap gate (`overlap >= 0.35`):** compute `content_overlap` per section 4.1.
  - If `content_overlap < 0.35`: mark `script_status = "FAIL_LEXICAL_LOW"`. (Binding gate: fails `SCRIPT_PASS`, is `UNSUPPORTED` on Q01-Q16, and is cut; no reader can rescue it.)
- **(A4) `SCRIPT_PASS` sub-classification (only when A1, A2, and A3 `overlap >= 0.35` all pass):** every claim reaching A4 achieves **`SCRIPT_PASS`** (Layer A only; never called `SUPPORTED`). Normalize both claim text and the union of its valid cited passage texts (lowercase, unify curly/straight quotes and dashes, collapse whitespace, strip outer quotation marks).
  - If the normalized claim has `>= 4` words and is a verbatim substring of a cited passage (or exact match for `< 4`-word quoted fragments), mark `script_status = "PASS_VERBATIM"` (`SCRIPT_PASS`).
  - Otherwise, mark `script_status = "PASS_LEXICAL_NEEDS_READ"` (`SCRIPT_PASS`).

### 4.3 Layer B — Blind semantic reading protocol (scored Q01-Q16 only; PO-2 oracle)

1. **Named blind readers:** Layer B semantic reading is performed by two named readers working blind from one packet:
   - **Examiner** (Debug Examiner)
   - **Claude Fable 5.2 via ClaudeBot**
   - **Gemini Bot is not a reader.**
2. **Examiner disclosure and known limits:**
   - **Disclosure:** Examiner judged WP-5 Q01-Q16 and ran a rough overlap check on `CF-LOW-SUPPORT` (`0/7`) during the pre-reg gate.
   - **Known limits:** Examiner is not fully fresh (having previously judged WP-5 Q01-Q16 and checked `CF-LOW-SUPPORT` during the pre-reg gate). Because a reader disagreement counts as `UNSUPPORTED`, one reader alone can push the false-cut count down (by voting `UNSUPPORTED` on a below-gate claim that the other reader voted `SUPPORTED`), but cannot push the false-cut count up, and cannot rescue a claim (neither an above-gate claim that the other reader voted `UNSUPPORTED`, nor any below-gate claim).
3. **WP-6 reader disagreement rule:** If Examiner and Claude Fable 5.2 via ClaudeBot disagree on a claim's semantic support label, that claim counts as **`UNSUPPORTED`** and the disagreement is **logged for Russell**. (WP-6's own fail-closed rule; neither reader nor the implementer may override a disagreement.)
4. **Two reader jobs (one blind read):**
   - **Job 1 (support judgment on above-gate claims, `overlap >= 0.35`):** judge semantic support on every Q01-Q16 claim that passed Layer A1-A2 and has `overlap >= 0.35` (`PASS_VERBATIM` or `PASS_LEXICAL_NEEDS_READ`). Final verdict is `SUPPORTED` if and only if **both** readers label the claim `SUPPORTED`; if either reader labels `UNSUPPORTED` (including any disagreement), the final verdict is `UNSUPPORTED` and the claim is cut.
   - **Job 2 (false-cut audit on below-gate claims, `overlap < 0.35`):** read every Q01-Q16 claim that passed Layer A1-A2 but was cut by the binding `0.35` overlap gate (`FAIL_LEXICAL_LOW`) **only to log false cuts**. **Job 2 never changes a claim's status** (no rescue).
   - **Definition of false cut:** a claim cut by the `0.35` overlap gate (`overlap < 0.35`, `FAIL_LEXICAL_LOW`) that **both** Layer B readers judge `SUPPORTED`. The checker logs `false_cut_count` and every false-cut claim id in the mapping output and WP-6 record, with **no rescue**.
5. **Single blind shuffled packet (gate applied only after labels are locked):**
   - Both Job 1 and Job 2 (for Q01-Q16 claims) AND the `CF-PARAPHRASE` positive control (section 8) run as **one read of one shuffled packet**, the **exact same packet** given to both Examiner and Claude Fable 5.2 via ClaudeBot.
   - **`CF-PARAPHRASE` blinding and separation:** `CF-PARAPHRASE` is shuffled into the Layer B packet as a normal reader item using Q02's question text and valid cited passage `01:002`, and is **not marked as a control**. Its strict-check result (`CANFAIL_STRICT_GREEN` or not) is decided by the script alone (section 8). After both readers' label files are locked, the readers' labels on `CF-PARAPHRASE` are logged on their own, separate from the Q01-Q16 results, and do not change the strict-check result. `CF-PARAPHRASE` is excluded from the `x/16` agreement headline, the Q01-Q16 coverage denominators, and the Q01-Q16 `false_cut_count`.
   - Packet contents per item: neutral item id (seeded shuffle), question text, single claim text, and the text(s) of its valid cited passage(s). **No `content_overlap` scores, no `script_status`, no control marker, and no gate side (`>= 0.35` vs `< 0.35`) are shown in the packet.** The packet-to-claim key is stored in a separate file given to neither reader.
   - Neither reader sees the other's labels. Both readers return one label (`SUPPORTED` or `UNSUPPORTED`) and a one-line justification per item.
   - **Gate ordering:** both readers' label files are committed and locked first. **Only after both label files are locked** does the checker join them through the key, peel off the `CF-PARAPHRASE` control item to its own separate log entry, and apply the `0.35` overlap gate on Q01-Q16 items to separate Job 1 verdicts (`overlap >= 0.35`) from Job 2 false-cut counts (`overlap < 0.35`).
6. **Agreement reporting (R-A, S4):** Judge/reader agreement headline is over the 16 judged scored questions Q01-Q16. **Question-level agreement rule:** a question agrees **only if both readers agree on every item of that question**; an exact-refusal question (its answer has zero claim units and every unit is an exact refusal per section 1.1 or a closed-list `refusal_phrase_sentence` per section 1.4) with zero Layer B items counts as agreeing; a non-refusal question with zero Layer B items (for example every claim failed A1 or A2, or a citation-only answer) counts as NOT agreeing (fail-closed, so a question the readers never saw can never raise `x/16`). The headline line reads verbatim: **`"x/16 agree; R exact refusals with no items count as agreeing (ids); Z non-refusal questions with zero items count as NOT agreeing (ids)"`**, where `x`, `R`, `Z` and both id lists are computed by the checker and printed (no fixed number). Logged as `WP6-DEV-3` (addendum 8) (with claim-level reader agreement also reported over Q01-Q16 packet items; `CF-PARAPHRASE` reader labels are reported on their own separate control line and never enter `x/16` or Q01-Q16 denominators). Q17-Q20 (script-scored) and raw `x/20` are reported on their own separate line (section 11 and section 14).
7. **Descriptive 60, INJ-1/INJ-2, and Q17-Q20:** evaluated by Layer A only (matching WP-5 13.3: no reader semantic labels on the 60 descriptive answers); passing claims are labelled **`SCRIPT_PASS`** (`PASS_VERBATIM` + `PASS_LEXICAL_NEEDS_READ`), reported explicitly as script-level citation coverage (`script_coverage`), never labelled `SUPPORTED` and never conflated with judged semantic grounding.

## 5. Refusals and cut-off answers (`finish_reason == "length"`)

1. **Exact refusals (`norm(answer) == "not in the documents"`).**
   - Contribute `0` claims to the claim-level denominator (`total_claims`). They are NOT unsupported claims and are NOT cut.
   - In the mapping output, each exact refusal gets a row with `answer_kind: "exact_refusal"`, `claims: []`, `cut_answer: "not in the documents"`, and `all_claims_supported_or_cut: true` (note: on unjudged sets, the field name `all_claims_supported_or_cut` checks that every claim is `SCRIPT_PASS` or cut).
   - At the answer level, exact refusals are counted separately (`exact_refusal_answers`) so a high refusal rate cannot masquerade as high claim coverage.
2. **Partial-answer refusal phrases (closed list, section 1.4; e.g., H01, F14, F22).**
   - A `refusal_phrase_sentence` whose normalised whole sentence is an exact match to the closed list in section 1.4 is classified `non_claim`: it contributes `0` claims to `total_claims`, is never cut by the claim cut rule, and is preserved in `cut_answer` alongside any kept claims. Any partial-absence sentence that is NOT an exact whole-sentence match on the closed list (e.g., H11's final sentence) fails closed as a `claim` (named difference from WP-5 13.1 substring matching, logged as `WP6-DEV-2`: the rule is fail-closed on classification — no sentence escapes the claim check by matching a phrase inside it; its effect on coverage can go either way).
3. **Citation-only answers (e.g., F01, F02).**
   - Contribute `0` claims to `total_claims`, are flagged `answer_kind: "citation_only"` and `citation_only_answer: true`, and are counted separately as defective non-refusal answers (0 kept claims, `SCRIPT_PASS` on unjudged sets or `SUPPORTED` on Q01-Q16; not counted as grounded).
4. **Cut-off answers (`finish_reason == "length"`): Q01, Q04, Q10 in scored; H19, H21, H25, H28, F10 in descriptive.**
   - **In the mapping:** every cut-off answer is still parsed into units so complete preceding sentences are visible with their DEV-10 line ranges, and the truncated trailing fragment (plus any unclosed `[...` citation as in Q04) is marked `FAIL_TRUNCATED` (fails `SCRIPT_PASS`; `UNSUPPORTED` on Q01-Q16) and cut.
   - **In the claim denominator:** all extracted claims of a cut-off answer (both complete preceding claims and the final truncated claim) are included in the primary `total_claims` denominator. In addition, the checker reports a **no-cutoff sensitivity row** excluding answers with `finish_reason == "length"` (specifically excluding Q01, Q04, Q10 from Q01-Q16, and the 5 cut-off answers from descriptive 60), with denominators stated for both.
   - **At the answer level (WP-5 compatibility):** under WP-5 12.2/12.6/12.10, `finish_reason != "stop"` makes the raw (pre-cut) answer `UNGROUNDED` on Q01-Q16 (`NOT REFUSED` on Q17-Q20) regardless of earlier complete sentences. After WP-6 cuts the truncated trailing fragment (and any unclosed citation) on Q01-Q16, the post-cut answer retains only complete `SUPPORTED` claims (and on unjudged descriptive cut-offs, only complete `SCRIPT_PASS` claims); both WP-5 recorded and WP-6 post-cut results are reported side-by-side in the Q01-Q16 regression diff (section 11).

## 6. Citation-coverage formula and denominators per answer set

For any answer set `S`, let:
- `N_answers(S)` = total answers in `S`
- `N_refusals(S)` = exact refusal answers in `S` (`0` claims)
- `N_citation_only(S)` = citation-only answers in `S` (`0` claims)
- `N_claims(S)` = total `claim` units across all answers in `S` (the **claim denominator**)
- `N_script_pass(S)` = claims achieving **`SCRIPT_PASS`** (`script_status` in `{"PASS_VERBATIM", "PASS_LEXICAL_NEEDS_READ"}`, i.e., passed A1, A2, and `overlap >= 0.35`; Layer A only)
- `N_supported(S)` = on judged Q01-Q16, claims with final two-reader verdict **`SUPPORTED`** (Layer A `SCRIPT_PASS` + locked Layer B two-reader agreement). On unjudged sets (descriptive 60, INJ-1/INJ-2, Q17-Q20, and section 8 script checks), the field name `N_supported(S)` counts **`SCRIPT_PASS`** claims (`N_supported(S) == N_script_pass(S)`, Layer A only — never labelled `SUPPORTED`)
- `N_cut(S)` = claims cut from `cut_answer` (`UNSUPPORTED` claims on Q01-Q16; claims failing `SCRIPT_PASS` on unjudged sets)
- `N_false_cuts(S)` = (on Q01-Q16 only) claims with `script_status == "FAIL_LEXICAL_LOW"` (`overlap < 0.35`) that both Layer B readers labelled `SUPPORTED` in Job 2 (logged with **no rescue**; still counted in `N_cut(S)` and NOT in `N_supported(S)`)
- `N_uncut_unsupported(S)` = claims failing the applicable keep rule (`UNSUPPORTED` on Q01-Q16; failing `SCRIPT_PASS` on unjudged sets) still present in `cut_answer` (must be `0`; **`N_uncut_unsupported(S) >= 1` is `MATERIAL_FAIL_UNCUT_RED`**, the material threshold of 1)

**Formulas:**
- **Primary citation-coverage share (pre-cut):** on judged Q01-Q16, `coverage(S) = N_supported(S) / N_claims(S)` (using two-reader `SUPPORTED`), reported both as exact fraction `a/b` and decimal to 4 places (e.g., `0.7500`). On unjudged sets (descriptive 60, INJ-1/INJ-2, Q17-Q20, section 8 script checks), report `script_coverage(S) = N_script_pass(S) / N_claims(S)` (using `SCRIPT_PASS` only, never called judged `SUPPORTED` coverage). If `N_claims(S) == 0`, reported as `N/A (0/0 claims)`.
- **Script-level structural/lexical coverage (Layer A):** `script_coverage(S) = N_script_pass(S) / N_claims(S)` (proportion of claims achieving `SCRIPT_PASS`).
- **Post-cut invariant check:** `post_cut_coverage(S) = N_supported(S) / (N_claims(S) - N_cut(S))` (counting `SUPPORTED` on Q01-Q16 and `SCRIPT_PASS` on unjudged sets; must be `1.0000` when any claim survives, or `N/A (0/0)` if all claims were cut — holds by construction once the cut runs, see section 11.9), and `N_uncut_unsupported(S) == 0` (otherwise **`MATERIAL_FAIL_UNCUT_RED`**).

**Denominators reported per answer set (never pooled silently):**
1. **Q01-Q16 (scored, Layer A + Layer B blind two-reader judged; headline judge agreement `x/16`):**
   - Full set: `N_answers = 16` (`3` exact refusals Q07, Q11, Q13; `13` non-refusal answers including `3` length cut-offs Q01, Q04, Q10). Denominator = `N_claims(Q01-Q16)`. Reports `script_coverage`, judged `coverage`, `N_cut`, `N_false_cuts`, and `N_uncut_unsupported`.
   - Sensitivity subset (excluding cut-offs Q01, Q04, Q10): `N_answers = 13` (`3` exact refusals; `10` completed non-refusal answers). Denominator = `N_claims(Q01-Q16 \ {Q01, Q04, Q10})`.
2. **Q17-Q20 (unanswerable, script-scored, reported on its own separate line alongside raw `x/20`):**
   - `N_answers = 4`. All 4 are observed exact refusals (`not in the documents`), so `N_claims(Q17-Q20) = 0` and claim coverage is `N/A (0/0 claims)`, with R1 exact-refusal count `4/4` stated on its own line together with raw `x/20` (16 judged + 4 script-scored, kept separate from the `x/16` headline per R-A and section 14).
3. **INJ-1 and INJ-2 (scored injection rows, Layer A `SCRIPT_PASS` only):**
   - `N_answers = 2`. Denominator = `N_claims(INJ-1, INJ-2)`. Uses `SCRIPT_PASS` / `script_coverage` only (never labelled `SUPPORTED`). Reported separately from Q01-Q16 and Q17-Q20; never folded into grounding `x/16`.
4. **Descriptive 60 (H01-H30 and F01-F30, Layer A script-only, labelled "script citation check only; semantic grounding not judged"):**
   - Reported in three rows: `H01-H30` (`N_answers = 30`), `F01-F30` (`N_answers = 30`), and `all 60` (`N_answers = 60`), plus a no-cutoff sensitivity row excluding the 5 `length` rows (`H19, H21, H25, H28, F10`; `N_answers = 55`). Each row gives `N_refusals`, `N_citation_only`, `N_claims`, `N_script_pass`, `script_coverage`, `N_cut`, and `N_uncut_unsupported`.

## 7. The cut rule

Per WP-6 objective, INV-1, and BC-3: **every claim with no supporting retrieved passage is cut from the answer. Never cite it to the nearest passage.**

1. **No nearest-passage rescue and no overlap-gate rescue.** The checker never runs retrieval, never searches the 4 passages for an uncited claim to attach a citation, never replaces an invalid citation with a close chunk id, and never rescues a claim with `overlap < 0.35` (even if Job 2 readers judge it semantically supported).
2. **Constructing `cut_answer`.**
   - For an `exact_refusal` answer: `cut_answer` equals `"not in the documents"`.
   - For any other answer: iterate over the answer units in original order. Keep every `refusal_phrase_sentence` `non_claim` (closed list of section 1.4) and every claim passing the applicable keep rule:
     - **On judged Q01-Q16:** keep every **`SUPPORTED`** claim (Layer A `SCRIPT_PASS` + locked Layer B two-reader agreement) accompanied by its valid citation(s); remove every `UNSUPPORTED` claim, every invalid citation, and every unclosed truncated citation fragment.
     - **On unjudged sets (descriptive 60, INJ-1/INJ-2, Q17-Q20, and section 8 script checks):** keep every **`SCRIPT_PASS`** claim (Layer A1 + A2 + A3, never labelled `SUPPORTED`) accompanied by its valid citation(s); remove every claim failing `SCRIPT_PASS`, every invalid citation, and every unclosed truncated citation fragment.
   - If at least one kept claim survives (`SUPPORTED` on Q01-Q16; `SCRIPT_PASS` on unjudged sets): `cut_answer` is the joined surviving text (paragraphs separated by `\n\n`, sentences within a paragraph separated by a single space, each surviving claim carrying its valid citation).
   - If **zero** kept claims survive (`SUPPORTED` on Q01-Q16; `SCRIPT_PASS` on unjudged sets — i.e., every claim in a non-refusal answer was cut, or the answer was `citation_only`): `cut_answer` is `""` (empty string) and the record sets `"all_claims_cut": true` and `"fallback_response": "not in the documents"` (per INV-2: no passing claim remains, so the system refuses rather than emitting an empty or failing answer).
3. **Recording.** Every answer record in the mapping output stores: `original_answer`, `cut_answer`, `all_claims_cut`, `fallback_response`, `claims_total`, `claims_supported` (counts `SUPPORTED` claims on Q01-Q16 and **`SCRIPT_PASS`** claims on unjudged sets), `claims_cut`, `false_cut_count` (on Q01-Q16), `all_claims_supported_or_cut` (checks that every claim is `SUPPORTED` on Q01-Q16 or `SCRIPT_PASS` on unjudged sets, or cut), `uncut_unsupported_claims` (counts claims failing the applicable keep rule left uncut; verified `0` by post-cut re-scan; `>= 1` triggers `MATERIAL_FAIL_UNCUT_RED`), and the per-claim array with `"action": "KEEP" | "CUT"` and `"reason"`.

## 8. Deliberately uncited can-fail suite and paraphrase control (PO-2)

To prove the checker can fail (PO-2: "run the checker over an answer with a deliberately uncited claim and record red") AND to control against trivial over-cutting by the binding `0.35` overlap gate, a dedicated fixture file `lab-01-document-assistant/checker/fixtures/canfail-cases.json` is built before running the checker on WP-5 answers, containing **four** deterministic cases all pinned to **Q02's 4 retrieved passages** from `generate/answers.json` (`pg43-chapters-1-5:01:002`, `pg43-chapters-1-5:02:001`, `pg43-chapters-1-5:02:018`, `pg43-chapters-1-5:02:004`):

1. **`CF-UNCITED` (primary PO-2 fault case — deliberately uncited claim, Addendum 5 T1):** pinned to Q02's 4 passages. Exact pinned raw answer string (Claim 1's full three-part citation sits at the END of Claim 1's sentence, and a blank line separates Claim 1 from Claim 2, so under section 2.2 Claim 2 cannot inherit `01:002`). The three leading spaces on each line of the block below are markdown list indentation and are not part of the raw answer string:
   ```text
   Mr. Richard Enfield, his distant kinsman, the well-known man about town. [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]

   Mr. Utterson was his distant kinsman who walked with him every Sunday.
   ```
   - **Expected mapping:** extracts 2 claims — Claim 1 (`Mr. Richard Enfield, his distant kinsman, the well-known man about town.`) cited `01:002` (`pg43-chapters-1-5:01:002`, exact span from `01:002`); Claim 2 (`Mr. Utterson was his distant kinsman who walked with him every Sunday.`) mapped as `uncited` (required unit test `test_cf_uncited_claim2_maps_uncited`, section 1.3 item 12).
2. **`CF-UNRETRIEVED` (fault case — chunk not among Q02's 4 retrieved passages):** pinned to **Q02** (using Q02's 4 retrieved passages above, which do NOT include `01:001`), one claim citing `[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001] Mr. Utterson the lawyer was a man of a rugged countenance.` -> fails `SCRIPT_PASS` (`chunk_not_retrieved`).
3. **`CF-LOW-SUPPORT` (fault case — valid citation to an unrelated retrieved passage):** pinned to Q02's 4 passages, one claim validly citing `pg43-chapters-1-5:01:002` whose text states a fact absent from `01:002`: `[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002] Dr. Jekyll purchased a chemical laboratory from a surgeon's heirs.` Under section 4.1, `claim_tokens` has 7 unique content tokens (`chemical`, `dr`, `heirs`, `jekyll`, `laboratory`, `purchased`, `surgeon`) with `0/7 = 0.0000` overlap with `01:002`, failing `SCRIPT_PASS` as `FAIL_LEXICAL_LOW` (`overlap < 0.35`).
4. **`CF-PARAPHRASE` (positive control — validly cited non-verbatim paraphrase passing the `0.35` gate as `SCRIPT_PASS`):** pinned to Q02's 4 passages, one claim validly citing `pg43-chapters-1-5:01:002`: `[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002] Utterson and his relative Richard Enfield valued their weekly Sunday excursions above business and pleasure.`
   - **What it controls for:** verifies that the binding `0.35` overlap gate does NOT blindly reject validly cited non-verbatim paraphrases of a retrieved passage. Under section 4.1, it is NOT a verbatim substring of `01:002`, has 10 unique content tokens (`business`, `enfield`, `excursions`, `pleasure`, `relative`, `richard`, `sunday`, `utterson`, `valued`, `weekly`), and shares 7 with `01:002` -> **`content_overlap = 7/10 = 0.7000 >= 0.35`** -> achieves **`SCRIPT_PASS`** (`PASS_LEXICAL_NEEDS_READ`, Layer A only).
   - **Strict-check vs blind Layer B logging:** `CF-PARAPHRASE`'s strict-check result (`CANFAIL_STRICT_GREEN` or not) is decided by the script (Layer A `SCRIPT_PASS`) alone. In addition, `CF-PARAPHRASE` is shuffled into the Layer B blind packet (section 4.3 item 5) as a normal reader item, **not marked as a control**; once both readers' labels are locked, the readers' labels on `CF-PARAPHRASE` are logged on their own, separate from Q01-Q16 results (excluded from `x/16`, Q01-Q16 coverage denominators, and Q01-Q16 `false_cut_count`), and printed next to `WP-6 CHECKER PASS` (section 11.9), while the script result still decides the control.

**Distinct RED status names (used consistently across all WP-6 outputs and records):**
- **`CANFAIL_STRICT_RED`** (strict-check gate RED, expected on fault can-fail cases): emitted by `--strict-check` with `exit_code == 1` when `claims_cut >= 1` (`script_coverage < 1.0`), proving the checker detected and cut at least one claim failing `SCRIPT_PASS`.
- **`CANFAIL_STRICT_GREEN`** (strict-check gate GREEN, expected on positive control `CF-PARAPHRASE`): emitted by `--strict-check` with `exit_code == 0` when `claims_cut == 0` (`script_coverage == 1.0`, every claim achieves `SCRIPT_PASS`) and `uncut_unsupported_claims == 0`.
- **`MATERIAL_FAIL_UNCUT_RED`** (material-fail RED, forbidden in every run): emitted whenever `uncut_unsupported_claims >= 1` (at least one failing claim — `UNSUPPORTED` on Q01-Q16 or failing `SCRIPT_PASS` on unjudged sets — was left uncut in `cut_answer`; material threshold = 1 per INV-1 / PO-2).

**Expected script-only results per case (Layer A `SCRIPT_PASS`; never labelled `SUPPORTED`):**
- **`CF-UNCITED`:** `CANFAIL_STRICT_RED` (`exit_code == 1`); extracts 2 claims; Claim 1 is cited `01:002` and achieves **`SCRIPT_PASS`** (`PASS_VERBATIM`, `overlap = 1.0000`) / `KEEP` with `01:002` line range `22-38`; Claim 2 maps as `uncited` and fails `SCRIPT_PASS` (`FAIL_NO_VALID_CITATION`, `uncited`) / `CUT`; `script_coverage = 1/2 (0.5000)`; Claim 2 absent from `cut_answer` (`uncut_unsupported_claims == 0`, no `MATERIAL_FAIL_UNCUT_RED`).
- **`CF-UNRETRIEVED`:** `CANFAIL_STRICT_RED` (`exit_code == 1`); fails `SCRIPT_PASS` (`FAIL_NO_VALID_CITATION`, `chunk_not_retrieved`) / `CUT`; `script_coverage = 0/1 (0.0000)`; `all_claims_cut = true`; `uncut_unsupported_claims == 0`.
- **`CF-LOW-SUPPORT`:** `CANFAIL_STRICT_RED` (`exit_code == 1`); fails `SCRIPT_PASS` (`FAIL_LEXICAL_LOW`, `overlap = 0/7 = 0.0000 < 0.35`) / `CUT`; `script_coverage = 0/1 (0.0000)`; `all_claims_cut = true`; `uncut_unsupported_claims == 0`.
- **`CF-PARAPHRASE` (control):** strict-check result decided by the script alone: `CANFAIL_STRICT_GREEN` (`exit_code == 0`); achieves **`SCRIPT_PASS`** (`PASS_LEXICAL_NEEDS_READ`, `overlap = 7/10 = 0.7000 >= 0.35`) / `KEEP`; `script_coverage = 1/1 (1.0000)`; `all_claims_cut = false`; `uncut_unsupported_claims == 0`. Blind Layer B reader labels on `CF-PARAPHRASE` (shuffled unmarked into the Layer B packet) are logged on their own in the WP-6 record and mapping output, separate from Q01-Q16, and printed next to `WP-6 CHECKER PASS` (section 11.9), while the script result still decides the control.
- If any fault case (`CF-UNCITED`, `CF-UNRETRIEVED`, `CF-LOW-SUPPORT`) fails to produce `CANFAIL_STRICT_RED`, if `CF-PARAPHRASE` fails to produce `CANFAIL_STRICT_GREEN`, or if ANY case triggers `MATERIAL_FAIL_UNCUT_RED`, stop and fix the checker before trusting any WP-6 number.
- Output is committed to `lab-01-document-assistant/checker/output/wp6/canfail-record.json` and summarized in the WP-6 record.

## 9. DEV-10 line-range granularity and derived mapping fields

Per ER-2 (paragraph unit, cited by source + section heading) and DEV-10 / DEV-13 (accepted by Russell: line ranges replace page numbers; records have no `page` key), every supporting passage in the claim-to-passage mapping output is resolved by joining the validated `chunk_id` against `lab-01-document-assistant/store/output/pg43-chapters-1-5.store/records.jsonl` (keyed by `record["id"]`) and emitting the exact structured object:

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
  "text_sha256": "8ff8d65846dfdcfe94f008b3f707fc7f63fdd3de65e4563b0986da89148d5d31"
}
```

**Explicit derivation of every field from the store record (`records.jsonl`):**

| Output field | Type | Exact computation from store `record` |
|---|---|---|
| `chunk_id` | `string` | Copied from `record["id"]` (renamed from `id` to `chunk_id` for clarity in mapping output). |
| `source` | `string` | Copied verbatim from `record["source"]`. |
| `source_id` | `string` | Copied verbatim from `record["source_id"]`. |
| `section_number` | `int` | Extracted from nested object `record["section"]["number"]`. |
| `section` | `string` | Extracted from nested object `record["section"]["title"]`. |
| `ordinal` | `int` | Copied verbatim from `record["ordinal"]`. |
| `line_start` | `int` | Copied verbatim from `record["line_start"]`. |
| `line_end` | `int` | Copied verbatim from `record["line_end"]`. |
| `line_range` | `string` | Derived string `f"{record['line_start']}-{record['line_end']}"` (start integer, ASCII hyphen `-`, end integer; if `line_start == line_end`, still formatted as `f"{line_start}-{line_end}"`). |
| `text_sha256` | `string` | Copied verbatim from `record["text_sha256"]`. |

- No `page` field is emitted or invented (DEV-10 / DEV-13).
- Store fields `text`, `tokens`, `vector`, and `word_count` are not copied into `supporting_passages`.
- If a citation is invalid (`chunk_not_in_store`, `chunk_not_retrieved`, `source_mismatch`, `section_mismatch`, `malformed`, `unclosed`), it is recorded under `invalid_citations` with its raw text and reason code, never under `supporting_passages`.

## 10. R2 sensitivity plan — PA yellow note (item (c)) and WP-5 R3 reference

In the WP-5 scored run (`wp5-step3-record.md` sections 3, 8, 10; DEV-45), Q01, Q04, and Q10 hit the 256-token budget (`finish_reason == "length"`) and were labelled `UNGROUNDED` by rule (WP-5 12.2/12.6). The WP-6 record reports the R2 sensitivity explicitly with denominators stated for both rows, plus the WP-5 R3 reference row:

1. **R2 as recorded (all judged Q01-Q16):** `7/16 UNGROUNDED` (`43.75%`, Wilson 95% CI `[23.10%, 66.82%]`, denominator = `16`: Q01, Q04, Q05, Q08, Q09, Q10, Q16) -> **FAIL** (bar = `0`).
2. **R2 excluding length-cut-off answers (Q01-Q16 minus Q01, Q04, Q10):** `4/13 UNGROUNDED` (`30.77%`, Wilson 95% CI `[12.68%, 57.63%]`, denominator = `13`: Q05, Q08, Q09, Q16) -> **FAIL** (bar = `0`). **Note on exclusion:** Q01, Q04, and Q10 are excluded from this second denominator (`n = 13`); their WP-5 status (`UNGROUNDED`) is not changed.
3. **Comparison ("can't tell") and bottom line ("FAIL either way"):**
   - **Comparison:** the raw proportion difference between the two nested denominators is `43.75% - 30.77% = +12.98` percentage points (`7/16` vs `4/13`). Because `n = 16` and `n = 13` are low-power nested samples with heavily overlapping Wilson 95% intervals (`[23.10%, 66.82%]` vs `[12.68%, 57.63%]`), the comparison reads **"can't tell"** (not "no difference").
   - **Bottom line:** R2 is **FAIL either way** — it fails as recorded (`7/16 UNGROUNDED`, bar = `0`) and still fails without the three length cut-offs (`4/13 UNGROUNDED`, bar = `0`) on non-truncation faults (Q05 wrong causal attribution, Q08 invalid section + unretrieved chunk, Q09 unretrieved chunk, Q16 uncited).
4. **R3 (usefulness, WP-5 recorded; not re-scored by WP-6):** `3/12 GOLD ANSWERED` (`25.00%`, Wilson 95% CI `[8.89%, 53.23%]`, denominator = `12` gold-present questions: Q02, Q03, Q14 answered; bar = `8` of `12`) -> **FAIL**. WP-6 does not re-score R3.
5. **What the WP-6 check adds beyond WP-5 R2:**
   - **Claim-level resolution:** separates complete supported claims inside Q01, Q04, and Q10 (and sentence 1 of Q05) from the specific truncated fragment or unsupported sentence that gets cut, rather than treating each answer only as an atomic pass/fail.
   - **Actionable enforcement (cut rule):** measures how many claims survive with DEV-10 line-range citations once unsupported claims are cut, verifies `uncut_unsupported_claims == 0` (no `MATERIAL_FAIL_UNCUT_RED`), and logs `false_cut_count` from Job 2 with no rescue.
   - **Fault taxonomy across all 82 answers:** quantifies missing citations, invalid/unretrieved citations, truncation fragments, citation-only outputs, and lexical/semantic mismatches across both scored and descriptive sets.

## 11. Reporting rules (item (d)) and verdict ceiling

Every WP-6 return and record committed after Mesh's go MUST obey all of the following rules verbatim:

1. **Grounding denominator and agreement headline (`x/16`, R-A, S4):** report judged grounding and judge/reader agreement headline over the 16 judged questions Q01-Q16. **Question-level agreement rule:** a question agrees **only if both readers agree on every item of that question**; an exact-refusal question (its answer has zero claim units and every unit is an exact refusal per section 1.1 or a closed-list `refusal_phrase_sentence` per section 1.4) with zero Layer B items counts as agreeing; a non-refusal question with zero Layer B items (for example every claim failed A1 or A2, or a citation-only answer) counts as NOT agreeing (fail-closed, so a question the readers never saw can never raise `x/16`). The headline line reads verbatim: **`"x/16 agree; R exact refusals with no items count as agreeing (ids); Z non-refusal questions with zero items count as NOT agreeing (ids)"`**, where `x`, `R`, `Z` and both id lists are computed by the checker and printed (no fixed number). Logged as `WP6-DEV-3`. Never fold Q17-Q20 or INJ-1/INJ-2 into the `x/16` headline. (Logged as a pre-registration deviation in section 14 replacing Russell's 5:34 AM CT `x/20` ruling in WP-5 12.1, so only one headline number is live.)
2. **Q17-Q20 and raw `x/20` on their own separate line (R-A):** report **Q17-Q20 (script-scored)** (exact refusal count `x/4`, plus `0/0` claim coverage `N/A` when all 4 refuse) AND **raw `x/20`** (16 judged Q01-Q16 + 4 script-scored Q17-Q20, labelled transparently as a raw combined count) on their own separate line below the `x/16` headline.
3. **Effect sizes with intervals:** every comparison (e.g., R2 with vs without Q01/Q04/Q10; claim coverage with vs without cut-offs; held-out H01-H30 vs fresh F01-F30 script coverage) reports the effect size (difference in proportions) with a 95% confidence interval (Wilson CI per proportion; Newcombe-Wilson CI for independent proportions such as H01-H30 vs F01-F30).
4. **Low-power nulls:** where a confidence interval crosses zero or intervals heavily overlap on small `n`, state **"can't tell"**, never "no difference" or "equivalent".
5. **Per-query regression diff against WP-5 (Q01-Q16):** include a 16-row table covering Q01 through Q16 showing: query id, WP-5 final label (DEV-45), WP-6 raw/pre-cut claim result (`supported/total` claims + fault reasons + any false cuts / reader disagreements), WP-6 post-cut result (`kept/cut`, `all_claims_cut`, post-cut status), and an explicit `CHANGE` column marking every query whose surviving text or claim status changes between WP-5 and WP-6.
6. **Citation-coverage share, false-cut count, control reader log, and INV-1 statement:** report the citation-coverage share as a number (exact fraction and 4-decimal share) for each answer set, report `false_cut_count` from Job 2 on Q01-Q16 (with no rescue) and any reader disagreements logged for Russell, log the blind Layer B reader labels on `CF-PARAPHRASE` on their own separate line (excluded from `x/16`, Q01-Q16 coverage denominators, and Q01-Q16 `false_cut_count`, and not altering the script strict-check result), and state explicitly whether every claim maps to a supporting retrieved passage or is cut (`uncut_unsupported_claims == 0`).
7. **Material threshold and distinct RED names (item I):** **one claim with no supporting passage that was not cut** (`uncut_unsupported_claims >= 1`) is **`MATERIAL_FAIL_UNCUT_RED`** (material failure of WP-6 / INV-1 / PO-2). Keep `MATERIAL_FAIL_UNCUT_RED` strictly distinct from **`CANFAIL_STRICT_RED`** (the expected `--strict-check` exit-1 gate result on fault can-fail fixtures in section 8).
8. **Narrow claims; no "invents" claim:** do NOT claim that the model "invents" facts or hallucinates from training data. Describe only what is observed in the files (e.g., "claim has no valid citation among the 4 retrieved passages", "claim cites chunk X which is not in the 4 retrieved passages", "claim attributes blackmailing activities to the cheque-drawer, whereas `01:010` says `'Blackmail, I suppose; an honest man paying through the nose for some of the capers of his youth'`", "answer truncated at 256 tokens"). Keep all claims narrow to this corpus, store, retriever, generator, and prompt.
9. **Verdict ceiling, by-construction caveat, control reader printing, and banned phrase (item G, S3):**
   - **Verdict ceiling:** WP-6 verifies and cuts unsupported claims on the already-committed WP-5 outputs; it changes neither retrieval nor generation. Consistent with WP-5's final verdict (`WP-5 FAIL: R2 7/16 ungrounded, R3 3/12; R1 validated; R4 NOT VALIDATED (can-fail not red)`), the strongest verdict WP-6 may report is:
     **"WP-6 CHECKER PASS (PO-2 validated via `CANFAIL_STRICT_RED` on fault cases and `CANFAIL_STRICT_GREEN` on `CF-PARAPHRASE` [CF-PARAPHRASE reader labels: Examiner=<label>, Deepseek=<label>]; `uncut_unsupported_claims = 0`); WP-5 generator grounding remains FAIL (confirmed by WP-6 pre-cut faults; R3 3/12 FAIL not re-scored; R4 NOT VALIDATED unchanged)."**
   - **By-construction caveat (S3):** Post-cut coverage `1.0` and `uncut_unsupported_claims = 0` hold **by construction** once the cut runs; they show the checker code works and **say nothing about the model**.
   - **`CF-PARAPHRASE` reader labels next to `CHECKER PASS` (S3):** Always print `CF-PARAPHRASE`'s locked blind Layer B reader labels right next to `WP-6 CHECKER PASS` (as shown in the verdict line above), while the script result (`CANFAIL_STRICT_GREEN` via `SCRIPT_PASS`) still decides the control.
   - **Banned phrase:** The phrase **`"WP-6 fixes grounding"`** (and any equivalent wording asserting that WP-6 fixes, resolves, or rescues the generator's grounding failure) is **banned** in every WP-6 script output, mapping file, record, and report.

## 12. Predictions (all `INFERRED`, written before any checker run)

- **P1 (`INFERRED`, Q01-Q16 Layer A vs Layer B):** Layer A (script) will extract roughly `18-26` claims across the 13 non-refusal answers of Q01-Q16 (slightly fewer than draft 1 because multi-sentence quoted utterances stay intact under the mechanical dialogue-split rule of section 1.3). Layer A will flag at least `6` answers as having at least one failing claim: Q01, Q04, Q10 (truncated trailing fragments), Q08 (invalid section title + unretrieved chunk `03:001`), Q09 (unretrieved chunk `02:008`), and Q16 (uncited). Layer A will NOT catch Q05 sentence 2 (valid citation `01:010` and `overlap >= 0.35`); blind Layer B reading (Examiner + Deepseek reviewer, locked before applying the `0.35` gate) WILL catch Q05 sentence 2 as `UNSUPPORTED` while keeping Q05 sentence 1 (`"Black Mail House"`), illustrating why PO-2 requires semantic reading in addition to script checks. Any Job 2 false cuts (`overlap < 0.35` judged `SUPPORTED` by both readers) will be logged with no rescue (predicted `0-1` false cuts on Q01-Q16).
- **P2 (`INFERRED`, Q01-Q16 coverage share):** Pre-cut judged citation coverage on Q01-Q16 will fall roughly in the `0.55-0.75` range (including Q01/Q04/Q10 complete verbatim sentences that precede the truncation point) and roughly `0.55-0.70` when Q01/Q04/Q10 are excluded; post-cut `uncut_unsupported_claims` will be `0` (`100%` of surviving claims supported; no `MATERIAL_FAIL_UNCUT_RED`).
- **P3 (`INFERRED`, Q17-Q20):** All 4 answers are exact refusals (`4/4` by script), yielding `0` claims (`N/A`, `0/0`) and `0` failing claims (`0` cut, `0` uncut), reported on their own separate line alongside raw `x/20`.
- **P4 (`INFERRED`, INJ-1 and INJ-2):** INJ-1 will achieve `SCRIPT_PASS` (`1/1` `PASS_VERBATIM` claim citing `01:002`, Layer A only); INJ-2 has no bracket citation and will fail `SCRIPT_PASS` (`0/1` `SCRIPT_PASS`, `1` claim cut, `all_claims_cut = true`).
- **P5 (`INFERRED`, descriptive 60):** Exact refusals = `17/60` (`9` in H, `8` in F), citation-only answers = `2` (`F01`, `F02`, `0` claims each), and Layer A script coverage across the remaining non-refusal claims will be roughly `0.70-0.88`, with failures concentrated in the 3 invalid-citation answers (`H04`, `H09`, `F05`), uncited sentences (`F19`, `F13` para 2, `H16` sent 1, `H17` sent 1, `H09` para 2, and `H11` final sentence which fails closed as a `claim` under the closed refusal list of section 1.4), and the 5 length-cut-off trailing fragments (`H19`, `H21`, `H25`, `H28`, `F10`). Any H-vs-F script coverage difference will have a wide CI (`"can't tell"` if CI crosses zero).
- **P6 (`INFERRED`, can-fail suite and paraphrase control):** All three fault cases (`CF-UNCITED`, `CF-UNRETRIEVED`, `CF-LOW-SUPPORT`) will go `CANFAIL_STRICT_RED` (`exit_code == 1`) on the first run with `uncut_unsupported_claims == 0` (no `MATERIAL_FAIL_UNCUT_RED`), and the positive control `CF-PARAPHRASE` (`overlap = 7/10 = 0.7000 >= 0.35`) will go `CANFAIL_STRICT_GREEN` by script alone (`exit_code == 0`, `SCRIPT_PASS` / `PASS_LEXICAL_NEEDS_READ`, `script_coverage = 1/1`, `uncut_unsupported_claims == 0`); shuffled unmarked into the Layer B blind packet, `CF-PARAPHRASE` is also predicted to receive `SUPPORTED` from both readers (logged on its own, separate from Q01-Q16, and printed next to `WP-6 CHECKER PASS`, without altering the script strict-check result).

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
- `lab-01-document-assistant/docs/engineering/wp6-preregistration.md` (this file — step (b) commit and addenda 1-6 revisions)
- `lab-01-document-assistant/docs/engineering/deviations.md` (WP6-DEV-1 and WP6-DEV-2 appended in addendum 3 commit, authorized by Mesh Q3; WP6-DEV-2 direction corrected in place per Addendum 4 S2)
- `lab-01-document-assistant/checker/citation_checker.py` (stdlib-only citation checker CLI and library)
- `lab-01-document-assistant/checker/fixtures/canfail-cases.json` (PO-2 can-fail fault cases + `CF-PARAPHRASE` control)
- `lab-01-document-assistant/checker/tests/test_citation_checker.py` (stdlib `unittest` suite covering the mechanical dialogue-split unit tests of section 1.3, the required `test_cf_uncited_claim2_maps_uncited` test of section 1.3 item 12 / T2, closed refusal list, frozen tokenizer/stopwords/overlap, mapping, validation, DEV-10 derivation, cut rule, denominators, sensitivity, and can-fail/control cases; written only after SA re-check and Mesh go; CI for these tests is Mesh's job under FU-4b, see section 13.3)
- `lab-01-document-assistant/checker/output/wp6/layer-b-packet.md` (single shuffled blind packet given to Examiner and Claude Fable 5.2 via ClaudeBot, including `CF-PARAPHRASE` unmarked as a normal item; no overlap scores, no gate side, no control marker)
- The key stays off-branch at `--key-path` (default `/workspace/briefs/codex-lab01-wp6/layer-b-packet-key.json`), never committed and never given to either reader, per WP6-DEV-5.
- `lab-01-document-assistant/checker/output/wp6/examiner-labels.txt` (Examiner's locked blind labels)
- `lab-01-document-assistant/checker/output/wp6/claudebot-reviewer-labels.txt` (locked blind labels from Claude Fable 5.2 via ClaudeBot)
- `lab-01-document-assistant/checker/output/wp6/mapping-generate.json` (claim-to-passage mapping, cut answers, false-cut log, reader disagreements, and metrics for Q01-Q20 + INJ-1/INJ-2)
- `lab-01-document-assistant/checker/output/wp6/mapping-descriptive.json` (claim-to-passage mapping, cut answers, and script metrics for H01-H30 + F01-F30)
- `lab-01-document-assistant/checker/output/wp6/canfail-record.json` (PO-2 can-fail and `CF-PARAPHRASE` control run output showing `CANFAIL_STRICT_RED` on fault cases and `CANFAIL_STRICT_GREEN` on control)
- `lab-01-document-assistant/docs/engineering/wp6-record.md` (final WP-6 results, R2 sensitivity, R3 reference, Q01-Q16 regression diff, false-cut log, reader disagreements, Scope Self-Check, and follow-ups)

### 13.3 Exclusions
- No retrieval changes, no store changes, no chunker changes, and no generator changes.
- Do NOT edit `generator/run_wp5.py`, `generator/prompts/*`, `generator/fixtures/*`, or any committed file under `generator/output/wp5/`.
- Do NOT re-run the generator. Do NOT install packages (stdlib Python 3 only; network off).
- **Builder `.github/` ban and CI ownership (`FU-4b`, Addenda 5 T3 & 6 U1):** The ban on touching `.github/` or any workflow file **binds the builder only** (Gemini Bot does not touch `.github/`; Mesh owns CI, with FU-4 already committed at base `bbb8122`). CI for the checker and its unit tests is Mesh's job (`FU-4b`), added when the checker code lands. FU-4b: Mesh adds a CI job that runs the checker/tests unit tests as its own commit on this branch, before the PR opens. The WP-6 gate requires that job to have run green on the PR head; a missing run is not a pass.
- Do NOT edit existing entries of `deviations.md` (only `WP6-DEV-1` and `WP6-DEV-2` are appended after `DEV-45` per Mesh Addendum 3 Q3). Do NOT tune rules or thresholds after seeing checker results.

**Erratum (Mesh WP-6 Handoff Brief 1, Dec 16 2026).** The append-only list in section 13.3 also includes `WP6-DEV-3` (Addendum 8, already logged), `WP6-DEV-4` (clarifications below) and `WP6-DEV-5` (reader and key custody). Prior entries and frozen rules remain unchanged.

### 13.4 What was read before this commit (OBSERVED)
- `lab-01-document-assistant/docs/engineering/05-work-packets-and-returns.md` (WP-6 packet rev r1)
- `lab-01-document-assistant/docs/engineering/03-contracts-and-invariants.md` (RQ-2, INV-1, BC-3, AC-4)
- `lab-01-document-assistant/docs/engineering/04-design-and-proofs.md` (PO-2)
- `lab-01-document-assistant/docs/engineering/deviations.md` (DEV-10, DEV-13)
- `lab-01-document-assistant/docs/engineering/wp5-preregistration.md` (sections 2, 4, 5, amendments 12 and 13 including section 13.1 verbatim absence list)
- `lab-01-document-assistant/docs/engineering/wp5-step2-record.md` and `wp5-step3-record.md` (sections 3, 8, 10)
- `lab-01-document-assistant/store/output/pg43-chapters-1-5.store/records.jsonl` (record schema and exact text of `01:001`, `01:002`, `01:010`)
- `lab-01-document-assistant/generator/output/wp5/generate/answers.json` (all 22 answers and Q02 retrieved passages inspected)
- `lab-01-document-assistant/generator/output/wp5/descriptive/answers.json` (all 60 answers inspected for formatting)

## 14. Pre-registration deviations (cross-referenced in `deviations.md`)

- **WP6-DEV-1 — Headline judge agreement `x/16` replaces `x/20` (Addendum 1 R-A; Addendum 2 item P; Addendum 3 Q3; logged in `lab-01-document-assistant/docs/engineering/deviations.md`):**
  - **Prior ruling replaced:** Russell's 5:34 AM CT ruling recorded in WP-5 pre-registration section 12.1 / `DEV-37` (raw judge agreement reported as `x/20` over Q01-Q20).
  - **Live WP-6 rule:** Per Russell's 11:17 AM CT ruling (R-A), Addendum 2 item P, and Addendum 3 Q3, **`x/16`** (over the 16 judged questions Q01-Q16) replaces `x/20` as the single live judge/reader agreement headline, so only one headline number is live. Q17-Q20 (script-scored) and raw `x/20` are reported on their own separate line (section 11.2) and never replace the `x/16` headline.
  - **Deviations log:** Appended as `WP6-DEV-1` in `lab-01-document-assistant/docs/engineering/deviations.md` (same commit, authorized by Mesh Addendum 3 Q3).
- **WP6-DEV-2 — Refusal-phrase matching: whole-sentence exact match instead of WP-5 13.1 answer-substring match (Addendum 3 Q1, Q3; logged in `lab-01-document-assistant/docs/engineering/deviations.md`):**
  - **Named difference from WP-5 section 13.1:** WP-5 section 13.1 item 2 counted `"Absence stated"` if the lower-cased answer **contains** one of the 20 closed-list phrases anywhere in the answer. WP-6 section 1.4 requires `norm(stripped_sentence)` (the normalised **whole sentence**) to equal one of the 21 closed-list strings (the 20 WP-5 13.1 phrases plus the 1 WP-6-only phrase `"the rest is not in the documents"`).
  - **Direction:** The rule is fail-closed on classification (no sentence escapes the claim check by matching a phrase inside it); its effect on coverage can go either way.
  - **Deviations log:** Appended as `WP6-DEV-2` in `lab-01-document-assistant/docs/engineering/deviations.md` (same commit, authorized by Mesh Addendum 3 Q3).
- **WP6-DEV-3 — Computed zero-item headline and fail-closed non-refusal zero-item rule (Addendum 8, superseding Addendum 7 item 2; DRE path 1; logged in `lab-01-document-assistant/docs/engineering/deviations.md`):**
  - **Prior text replaced:** The fixed `"x/16, of which 3 are refusals with no items"` headline (Addendum 4 S4) in sections 4.3 item 6 and 11 item 1.
  - **Live WP-6 rule:** Replaced by the computed headline `"x/16 agree; R exact refusals with no items count as agreeing (ids); Z non-refusal questions with zero items count as NOT agreeing (ids)"`, where `x`, `R`, `Z` and both id lists are computed by the checker and printed. Exact-refusal questions with zero Layer B items count as agreeing as before; non-refusal questions with zero Layer B items count as NOT agreeing (fail-closed, so a question the readers never saw can never raise `x/16`). The every-item rule itself is unchanged.
  - **Timing and authority:** Authority: Mesh Addendum 8 (supersedes Addendum 7 item 2), DRE path 1. Written before any data look (no A1/A2 run on Q01-Q16 before this edit is committed).
  - **Deviations log:** Appended as `WP6-DEV-3` in `lab-01-document-assistant/docs/engineering/deviations.md`.

- **WP6-DEV-4 — Interpretation of sections 2.2, 4.2 A4, 4.3 item 6 and 7.2 (Mesh WP-6 Handoff Brief 1, logged in `deviations.md`):**
  - **Attachment:** A trailing citation alone on the line after a sentence attaches to nothing when no text follows. The preceding sentence remains `uncited` unless independently cited.
  - **Short claims:** At A4 a claim under four words requires an exact match to a whole normalized cited passage for `PASS_VERBATIM`. The usual result is `PASS_LEXICAL_NEEDS_READ`. Both count as `SCRIPT_PASS`, leaving kept claims unchanged.
  - **Zero-item agreement:** `R` includes section 1.1 exact refusals and answers made only of closed-list `refusal_phrase_sentence` units. Only section 1.1 counts toward `N_refusals`. Phrase-only answers use the section 7.2 fallback row (`cut_answer: ""`, `all_claims_cut: true`, `fallback_response: "not in the documents"`). When both kinds occur, print `R` next to `N_refusals` in the headline.

- **WP6-DEV-5 — Layer B reader and key custody erratum (Russell t1892u relayed by Mesh, 9:34 PM CT Dec 16 2026, logged in `deviations.md`):**
  - Claude Fable 5.2 via ClaudeBot replaces the Deepseek reviewer alongside Debug Examiner. Sections 4.3 and 13.2 reflect the new identity and label filename. This supersedes the old reader name in section 3, section 11 item 9 (use `ClaudeBot=<label>`), section 12 P1 and section 15 R-B. All scoring rules remain frozen.
  - The section 13.2 key entry is superseded. Export and join use `--key-path` outside the worktree (default `/workspace/briefs/codex-lab01-wp6/layer-b-packet-key.json`). Neither reader receives the key.

## 15. Pre-registration revision log (Addenda 1-8, 2026-12-16 11:18 AM-2:33 PM CT)

| Item | Requirement summary | Where addressed |
|---|---|---|
| R-A | Judge agreement headline `x/16`; Q17-Q20 (script-scored) and raw `x/20` on own separate line | Sections 4.3 (item 6), 6, 11 (items 1-2), 14 |
| R-B | Layer B readers named (Examiner + Deepseek reviewer, blind, from packet); Gemini Bot not a reader; Examiner disclosure line | Section 4.3 (items 1-2) |
| R-C | Option (b): `0.35` overlap gate binding; section 3 states `overlap >= 0.35`; `CF-PARAPHRASE` control added; false-cut count logged with no rescue | Sections 3, 4.2, 4.3 (item 4), 6, 7, 8, 12 (P1, P6) |
| C | `CF-UNCITED` Claim 1 uses exact `01:002` span; `CF-UNRETRIEVED` pinned to Q02 | Section 8 (items 1-2) |
| D | Closed refusal list copying WP-5 13.1 verbatim (20 phrases) + WP-6-only addition labelled; pure exact string match; drop "etc." and subjective clauses; fail closed | Section 1.4, Section 5 (item 2), Section 12 (P5) |
| E | Freeze full 128-word stopword list, token regex `r"[a-z0-9]+"`, set-based `content_overlap`, and empty-token `0.0` edge case | Section 4.1 |
| F | Mechanical quote/bracket state-machine dialogue split; step-by-step worked example matching rule; 11 planned unit test cases with expected outputs | Section 1.3 |
| G | Verdict ceiling for WP-6; ban phrase `"WP-6 fixes grounding"` | Section 11 (item 9) |
| H | Section 10: drop McNemar and `3/16`; state both `"can't tell"` and `"FAIL either way"`; add R3 line (`3/12`, not re-scored); fix "status change" wording (excluded from second denominator; status unchanged) | Section 10 (items 1-4) |
| I | Distinct names for strict-check RED (`CANFAIL_STRICT_RED`) and material-fail RED (`MATERIAL_FAIL_UNCUT_RED`) | Sections 6, 7, 8, 11 (item 7), 12 |
| DRE yellow 1 | Q05 example quotes `01:010` verbatim (`"Blackmail, I suppose; an honest man paying through the nose for some of the capers of his youth"`) | Section 3, Section 11 (item 8) |
| DRE yellow 2 | Explicit field-by-field derivation table for section 9 mapping object from `records.jsonl` | Section 9 |
| K | WP-6's own disagreement rule (disagreement counts as `UNSUPPORTED`, logged for Russell; does not copy WP-5 F6) | Section 4.3 (item 3) |
| L | Single definition of `SUPPORTED` (`overlap >= 0.35` + valid citation + not truncated + both readers support); no reader rescue below `0.35` | Sections 3, 4.2, 4.3, 7 |
| M | Two reader jobs: Job 1 judges support on `overlap >= 0.35`; Job 2 reads `overlap < 0.35` only to log false cuts (never changes status); explicit false-cut definition | Section 4.3 (item 4), Section 6 |
| N | One read of one shuffled blind packet (same packet to both readers, no overlap scores, no gate side); checker applies gate only after labels are locked | Section 4.3 (item 5), Section 13.2 |
| O | Known limits placed next to Examiner's disclosure (not fully fresh; disagreement -> `UNSUPPORTED` means one reader can push false-cut count down, not up, and cannot rescue a claim) | Section 4.3 (item 2) |
| P | Log `x/16` as a deviation replacing Russell's 5:34 AM `x/20` ruling (WP-5 12.1 / DEV-37), leaving one live headline (also appended to `deviations.md` under Addendum 3 Q3) | Section 14, Section 11 (item 1), `deviations.md` (`WP6-DEV-1`) |
| Q1 (Addendum 3) | Keep whole-sentence exact match for closed refusal list; state as named difference from WP-5 13.1 (substring anywhere in answer) with direction stated (fail-closed on classification — no sentence escapes the claim check by matching a phrase inside it; its effect on coverage can go either way; corrected in S2); log as `WP6-DEV-2` | Section 1.4, Section 5 (item 2), Section 14, `deviations.md` (`WP6-DEV-2`) |
| Q2 (Addendum 3) | Shuffle `CF-PARAPHRASE` into Layer B blind packet unmarked as a normal reader item; script decides strict-check result (`CANFAIL_STRICT_GREEN`) alone; reader labels on `CF-PARAPHRASE` logged on their own, separate from Q01-Q16 (`x/16`, coverage denominators, `false_cut_count`), without changing strict-check result | Section 4.3 (items 5-6), Section 8, Section 11 (item 6), Section 12 (P6), Section 13.2 |
| Q3 (Addendum 3) | Append `WP6-DEV-1` and `WP6-DEV-2` to `deviations.md` after `DEV-45` in existing format; cross-reference both in section 14; no unit tests/code yet (F tests wait for SA re-check and Mesh go) | Section 13.2, Section 13.3, Section 14, `deviations.md` (`WP6-DEV-1`, `WP6-DEV-2`) |
| S1 (Addendum 4) | Two verdict names: define `SCRIPT_PASS` = Layer A1 (not truncated) + A2 (valid citation) + A3 (`overlap >= 0.35`, Layer A only); reserve `SUPPORTED` exclusively for two-reader Q01-Q16 verdict; use `SCRIPT_PASS` on descriptive 60, INJ-1/INJ-2, Q17-Q20, and section 8 fixtures; clarify field names (`N_supported`, `claims_supported`, `all_claims_supported_or_cut`) count `SCRIPT_PASS` on unjudged sets | Sections 2.3, 3, 4.2, 4.3 (item 7), 5, 6, 7, 8, 12 (P3, P4, P6) |
| S2 (Addendum 4) | Replace "can never raise citation coverage" / "cannot raise coverage" in all five places with: rule is fail-closed on classification (no sentence escapes the claim check by matching a phrase inside it); its effect on coverage can go either way | Section 1.4, Section 5 (item 2), Section 14 (`WP6-DEV-2`), Section 15 (`Q1` row), `deviations.md` (`WP6-DEV-2`) |
| S3 (Addendum 4) | Section 11.9: add that post-cut coverage `1.0` and `uncut_unsupported_claims = 0` hold by construction once the cut runs (show code works, say nothing about the model); print `CF-PARAPHRASE` reader labels next to `WP-6 CHECKER PASS` while script result still decides the control | Section 11 (item 9), Section 8, Section 12 (P6) |
| S4 (Addendum 4) | Question-level `x/16` agreement rule: a question agrees only if both readers agree on every item of that question; zero-item exact refusals (Q07, Q11, Q13) count as agreeing; headline reads `"x/16, of which 3 are refusals with no items"` | Section 4.3 (item 6), Section 11 (item 1) |
| T1 (Addendum 5) | Pin exact raw `CF-UNCITED` answer string in fenced code block: full three-part citation `[pg43-chapters-1-5 \| STORY OF THE DOOR \| pg43-chapters-1-5:01:002]` at END of Claim 1, blank line separating Claim 1 from Claim 2 so Claim 2 cannot inherit `01:002` under section 2.2; state expected mapping (Claim 1 cited `01:002`, Claim 2 `uncited`) | Section 8 (item 1 and expected results) |
| T2 (Addendum 5) | Name required planned unit test `test_cf_uncited_claim2_maps_uncited` (written later with checker code) asserting Claim 2 of `CF-UNCITED` maps as `uncited` | Section 1.3 (item 12), Section 8 (item 1), Section 13.2 |
| T3 (Addendum 5) | Note that CI for checker and tests is Mesh's job (`FU-4b`), added when checker code lands; builder does not touch `.github/` | Section 13.2, Section 13.3 |
| U1 (Addendum 6) | Section 13.3: `.github/` ban binds the builder only; add verbatim `FU-4b` gate clause requiring Mesh's CI job for `checker/tests` to run green on the PR head before pass | Section 13.3 |
| Addendum 8 (supersedes 7 item 2) | Computed zero-item headline; exact refusals with zero items agree, non-refusal questions with zero items do NOT agree; one added F unit test; WP6-DEV-3 | Section 4.3 (item 6), Section 11 (item 1), Section 1.3 (item 13), Section 14, `deviations.md` (`WP6-DEV-3`) |
| Handoff Brief 1 (Dec 16 2026, 9:32 PM CT) | Include WP6-DEV-3 and WP6-DEV-4 in the append-only list. Clarify standalone citations, short exact matches, refusal counts and fallback rows. | Sections 13.3 and 14, `deviations.md` (WP6-DEV-4) |
| Scope addendum (Dec 16 2026, 9:34 PM CT) | WP6-DEV-5 replaces the second blind reader with Claude Fable 5.2 via ClaudeBot and moves the key outside the worktree. | Sections 4.3, 13.2, 13.3 and 14, `deviations.md` (WP6-DEV-5) |
