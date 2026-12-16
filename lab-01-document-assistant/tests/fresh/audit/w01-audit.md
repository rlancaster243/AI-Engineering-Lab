# Audit of questions.json

| id | verdict | one-line reason |
|---|---|---|
| w01-1 | OK | Gold CH1 P5 fully gives Enfield's action with the cane, and no other paragraph does. |
| w01-2 | OK | Gold CH1 P11 contains Utterson's exact sudden question about the cheque drawer; no duplicate. |
| w01-3 | OK | Gold CH1 P12 contains Enfield's answer that the drawer "lives in some square or other"; no duplicate. |
| w01-4 | OK | Gold CH1 P20 gives the name Hyde to the man who trampled the child; no duplicate attribution to Enfield. |
| w01-5 | OK | Gold CH1 P23 contains Utterson's exact question about the key; no duplicate. |
| w01-6 | OK | Gold CH1 P27 contains Enfield's proposed bargain never to refer to the matter again; no duplicate. |

## w01-1

**Gold: CH1 P5, lines 66-68** (29 words):

> Mr. Enfield and the lawyer were on the other side of the by-street; but
> when they came abreast of the entry, the former lifted up his cane and
> pointed.

- **Full answer:** Yes. "the former" is Mr. Enfield, listed first in "Mr. Enfield and the lawyer," and he "lifted up his cane and pointed." This answers what he does with his walking stick when they come level with the court entry. The reference answer note quotes the same clause exactly.
- **Note check:** The note's gloss "drawing his companion's attention to the sinister building" is consistent with the text: the "entry" is the entry of "a certain sinister block of building" in CH1 P4 (lines 53-55), and pointing at it is plainly the gesture described. No claim in the note contradicts P5.
- **Unique:** `paras.py search cane` returns only CH1 P5 and CH4 P1. CH4 P1's cane is Carew's "heavy cane" (lines 617-652), not Enfield's. `search lifted` returns CH1 P5 and CH4 P11 ("the fog lifted"), and `search pointed`/`pointing` finds no other cane-pointing episode (CH1 P8 "pointing out" is verbal; CH4 P1 "his pointing" is Carew asking directions).
- **Self-contained / fair:** The scene is named by characters and place; no reference to a passage or paragraph. It is an open "what does he do" question, not yes/no or a quote request, and its wording paraphrases P5 ("walking stick" for "cane," "come level with" for "came abreast") rather than copying it at length.

## w01-2

**Gold: CH1 P11, lines 153-154** (23 words):

> From this he was recalled by Mr. Utterson asking rather suddenly: “And
> you don’t know if the drawer of the cheque lives there?”

- **Full answer:** Yes. The question asks what Utterson suddenly asks about the person who drew the cheque, and P11 gives his exact question: whether Enfield knows if "the drawer of the cheque lives there." The reference answer note matches this and identifies "there" as the place with the door, which Enfield's account has just named: CH1 P10 line 149, "Black Mail House is what I call the place with the door"; see also CH1 P8 lines 136-137, "that place with the door."
- **Note check:** The quoted question is exact and the note's "place with the door" is the referent of "there" in the immediately preceding account. Correct and supported.
- **Unique:** `paras.py search drawer` finds only this paragraph for the relevant sense (CH4 P16 "lock-fast drawers" is furniture). `search "drew the cheque"` finds only CH1 P10, where Enfield characterizes the drawer ("the very pink of the proprieties"), not where anyone asks about his residence. Utterson's other questions are different: P13 asks about "the—place with the door," P19 asks "the name of that man who walked over the child," and P23 asks "You are sure he used a key?" None supplies Utterson's sudden question about where the cheque drawer lives.
- **Self-contained / fair:** Names Utterson, Enfield, the child and the cheque; does not point to a passage or paragraph. It asks for the content of a question, not yes/no or a quotation, and is not a long verbatim copy of P11.

## w01-3

**Gold: CH1 P12, lines 156-157** (23 words):

> “A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
> noticed his address; he lives in some square or other.”

- **Full answer:** Yes. Enfield's reply reveals that he noticed the drawer's address and that "he lives in some square or other." This answers where the man who drew the cheque lives. The note's paraphrase is exact, and the inference "so the drawer does not live at the court with the door" follows from the sarcastic "A likely place, isn't it?" plus the stated square address.
- **Note check:** Supported by P12. P11's question ("the drawer of the cheque lives there?") supplies the antecedent for "his" and "he," so the answer is that the drawer lives in a square, not at the court.
- **Unique:** `paras.py search "some square"` returns only CH1 P12. `search address` returns CH2 P26 (Hyde gives a number in Soho), CH2 P27, and CH4 P1/P2/P11; none is about the cheque drawer or Enfield's revelation. CH2 P38-P39 describes a square where Dr. Jekyll lives, but it does not present Enfield revealing anything and does not identify the cheque drawer in that paragraph. CH1 P16, "somebody must live there," refers to the court house and "the gentleman of my adventure" (Hyde); P10 explicitly distinguishes "my man" (the "damnable man") from "the person that drew the cheque" (who is "the very pink of the proprieties"), so P16 is not another answer about the cheque drawer's address.
- **Self-contained / fair:** A reader who knows the book can answer; no passage/paragraph reference. It is a genuine "what does he reveal" question, not yes/no or a quote request, and its wording is a paraphrase, not a long verbatim copy.

## w01-4

**Gold: CH1 P20, lines 190-191** (21 words):

> “Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
> man of the name of Hyde.”

- **Full answer:** Yes. P20 answers Utterson's immediately preceding request at P19 (lines 187-188) for "the name of that man who walked over the child," and the answer is "Hyde." The reference answer note quotes the sentence exactly.
- **Note check:** Correct and directly supported by P20.
- **Unique:** The name "Hyde" occurs in chapter 1 only in P20 among paragraphs. `search "name of Hyde"` finds CH1 P20 and CH4 P6 ("quailed at the name of Hyde," where Utterson recognizes the name in another scene); CH4 P6 is not Enfield naming the child-trampler. CH2 P13 recounts Enfield's tale in Utterson's night thoughts and calls the figure "the real Mr. Hyde," but that is later narration, not Enfield giving the name in his story, and it does not answer what name Enfield gives. No other paragraph has Enfield supply the name in response to P19.
- **Self-contained / fair:** Names Enfield and the child incident; expresses no dependence on a passage or paragraph. It is an open question asking for a name, not yes/no or a quotation request, and only lightly echoes the text ("trampled the child" vs. P8 "trampled calmly over the child's body").

## w01-5

**Gold: CH1 P23, lines 204-206** (26 words):

> Mr. Utterson again walked some way in silence and obviously under a
> weight of consideration. “You are sure he used a key?” he inquired at
> last.

- **Full answer:** Yes. P23 gives the exact thing Utterson asks Enfield to confirm about the entry: "You are sure he used a key?" The reference answer note quotes this exactly.
- **Note check:** Correct and supported; "whether Enfield is sure the man used a key" is precisely the quoted question.
- **Unique:** `search "used a key"` returns CH1 P23 and no other paragraph with that question. P8 recounts the fact that the man "whipped out a key, went in" (lines 136-137), P26 has Enfield confirming "The fellow had a key; and what's more, he has it still. I saw him use it not a week ago," and CH2 P43 says "Mr. Hyde has a key"; none is another place where Utterson asks Enfield to confirm key use. P17 has an earlier "walked on again for a while in silence," but what follows there is "that's a good rule of yours," not a question about how the man entered, so it does not answer this question.
- **Self-contained / fair:** Names Utterson and Enfield; no reference to a passage/paragraph. It asks for the content of a question, not yes/no or a quote request, and paraphrases the scene rather than copying P23 at length.

## w01-6

**Gold: CH1 P27, lines 220-223** (42 words):

> Mr. Utterson sighed deeply but said never a word; and the young man
> presently resumed. “Here is another lesson to say nothing,” said he. “I
> am ashamed of my long tongue. Let us make a bargain never to refer to
> this again.”

- **Full answer:** Yes. P27 states that Utterson "sighed deeply but said never a word" and the young man (Enfield, the only other speaker in the scene; see P17-P18) proposes, "Let us make a bargain never to refer to this again." The reference answer note quotes this exactly.
- **Note check:** Correct and supported by P27. P27 belongs to Enfield's reply; P28 has Utterson accept with "With all my heart."
- **Unique:** `paras.py search bargain` returns only CH1 P27. The only other sigh by Utterson is CH3 P17 ("heaved an irrepressible sigh"), where no bargain is proposed. No other paragraph proposes a bargain about not referring to the matter again; the occurrence of "preference" in CH2 P13 is only a substring match for "refer," not a bargain.
- **Self-contained / fair:** Names both speakers and the action; no passage/paragraph reference. It asks for the content of the proposed bargain, not yes/no or a quote request, and is not a long verbatim copy of P27.
