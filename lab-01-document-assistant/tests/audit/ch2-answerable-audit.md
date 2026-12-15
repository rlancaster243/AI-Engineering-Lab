# WP-1 audit — chapter 2 answerable questions (Q08–Q11)

Scope: Q08–Q11 only; gold passages are in chapter 2 (`SEARCH FOR MR. HYDE`, corpus lines 227–528).
Method: read-only `python3`/`grep` over `tests/corpus/pg43-chapters-1-5.txt` and `tests/test-set.json`; every candidate paragraph was read in full. No files edited except this audit.

## Mechanical checks (all four)

`python3` re-derived chapter headings and blank-line-delimited paragraphs from the corpus and compared each gold record against the file:

| Q | chapter / para | lines | verbatim match | occurrences in corpus | blank-line block | declared para |
|---|---|---|---|---|---|---|
| Q08 | ch2 p1 | 229–257 | yes | 1 | yes | 1 |
| Q09 | ch2 p9 | 290–295 | yes | 1 | yes | 9 |
| Q10 | ch2 p14 | 347–351 | yes | 1 | yes | 14 |
| Q11 | ch2 p17 | 372–378 | yes | 1 | yes | 17 |

Headings found at lines 1, 227, 529, 615, 774; chapter 2 starts at line 227 and ends before 529. Chapter titles match (`SEARCH FOR MR. HYDE`).

## Q08 — "What does Dr. Jekyll's will provide about Edward Hyde?"

- (a) **Yes.** Gold (ch2 p1, L229–257) states both provisions: on Jekyll's decease all his possessions pass to "his 'friend and benefactor Edward Hyde'" (L241–243); on Jekyll's "disappearance or unexplained absence for any period exceeding three calendar months" Hyde steps into his shoes, free of burden "beyond the payment of a few small sums to the members of the doctor's household" (L243–248).
- (b) **Accurate.** The note states both triggers, the three-calendar-month threshold, and the household-sums exception; "apart from small sums to the household" matches the second clause. Tense and scope are faithful.
- (c) **No second full answer.** Searches: `possessions|will\b|testament|inherit|decease|disappearance|unexplained absence|three calendar months|terms in your will`. Other paragraphs that mention the will were read and checked:
  - ch2 p13 L313–345: "startling clauses of the will" only; no provisions.
  - ch2 p27 L409–411: Utterson wonders whether Hyde has "been thinking of the will?"; no provisions.
  - ch2 p50 L504–527: "strange clauses of the will" and Hyde "impatient to inherit" (L524); no terms.
  - ch3 p2–p5 L547–563: Utterson/Jekyll discuss the will; Jekyll says it distressed Utterson, but states no provision.
  - ch5 p16 L857–859: "it was Hyde who dictated the terms in your will about that disappearance?"; confirms Hyde's role, not what the terms provide.
  None gives both bequest clauses; the gold passage is the only passage that states what the will provides.
- (d) **Clear, no leak.** It asks for the will's provisions about Hyde without naming either trigger, the three-month period, or the household exception.

## Q09 — "Why does Dr. Lanyon say he has seen so little of Henry Jekyll?"

- (a) **Yes.** Gold (ch2 p9, L290–295): Lanyon says it is more than ten years since Jekyll became "too fanciful for me", that he "began to go wrong, wrong in mind", that he sees "devilish little of the man", and calls it "unscientific balderdash" that "would have estranged Damon and Pythias."
- (b) **Accurate.** The note correctly gives the ten-year estrangement, "too fanciful", 'wrong in mind', and Lanyon's "unscientific balderdash" description. ("has become" compresses "it is more than ten years since ... became" without changing the meaning.)
- (c) **No second full answer.** Searches: `Lanyon|fanciful|wrong in mind|balderdash|ten years|differed on some point|scientific heresies|hide-bound pedant`.
  - ch2 p7 L285–286: Lanyon says "I see little of him now"; the premise, no reason.
  - ch2 p10 L297–303: Utterson's inference "They have only differed on some point of science"; derivative and less specific, and not Lanyon's stated reason.
  - ch3 p3 L550–557: Jekyll's side (calls Lanyon a "hide-bound pedant", mentions "scientific heresies"); does not give Lanyon's reason for seeing little of Jekyll.
  None independently answers the question as worded.
- (d) **Clear, no leak.** "Seen so little" paraphrases Lanyon's premise; the answer (ten years, fanciful, wrong in mind, balderdash) is not disclosed.

## Q10 — "From that time forward, what does Mr. Utterson begin to do, and where?"

- (a) **Yes.** Gold (ch2 p14, L347–351): "From that time forward, Mr. Utterson began to haunt the door in the by-street of shops", at all hours and at all lights; "the lawyer was to be found on his chosen post."
- (b) **Accurate.** "He haunts the door in the by-street of shops at all hours" matches L347–351, including the "at all hours" detail.
- (c) **No second full answer.** Searches: `haunt|by-street|chosen post|at all hours|his post|watcher|patrol|door`.
  - ch2 p13 L313–345: the lead-in (Utterson's night of questioning, then curiosity "to behold the features of the real Mr. Hyde", L335–337); states no action of haunting. This is the antecedent of "that time".
  - ch2 p16 L355–370: continuation at the post ("And at last his patience was rewarded", "some minutes at his post", "nightly patrols", L362–364), in the same by-street; it is a later scene, not a statement of what he began to do from that time, so not an independent answer.
  - ch1 p3 L40–51: describes the by-street/door; no Utterson action.
  - ch2 p17 L372–378 and p19–p20: the encounter; no statement of the habit.
  None is a second valid answer.
- (d) **MINOR defect — unclear deictic.** "From that time forward" has no antecedent in a standalone question; it also copies the gold passage's opening phrase verbatim, which is an avoidable retrieval cue. It does not leak the answer content (the door, by-street, shops, and haunting are absent from the question). Fix: replace the opening with "After resolving to see Mr. Hyde's face" (grounded in ch2 p13 L335–337) or use a matching context-bearing phrase; keep the "what ... and where?" part.

## Q11 — "How does the narrator describe Mr. Hyde when Utterson first sees him approaching the door?"

- (a) **Yes.** Gold (ch2 p17, L372–378): the narrator says he "was small and very plainly dressed", that "the look of him ... went somehow strongly against the watcher's inclination", that he made straight for the door "crossing the roadway to save time", and "drew a key from his pocket like one approaching home." This is the first sighting and answers the question fully.
- (b) **Accurate.** The note correctly gives small/plainly dressed, the repugnant effect on the watcher, crossing the road to save time, and drawing a key. It compresses "the look of him ... went ... against" to "he went ... against", which preserves the sense.
- (c) **No second full answer to this wording.** Searches: `plainly dressed|small and|drew a key|approaching home|watcher|dwarfish|pale and|displeasing smile|deform|ugly|little man|sneering|Juggernaut|wicked-looking|husky|troglodytic`. Candidates read:
  - ch1 p8 L77–139 (Enfield's story): "one a little man" (L84), "damned Juggernaut" (L91), "black sneering coolness" (L115); Enfield's account, not the narrator at Utterson's sighting.
  - ch1 p22 L195–202: Enfield's "He is not easy to describe ... deformed somewhere ... I can't describe him"; same exclusion.
  - ch2 p37 L434–451: the closest competing description — "Mr. Hyde was pale and dwarfish", "impression of deformity", "displeasing smile", "husky, whispering and somewhat broken voice". It is Utterson's retrospective view after Hyde has left, not the moment "when Utterson first sees him approaching the door", so it does not answer the question as worded; the temporal qualifier in Q11 is what keeps it out and should be kept.
  - ch4 p1 L617–652 ("another and very small gentleman", maid's view) and ch4 p8 L689–690 ("Particularly small and particularly wicked-looking", maid via officer); different observer and occasion.
  None is a second valid answer.
- (d) **Clear, no leak.** The sighting clause identifies the moment without naming smallness, plain dress, the watcher's reaction, or the key.

## Verdicts

| Question | Verdict | Severity | One-line suggested fix |
|---|---|---|---|
| Q08 | OK | — | None. |
| Q09 | OK | — | None. |
| Q10 | defect | MINOR | Replace "From that time forward" with "After resolving to see Mr. Hyde's face" (or another self-contained anchor); keep the rest. |
| Q11 | OK | — | None (keep the "when Utterson first sees him approaching the door" qualifier, which excludes ch2 p37). |

AUDIT RESULT: 1 findings (0 BLOCKER, 0 MAJOR)
