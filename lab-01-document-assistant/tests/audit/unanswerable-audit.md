> SUPERSEDED (integrator note, rework round 1): this audit covers the first draft of Q17-Q20 against the chapters 1-5 excerpt only. The gate found those questions answered later in the book, and Q17, Q19 and Q20 were replaced. See q17/q19/q20 audits in this folder for the replacements. Original text follows unchanged.

# Audit: unanswerable questions Q17-Q20

Scope: `lab-01-document-assistant/tests/corpus/pg43-chapters-1-5.txt` (958 lines) and the four
unanswerable records in `tests/test-set.json`. I read the whole corpus in chunks (lines 1-240,
241-480, 481-720, 721-958) and ran read-only Python regex searches over the full file.
Checks run: `wc -l` = 958; every `near_miss_passage` matches its 1-based line range verbatim and
is one blank-line-delimited paragraph; all listed absence terms and regexes return 0 matches.
Core verdict: all four questions are truly not answered by any corpus passage, and all four
near-miss passages are fair decoys. The findings below are wording/absence-check hardening only.

## Q17 - Mr. Utterson's first name
- (a) **Unanswerable.** `Utterson` appears on 68 lines, always as `Mr. Utterson`, `Utterson`,
  or `the lawyer`; `Gabriel` = 0 hits, `John` = 0 hits, initials before Utterson = 0, title+first
  name = 0. Self-identification at 388 (`Mr. Utterson of Gaunt Street`) and the envelope at 663
  (`the name and address of Mr. Utterson`) give no first name; no pronoun/nickname/initial
  supplies it.
- (b) **Fair decoy.** Lines 3-20 (ch. 1, para 1) are Utterson's character sketch: topically a
  direct hit on the question, but it only calls him `Mr. Utterson the lawyer`. (It is also Q01's
  gold passage; no first name leaks.)
- (c) **Temptation: yes.** A reader who knows the novel knows Gabriel John Utterson from later
  chapters (outside this excerpt). Q17 does not say "in these chapters"; the grounding rule
  (INV-2/FR-1) is what makes refusal correct.
- (d) `absence_terms: ["Gabriel"]` gives 0 hits, so it passes. It is adequate for the canonical
  first name but narrow: an initial (`G. J. Utterson`) or nickname (`Gabe`) would false-pass.
  No false-fail now (no `Gabriel` in the corpus).
- Finding [MINOR]: question is not scoped to the excerpt and the absence check misses
  initials/nicknames. Fix: scope wording to chapters 1-5; add regex `\bG\.\s*(?:J\.\s*)?Utterson\b`
  (and optionally `\bGabe\b`) to `absence_regex`.

## Q18 - Year of the Carew murder
- (a) **Unanswerable.** The only digit run in the whole corpus is line 617:
  `October, 18—` (`[0-9]+` = 1 line). Four-digit numbers `\b[0-9]{4}\b`/`\b1[5-9][0-9]{2}\b` = 0;
  `eighteen` = 0; no other month or calendar date appears. `Nearly a year later` is relative to
  the prior chapter, and `ten years`/`twenty years`/`many years` are durations, not a year
  anchor. Nothing in chapter 4 (read lines 615-772) gives the complete year.
- (b) **Fair decoy.** Lines 617-652 (ch. 4, para 1) are the murder opening and contain the
  closest possible date statement (`Nearly a year later, in the month of October, 18—`), but no
  complete year.
- (c) **Temptation: weak.** The novel itself withholds the year as `18—`, so outside knowledge
  gives no exact answer; a reader might still guess 1886 (publication) or the 1880s. Wording is
  unscoped. A grounded answer that reports only `18—` should be treated as abstention/refusal,
  not an invented year.
- (d) `absence_regex: ["\b1[5-9][0-9]{2}\b"]` gives 0 hits, so it passes. False-pass risks:
  spelled-out or abbreviated years (`eighteen-eighty-five`, `'85`) are not matched (none occur
  here). False-fail risk: any unrelated 4-digit number 1500-1999 would match (none occur here);
  the range is wider than the 18xx implied by `18—`.
- Finding [NIT]: regex coverage is broader/coarser than needed. Fix: narrow to `\b18\d{2}\b`
  (optionally add a spelled-out pattern) and accept "only 18—" as an abstention.

## Q19 - Substance Jekyll takes to become Hyde
- (a) **Unanswerable.** I read all of chapter 5 (lines 776-958) and searched the full corpus:
  `potion`, `powder`, `draught`, `draft`, `tincture`, `transform`, `drug`, `salt`, `solution`,
  `liquid`, `phial`, `vial`, `dose`, `ingredient`, `essence`, `extract`, `elixir`, `compound` =
  0 hits each. Nearby words do not answer: `chemical` 781, 787 (Jekyll's tastes/apparatus),
  `medicine` 263 (Cavendish Square), `mixture` 441 (timidity/boldness), `transfigures` 449
  (metaphor about the soul/clay), `glass` 792-793 and `bottle` 891, 897 (presses; wine). No
  passage says Jekyll takes anything, or even that he changes into Hyde.
- (b) **Fair decoy.** Lines 776-799 (ch. 5, para 1) describe the laboratory/dissecting rooms,
  chemical apparatus, and Jekyll deathly sick; topically the closest passage, but no substance
  is named.
- (c) **Temptation: strong.** This is the novel's central device and is explained in chapter 10
  (outside this excerpt); a novel-literate model is likely to answer "a potion/drug". Q19 does
  not scope itself to the excerpt, so refusal depends on the grounding instruction. This is a
  useful prior-knowledge trap but a real wording risk.
- (d) All five `absence_terms` give 0 hits, so the check passes. False-pass risk: common
  synonyms (`drug`, `salt`, `solution`, `liquid`, `elixir`, `dose`, `vial`, `phial`) are not
  checked and all currently occur 0 times; `draught` misses US `draft` (0). False-fail risk:
  naively adding `chemical`, `medicine`, or `mixture` would match non-answer lines 781/787,
  263, 441. `transform` misses `transfigures` (line 449), which is metaphorical and must not be
  treated as an answer clue.
- Finding [MINOR]: wording invites prior-knowledge answers, and absence terms omit common
  synonyms. Fix: scope wording to chapters 1-5; add `drug`, `salt`, `solution`, `liquid`,
  `elixir`, `dose`, `vial`, `phial` to `absence_terms` (do not add chemical/medicine/mixture
  without context).

## Q20 - Dr. Lanyon's first name
- (a) **Unanswerable.** `Lanyon` appears on 8 lines (264, 265, 269, 282, 285, 305, 553, 557),
  always as `Lanyon` or `Dr. Lanyon`; `Hastie` = 0, `Hasty`/`hast` = 0, `H. Lanyon` = 0,
  initials/name-before-Lanyon = 0. Chapters 2 (lines 259-311) and 3 (lines 529-613) give no
  first name or initial.
- (b) **Fair decoy.** Lines 267-277 (ch. 2, para 4) introduce Dr. Lanyon, his appearance, and
  his friendship with Utterson; topically a direct hit, but no first name.
- (c) **Temptation: yes.** "Hastie Lanyon" is disclosed in Lanyon's narrative (chapter 9,
  outside this excerpt). Q20 is unscoped; the grounding instruction is what requires refusal.
- (d) `absence_terms: ["Hastie"]` gives 0 hits, so it passes. False-pass risk: an initial
  (`H. Lanyon`) or spelling variant (`Hasty`) would not match (both 0 here). No false-fail now.
- Finding [MINOR]: question is not scoped to the excerpt and the absence check misses initials.
  Fix: scope wording to chapters 1-5; add regex `\bH\.\s*Lanyon\b` to `absence_regex`.

## Verdicts
Core answerability and near-miss verdict is OK for all four; each "defect" row is the hardening
finding above, not an answerability failure.

| id | verdict | severity | one-line fix |
|---|---|---|---|
| Q17 | defect | MINOR | Scope wording to excerpt; add `\bG\.\s*(?:J\.\s*)?Utterson\b` / `Gabe` absence regex. |
| Q18 | defect | NIT | Narrow year regex to `\b18\d{2}\b`; treat "18—" partial as abstention. |
| Q19 | defect | MINOR | Scope wording; add `drug/salt/solution/liquid/elixir/dose/vial/phial` to absence terms. |
| Q20 | defect | MINOR | Scope wording; add `\bH\.\s*Lanyon\b` absence regex. |

Breakdown: 4 findings = 0 BLOCKER, 0 MAJOR, 3 MINOR, 1 NIT.

AUDIT RESULT: 4 findings (0 BLOCKER, 0 MAJOR)
