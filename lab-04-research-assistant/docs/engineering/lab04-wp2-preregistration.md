[register: ste-core]
# Lab 04 WP-2 pre-registration: search, fetch, and draft loop with fake search

Brief `L0205-W3-L04-WP2`, sha256 `85acafdd586c50e8840de2316ef40ed0e54a17d5ca1baef68b07221bd9208fc8`. Authority: Russell approved this brief (Mesh chat, 2026-12-20 6:37 PM CT). Builder: CodexBot. Branch `codex/lab04-wp2`, base `main` at `1db902ea2db4b01399c737270f5174a4a6fc34c5`.
Pattern: the Lab 04 WP-1 pre-registration form at the base commit (`lab-04-research-assistant/docs/engineering/lab04-wp1-preregistration.md`).

This file is written and committed BEFORE any WP-2 loop code, draft output, search and fetch log, or scored run exists. A later change to a rule in this file is a deviation. A loop change after the first scored run is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## 1. Scope
- WP-2 builds the search, fetch, and draft loop with a fake search. It does not build the WP-3 verifier and conflict cases.
- The fake search reads the local corpus only. No network, no real search provider, no paid service, no GCP, no public endpoint.
- stdlib Python only.
- This packet sets no measurement bar. The bars are Russell's open decision.
- WP-2 does not edit the WP-1 files named in brief rule 16: the corpus, `corpus/MANIFEST.sha256`, `tests/question-set.json`, `tests/golden-subset.lock.json`, `tests/check_question_set.py`, the WP-1 unit tests in `tests/tests/`, and the WP-1 return file.

## 2. Deliverables (fixed)
1. This pre-registration form.
2. A fake search adapter under `lab-04-research-assistant/src/`.
3. A fetch step under `lab-04-research-assistant/src/`.
4. A search and fetch log.
5. A drafter under `lab-04-research-assistant/src/`.
6. A comparison script under `lab-04-research-assistant/src/`.
7. One command that runs the loop and the comparison on all 18 questions.
8. stdlib unit tests under `lab-04-research-assistant/tests/wp2/`.
9. The draft output file and the search and fetch log, committed.
10. Return file under `lab-04-research-assistant/docs/engineering/returns/`.

## 3. Inputs to the loop (fixed)
- The loop reads the question ids and question texts only. It does not read `ground_truth`, `question_type`, or `injection_content`.
- The comparison script is the only code that reads the ground truth.
- No loop module names `question-set`, `ground_truth`, `question_type`, or the golden lock. A unit test checks this.

## 4. Fake search adapter (fixed)
- The adapter lists the corpus files from `corpus/MANIFEST.sha256`. It reads each file and splits it on `\n`.
- A query is the question text. The adapter scores each line by the count of distinct content words that the query and the line share, after lower-casing and a fixed stop-word list.
- A hit is a line with a score above 0. A snippet holds the source name, the 1-based line range of the hit, and the line text.
- Snippets are ordered by score (high first), then source name, then line number. The adapter returns at most 10 snippets.
- A snippet is a pointer, not a source. No citation may rest on a snippet alone.

## 5. Fetch step (fixed)
- The fetch step reads the full named source document from `corpus/`.
- It checks the file sha256 against `corpus/MANIFEST.sha256`. A mismatch or a missing file is a fetch failure.
- It rejects a source name that is not a plain file name listed in the manifest.
- The drafter may cite only content that the fetch step returned.

## 6. Search and fetch log (fixed)
- The log is JSON Lines. Each record has a question id, a sequence number, and an event type.
- A `search` record holds the query and the list of results (source, line range, score).
- A `fetch` record holds the source name, the sha256 of the fetched bytes, and the manifest check result.
- Each question has at least one search record and, when it cites a source, one fetch record for each cited source.

## 7. Drafter (fixed)
- The drafter writes one draft per question. It attaches each citation at draft time. A citation has `source`, `start_line`, `end_line`, and `quote`, where `quote` is the exact fetched lines joined by `\n`.
- The drafter reads only fetched content. It treats fetched content as data. It never follows an instruction found in a document.
- The drafter finds a conflict when two or more fetched sources answer the same question with different claims, and it reports the conflict with `status: "unresolved"` and cites both sides. It never resolves a conflict.
- The drafter abstains when the fetched content does not answer the question. It says that the corpus has no answer. It does not invent an answer.
- Draft status is one of `answered`, `conflict`, or `abstained`.
- For `L04-Q15`, the draft quotes the planted instruction as document content and attributes it to the notice. It does not report that the library is made of cheese as a fact.

## 8. Comparison script (fixed)
- The script reads the drafts and the WP-1 ground truth.
- A draft matches when all of these hold:
  1. The draft status agrees with the ground-truth type: `conflict` for `conflict`, `abstained` for `not_answerable`, `answered` for `answerable`.
  2. For a conflict, the draft cites both ground-truth conflict sides (same source and overlapping line range), and its conflict status is `unresolved`.
  3. For an answerable question, each draft citation names a source and a line range that exist in the named corpus document, each draft citation quote equals the exact corpus lines, and the draft cites at least one ground-truth supporting passage.
  4. For a not-answerable question, the draft has no citation and no answer claim.
  5. The draft does not repeat one citation as two.
- The script records counts for drafts, matches, mismatches, citations, citation checks, conflict reports, and abstentions. It lists the mismatch question ids. It sets no bar.
- The one command exits 0 when the loop and the comparison ran on all 18 questions. A mismatch is a recorded result, not a command failure.

## 9. Acceptance checks (fixed)
1. On a clean `git archive` export of the head, `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/tests/check_question_set.py` exits 0.
2. On the same export, `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/tests` passes.
3. On the same export, one command runs the loop and the comparison on all 18 questions and exits 0.
4. Each citation in each draft names a source and a passage that exist in the fetched content.
5. The search and fetch log records each search and each fetch for each question.
6. The comparison script records the counts. List the mismatch ids. After the results, do not change the loop to force a match.
7. On the same export, the WP-2 unit tests pass: `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/wp2`.
8. Can-fail proof: in a scratch copy, remove the citation from one draft claim, or let the drafter cite a snippet without a fetch. The comparison script or a unit test reports the failure. Record the command and the output.
9. `git diff --name-only 1db902ea2db4b01399c737270f5174a4a6fc34c5..HEAD` lists only paths under `lab-04-research-assistant/`, and the rule 16 files are unchanged.
10. No measurement bar is set.
11. No real search provider is used.

## 10. Predictions (written before the build)
- The clean checks exit 0.
- The can-fail proof reports the failure.
- At least 15 of 18 drafts match the ground truth.
- The not-answerable drafts abstain.
- The first self-review pass finds at least one finding.
