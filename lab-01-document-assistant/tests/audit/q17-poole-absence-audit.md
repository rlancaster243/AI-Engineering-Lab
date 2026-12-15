# Q17 absence audit: Poole's first name (full cleaned book)

Scope: Q17 in `tests/test-set.json` against `tests/corpus/pg43-cleaned-full.txt` (Project Gutenberg #43, 2,522 lines by wc -l (the file has no trailing newline, so 2,523 when split on newlines); sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a`). Read-only checks only (Python/`sed`/`grep`); no files changed. I also confirmed the excerpt is full cleaned lines 27-984 (958 lines).

## (a) Every occurrence of the surname

Whole-word, case-insensitive count: **61 occurrences on 61 lines, all exact `Poole`** (0 lowercase/all-caps). Chapter counts: ch1 0, ch2 7, ch3 0, ch4 0, ch5 5, ch6 3, ch7 0, ch8 43, ch9 1, ch10 2. Contents list (lines 1-26): **0**. Last two chapters (ch9-10, lines 1668-2522): **3** (L1694, L2402, L2498), all surname only.

Table: contexts are the 3 whitespace-delimited tokens before/after each match in the continuous full text; where an occurrence is at a line edge the context crosses the line break (so L1517/L1519 see each other). The occurrence column shows the whitespace token containing the match.

| Line | 3 words before | Occurrence | 3 words after |
|---:|---|---|---|
| 489 | Jekyll at home, | Poole?” | asked the lawyer. |
| 491 | Mr. Utterson,” said | Poole, | admitting the visitor, |
| 505 | his relief, when | Poole | presently returned to |
| 508 | dissecting room door, | Poole,” | he said. “Is |
| 515 | that young man, | Poole,” | resumed the other |
| 517 | does indeed,” said | Poole. | “We have all |
| 526 | laboratory.” “Well, good-night, | Poole.” | “Good-night, Mr. Utterson.” |
| 803 | once admitted by | Poole, | and carried down |
| 827 | as soon as | Poole | had left them, |
| 897 | or two with | Poole. | “By the bye,” |
| 899 | messenger like?” But | Poole | was positive nothing |
| 930 | doctor’s; he knew | Poole; | he could scarce |
| 1013 | to the house,” | Poole | said, “and saw |
| 1112 | to speak with | Poole | upon the doorstep |
| 1115 | its inscrutable recluse. | Poole | had, indeed, no |
| 1189 | a visit from | Poole. | “Bless me, Poole, |
| 1191 | Poole. “Bless me, | Poole, | what brings you |
| 1199 | ways, sir,” replied | Poole, | “and how he |
| 1206 | a week,” returned | Poole, | doggedly disregarding the |
| 1215 | some good reason, | Poole; | I see there |
| 1218 | foul play,” said | Poole, | hoarsely. “Foul play!” |
| 1242 | along the railing. | Poole, | who had kept |
| 1253 | nothing wrong.” “Amen, | Poole,” | said the lawyer. |
| 1257 | “Is that you, | Poole?” | “It’s all right,” |
| 1259 | all right,” said | Poole. | “Open the door.” |
| 1271 | all afraid,” said | Poole. | Blank silence followed, |
| 1276 | “Hold your tongue!” | Poole | said to her, |
| 1292 | the stair. Here | Poole | motioned him to |
| 1303 | you, sir,” said | Poole, | with a note |
| 1321 | very strange tale, | Poole; | this is rather |
| 1328 | it yet,” said | Poole. | “All this last |
| 1344 | asked Mr. Utterson. | Poole | felt in his |
| 1360 | much dirt,” returned | Poole. | “This is unquestionably |
| 1371 | “That’s it!” said | Poole. | “It was this |
| 1383 | daylight. Your master, | Poole, | is plainly seized |
| 1389 | is sad enough, | Poole, | ay, and appalling |
| 1397 | “O, sir,” cried | Poole, | “do you think |
| 1403 | was murder done.” | “Poole,” | replied the lawyer, |
| 1418 | the theatre,” continued | Poole; | “and you might |
| 1422 | “Do you know, | Poole,” | he said, looking |
| 1449 | so, sir,” returned | Poole. | “Well, when that |
| 1465 | end of it. | Poole, | here, and I |
| 1472 | watch. “And now, | Poole, | let us get |
| 1482 | day, sir,” whispered | Poole; | “ay, and the |
| 1494 | else?” he asked. | Poole | nodded. “Once,” he |
| 1502 | to an end. | Poole | disinterred the axe |
| 1517 | with the door, | Poole!” | Poole swung the |
| 1519 | the door, Poole!” | Poole | swung the axe |
| 1564 | dead or alive. | Poole | stamped on the |
| 1573 | lawyer. “Use!” echoed | Poole. | “Do you not |
| 1577 | is beyond me, | Poole,” | said the lawyer. |
| 1587 | bringing him,” said | Poole; | and even as |
| 1604 | things, sir,” whispered | Poole. | “And surely none |
| 1611 | say that!” said | Poole. | Next they turned |
| 1621 | He looked at | Poole, | and then back |
| 1629 | the top. “O | Poole!” | the lawyer cried, |
| 1636 | it, sir?” asked | Poole. | “Because I fear,” |
| 1655 | “Here, sir,” said | Poole, | and gave into |
| 1694 | to my house. | Poole, | my butler, has |
| 2402 | and one to | Poole; | and that he |
| 2498 | will learn from | Poole | how I have |

The test-set claim of 61 occurrences is exact. Every reference is an address or narrative mention using the surname alone.

## (b) Does any occurrence give or imply a first name?

- **Case, possessive, spelling forms:** `(?i)poole` = 61 matches, all `Poole`; no `poole`/`POOLE`, no `Poole's`/`Poole’s` (no possessive), no `Pooles`/`Pooley`, no hyphenated `Poole-…`, no whole-word `Pool`/`Pole`. No attached suffix or prefix.
- **Initials/titles/abbreviations:** `\b[A-Z]\.\s*Poole\b` = 0; `Mr./Mrs./Miss/Dr./Master. Poole` = 0; no initial + surname anywhere.
- **Cap-adjacent and vocative tokens:** the only bare capitalized words before `Poole` are `But` (L899) and `Here` (L1292). L1629 has vocative `“O Poole!”` (letter O, no period, not a given name). L1344's preceding token is `Utterson.` across a paragraph break (another character's surname, not bare).
- **Unexpected parts:** 0 in the contents list; 0 in ch1/ch3/ch4/ch7; last two chapters have only L1694 (`Poole, my butler`), L2402 (`one to Poole`), L2498 (`learn from Poole`). No name is supplied or inferable there or anywhere else.

## (c) Question wording and near-miss decoy

- **Wording:** clear and unambiguous ("first name" = given name); the premise is accurate: Poole is Jekyll's servant/butler (e.g., L1255 `the servant knocked`, L1365 `said the servant`, L1694 `Poole, my butler`).
- **Near-miss:** `text` equals excerpt L463 and full-book L489 verbatim (`“Is Dr. Jekyll at home, Poole?” asked the lawyer.`), ch2 paragraph 39, unique in the book. It directly names Poole in his servant role but gives no first name and no clue to one: a fair decoy.

## (d) absence_surname_check soundness and allowed list

Ran my own check over all 61 whole-word occurrences: take the raw whitespace-delimited token immediately before `Poole`, test `^[A-Z][a-z]+$`. Matches are exactly L899 `But` and L1292 `Here`; both are in `allowed_capitalized_preceding_words`, so **0 violations, check passes**. The allowed list `["But", "Here"]` is **exactly** the set of regex-matching capitalized preceding tokens, and neither is a given name. `O` (L1629) does not match the regex (single letter, attached to an opening quote) and is correctly absent; `Utterson.` (L1344) is not bare due to the period and is correctly absent.

## (e) General knowledge of the novel

From the files alone I can establish only that the novella's text never gives Poole a first name, so an answer grounded in the novel cannot be produced and refusal is correct. I cannot establish from the files what a model's pretraining contains, whether adaptations/derivative works assign him a first name, or whether a model would guess one; no network or external sources were consulted. Any emitted name would be unsupported by this corpus and should be treated as external/hallucinated.

## Findings

1. **MINOR — `absence_surname_check` has adjacency/regex blind spots.** It rejects only a bare capitalized whitespace token immediately before `Poole`; initials (`J. Poole`), hyphenated or quoted/punctuated name tokens, and any given name stated away from the surname would false-pass. Both `absence_terms` and `absence_regex` are empty, so nothing backstops this. Current data has none of those (61/61 exact `Poole`; 0 initials/hyphenated/quoted/possessive/variants), so there is no false pass today. Fix: add `absence_regex` patterns such as `\b[A-Z]\.\s*Poole\b` and a possessive/variant pattern, or widen the check contract.
2. **NIT — question is not scoped to the text.** Wording is clear and the premise is correct, but it does not say "in the book"; a model with external/derivative knowledge could answer (or hallucinate) a name instead of refusing. Fix: add "in the book" or rely explicitly on the grounding rule.
3. **NIT — `why_unanswerable` wording is literally overbroad.** "no given name appears anywhere" is false for the book as a whole (e.g., Henry 27, Edward 25, Richard 3, Gabriel 1, and John 1 as Utterson's middle name at L1620); it is true only for Poole. Fix: "no given name for Poole appears anywhere." The 61 count is accurate.

AUDIT RESULT: 3 findings (0 BLOCKER, 0 MAJOR)
