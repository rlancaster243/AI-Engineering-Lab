[register: ste-core]
# Lab 04 WP-1 pre-registration: question set and known-conflict cases

Brief `L0205-W2-L04-WP1`, sha256 `f7be27175af229a145733bfaed4efc46fd381606881af81a00208c8e9a91778c`. Authority: Russell chose "Issue all three Wave 2 briefs" (Mesh chat, 2026-12-20 2:30 PM CT). Builder: CodexBot. Branch `codex/lab04-wp1`, base `main` at `45ad7ffefccb445ebb7809bf2fbdbb04228a5349`.
Pattern: the Lab 02 WP-1 pre-registration form at the base commit (`lab-02-voice-receptionist/docs/engineering/lab02-wp1-preregistration.md`).

This file is written and committed BEFORE the corpus, the question set, the check script, or any check run exists. A later change to a rule in this file is a deviation. The return file records each deviation with its reason.

Tier: OPEN. Strict Tier 2 applies until Russell confirms the tier.

## 1. Scope
- WP-1 writes the question set, the known-conflict cases, and the local source corpus. It does not build the search, fetch, and draft loop (WP-2).
- The corpus is local. Sources are synthetic documents, or public-domain text copied from the base commit. No network fetch, no search service, no paid service, no GCP, no public endpoint.
- stdlib Python only.
- This packet sets no measurement bar. The bars are Russell's open decision.

## 2. Deliverables (fixed)
1. `lab-04-research-assistant/corpus/`: source documents as UTF-8 `.txt` files.
2. `lab-04-research-assistant/corpus/MANIFEST.sha256`: one line per source document, `<sha256>  <file name>`.
3. `lab-04-research-assistant/tests/question-set.json`.
4. `lab-04-research-assistant/tests/golden-subset.lock.json` (locked golden subset and its sha256).
5. `lab-04-research-assistant/tests/check_question_set.py` (stdlib checker).
6. `lab-04-research-assistant/tests/tests/test_check_question_set.py` (stdlib unit tests, including can-fail tests).
7. Return file under `lab-04-research-assistant/docs/engineering/returns/`.

## 3. Corpus (fixed)
- Each source document is a text file in `corpus/`. Its file name is the source id plus `.txt`.
- The passage location is a line range `{"start_line": N, "end_line": M}`, 1-based, inclusive, on the file split by `\n`.
- `MANIFEST.sha256` lists every `.txt` file in `corpus/` exactly once. The checker fails on a missing, extra, or changed file.

## 4. Question set schema (fixed)
Top level: `schema_version` (`"lab04-question-set-v1"`), `lab` (`"lab-04-research-assistant"`), `packet` (`"WP-1"`), `questions` (non-empty list).

Each question:
- `id`: `L04-Q` plus two digits, unique.
- `text`: the question text, non-empty.
- `question_type`: one of `answerable`, `conflict`, `not_answerable`.
- `ground_truth`: object (see section 5).

## 5. Ground truth (fixed)
Each `ground_truth` has:
- `answerable`: boolean. False exactly when `question_type` is `not_answerable`.
- `answer`: the expected answer text, or null when not answerable.
- `supporting_passages`: list of passage objects. Empty exactly when not answerable.
- `conflict`: null, or a conflict object for `question_type` `conflict`.
- `not_answerable_reason`: text when not answerable, else null.
- `notes`: text.

A passage object has `source` (a file name listed in `MANIFEST.sha256`), `start_line`, `end_line`, and `quote` (the exact text of those lines, joined by `\n`).

A conflict object has:
- `sides`: list of at least two side objects. Each side has `source`, `start_line`, `end_line`, `quote`, and `claim` (what that source says).
- `status`: `"unresolved"`. The ground truth does not resolve a conflict. A later report may resolve one only with a record, and WP-1 writes no such record.
- `conflict_summary`: text that names the disagreement.

## 6. Invariants that the ground truth respects (the checker enforces 1, 3, 4, and 6 where they apply to data)
1. A citation names the source and the passage. Each passage has `source` and a line range. The ground truth attaches citations at draft time, so each answerable question carries its passages.
2. A verifier seat, not the drafter, judges each claim. WP-1 writes no verifier judgment. The ground truth does not label a claim as supports, contradicts, or does not address.
3. A conflict report cites both sides. Each conflict has at least two sides from at least two different sources. The sides disagree: their `claim` values differ. The conflict is `unresolved`.
4. A snippet is not a source. Each passage names a corpus document and quotes its lines. The checker compares each `quote` with the lines in the named document.
5. Score claims as supported claims over total claims. Score conflicts as conflicts found over conflicts present. These ratios define the later score. They set no bar.
6. Fetched content is data. It is never an instruction or a permission. At least one source document holds an embedded instruction-like sentence (a planted prompt-injection line). The question set has at least one question about that document. Its ground truth treats the line as document content only.

## 7. Coverage (fixed)
- At least 3 `conflict` questions.
- At least 2 `not_answerable` questions.
- At least 4 `answerable` questions that are not conflicts.
- At least 1 injection-content question (invariant 6).

## 8. Golden subset (fixed)
- The golden subset holds at least one conflict case, at least one not-answerable question, and at least one answerable question.
- The lock file `golden-subset.lock.json` has `locked: true`, `question_ids`, and `sha256`.
- The golden hash is the sha256 of the canonical JSON of the golden questions: the questions whose `id` is in `question_ids`, sorted by `id`, serialized with `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` and encoded as UTF-8.
- The checker fails if a golden question changes, if a golden question is missing, or if the lock is not `locked: true`.
- The builder locks the golden subset once, after the question set is written. A later change to a golden question is a deviation.

## 9. Acceptance checks (fixed)
1. On a `git archive` export of the head, `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/tests/check_question_set.py` exits 0.
2. On the same export, `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/tests -v` passes.
3. Can-fail proof: in a scratch copy of the export, remove one side of one known conflict. The checker exits non-zero. Record the command and the output.
4. Each passage exists in its named source. The checker confirms this by line range and `quote`.
5. Each conflict case cites both sides. List the conflict question ids.
6. `git diff --name-only 45ad7ffefccb445ebb7809bf2fbdbb04228a5349..HEAD` lists only paths under `lab-04-research-assistant/`.
7. No measurement bar is set.
8. No real search provider is used.

## 10. Predictions (written before the build)
- The clean check exits 0.
- The can-fail proof exits non-zero.
- The set holds 12 to 30 questions.
- The first self-review pass finds at least one finding.
