# WP-4c fresh question set: the sealed file and its hash

Work packet WP-4c step 1. The file `tests/test-set-fresh.json` is the fresh, sealed question set (30 answerable questions F01 to F30, test_set_id `lab01-fresh-1`). How it was written and how its isolation is shown: `tests/fresh/README.md`. Nobody scores it before WP-4c step 5.

SHA256 (tests/test-set-fresh.json): f38c932b1ecc72091a5849713e662a5e9a87016597e8e862110dfbc057df7465

The line above is read by `tests/harness/verify_test_set.py --fresh` (a CI step): it fails if the file's bytes do not hash to this value. Any later change to the file (a reworded question, a dropped question) changes the hash and must be recorded here as a deviation with the reason, before step 5. The sha256 of the two earlier sets: `tests/test-set.json` 5301e8f94a3aafebf290f481ad1364c8d4961c244b80bcdc98466b59f4e7e1d4; `tests/test-set-heldout.json` 9a44ae4f8191e51830bfe0a192208caa6bd8b548efca8a1a0bcabf1789198fad.

Count and selection: 30 questions, chapters 1 / 2 / 3 / 4 / 5 = 6 / 9 / 0 / 6 / 9; gold floor 20 words; none of the 46 gold paragraphs of Q01 to Q16 and H01 to H30 reused (DEV-29). One of the 30 was reworded after its audit (F11).
