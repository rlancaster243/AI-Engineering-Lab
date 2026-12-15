# WP-2 swarm partition

Authority: Mesh brief 9:53 AM CT Dec 15 2026 (WP-2, up to 20 workers, own worktree and branch each, disjoint partition committed first, one owner per file, no padding, one integrator, fixed merge order). Scope: WP-2 only (the chunker); nothing from WP-3 or later. Branch: `deepseek/lab01-wp2` from main `5a5ef6b` (not stacked on WP-1's branch). Contract: `lab01-wp2-chunker-contract.md` (same commit).

## How many workers, and why only three
The deliverable is one script plus its checks. Three pieces can be written at the same time from the contract without touching each other: the chunker, an independent provenance scanner (the PO-4 oracle), and the tests. No worker is added for the rest (docs, CI, committed output): that work is small and sits with the integrator.

## Owner w00 (integrator)
Owns every other path: `docs/engineering/**` (deviations, decisions, RT-2, this file, the contract, the session log), `chunker/output/**`, `.github/workflows/ci.yml` (extended only by adding steps; Russell approved this file for Lab 01 on card t134s470), the lab `README.md`, `tests/README.md`. It applies review findings as new commits, merges in the fixed order below, generates the committed output after the merge, and runs the reviews. Workers do not run git.

## Workers (each a parallel `dsh headless` session on deepseek-flash, reasoning effort high)
| Worker | Worktree | Branch | Owned paths (exclusive) | One deliverable |
|---|---|---|---|---|
| w01 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp2-w01 | deepseek/lab01-wp2-w01 | `lab-01-document-assistant/chunker/chunker.py`, `lab-01-document-assistant/chunker/README.md` | the chunker, as the contract says |
| w02 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp2-w02 | deepseek/lab01-wp2-w02 | `lab-01-document-assistant/chunker/tests/test_chunker.py` | unit and corpus tests for the chunker, written from the contract (not from w01's code) |
| w03 | /workspace/swarm/wt/deepseek/ai-eng-lab-wp2-w03 | deepseek/lab01-wp2-w03 | `lab-01-document-assistant/chunker/provenance_scan.py`, `lab-01-document-assistant/chunker/tests/test_provenance_scan.py` | the provenance scanner (PO-4 oracle) and its tests (synthetic JSONL only) |

No path has two owners; a worker never edits another owner's file or any file it does not own, and never edits `test-set.json` or the corpus. Because w02 writes tests before the chunker exists in its worktree, it cannot run them; the integrator runs them after the merge and decides, against the contract, whether a failure is a test fault or a chunker fault; the fix goes to the owner of the faulty file in a fix round.

## Integration order
w01, w03, w02, merged into `deepseek/lab01-wp2` with `git merge --no-ff` by the single integrator. A conflict means the partition was wrong: fix the partition in a new commit and redo the change, never hand-merge.

## Not in scope here
Embedding, store, retrieval, generation (WP-3 onward); a chunk-size parameter (PDQ-4 is unanswered; the chunker is paragraph-unit only, ER-2 option a); any workflow file other than `ci.yml`; A-1 (waived, DEV-7).
