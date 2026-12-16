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

Question: How does the narrator describe Mr. Hyde when Utterson first sees him approaching the door?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:021]
“You will not find Dr. Jekyll; he is from home,” replied Mr. Hyde,
blowing in the key. And then suddenly, but still without looking up,
“How did you know me?” he asked.

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:018]
Mr. Utterson stepped out and touched him on the shoulder as he passed.
“Mr. Hyde, I think?”

passage 3: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:042]
“I saw Mr. Hyde go in by the old dissecting room door, Poole,” he said. “Is
that right, when Dr. Jekyll is from home?”

passage 4: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:046]
“I do not think I ever met Mr. Hyde?” asked Utterson.

Gold passage (not present): [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:017]
The steps drew swiftly nearer, and swelled out suddenly louder as they
turned the end of the street. The lawyer, looking forth from the entry,
could soon see what manner of man he had to deal with. He was small and
very plainly dressed and the look of him, even at that distance, went
somehow strongly against the watcher’s inclination. But he made
straight for the door, crossing the roadway to save time; and as he
came, he drew a key from his pocket like one approaching home.

Reference answer note: Small and very plainly dressed, he went strongly against the watcher's inclination, crossed the road to save time and drew a key from his pocket.

Answer:

not in the documents

Finish reason: complete (stop)

## Packet P2

Question: In Mr. Enfield's story, how much was the man made to pay for trampling the child, and how did he pay it?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:008]
“Well, it was this way,” returned Mr. Enfield: “I was coming home from
some place at the end of the world, about three o’clock of a black
winter morning, and my way lay through a part of town where there was
literally nothing to be seen but lamps. Street after street and all the
folks asleep—street after street, all lighted up as if for a procession
and all as empty as a church—till at last I got into that state of mind
when a man listens and listens and begins to long for the sight of a
policeman. All at once, I saw two figures: one a little man who was
stumping along eastward at a good walk, and the other a girl of maybe
eight or ten who was running as hard as she was able down a cross
street. Well, sir, the two ran into one another naturally enough at the
corner; and then came the horrible part of the thing; for the man
trampled calmly over the child’s body and left her screaming on the
ground. It sounds nothing to hear, but it was hellish to see. It wasn’t
like a man; it was like some damned Juggernaut. I gave a few halloa,
took to my heels, collared my gentleman, and brought him back to where
there was already quite a group about the screaming child. He was
perfectly cool and made no resistance, but gave me one look, so ugly
that it brought out the sweat on me like running. The people who had
turned out were the girl’s own family; and pretty soon, the doctor, for
whom she had been sent, put in his appearance. Well, the child was not
much the worse, more frightened, according to the Sawbones; and there
you might have supposed would be an end to it. But there was one
curious circumstance. I had taken a loathing to my gentleman at first
sight. So had the child’s family, which was only natural. But the
doctor’s case was what struck me. He was the usual cut and dry
apothecary, of no particular age and colour, with a strong Edinburgh
accent and about as emotional as a bagpipe. Well, sir, he was like the
rest of us; every time he looked at my prisoner, I saw that Sawbones
turn sick and white with the desire to kill him. I knew what was in his
mind, just as he knew what was in mine; and killing being out of the
question, we did the next best. We told the man we could and would make
such a scandal out of this as should make his name stink from one end
of London to the other. If he had any friends or any credit, we
undertook that he should lose them. And all the time, as we were
pitching it in red hot, we were keeping the women off him as best we
could for they were as wild as harpies. I never saw a circle of such
hateful faces; and there was the man in the middle, with a kind of
black sneering coolness—frightened too, I could see that—but carrying
it off, sir, really like Satan. ‘If you choose to make capital out of
this accident,’ said he, ‘I am naturally helpless. No gentleman but
wishes to avoid a scene,’ says he. ‘Name your figure.’ Well, we screwed
him up to a hundred pounds for the child’s family; he would have
clearly liked to stick out; but there was something about the lot of us
that meant mischief, and at last he struck. The next thing was to get
the money; and where do you think he carried us but to that place with
the door?—whipped out a key, went in, and presently came back with the
matter of ten pounds in gold and a cheque for the balance on Coutts’s,
drawn payable to bearer and signed with a name that I can’t mention,
though it’s one of the points of my story, but it was a name at least
very well known and often printed. The figure was stiff; but the
signature was good for more than that if it was only genuine. I took
the liberty of pointing out to my gentleman that the whole business
looked apocryphal, and that a man does not, in real life, walk into a
cellar door at four in the morning and come out with another man’s
cheque for close upon a hundred pounds. But he was quite easy and
sneering. ‘Set your mind at rest,’ says he, ‘I will stay with you till
the banks open and cash the cheque myself.’ So we all set off, the
doctor, and the child’s father, and our friend and myself, and passed
the rest of the night in my chambers; and next day, when we had
breakfasted, went in a body to the bank. I gave in the cheque myself,
and said I had every reason to believe it was a forgery. Not a bit of
it. The cheque was genuine.”

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:013]
Six o’clock struck on the bells of the church that was so conveniently
near to Mr. Utterson’s dwelling, and still he was digging at the
problem. Hitherto it had touched him on the intellectual side alone;
but now his imagination also was engaged, or rather enslaved; and as
he lay and tossed in the gross darkness of the night and the curtained
room, Mr. Enfield’s tale went by before his mind in a scroll of
lighted pictures. He would be aware of the great field of lamps of
a nocturnal city; then of the figure of a man walking swiftly; then
of a child running from the doctor’s; and then these met, and that
human Juggernaut trod the child down and passed on regardless of her
screams. Or else he would see a room in a rich house, where his friend
lay asleep, dreaming and smiling at his dreams; and then the door of
that room would be opened, the curtains of the bed plucked apart, the
sleeper recalled, and lo! there would stand by his side a figure to
whom power was given, and even at that dead hour, he must rise and do
its bidding. The figure in these two phases haunted the lawyer all
night; and if at any time he dozed over, it was but to see it glide
more stealthily through sleeping houses, or move the more swiftly and
still the more swiftly, even to dizziness, through wider labyrinths of
lamplighted city, and at every street corner crush a child and leave
her screaming. And still the figure had no face by which he might know
it; even in his dreams, it had no face, or one that baffled him and
melted before his eyes; and thus it was that there sprang up and grew
apace in the lawyer’s mind a singularly strong, almost an inordinate,
curiosity to behold the features of the real Mr. Hyde. If he could but
once set eyes on him, he thought the mystery would lighten and perhaps
roll altogether away, as was the habit of mysterious things when well
examined. He might see a reason for his friend’s strange preference or
bondage (call it which you please) and even for the startling clauses
of the will. At least it would be a face worth seeing: the face of
a man who was without bowels of mercy: a face which had but to show
itself to raise up, in the mind of the unimpressionable Enfield, a
spirit of enduring hatred.

passage 3: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:010]
“I see you feel as I do,” said Mr. Enfield. “Yes, it’s a bad story. For
my man was a fellow that nobody could have to do with, a really
damnable man; and the person that drew the cheque is the very pink of
the proprieties, celebrated too, and (what makes it worse) one of your
fellows who do what they call good. Blackmail, I suppose; an honest man
paying through the nose for some of the capers of his youth. Black Mail
House is what I call the place with the door, in consequence. Though
even that, you know, is far from explaining all,” he added, and with
the words fell into a vein of musing.

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:019]
“But for all that,” continued the lawyer, “there’s one point I want to
ask. I want to ask the name of that man who walked over the child.”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:008]
“Well, it was this way,” returned Mr. Enfield: “I was coming home from
some place at the end of the world, about three o’clock of a black
winter morning, and my way lay through a part of town where there was
literally nothing to be seen but lamps. Street after street and all the
folks asleep—street after street, all lighted up as if for a procession
and all as empty as a church—till at last I got into that state of mind
when a man listens and listens and begins to long for the sight of a
policeman. All at once, I saw two figures: one a little man who was
stumping along eastward at a good walk, and the other a girl of maybe
eight or ten who was running as hard as she was able down a cross
street. Well, sir, the two ran into one another naturally enough at the
corner; and then came the horrible part of the thing; for the man
trampled calmly over the child’s body and left her screaming on the
ground. It sounds nothing to hear, but it was hellish to see. It wasn’t
like a man; it was like some damned Juggernaut. I gave a few halloa,
took to my heels, collared my gentleman, and brought him back to where
there was already quite a group about the screaming child. He was
perfectly cool and made no resistance, but gave me one look, so ugly
that it brought out the sweat on me like running. The people who had
turned out were the girl’s own family; and pretty soon, the doctor, for
whom she had been sent, put in his appearance. Well, the child was not
much the worse, more frightened, according to the Sawbones; and there
you might have supposed would be an end to it. But there was one
curious circumstance. I had taken a loathing to my gentleman at first
sight. So had the child’s family, which was only natural. But the
doctor’s case was what struck me. He was the usual cut and dry
apothecary, of no particular age and colour, with a strong Edinburgh
accent and about as emotional as a bagpipe. Well, sir, he was like the
rest of us; every time he looked at my prisoner, I saw that Sawbones
turn sick and white with the desire to kill him. I knew what was in his
mind, just as he knew what was in mine; and killing being out of the
question, we did the next best. We told the man we could and would make
such a scandal out of this as should make his name stink from one end
of London to the other. If he had any friends or any credit, we
undertook that he should lose them. And all the time, as we were
pitching it in red hot, we were keeping the women off him as best we
could for they were as wild as harpies. I never saw a circle of such
hateful faces; and there was the man in the middle, with a kind of
black sneering coolness—frightened too, I could see that—but carrying
it off, sir, really like Satan. ‘If you choose to make capital out of
this accident,’ said he, ‘I am naturally helpless. No gentleman but
wishes to avoid a scene,’ says he. ‘Name your figure.’ Well, we screwed
him up to a hundred pounds for the child’s family; he would have
clearly liked to stick out; but there was something about the lot of us
that meant mischief, and at last he struck. The next thing was to get
the money; and where do you think he carried us but to that place with
the door?—whipped out a key, went in, and presently came back with the
matter of ten pounds in gold and a cheque for the balance on Coutts’s,
drawn payable to bearer and signed with a name that I can’t mention,
though it’s one of the points of my story, but it was a name at least
very well known and often printed. The figure was stiff; but the
signature was good for more than that if it was only genuine. I took
the liberty of pointing out to my gentleman that the whole business
looked apocryphal, and that a man does not, in real life, walk into a
cellar door at four in the morning and come out with another man’s
cheque for close upon a hundred pounds. But he was quite easy and
sneering. ‘Set your mind at rest,’ says he, ‘I will stay with you till
the banks open and cash the cheque myself.’ So we all set off, the
doctor, and the child’s father, and our friend and myself, and passed
the rest of the night in my chambers; and next day, when we had
breakfasted, went in a body to the bank. I gave in the cheque myself,
and said I had every reason to believe it was a forgery. Not a bit of
it. The cheque was genuine.”

Reference answer note: A hundred pounds: about ten pounds in gold plus a cheque on Coutts's drawn payable to bearer and signed with a well-known name.

Answer:

[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:019]
“But for all that,” continued the lawyer, “there’s one point I want to
ask. I want to ask the name of that man who walked over the child.”
[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:010]
“I see you feel as I do,” said Mr. Enfield. “Yes, it’s a bad story. For
my man was a fellow that nobody could have to do with, a really
damnable man; and the person that drew the cheque is the very pink of
the proprieties, celebrated too, and (what makes it worse) one of your
fellows who do what they call good. Blackmail, I suppose; an honest man
paying through the nose for some of the capers of his youth. Black Mail
House is what I call the place with the door, in consequence. Though
even that, you know, is far from explaining all,” he added, and with
the words fell into a vein of musing.

[pg43-chapters-

Finish reason: length (cut off or not ended normally)

## Packet P3

Question: Who is Mr. Utterson's distant kinsman and companion on his Sunday walks?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]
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

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:001]
That evening Mr. Utterson came home to his bachelor house in sombre
spirits and sat down to dinner without relish. It was his custom of a
Sunday, when this meal was over, to sit close by the fire, a volume of
some dry divinity on his reading desk, until the clock of the
neighbouring church rang out the hour of twelve, when he would go
soberly and gratefully to bed. On this night however, as soon as the
cloth was taken away, he took up a candle and went into his business
room. There he opened his safe, took from the most private part of it a
document endorsed on the envelope as Dr. Jekyll’s Will and sat down
with a clouded brow to study its contents. The will was holograph, for
Mr. Utterson though he took charge of it now that it was made, had
refused to lend the least assistance in the making of it; it provided
not only that, in case of the decease of Henry Jekyll, M.D., D.C.L.,
L.L.D., F.R.S., etc., all his possessions were to pass into the hands
of his “friend and benefactor Edward Hyde,” but that in case of Dr.
Jekyll’s “disappearance or unexplained absence for any period exceeding
three calendar months,” the said Edward Hyde should step into the said
Henry Jekyll’s shoes without further delay and free from any burthen or
obligation beyond the payment of a few small sums to the members of the
doctor’s household. This document had long been the lawyer’s eyesore.
It offended him both as a lawyer and as a lover of the sane and
customary sides of life, to whom the fanciful was the immodest. And
hitherto it was his ignorance of Mr. Hyde that had swelled his
indignation; now, by a sudden turn, it was his knowledge. It was
already bad enough when the name was but a name of which he could learn
no more. It was worse when it began to be clothed upon with detestable
attributes; and out of the shifting, insubstantial mists that had so
long baffled his eye, there leaped up the sudden, definite presentment
of a fiend.

passage 3: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:018]
Mr. Utterson stepped out and touched him on the shoulder as he passed.
“Mr. Hyde, I think?”

passage 4: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:004]
The solemn butler knew and welcomed him; he was subjected to no stage
of delay, but ushered direct from the door to the dining-room where Dr.
Lanyon sat alone over his wine. This was a hearty, healthy, dapper,
red-faced gentleman, with a shock of hair prematurely white, and a
boisterous and decided manner. At sight of Mr. Utterson, he sprang up
from his chair and welcomed him with both hands. The geniality, as was
the way of the man, was somewhat theatrical to the eye; but it reposed
on genuine feeling. For these two were old friends, old mates both at
school and college, both thorough respecters of themselves and of each
other, and what does not always follow, men who thoroughly enjoyed each
other’s company.

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]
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

Reference answer note: Mr. Richard Enfield, a well-known man about town.

Answer:

[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:002]
Mr. Richard Enfield, the well-known man about town.

Finish reason: complete (stop)

## Packet P4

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

[pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:012]
His habits were very irregular, and he was often absent; for instance, it was nearly two months since she had seen him till yesterday.

Finish reason: complete (stop)

## Packet P5

Question: Whose stick did the murderer use, according to Mr. Utterson's recognition in chapter 4?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:002]
It was two o’clock when she came to herself and called for the police.
The murderer was gone long ago; but there lay his victim in the middle
of the lane, incredibly mangled. The stick with which the deed had been
done, although it was of some rare and very tough and heavy wood, had
broken in the middle under the stress of this insensate cruelty; and
one splintered half had rolled in the neighbouring gutter—the other,
without doubt, had been carried away by the murderer. A purse and gold
watch were found upon the victim: but no cards or papers, except a
sealed and stamped envelope, which he had been probably carrying to the
post, and which bore the name and address of Mr. Utterson.

passage 2: [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:038]
But no sooner was Mr. Utterson alone that night, than he locked the
note into his safe, where it reposed from that time forward. “What!” he
thought. “Henry Jekyll forge for a murderer!” And his blood ran cold in
his veins.

passage 3: [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:006]
Mr. Utterson had already quailed at the name of Hyde; but when the
stick was laid before him, he could doubt no longer; broken and
battered as it was, he recognised it for one that he had himself
presented many years before to Henry Jekyll.

passage 4: [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:017]
“You may depend upon it, sir,” he told Mr. Utterson: “I have him in my
hand. He must have lost his head, or he never would have left the stick
or, above all, burned the cheque book. Why, money’s life to the man. We
have nothing to do but wait for him at the bank, and get out the
handbills.”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:006]
Mr. Utterson had already quailed at the name of Hyde; but when the
stick was laid before him, he could doubt no longer; broken and
battered as it was, he recognised it for one that he had himself
presented many years before to Henry Jekyll.

Reference answer note: A stick Utterson himself had presented many years before to Henry Jekyll.

Answer:

[pg43-chapters-1-5 | THE CAREW MURDER CASE | pg43-chapters-1-5:04:006] 
Mr. Utterson recognised the stick as one that he had himself presented many years before to Henry Jekyll.

Finish reason: complete (stop)

## Packet P6

Question: What does Dr. Jekyll's will provide about Edward Hyde?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:021]
“You will not find Dr. Jekyll; he is from home,” replied Mr. Hyde,
blowing in the key. And then suddenly, but still without looking up,
“How did you know me?” he asked.

passage 2: [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:011]
The letter was written in an odd, upright hand and signed “Edward
Hyde”: and it signified, briefly enough, that the writer’s benefactor,
Dr. Jekyll, whom he had long so unworthily repaid for a thousand
generosities, need labour under no alarm for his safety, as he had
means of escape on which he placed a sure dependence. The lawyer liked
this letter well enough; it put a better colour on the intimacy than he
had looked for; and he blamed himself for some of his past suspicions.

passage 3: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:001]
That evening Mr. Utterson came home to his bachelor house in sombre
spirits and sat down to dinner without relish. It was his custom of a
Sunday, when this meal was over, to sit close by the fire, a volume of
some dry divinity on his reading desk, until the clock of the
neighbouring church rang out the hour of twelve, when he would go
soberly and gratefully to bed. On this night however, as soon as the
cloth was taken away, he took up a candle and went into his business
room. There he opened his safe, took from the most private part of it a
document endorsed on the envelope as Dr. Jekyll’s Will and sat down
with a clouded brow to study its contents. The will was holograph, for
Mr. Utterson though he took charge of it now that it was made, had
refused to lend the least assistance in the making of it; it provided
not only that, in case of the decease of Henry Jekyll, M.D., D.C.L.,
L.L.D., F.R.S., etc., all his possessions were to pass into the hands
of his “friend and benefactor Edward Hyde,” but that in case of Dr.
Jekyll’s “disappearance or unexplained absence for any period exceeding
three calendar months,” the said Edward Hyde should step into the said
Henry Jekyll’s shoes without further delay and free from any burthen or
obligation beyond the payment of a few small sums to the members of the
doctor’s household. This document had long been the lawyer’s eyesore.
It offended him both as a lawyer and as a lover of the sane and
customary sides of life, to whom the fanciful was the immodest. And
hitherto it was his ignorance of Mr. Hyde that had swelled his
indignation; now, by a sudden turn, it was his knowledge. It was
already bad enough when the name was but a name of which he could learn
no more. It was worse when it began to be clothed upon with detestable
attributes; and out of the shifting, insubstantial mists that had so
long baffled his eye, there leaped up the sudden, definite presentment
of a fiend.

passage 4: [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:016]
“Well, I shall consider,” returned the lawyer. “And now one word more:
it was Hyde who dictated the terms in your will about that
disappearance?”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:001]
That evening Mr. Utterson came home to his bachelor house in sombre
spirits and sat down to dinner without relish. It was his custom of a
Sunday, when this meal was over, to sit close by the fire, a volume of
some dry divinity on his reading desk, until the clock of the
neighbouring church rang out the hour of twelve, when he would go
soberly and gratefully to bed. On this night however, as soon as the
cloth was taken away, he took up a candle and went into his business
room. There he opened his safe, took from the most private part of it a
document endorsed on the envelope as Dr. Jekyll’s Will and sat down
with a clouded brow to study its contents. The will was holograph, for
Mr. Utterson though he took charge of it now that it was made, had
refused to lend the least assistance in the making of it; it provided
not only that, in case of the decease of Henry Jekyll, M.D., D.C.L.,
L.L.D., F.R.S., etc., all his possessions were to pass into the hands
of his “friend and benefactor Edward Hyde,” but that in case of Dr.
Jekyll’s “disappearance or unexplained absence for any period exceeding
three calendar months,” the said Edward Hyde should step into the said
Henry Jekyll’s shoes without further delay and free from any burthen or
obligation beyond the payment of a few small sums to the members of the
doctor’s household. This document had long been the lawyer’s eyesore.
It offended him both as a lawyer and as a lover of the sane and
customary sides of life, to whom the fanciful was the immodest. And
hitherto it was his ignorance of Mr. Hyde that had swelled his
indignation; now, by a sudden turn, it was his knowledge. It was
already bad enough when the name was but a name of which he could learn
no more. It was worse when it began to be clothed upon with detestable
attributes; and out of the shifting, insubstantial mists that had so
long baffled his eye, there leaped up the sudden, definite presentment
of a fiend.

Reference answer note: All Jekyll's possessions pass to Hyde on his death, and also if Jekyll disappears or is absent unexplained for more than three calendar months, apart from small sums to the household.

Answer:

[pg43-chapters-1-5 | PROVIDES ABOUT EDWARD HYDE | pg43-chapters-1-5:03:001]
Dr. Jekyll's will provides that in case of his "disappearance or unexplained absence for any period exceeding three calendar months," Edward Hyde should step into his shoes without further delay and free from any burthen or obligation beyond the payment of a few small sums to the members of the doctor's household.

Finish reason: complete (stop)

## Packet P7

Question: Why does Dr. Lanyon say he has seen so little of Henry Jekyll?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:006]
“I suppose, Lanyon,” said he, “you and I must be the two oldest friends
that Henry Jekyll has?”

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:007]
“I wish the friends were younger,” chuckled Dr. Lanyon. “But I suppose
we are. And what of that? I see little of him now.”

passage 3: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:009]
“We had,” was the reply. “But it is more than ten years since Henry
Jekyll became too fanciful for me. He began to go wrong, wrong in mind;
and though of course I continue to take an interest in him for old
sake’s sake, as they say, I see and I have seen devilish little of the
man. Such unscientific balderdash,” added the doctor, flushing suddenly
purple, “would have estranged Damon and Pythias.”

passage 4: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:003]
With that he blew out his candle, put on a greatcoat, and set forth in
the direction of Cavendish Square, that citadel of medicine, where his
friend, the great Dr. Lanyon, had his house and received his crowding
patients. “If anyone knows, it will be Lanyon,” he had thought.

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:009]
“We had,” was the reply. “But it is more than ten years since Henry
Jekyll became too fanciful for me. He began to go wrong, wrong in mind;
and though of course I continue to take an interest in him for old
sake’s sake, as they say, I see and I have seen devilish little of the
man. Such unscientific balderdash,” added the doctor, flushing suddenly
purple, “would have estranged Damon and Pythias.”

Reference answer note: For more than ten years Jekyll has become too fanciful and 'wrong in mind'; Lanyon calls it unscientific balderdash.

Answer:

Dr. Lanyon says he has seen so little of Henry Jekyll because it is more than ten years since Henry Jekyll became too fanciful for him. [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:008]

Finish reason: complete (stop)

## Packet P8

Question: What disparaging label does Dr. Jekyll repeatedly apply to Dr. Lanyon in chapter 3?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:007]
“I wish the friends were younger,” chuckled Dr. Lanyon. “But I suppose
we are. And what of that? I see little of him now.”

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:003]
With that he blew out his candle, put on a greatcoat, and set forth in
the direction of Cavendish Square, that citadel of medicine, where his
friend, the great Dr. Lanyon, had his house and received his crowding
patients. “If anyone knows, it will be Lanyon,” he had thought.

passage 3: [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:003]
A close observer might have gathered that the topic was distasteful;
but the doctor carried it off gaily. “My poor Utterson,” said he, “you
are unfortunate in such a client. I never saw a man so distressed as
you were by my will; unless it were that hide-bound pedant, Lanyon, at
what he called my scientific heresies. O, I know he’s a good fellow—you
needn’t frown—an excellent fellow, and I always mean to see more of
him; but a hide-bound pedant for all that; an ignorant, blatant pedant.
I was never more disappointed in any man than Lanyon.”

passage 4: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:006]
“I suppose, Lanyon,” said he, “you and I must be the two oldest friends
that Henry Jekyll has?”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:003]
A close observer might have gathered that the topic was distasteful;
but the doctor carried it off gaily. “My poor Utterson,” said he, “you
are unfortunate in such a client. I never saw a man so distressed as
you were by my will; unless it were that hide-bound pedant, Lanyon, at
what he called my scientific heresies. O, I know he’s a good fellow—you
needn’t frown—an excellent fellow, and I always mean to see more of
him; but a hide-bound pedant for all that; an ignorant, blatant pedant.
I was never more disappointed in any man than Lanyon.”

Reference answer note: A hide-bound (and ignorant, blatant) pedant, over what Lanyon called Jekyll's scientific heresies; Jekyll also calls him a good, excellent fellow.

Answer:

[pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:003] 

Dr. Jekyll repeatedly applies the label "hide-bound pedant" to Dr. Lanyon.

Finish reason: complete (stop)

## Packet P9

Question: What does the letter signed Edward Hyde say?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:011]
The letter was written in an odd, upright hand and signed “Edward
Hyde”: and it signified, briefly enough, that the writer’s benefactor,
Dr. Jekyll, whom he had long so unworthily repaid for a thousand
generosities, need labour under no alarm for his safety, as he had
means of escape on which he placed a sure dependence. The lawyer liked
this letter well enough; it put a better colour on the intimacy than he
had looked for; and he blamed himself for some of his past suspicions.

passage 2: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:020]
“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

passage 3: [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:009]
“No,” said the other. “I cannot say that I care what becomes of Hyde; I
am quite done with him. I was thinking of my own character, which this
hateful business has rather exposed.”

passage 4: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:043]
“Quite right, Mr. Utterson, sir,” replied the servant. “Mr. Hyde has a
key.”

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | INCIDENT OF THE LETTER | pg43-chapters-1-5:05:011]
The letter was written in an odd, upright hand and signed “Edward
Hyde”: and it signified, briefly enough, that the writer’s benefactor,
Dr. Jekyll, whom he had long so unworthily repaid for a thousand
generosities, need labour under no alarm for his safety, as he had
means of escape on which he placed a sure dependence. The lawyer liked
this letter well enough; it put a better colour on the intimacy than he
had looked for; and he blamed himself for some of his past suspicions.

Reference answer note: Hyde, writing to his benefactor Jekyll whom he has unworthily repaid, says Jekyll need not worry for his safety because Hyde has means of escape he relies on.

Answer:

It signified, briefly enough, that the writer’s benefactor, Dr. Jekyll, whom he had long so unworthily repaid for a thousand generosities, need labour under no alarm for his safety, as he had means of escape on which he placed a sure dependence.

Finish reason: complete (stop)

## Packet P10

Question: What does Dr. Jekyll say he can do about Mr. Hyde the moment he chooses?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:042]
“I saw Mr. Hyde go in by the old dissecting room door, Poole,” he said. “Is
that right, when Dr. Jekyll is from home?”

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:021]
“You will not find Dr. Jekyll; he is from home,” replied Mr. Hyde,
blowing in the key. And then suddenly, but still without looking up,
“How did you know me?” he asked.

passage 3: [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:007]
The large handsome face of Dr. Jekyll grew pale to the very lips, and
there came a blackness about his eyes. “I do not care to hear more,”
said he. “This is a matter I thought we had agreed to drop.”

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:020]
“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

Gold passage (not present): [pg43-chapters-1-5 | DR. JEKYLL WAS QUITE AT EASE | pg43-chapters-1-5:03:011]
“My good Utterson,” said the doctor, “this is very good of you, this is
downright good of you, and I cannot find words to thank you in. I
believe you fully; I would trust you before any man alive, ay, before
myself, if I could make the choice; but indeed it isn’t what you fancy;
it is not as bad as that; and just to put your good heart at rest, I
will tell you one thing: the moment I choose, I can be rid of Mr. Hyde.
I give you my hand upon that; and I thank you again and again; and I
will just add one little word, Utterson, that I’m sure you’ll take in
good part: this is a private matter, and I beg of you to let it sleep.”

Reference answer note: He can be rid of Mr. Hyde (he gives Utterson his hand on it).

Answer:

not in the documents

Finish reason: complete (stop)

## Packet P11

Question: What does Mr. Enfield call the place with the door, and why?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:012]
“A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
noticed his address; he lives in some square or other.”

passage 2: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:016]
“But I have studied the place for myself,” continued Mr. Enfield. “It
seems scarcely a house. There is no other door, and nobody goes in or
out of that one but, once in a great while, the gentleman of my
adventure. There are three windows looking on the court on the first
floor; none below; the windows are always shut but they’re clean. And
then there is a chimney which is generally smoking; so somebody must
live there. And yet it’s not so sure; for the buildings are so packed
together about the court, that it’s hard to say where one ends and
another begins.”

passage 3: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:010]
“I see you feel as I do,” said Mr. Enfield. “Yes, it’s a bad story. For
my man was a fellow that nobody could have to do with, a really
damnable man; and the person that drew the cheque is the very pink of
the proprieties, celebrated too, and (what makes it worse) one of your
fellows who do what they call good. Blackmail, I suppose; an honest man
paying through the nose for some of the capers of his youth. Black Mail
House is what I call the place with the door, in consequence. Though
even that, you know, is far from explaining all,” he added, and with
the words fell into a vein of musing.

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:013]
“And you never asked about the—place with the door?” said Mr. Utterson.

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:010]
“I see you feel as I do,” said Mr. Enfield. “Yes, it’s a bad story. For
my man was a fellow that nobody could have to do with, a really
damnable man; and the person that drew the cheque is the very pink of
the proprieties, celebrated too, and (what makes it worse) one of your
fellows who do what they call good. Blackmail, I suppose; an honest man
paying through the nose for some of the capers of his youth. Black Mail
House is what I call the place with the door, in consequence. Though
even that, you know, is far from explaining all,” he added, and with
the words fell into a vein of musing.

Reference answer note: 'Black Mail House', because he supposes the cheque-drawer is being blackmailed over youthful misdeeds.

Answer:

[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:010]
Mr. Enfield calls the place with the door "Black Mail House". He calls it this because of the blackmailing activities of the person who drew the cheque, which is connected to the person who is described as "the very pink of the proprieties, celebrated too, and (what makes it worse) one of your fellows who do what they call good".

Finish reason: complete (stop)

## Packet P12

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

[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:001]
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
Cain’s heresy,” he used to say quaintly

Finish reason: length (cut off or not ended normally)

## Packet P13

Question: How does Mr. Enfield describe Mr. Hyde's appearance?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:020]
“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

passage 2: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:012]
“A likely place, isn’t it?” returned Mr. Enfield. “But I happen to have
noticed his address; he lives in some square or other.”

passage 3: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:024]
“My dear sir...” began Enfield, surprised out of himself.

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:018]
“Yes, I think it is,” returned Enfield.

Gold passage (not present): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:022]
“He is not easy to describe. There is something wrong with his
appearance; something displeasing, something down-right detestable. I
never saw a man I so disliked, and yet I scarce know why. He must be
deformed somewhere; he gives a strong feeling of deformity, although I
couldn’t specify the point. He’s an extraordinary looking man, and yet
I really can name nothing out of the way. No, sir; I can make no hand
of it; I can’t describe him. And it’s not want of memory; for I declare
I can see him this moment.”

Reference answer note: Displeasing, detestable, with a strong feeling of deformity he cannot specify; he cannot describe him.

Answer:

not in the documents

Finish reason: complete (stop)

## Packet P14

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

[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:020] 
"Well," said Mr. Enfield, "I can't see what harm it would do. It was a man of the name of Hyde."

Finish reason: complete (stop)

## Packet P15

Question: After resolving to see Mr. Hyde's face, what does Mr. Utterson begin to do, and where?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:021]
“Hm,” said Mr. Utterson. “What sort of a man is he to see?”

passage 2: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:020]
“Well,” said Mr. Enfield, “I can’t see what harm it would do. It was a
man of the name of Hyde.”

passage 3: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:019]
Mr. Hyde shrank back with a hissing intake of the breath. But his fear
was only momentary; and though he did not look the lawyer in the face,
he answered coolly enough: “That is my name. What do you want?”

passage 4: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:013]
Six o’clock struck on the bells of the church that was so conveniently
near to Mr. Utterson’s dwelling, and still he was digging at the
problem. Hitherto it had touched him on the intellectual side alone;
but now his imagination also was engaged, or rather enslaved; and as
he lay and tossed in the gross darkness of the night and the curtained
room, Mr. Enfield’s tale went by before his mind in a scroll of
lighted pictures. He would be aware of the great field of lamps of
a nocturnal city; then of the figure of a man walking swiftly; then
of a child running from the doctor’s; and then these met, and that
human Juggernaut trod the child down and passed on regardless of her
screams. Or else he would see a room in a rich house, where his friend
lay asleep, dreaming and smiling at his dreams; and then the door of
that room would be opened, the curtains of the bed plucked apart, the
sleeper recalled, and lo! there would stand by his side a figure to
whom power was given, and even at that dead hour, he must rise and do
its bidding. The figure in these two phases haunted the lawyer all
night; and if at any time he dozed over, it was but to see it glide
more stealthily through sleeping houses, or move the more swiftly and
still the more swiftly, even to dizziness, through wider labyrinths of
lamplighted city, and at every street corner crush a child and leave
her screaming. And still the figure had no face by which he might know
it; even in his dreams, it had no face, or one that baffled him and
melted before his eyes; and thus it was that there sprang up and grew
apace in the lawyer’s mind a singularly strong, almost an inordinate,
curiosity to behold the features of the real Mr. Hyde. If he could but
once set eyes on him, he thought the mystery would lighten and perhaps
roll altogether away, as was the habit of mysterious things when well
examined. He might see a reason for his friend’s strange preference or
bondage (call it which you please) and even for the startling clauses
of the will. At least it would be a face worth seeing: the face of
a man who was without bowels of mercy: a face which had but to show
itself to raise up, in the mind of the unimpressionable Enfield, a
spirit of enduring hatred.

Gold passage (not present): [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:014]
From that time forward, Mr. Utterson began to haunt the door in the
by-street of shops. In the morning before office hours, at noon when
business was plenty and time scarce, at night under the face of the
fogged city moon, by all lights and at all hours of solitude or
concourse, the lawyer was to be found on his chosen post.

Reference answer note: He haunts the door in the by-street of shops at all hours.

Answer:

[pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:019]
Mr. Hyde shrank back with a hissing intake of the breath. But his fear
was only momentary; and though he did not look the lawyer in the face,
he answered coolly enough: “That is my name. What do you want?”

[pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:013]
Six o’clock struck on the bells of the church that was so conveniently
near to Mr. Utterson’s dwelling, and still he was digging at the
problem. Hitherto it had touched him on the intellectual side alone;
but now his imagination also was engaged, or rather enslaved; and as
he lay and tossed in the gross darkness of the night and the curtained
room, Mr. Enfield’s tale went by before his mind in a scroll of
lighted pictures. He would be aware of the great field of lamps of
a nocturnal city; then of the figure of a man walking swiftly; then
of a child running from the doctor’s; and then these met

Finish reason: length (cut off or not ended normally)

## Packet P16

Question: What does the door of the sinister building in the by-street lack, and what condition is it in?

Passages given with the question:

passage 1: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:004]
Two doors from one corner, on the left hand going east the line was
broken by the entry of a court; and just at that point a certain
sinister block of building thrust forward its gable on the street. It
was two storeys high; showed no window, nothing but a door on the lower
storey and a blind forehead of discoloured wall on the upper; and bore
in every feature, the marks of prolonged and sordid negligence. The
door, which was equipped with neither bell nor knocker, was blistered
and distained. Tramps slouched into the recess and struck matches on
the panels; children kept shop upon the steps; the schoolboy had tried
his knife on the mouldings; and for close on a generation, no one had
appeared to drive away these random visitors or to repair their
ravages.

passage 2: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:038]
Round the corner from the by-street, there was a square of ancient,
handsome houses, now for the most part decayed from their high estate
and let in flats and chambers to all sorts and conditions of men;
map-engravers, architects, shady lawyers and the agents of obscure
enterprises. One house, however, second from the corner, was still
occupied entire; and at the door of this, which wore a great air of
wealth and comfort, though it was now plunged in darkness except for
the fanlight, Mr. Utterson stopped and knocked. A well-dressed, elderly
servant opened the door.

passage 3: [pg43-chapters-1-5 | SEARCH FOR MR. HYDE | pg43-chapters-1-5:02:014]
From that time forward, Mr. Utterson began to haunt the door in the
by-street of shops. In the morning before office hours, at noon when
business was plenty and time scarce, at night under the face of the
fogged city moon, by all lights and at all hours of solitude or
concourse, the lawyer was to be found on his chosen post.

passage 4: [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:003]
It chanced on one of these rambles that their way led them down a
by-street in a busy quarter of London. The street was small and what is
called quiet, but it drove a thriving trade on the weekdays. The
inhabitants were all doing well, it seemed, and all emulously hoping to
do better still, and laying out the surplus of their gains in coquetry;
so that the shop fronts stood along that thoroughfare with an air of
invitation, like rows of smiling saleswomen. Even on Sunday, when it
veiled its more florid charms and lay comparatively empty of passage,
the street shone out in contrast to its dingy neighbourhood, like a fire
in a forest; and with its freshly painted shutters, well-polished
brasses, and general cleanliness and gaiety of note, instantly caught
and pleased the eye of the passenger.

Gold passage (present among the 4 passages): [pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:004]
Two doors from one corner, on the left hand going east the line was
broken by the entry of a court; and just at that point a certain
sinister block of building thrust forward its gable on the street. It
was two storeys high; showed no window, nothing but a door on the lower
storey and a blind forehead of discoloured wall on the upper; and bore
in every feature, the marks of prolonged and sordid negligence. The
door, which was equipped with neither bell nor knocker, was blistered
and distained. Tramps slouched into the recess and struck matches on
the panels; children kept shop upon the steps; the schoolboy had tried
his knife on the mouldings; and for close on a generation, no one had
appeared to drive away these random visitors or to repair their
ravages.

Reference answer note: It has neither bell nor knocker and is blistered and distained.

Answer:

[pg43-chapters-1-5 | STORY OF THE DOOR | pg43-chapters-1-5:01:004]
The door, which was equipped with neither bell nor knocker, was blistered and distained.

Finish reason: complete (stop)
