# Fresh-set audit — The Strange Case of Dr. Jekyll and Mr. Hyde (ch. 1–5)

| id | verdict | reason |
|---|---|---|
| w02-1 | OK | CH2 P2 alone gives the full answer (“madness” → “disgrace”); no other paragraph characterizes the will. |
| w02-2 | OK | CH2 P3 alone gives the destination (Cavendish Square, Dr. Lanyon’s house); no other paragraph states where he set out. |
| w02-3 | OK | CH2 P10 alone gives Utterson’s interpretation (“only differed on some point of science … nothing worse”); no rival paragraph. |
| w02-4 | OK | CH2 P13 alone gives what seeing Hyde’s face would explain (mystery, “strange preference or bondage,” “startling clauses of the will”); no rival paragraph. |
| w02-5 | DEFECT | Question “What happened after …” is too broad: CH2 P26 (Hyde agrees, gives his Soho address) and P27 also answer what happened after the request, so P25 is not uniquely answering. Reword to target P25’s immediate reaction. |

## w02-1 — OK

- Gold: CH2 P2, lines 259–260: “I thought it was madness,” he said, as he replaced the obnoxious paper in the safe, “and now I begin to fear it is disgrace.”
- FULL ANSWER: Both parts of what he had thought and now thinks are in the paragraph; the reference_answer_note matches exactly.
- UNIQUE: `paras.py search madness` returns only CH2 P2. `paras.py search disgrace` returns CH2 P2 and CH2 P50, but P50 is “the cancer of some concealed disgrace,” about Jekyll’s supposed past sin, not about the will document. No other paragraph answers.
- SELF-CONTAINED: Names the will and Utterson’s action; no reference to the passage or paragraph numbers.
- FAIR: A genuine “what did he think” question, and the wording is a short paraphrase, not a verbatim copy.

## w02-2 — OK

- Gold: CH2 P3, lines 262–265: “set forth in the direction of Cavendish Square, that citadel of medicine, where his friend, the great Dr. Lanyon, had his house … ‘If anyone knows, it will be Lanyon,’ he had thought.”
- FULL ANSWER: The single question (“where”) is answered by “Cavendish Square” / Dr. Lanyon’s house; the reference note is accurate. The “about Mr. Hyde” premise is supported by the chapter’s context (CH2 P10: “Did you ever come across a _protégé_ of his—one Hyde?”), though the gold paragraph itself only names the destination.
- UNIQUE: `paras.py search Cavendish` returns only CH2 P3. `search Lanyon` returns P3, P4, P6, P7, P11, CH3 P3; P4 describes his arrival at Lanyon’s dining-room, but none of these states where Utterson set out. P3 is the direct answer.
- SELF-CONTAINED: A book reader knows Utterson, Jekyll’s will, and the old friend; no passage reference.
- FAIR: A real “where” question, not yes/no or a quote request; wording is not copied at length.

## w02-3 — OK

- Gold: CH2 P10, lines 297–303: “This little spirit of temper was somewhat of a relief to Mr. Utterson. ‘They have only differed on some point of science,’ he thought … he even added: ‘It is nothing worse than that!’”
- FULL ANSWER: The gold paragraph gives Utterson’s full interpretation (differed only on a point of science; nothing worse), and the reference note is correct. The flushing premise comes from CH2 P9 (“added the doctor, flushing suddenly purple”), which motivates the question; the interpretation itself is fully in P10.
- UNIQUE: `paras.py search differed` returns CH2 P10 and CH4 P18 (“the few who could describe him differed widely,” unrelated). `search "point of science"` and `search "nothing worse"` return only CH2 P10. CH3 P3 mentions Lanyon and Jekyll’s “scientific heresies,” but it is Jekyll speaking, not Utterson’s interpretation.
- SELF-CONTAINED: Recognizable from the novel; no passage/paragraph reference.
- FAIR: A real character question with a short, non-verbatim formulation.

## w02-4 — OK

- Gold: CH2 P13, lines 313–345: “If he could but once set eyes on him, he thought the mystery would lighten and perhaps roll altogether away … He might see a reason for his friend’s strange preference or bondage … and even for the startling clauses of the will.”
- FULL ANSWER: P13 alone gives all elements of what seeing Hyde’s face would explain (the mystery, the strange preference/bondage, the startling clauses); reference note is accurate. The night and “Mr. Enfield’s tale” are also in P13.
- UNIQUE: `paras.py search lighten`, `search "strange preference"`, and `search "startling clauses"` each return only CH2 P13. CH2 P50 has “the strange clauses of the will,” but there Utterson is worrying about Hyde inheriting, not about what seeing Hyde’s face would explain. No rival paragraph.
- SELF-CONTAINED: Refers to events/characters of the book only; no hidden passage reference.
- FAIR: A real question, not yes/no or a quotation request; not a long verbatim copy.

## w02-5 — DEFECT

- Gold: CH2 P25, lines 401–404: “Mr. Hyde appeared to hesitate, and then, as if upon some sudden reflection, fronted about with an air of defiance; and the pair stared at each other pretty fixedly for a few seconds. ‘Now I shall know you again,’ said Mr. Utterson. ‘It may be useful.’”
- FULL ANSWER / UNIQUE: The question asks broadly “What happened after Mr. Utterson asked Mr. Hyde to let him see his face?” (the request is CH2 P24, line 399: “Will you let me see your face?”). P25 answers the immediate reaction, but CH2 P26, lines 406–407, also answers what happened next: “‘Yes,’ returned Mr. Hyde, ‘it is as well we have met; and _à propos_, you should have my address.’ And he gave a number of a street in Soho.” CH2 P27, lines 409–411, continues the aftermath (“can he, too, have been thinking of the will?”). Thus another paragraph answers the same open “what happened after” question, and the gold paragraph does not capture the whole outcome (Hyde’s reply and the address). The reference note is accurate for P25 but the question is not uniquely tied to it.
- SELF-CONTAINED: Yes (names the characters and action); no passage reference.
- FAIR: A real event question, not yes/no or a quote request, and not copied verbatim.
- Minimal fix (reword, do not drop): replace the broad question with one that targets P25’s immediate reaction, e.g. “When Mr. Utterson asked to see his face, how did Mr. Hyde respond at first, and what did Mr. Utterson say then?” This is answered uniquely by P25 (“hesitate … fronted about with an air of defiance … stared … ‘Now I shall know you again … It may be useful.’”), while excluding the subsequent spoken reply and address in P26.
