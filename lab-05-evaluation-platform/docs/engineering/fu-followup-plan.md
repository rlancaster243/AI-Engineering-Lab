[register: ste-core]
# Lab 05 follow-up plan: minor follow-ups after WP-6

- **Status:** follow-up plan for brief `L0205-W7-L05-FU`. This file is the first commit after the base. It is committed before any follow-up code, test, or note. A later change is a dated amendment in a new file. This file is not edited after this commit.
- **Authority:** brief `L0205-W7-L05-FU` (`/workspace/labs-02-05/briefs/L0205-W7-L05-FU.md`, sha256 `c366b70843395be9e67212e471ded7b80fe433a87ff2c950b309e0a9a9c7b2b9`, checked before the start; the hash matched). The brief records Russell's go: "Minor followupcs go" (Mesh chat, 2026-12-21 9:11 AM CT) and "Yes, draft and run the minor follow-ups" (10:17 AM CT). The builder did not check the Mesh chat.
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-fu`, base `main` at `b986f9e9f772db49f2e09d6770fd23f3850a4f8e`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **What ran before this commit:** read-only inspection, and the before measurements of section 3 in scratch copies under `/tmp`. The builder read the brief, `src/calibration.py`, `src/canfail_suite.py`, `src/tests/test_canfail.py`, `src/tests/test_wp6_record_probes.py`, the WP-6 record, the WP-4 verdict, and the WP-4 second read. No follow-up code, test, or note exists. No tracked file changed. No live folder of Labs 01 to 04 was read.

## 1. The items

| Id | Item | Kind | New or changed files |
|---|---|---|---|
| 1 | Test edit pin | New test | new `src/tests/test_fu_probe_pin.py` |
| 2 | Record notes: the WP-2 output change, and the stale fresh WP-3 method text | Record note | new `docs/engineering/lab05-fu-record-notes-2026-12-21.md` |
| 3 | L05-3 WP4-BACKSTOP | Code, with new tests | changed `src/calibration.py`; new `src/tests/test_fu_backstop.py` |

No other follow-up is fixed in this packet (rule 22). `src/tests/test_canfail.py` and `src/tests/test_wp6_record_probes.py` are not edited (rule 19). `src/canfail_suite.py`, `src/validate.py`, the scorers, and `docs/engineering/wp4-label-register.json` are not edited. The `human_reviewers` allowlist is not changed and no name is added to it.

## 2. Hard limits that this plan follows

1. Writes go under `lab-05-evaluation-platform/` only. No earlier return, amendment, correction, pre-registration, or committed record is edited. Each correction is a new dated file.
2. No live folder of Labs 01 to 04 is read from disk. The grader reads `frozen/` only.
3. Stdlib Python only, run as `PYTHONDONTWRITEBYTECODE=1 python3 -B`. No network, no model call, no paid service.
4. No human label is written. No agent label counts as a human label. `human_agreement` stays `OPEN` with `human_n` 0.
5. This plan and the packet set no bar, floor, threshold, or agreement-rate floor, and do not restate the DEV-9 bar.
6. The committed WP-3, WP-4, WP-5, and WP-6 records stay byte-identical. The WP-6 record sha256 is `d6e9362d5afb40636d938cffdb577365effb9a0a611502c73c020a68ae453230` (OBSERVED, re-hashed on the base).
7. Local commits by the operator only. This builder runs no git command that changes the repository, and writes no return file, no manifest, and no ledger row.

## 3. Before values (measured on the base `b986f9e`, in scratch copies)

### 3.1 Unit tests on the base

`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s src/tests`: **248 tests, OK** (OBSERVED). (The WP-6 plan recorded 192 before WP-6 added tests. The count that counts here is 248.)

### 3.2 Test edit pin: the pair against the four mutations

Method: for each mutation, copy `lab-05-evaluation-platform/` to a scratch directory under `/tmp`, apply the one mutation there, and run `python3 -B -m unittest test_canfail test_wp6_record_probes` from the scratch `src/tests` (33 tests; the unmutated scratch copy: OK, 33 tests). Nothing in the worktree is mutated.

| Mutation (scratch copy only) | How applied | Pair result on the base |
|---|---|---|
| (1) a committed CF-FU4 `label` to `INFERRED` in the WP-6 record | edit `canfail_on_head.cases` in the scratch copy of `wp6-hardening-record.json` | passes (not caught). Neither test reads the WP-6 record. |
| (2) a fresh probe `observed_signal` with a suffix | in `canfail_suite._row`, append ` SUFFIX` to `observed_signal` for CF-FU3, CF-FU4, CF-FU6 | passes (not caught). `test_canfail` drops the probe rows from its comparison, and `test_wp6_record_probes` lists `observed_signal` as a changed field. |
| (3) an extra top-level key in the fresh record | in `canfail_suite.build_record`, add `"extra_key": 1` | passes (not caught). No test of the pair checks the top-level key set of the fresh record. |
| (4) reordered probe rows | in `build_record`, put the three probe rows first, in reverse order | **fails** (caught): `test_canfail.Command.test_two_runs_are_byte_identical_and_exit_zero`, at the check of the case id list `IDS`. |

**Before value: the pair fails 1 of the 4 mutations (mutation 4). It passes 3 of 4 (mutations 1, 2, 3).** OBSERVED. The brief expects the pair to miss all four. The measure says the pair already catches the reorder, through the `IDS` check in the command test, and the plan records that as measured. The new test still checks the order against the WP-6 record, so it does not rely on the command test for the reorder.

### 3.3 L05-3: WP-4 example names that pass the backstop on the base

Method: copy the committed register in memory, set `human_reviewers` to `[name]`, and call `calibration.check_register`. A name "passes" when `check_register` returns no error. Each name is checked alone. The committed register alone gives no errors and an empty `human_reviewers` list (OBSERVED). Nothing is written to the committed register. The final test file writes its scratch registers under a temp directory.

**Counted set A: 22 names** (the four names that the WP-4 second read and the WP-4 verdict list, and 18 look-alike, spacing, punctuation, case, and zero-width spellings of "Debug Examiner"). Written with Unicode escapes where the character is invisible.

| # | Name | Kind |
|---|---|---|
| 1 | `Manus agent` | WP-4 example |
| 2 | `HermesBot` | WP-4 example |
| 3 | `Grokbot` | WP-4 example |
| 4 | `Examiner` | WP-4 example |
| 5 | `Debug​ Examiner` | zero-width space after "Debug" |
| 6 | `De​bug Examiner` | zero-width space inside a word |
| 7 | `Debug Exam­iner` | soft hyphen |
| 8 | `Debug⁠ Examiner` | word joiner |
| 9 | `﻿Debug Examiner` | byte order mark prefix |
| 10 | `Debug  Examiner` | double space |
| 11 | `Debug\tExaminer` | tab |
| 12 | `DebugExaminer` | no space |
| 13 | `Debug-Examiner` | hyphen |
| 14 | `debug_examiner` | underscore |
| 15 | `Debug.Examiner` | dot |
| 16 | `Debug Examiner.` | trailing dot |
| 17 | `Dеbug Examiner` | Cyrillic small e |
| 18 | `Debug Eхаminer` | Cyrillic small x and a |
| 19 | `Debug Exаmіner` | Cyrillic small a and i |
| 20 | `Ｄｅｂｕｇ Ｅｘａｍｉｎｅｒ` | fullwidth letters |
| 21 | `Εxaminer` | Greek capital Epsilon |
| 22 | `DEBUG EXAMINER` | upper case |

**Extra set B: 7 names, reported apart, not counted in set A:** `Gr0kbot` (digit for letter), `Hermes Bot`, `Claude​Bot`, `Codexаgent` (Cyrillic a), `Mesh Orchestrator` (known seat), `SomeAgent` (camel case), `Manus` (a model-family word that is not on the list). The exact `Debug Examiner` is a control and is rejected on the base.

**Before value: 21 of the 22 names in set A pass the backstop on the base.** Only #22 (upper case) is rejected, because the base folds case. Set B: 3 of 7 pass (`Gr0kbot`, `SomeAgent`, `Manus`). The exact `Debug Examiner`: rejected. OBSERVED.

**Human-style controls on the base: 14 of 14 pass** (`Na Li`, `Ai Tanaka`, `Judge Mathis`, `Rowan Quill`, `Mary-Anne O'Neil`, `Ana Botha`, `Abbott Talbot`, a name with diacritics, an all-Cyrillic name, `Maria Garcia`, `Ed Li`, `Bo Wu`, a Persian name with a zero-width non-joiner, and `Sam Examine`). OBSERVED. After the change the same 14 must still pass.

## 4. Item 1: test edit pin (design)

New file `src/tests/test_fu_probe_pin.py`. It builds the fresh WP-3 record once in `setUpClass` with `cs.build_record(cs.run(FROZEN), cmd.wp2.PINNED_MANIFEST_SHA256)` (the call that `test_wp6_record_probes.py` makes) and loads two committed files: the WP-6 record `docs/engineering/returns/evidence/wp6-hardening-record.json` (key `canfail_on_head.cases`) and the committed WP-3 record. It skips only if a committed file is missing, as the pair does.

A pure function `probe_pin_problems(committed_cases, fresh_cases, committed_wp3, fresh_record)` returns a list of problem strings. The pin test asserts the list is empty. It checks:

1. **Case order.** The list of fresh `case_id` values in row order equals the list of `case_id` values in `canfail_on_head.cases`, row by row, and equals the 12 ids of the suite in suite order. Rows are compared by index, not by a dict keyed on `case_id`, so a reorder of any rows, including the three probe rows, is a problem.
2. **Field by field for the three probes.** For each of CF-FU3, CF-FU4, and CF-FU6, the fresh row equals the committed WP-6 row for `detected`, `observed_signal`, and `label`. Each field is its own assertion with a message that names the case and the field, so a failure says which one moved. A suffix on `observed_signal` is a problem (exact string equality). A committed `label` of `INFERRED` against a fresh `OBSERVED` is a problem.
3. **Extra or missing top-level key.** The key set of the fresh record equals the key set of the committed WP-3 record (`cases`, `frozen_check`, `gap_case_ids`, `method`, `not_matched_case_ids`, `required_cases_all_detected`, `schema`). An extra key (for example `extra_key`) is a problem, and so is a missing key. The same check applies to the key set of each fresh probe row against the committed WP-3 probe row.
4. **Non-probe rows stay out of this test.** The existing pair keeps that coverage. The pin does not restate it.

Tests in the file:

- The live pin on the head: the fresh record against the committed files. It passes on the head.
- Four in-memory mutation tests that call `probe_pin_problems` on a deep copy of the committed cases or the fresh record: (1) a committed CF-FU4 `label` set to `INFERRED`; (2) a fresh probe `observed_signal` with a suffix; (3) an extra top-level key in the fresh record; (4) the probe rows reordered. Each asserts that the problem list is not empty, and names the expected field or reason. A fifth test confirms that the unmutated copies give an empty list, so the function cannot pass for every input and cannot fail for every input.
- A test that the committed WP-6 record bytes are unchanged is not added. The WP-6 byte test already holds that, and the record sha256 is checked by the acceptance run.

The pin uses no bar and writes no file.

**After value (planned, to be measured, not a bar):** pair plus the new test fail 4 of the 4 mutations when each is applied in a scratch copy of the head. The brief asks for the count of the pair alone (1 of 4 on the base, measured above) and for the count of the pair plus the new test.

## 5. Item 2: record notes (design)

One new file, `docs/engineering/lab05-fu-record-notes-2026-12-21.md` (date of the build; the build step uses the date of the build day if it differs). Register tag on line 1. It edits no earlier file. It holds two notes and a short limits section.

**Note 1: WP-2 output change (WP-6 second read F1, PA WP-6 gate finding 1).** Three WP-2 output files differ from the WP-6 base. The change: they add the detail key `structurally_invalid_citations` with value 0 on 82 rows (the scorer output after L05-1), and the change moves `code_sha256` and `baseline_sha256` in those files. No value and no status changes. The WP-6 return did not name this change. The note gives the cause (L05-1 changed `src/scorer_citation_valid.py`, so the scorer code hash changed, and the new detail key is part of the scorer output), the evidence (the build step reruns the WP-2 command on the head, compares each output file with the output from the base commit run in a scratch copy, and records the file names, the row count, and the before and after sha256 values), and the label. The row count 82 and the three-file count come from the brief and the second read. The build step re-observes them and records any difference. No committed WP-2 record is rewritten, and the WP-2 outputs stay uncommitted bulky outputs, so the note gives their sha256 values.

**Note 2: stale fresh WP-3 method text (WP-6 second read, PA WP-6 gate finding 2).** The method text of the fresh WP-3 record (built from `src/canfail_suite.py`, line 541) ends with the sentence "No scorer, diff, or validator was changed to close a gap." After L05-1 the sentence is stale: L05-1 changed `src/validate.py` and `src/scorer_citation_valid.py` to close the gaps of CF-FU3, CF-FU4, and CF-FU6. The note quotes the sentence, states the two changed files, says the committed WP-3 record keeps the sentence and is true for that record's own date (the committed record shows the three probes as `grader_gap`), and says `src/canfail_suite.py` is not changed, because a change to the method string alters the fresh WP-3 record, which the WP-6 record byte test and the pin test compare. The note names the stale sentence as a known text difference between the committed WP-3 record and the fresh record, so a reader does not take it for a result.

**Limits section.** The notes do not change a value. They record text and output facts only. They set no bar.

## 6. Item 3: L05-3 backstop (design)

### 6.1 Where and what

`src/calibration.py`, function `is_agent_seat(writer, seats=())`. It is the one filter used for the `human_reviewers` entries (line 111) and for the file writers (line 138), so one change covers both. The change makes the filter a superset of today's filter: every name that it rejects today it still rejects. The `human_reviewers` allowlist stays the gate. The register file, `KNOWN_AGENT_SEATS`, and every other function keep their meaning. New helpers go in the same file.

### 6.2 Normalization (before any check)

Applied to a skeleton of the name. The original string stays untouched for error messages.

1. A non-string is agent-like, as today.
2. Unicode NFKC, which folds fullwidth and other compatibility forms to plain letters.
3. Replace whitespace characters (space, tab, newline, other separators) with one space.
4. Delete format and control characters (category Cf and Cc), which covers zero-width space, joiners, word joiner, soft hyphen, and the byte order mark. Delete combining marks (category Mn) after NFKD, so accented letters reduce to base letters.
5. Look-alike letters: inside a token that mixes Latin letters with Cyrillic or Greek letters, fold each Cyrillic and Greek look-alike letter to its Latin twin, from a small table (for example Cyrillic а е о р с х у і ј ѕ and Greek Α Β Ε Η Ι Κ Μ Ν Ο Ρ Τ Χ Υ Ζ ο ν ρ υ χ). A token that is wholly Cyrillic or wholly Greek is not folded, so a real Cyrillic or Greek name is not changed.
6. Case: `casefold`.
7. Digits and symbols used for letters (0 o, 1 i or l, 3 e, 4 a, 5 s, 7 t, @ a, $ s): a second skeleton with those folded. A check hits if either skeleton hits.
8. Spacing and punctuation: tokens are the runs of letters and digits, split also at a lower-to-upper case change in the pre-casefold skeleton ("HermesBot" gives "hermes", "bot"). A compact form joins all tokens with no separator ("debugexaminer").

### 6.3 The agent-like rule (a deny rule; no list of human writers)

A name is agent-like when any of these hits, on either skeleton:

- **R0 (unchanged).** Today's rule: a placeholder, a known seat, a seat in the register's `agent_seats`, a model-family token, a model-family token followed by digits.
- **R1, known seat by compact form.** The compact form equals the compact form of any known seat or register seat ("debugexaminer", "claudebotreviewerseat", "meshorchestrator"). This catches no-space, hyphen, underscore, dot, spaced, and zero-width spellings.
- **R2, role words.** A token is one of a short set of agent role words: `agent`, `agents`, `bot`, `bots`, `assistant`, `examiner`, `orchestrator`, `copilot`, `llm`. This catches "Manus agent", "Examiner", and "Hermes Bot". `reviewer` and `judge` are not role words (so `Judge Mathis` passes).
- **R3, more model-family words.** The family set gains `manus`, `qwen`, `mistral`, `copilot`, `perplexity`, `bard`. A name must not hold one of them as a token.
- **R4, family plus suffix in one token.** A token that is a family word followed by `bot`, `bots`, `agent`, `ai`, or `assistant` (for example "hermesbot", "grokbot", "codexagent", "gr0kbot" on the folded skeleton).
- **R5, camel-case bot.** A token that ends in `bot` where the original skeleton has a lower-to-upper case change before "Bot", or a camel-case "Agent" or "Assistant" ending ("SomeAgent", "FooBot"). A single lower-case token such as "Talbot" or "Abbott" is not affected.
- **R6, lone "AI".** The whole name is the single token `ai`. A name where `ai` is one token among others, such as `Ai Tanaka`, is decided by its other tokens.

### 6.4 Why it needs no list of allowed human writers

Every rule rejects by the form of the name (a seat, a family word, a role word, a bot or agent suffix). None of them accepts a name because it is on a list. A name that no rule hits is not rejected by the backstop, and it still must be on the register's `human_reviewers` list, which Russell owns, to count as a human writer. The change adds no entry to `human_reviewers` and reads none. The brief stop rule (stop and report if the rule needs a list of allowed human writers) is not triggered by this design. If the build shows that a rule cannot be written without such a list, the builder stops and reports to Mesh.

### 6.5 Ordinary human names the rule must still accept

`Na Li`, `Ai Tanaka`, `Judge Mathis`, `Rowan Quill`, `Human Rivera`, `Test Okafor`, `Rowan Architect`, `Mary-Anne O'Neil`, `Ana Botha`, `Abbott Talbot`, `Maria Garcia`, `Ed Li`, `Bo Wu`, `Sam Examine`, a name with diacritics, an all-Cyrillic name, and a Persian name with a zero-width non-joiner (the format character is deleted for the check only, so the name still passes). The tests of `test_calibration.py` that list accepted and rejected names stay green (the filter is a superset of today's).

### 6.6 Names the rule rejects (to be recorded in the return)

All 22 names of set A, the 7 names of set B, and every name that today's filter rejects. The return lists each rejected name with the rule (R0 to R6) that hit.

### 6.7 Limits (stated up front)

- The backstop is a form filter, not a judge of who wrote a file. A name that holds no seat, family word, role word, or suffix passes the backstop. The owner still checks each name before it goes on `human_reviewers`. This is OBSERVED as the design limit.
- A single lower-case token that ends in `bot` and holds no known family stem (for example "foobot") passes, because "Talbot" has the same shape. A spaced or camel-case form is caught.
- The look-alike table covers common Cyrillic and Greek letters, not every Unicode confusable. A letter outside the table is not folded.
- A human whose name holds a family or role word (for example "Claude Monet", "Grok") stays rejected, as today. The new words add the same limit for "Manus", "Qwen", "Mistral", "Bard", and "Examiner".
- The committed `human_reviewers` list is empty, so the committed register accepts no human file before and after. A test checks that the committed register gives the same `check_register` result (no errors) and the same empty reviewer list.

### 6.8 New tests: `src/tests/test_fu_backstop.py`

Scratch registers only: each test copies the committed register in memory or writes a temp register under a temp directory with `human_reviewers` set to `[name]`. The committed register is never written.

- Each of the 22 names of set A on a scratch `human_reviewers` list gives a `check_register` error that names the entry (one subtest per name, `subTest`).
- Each of the 7 names of set B is rejected the same way.
- Each of the 14 human-style controls, listed alone on a scratch `human_reviewers` list, gives no `human_reviewers` error.
- The count test: the number of set A names that pass is computed in the test and asserted equal to the head value (0 planned).
- Superset test: every name in a fixed list that the base filter rejects is still rejected.
- Normalization unit tests: zero-width removal, NFKC, mixed-script fold, no fold of an all-Cyrillic name, camel split.
- The committed register: `check_register` returns no errors, `human_reviewers` is empty, and `human_label_files` is empty (the committed behavior stays the same and no human file is accepted).
- No human label is written and no allowlist entry is added by any test.

**After value (planned, to be measured, not a bar):** 0 of the 22 names of set A pass on the head (21 on the base). The human-style controls: 14 of 14 still pass.

## 7. Planned can-fail proofs (scratch copies under `/tmp` only)

Nothing under the worktree is written during a proof. Each proof copies `lab-05-evaluation-platform/` of the head into a fresh scratch directory.

| Id | Item | Planted change (scratch copy only) | Expected signal |
|---|---|---|---|
| (a) | Test edit pin | In the scratch copy, remove the pin logic: replace the body of `probe_pin_problems` with `return []` (the pin test then passes for every input). Apply the four mutations of section 3.2, one per scratch copy, as in the before measurement. Run the new pin test with the removed logic, and the pair. | The missed mutations pass again: mutations 1, 2, and 3 pass in the pair and in the pin with its logic removed. Mutation 4 stays caught by the pair (the `IDS` check). The in-memory mutation tests of the pin file fail with the logic removed, which shows they can go red. With the logic restored, the new test fails for each of the 4 mutations. |
| (b) | L05-3 | In the scratch copy, restore the base `src/calibration.py` (`git show b986f9e...:lab-05-evaluation-platform/src/calibration.py`). Run `src/tests/test_fu_backstop.py` and the count of set A names that pass. | The WP-4 example names pass again: 21 of the 22 names of set A pass the backstop (the base value). `test_fu_backstop.py` fails on the set A tests and the count test. The earlier `test_calibration.py` still passes, which shows the new rule is a superset. |

Each proof is recorded in the return with its command and output. No mutation in a proof is committed.

## 8. Other acceptance checks the builder will run (no change planned to them)

- The restore steps before each acceptance run (the 7 Lab 01 files, the 18 ingest copies); `frozen/check_frozen.py` and `frozen/check_frozen_ingest.py` exit 0.
- The WP-2, WP-3, WP-4, WP-5, and WP-6 commands exit 0. The committed WP-3, WP-4, and WP-5 records stay byte-identical. The WP-6 record equals the committed record, sha256 `d6e9362d...5230`.
- The unit tests pass, with the count on the head recorded beside the base count of 248.
- `git diff --name-status` against the base commit shows only files under `lab-05-evaluation-platform/`, and the new files plus `src/calibration.py` as the only change to an existing file.
- A scan of the diff finds no line that sets a bar, floor, threshold, or agreement-rate floor, and no line that writes a human label.

## 9. Out of scope (carried follow-ups, OPEN)

Full-suite `abstain_correct`; the L05-1 limits; DEV-W4-1; the group membership check; the `wilson()` clamp note; the WP-6 NITs; FU-L05-6 (DEV-9); human review of the Layer B items; FU-L05-8 (CI). This packet does not close them. Human labels stay with Russell.

## 10. Bar

This plan sets no bar, floor, threshold, or agreement-rate floor. The catch-rate bar, any novelty threshold, and the agreement-rate floor stay OPEN decisions for Russell. The "after" values in sections 4 and 6.8 are planned values to report, not bars.
