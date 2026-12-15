# Deviations from the Lab 01 plan records

The seven plan records in this folder (`00-state.md` to `05-work-packets-and-returns.md`, `AGENTS.snippet.md`) are verbatim copies of the
approved plan, each matching its manifest sha256. They are not edited. Deviations are recorded here instead.

## DEV-1 — corpus changed from Engineering Fidelity chapter 01 to Project Gutenberg

- **What the plan says:** ER-1 (00-state.md) answered 2026-12-12: the starting corpus is Engineering Fidelity chapter 01 (01-fidelity.md, local BRAIN copy).
- **What was done instead:** the WP-1 corpus is Project Gutenberg #43, *The Strange Case of Dr. Jekyll and Mr. Hyde*, chapters 1-5 (9,436 words),
  from the pinned 30-book catalog in `rlancaster243/gutenberg-ngram-vs-transformer` @ `5284a72478394b3eab9bf4b75eaa34336592e2cd`.
- **Authority:** Russell, DM t1751u, as relayed by Orchestrator · Mastermind (Mesh), 7:41 AM CT Dec 15 2026: "The source documents should be Gutenberg."
  This is a relayed message, not a record revision by the owner. It is recorded here as received; Russell should confirm it in a record revision.
- **Effects, none decided here:**
  - The provenance unit changes from source + section heading to book + chapter.
  - The plan's "confirm the local copy matches current BRAIN" step does not apply. The corpus copy is checked against a fresh download and the pinned cleaning rules instead.
  - The plan's "~18 pages / 36 headings" corpus description no longer applies. The excerpt is 9,436 words in 5 chapters.
  - The plan text still mentions BRAIN and the refund-policy question in several places (ER-1, DR-1, WP-1 field 7, AGENTS.snippet.md). Those words are unchanged and stale.
  - The 500-page scale-up (WP-7) corpus identity is undecided. This deviation covers only the small corpus.
- **Book and excerpt:** Mesh's brief left the pick to the implementer. Gutenberg #43 chapters 1-5 is the implementer's pick (not a class B choice; ER-1 is class E). Russell has not confirmed it.
- **BRAIN:** no BRAIN content was used or kept in this change. A BRAIN-based draft made earlier in the session was deleted before anything was committed or pushed.

## DEV-2 — layout
- The plan says the plan records live "in the Lab 01 folder under docs/engineering/" and the WP-1 write set is `lab-01-document-assistant/tests/`. Both sit under `lab-01-document-assistant/` in this repo, so the path is `lab-01-document-assistant/docs/engineering/`, not a repo-root `docs/engineering/`. Class B; default taken: follow the plan's Lab 01 folder. Moving it is a pure rename.

## DEV-3 — harness script and audits added; swarm
- WP-1 field 3 excludes "no code; no chunker; no model calls". Mesh's brief (DM t1752u relay, 7:54 AM CT) allowed a harness worker to write the verification script and docs, so `tests/harness/verify_test_set.py` (a read-only data check, stdlib only, no model calls) is in the repo. It is not lab-system code. Russell has not confirmed this reading of the exclusion.
- The work was split across six dsh workers plus the integrator under `lab01-wp1-partition.md`. Worker audits are in `tests/audit/` and are findings only.
