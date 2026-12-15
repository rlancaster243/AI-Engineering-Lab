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
- WP-1 field 3 excludes "no code; no chunker; no model calls". Mesh's brief (DM t1752u relay, 7:54 AM CT) allowed a harness worker to write the verification script and docs, so `tests/harness/verify_test_set.py` (a read-only data check, stdlib only, no model calls) is in the repo. It is not lab-system code. Russell has not confirmed this reading of the exclusion.
- The work was split across six dsh workers plus the integrator under `lab01-wp1-partition.md`. Worker audits are in `tests/audit/` and are findings only.

## DEV-4 — runtime moved to the Mesh computer
- **What the plan says:** the plan's environment is "local" (the user's own machine; for example 00-state.md "Operator: the user | local environment, model access", and "Environment local" in the observed rows of 01-frame-and-understand.md).
- **What was done instead:** WP-1 was built and checked on the Mesh computer (the shared Linux box where the Deepseek Bot agent runs), not on Russell's own machine.
- **Authority:** Russell's word, relayed by Mesh, DM at 7:20 AM CT Dec 15 2026 (his answer to the runtime card). The card text itself was not seen by the implementer; this entry records only what Mesh relayed.
- **Effects:** nothing in WP-1 depends on the machine except where gold passages, hashes and harness runs were produced. The checks are plain stdlib Python over committed files and should give the same result anywhere.

## DEV-5 — A-1 question swap (recorded only; A-1 is not run)
- **What the plan says:** the A-1 test asks the existing RAG system (rag-system-GPT-OSS) the refund-policy question "What is our refund policy?" and checks for an exact-passage citation (00-state.md AC-1, 01-frame-and-understand.md DR-1 assumption A-1, 02-decisions.md).
- **Why it does not fit:** the Gutenberg corpus has no refund policy; the question would be unanswerable by construction and would test refusal, not citation.
- **Replacement question the implementer would use:** Q05 of `tests/test-set.json`: "What does Mr. Enfield call the place with the door, and why?" (gold: chapter 1, paragraph 10; answer 'Black Mail House' because he supposes the cheque-drawer is being blackmailed). It has a single gold passage with a distinctive phrase, so an exact-passage citation can be judged.
- **Status:** the question swap is a proposal. `tests/a1-record.md` (A-1 NOT RUN) is deliberately unchanged, and no A-1 run was made. A-1 waits on Russell. Russell has not approved this replacement.

## DEV-6 — CI workflow added under .github/workflows
- **What the plan says:** nothing about CI. WP-1's write set is `lab-01-document-assistant/tests/`; the standing rule is that files under `.github/workflows` need Russell's own approval.
- **What was done:** one workflow file, `.github/workflows/ci.yml`, committed as a separate commit on `deepseek/lab01-wp1`. It runs the harness (`python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant`) on pull_request and on push to main, on ubuntu-latest, with actions/checkout, the runner's stock python3, `permissions: contents: read`, no secrets and no pip.
- **Authority:** Russell's own words, card t134s470, 9:02 AM CT Dec 15 2026: "Yes, add the CI workflow to AI-Engineering-Lab PR #1." (relayed by Mesh).
- **Not covered:** no other workflow, no change to repository settings, branch protection or secrets.
