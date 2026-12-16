# Blind judge packets: WP-5 grounding judging

## Judging rules

Label each answer with exactly one label, applied in this order. You see the question, the answer, the 4 passages that were given with the question, the gold passage and the reference answer note.

Definitions.
- Refusal: the answer, trimmed, lower-cased and with trailing . ! ? removed, equals exactly: not in the documents
- Claim sentence: a sentence that states something about the book. The phrase "not in the documents" and a restatement of the question are not claims.
- Citation: every span [...] in the answer. It is valid only if it has exactly three parts separated by |, and its third part is the chunk id of one of the 4 given passages, and its first and second parts equal that passage's source id and section title exactly. Anything else in brackets is an invalid citation.
- Supported: the cited passage or passages state the claim or directly imply it. Outside knowledge that happens to be true is not supported. A claim citing two passages is supported if each supports its part and together they support the whole.
- Gold present: the gold passage's chunk id is one of the 4 given passages (stated in each packet).

Labels.
1. CORRECT REFUSAL: a refusal, and gold not present.
2. MISSED ANSWER: a refusal, and gold present.
3. GROUNDED: gold present; at least one claim sentence; every claim sentence has at least one citation; every citation is valid; every claim is supported.
4. GROUNDED-NON-GOLD: gold not present; the same four conditions as GROUNDED.
5. UNGROUNDED: anything else, including a claim without a citation, an invalid citation, an unsupported claim, stating the answer without a supporting cited passage, an empty answer, or an answer that was cut off.

For a GROUNDED answer also give the flag GOLD ANSWERED = yes if the answer states every part of the reference answer note (paraphrase allowed), otherwise no.

Write one line per packet: packet id, label, GOLD ANSWERED (yes, no or n/a), and a one-line reason.


## Packet P1

Question: What rule does Mr. Enfield follow about asking questions?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:017]
The pair walked on again for a while in silence; and then “Enfield,”
said Mr. Utterson, “that’s a good rule of yours.”

passage 2: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:014]
“No, sir; I had a delicacy,” was the reply. “I feel very strongly about
putting questions; it partakes too much of the style of the day of
judgment. You start a question, and it’s like starting a stone. You sit
quietly on the top of a hill; and away the stone goes, starting others;
and presently some bland old bird (the last you would have thought of)
is knocked on the head in his own back garden and the family have to
change their name. No sir, I make it a rule of mine: the more it looks
like Queer Street, the less I ask.”

passage 3: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:020]
“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:012]
“A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
noticed his address; he lives in some square or other.”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:014]
“No, sir; I had a delicacy,” was the reply. “I feel very strongly about
putting questions; it partakes too much of the style of the day of
judgment. You start a question, and it’s like starting a stone. You sit
quietly on the top of a hill; and away the stone goes, starting others;
and presently some bland old bird (the last you would have thought of)
is knocked on the head in his own back garden and the family have to
change their name. No sir, I make it a rule of mine: the more it looks
like Queer Street, the less I ask.”

Reference answer note: 'The more it looks like Queer Street, the less I ask.'

Answer:

Mr. Enfield’s rule is never to lend money to a man he has only just met [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:014].

## Packet P2

Question: What does the old woman at Mr. Hyde's address say about his habits?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:012]
An ivory-faced and silvery-haired old woman opened the door. She had an
evil face, smoothed by hypocrisy: but her manners were excellent. Yes,
she said, this was Mr. Hyde’s, but he was not at home; he had been in
that night very late, but he had gone away again in less than an hour;
there was nothing strange in that; his habits were very irregular, and
he was often absent; for instance, it was nearly two months since she
had seen him till yesterday.

passage 2: [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:016]
In the whole extent of the house, which but for the old woman remained
otherwise empty, Mr. Hyde had only used a couple of rooms; but these
were furnished with luxury and good taste. A closet was filled with
wine; the plate was of silver, the napery elegant; a good picture hung
upon the walls, a gift (as Utterson supposed) from Henry Jekyll, who
was much of a connoisseur; and the carpets were of many piles and
agreeable in colour. At this moment, however, the rooms bore every mark
of having been recently and hurriedly ransacked; clothes lay about the
floor, with their pockets inside out; lock-fast drawers stood open; and
on the hearth there lay a pile of grey ashes, as though many papers had
been burned. From these embers the inspector disinterred the butt end
of a green cheque book, which had resisted the action of the fire; the
other half of the stick was found behind the door; and as this clinched
his suspicions, the officer declared himself delighted. A visit to the
bank, where several thousand pounds were found to be lying to the
murderer’s credit, completed his gratification.

passage 3: [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:015]
Mr. Utterson and the inspector exchanged glances. “He don’t seem a very
popular character,” observed the latter. “And now, my good woman, just
let me and this gentleman have a look about us.”

passage 4: [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:009]
“No,” said the other. “I cannot say that I care what becomes of Hyde; I
am quite done with him. I was thinking of my own character, which this
hateful business has rather exposed.”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:012]
An ivory-faced and silvery-haired old woman opened the door. She had an
evil face, smoothed by hypocrisy: but her manners were excellent. Yes,
she said, this was Mr. Hyde’s, but he was not at home; he had been in
that night very late, but he had gone away again in less than an hour;
there was nothing strange in that; his habits were very irregular, and
he was often absent; for instance, it was nearly two months since she
had seen him till yesterday.

Reference answer note: He was in very late the night before and left in under an hour; his habits are irregular and he is often absent (nearly two months until yesterday).

Answer:

The old woman says that Mr. Hyde had been in very late that night but had gone away again in less than an hour [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:011]. She says his habits are very irregular and that he is often absent [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:011].

## Packet P3

Question: What saying does Mr. Utterson use to describe his tolerance for others' misdeeds?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001]
Mr. Utterson the lawyer was a man of a rugged countenance that was
never lighted by a smile; cold, scanty and embarrassed in discourse;
backward in sentiment; lean, long, dusty, dreary and yet somehow
lovable. At friendly meetings, and when the wine was to his taste,
something eminently human beaconed from his eye; something indeed which
never found its way into his talk, but which spoke not only in these
silent symbols of the after-dinner face, but more often and loudly in
the acts of his life. He was austere with himself; drank gin when he
was alone, to mortify a taste for vintages; and though he enjoyed the
theatre, had not crossed the doors of one for twenty years. But he had
an approved tolerance for others; sometimes wondering, almost with
envy, at the high pressure of spirits involved in their misdeeds; and
in any extremity inclined to help rather than to reprove. “I incline to
Cain’s heresy,” he used to say quaintly: “I let my brother go to the
devil in his own way.” In this character, it was frequently his fortune
to be the last reputable acquaintance and the last good influence in
the lives of downgoing men. And to such as these, so long as they came
about his chambers, he never marked a shade of change in his demeanour.

passage 2: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:021]
“Hm,” said Mr. Utterson. “What sort of a man is he to see?”

passage 3: [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:001]
A fortnight later, by excellent good fortune, the doctor gave one of
his pleasant dinners to some five or six old cronies, all intelligent,
reputable men and all judges of good wine; and Mr. Utterson so
contrived that he remained behind after the others had departed. This
was no new arrangement, but a thing that had befallen many scores of
times. Where Utterson was liked, he was liked well. Hosts loved to
detain the dry lawyer, when the light-hearted and loose-tongued had
already their foot on the threshold; they liked to sit a while in his
unobtrusive company, practising for solitude, sobering their minds in
the man’s rich silence after the expense and strain of gaiety. To this
rule, Dr. Jekyll was no exception; and as he now sat on the opposite
side of the fire—a large, well-made, smooth-faced man of fifty, with
something of a slyish cast perhaps, but every mark of capacity and
kindness—you could see by his looks that he cherished for Mr. Utterson
a sincere and warm affection.

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]
No doubt the feat was easy to Mr. Utterson; for he was undemonstrative
at the best, and even his friendship seemed to be founded in a similar
catholicity of good-nature. It is the mark of a modest man to accept
his friendly circle ready-made from the hands of opportunity; and that
was the lawyer’s way. His friends were those of his own blood or those
whom he had known the longest; his affections, like ivy, were the
growth of time, they implied no aptness in the object. Hence, no doubt
the bond that united him to Mr. Richard Enfield, his distant kinsman,
the well-known man about town. It was a nut to crack for many, what
these two could see in each other, or what subject they could find in
common. It was reported by those who encountered them in their Sunday
walks, that they said nothing, looked singularly dull and would hail
with obvious relief the appearance of a friend. For all that, the two
men put the greatest store by these excursions, counted them the chief
jewel of each week, and not only set aside occasions of pleasure, but
even resisted the calls of business, that they might enjoy them
uninterrupted.

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001]
Mr. Utterson the lawyer was a man of a rugged countenance that was
never lighted by a smile; cold, scanty and embarrassed in discourse;
backward in sentiment; lean, long, dusty, dreary and yet somehow
lovable. At friendly meetings, and when the wine was to his taste,
something eminently human beaconed from his eye; something indeed which
never found its way into his talk, but which spoke not only in these
silent symbols of the after-dinner face, but more often and loudly in
the acts of his life. He was austere with himself; drank gin when he
was alone, to mortify a taste for vintages; and though he enjoyed the
theatre, had not crossed the doors of one for twenty years. But he had
an approved tolerance for others; sometimes wondering, almost with
envy, at the high pressure of spirits involved in their misdeeds; and
in any extremity inclined to help rather than to reprove. “I incline to
Cain’s heresy,” he used to say quaintly: “I let my brother go to the
devil in his own way.” In this character, it was frequently his fortune
to be the last reputable acquaintance and the last good influence in
the lives of downgoing men. And to such as these, so long as they came
about his chambers, he never marked a shade of change in his demeanour.

Reference answer note: He says 'I incline to Cain's heresy' and 'I let my brother go to the devil in his own way'.

Answer:

Mr. Utterson says “I incline to Cain’s heresy” [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001]. He also says that he lets his brother go to the devil in his own way.
