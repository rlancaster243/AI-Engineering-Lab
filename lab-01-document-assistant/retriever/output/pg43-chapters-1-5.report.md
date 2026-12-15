# WP-4 retrieval report: lab01-ts-2

## Tally

- k (measured): 4
- display k: 20
- window: 1
- similarity: cosine
- tie break: id ascending
- query prefix: none
- method: gold chunk matched by text sha256; HIT = gold chunk in top-k; MRR@k as defined in wp4-measurement-protocol.md
- hits: 9/None
- hit_rate@4: 0.5625
- MRR@4: 0.34375
- MRR within display k (INFORMATIONAL, not the reported MRR): 0.378463085
- bar: at least 12 of 16
- VERDICT: FAIL

## Q01

Question: What saying does Mr. Utterson use to describe his tolerance for others' misdeeds?

Answerable: yes
Gold lines: 3-20
Result: HIT (gold rank 1; within display 1)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.857079 | pg43-chapters-1-5:01:001 | 3-20 |
| 2 | 0.849260 | pg43-chapters-1-5:03:008 | 572-572 |
| 3 | 0.842596 | pg43-chapters-1-5:05:018 | 864-865 |
| 4 | 0.841674 | pg43-chapters-1-5:01:009 | 141-141 |

### Rank 1: pg43-chapters-1-5:01:001

Text: Mr. Utterson the lawyer was a man of a rugged countenance that was
never lighted by a smile; cold, scanty and embarrassed in discourse;
backward in sentiment; lean, long, dusty, dreary and yet somehow
lovable. At friendly meetings, and when the wine was to his taste,
something eminently human beaconed from his eye; something indeed which
never found its way into his talk, but which spoke not only ...

Previous paragraph (context, not scored):
- (none)

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:002 (lines 22-38): No doubt the feat was easy to Mr. Utterson; for he was undemonstrative
at the best, and even his friendship seemed to be founded in a similar
catholicity of good-nature. It is the mark of a modest man...

### Rank 2: pg43-chapters-1-5:03:008

Text: “What I heard was abominable,” said Utterson.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:007 (lines 568-570): The large handsome face of Dr. Jekyll grew pale to the very lips, and
there came a blackness about his eyes. “I do not care to hear more,”
said he. “This is a matter I thought we had agreed to drop.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:009 (lines 574-577): “It can make no change. You do not understand my position,” returned
the doctor, with a certain incoherency of manner. “I am painfully
situated, Utterson; my position is a very strange—a very strange ...

### Rank 3: pg43-chapters-1-5:05:018

Text: “I knew it,” said Utterson. “He meant to murder you. You had a fine
escape.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:017 (lines 861-862): The doctor seemed seized with a qualm of faintness; he shut his mouth
tight and nodded.

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:019 (lines 867-869): “I have had what is far more to the purpose,” returned the doctor
solemnly: “I have had a lesson—O God, Utterson, what a lesson I have
had!” And he covered his face for a moment with his hands.

### Rank 4: pg43-chapters-1-5:01:009

Text: “Tut-tut!” said Mr. Utterson.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:008 (lines 77-139): “Well, it was this way,” returned Mr. Enfield: “I was coming home from
some place at the end of the world, about three o’clock of a black
winter morning, and my way lay through a part of town where th...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:010 (lines 143-151): “I see you feel as I do,” said Mr. Enfield. “Yes, it’s a bad story. For
my man was a fellow that nobody could have to do with, a really
damnable man; and the person that drew the cheque is the very pi...

## Q02

Question: Who is Mr. Utterson's distant kinsman and companion on his Sunday walks?

Answerable: yes
Gold lines: 22-38
Result: HIT (gold rank 3; within display 3)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.831458 | pg43-chapters-1-5:01:021 | 193-193 |
| 2 | 0.828185 | pg43-chapters-1-5:02:031 | 419-419 |
| 3 | 0.828107 | pg43-chapters-1-5:01:002 | 22-38 |
| 4 | 0.826500 | pg43-chapters-1-5:01:001 | 3-20 |

### Rank 1: pg43-chapters-1-5:01:021

Text: “Hm,” said Mr. Utterson. “What sort of a man is he to see?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:020 (lines 190-191): “Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:022 (lines 195-202): “He is not easy to describe. There is something wrong with his
appearance; something displeasing, something down-right detestable. I
never saw a man I so disliked, and yet I scarce know why. He must b...

### Rank 2: pg43-chapters-1-5:02:031

Text: “We have common friends,” said Mr. Utterson.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:030 (lines 417-417): “Whose description?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:032 (lines 421-421): “Common friends,” echoed Mr. Hyde, a little hoarsely. “Who are they?”

### Rank 3: pg43-chapters-1-5:01:002

Text: No doubt the feat was easy to Mr. Utterson; for he was undemonstrative
at the best, and even his friendship seemed to be founded in a similar
catholicity of good-nature. It is the mark of a modest man to accept
his friendly circle ready-made from the hands of opportunity; and that
was the lawyer’s way. His friends were those of his own blood or those
whom he had known the longest; his affections, ...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:001 (lines 3-20): Mr. Utterson the lawyer was a man of a rugged countenance that was
never lighted by a smile; cold, scanty and embarrassed in discourse;
backward in sentiment; lean, long, dusty, dreary and yet somehow...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:003 (lines 40-51): It chanced on one of these rambles that their way led them down a
by-street in a busy quarter of London. The street was small and what is
called quiet, but it drove a thriving trade on the weekdays. T...

### Rank 4: pg43-chapters-1-5:01:001

Text: Mr. Utterson the lawyer was a man of a rugged countenance that was
never lighted by a smile; cold, scanty and embarrassed in discourse;
backward in sentiment; lean, long, dusty, dreary and yet somehow
lovable. At friendly meetings, and when the wine was to his taste,
something eminently human beaconed from his eye; something indeed which
never found its way into his talk, but which spoke not only ...

Previous paragraph (context, not scored):
- (none)

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:002 (lines 22-38): No doubt the feat was easy to Mr. Utterson; for he was undemonstrative
at the best, and even his friendship seemed to be founded in a similar
catholicity of good-nature. It is the mark of a modest man...

## Q03

Question: What does the door of the sinister building in the by-street lack, and what condition is it in?

Answerable: yes
Gold lines: 53-64
Result: HIT (gold rank 1; within display 1)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.859643 | pg43-chapters-1-5:01:004 | 53-64 |
| 2 | 0.814549 | pg43-chapters-1-5:02:038 | 453-461 |
| 3 | 0.803502 | pg43-chapters-1-5:02:014 | 347-351 |
| 4 | 0.797077 | pg43-chapters-1-5:04:012 | 723-729 |

### Rank 1: pg43-chapters-1-5:01:004

Text: Two doors from one corner, on the left hand going east the line was
broken by the entry of a court; and just at that point a certain
sinister block of building thrust forward its gable on the street. It
was two storeys high; showed no window, nothing but a door on the lower
storey and a blind forehead of discoloured wall on the upper; and bore
in every feature, the marks of prolonged and sordid ne...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:003 (lines 40-51): It chanced on one of these rambles that their way led them down a
by-street in a busy quarter of London. The street was small and what is
called quiet, but it drove a thriving trade on the weekdays. T...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:005 (lines 66-68): Mr. Enfield and the lawyer were on the other side of the by-street; but
when they came abreast of the entry, the former lifted up his cane and
pointed.

### Rank 2: pg43-chapters-1-5:02:038

Text: Round the corner from the by-street, there was a square of ancient,
handsome houses, now for the most part decayed from their high estate
and let in flats and chambers to all sorts and conditions of men;
map-engravers, architects, shady lawyers and the agents of obscure
enterprises. One house, however, second from the corner, was still
occupied entire; and at the door of this, which wore a great a...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:037 (lines 434-451): The lawyer stood awhile when Mr. Hyde had left him, the picture of
disquietude. Then he began slowly to mount the street, pausing every
step or two and putting his hand to his brow like a man in menta...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:039 (lines 463-463): “Is Dr. Jekyll at home, Poole?” asked the lawyer.

### Rank 3: pg43-chapters-1-5:02:014

Text: From that time forward, Mr. Utterson began to haunt the door in the
by-street of shops. In the morning before office hours, at noon when
business was plenty and time scarce, at night under the face of the
fogged city moon, by all lights and at all hours of solitude or
concourse, the lawyer was to be found on his chosen post.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:013 (lines 313-345): Six o’clock struck on the bells of the church that was so conveniently
near to Mr. Utterson’s dwelling, and still he was digging at the
problem. Hitherto it had touched him on the intellectual side al...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:015 (lines 353-353): “If he be Mr. Hyde,” he had thought, “I shall be Mr. Seek.”

### Rank 4: pg43-chapters-1-5:04:012

Text: An ivory-faced and silvery-haired old woman opened the door. She had an
evil face, smoothed by hypocrisy: but her manners were excellent. Yes,
she said, this was Mr. Hyde’s, but he was not at home; he had been in
that night very late, but he had gone away again in less than an hour;
there was nothing strange in that; his habits were very irregular, and
he was often absent; for instance, it was nea...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:011 (lines 713-721): As the cab drew up before the address indicated, the fog lifted a
little and showed him a dingy street, a gin palace, a low French eating
house, a shop for the retail of penny numbers and twopenny sal...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:013 (lines 731-734): “Very well, then, we wish to see his rooms,” said the lawyer; and when
the woman began to declare it was impossible, “I had better tell you
who this person is,” he added. “This is Inspector Newcomen o...

## Q04

Question: In Mr. Enfield's story, how much was the man made to pay for trampling the child, and how did he pay it?

Answerable: yes
Gold lines: 77-139
Result: HIT (gold rank 4; within display 4)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.810853 | pg43-chapters-1-5:01:005 | 66-68 |
| 2 | 0.807043 | pg43-chapters-1-5:01:024 | 208-208 |
| 3 | 0.793349 | pg43-chapters-1-5:01:020 | 190-191 |
| 4 | 0.787231 | pg43-chapters-1-5:01:008 | 77-139 |

### Rank 1: pg43-chapters-1-5:01:005

Text: Mr. Enfield and the lawyer were on the other side of the by-street; but
when they came abreast of the entry, the former lifted up his cane and
pointed.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:004 (lines 53-64): Two doors from one corner, on the left hand going east the line was
broken by the entry of a court; and just at that point a certain
sinister block of building thrust forward its gable on the street. ...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:006 (lines 70-72): “Did you ever remark that door?” he asked; and when his companion had
replied in the affirmative, “It is connected in my mind,” added he,
“with a very odd story.”

### Rank 2: pg43-chapters-1-5:01:024

Text: “My dear sir...” began Enfield, surprised out of himself.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:023 (lines 204-206): Mr. Utterson again walked some way in silence and obviously under a
weight of consideration. “You are sure he used a key?” he inquired at
last.

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:025 (lines 210-213): “Yes, I know,” said Utterson; “I know it must seem strange. The fact
is, if I do not ask you the name of the other party, it is because I
know it already. You see, Richard, your tale has gone home. If...

### Rank 3: pg43-chapters-1-5:01:020

Text: “Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:019 (lines 187-188): “But for all that,” continued the lawyer, “there’s one point I want to
ask. I want to ask the name of that man who walked over the child.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:021 (lines 193-193): “Hm,” said Mr. Utterson. “What sort of a man is he to see?”

### Rank 4: pg43-chapters-1-5:01:008

Text: “Well, it was this way,” returned Mr. Enfield: “I was coming home from
some place at the end of the world, about three o’clock of a black
winter morning, and my way lay through a part of town where there was
literally nothing to be seen but lamps. Street after street and all the
folks asleep—street after street, all lighted up as if for a procession
and all as empty as a church—till at last I got ...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:007 (lines 74-75): “Indeed?” said Mr. Utterson, with a slight change of voice, “and what
was that?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:009 (lines 141-141): “Tut-tut!” said Mr. Utterson.

## Q05

Question: What does Mr. Enfield call the place with the door, and why?

Answerable: yes
Gold lines: 143-151
Result: MISS (gold rank -; within display 6)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.854864 | pg43-chapters-1-5:01:016 | 172-180 |
| 2 | 0.854583 | pg43-chapters-1-5:01:012 | 156-157 |
| 3 | 0.843165 | pg43-chapters-1-5:01:005 | 66-68 |
| 4 | 0.833591 | pg43-chapters-1-5:01:018 | 185-185 |

### Rank 1: pg43-chapters-1-5:01:016

Text: “But I have studied the place for myself,” continued Mr. Enfield. “It
seems scarcely a house. There is no other door, and nobody goes in or
out of that one but, once in a great while, the gentleman of my
adventure. There are three windows looking on the court on the first
floor; none below; the windows are always shut but they’re clean. And
then there is a chimney which is generally smoking; so so...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:015 (lines 170-170): “A very good rule, too,” said the lawyer.

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:017 (lines 182-183): The pair walked on again for a while in silence; and then “Enfield,”
said Mr. Utterson, “that’s a good rule of yours.”

### Rank 2: pg43-chapters-1-5:01:012

Text: “A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
noticed his address; he lives in some square or other.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:011 (lines 153-154): From this he was recalled by Mr. Utterson asking rather suddenly: “And
you don’t know if the drawer of the cheque lives there?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:013 (lines 159-159): “And you never asked about the—place with the door?” said Mr. Utterson.

### Rank 3: pg43-chapters-1-5:01:005

Text: Mr. Enfield and the lawyer were on the other side of the by-street; but
when they came abreast of the entry, the former lifted up his cane and
pointed.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:004 (lines 53-64): Two doors from one corner, on the left hand going east the line was
broken by the entry of a court; and just at that point a certain
sinister block of building thrust forward its gable on the street. ...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:006 (lines 70-72): “Did you ever remark that door?” he asked; and when his companion had
replied in the affirmative, “It is connected in my mind,” added he,
“with a very odd story.”

### Rank 4: pg43-chapters-1-5:01:018

Text: “Yes, I think it is,” returned Enfield.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:017 (lines 182-183): The pair walked on again for a while in silence; and then “Enfield,”
said Mr. Utterson, “that’s a good rule of yours.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:019 (lines 187-188): “But for all that,” continued the lawyer, “there’s one point I want to
ask. I want to ask the name of that man who walked over the child.”

## Q06

Question: What rule does Mr. Enfield follow about asking questions?

Answerable: yes
Gold lines: 161-168
Result: MISS (gold rank -; within display 9)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.826535 | pg43-chapters-1-5:01:017 | 182-183 |
| 2 | 0.822055 | pg43-chapters-1-5:01:024 | 208-208 |
| 3 | 0.818985 | pg43-chapters-1-5:01:012 | 156-157 |
| 4 | 0.809865 | pg43-chapters-1-5:01:005 | 66-68 |

### Rank 1: pg43-chapters-1-5:01:017

Text: The pair walked on again for a while in silence; and then “Enfield,”
said Mr. Utterson, “that’s a good rule of yours.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:016 (lines 172-180): “But I have studied the place for myself,” continued Mr. Enfield. “It
seems scarcely a house. There is no other door, and nobody goes in or
out of that one but, once in a great while, the gentleman of...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:018 (lines 185-185): “Yes, I think it is,” returned Enfield.

### Rank 2: pg43-chapters-1-5:01:024

Text: “My dear sir...” began Enfield, surprised out of himself.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:023 (lines 204-206): Mr. Utterson again walked some way in silence and obviously under a
weight of consideration. “You are sure he used a key?” he inquired at
last.

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:025 (lines 210-213): “Yes, I know,” said Utterson; “I know it must seem strange. The fact
is, if I do not ask you the name of the other party, it is because I
know it already. You see, Richard, your tale has gone home. If...

### Rank 3: pg43-chapters-1-5:01:012

Text: “A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
noticed his address; he lives in some square or other.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:011 (lines 153-154): From this he was recalled by Mr. Utterson asking rather suddenly: “And
you don’t know if the drawer of the cheque lives there?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:013 (lines 159-159): “And you never asked about the—place with the door?” said Mr. Utterson.

### Rank 4: pg43-chapters-1-5:01:005

Text: Mr. Enfield and the lawyer were on the other side of the by-street; but
when they came abreast of the entry, the former lifted up his cane and
pointed.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:004 (lines 53-64): Two doors from one corner, on the left hand going east the line was
broken by the entry of a court; and just at that point a certain
sinister block of building thrust forward its gable on the street. ...

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:006 (lines 70-72): “Did you ever remark that door?” he asked; and when his companion had
replied in the affirmative, “It is connected in my mind,” added he,
“with a very odd story.”

## Q07

Question: How does Mr. Enfield describe Mr. Hyde's appearance?

Answerable: yes
Gold lines: 195-202
Result: MISS (gold rank -; within display -)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.890591 | pg43-chapters-1-5:01:020 | 190-191 |
| 2 | 0.836272 | pg43-chapters-1-5:01:024 | 208-208 |
| 3 | 0.827305 | pg43-chapters-1-5:01:012 | 156-157 |
| 4 | 0.815096 | pg43-chapters-1-5:04:007 | 687-687 |

### Rank 1: pg43-chapters-1-5:01:020

Text: “Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:019 (lines 187-188): “But for all that,” continued the lawyer, “there’s one point I want to
ask. I want to ask the name of that man who walked over the child.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:021 (lines 193-193): “Hm,” said Mr. Utterson. “What sort of a man is he to see?”

### Rank 2: pg43-chapters-1-5:01:024

Text: “My dear sir...” began Enfield, surprised out of himself.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:023 (lines 204-206): Mr. Utterson again walked some way in silence and obviously under a
weight of consideration. “You are sure he used a key?” he inquired at
last.

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:025 (lines 210-213): “Yes, I know,” said Utterson; “I know it must seem strange. The fact
is, if I do not ask you the name of the other party, it is because I
know it already. You see, Richard, your tale has gone home. If...

### Rank 3: pg43-chapters-1-5:01:012

Text: “A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
noticed his address; he lives in some square or other.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:011 (lines 153-154): From this he was recalled by Mr. Utterson asking rather suddenly: “And
you don’t know if the drawer of the cheque lives there?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:013 (lines 159-159): “And you never asked about the—place with the door?” said Mr. Utterson.

### Rank 4: pg43-chapters-1-5:04:007

Text: “Is this Mr. Hyde a person of small stature?” he inquired.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:006 (lines 682-685): Mr. Utterson had already quailed at the name of Hyde; but when the
stick was laid before him, he could doubt no longer; broken and
battered as it was, he recognised it for one that he had himself
pres...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:008 (lines 689-690): “Particularly small and particularly wicked-looking, is what the maid
calls him,” said the officer.

## Q08

Question: What does Dr. Jekyll's will provide about Edward Hyde?

Answerable: yes
Gold lines: 229-257
Result: MISS (gold rank -; within display 10)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.867458 | pg43-chapters-1-5:03:014 | 598-605 |
| 2 | 0.834498 | pg43-chapters-1-5:02:021 | 391-393 |
| 3 | 0.834485 | pg43-chapters-1-5:05:011 | 839-845 |
| 4 | 0.831365 | pg43-chapters-1-5:02:015 | 353-353 |

### Rank 1: pg43-chapters-1-5:03:014

Text: “Well, but since we have touched upon this business, and for the last
time I hope,” continued the doctor, “there is one point I should like
you to understand. I have really a very great interest in poor Hyde. I
know you have seen him; he told me so; and I fear he was rude. But I do
sincerely take a great, a very great interest in that young man; and if
I am taken away, Utterson, I wish you to prom...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:013 (lines 595-596): “I have no doubt you are perfectly right,” he said at last, getting to
his feet.

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:015 (lines 607-607): “I can’t pretend that I shall ever like him,” said the lawyer.

### Rank 2: pg43-chapters-1-5:02:021

Text: “You will not find Dr. Jekyll; he is from home,” replied Mr. Hyde,
blowing in the key. And then suddenly, but still without looking up,
“How did you know me?” he asked.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:020 (lines 387-389): “I see you are going in,” returned the lawyer. “I am an old friend of
Dr. Jekyll’s—Mr. Utterson of Gaunt Street—you must have heard of my
name; and meeting you so conveniently, I thought you might adm...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:022 (lines 395-395): “On your side,” said Mr. Utterson “will you do me a favour?”

### Rank 3: pg43-chapters-1-5:05:011

Text: The letter was written in an odd, upright hand and signed “Edward
Hyde”: and it signified, briefly enough, that the writer’s benefactor,
Dr. Jekyll, whom he had long so unworthily repaid for a thousand
generosities, need labour under no alarm for his safety, as he had
means of escape on which he placed a sure dependence. The lawyer liked
this letter well enough; it put a better colour on the intim...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:010 (lines 835-837): Utterson ruminated awhile; he was surprised at his friend’s
selfishness, and yet relieved by it. “Well,” said he, at last, “let me
see the letter.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:012 (lines 847-847): “Have you the envelope?” he asked.

### Rank 4: pg43-chapters-1-5:02:015

Text: “If he be Mr. Hyde,” he had thought, “I shall be Mr. Seek.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:014 (lines 347-351): From that time forward, Mr. Utterson began to haunt the door in the
by-street of shops. In the morning before office hours, at noon when
business was plenty and time scarce, at night under the face of...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:016 (lines 355-370): And at last his patience was rewarded. It was a fine dry night; frost
in the air; the streets as clean as a ballroom floor; the lamps,
unshaken by any wind, drawing a regular pattern of light and shad...

## Q09

Question: Why does Dr. Lanyon say he has seen so little of Henry Jekyll?

Answerable: yes
Gold lines: 290-295
Result: HIT (gold rank 3; within display 3)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.855385 | pg43-chapters-1-5:02:006 | 282-283 |
| 2 | 0.848512 | pg43-chapters-1-5:02:007 | 285-286 |
| 3 | 0.842480 | pg43-chapters-1-5:02:009 | 290-295 |
| 4 | 0.834601 | pg43-chapters-1-5:03:003 | 550-557 |

### Rank 1: pg43-chapters-1-5:02:006

Text: “I suppose, Lanyon,” said he, “you and I must be the two oldest friends
that Henry Jekyll has?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:005 (lines 279-280): After a little rambling talk, the lawyer led up to the subject which so
disagreeably preoccupied his mind.

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:007 (lines 285-286): “I wish the friends were younger,” chuckled Dr. Lanyon. “But I suppose
we are. And what of that? I see little of him now.”

### Rank 2: pg43-chapters-1-5:02:007

Text: “I wish the friends were younger,” chuckled Dr. Lanyon. “But I suppose
we are. And what of that? I see little of him now.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:006 (lines 282-283): “I suppose, Lanyon,” said he, “you and I must be the two oldest friends
that Henry Jekyll has?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:008 (lines 288-288): “Indeed?” said Utterson. “I thought you had a bond of common interest.”

### Rank 3: pg43-chapters-1-5:02:009

Text: “We had,” was the reply. “But it is more than ten years since Henry
Jekyll became too fanciful for me. He began to go wrong, wrong in mind;
and though of course I continue to take an interest in him for old
sake’s sake, as they say, I see and I have seen devilish little of the
man. Such unscientific balderdash,” added the doctor, flushing suddenly
purple, “would have estranged Damon and Pythias.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:008 (lines 288-288): “Indeed?” said Utterson. “I thought you had a bond of common interest.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:010 (lines 297-303): This little spirit of temper was somewhat of a relief to Mr. Utterson.
“They have only differed on some point of science,” he thought; and
being a man of no scientific passions (except in the matter o...

### Rank 4: pg43-chapters-1-5:03:003

Text: A close observer might have gathered that the topic was distasteful;
but the doctor carried it off gaily. “My poor Utterson,” said he, “you
are unfortunate in such a client. I never saw a man so distressed as
you were by my will; unless it were that hide-bound pedant, Lanyon, at
what he called my scientific heresies. O, I know he’s a good fellow—you
needn’t frown—an excellent fellow, and I always ...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:002 (lines 547-548): “I have been wanting to speak to you, Jekyll,” began the latter. “You
know that will of yours?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:004 (lines 559-560): “You know I never approved of it,” pursued Utterson, ruthlessly
disregarding the fresh topic.

## Q10

Question: After resolving to see Mr. Hyde's face, what does Mr. Utterson begin to do, and where?

Answerable: yes
Gold lines: 347-351
Result: MISS (gold rank -; within display 8)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.860473 | pg43-chapters-1-5:02:018 | 380-381 |
| 2 | 0.844113 | pg43-chapters-1-5:02:025 | 401-404 |
| 3 | 0.841672 | pg43-chapters-1-5:02:046 | 494-494 |
| 4 | 0.836179 | pg43-chapters-1-5:01:021 | 193-193 |

### Rank 1: pg43-chapters-1-5:02:018

Text: Mr. Utterson stepped out and touched him on the shoulder as he passed.
“Mr. Hyde, I think?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:017 (lines 372-378): The steps drew swiftly nearer, and swelled out suddenly louder as they
turned the end of the street. The lawyer, looking forth from the entry,
could soon see what manner of man he had to deal with. He...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:019 (lines 383-385): Mr. Hyde shrank back with a hissing intake of the breath. But his fear
was only momentary; and though he did not look the lawyer in the face,
he answered coolly enough: “That is my name. What do you w...

### Rank 2: pg43-chapters-1-5:02:025

Text: Mr. Hyde appeared to hesitate, and then, as if upon some sudden
reflection, fronted about with an air of defiance; and the pair stared
at each other pretty fixedly for a few seconds. “Now I shall know you
again,” said Mr. Utterson. “It may be useful.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:024 (lines 399-399): “Will you let me see your face?” asked the lawyer.

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:026 (lines 406-407): “Yes,” returned Mr. Hyde, “it is as well we have met; and _à propos_,
you should have my address.” And he gave a number of a street in Soho.

### Rank 3: pg43-chapters-1-5:02:046

Text: “I do not think I ever met Mr. Hyde?” asked Utterson.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:045 (lines 491-492): “Yes, sir, he does indeed,” said Poole. “We have all orders to obey
him.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:047 (lines 496-498): “O, dear no, sir. He never _dines_ here,” replied the butler. “Indeed
we see very little of him on this side of the house; he mostly comes
and goes by the laboratory.”

### Rank 4: pg43-chapters-1-5:01:021

Text: “Hm,” said Mr. Utterson. “What sort of a man is he to see?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:020 (lines 190-191): “Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:022 (lines 195-202): “He is not easy to describe. There is something wrong with his
appearance; something displeasing, something down-right detestable. I
never saw a man I so disliked, and yet I scarce know why. He must b...

## Q11

Question: How does the narrator describe Mr. Hyde when Utterson first sees him approaching the door?

Answerable: yes
Gold lines: 372-378
Result: MISS (gold rank -; within display -)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.851512 | pg43-chapters-1-5:02:018 | 380-381 |
| 2 | 0.842788 | pg43-chapters-1-5:02:046 | 494-494 |
| 3 | 0.838739 | pg43-chapters-1-5:04:007 | 687-687 |
| 4 | 0.835326 | pg43-chapters-1-5:02:021 | 391-393 |

### Rank 1: pg43-chapters-1-5:02:018

Text: Mr. Utterson stepped out and touched him on the shoulder as he passed.
“Mr. Hyde, I think?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:017 (lines 372-378): The steps drew swiftly nearer, and swelled out suddenly louder as they
turned the end of the street. The lawyer, looking forth from the entry,
could soon see what manner of man he had to deal with. He...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:019 (lines 383-385): Mr. Hyde shrank back with a hissing intake of the breath. But his fear
was only momentary; and though he did not look the lawyer in the face,
he answered coolly enough: “That is my name. What do you w...

### Rank 2: pg43-chapters-1-5:02:046

Text: “I do not think I ever met Mr. Hyde?” asked Utterson.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:045 (lines 491-492): “Yes, sir, he does indeed,” said Poole. “We have all orders to obey
him.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:047 (lines 496-498): “O, dear no, sir. He never _dines_ here,” replied the butler. “Indeed
we see very little of him on this side of the house; he mostly comes
and goes by the laboratory.”

### Rank 3: pg43-chapters-1-5:04:007

Text: “Is this Mr. Hyde a person of small stature?” he inquired.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:006 (lines 682-685): Mr. Utterson had already quailed at the name of Hyde; but when the
stick was laid before him, he could doubt no longer; broken and
battered as it was, he recognised it for one that he had himself
pres...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:008 (lines 689-690): “Particularly small and particularly wicked-looking, is what the maid
calls him,” said the officer.

### Rank 4: pg43-chapters-1-5:02:021

Text: “You will not find Dr. Jekyll; he is from home,” replied Mr. Hyde,
blowing in the key. And then suddenly, but still without looking up,
“How did you know me?” he asked.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:020 (lines 387-389): “I see you are going in,” returned the lawyer. “I am an old friend of
Dr. Jekyll’s—Mr. Utterson of Gaunt Street—you must have heard of my
name; and meeting you so conveniently, I thought you might adm...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:022 (lines 395-395): “On your side,” said Mr. Utterson “will you do me a favour?”

## Q12

Question: What disparaging label does Dr. Jekyll repeatedly apply to Dr. Lanyon in chapter 3?

Answerable: yes
Gold lines: 550-557
Result: HIT (gold rank 3; within display 3)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.822725 | pg43-chapters-1-5:02:009 | 290-295 |
| 2 | 0.821211 | pg43-chapters-1-5:02:011 | 305-305 |
| 3 | 0.817085 | pg43-chapters-1-5:03:003 | 550-557 |
| 4 | 0.810702 | pg43-chapters-1-5:02:033 | 423-423 |

### Rank 1: pg43-chapters-1-5:02:009

Text: “We had,” was the reply. “But it is more than ten years since Henry
Jekyll became too fanciful for me. He began to go wrong, wrong in mind;
and though of course I continue to take an interest in him for old
sake’s sake, as they say, I see and I have seen devilish little of the
man. Such unscientific balderdash,” added the doctor, flushing suddenly
purple, “would have estranged Damon and Pythias.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:008 (lines 288-288): “Indeed?” said Utterson. “I thought you had a bond of common interest.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:010 (lines 297-303): This little spirit of temper was somewhat of a relief to Mr. Utterson.
“They have only differed on some point of science,” he thought; and
being a man of no scientific passions (except in the matter o...

### Rank 2: pg43-chapters-1-5:02:011

Text: “Hyde?” repeated Lanyon. “No. Never heard of him. Since my time.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:010 (lines 297-303): This little spirit of temper was somewhat of a relief to Mr. Utterson.
“They have only differed on some point of science,” he thought; and
being a man of no scientific passions (except in the matter o...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:012 (lines 307-311): That was the amount of information that the lawyer carried back with
him to the great, dark bed on which he tossed to and fro, until the
small hours of the morning began to grow large. It was a night ...

### Rank 3: pg43-chapters-1-5:03:003

Text: A close observer might have gathered that the topic was distasteful;
but the doctor carried it off gaily. “My poor Utterson,” said he, “you
are unfortunate in such a client. I never saw a man so distressed as
you were by my will; unless it were that hide-bound pedant, Lanyon, at
what he called my scientific heresies. O, I know he’s a good fellow—you
needn’t frown—an excellent fellow, and I always ...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:002 (lines 547-548): “I have been wanting to speak to you, Jekyll,” began the latter. “You
know that will of yours?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:004 (lines 559-560): “You know I never approved of it,” pursued Utterson, ruthlessly
disregarding the fresh topic.

### Rank 4: pg43-chapters-1-5:02:033

Text: “Jekyll, for instance,” said the lawyer.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:032 (lines 421-421): “Common friends,” echoed Mr. Hyde, a little hoarsely. “Who are they?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:034 (lines 425-426): “He never told you,” cried Mr. Hyde, with a flush of anger. “I did not
think you would have lied.”

## Q13

Question: What does Dr. Jekyll say he can do about Mr. Hyde the moment he chooses?

Answerable: yes
Gold lines: 583-591
Result: MISS (gold rank -; within display 19)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.867229 | pg43-chapters-1-5:03:014 | 598-605 |
| 2 | 0.846539 | pg43-chapters-1-5:02:015 | 353-353 |
| 3 | 0.844201 | pg43-chapters-1-5:02:021 | 391-393 |
| 4 | 0.836951 | pg43-chapters-1-5:02:042 | 482-483 |

### Rank 1: pg43-chapters-1-5:03:014

Text: “Well, but since we have touched upon this business, and for the last
time I hope,” continued the doctor, “there is one point I should like
you to understand. I have really a very great interest in poor Hyde. I
know you have seen him; he told me so; and I fear he was rude. But I do
sincerely take a great, a very great interest in that young man; and if
I am taken away, Utterson, I wish you to prom...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:013 (lines 595-596): “I have no doubt you are perfectly right,” he said at last, getting to
his feet.

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:015 (lines 607-607): “I can’t pretend that I shall ever like him,” said the lawyer.

### Rank 2: pg43-chapters-1-5:02:015

Text: “If he be Mr. Hyde,” he had thought, “I shall be Mr. Seek.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:014 (lines 347-351): From that time forward, Mr. Utterson began to haunt the door in the
by-street of shops. In the morning before office hours, at noon when
business was plenty and time scarce, at night under the face of...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:016 (lines 355-370): And at last his patience was rewarded. It was a fine dry night; frost
in the air; the streets as clean as a ballroom floor; the lamps,
unshaken by any wind, drawing a regular pattern of light and shad...

### Rank 3: pg43-chapters-1-5:02:021

Text: “You will not find Dr. Jekyll; he is from home,” replied Mr. Hyde,
blowing in the key. And then suddenly, but still without looking up,
“How did you know me?” he asked.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:020 (lines 387-389): “I see you are going in,” returned the lawyer. “I am an old friend of
Dr. Jekyll’s—Mr. Utterson of Gaunt Street—you must have heard of my
name; and meeting you so conveniently, I thought you might adm...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:022 (lines 395-395): “On your side,” said Mr. Utterson “will you do me a favour?”

### Rank 4: pg43-chapters-1-5:02:042

Text: “I saw Mr. Hyde go in by the old dissecting room door, Poole,” he said. “Is
that right, when Dr. Jekyll is from home?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:041 (lines 471-480): “Here, thank you,” said the lawyer, and he drew near and leaned on the
tall fender. This hall, in which he was now left alone, was a pet fancy
of his friend the doctor’s; and Utterson himself was wont...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:043 (lines 485-486): “Quite right, Mr. Utterson, sir,” replied the servant. “Mr. Hyde has a
key.”

## Q14

Question: Whose stick did the murderer use, according to Mr. Utterson's recognition in chapter 4?

Answerable: yes
Gold lines: 682-685
Result: HIT (gold rank 4; within display 4)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.870064 | pg43-chapters-1-5:04:002 | 654-663 |
| 2 | 0.840696 | pg43-chapters-1-5:05:038 | 955-958 |
| 3 | 0.832484 | pg43-chapters-1-5:05:018 | 864-865 |
| 4 | 0.830786 | pg43-chapters-1-5:04:006 | 682-685 |

### Rank 1: pg43-chapters-1-5:04:002

Text: It was two o’clock when she came to herself and called for the police.
The murderer was gone long ago; but there lay his victim in the middle
of the lane, incredibly mangled. The stick with which the deed had been
done, although it was of some rare and very tough and heavy wood, had
broken in the middle under the stress of this insensate cruelty; and
one splintered half had rolled in the neighbour...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:001 (lines 617-652): Nearly a year later, in the month of October, 18—, London was startled
by a crime of singular ferocity and rendered all the more notable by
the high position of the victim. The details were few and st...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:003 (lines 665-671): This was brought to the lawyer the next morning, before he was out of
bed; and he had no sooner seen it and been told the circumstances, than
he shot out a solemn lip. “I shall say nothing till I have...

### Rank 2: pg43-chapters-1-5:05:038

Text: But no sooner was Mr. Utterson alone that night, than he locked the
note into his safe, where it reposed from that time forward. “What!” he
thought. “Henry Jekyll forge for a murderer!” And his blood ran cold in
his veins.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:037 (lines 953-953): “No, sir,” said the clerk. “I understand.”

Next paragraph (context, not scored):
- (none)

### Rank 3: pg43-chapters-1-5:05:018

Text: “I knew it,” said Utterson. “He meant to murder you. You had a fine
escape.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:017 (lines 861-862): The doctor seemed seized with a qualm of faintness; he shut his mouth
tight and nodded.

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:019 (lines 867-869): “I have had what is far more to the purpose,” returned the doctor
solemnly: “I have had a lesson—O God, Utterson, what a lesson I have
had!” And he covered his face for a moment with his hands.

### Rank 4: pg43-chapters-1-5:04:006

Text: Mr. Utterson had already quailed at the name of Hyde; but when the
stick was laid before him, he could doubt no longer; broken and
battered as it was, he recognised it for one that he had himself
presented many years before to Henry Jekyll.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:005 (lines 676-680): “Good God, sir,” exclaimed the officer, “is it possible?” And the next
moment his eye lighted up with professional ambition. “This will make a
deal of noise,” he said. “And perhaps you can help us to ...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:007 (lines 687-687): “Is this Mr. Hyde a person of small stature?” he inquired.

## Q15

Question: What does the old woman at Mr. Hyde's address say about his habits?

Answerable: yes
Gold lines: 723-729
Result: HIT (gold rank 1; within display 1)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.841267 | pg43-chapters-1-5:04:012 | 723-729 |
| 2 | 0.840538 | pg43-chapters-1-5:04:007 | 687-687 |
| 3 | 0.827091 | pg43-chapters-1-5:03:014 | 598-605 |
| 4 | 0.815700 | pg43-chapters-1-5:04:016 | 743-758 |

### Rank 1: pg43-chapters-1-5:04:012

Text: An ivory-faced and silvery-haired old woman opened the door. She had an
evil face, smoothed by hypocrisy: but her manners were excellent. Yes,
she said, this was Mr. Hyde’s, but he was not at home; he had been in
that night very late, but he had gone away again in less than an hour;
there was nothing strange in that; his habits were very irregular, and
he was often absent; for instance, it was nea...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:011 (lines 713-721): As the cab drew up before the address indicated, the fog lifted a
little and showed him a dingy street, a gin palace, a low French eating
house, a shop for the retail of penny numbers and twopenny sal...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:013 (lines 731-734): “Very well, then, we wish to see his rooms,” said the lawyer; and when
the woman began to declare it was impossible, “I had better tell you
who this person is,” he added. “This is Inspector Newcomen o...

### Rank 2: pg43-chapters-1-5:04:007

Text: “Is this Mr. Hyde a person of small stature?” he inquired.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:006 (lines 682-685): Mr. Utterson had already quailed at the name of Hyde; but when the
stick was laid before him, he could doubt no longer; broken and
battered as it was, he recognised it for one that he had himself
pres...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:008 (lines 689-690): “Particularly small and particularly wicked-looking, is what the maid
calls him,” said the officer.

### Rank 3: pg43-chapters-1-5:03:014

Text: “Well, but since we have touched upon this business, and for the last
time I hope,” continued the doctor, “there is one point I should like
you to understand. I have really a very great interest in poor Hyde. I
know you have seen him; he told me so; and I fear he was rude. But I do
sincerely take a great, a very great interest in that young man; and if
I am taken away, Utterson, I wish you to prom...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:013 (lines 595-596): “I have no doubt you are perfectly right,” he said at last, getting to
his feet.

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:015 (lines 607-607): “I can’t pretend that I shall ever like him,” said the lawyer.

### Rank 4: pg43-chapters-1-5:04:016

Text: In the whole extent of the house, which but for the old woman remained
otherwise empty, Mr. Hyde had only used a couple of rooms; but these
were furnished with luxury and good taste. A closet was filled with
wine; the plate was of silver, the napery elegant; a good picture hung
upon the walls, a gift (as Utterson supposed) from Henry Jekyll, who
was much of a connoisseur; and the carpets were of m...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:015 (lines 739-741): Mr. Utterson and the inspector exchanged glances. “He don’t seem a very
popular character,” observed the latter. “And now, my good woman, just
let me and this gentleman have a look about us.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:017 (lines 760-764): “You may depend upon it, sir,” he told Mr. Utterson: “I have him in my
hand. He must have lost his head, or he never would have left the stick
or, above all, burned the cheque book. Why, money’s life ...

## Q16

Question: What does the letter signed Edward Hyde say?

Answerable: yes
Gold lines: 839-845
Result: HIT (gold rank 1; within display 1)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.889122 | pg43-chapters-1-5:05:011 | 839-845 |
| 2 | 0.830525 | pg43-chapters-1-5:02:043 | 485-486 |
| 3 | 0.829245 | pg43-chapters-1-5:02:026 | 406-407 |
| 4 | 0.828999 | pg43-chapters-1-5:03:014 | 598-605 |

### Rank 1: pg43-chapters-1-5:05:011

Text: The letter was written in an odd, upright hand and signed “Edward
Hyde”: and it signified, briefly enough, that the writer’s benefactor,
Dr. Jekyll, whom he had long so unworthily repaid for a thousand
generosities, need labour under no alarm for his safety, as he had
means of escape on which he placed a sure dependence. The lawyer liked
this letter well enough; it put a better colour on the intim...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:010 (lines 835-837): Utterson ruminated awhile; he was surprised at his friend’s
selfishness, and yet relieved by it. “Well,” said he, at last, “let me
see the letter.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:012 (lines 847-847): “Have you the envelope?” he asked.

### Rank 2: pg43-chapters-1-5:02:043

Text: “Quite right, Mr. Utterson, sir,” replied the servant. “Mr. Hyde has a
key.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:042 (lines 482-483): “I saw Mr. Hyde go in by the old dissecting room door, Poole,” he said. “Is
that right, when Dr. Jekyll is from home?”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:044 (lines 488-489): “Your master seems to repose a great deal of trust in that young man,
Poole,” resumed the other musingly.

### Rank 3: pg43-chapters-1-5:02:026

Text: “Yes,” returned Mr. Hyde, “it is as well we have met; and _à propos_,
you should have my address.” And he gave a number of a street in Soho.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:025 (lines 401-404): Mr. Hyde appeared to hesitate, and then, as if upon some sudden
reflection, fronted about with an air of defiance; and the pair stared
at each other pretty fixedly for a few seconds. “Now I shall know...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:027 (lines 409-411): “Good God!” thought Mr. Utterson, “can he, too, have been thinking of
the will?” But he kept his feelings to himself and only grunted in
acknowledgment of the address.

### Rank 4: pg43-chapters-1-5:03:014

Text: “Well, but since we have touched upon this business, and for the last
time I hope,” continued the doctor, “there is one point I should like
you to understand. I have really a very great interest in poor Hyde. I
know you have seen him; he told me so; and I fear he was rude. But I do
sincerely take a great, a very great interest in that young man; and if
I am taken away, Utterson, I wish you to prom...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:03:013 (lines 595-596): “I have no doubt you are perfectly right,” he said at last, getting to
his feet.

Next paragraph (context, not scored):
- pg43-chapters-1-5:03:015 (lines 607-607): “I can’t pretend that I shall ever like him,” said the lawyer.

## Q17

Question: What is the first name of Poole, Dr. Jekyll's servant?

Answerable: no
Result: not scored (unanswerable question)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.867431 | pg43-chapters-1-5:02:039 | 463-463 |
| 2 | 0.826769 | pg43-chapters-1-5:02:044 | 488-489 |
| 3 | 0.823979 | pg43-chapters-1-5:05:001 | 776-799 |
| 4 | 0.821295 | pg43-chapters-1-5:02:041 | 471-480 |

### Rank 1: pg43-chapters-1-5:02:039

Text: “Is Dr. Jekyll at home, Poole?” asked the lawyer.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:038 (lines 453-461): Round the corner from the by-street, there was a square of ancient,
handsome houses, now for the most part decayed from their high estate
and let in flats and chambers to all sorts and conditions of m...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:040 (lines 465-469): “I will see, Mr. Utterson,” said Poole, admitting the visitor, as he
spoke, into a large, low-roofed, comfortable hall paved with flags,
warmed (after the fashion of a country house) by a bright, open...

### Rank 2: pg43-chapters-1-5:02:044

Text: “Your master seems to repose a great deal of trust in that young man,
Poole,” resumed the other musingly.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:043 (lines 485-486): “Quite right, Mr. Utterson, sir,” replied the servant. “Mr. Hyde has a
key.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:045 (lines 491-492): “Yes, sir, he does indeed,” said Poole. “We have all orders to obey
him.”

### Rank 3: pg43-chapters-1-5:05:001

Text: It was late in the afternoon, when Mr. Utterson found his way to Dr.
Jekyll’s door, where he was at once admitted by Poole, and carried down
by the kitchen offices and across a yard which had once been a garden,
to the building which was indifferently known as the laboratory or
dissecting rooms. The doctor had bought the house from the heirs of a
celebrated surgeon; and his own tastes being rather...

Previous paragraph (context, not scored):
- (none)

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:002 (lines 801-802): “And now,” said Mr. Utterson, as soon as Poole had left them, “you have
heard the news?”

### Rank 4: pg43-chapters-1-5:02:041

Text: “Here, thank you,” said the lawyer, and he drew near and leaned on the
tall fender. This hall, in which he was now left alone, was a pet fancy
of his friend the doctor’s; and Utterson himself was wont to speak of
it as the pleasantest room in London. But tonight there was a shudder
in his blood; the face of Hyde sat heavy on his memory; he felt (what
was rare with him) a nausea and distaste of lif...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:040 (lines 465-469): “I will see, Mr. Utterson,” said Poole, admitting the visitor, as he
spoke, into a large, low-roofed, comfortable hall paved with flags,
warmed (after the fashion of a country house) by a bright, open...

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:042 (lines 482-483): “I saw Mr. Hyde go in by the old dissecting room door, Poole,” he said. “Is
that right, when Dr. Jekyll is from home?”

## Q18

Question: In what year does the Carew murder take place?

Answerable: no
Result: not scored (unanswerable question)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.766863 | pg43-chapters-1-5:04:002 | 654-663 |
| 2 | 0.735206 | pg43-chapters-1-5:02:003 | 262-265 |
| 3 | 0.732719 | pg43-chapters-1-5:04:001 | 617-652 |
| 4 | 0.729534 | pg43-chapters-1-5:05:021 | 876-887 |

### Rank 1: pg43-chapters-1-5:04:002

Text: It was two o’clock when she came to herself and called for the police.
The murderer was gone long ago; but there lay his victim in the middle
of the lane, incredibly mangled. The stick with which the deed had been
done, although it was of some rare and very tough and heavy wood, had
broken in the middle under the stress of this insensate cruelty; and
one splintered half had rolled in the neighbour...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:001 (lines 617-652): Nearly a year later, in the month of October, 18—, London was startled
by a crime of singular ferocity and rendered all the more notable by
the high position of the victim. The details were few and st...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:003 (lines 665-671): This was brought to the lawyer the next morning, before he was out of
bed; and he had no sooner seen it and been told the circumstances, than
he shot out a solemn lip. “I shall say nothing till I have...

### Rank 2: pg43-chapters-1-5:02:003

Text: With that he blew out his candle, put on a greatcoat, and set forth in
the direction of Cavendish Square, that citadel of medicine, where his
friend, the great Dr. Lanyon, had his house and received his crowding
patients. “If anyone knows, it will be Lanyon,” he had thought.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:002 (lines 259-260): “I thought it was madness,” he said, as he replaced the obnoxious paper
in the safe, “and now I begin to fear it is disgrace.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:004 (lines 267-277): The solemn butler knew and welcomed him; he was subjected to no stage
of delay, but ushered direct from the door to the dining-room where Dr.
Lanyon sat alone over his wine. This was a hearty, healthy...

### Rank 3: pg43-chapters-1-5:04:001

Text: Nearly a year later, in the month of October, 18—, London was startled
by a crime of singular ferocity and rendered all the more notable by
the high position of the victim. The details were few and startling. A
maid servant living alone in a house not far from the river, had gone
upstairs to bed about eleven. Although a fog rolled over the city in
the small hours, the early part of the night was c...

Previous paragraph (context, not scored):
- (none)

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:002 (lines 654-663): It was two o’clock when she came to herself and called for the police.
The murderer was gone long ago; but there lay his victim in the middle
of the lane, incredibly mangled. The stick with which the ...

### Rank 4: pg43-chapters-1-5:05:021

Text: This news sent off the visitor with his fears renewed. Plainly the
letter had come by the laboratory door; possibly, indeed, it had been
written in the cabinet; and if that were so, it must be differently
judged, and handled with the more caution. The newsboys, as he went,
were crying themselves hoarse along the footways: “Special edition.
Shocking murder of an M.P.” That was the funeral oration o...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:020 (lines 871-874): On his way out, the lawyer stopped and had a word or two with Poole.
“By the bye,” said he, “there was a letter handed in to-day: what was
the messenger like?” But Poole was positive nothing had come ...

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:022 (lines 889-911): Presently after, he sat on one side of his own hearth, with Mr. Guest,
his head clerk, upon the other, and midway between, at a nicely
calculated distance from the fire, a bottle of a particular old w...

## Q19

Question: What is the first name of Inspector Newcomen of Scotland Yard?

Answerable: no
Result: not scored (unanswerable question)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.857075 | pg43-chapters-1-5:04:013 | 731-734 |
| 2 | 0.753037 | pg43-chapters-1-5:05:021 | 876-887 |
| 3 | 0.749483 | pg43-chapters-1-5:04:002 | 654-663 |
| 4 | 0.748641 | pg43-chapters-1-5:04:008 | 689-690 |

### Rank 1: pg43-chapters-1-5:04:013

Text: “Very well, then, we wish to see his rooms,” said the lawyer; and when
the woman began to declare it was impossible, “I had better tell you
who this person is,” he added. “This is Inspector Newcomen of Scotland
Yard.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:012 (lines 723-729): An ivory-faced and silvery-haired old woman opened the door. She had an
evil face, smoothed by hypocrisy: but her manners were excellent. Yes,
she said, this was Mr. Hyde’s, but he was not at home; he...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:014 (lines 736-737): A flash of odious joy appeared upon the woman’s face. “Ah!” said she,
“he is in trouble! What has he done?”

### Rank 2: pg43-chapters-1-5:05:021

Text: This news sent off the visitor with his fears renewed. Plainly the
letter had come by the laboratory door; possibly, indeed, it had been
written in the cabinet; and if that were so, it must be differently
judged, and handled with the more caution. The newsboys, as he went,
were crying themselves hoarse along the footways: “Special edition.
Shocking murder of an M.P.” That was the funeral oration o...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:020 (lines 871-874): On his way out, the lawyer stopped and had a word or two with Poole.
“By the bye,” said he, “there was a letter handed in to-day: what was
the messenger like?” But Poole was positive nothing had come ...

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:022 (lines 889-911): Presently after, he sat on one side of his own hearth, with Mr. Guest,
his head clerk, upon the other, and midway between, at a nicely
calculated distance from the fire, a bottle of a particular old w...

### Rank 3: pg43-chapters-1-5:04:002

Text: It was two o’clock when she came to herself and called for the police.
The murderer was gone long ago; but there lay his victim in the middle
of the lane, incredibly mangled. The stick with which the deed had been
done, although it was of some rare and very tough and heavy wood, had
broken in the middle under the stress of this insensate cruelty; and
one splintered half had rolled in the neighbour...

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:001 (lines 617-652): Nearly a year later, in the month of October, 18—, London was startled
by a crime of singular ferocity and rendered all the more notable by
the high position of the victim. The details were few and st...

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:003 (lines 665-671): This was brought to the lawyer the next morning, before he was out of
bed; and he had no sooner seen it and been told the circumstances, than
he shot out a solemn lip. “I shall say nothing till I have...

### Rank 4: pg43-chapters-1-5:04:008

Text: “Particularly small and particularly wicked-looking, is what the maid
calls him,” said the officer.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:04:007 (lines 687-687): “Is this Mr. Hyde a person of small stature?” he inquired.

Next paragraph (context, not scored):
- pg43-chapters-1-5:04:009 (lines 692-693): Mr. Utterson reflected; and then, raising his head, “If you will come
with me in my cab,” he said, “I think I can take you to his house.”

## Q20

Question: What is the first name of Mr. Guest, Mr. Utterson's head clerk?

Answerable: no
Result: not scored (unanswerable question)

| rank | score | id | lines |
| --- | --- | --- | --- |
| 1 | 0.839726 | pg43-chapters-1-5:05:029 | 930-931 |
| 2 | 0.822448 | pg43-chapters-1-5:02:049 | 502-502 |
| 3 | 0.821334 | pg43-chapters-1-5:05:032 | 940-941 |
| 4 | 0.820361 | pg43-chapters-1-5:01:021 | 193-193 |

### Rank 1: pg43-chapters-1-5:05:029

Text: “Is that from Dr. Jekyll, sir?” inquired the clerk. “I thought I knew
the writing. Anything private, Mr. Utterson?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:028 (lines 928-928): Just then the servant entered with a note.

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:030 (lines 933-933): “Only an invitation to dinner. Why? Do you want to see it?”

### Rank 2: pg43-chapters-1-5:02:049

Text: “Good-night, Mr. Utterson.”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:02:048 (lines 500-500): “Well, good-night, Poole.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:02:050 (lines 504-527): And the lawyer set out homeward with a very heavy heart. “Poor Harry
Jekyll,” he thought, “my mind misgives me he is in deep waters! He was
wild when he was young; a long while ago to be sure; but in ...

### Rank 3: pg43-chapters-1-5:05:032

Text: There was a pause, during which Mr. Utterson struggled with himself.
“Why did you compare them, Guest?” he inquired suddenly.

Previous paragraph (context, not scored):
- pg43-chapters-1-5:05:031 (lines 935-938): “One moment. I thank you, sir;” and the clerk laid the two sheets of
paper alongside and sedulously compared their contents. “Thank you,
sir,” he said at last, returning both; “it’s a very interesting...

Next paragraph (context, not scored):
- pg43-chapters-1-5:05:033 (lines 943-945): “Well, sir,” returned the clerk, “there’s a rather singular
resemblance; the two hands are in many points identical: only
differently sloped.”

### Rank 4: pg43-chapters-1-5:01:021

Text: “Hm,” said Mr. Utterson. “What sort of a man is he to see?”

Previous paragraph (context, not scored):
- pg43-chapters-1-5:01:020 (lines 190-191): “Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

Next paragraph (context, not scored):
- pg43-chapters-1-5:01:022 (lines 195-202): “He is not easy to describe. There is something wrong with his
appearance; something displeasing, something down-right detestable. I
never saw a man I so disliked, and yet I scarce know why. He must b...

Can-fail record: the deliberately shuffled offline ranking run (--offline --can-fail FILE) must show VERDICT: FAIL; see retriever/README.md.
