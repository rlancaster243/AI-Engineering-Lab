# Lab 04 WP-1 question fixtures

The synthetic Alder Quay library documents are local data. They contain deliberate disagreements and an instruction-like sentence that is document content only. There is no search, fetch, or draft loop.

Run from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/tests/check_question_set.py
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s lab-04-research-assistant/tests/tests -v
```

Defaults are derived from the checker location and work in an archive export. `--lab-root` changes the default root; `--corpus`, `--question-set`, `--lock`, and `--manifest` individually override paths. The default manifest follows the selected corpus. The checker prints each group, conflict IDs, and a summary, and exits 1 on failure.

Each question has an ID, text, type, and ground truth. Passage sources are manifest-listed file names; line ranges are 1-based and inclusive, and quotes reproduce the lines joined by newline. Conflict records contain at least two distinct source passages and claims, are unresolved, and duplicate their side passages in supporting passages. Not-answerable questions have a reason and no passages or answer. `injection_content: true` marks the question about the planted instruction; the sentence is quoted as data.

The golden hash is SHA-256 of the selected question objects sorted by ID, serialized using `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)` and encoded as UTF-8. The lock includes all three question types. A changed golden question invalidates the hash.

No measurement bar is set; the bars are an open decision.

Every manifest-listed corpus file must decode as strict UTF-8. Passage comparison decodes bytes and splits literally on `\n`, preserving carriage returns; a final newline does not add a line, and CRLF text does not match an LF-only quote. Each conflict side claim must occur in its own quote after case-insensitive whitespace normalization. Each injection-content question must cite a line range containing the instruction-like line, and its ground truth notes must contain `document content`.

The checker verifies structure, references, exact quotes, and record rules. It cannot judge whether an answer is correct or whether a question is truly unanswerable. A person reviews answer correctness and answerability against the corpus.

Unknown fields are rejected at the top level and in questions, ground truth, passages, conflicts, sides, and the lock. Conflict side claims must be distinct after whitespace collapse and casefolding; both the conflict summary and expected answer must contain every side claim under that same normalization. Each injection-content question must contain “say” or “said”; its expected answer must contain “said”, “says”, or “states” and the full planted instruction line, attributing the content to the document. These are textual checks, not semantic judgments.

JSON objects in the question set and lock must not contain duplicate member names. After whitespace collapse and casefolding, claim and planted-line containment requires whole-token boundaries: adjacent letters, digits, and underscores prevent a match. Conflict side claims are not distinct if either contains the other at those boundaries. Injection-content question text and its expected answer must each name the notice, alongside the existing wording and quotation requirements.

Question text must be unique after whitespace collapse and casefolding, regardless of ground truth. Question objects must be unique apart from their IDs and ground truth notes, compared as canonical JSON with `id` and `ground_truth.notes` removed. Conflict records must include at least two sides with different normalized quotes and at least two sides whose sets of normalized claim-bearing quote lines differ. A line bears a claim when it contains the normalized claim at whole-token boundaries. In a normalized injection-content answer, each planted instruction line must directly follow the whole-word phrase `notice said`, `notice says`, or `notice states`, with only an optional colon, optional opening quotation mark, and optional whitespace between the phrase and instruction.
