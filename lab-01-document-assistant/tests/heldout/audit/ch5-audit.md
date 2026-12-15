# Audit of chapter 5 held-out questions

| id | verdict | reason |
|----|---------|--------|
| H25 | OK | Gold P1 fully describes the laboratory/theatre and the cabinet where Utterson meets Jekyll; no other paragraph describes that interior; note accurate. |
| H26 | OK | Gold P5 contains both the oath and the "all at an end"/"never more be heard of" ending; unique after Carew's murder; note accurate. |
| H27 | OK | Gold P19 gives Jekyll's exact reply ("a lesson...") and gesture; the suggestion is Utterson's in P18; unique; note accurate. |
| H28 | OK | Gold P22 gives all the reasons (handwriting critic, knows Poole/heard of Hyde, man of counsel); unique; note accurate. |
| H29 | OK | Gold P31 gives both the side-by-side comparison and the returned remark "it's a very interesting autograph"; unique; note accurate. |
| H30 | OK | Gold P38 gives the locking in the safe and the "Henry Jekyll forge for a murderer!" thought; unique; note accurate. |

## H25

Gold: CH5 P1 (lines 776-799).

- FULL ANSWER: The question has two parts. Part 1 ("What does Utterson find there"): P1 describes being carried "across a yard which had once been a garden, to the building which was indifferently known as the laboratory or dissecting rooms", crossing "the theatre ... lying gaunt and silent, the tables laden with chemical apparatus, the floor strewn with crates and littered with packing straw", then a stair to a red-baize door and "the doctor's cabinet ... a large room fitted round with glass presses, furnished ... with a cheval-glass and a business table, and looking out upon the court by three dusty windows barred with iron." Part 2 ("where does he finally meet Jekyll"): "and there, close up to the warmth, sat Dr. Jekyll, looking deathly sick." Both parts are present.
- REFERENCE NOTE: Every detail matches P1: "gaunt and silent", "crates and ... packing straw", "red baize", "glass presses", "cheval-glass", "business table", "three dusty windows barred with iron", "close up to the warmth ... looking deathly sick."
- UNIQUE: `paras.py search laboratory` returns CH2 P47 ("he mostly comes and goes by the laboratory", quoted by Poole), CH5 P1, and CH5 P21 ("letter had come by the laboratory door; possibly ... written in the cabinet"). `search theatre` returns only CH1 P1 (Utterson "enjoyed the theatre") and CH5 P1. `search cheval` and `search "red baize"` return only CH5 P1. `search cabinet` returns CH2 P40 (oak cabinets in Jekyll's hall) and CH5 P21 (speculation), neither of which answers.
- SELF-CONTAINED: Yes; identifies the visit and the room without pointing to a passage or paragraph number.
- FAIR: Real two-part question; not yes/no; wording paraphrases ("part of Jekyll's house used as a laboratory") rather than copying P1.

## H26

Gold: CH5 P5 (lines 811-815).

- FULL ANSWER: P5: "Utterson, I swear to God ... I swear to God I will never set eyes on him again. I bind my honour to you that I am done with him in this world. It is all at an end. And indeed he does not want my help; you do not know him as I do; he is safe, he is quite safe; mark my words, he will never more be heard of." This supplies the oath about Hyde and the predicted end of the business.
- REFERENCE NOTE: Supports every clause: "swears ... never set eyes on Hyde again", "binds his honour that he is done with Hyde in this world", "'all at an end'", "does not want my help", "safe, he is quite safe", "'will never more be heard of.'"
- UNIQUE: `search "swear"`, `search "never set eyes"`, `search "quite safe"`, `search "never more be heard"` all return only CH5 P5. CH3 P11 ("the moment I choose, I can be rid of Mr. Hyde") predates Carew's murder and is not the sworn statement asked for; CH5 P9 ("I am quite done with him") is in the same conversation but gives neither the oath nor the ending.
- SELF-CONTAINED: Yes; the murder and speakers are named, with no reference to the passage.
- FAIR: Real question, not yes/no, not a request to quote; wording is not copied from P5 at length.

## H27

Gold: CH5 P19 (lines 867-869).

- FULL ANSWER: P19 is Jekyll's response: "'I have had what is far more to the purpose,' returned the doctor solemnly: 'I have had a lesson—O God, Utterson, what a lesson I have had!' And he covered his face for a moment with his hands." The preceding paragraph P18 supplies Utterson's suggestion ("He meant to murder you. You had a fine escape.").
- REFERENCE NOTE: Correct; "far more to the purpose" and the "lesson" exclamation are exact, and the gesture ("covered his face for a moment with his hands") is supported.
- UNIQUE: `search "far more to the purpose"` and `search lesson` return only CH5 P19 in the relevant sense (CH1 P27's "another lesson to say nothing" is unrelated). No other paragraph records Jekyll's response to this suggestion.
- SELF-CONTAINED: Yes; Utterson's suggestion is stated in the question rather than left hidden.
- FAIR: Real open question; not yes/no; question wording is a paraphrase ("narrow escape" for the text's "fine escape"), not a verbatim copy.

## H28

Gold: CH5 P22 (lines 889-911).

- FULL ANSWER: P22 gives the reasons: "he knew Poole; he could scarce have failed to hear of Mr. Hyde's familiarity about the house; he might draw conclusions: was it not as well, then, that he should see a letter which put that mystery to rights? and above all since Guest, being a great student and critic of handwriting, would consider the step natural and obliging? The clerk, besides, was a man of counsel; he could scarce read so strange a document without dropping a remark; and by that remark Mr. Utterson might shape his future course." All reasons are present.
- REFERENCE NOTE: Accurate: "great student and critic of handwriting", "he knew Poole", "could scarce have failed to hear of Mr. Hyde's familiarity", "consider the step natural and obliging", "man of counsel", "dropping a remark".
- UNIQUE: `search "head clerk"`, `search handwriting`, `search Guest` show P22 is the only paragraph explaining the choice of Guest. The surrounding P23-P37 report the conversation and handwriting comparison but do not state why Utterson chose him.
- SELF-CONTAINED: Yes; names Guest and the letter without hidden passage references.
- FAIR: Real "why" question; not yes/no; question is short and paraphrased, not a long copy.

## H29

Gold: CH5 P31 (lines 935-938).

- FULL ANSWER: P31: "'One moment. I thank you, sir;' and the clerk laid the two sheets of paper alongside and sedulously compared their contents. 'Thank you, sir,' he said at last, returning both; 'it's a very interesting autograph.'" This answers both what Guest does and what he says on returning them.
- REFERENCE NOTE: Supported: the two sheets are laid "alongside", their contents "sedulously compared" (rendered "earnestly compares"), and both are returned with "it's a very interesting autograph."
- UNIQUE: `search "two sheets"` and `search compared` return only CH5 P31 for the paper comparison; `search autograph` returns CH5 P25 ("a murderer's autograph", Utterson's description of Hyde's document) and P31, and P25 does not report Guest's action or remark.
- SELF-CONTAINED: Yes; both documents are identified in the question, and no passage/paragraph is referenced.
- FAIR: Real two-part event question; not yes/no; not a long verbatim copy (only the concept "two sheets of paper" overlaps).

## H30

Gold: CH5 P38 (lines 955-958).

- FULL ANSWER: P38: "no sooner was Mr. Utterson alone that night, than he locked the note into his safe, where it reposed from that time forward. 'What!' he thought. 'Henry Jekyll forge for a murderer!' And his blood ran cold in his veins." This covers both his action with the note and his thought.
- REFERENCE NOTE: Accurate: locking "the note into his safe", "where it reposed from that time forward" ("where it stays from then on"), the quoted thought, and blood running cold.
- UNIQUE: `search forge` and `search "blood ran cold"` return only CH5 P38. `search safe` also returns CH2 P1-P2, where Utterson opens his safe to take out Jekyll's will, not the note, and no thought about forgery; thus those do not answer the question.
- SELF-CONTAINED: Yes; "the evening with Mr. Guest" and "Dr. Jekyll's note" are book events/objects, with no reference to a passage or paragraph.
- FAIR: Real two-part question; not yes/no; wording is not copied at length from P38.
