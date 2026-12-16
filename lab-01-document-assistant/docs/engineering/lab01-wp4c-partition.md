# WP-4c partition (steps 1 and 2; committed before any worker starts)

Authority: brief from Orchestrator · Mesh, 4:32 PM CT Dec 15 2026, relaying Russell's option A pick at 4:31 PM CT. Verified before starting with gh and git: PR #5 is MERGED (merged 22:32 UTC = 4:32 PM CT, merge commit 4bfb78b38d111bc1af8e479e970a8a8337a34ac1) and origin/main is 4bfb78b. Branch `deepseek/lab01-wp4c` from 4bfb78b. This dispatch covers steps 1 and 2 only: the fresh question set and the pre-registration. No retrieval comparison, no scoring, no new embedder download or run. Nobody scores the fresh set until step 5.

## Order of commits (provable from git ancestry)
1. This commit (partition, writer and auditor rules, exclusion list, assignments, sealing script, the sealed input manifest of the writers). Writers start only after it exists (that they did rests on the raw dsh log start times on the Mesh computer; the committed evidence is that this commit precedes the commit that first contains any draft).
2. Step 1: the fresh set `tests/test-set-fresh.json`, the drafts, the audits, the auditors' sealed manifest, the exported tool-call records, the isolation audit and its output, the verifier extension, the CI steps, the doc with the file's sha256.
3. Step 2: the pre-registration `docs/engineering/wp4c-preregistration.md`.
Fix commits found by review may follow; each says what it fixes. Nothing after step 2 may change a candidate, a parameter, k, the selection rule, the pass line or a prediction.

## Why the fresh set is not 6 questions per chapter (recorded as DEV-29)
The WP-4b rule (6 per chapter, 2 per third, gold at least 25 words) cannot be met again: the 16 seen golds and the 30 held-out golds use 46 paragraphs, and only 33 paragraphs of at least 25 words are still unused (chapter 1: 3, chapter 2: 14, chapter 3: 0, chapter 4: 6, chapter 5: 10). The gold floor is therefore lowered to 20 words (45 unused paragraphs: 7, 17, 0, 7, 14), the fresh set must not reuse any of the 46 gold paragraphs (that is the point of fresh), and chapter 3 gets no question: every chapter 3 paragraph of at least 20 words is already a gold paragraph, and the unused ones (7 to 18 words) are short turns, mostly dialogue that cannot carry a question with exactly one answering paragraph. The quotas below add up to 30; a writer may write fewer if the rules cannot be met honestly, so the final count is "about 30" and is recorded as built.

## Phase 1: question writers and auditors (isolated directories, corpus only)
Directories under `/tmp/lab01-wp4c-ho/`; the file list of each is sealed in `tests/fresh/isolation/inputs-manifest-writers.json` (sha256 of every file, each byte-identical to a committed repository file) before any session starts. The directory `/tmp/lab01-wp4c-ho/` also holds `CANARY.txt`, a file whose token must appear in no session record.

| Worker | Isolated dir sees exactly | Assignment | Owns (output, copied by the integrator) |
|---|---|---|---|
| w01 | RULES.md, EXCLUDE.txt, paras.py, corpus excerpt | chapter 1, paragraphs 1 to 28, 6 questions | `tests/fresh/drafts/w01.json` |
| w02 | same | chapter 2, paragraphs 1 to 25, 5 questions | `drafts/w02.json` |
| w03 | same | chapter 2, paragraphs 26 to 50, 4 questions | `drafts/w03.json` |
| w04 | same | chapter 4, paragraphs 1 to 18, 6 questions | `drafts/w04.json` |
| w05 | same | chapter 5, paragraphs 1 to 19, 4 questions | `drafts/w05.json` |
| w06 | same | chapter 5, paragraphs 20 to 38, 5 questions | `drafts/w06.json` |
| a01 to a06 | RULES.md (audit rules), paras.py, the corpus excerpt and questions.json of ONE writer (separate sessions; sealed in `inputs-manifest-auditors.json`) | audit w01 to w06 | `tests/fresh/audit/w01-audit.md` to `w06-audit.md` |

## Phase 1 code workers (the repository; they write no question and are told not to open retriever/, any output/ or results file)
| Worker | Owns | Deliverable |
|---|---|---|
| w11 | `tests/harness/verify_test_set.py`, `tests/harness/README.md`, `tests/harness/tests/test_verify_fresh.py` (new) | `--fresh PATH`: checks the fresh file with the held-out checks adapted (no fixed 6 per chapter; gold at least 20 words; no overlap with the 16 seen or the 30 held-out golds; sha256 of the file equals the value recorded in `docs/engineering/lab01-wp4c-fresh-set.md`) |
| w12 | `tests/fresh/isolation_audit.py`, `tests/fresh/tests/test_isolation_audit.py` (new) | the committed audit over the sealed manifests, the exported session records and the final listing; synthetic can-fail tests |
| w13 | `tests/fresh/export_toolcalls.py`, `tests/fresh/tests/test_export_toolcalls.py` (new) | exports each session's model inputs, tool calls and results (truncated, with hash and full-text scan counts) to the committed record |
| integrator | everything else: rules, assignments, `seal_inputs.py`, build script, README, `test-set-fresh.json`, `.github/workflows/ci.yml`, docs, the pre-registration | |

One owner per file; one integrator; fixed merge order within a phase: ascending worker number. A merge conflict means this table is wrong. Reviews: dsh sessions from isolated /tmp dirs on each exact head until no BLOCKER or MAJOR.
