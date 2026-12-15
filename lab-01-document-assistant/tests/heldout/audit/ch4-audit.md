# Audit of chapter 4 held-out questions (H19–H24)

Corpus: `corpus/pg43-chapters-1-5.txt`, paragraph numbering via `paras.py`.
Verdicts are based on the four tests in `RULES.md`: FULL ANSWER, UNIQUE, SELF-CONTAINED, FAIR.

| id | verdict | one-line reason |
|---|---|---|
| H19 | OK | P1 gives the whole lane scene (white-haired gentleman, small man recognized as Hyde, heavy cane, rage, clubbing, ape-like trampling, shattered bones, maid fainting); no other paragraph narrates it. |
| H20 | OK | P3 gives the complete response (the quoted refusal, request to wait while dressing, breakfast, drive to the police station, nod in the cell); P2 only supplies the envelope and P4 is the later identification. |
| H21 | OK | P10 uniquely describes the changing fog over Soho during the cab ride (first fog, chocolate-coloured pall, shifting twilight hues, nightmare district). |
| H22 | OK | P11 uniquely lists what the lifted fog reveals at Hyde's address (dingy street, gin palace, eating house, penny-numbers shop, ragged children, women with keys); it then settles "as brown as umber." |
| H23 | OK | P16 uniquely gives the ransacked rooms' contents, the green cheque-book butt, the other half of the stick, and the bank balance; all are supported by the paragraph. |
| H24 | OK | P18 gives both parts: the reasons a handbill/description could not be circulated and the single point of agreement ("the haunting sense of unexpressed deformity"). |

## H19

- **Gold paragraph:** CH4 P1, lines 617–652.
- **FULL ANSWER:** Yes. P1 contains every element of the note: "an aged beautiful gentleman with white hair"; "another and very small gentleman"; "she was surprised to recognise in him a certain Mr. Hyde"; "He had in his hand a heavy cane"; "all of a sudden he broke out in a great flame of anger"; "clubbed him to the earth"; "with ape-like fury, he was trampling his victim under foot and hailing down a storm of blows, under which the bones were audibly shattered"; "the maid fainted." The note is a faithful summary.
- **UNIQUE:** No other paragraph answers the event. `paras.py search maid` finds P1, P5, P8, P18. P5 only says the officer "briefly narrated what the maid had seen, and showed the broken stick" (no content); P8 only adds "Particularly small and particularly wicked-looking, is what the maid calls him"; P18 uses the maid only for Hyde's few acquaintances. P2 describes the aftermath in the lane, not what she saw from her window. P1 is the sole narrative of the sight.
- **SELF-CONTAINED:** The question names the maid, the lane, the night, and Sir Danvers Carew; it does not point to "the passage" or a paragraph number. A reader of the novel can answer.
- **FAIR:** A real open Wh-question, not yes/no and not a request to quote; wording only shares short phrases ("maid servant", "lane", "window") with P1, not a long verbatim copy.
- **Verdict:** OK.

## H20

- **Gold paragraph:** CH4 P3, lines 665–671.
- **FULL ANSWER:** Yes. P3: "This was brought to the lawyer the next morning, before he was out of bed; and he had no sooner seen it and been told the circumstances, than he shot out a solemn lip. 'I shall say nothing till I have seen the body,' said he; 'this may be very serious. Have the kindness to wait while I dress.' And with the same grave countenance he hurried through his breakfast and drove to the police station, whither the body had been carried. As soon as he came into the cell, he nodded." The note's "calling the matter very serious" is a fair paraphrase of "this may be very serious"; everything else is directly stated.
- **UNIQUE:** `paras.py search "name and address"` finds only P2, which identifies the envelope ("bore the name and address of Mr. Utterson") but contains no response. `police station` and `cell` occur in P3 only. P4 ("Yes ... I recognise him ... Sir Danvers Carew") is the later identification after the body is viewed, not an alternative answer to the response to the morning delivery. P3 is the unique answer paragraph.
- **SELF-CONTAINED:** The question states the time (morning after the Carew murder), the object (the envelope bearing Utterson's name and address), and the condition (still in bed), all from the book's plot; no hidden passage reference.
- **FAIR:** Real "How did ... respond?" question, not yes/no or quote-request. The setup paraphrases P2–P3 but does not copy a long run of the paragraph: only the short phrase "name and address" and the reworded idea "before he was out of bed" / "still in bed."
- **Verdict:** OK.

## H21

- **Gold paragraph:** CH4 P10, lines 695–711.
- **FULL ANSWER:** Yes. P10: "the first fog of the season. A great chocolate-coloured pall lowered over heaven, but the wind was continually charging and routing these embattled vapours; so that as the cab crawled from street to street, Mr. Utterson beheld a marvelous number of degrees and hues of twilight; for here it would be dark like the back-end of evening; and there would be a glow of a rich, lurid brown, like the light of some strange conflagration; and here, for a moment, the fog would be quite broken up, and a haggard shaft of daylight would glance in between the swirling wreaths. The dismal quarter of Soho seen under these changing glimpses ... seemed, in the lawyer's eyes, like a district of some city in a nightmare." Every element of the note is present.
- **UNIQUE:** `paras.py search fog` returns CH2 P14 (unrelated "fogged city moon"), CH4 P1 ("a fog rolled over the city in the small hours"), CH4 P10, CH4 P11, CH5 P1 (foggy cupola), CH5 P22 (fog above the drowned city). P1 gives only the fact of fog on the night of the murder; P11 gives the fog lifting and settling at the destination, which is H22's scene, not the en-route appearance of the fog over Soho; CH5 passages are unrelated settings. P10 is the sole paragraph answering H21.
- **SELF-CONTAINED:** Names the fog, Soho, Utterson, the cab ride, and the morning after the murder; no deictic reference to a passage or paragraph.
- **FAIR:** Open descriptive question, not yes/no or quote-request; wording ("What does the fog look like...", "rides in a cab") is not copied lengthily from P10.
- **Verdict:** OK.

## H22

- **Gold paragraph:** CH4 P11, lines 713–721.
- **FULL ANSWER:** Yes. P11: "As the cab drew up before the address indicated, the fog lifted a little and showed him a dingy street, a gin palace, a low French eating house, a shop for the retail of penny numbers and twopenny salads, many ragged children huddled in the doorways, and many women of many different nationalities passing out, key in hand, to have a morning glass; and the next moment the fog settled down again upon that part, as brown as umber, and cut him off from his blackguardly surroundings." The note reproduces every item and the closing "as brown as umber."
- **UNIQUE:** `paras.py search dingy` finds CH1 P3 (Jekyll's street "shone out in contrast to its dingy neighbourhood"), CH4 P11, and CH5 P1 (Jekyll's "dingy, windowless structure"), so only P11 is at Hyde's address. `penny`, `twopenny`, and `umber` (in the relevant sense) occur only in P11; the earlier P10 Soho passage (H21) gives "muddy ways, and slatternly passengers, and its lamps" under the fog during the ride, but not the street/people revealed when the cab draws up, and it lacks the specific list. P11 is the unique answer.
- **SELF-CONTAINED:** The question names the stopping cab, Hyde's address, the brief lifting of the fog, and what Utterson sees; no reference to a passage or paragraph number.
- **FAIR:** Real open Wh-question, not yes/no or a request to quote; the wording rephrases P11 rather than copying a long verbatim run.
- **Verdict:** OK.

## H23

- **Gold paragraph:** CH4 P16, lines 743–758.
- **FULL ANSWER:** Yes. P16: "Mr. Hyde had only used a couple of rooms; but these were furnished with luxury and good taste"; "the rooms bore every mark of having been recently and hurriedly ransacked; clothes lay about the floor, with their pockets inside out; lock-fast drawers stood open; and on the hearth there lay a pile of grey ashes, as though many papers had been burned." Then "the inspector disinterred the butt end of a green cheque book, which had resisted the action of the fire; the other half of the stick was found behind the door"; and "A visit to the bank, where several thousand pounds were found to be lying to the murderer's credit, completed his gratification." The note's "two ... rooms" matches "a couple of rooms"; "a heap of grey ashes where papers were burned" compresses "a pile of grey ashes, as though many papers had been burned" (the text itself later has the officer say Hyde "burned the cheque book", P17). The bank clause is not part of the room search, but the note presents it as a separate "visit to the bank", which is exactly what P16 says, so the note is not incorrect.
- **UNIQUE:** `paras.py search ransacked`, `ashes`, and `cheque book` find P16 only, except that P17 comments on the same stick and cheque book ("He must have lost his head, or he never would have left the stick or, above all, burned the cheque book"). P17 is the inspector's inference, not another account of what was found; P2 mentions the broken stick's two halves but not the search. P16 is the unique answer.
- **SELF-CONTAINED:** The question names Utterson, Inspector Newcomen, and Hyde's rooms; a reader of chapter 4 knows Newcomen from P13 and the search context. No reference to a passage or paragraph.
- **FAIR:** Real open Wh-question, not yes/no or quote-request; the wording shares only "Mr. Utterson", "Inspector Newcomen", and "rooms" with the paragraph, not a long verbatim run.
- **Verdict:** OK.

## H24

- **Gold paragraph:** CH4 P18, lines 766–772.
- **FULL ANSWER:** Yes, both parts. First part (why circulating a description was difficult): P18 gives "Mr. Hyde had numbered few familiars—even the master of the servant maid had only seen him twice; his family could nowhere be traced; he had never been photographed; and the few who could describe him differed widely, as common observers will." Second part (the only point of agreement): "Only on one point were they agreed; and that was the haunting sense of unexpressed deformity with which the fugitive impressed his beholders." The note matches all of these elements.
- **UNIQUE:** `paras.py search photographed` and `familiars` find only P18; `handbills` finds only P17, which introduces the difficulty ("get out the handbills") but gives no reason and no point of agreement. CH1 P22 ("He is not easy to describe ... He must be deformed somewhere; he gives a strong feeling of deformity, although I couldn't specify the point") and CH2 P37 ("he gave an impression of deformity without any nameable malformation") are single observers' impressions/descriptions, not an account of the reasons a description could not be circulated nor the consensus of "the few who could describe him." They are echoes, not alternative answers; P18 is unique.
- **SELF-CONTAINED:** The question states both asks (difficulty circulating a description; the only agreed point) and names Hyde; it contains no passage/paragraph reference and can be answered by a reader of the novel.
- **FAIR:** A genuine two-part question, not yes/no and not a request to quote; its wording ("the only point on which those who had seen him agreed") paraphrases P18's "Only on one point were they agreed" without copying a long run of the paragraph.
- **Verdict:** OK.
