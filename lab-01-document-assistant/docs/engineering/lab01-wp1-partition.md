# WP-1 swarm partition

Authority: Russell, DM t1752u, as relayed by Orchestrator · Mastermind (Mesh), 7:54 AM CT Dec 15 2026: swarms of agents on different work trees, no duplicated effort, no merge conflicts.
Scope is unchanged: WP-1 only, Gutenberg corpus (DEV-1 in `deviations.md`). Written before any worker started. Integration branch: `deepseek/lab01-wp1`.

## Owner w00 (integrator) — work finished before the swarm, not redone
Owns every path that existed when this file was committed, and every later fix to them: `lab-01-document-assistant/README.md`, `docs/engineering/00-state.md` to `05-...md`, `AGENTS.snippet.md`, `deviations.md`, `returns/**`, `tests/README.md`, `tests/test-set.json`, `tests/a1-record.md`, `tests/corpus/**`, and this file.
Deliverable (done): corpus excerpt, 20-question test set, A-1 record (NOT RUN), plan records, return RT-1.
Review findings from workers are applied by w00 as new commits on the integration branch, never by a worker.

## Workers (each a parallel `dsh headless` session on deepseek-flash, reasoning effort high)
Every worker starts from the partition commit, works only in its own worktree, writes only its owned paths, and reads the corpus and test set from that commit.
A worker does not run git; the integrator commits each worker's files to its branch after checking `git diff --name-only` against this table.

| Worker | Worktree | Branch | Owned paths (exclusive) | One deliverable |
|---|---|---|---|---|
| w01 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w01 | deepseek/lab01-wp1-w01 | `lab-01-document-assistant/tests/harness/**` | a stdlib-only Python data-check script that verifies the test set against the corpus excerpt (verbatim text, line ranges, paragraph and chapter numbers, counts, absence checks), plus a short README for it |
| w02 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w02 | deepseek/lab01-wp1-w02 | `lab-01-document-assistant/tests/audit/ch1-answerable-audit.md` | audit of answerable questions Q01-Q07 (gold in chapter 1): is gold unambiguous, is the reference note right, is another passage in the whole excerpt a second valid answer |
| w03 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w03 | deepseek/lab01-wp1-w03 | `lab-01-document-assistant/tests/audit/ch2-answerable-audit.md` | the same audit for Q08-Q11 (gold in chapter 2) |
| w04 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w04 | deepseek/lab01-wp1-w04 | `lab-01-document-assistant/tests/audit/ch3-5-answerable-audit.md` | the same audit for Q12-Q16 (gold in chapters 3, 4, 5) |
| w05 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w05 | deepseek/lab01-wp1-w05 | `lab-01-document-assistant/tests/audit/unanswerable-audit.md` | read the whole excerpt and report whether Q17-Q20 are truly unanswerable from it, and whether each near-miss passage is a fair decoy |
| w06 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w06 | deepseek/lab01-wp1-w06 | `lab-01-document-assistant/tests/audit/a1-record-audit.md` | independent re-read of two files of the rag-system-GPT-OSS repo (copied untracked into the worktree's `.inputs/`) to check every code claim in `tests/a1-record.md` |

No path has two owners. No two workers do the same question or the same file. Audits are findings only: a worker never edits `test-set.json` or any w00 file.
The partition has no worker for the corpus download or the plan records: both are finished and hash-checked by w00 (not redone). It has none for CI: `.github/workflows` is off-limits without Russell's own word, and the repo had no CI when the partition was first written (superseded: Russell approved a CI workflow later, see the addendum at the end of this file).

## Integration order
w01, w02, w03, w04, w05, w06, merged into `deepseek/lab01-wp1` by the single integrator with `git merge --no-ff`. A conflict means the partition was wrong: fix the partition in a new commit and redo that worker's change on its own paths.

## Deviation from "partition is the first commit"
Two w00 commits were made before the swarm instruction; this partition is the first commit of the swarm phase. Before anything was pushed, the branch was rebased onto `origin/main` (2ca29f0, README.md only) at Mesh's word, so those commit ids changed. No pushed history was rewritten.

## Rework round 1 (after the gate verdict REWORK on PR #1 @ 27cf4f2, Mesh and Debug Examiner, 8:50 AM CT Dec 15 2026)

Written before any rework worker started and committed before the data commit. The verdict: Q17, Q19 and Q20 are answered later in the book (raw pg43 lines 1665, 1752, 1988) and Q17 and Q19 are famous trivia, so they are replaced by questions the whole book does not answer; absence is checked against the full cleaned book, which is committed under `tests/corpus/`, and the check goes into the harness.

New commits only on `deepseek/lab01-wp1`; no force-push, no rebase of pushed history. The integrator (w00) owns `test-set.json`, `corpus/pg43-cleaned-full.txt`, `deviations.md`, `tests/README.md`, RT-1, `dsh-session-log.md`, the evidence files and this file. The replacement questions are Q17 (Poole's first name), Q19 (Inspector Newcomen's first name) and Q20 (Mr. Guest's first name); Q18 (year of the Carew murder) is kept. Their schema is fixed in the data commit: each unanswerable question has `absence_scope: "full_book"`, and Q17, Q19, Q20 have `absence_surname_check` {surname, allowed_capitalized_preceding_words}; Q18 keeps `absence_regex`.

| Worker | Worktree | Branch | Owned paths (exclusive) | One deliverable |
|---|---|---|---|---|
| w01 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w01 | deepseek/lab01-wp1-w01 | `lab-01-document-assistant/tests/harness/**` | add the full-book checks to the harness (stdlib only, exit 1 on any failure) |
| w07 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w07 | deepseek/lab01-wp1-w07 | `lab-01-document-assistant/tests/audit/q17-poole-absence-audit.md` | independent absence audit of Q17 against the full cleaned book |
| w08 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w08 | deepseek/lab01-wp1-w08 | `lab-01-document-assistant/tests/audit/q19-newcomen-absence-audit.md` | independent absence audit of Q19 against the full cleaned book |
| w09 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp1-w09 | deepseek/lab01-wp1-w09 | `lab-01-document-assistant/tests/audit/q20-guest-absence-audit.md` | independent absence audit of Q20 against the full cleaned book |

w01 continues its existing branch (fast-forwarded to the new integration head, a descendant of its pushed tip). w02 to w06 are not touched. Q18 is not re-audited by a worker: only its check scope widens (the harness runs its regex over the full book). A-1 (`tests/a1-record.md`, NOT RUN) and DEV-3 are left as they are. The CI workflow was first drafted outside the repo (/workspace/swarm/wt/deepseek/ai-eng-lab-wp1-tools/proposed-ci.yml) because files under .github/workflows need Russell's own approval; he approved it (see the addendum below).
Integration order: w01, w07, w08, w09 into `deepseek/lab01-wp1` with `git merge --no-ff`.

### Addendum: CI workflow (approved)
Russell answered card t134s470 at 9:02 AM CT Dec 15 2026, in his own words: "Yes, add the CI workflow to AI-Engineering-Lab PR #1." (relayed by Mesh). The integrator (w00) owns one more path, committed after this addendum as a separate new commit on `deepseek/lab01-wp1`: `.github/workflows/ci.yml` (the proposed file, unchanged). No worker owns it; it is part of the review loop. It runs on pull_request and on push to main, on ubuntu-latest, with actions/checkout, the runner's stock python3, `permissions: contents: read`, no secrets and no pip, and its only step is the harness command. A-1 (NOT RUN) and DEV-3 are still unchanged.
