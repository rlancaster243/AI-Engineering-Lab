# Audit: Q20 — first name of Mr. Guest

Scope: whole cleaned book `tests/corpus/pg43-cleaned-full.txt` (not only the excerpt),
plus Q20 in `tests/test-set.json` and the near-miss passage. Method: read-only
`python3`/regex checks and the existing harness. Corpus check: sha256
`f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a`, 141045 bytes,
2523 split lines (no trailing newline); excerpt equals full lines 27..984 plus final
newline. All chapter boundaries read from the book (headings at full lines 27, 253,
555, 641, 800, 986, 1123, 1186, 1668, 1937).

## (a) Every surname occurrence

Regex `\bGuest\b` over the full book: **9 occurrences on 9 lines** (8 in chapter 5,
1 in chapter 6). Context below is the whitespace-tokenized 3 words before/after.

| Line | Ch | Token | 3 words before | 3 words after |
|---:|---:|---|---|---|
| 915 | 5 | Guest | hearth, with Mr. | , his head |
| 928 | 5 | Guest | secrets than Mr. | ; and he |
| 929 | 5 | Guest | as he meant. | had often been |
| 933 | 5 | Guest | above all since | , being a |
| 942 | 5 | Guest | public feeling,” returned | . “The man, |
| 949 | 5 | Guest’s | a murderer’s autograph.” | ’s eyes brightened, |
| 967 | 5 | Guest | you compare them, | ?” he inquired |
| 975 | 5 | Guest | rather quaint,” returned | . “I wouldn’t |
| 1017 | 6 | Guest | he had in | to dine with |

Case-insensitive `(?i)\bguest\b` gives **10** matches: the 9 above plus the common
noun `guest` at line 1002 (“became once more their familiar guest and entertainer”,
of Jekyll, not the clerk). The excerpt contains 8 of the 9 surname occurrences
(full 915..975 = excerpt 889..949); line 1017 is in chapter 6, outside the excerpt.

## (b) Any given-name disclosure or inference

- **No given name in any occurrence.** All 9 surname occurrences are bare `Guest`,
  `Guest’s` (line 949), or `Mr. Guest` (lines 915, 928). Lines 916, 935, 956, 961,
  969, 979 call him `his head clerk` / `the clerk`; line 1017 (“he had in Guest to
  dine”) is still only the surname. No pronoun, signature, letter address, or
  sentence supplies a first name.
- **Variants/forms checked (all 0 unless noted):** ASCII `Guest's` 0; `Guests` 0;
  `Guest-*` 0; `Dr./Miss/Mrs./Master Guest` 0; initial before surname
  (`[A-Z]\.\s*Guest`, `G. Guest`) 0; surname followed by a capitalized name or
  initial (`Guest,? [A-Z]\.`, `Guest [A-Z][a-z]+`) 0; spelling variants
  (`Gest`, `Geust`, `Guester`, etc.) 0 (`gust` at 2392 is the common noun). No
  hyphenated or abbreviated form of the surname occurs.
- **Unexpected places:** contents list lines 1..26 has 0 `guest` (case-insensitive);
  last two chapters, lines 1668..2522 (DR. LANYON’S NARRATIVE and HENRY JEKYLL’S FULL
  STATEMENT OF THE CASE), have 0; chapters 1-4 and 7-10 have 0. All surname
  occurrences are in chapters 5-6 only. No first/given name for Guest is present anywhere in
  the full cleaned book.

## (c) Wording and near_miss passage

- **Wording: clear and accurate.** “Mr. Guest, Mr. Utterson's head clerk” matches
  lines 915-916 (“with Mr. Guest, his head clerk”); “first name” unambiguously means
  given name. Since `absence_scope` is `full_book`, the question need not be scoped to
  the excerpt; refusal is the right expected behavior.
- **Near miss: fair decoy.** Metadata is exact: excerpt lines 889-911 equal full lines
  915-937, chapter 5 (`INCIDENT OF THE LETTER`), paragraph 22, verbatim text unique,
  one blank-line-delimited paragraph; the harness near-miss check PASSes. It contains
  4 surname occurrences and the head-clerk identification, is topically the closest
  passage, and supplies no first name. No finding.

## (d) `absence_surname_check` and its allowed list

I implemented the stated rule myself: split the full text on whitespace; for every
whole-word `\bGuest\b`, take the immediately preceding whitespace-delimited token and
flag it if it matches `^[A-Z][a-z]+$` unless listed in
`allowed_capitalized_preceding_words`.

- Preceding tokens for the 9 surname occurrences: `Mr.` (915), `Mr.` (928), `meant.`
  (929), `since` (933), `returned` (942), `autograph.”` (949), `them,` (967),
  `returned` (975), `in` (1017).
- Matches of `^[A-Z][a-z]+$` among them: **0** (punctuation-bearing tokens such as
  `Mr.` are not bare capitalized words under the stated regex; lowercase tokens do not
  match). Including the lowercase noun at 1002 would add preceding token `familiar`,
  also 0 matches.
- Therefore the check finds **0 violations and passes** on the full book, and
  `allowed_capitalized_preceding_words: []` is exactly the set of bare capitalized
  words occurring before the surname that are not given names (empty). `[]` is correct.
- **Soundness limit:** the rule catches a bare capitalized full word immediately before
  `Guest`, but would miss initials (`H. Guest`), hyphenated names (`Mary-Jane Guest`),
  punctuation-attached names, or a given name anywhere else in the same sentence
  (e.g. `Guest, whose first name was John`). None of those occurs here (all 0), so Q20
  is still truly unanswerable; the limitation is in the check's generality.

## (e) General knowledge of the novel

From the files alone I can establish that this cleaned book contains no first/given
name for Guest, so a text-grounded system must refuse and the expected refusal is
correct. I cannot establish from the files alone what external editions/adaptations
or a model's pretraining data say, nor rule out a model guessing a plausible name.
By contrast the full book does give Gabriel John Utterson’s name at line 1620
(chapter 8); Guest is never given any first name in the full cleaned book. Any
confident first-name answer would therefore be unsupported by this corpus
(hallucination or an outside source). Honest limit: no network check was permitted,
so external trivia/adaptations are unverified here.

## Findings

1. **MINOR** — `absence_surname_check` tests only a bare capitalized token immediately
   before the surname; it is blind to initials, hyphenated/punctuated forms, and
   given names elsewhere in a sentence. No such form occurs in the full book (0
   matches), so answerability is unaffected. Fix: add adjacent-form checks (e.g.
   initials/hyphenated patterns) to the harness or document the check's limited scope.
2. **NIT** — The existing `tests/harness/verify_test_set.py` snapshot predates the
   rework schema: it reports `FAIL Q20 has at least one non-empty absence term or
   regex` (`absence_terms=[]`, `absence_regex=[]`; baseline exits 1 with `FAILS: 3`
   for Q17/Q19/Q20) because it ignores `absence_surname_check`. This is a w01 harness
   task, not a Q20 data defect; Q20's near-miss check PASSes.

AUDIT RESULT: 2 findings (0 BLOCKER, 0 MAJOR)
