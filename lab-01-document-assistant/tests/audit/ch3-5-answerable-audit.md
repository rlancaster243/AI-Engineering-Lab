# WP-1 Audit — Q12–Q16 (gold passages in chapters 3, 4, 5)

## Method and evidence (read-only)
- Read `tests/test-set.json` and all 958 lines of `tests/corpus/pg43-chapters-1-5.txt`
  (chapter headings at lines 1, 227, 529, 615, 774).
- A `python3` blank-line split confirmed for each of Q12–Q16 that the gold `text` equals
  its cited `line_start..line_end` verbatim, occurs exactly once in the excerpt, and has the
  cited chapter/title/paragraph (paragraph numbers exclude the chapter-heading line, matching Q01/Q08).
- Candidate paragraphs from whole-corpus `grep -niE` searches were read in full (chapters 1–5).
  No files were changed.

## Q12 — Jekyll's label for Lanyon
**Gold:** ch3 "DR. JEKYLL WAS QUITE AT EASE" p3, lines 550–557; verbatim, 1 occurrence.
- **(a) Fully/unambiguously answered?** Yes. Jekyll calls Lanyon a "hide-bound pedant" twice and an
  "ignorant, blatant pedant"; the three uses of "pedant" support "repeatedly".
- **(b) Reference note accurate?** Yes: the labels, Lanyon's attribution of "scientific heresies",
  and the "good fellow... excellent fellow" caveat all match. **NIT:** "what Lanyon called his
  scientific heresies" has an ambiguous "his" (nearest noun is Lanyon); intended referent is Jekyll.
- **(c) Other passages in whole corpus?** None. Searches: `hide-bound|pedant|scientific|heres|Lanyon`.
  Hits: 553/554/556 (gold); 16 "Cain's heresy" (ch1 p1 3–20); 216 "pedantically exact"
  (ch1 p26 215–218, Enfield to Utterson); 264–305 (ch2 p3–p11, Lanyon speaking about Jekyll).
  Rejected candidate: ch2 p9 lines 290–295 (reverse direction — Lanyon calls Jekyll's ideas
  "unscientific balderdash", not Jekyll labelling Lanyon).
- **(d) Wording:** Clear, no answer leak; "in chapter 3" is appropriate scoping.
- **Finding Q12 — NIT:** reference note pronoun ambiguity; fix "his" to "Jekyll's".

## Q13 — Jekyll and Mr. Hyde
**Gold:** ch3 p11, lines 583–591; verbatim, 1 occurrence.
- **(a) Fully/unambiguously answered?** Yes: "the moment I choose, I can be rid of Mr. Hyde."
- **(b) Reference note accurate?** Yes: "be rid of Mr. Hyde" matches, as does the pledge
  "I give you my hand upon that."
- **(c) Other passages in whole corpus?** None. Searches: `rid of|choose|choice|done with|dispose`.
  Hits: 116 "if you choose to make capital..." (ch1 p8 77–139, unrelated cheque story); 586/588
  (gold); 831–833 (ch5 p9 831–833, Jekyll says "I am quite done with him", not what he can do at
  will); 811–815 (ch5 p5 811–815, later vow "never set eyes on him again... done with him",
  not the "moment I choose" claim). Ch3 p14 lines 598–605 states interest in Hyde, not removal.
- **(d) Wording:** Clear, no answer leak.

## Q14 — The murderer's stick
**Gold:** ch4 "THE CAREW MURDER CASE" p6, lines 682–685; verbatim, 1 occurrence.
- **(a) Fully/unambiguously answered?** Yes: Utterson recognises the broken stick as one he gave
  Henry Jekyll many years before; ch4 p2 lines 654–663 establishes this stick as the murder weapon.
- **(b) Reference note accurate?** Yes: "presented many years before to Henry Jekyll" matches.
- **(c) Other passages in whole corpus?** None. Searches: `\bstick\b|\bcane\b|presented`.
  Hits: 67 (ch1 p5 66–68, Enfield's own cane, unrelated); 120 "stick out" (ch1 p8, not a stick);
  642/645 (ch4 p1 617–652, Hyde's heavy cane, owner unnamed); 656 (ch4 p2 654–663, broken murder
  stick, owner unnamed); 680 (ch4 p5 676–680, officer shows the stick, no owner); 755 (ch4 p16
  743–758, other half found in Hyde's rooms, no ownership statement); 761 (ch4 p17 760–764,
  "never would have left the stick", no owner); 683/685 (gold). No second owner identification.
- **(d) Wording:** Clear, no answer leak; "according to Mr. Utterson's recognition" points to this paragraph.

## Q15 — The old woman on Mr. Hyde's habits
**Gold:** ch4 p12, lines 723–729; verbatim, 1 occurrence.
- **(a) Fully/unambiguously answered?** Yes: he came in very late, left in under an hour, his habits
  are very irregular, he is often absent, and she had not seen him for nearly two months until yesterday.
- **(b) Reference note accurate?** Yes: all statements match the passage; "(nearly two months until
  yesterday)" matches "nearly two months since she had seen him till yesterday."
- **(c) Other passages in whole corpus?** None. Searches: `habit|irregular|absent|two months|old woman`.
  Hits: 339 "habit of mysterious things" (ch2 p13 313–345, unrelated); 723/727/728 (gold); 743
  (ch4 p16 743–758, old woman/house but no statement on habits); 885 "by habit" (ch5 p21 876–887,
  Utterson). Rejected candidates: ch2 p47 lines 496–498 (Poole: "we see very little of him...
  mostly comes and goes by the laboratory" — different speaker/place); ch4 p11 lines 713–721
  (address description only).
- **(d) Wording:** Clear, no answer leak.

## Q16 — The letter signed Edward Hyde
**Gold:** ch5 "INCIDENT OF THE LETTER" p11, lines 839–845; verbatim, 1 occurrence.
- **(a) Fully/unambiguously answered?** Yes: the letter says Jekyll is the writer's benefactor
  (unworthily repaid for a thousand generosities), need not fear for his safety, and Hyde has
  means of escape on which he relies.
- **(b) Reference note accurate?** Accurate as far as it goes: safety and escape match. **NIT:** it
  omits the letter's opening claim that Jekyll is Hyde's benefactor and that Hyde has "long so
  unworthily repaid [him] for a thousand generosities".
- **(c) Other passages in whole corpus?** None. Searches: `signed|signified|letter|Edward|handwriting|hand`.
  Hits: 125 (ch1 p8, cheque signature, unrelated); 823 (ch5 p7 821–826, Jekyll says he received a
  letter, no contents); 837 (ch5 p10 835–837, Utterson asks to see it); 839–845 (gold); 872–879
  (ch5 p20 871–874 / p21 876–887, how the letter
  arrived); 906–945 (ch5 p22–p33 889–945, Guest's handwriting comparison); 924/944 (odd hand /
  identical hands, not letter contents). No other passage reports the letter's text.
- **(d) Wording:** Clear, no answer leak; "signed Edward Hyde" identifies the unique letter.

## Verdict table
| Question | Verdict | Severity | One-line suggested fix |
|---|---|---|---|
| Q12 | OK | NIT | In note, change "his scientific heresies" to "Jekyll's scientific heresies". |
| Q13 | OK | — | None. |
| Q14 | OK | — | None. |
| Q15 | OK | — | None. |
| Q16 | OK | NIT | Add the "benefactor / unworthily repaid for a thousand generosities" clause to the note. |

AUDIT RESULT: 2 findings (0 BLOCKER, 0 MAJOR)
