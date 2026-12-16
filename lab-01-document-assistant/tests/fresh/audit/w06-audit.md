# Audit of fresh-set questions (w06)

| id | verdict | one-line reason |
|---|---|---|
| w06-1 | OK | CH5 P20 alone states Poole's answer (only post, only circulars), and no other paragraph reports it. |
| w06-2 | OK | CH5 P21 gives the exact newsboy announcement, and no other paragraph quotes it. |
| w06-3 | OK | CH5 P25 has Utterson's description "a murderer's autograph"; CH5 P31 is Guest's later remark, not Utterson's. |
| w06-4 | OK | CH5 P26 gives Guest's post-study conclusion "not mad"; CH5 P24 is only his earlier, pre-study opinion that the man "was mad." |
| w06-5 | OK | CH5 P33 alone reports the "singular resemblance" (identical in many points, differently sloped). |

## w06-1

- Gold: CH5 P20, lines 871-874: "On his way out, the lawyer stopped and had a word or two with Poole. 'By the bye,' said he, 'there was a letter handed in to-day: what was the messenger like?' But Poole was positive nothing had come except by post; 'and only circulars by that,' he added."
- FULL ANSWER: The paragraph fully answers the question: Poole is "positive nothing had come except by post" and adds "only circulars by that," so there was no messenger. The reference note is supported.
- UNIQUE: `paras.py search messenger` returns only CH5 P20; `paras.py search circulars` returns only CH5 P20. CH5 P13 ("But it bore no postmark. The note was handed in.") is Jekyll's statement, not Poole's, and P21 ("Plainly the letter had come by the laboratory door") is Utterson's inference; neither gives Poole's answer.
- SELF-CONTAINED: Names Dr. Jekyll, Poole and Utterson and the episode; no reference to "the passage" or paragraph numbers.
- FAIR: A real Wh-question, not yes/no or a request to quote. The wording borrows only short phrases ("letter handed in," "messenger"), not a long verbatim copy.

## w06-2

- Gold: CH5 P21, lines 879-881: "The newsboys, as he went, were crying themselves hoarse along the footways: 'Special edition. Shocking murder of an M.P.'"
- FULL ANSWER: The paragraph contains the complete announcement, and the reference note quotes it correctly.
- UNIQUE: `paras.py search newsboys` and `paras.py search "Special edition"` return only CH5 P21. CH5 P3 says only "They were crying it in the square" and does not state the announcement's content.
- SELF-CONTAINED: Refers to Utterson leaving Dr. Jekyll's house, a book event; no hidden passage or paragraph reference.
- FAIR: A real Wh-question; the echo "along the footways" is a short phrase, not a long verbatim copy.

## w06-3

- Gold: CH5 P25, lines 918-921: "'I have a document here in his handwriting; it is between ourselves, for I scarce know what to do about it; it is an ugly business at the best. But there it is; quite in your way: a murderer's autograph.'"
- FULL ANSWER: Utterson calls the document "a murderer's autograph," exactly as the reference note says.
- UNIQUE: `paras.py search autograph` finds CH5 P25 and CH5 P31. P31 is Guest's later comment ("it's a very interesting autograph") after comparing sheets, not Utterson's description when handing over the document. `paras.py search handwriting` finds only CH5 P22 (narration about Guest) and P25; no other paragraph has Utterson describing the document as a murderer's autograph.
- SELF-CONTAINED: Names Utterson and Mr. Guest and the book episode; no passage/paragraph reference.
- FAIR: A real Wh-question, not yes/no or quote-request; "document in the murderer's handwriting" is a brief echo of the text, not a long copy.

## w06-4

- Gold: CH5 P26, lines 923-924: "Guest's eyes brightened, and he sat down at once and studied it with passion. 'No sir,' he said: 'not mad; but it is an odd hand.'"
- FULL ANSWER: Guest concludes the writer is "not mad" and adds "it is an odd hand"; the reference note is supported.
- UNIQUE: `paras.py search mad` finds CH5 P24 ("The man, of course, was mad.") and CH5 P26 ("not mad"). P24 is Guest's pre-study remark, contradicted after study; the question's "After Mr. Guest has studied" selects P26 only. Other "mad" hits (CH1 P2, CH1 P8, CH2 P1, CH2 P2, CH2 P17, CH3 P1, CH4 P1, CH5 P4) are unrelated. `paras.py search "odd hand"` returns only CH5 P26.
- SELF-CONTAINED: Refers to Guest studying "the murderer's letter," a known book incident; no passage or paragraph reference.
- FAIR: A real Wh-question, not yes/no or quote-request; wording is not copied at length from the paragraph.

## w06-5

- Gold: CH5 P33, lines 943-945: "'Well, sir,' returned the clerk, 'there's a rather singular resemblance; the two hands are in many points identical: only differently sloped.'"
- FULL ANSWER: Guest reports "a rather singular resemblance," with the hands "in many points identical" and "only differently sloped"; the reference note is accurate.
- UNIQUE: `paras.py search resemblance`, `paras.py search identical`, and `paras.py search sloped` each return only CH5 P33. `paras.py search compare` finds CH5 P31 (the comparison itself: "the clerk laid the two sheets of paper alongside and sedulously compared their contents") and CH5 P32 (Utterson's question "Why did you compare them, Guest?"); neither reports the resemblance.
- SELF-CONTAINED: Names Mr. Guest and Utterson and refers to the two hands compared in the book; no reference to "the passage" or paragraph numbers.
- FAIR: A real Wh-question, not yes/no or quote-request; wording is a short paraphrase, not a long verbatim copy.
