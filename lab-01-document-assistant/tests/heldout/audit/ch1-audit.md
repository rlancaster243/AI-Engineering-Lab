# Held-out question audit — chapter 1 ("Story of the Door")

| ID | Verdict | One-line reason |
|----|---------|-----------------|
| H01 | OK | CH1 P3 gives both the Sunday appearance and the reasons it catches the eye; only paragraph describing the Sunday street. |
| H02 | OK | CH1 P6 supplies the full quoted answer ("with a very odd story"); phrase occurs nowhere else. |
| H03 | OK | CH1 P16 contains all of Enfield's self-noted observations and the smoking-chimney inference; no rival paragraph. |
| H04 | OK | CH1 P19 states the "one point" (the name of the man who walked over the child); uniquely phrased. |
| H05 | OK | CH1 P25 contains both "your tale has gone home" and the instruction to correct any inexact point; unique. |
| H06 | OK | CH1 P26 contains both the insistence ("he has it still") and the timing ("not a week ago"); unique. |

## H01
Question: "How does the by-street that Mr. Utterson and Mr. Enfield walk down in a busy quarter of London appear on Sundays, and why does it catch the eye of a passer-by?" Gold: CH1 P3 (lines 40–51).

- FULL ANSWER: P3 says: "Even on Sunday, when it veiled its more florid charms and lay comparatively empty of passage, the street shone out in contrast to its dingy neighbourhood, like a fire in a forest; and with its freshly painted shutters, well-polished brasses, and general cleanliness and gaiety of note, instantly caught and pleased the eye of the passenger." Both parts (Sunday appearance; why it attracts the eye) are present, and the reference note matches the text (it quotes "shone out in contrast to its dingy neighbourhood, like a fire in a forest" and "general cleanliness and gaiety of note").
- UNIQUE: `paras.py search sunday` finds CH1 P2 (the pair's "Sunday walks," not a description of the street), CH1 P3 (gold), and CH2 P1 (Utterson's custom "of a Sunday"). `search florid` and `search fire forest` match only CH1 P3. The other by-street paragraphs (CH2 P14, P16, P38) describe Utterson's night patrols or the square around Jekyll's house, not the Sunday daytime appearance. No other paragraph answers.
- SELF-CONTAINED: No reference to "the passage" or paragraph numbers; a reader who knows the chapter can answer.
- FAIR: Two-part wh-question, not yes/no and not a quote request. Its longest verbatim overlap with P3 is the short phrase "by-street in a busy quarter of London"; the rest is reworded, so it is not a long verbatim copy.

## H02
Question: "When Mr. Enfield remarks on the strange door to Mr. Utterson, what does he say the door is connected with in his mind?" Gold: CH1 P6 (lines 70–72).

- FULL ANSWER: P6: "“It is connected in my mind,” added he, “with a very odd story.”" The reference note ("with a very odd story") is exact and supported.
- UNIQUE: `paras.py search connected mind` and `search odd story` match only CH1 P6. CH1 P10 has Enfield later calling the place "Black Mail House," but that is not what he says it is connected with in his mind. No other paragraph answers.
- SELF-CONTAINED: No reference to the passage or hidden numbering; the speaker is named in the question, and the answer is standard chapter content.
- FAIR: A genuine wh-question, not yes/no or "quote the line." The question echoes the short phrase "connected ... in my mind," but is not a long verbatim copy of the 30-word paragraph.

## H03
Question: "What does Mr. Enfield say he has observed for himself about the house with the strange door, and why does the chimney make him think somebody lives there?" Gold: CH1 P16 (lines 172–180).

- FULL ANSWER: P16: "“But I have studied the place for myself,” ... “It seems scarcely a house. There is no other door, and nobody goes in or out of that one but, once in a great while, the gentleman of my adventure. There are three windows looking on the court on the first floor; none below; the windows are always shut but they’re clean. And then there is a chimney which is generally smoking; so somebody must live there.”" This covers both the observations and the chimney inference; the reference note accurately restates them (including "three windows ... on the first floor; none below; the windows are always shut but they’re clean").
- UNIQUE: `paras.py search studied place` and `search chimney` point to CH1 P16 (the only other chimney hit is CH5 P1, "a lamp was set lighted on the chimney shelf," unrelated). CH1 P4 describes the street-side exterior ("showed no window"), but it is the narrator, not Enfield's "studied the place for myself" observations, and it says nothing of windows on the court or the smoking chimney. CH2 descriptions of the door also do not answer Enfield's observations. No other paragraph answers.
- SELF-CONTAINED: Refers only to characters and objects in the book; no "passage"/paragraph references.
- FAIR: Two-part wh-question, not yes/no or quote request; wording is paraphrased, with only short natural phrases such as "studied the place for myself" and "somebody must live there" echoed, not a long verbatim copy.

## H04
Question: "After walking on in silence, what does Mr. Utterson say is the one point he wants to ask Mr. Enfield about?" Gold: CH1 P19 (lines 187–188).

- FULL ANSWER: P19: "“But for all that,” continued the lawyer, “there’s one point I want to ask. I want to ask the name of that man who walked over the child.”" The reference note ("the name of the man who walked over the child") is exact.
- UNIQUE: `paras.py search one point` finds CH1 P19 and unrelated uses (CH1 P25 "inexact in any point," CH3 P14 Jekyll's "one point I should like you to understand," CH4 P18 "only on one point"), but only P19 has Utterson asking his "one point" of Enfield. CH1 P23 ("You are sure he used a key?") occurs after another silence, but Utterson does not call it "the one point I want to ask," and it is a different later question; it does not answer this question equally well.
- SELF-CONTAINED: No passage/paragraph references; the "walking on in silence" frame is chapter content, not hidden context.
- FAIR: A genuine wh-question, not yes/no or quote request. It reuses "one point I want to ask" (short phrase) but paraphrases the rest, so it is not a long verbatim copy.

## H05
Question: "When Mr. Utterson tells Mr. Enfield that he already knows the name of the other party in the cheque story, what does he say about Enfield's tale and what does he tell Enfield to do if anything in it is not exact?" Gold: CH1 P25 (lines 210–213).

- FULL ANSWER: P25: "“The fact is, if I do not ask you the name of the other party, it is because I know it already. You see, Richard, your tale has gone home. If you have been inexact in any point you had better correct it.”" Both requested pieces are present: his remark on the tale ("your tale has gone home") and the instruction ("if you have been inexact in any point you had better correct it"). The reference note is correct.
- UNIQUE: `paras.py search gone home`, `search inexact`, and `search correct` each match CH1 P25 (the only other "gone/home" hit is CH4 P12, "he had gone away," with "at home" in another clause, unrelated). No other paragraph has Utterson commenting on Enfield's tale or asking him to correct it.
- SELF-CONTAINED: The question names the speaker, listener, and "cheque story" from the book; a reader who knows the chapter can answer without the passage being shown, and there are no passage/paragraph references.
- FAIR: Two-part wh-question, not yes/no and not a request to quote; despite some echoed wording ("knows ... already," "inexact," "correct it"), it is a paraphrased question, not a long verbatim copy of P25.

## H06
Question: "After Mr. Utterson asks whether he is certain the man used a key, what does Mr. Enfield insist about the key, and how recently does he say he saw it used?" Gold: CH1 P26 (lines 215–218).

- FULL ANSWER: P26: "“The fellow had a key; and what’s more, he has it still. I saw him use it not a week ago.”" Both the insistence (he still has the key) and the recency ("not a week ago") are present. The reference note matches.
- UNIQUE: `paras.py search week ago` matches only CH1 P26. Other key mentions answer different matters: CH1 P8 ("whipped out a key") is Enfield's original narrative; CH1 P23 is Utterson's question; CH2 P17 ("drew a key from his pocket"), CH2 P21 ("blowing in the key"), CH2 P43 ("Mr. Hyde has a key"), and CH4 P11 ("key in hand") do not state Enfield's insistence or the "not a week ago" sighting. No other paragraph answers.
- SELF-CONTAINED: No "passage" or paragraph reference; the key and the questioner are chapter content.
- FAIR: Two-part wh-question, not yes/no or quote request; wording is paraphrased (only short phrases like "used a key" and "not a week ago" echo the text), not a long verbatim copy.
