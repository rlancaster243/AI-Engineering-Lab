# WP-4b partition (committed before any worker starts)

Authority: brief from Orchestrator · Mesh, 2:55 PM CT Dec 15 2026, relaying Russell's pick of option A at 2:54 PM CT. Verified before starting with gh and git: PR #4 is MERGED (merge commit 8ceb2ff157777ff97f703110e3b700dd2a81ea52) and origin/main is 8ceb2ff. Branch `deepseek/lab01-wp4b` from 8ceb2ff. The answer-card text itself was not seen by me; I only have Mesh's relay.

Order of commits (provable from git ancestry): (1) held-out questions, in two commits: 1a this partition and the writer rules, 1b the questions, audits, verify extension, CI step and the record of how they were written; (2) pre-registration; (3) implementation of the one neighbor-window rule with tests (no scored run), then the ONE scored run committed with its artifacts and regenerate command; (4) the small fixes. Nothing after step 2 may change the rule, k or the bar.

## Phase 1: held-out questions (workers see the corpus only)
Writers and auditors run in isolated `/tmp/lab01-wp4b-ho/` directories that contain only the files listed here. They are told not to open anything else; I check every tool call of every session afterwards for any path outside the directory (the check and its result are in `tests/heldout/README.md`).

| Worker | Isolated dir sees exactly | Owns (output) | Deliverable |
|---|---|---|---|
| w01 | RULES.md, EXCLUDE.txt, paras.py, corpus/pg43-chapters-1-5.txt | out/draft.json (copied by the integrator to `tests/heldout/drafts/ch1.json`) | 6 questions, chapter 1 |
| w02 | same | `tests/heldout/drafts/ch2.json` | 6 questions, chapter 2 |
| w03 | same | `tests/heldout/drafts/ch3.json` | 6 questions, chapter 3 |
| w04 | same | `tests/heldout/drafts/ch4.json` | 6 questions, chapter 4 |
| w05 | same | `tests/heldout/drafts/ch5.json` | 6 questions, chapter 5 |
| w06-w10 | the corpus, paras.py and the materialized questions of ONE chapter (an auditor never audits its own chapter's writer by construction: the writers are other sessions) | `tests/heldout/audit/ch1-audit.md` to `ch5-audit.md` | per question: does the gold paragraph answer it fully, is any other paragraph a second valid answer, is the note right, is the question self-contained |
| w11 | the repository worktree (it writes no question; told not to open retriever/ or any results file) | `tests/harness/verify_test_set.py`, `tests/harness/README.md` | extend the checks so the held-out file is verified too, with the original 20 questions unchanged |
| integrator | everything else | `tests/heldout/build_heldout.py`, `tests/test-set-heldout.json`, `tests/heldout/README.md`, `tests/heldout/WRITER-RULES.md`, `tests/heldout/paras.py`, `.github/workflows/ci.yml`, docs | materialize the gold blocks and gold chunk ids from the corpus and the chunker output; fix audit defects; CI |

`tests/test-set.json` and Q01 to Q20 are not touched by anyone.

## Phase 3: implementation (after the pre-registration commit; no scored run)
| Worker | Owns | Deliverable |
|---|---|---|
| w12 | `retriever/retriever.py` | the single neighbor-window rule as a second retriever class with the same interface; the baseline class is unchanged |
| w13 | `eval/heldout.py` (new), `eval/README.md` | stdlib-only scorer for a gold set of any size (the 12-of-16 harness is untouched) |
| w14 | `retriever/run_window_measurement.py` (new), `retriever/README.md` | the one-command run: seen set and held-out set, baseline and window rule, artifacts, offline check |
| w15 | `retriever/tests/test_window_rank.py`, `retriever/tests/test_run_window_measurement.py`, `eval/tests/test_heldout.py` (all new) | tests written from the contract |
| integrator | `retriever/output/wp4b/`, docs, evidence, ci.yml, session log | the single scored run and its commit |

## Phase 4: small fixes (after the scored run)
| Worker | Owns | Deliverable |
|---|---|---|
| w16 | `embedder/README.md`, `retriever/retriever.py` (CLI argument handling only), `retriever/tests/test_retriever.py` | stale "CI downloads no model" wording; a negative `--window` exits 2 (usage error) |

One owner per file; no padding; one integrator; fixed merge order within a phase: ascending worker number. A merge conflict means this table is wrong. Reviews: dsh sessions from isolated /tmp dirs on each exact head until no BLOCKER or MAJOR.
