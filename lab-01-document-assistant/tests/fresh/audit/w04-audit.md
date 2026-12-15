# Audit of fresh-set questions (WP-4c, step 1)

| id | verdict | one-line reason |
|---|---|---|
| w04-1 | OK | CH4 P2 gives the sealed, stamped envelope bearing Mr. Utterson's name and address; no other paragraph describes papers found on the victim. |
| w04-2 | OK | CH4 P5 contains the officer's entire immediate reaction (exclamation, "professional ambition," "deal of noise," offer of help, maid's account, broken stick). |
| w04-3 | OK | CH4 P13 contains both "I had better tell you who this person is" and "Inspector Newcomen of Scotland Yard"; that name is unique in the excerpt. |
| w04-4 | OK | CH4 P14 supplies the flash of odious joy and "he is in trouble! What has he done?"; no other paragraph describes her reaction. |
| w04-5 | OK | CH4 P15 contains "He don't seem a very popular character"; the phrase occurs nowhere else. |
| w04-6 | OK | CH4 P17 names both acts ("left the stick," "burned the cheque book") and the "lost his head" inference; CH4 P16 only narrates the discovery of the evidence. |

## w04-1 — OK

**Gold:** CH4 P2, lines 654-663:
> "A purse and gold watch were found upon the victim: but no cards or papers, except a sealed and stamped envelope, which he had been probably carrying to the post, and which bore the name and address of Mr. Utterson."

**Full answer:** Both parts are answered: the only paper item is a "sealed and stamped envelope"; it "bore the name and address of Mr. Utterson." The note's statement that it was probably on its way to the post is also in the paragraph ("probably carrying to the post").

**Unique:** `paras.py search envelope` returns only CH2 P1 ("a document endorsed on the envelope as Dr. Jekyll's Will"), CH4 P2 (the gold), and CH5 P12 ("Have you the envelope?" / "I burned it"), none of which concern papers on Carew's body. `search sealed stamped`, `search purse watch`, and `search "name and address"` return only CH4 P2. No other paragraph answers it.

**Self-contained:** Yes; names Carew and the purse/watch without referring to a passage or paragraph numbers.

**Fair:** Real content question with two explicit parts; not yes/no, not a request to quote, not copied verbatim.

## w04-2 — OK

**Gold:** CH4 P5, lines 676-680:
> "'Good God, sir,' exclaimed the officer, 'is it possible?' And the next moment his eye lighted up with professional ambition. 'This will make a deal of noise,' he said. 'And perhaps you can help us to the man.' And he briefly narrated what the maid had seen, and showed the broken stick."

**Full answer:** The paragraph contains every element in the note: the exclamation, the "professional ambition," the "deal of noise" remark, the request for help ("perhaps you can help us to the man"), the maid's account, and the broken stick. The identification immediately before it is in P4 ("this is Sir Danvers Carew").

**Unique:** `search officer` gives CH4 P5 (the gold), P8 (the officer answering about Hyde's stature), P10 ("law's officers," generic), and P16 ("the officer declared himself delighted" after finding the evidence). Only P5 describes his reaction immediately after the identification. `search "Good God"` gives only CH2 P27 (Utterson's thought) and CH4 P5. No duplicate answer.

**Self-contained:** Yes; names Utterson and Carew and the event. No passage/paragraph reference.

**Fair:** Genuine question about a reaction; not yes/no, not a quote request, not copied from the paragraph.

## w04-3 — OK

**Gold:** CH4 P13, lines 731-734:
> "'Very well, then, we wish to see his rooms,' said the lawyer; and when the woman began to declare it was impossible, 'I had better tell you who this person is,' he added. 'This is Inspector Newcomen of Scotland Yard.'"

**Full answer:** Utterson tells her "I had better tell you who this person is" and identifies his companion: "This is Inspector Newcomen of Scotland Yard." Both the note's clauses are directly supported, and P13 itself records her objection ("began to declare it was impossible").

**Unique:** `search Newcomen` and `search "Scotland Yard"` return only CH4 P13. `search "this person is"` likewise returns only P13. No other paragraph gives this identification.

**Self-contained:** Yes; "the old woman at Mr. Hyde's house" identifies the scene without referencing the passage.

**Fair:** Real dialogue question; not yes/no, not a request to quote, and much shorter than the paragraph.

## w04-4 — OK

**Gold:** CH4 P14, lines 736-737:
> "A flash of odious joy appeared upon the woman's face. 'Ah!' said she, 'he is in trouble! What has he done?'"

**Full answer:** The note is supported by the paragraph: "A flash of odious joy appeared upon the woman's face," then "he is in trouble! What has he done?" The note's "eagerly" is a fair rendering of the instant exclamation, and both components (trouble, what he has done) are in the text.

**Unique:** `search "odious joy"` and `search "in trouble"` return only CH4 P14. The old woman appears elsewhere only in CH4 P12 (opening the door, saying Hyde is out) and CH4 P16 ("but for the old woman remained otherwise empty"), neither of which describes this reaction.

**Self-contained:** Yes; the question states the reveal (companion from Scotland Yard) and asks about the reaction.

**Fair:** Real question about character reaction; not yes/no, not a quote request, not a long verbatim copy.

## w04-5 — OK

**Gold:** CH4 P15, lines 739-741:
> "Mr. Utterson and the inspector exchanged glances. 'He don't seem a very popular character,' observed the latter. 'And now, my good woman, just let me and this gentleman have a look about us.'"

**Full answer:** The remark about Hyde is present verbatim: "He don't seem a very popular character." The note's addition that he asks to look about the house is also present: "just let me and this gentleman have a look about us."

**Unique:** `search "popular character"` and `search popular` return only CH4 P15. `search "look about"` also returns only P15.

**Self-contained:** Yes; names Newcomen and Hyde and the scene; the phrase "after the old woman's reaction" is plot context, not a reference to the passage or paragraph numbers.

**Fair:** Real dialogue-content question; not yes/no, not a request to quote, and not copied at length from the paragraph.

## w04-6 — OK

**Gold:** CH4 P17, lines 760-764:
> "'You may depend upon it, sir,' he told Mr. Utterson: 'I have him in my hand. He must have lost his head, or he never would have left the stick or, above all, burned the cheque book. Why, money's life to the man. We have nothing to do but wait for him at the bank, and get out the handbills.'"

**Full answer:** Both acts are stated: (1) "left the stick" and (2) "burned the cheque book," with the explicit inference "He must have lost his head"; the note's quotation "money's life to the man" is also in the paragraph.

**Unique:** `search "lost his head"` returns only CH4 P17; `search "cheque book"` returns CH4 P16 and P17. P16 only narrates the search of the rooms ("the inspector disinterred the butt end of a green cheque book ... the other half of the stick was found behind the door; and as this clinched his suspicions, the officer declared himself delighted"), without stating Hyde's "lost his head" reasoning or that he left/burned them as Newcomen's conclusion. Thus P16 corroborates the evidence but does not answer the question equally well; the answer is P17 alone.

**Self-contained:** Yes; attributes the view to Inspector Newcomen and asks for the two acts, with no passage/paragraph reference.

**Fair:** Two-part content question; not yes/no, not a request to quote, and the wording is not a long verbatim copy (only the short phrase "lost his head" overlaps).
