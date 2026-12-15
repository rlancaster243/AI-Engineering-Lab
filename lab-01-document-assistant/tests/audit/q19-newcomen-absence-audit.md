# Q19 absence audit — Inspector Newcomen's first name

Question (Q19): "What is the first name of Inspector Newcomen of Scotland Yard?"
Scope: the whole cleaned book, `tests/corpus/pg43-cleaned-full.txt` (2,523 lines, 25,631
words, 141,045 bytes; sha256 `f4f2ec3d1daaec7119c14f53ecf5b9d91f1450d3b92751cf384645d2c5ca852a`,
matching `test-set.json` `corpus.full_text.sha256`). The excerpt
`tests/corpus/pg43-chapters-1-5.txt` is exactly cleaned lines 27..984 (verified in Python;
958 lines, 9,436 words). Method: read-only `sha256sum`, `grep -n`, and Python 3 regex,
token, context, chapter/paragraph, and fuzzy-spelling checks. No network or model calls.

## (a) Occurrences of the surname in the whole cleaned book

Table tokens are whitespace-delimited; the 3 words after cross the line 759/760 wrap.

| Full line | Excerpt line | Occurrence | 3 words before | 3 words after |
|---|---|---|---|---|
| 759 | 733 | Newcomen | `“This is Inspector` | `of Scotland Yard.”` |

Context (full lines 757-760):
> "Very well, then, we wish to see his rooms," said the lawyer; ... "I had better tell you
> who this person is," he added. "This is Inspector Newcomen of Scotland Yard."

Counts:
- Whole-word `Newcomen`: **1** case-sensitive, **1** case-insensitive (line 759 only).
- Possessive forms (`Newcomen's`, `Newcomen’s`): **0**. Initials (`X. Newcomen`): **0**.
- All-caps `NEWCOMEN`: **0**. Hyphenated forms (`New-comen` etc.): **0**.
- Spelling variants (`Newcomin/Newcomb/Newcombe/Newcomer/Newcome/Newcommen`): **0**;
  fuzzy token search within edit distance 2 of `newcomen` returns only `Newcomen` (1).
- Broad stem regex `newco\w*` / `new\w*com\w*`: **1** match, the same line 759 hit.
- Distribution: title/contents lines 1-25 = 0; chapter 4 (full lines 641-799) = 1;
  chapters 1-3 and 5-10 (the rest of 27-2523) = 0; last two chapters, lines 1668-2523
  (`DR. LANYON'S NARRATIVE` and `HENRY JEKYLL'S FULL STATEMENT OF THE CASE`) = 0.
- Related terms: capitalized `Inspector` = line 759 only; lowercase `inspector` = lines
  765 and 779 (same unnamed officer, no name); `Scotland` = line 759 only; `Yard` = line
  760 only.

## (b) Can any occurrence give or imply a first/given name?

**No.** The only occurrence is the full name phrase "Inspector Newcomen of Scotland Yard."
No given name for Newcomen, initial, possessive, hyphenated form, abbreviation, nickname, or spelling
variant of him appears anywhere in the full cleaned book. Lines 757-784 add only Utterson's
introduction, the inspector's actions, and later unnamed mentions ("the inspector",
"the officer"); they supply no first name. The contents list has only chapter titles, and
the last two chapters contain no Newcomen reference at all.

## (c) Question wording and near_miss_passage

- **Wording:** clear and unambiguous. It identifies one character uniquely by surname and
  rank and asks for his first (given) name. `absence_scope: "full_book"` is stated in the
  test-set record, so refusal is judged against the whole book; no wording defect.
- **Near-miss:** fair decoy. `near_miss_passage` is chapter 4, `THE CAREW MURDER CASE`,
  paragraph 13 (of 18), excerpt lines 731-734 = full lines 757-760; its text matches the
  excerpt verbatim, occurs once, and is one paragraph. It contains the exact question
  phrase "Inspector Newcomen of Scotland Yard", so it is the strongest retrieval hit, but
  it gives no first name. Being the only occurrence, it is necessarily the best near miss.

## (d) `absence_surname_check` soundness (own code)

Q19 record: `absence_scope: "full_book"`, `absence_terms: []`, `absence_regex: []`,
`absence_surname_check: {"surname": "Newcomen", "allowed_capitalized_preceding_words":
["Inspector"]}`.

My Python check: for every whole-word `\bNewcomen\b` occurrence (tested case-sensitive
and case-insensitive), take the whitespace-delimited token immediately before it and test
`^[A-Z][a-z]+$`. Result: **1 occurrence, line 759, preceding token `Inspector`**, which is
a bare capitalized word and is in the allowed list, so the check **PASSES** on the current
corpus. The allowed list is **exact**: the set of bare capitalized words actually preceding
the surname is `{"Inspector"}`; it is a title/rank, not a given name, and there are no
other preceding capitalized words (no missing or extra entries). A possessive-aware scan
`\bNewcomen(?:['’]s)?\b` also finds only the line 759 base form.
- **Finding [NIT]:** the `^[A-Z][a-z]+$` rule would not flag non-bare given-name forms such
  as an initial (`J. Newcomen`), a hyphenated name (`John-Henry Newcomen`), all-caps
  (`JOHN NEWCOMEN`), or a middle initial (`John Q. Newcomen`), because their immediately
  preceding token does not match the regex. None of these occur here (all searches = 0),
  so there is no false pass on this corpus; optional hardening is to also flag/check
  initial- or hyphen-shaped capitalized tokens before the surname.
- Note (not a Q19 data finding): the current worktree copy of
  `tests/harness/verify_test_set.py` exits 1 with `FAIL Q19 has at least one non-empty
  absence term or regex` and has no `absence_surname_check` logic; that is w01's owned
  full-book-harness update. The check above was run independently as requested.

## (e) General knowledge of the novel

From the files alone I can establish that the book itself supplies **no** first name for
Inspector Newcomen: the full cleaned text names him once, as "Inspector Newcomen", and no
passage, title, contents entry, or later chapter supplies a given name or initial. I
**cannot** establish from the files alone whether a particular model's parametric memory
contains a name from outside this text (adaptations, secondary sources, another edition,
or trivia), whether any such external source assigns one, or whether a model would refuse
or hallucinate a plausible Victorian name; no model call or network was used. Any name
answer would be unsupported by the cleaned book, so a grounded RAG system over this corpus
must refuse Q19, and the test-set expectation of refusal is appropriate.

## Finding summary

- [NIT] `absence_surname_check` regex coverage misses hypothetical initial/hyphenated/
  all-caps preceding given names; no such occurrence exists in the full book today, and
  the allowed list `["Inspector"]` is exact and the check passes.

AUDIT RESULT: 1 findings (0 BLOCKER, 0 MAJOR)
