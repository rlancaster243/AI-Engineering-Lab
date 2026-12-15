# WP-3 partition (committed before any worker starts)

Authority: Mesh brief 10:39 AM CT Dec 15 2026 (WP-3; up to 20 workers, each with its own worktree and branch, disjoint partition committed first, one owner per file, no padding, one integrator, fixed merge order). Scope: WP-3 only (embedder + store); nothing from WP-4 or later. Branch: `deepseek/lab01-wp3` from main `afe595c`. Contract: `lab01-wp3-contract.md` (binding on all workers).

## Why four workers
The embedder, the store with its ingest, the independent store scanner, and the tests are four separable files groups with fixed interfaces in the contract. The tests are written by a worker who does not write the code (as in WP-2), and the scanner by a worker who does not write the store (it is the PO-4 oracle and must be independent). Fewer workers would merge the checker with the thing it checks; more would be padding (the model pins, CI steps, the committed store, docs and the return are the integrator's).

| Worker | Branch | Owns (exactly) |
|---|---|---|
| w01 | `deepseek/lab01-wp3-w01` | `lab-01-document-assistant/embedder/embedder.py`, `.../embedder/fetch_model.py`, `.../embedder/README.md` |
| w02 | `deepseek/lab01-wp3-w02` | `lab-01-document-assistant/store/store.py`, `.../store/ingest.py`, `.../store/README.md` |
| w03 | `deepseek/lab01-wp3-w03` | `lab-01-document-assistant/store/store_scan.py`, `.../store/tests/test_store_scan.py` |
| w04 | `deepseek/lab01-wp3-w04` | `lab-01-document-assistant/embedder/tests/test_embedder.py`, `.../store/tests/test_store.py`, `.../store/tests/test_ingest.py`, `.../store/tests/test_committed_store.py`, `.../store/tests/test_live_model.py` |
| integrator | `deepseek/lab01-wp3` | everything else: `embedder/model-manifest.json`, `embedder/requirements.txt`, `embedder/requirements-lock.txt`, `store/output/`, `.github/workflows/ci.yml` (added steps only), the lab `README.md`, `docs/engineering/` (deviations, contract, partition, wp3 notes, RT-3, evidence, session log) |

No file has two owners. Merge order: w01, w02, w03, w04 (`--no-ff`). A conflict means this table is wrong: fix the table, never hand-merge. Fix rounds go to the file's owner.
