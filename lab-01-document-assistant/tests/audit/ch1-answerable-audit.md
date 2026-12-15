# WP-1 audit: chapter 1 answerable questions (Q01-Q07)

Scope: Q01-Q07 in `tests/test-set.json` against `tests/corpus/pg43-chapters-1-5.txt`
(958 lines; ch1 lines 1-226 with 28 blank-line-delimited paragraphs; headings at lines
1, 227, 529, 615, 774). Read-only checks only; no files edited.

## Evidence base

- Python paragraph walker: for all seven questions, `gold_passage.text` equals the
  corpus lines `line_start..line_end` verbatim, and both `chapter` and
  `paragraph_in_chapter` match the computed values:
  Q01 ch1 p1 3-20; Q02 ch1 p2 22-38; Q03 ch1 p4 53-64; Q04 ch1 p8 77-139;
  Q05 ch1 p10 143-151; Q06 ch1 p14 161-168; Q07 ch1 p22 195-202. All MATCH.
- Whole-file `grep -in` searches (terms listed per question) plus `sed -n` reads of
  every candidate paragraph in chapters 1-5.

## Q01

- (a) Mostly yes, but the wording over-specifies: the passage says "an approved
  tolerance for others ... their misdeeds", not "his friends' misdeeds"; it asks for a
  singular "phrase" while the gold/note give two quoted clauses.
- (b) Accurate: both quoted clauses are in p1 lines 13-17, and "he used to say" matches
  "He says".
- (c) Searches `Cain`, `heresy`, `tolerat`, `approve`, `misdeed`, `brother`, `devil`:
  only hit is ch1 p1 lines 3-20 (the gold). None found.
- (d) Clear and does not leak either quoted clause; only the "friends'" / singular
  "phrase" inaccuracy above.
- Finding: **MINOR** — question wording does not exactly match the passage.

## Q02

- (a) Yes: p2 names "Mr. Richard Enfield, his distant kinsman" (line 29) and puts the
  two men together "in their Sunday walks" (lines 32-33).
- (b) Accurate: "Mr. Richard Enfield, a well-known man about town" matches line 29.
- (c) Searches `kinsman`, `Richard Enfield`, `Enfield`, `Sunday`, `walk`, `companion`,
  `cousin`, `relation`: the only identity answer is the gold. Later Enfield hits are
  ch2 p13 lines 313-345 ("Mr. Enfield's tale", "unimpressionable Enfield"), which do not
  state kinship or Sunday walks. None found.
- (d) Clear; does not leak the name.
- Verdict: OK.

## Q03

- (a) Yes: p4 lines 55-60 identifies the "sinister block of building" and states the
  door "was equipped with neither bell nor knocker, was blistered and distained".
- (b) Accurate: "neither bell nor knocker", "blistered and distained" are verbatim.
- (c) Searches `neither`, `bell`, `knocker`, `blistered`, `distained`, `sinister`,
  `block of building`, `door`: the bell/knocker/blistered/distained details occur only
  in the gold. Later `door` hits (e.g. ch2 p14 347-351) do not restate them. None found.
- (d) Clear; does not leak bell, knocker, or the condition.
- Verdict: OK.

## Q04

- (a) Yes: p8 lines 119-125 state "a hundred pounds for the child's family", "ten
  pounds in gold", and "a cheque for the balance on Coutts's, drawn payable to bearer
  and signed with a name ... very well known". Both the amount and the method are
  explicit. (The 63-line gold is the single paragraph containing the exchange.)
- (b) Accurate against those lines ("about ten pounds" reflects "the matter of ten
  pounds").
- (c) Searches `hundred pounds`, `pounds`, `Coutts`, `cheque`, `ten pounds`, `gold`,
  `trampl`, `child`, `girl`, `bank`. Other hits: ch1 p10 143-151 and p11 153-154
  (cheque drawer/address, no amount or payment method); ch2 p13 313-345 (retells the
  trampling in a dream, no payment); ch4 p16 743-758 (burned cheque book and "several
  thousand pounds" to Hyde's credit, unrelated). None gives a second answer.
- (d) Clear; does not leak the amount or payment method.
- Verdict: OK.

## Q05

- (a) Yes: p10 lines 147-149 give "Blackmail, I suppose; an honest man paying through
  the nose for some of the capers of his youth. Black Mail House is what I call the
  place with the door, in consequence."
- (b) Accurate: name and stated reason match.
- (c) Searches `Black Mail`, `Blackmail`, `mail`, `capers`, `place with the door`,
  `cheque`: both "Blackmail" and "Black Mail" occur only in the gold. Ch1 p11 153-154
  and p13 line 159 mention the cheque drawer / "place with the door" without naming it
  or giving the reason. None found.
- (d) Clear; does not leak "Black Mail House" or blackmail.
- Verdict: OK.

## Q06

- (a) Yes: p14 lines 167-168 state "I make it a rule of mine: the more it looks like
  Queer Street, the less I ask."
- (b) Accurate: matches the quoted rule verbatim (only initial capitalization differs).
- (c) Searches `Queer Street`, `rule of mine`, `rule`, `putting questions`, `question`,
  `ask`, `delicacy`: only the gold states the rule. Ch1 p15 line 170 and ch1 p17 lines
  182-183 refer to "a good rule" without restating it. None found.
- (d) Clear; does not leak the rule.
- Verdict: OK.

## Q07

- (a) Yes: p22 lines 195-202 give Enfield's answer: not easy to describe, "something
  displeasing, something down-right detestable", a "strong feeling of deformity"
  whose point he cannot specify, and "I can't describe him".
- (b) Accurate: "Displeasing, detestable, with a strong feeling of deformity he cannot
  specify; he cannot describe him" matches the passage.
- (c) Searches `not easy to describe`, `describe`, `deform`, `displeasing`, `detestable`,
  `appearance`, `Hyde`, `ugly`, `pale`, `dwarfish`. Only the gold is Enfield describing
  Hyde's appearance. Related but not second answers: ch2 p37 lines 434-451 (Utterson's
  impression: pale, dwarfish, deformity without nameable malformation); ch2 p17 lines
  372-378 (Utterson's first sight: small, plainly dressed); ch4 p18 lines 766-772
  (witnesses' descriptions differ; unexpressed deformity); ch1 p8 lines 94-95 has
  Enfield's incidental "one look, so ugly" inside the trampling story, not the
  appearance description asked for. None found.
- (d) Clear; does not leak the descriptive words.
- Verdict: OK.

## Findings table

| Question | Verdict | Severity | Suggested fix |
|---|---|---|---|
| Q01 | defect | MINOR | Change "his friends' misdeeds" to "others' misdeeds" and "phrase" to "saying" (or accept either quoted clause). |
| Q02 | OK | — | None. |
| Q03 | OK | — | None. |
| Q04 | OK | — | None. |
| Q05 | OK | — | None. |
| Q06 | OK | — | None. |
| Q07 | OK | — | None. |

AUDIT RESULT: 1 findings (0 BLOCKER, 0 MAJOR)
