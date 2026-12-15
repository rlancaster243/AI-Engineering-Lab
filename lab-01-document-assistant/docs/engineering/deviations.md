# Deviations from the Lab 01 plan records

The seven plan records in this folder (`00-state.md` to `05-work-packets-and-returns.md`, `AGENTS.snippet.md`) are verbatim copies of the
approved plan, each matching its manifest sha256. They are not edited. Deviations are recorded here instead.

## DEV-1 — corpus changed from Engineering Fidelity chapter 01 to Project Gutenberg

- **What the plan says:** ER-1 (00-state.md) answered 2026-12-12: the starting corpus is Engineering Fidelity chapter 01 (01-fidelity.md, local BRAIN copy).
- **What was done instead:** the WP-1 corpus is Project Gutenberg #43, *The Strange Case of Dr. Jekyll and Mr. Hyde*, chapters 1-5 (9,436 words),
  from the pinned 30-book catalog in `rlancaster243/gutenberg-ngram-vs-transformer` @ `5284a72478394b3eab9bf4b75eaa34336592e2cd`.
- **Authority:** Russell's own words, relayed by Orchestrator · Mastermind (Mesh), DM t1751u, 7:41 AM CT Dec 15 2026: "The source documents should be Gutenberg."
  The corpus change is Russell's decision. The plan records themselves are not revised (they stay verbatim); this entry is where it is recorded.
- **Effects, none decided here:**
  - The provenance unit changes from source + section heading to book + chapter.
  - The plan's "confirm the local copy matches current BRAIN" step does not apply. The corpus copy is checked against a fresh download and the pinned cleaning rules instead.
  - The plan's "~18 pages / 36 headings" corpus description no longer applies. The excerpt is 9,436 words in 5 chapters.
  - The plan text still mentions BRAIN and the refund-policy question in several places (ER-1, DR-1, WP-1 field 7, AGENTS.snippet.md). Those words are unchanged and stale.
  - The 500-page scale-up (WP-7) corpus identity is undecided. This deviation covers only the small corpus.
- **Book and excerpt:** Mesh's brief left the pick to the implementer: Gutenberg #43 is the implementer's pick (not a class B choice; ER-1 is class E). The book #43 pick stands (gate verdict, Mesh and Debug Examiner, 8:50 AM CT Dec 15 2026). The test set uses chapters 1-5 (9,436 words) as the answerable-question excerpt, and the whole cleaned book (25,631 words, `tests/corpus/pg43-cleaned-full.txt`) as the scope of the absence checks for the unanswerable questions.
- **BRAIN:** no BRAIN content was used or kept in this change. A BRAIN-based draft made earlier in the session was deleted before anything was committed or pushed.

## DEV-2 — layout
- The plan says the plan records live "in the Lab 01 folder under docs/engineering/" and the WP-1 write set is `lab-01-document-assistant/tests/`. Both sit under `lab-01-document-assistant/` in this repo, so the path is `lab-01-document-assistant/docs/engineering/`, not a repo-root `docs/engineering/`. Class B; default taken: follow the plan's Lab 01 folder. Moving it is a pure rename.

## DEV-3 — harness script and audits added; swarm
- **Status (Dec 15 2026, 9:53 AM CT):** confirmed by Russell; the checker script stays. See DEV-8. The sentence below saying he had not confirmed it is superseded.
- WP-1 field 3 excludes "no code; no chunker; no model calls". Mesh's brief (DM t1752u relay, 7:54 AM CT) allowed a harness worker to write the verification script and docs, so `tests/harness/verify_test_set.py` (a read-only data check, stdlib only, no model calls) is in the repo. It is not lab-system code. Russell has not confirmed this reading of the exclusion.
- The work was split across six dsh workers plus the integrator under `lab01-wp1-partition.md`. Worker audits are in `tests/audit/` and are findings only.

## DEV-4 — runtime moved to the Mesh computer
- **What the plan says:** the plan's environment is "local" (the user's own machine; for example 00-state.md "Operator: the user | local environment, model access", and "Environment local" in the observed rows of 01-frame-and-understand.md).
- **What was done instead:** WP-1 was built and checked on the Mesh computer (the shared Linux box where the Deepseek Bot agent runs), not on Russell's own machine.
- **Authority:** Russell's word, relayed by Mesh, DM at 7:20 AM CT Dec 15 2026 (his answer to the runtime card). The card text itself was not seen by the implementer; this entry records only what Mesh relayed.
- **Effects:** nothing in WP-1 depends on the machine except where gold passages, hashes and harness runs were produced. The checks are plain stdlib Python over committed files and should give the same result anywhere.

## DEV-5 — A-1 question swap (recorded only; A-1 is not run)
- **Status (Dec 15 2026, 9:53 AM CT):** moot. Russell waived the live A-1 run, so no replacement question is needed. See DEV-7.
- **What the plan says:** the A-1 test asks the existing RAG system (rag-system-GPT-OSS) the refund-policy question "What is our refund policy?" and checks for an exact-passage citation (00-state.md AC-1, 01-frame-and-understand.md DR-1 assumption A-1, 02-decisions.md).
- **Why it does not fit:** the Gutenberg corpus has no refund policy; the question would be unanswerable by construction and would test refusal, not citation.
- **Replacement question the implementer would use:** Q05 of `tests/test-set.json`: "What does Mr. Enfield call the place with the door, and why?" (gold: chapter 1, paragraph 10; answer 'Black Mail House' because he supposes the cheque-drawer is being blackmailed). It has a single gold passage with a distinctive phrase, so an exact-passage citation can be judged.
- **Status:** the question swap is a proposal. `tests/a1-record.md` (A-1 NOT RUN) is deliberately unchanged, and no A-1 run was made. A-1 waits on Russell. Russell has not approved this replacement.

## DEV-6 — CI workflow added under .github/workflows
- **What the plan says:** nothing about CI. WP-1's write set is `lab-01-document-assistant/tests/`; the standing rule is that files under `.github/workflows` need Russell's own approval.
- **What was done:** one workflow file, `.github/workflows/ci.yml`, committed as a separate commit on `deepseek/lab01-wp1`. It runs the harness (`python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant`) on pull_request and on push to main, on ubuntu-latest, with actions/checkout, the runner's stock python3, `permissions: contents: read`, no secrets and no pip.
- **Authority:** Russell's own words, card t134s470, 9:02 AM CT Dec 15 2026: "Yes, add the CI workflow to AI-Engineering-Lab PR #1." (relayed by Mesh).
- **Not covered:** no other workflow, no change to repository settings, branch protection or secrets.

## DEV-7 — A-1 live run waived; the stub result stands
- **What the plan says:** WP-1 field 7 requires an A-1 test: ask rag-system-GPT-OSS the refund-policy question and check for an exact-passage citation.
- **Decision:** the live run is waived and the stub result stands: A-1 stays recorded as NOT RUN in `tests/a1-record.md`, with the static code read as its only evidence, and no live run will be made.
- **Authority:** Russell's own answer, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026.
- **Effects:** DEV-5 (the replacement question Q05) is moot. WP-1's A-1 item is closed as waived, not as passed or failed. The plan records are unchanged (verbatim, hash-checked); this entry and `decisions-after-plan.md` carry the decision.

## DEV-8 — DEV-3 confirmed: the checker script stays
- **Decision:** DEV-3 is confirmed. `tests/harness/verify_test_set.py` (a read-only, stdlib-only data check, no model calls) stays in the repo as an allowed exception to WP-1's "no code" exclusion, together with the worker audits under `tests/audit/`.
- **Authority:** Russell's own answer, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026.

## DEV-9 — retrieval pass bar for WP-4 is 12 of 16 answerable questions (75%)
- **What the plan says:** ER-3 (00-state.md, answered 2026-12-12) set a provisional bar of 15 of 20 test questions (hit_rate@4 >= 0.75); the plan's cover message carries the same "15 of 20". (PO-1 in 04-design-and-proofs.md names the metric hit_rate@4 / MRR but carries no numeric bar, as RT-1 also says.)
- **Why it needs changing:** 4 of the 20 questions are unanswerable and cannot be retrieval hits (RT-1, issue 2).
- **Decision:** the ER-3 retrieval pass bar (the one PO-1 measures) for WP-4 is 12 of 16 answerable questions (75%). The ratio is the same as the plan's 15 of 20; the denominator is the 16 answerable questions of `tests/test-set.json`. The rag-system baseline stays a reference point only, and the bar is still revisited at WP-7 scale-up.
- **Authority:** Russell's own answer, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026.
- **Not done here:** the plan records still say "15 of 20" (verbatim copies, not edited). WP-2 does not measure retrieval, so the bar is not applied in this work packet.

## DEV-10 — no page numbers: provenance is source + section + line range (WP-2)
- **Status (Dec 15 2026, 10:38 AM CT):** ACCEPTED by Russell (item 2 of Mesh DM card t1763s16945, answered by Russell). Line ranges replace page numbers. See DEV-13. The "Not decided here" sentence below is superseded.
- **What the plan says:** RQ-5, INV-3, BC-1, PD-1 Rules and WP-2 field 7 require every chunk to carry source, **page** and section; INV-3's falsifier is "one indexed chunk with missing source, page, or section"; BC-1 says an unreadable **page** is logged and skipped.
- **Conflict with a recorded decision:** the corpus is Project Gutenberg #43 plain text (DEV-1; ER-2 answered 2026-12-12: cited by source + section heading), and DEV-1 already records that the provenance unit becomes book + chapter. Plain text has no pages, and inventing page numbers would be false provenance.
- **What was done:** a chunk carries `source` (file), `section` (chapter number and heading), `ordinal` (paragraph within the section) and `line_start`/`line_end` (1-based lines of the source file) in place of a page; the record has no `page` key. The INV-3 / PO-4 oracle (`chunker/provenance_scan.py`) therefore treats a missing source, section or line range as a missing provenance. A file that cannot be read is logged and skipped instead of an unreadable page.
- **Not decided here:** whether a line range is an acceptable stand-in for "page" for the later citation check (WP-6) and the PO-4 spot-check "the page number matches the document". Russell has not been asked.

## DEV-11 — WP-2 write set widened: scanner, tests, committed output, CI steps
- **What the plan says:** WP-2 field 3: write set = "the chunker script in the lab folder"; field 7's check is "PO-4's oracle (scan)", runner the user.
- **What was done:** besides `chunker/chunker.py` (and its README) the repo has the PO-4 oracle as a script (`chunker/provenance_scan.py`), stdlib unittest suites for both (`chunker/tests/`), the chunk output for the corpus excerpt (`chunker/output/pg43-chapters-1-5.chunks.jsonl`, generated, byte-reproducible), and added steps in the existing `.github/workflows/ci.yml` that run the tests, regenerate and compare the output, scan it, and print five chunks.
- **Authority:** Mesh brief, 9:53 AM CT Dec 15 2026 (steps 5, 6 and 7: stdlib-only; extend CI only by adding steps to the file Russell approved on card t134s470; tests part of CI). The workflow keeps `permissions: contents: read`, no secrets, and no other workflow file was touched.
- **Dependencies:** none (Python 3 standard library only), so there is no dependency to justify.

## DEV-12 — WP-2 acceptance run by the implementer, on the Mesh computer, with an open readability judgment
- **Status (Dec 15 2026, 10:38 AM CT):** the readability question is answered by Russell as option (a) (item 1 of card t1763s16945): paragraph chunks are kept and readability is judged at WP-4 with the retrieval numbers. See DEV-13 and `wp4-entry-and-carry-forward.md` (a written pass/fail threshold must exist before WP-4 measures).
- **What the plan says:** WP-2 field 7: "five chunks printed and readable out of context; every chunk carries source + page + section"; environment local; runner the user.
- **What was done:** the runner is the implementer agent on the Mesh computer (DEV-4). The five printed chunks are an even sample chosen by a fixed rule (`--show 5`), and the provenance scan is a script. Whether a printed chunk is "readable out of context" is Russell's judgment; RT-2 reports what the sample shows (several paragraph chunks are short dialogue lines) and does not claim 5/5.
- **Open, not decided here:** PDQ-4 (chunk-size values for XP-2) is unanswered, so the chunker has no size parameter and never merges paragraphs (ER-2 option a). See RT-2.

## DEV-13 — Russell's answers on card t1763s16945: keep paragraph chunks, line ranges accepted (WP-3 first commit)
- **Authority:** Mesh DM card t1763s16945, 10:38 AM CT Dec 15 2026, answered by Russell; the card outcome was seen by Mesh in its transcript and relayed in the WP-3 brief (Mesh, 10:39 AM CT Dec 15). The implementer did not see the card itself.
- **Item 1 (WP-2 readability finding, RT-2 issue 1):** option (a). Keep the paragraph chunks as they are, add no merge parameter, and judge readability at WP-4 together with the retrieval numbers. Effect: the RT-2 "UNTESTED" entry on "readable out of context" is no longer an open question for WP-2; it moves to WP-4, where a written pass/fail threshold must exist first (see `wp4-entry-and-carry-forward.md`, EI-1; the threshold is not set here).
- **Item 2 (DEV-10):** accepted. Line ranges replace page numbers as the provenance unit for this corpus.
- **Correction (Mesh, from the WP-2 gate):** 16 gold passages each equal exactly one chunk, not 20, because Q17 to Q20 have no gold passage; they have 4 near-miss passages, which also each equal exactly one chunk (16 + 4 = 20 passages). The repo files already said "16 gold passages and 4 near-miss passages" (RT-2 line 25), now made explicit there; the phrase "all 20 gold and near-miss passages" was in the WP-2 gate report and review summaries, not in a committed file.
- **Not changed:** the code and the committed chunk output of WP-2.

