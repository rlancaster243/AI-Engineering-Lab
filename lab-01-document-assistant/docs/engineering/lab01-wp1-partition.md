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
The partition has no worker for the corpus download or the plan records: both are finished and hash-checked by w00 (not redone). It has none for CI: `.github/workflows` is off-limits without Russell's own word, and the repo has no CI.

## Integration order
w01, w02, w03, w04, w05, w06, merged into `deepseek/lab01-wp1` by the single integrator with `git merge --no-ff`. A conflict means the partition was wrong: fix the partition in a new commit and redo that worker's change on its own paths.

## Deviation from "partition is the first commit"
Two w00 commits were made before the swarm instruction; this partition is the first commit of the swarm phase. Before anything was pushed, the branch was rebased onto `origin/main` (2ca29f0, README.md only) at Mesh's word, so those commit ids changed. No pushed history was rewritten.
