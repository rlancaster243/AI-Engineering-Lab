# WP-4 partition (committed before the workers start)

Branch `deepseek/lab01-wp4` from main 739e62d. Workers branch from the head that contains this file: `deepseek/lab01-wp4-wNN` in `/workspace/swarm/wt/deepseek/ai-eng-lab-wp4-wNN`. One owner per file; no padding; one integrator; fixed merge order w01, w02, w03, w04. A merge conflict means this table is wrong: fix the table, do not hand-merge.

| Worker | Owns (under lab-01-document-assistant/) | Why a separate worker |
|---|---|---|
| w01 | retriever/retriever.py | the retriever (embed question, rank, display window, recorded query vectors, CLI) |
| w02 | eval/harness.py, eval/README.md | the fixed eval harness, independent of the retriever (stdlib only) |
| w03 | retriever/run_measurement.py, retriever/vector_check.py, retriever/README.md | the one-command driver, the cosine checks and the modes |
| w04 | retriever/tests/test_retriever.py, retriever/tests/test_vector_check.py, retriever/tests/test_run_measurement.py, retriever/tests/test_committed_artifacts.py, eval/tests/test_harness.py | tests written from the contract |
| integrator | retriever/output/*, retriever/tests/test_pins.py, docs/engineering/* (this file, the contract, deviations, RT-4, session log, evidence), .github/workflows/ci.yml, README.md | artifacts come from one run of the finished code; docs; CI |

Not owned by anyone: `chunker/`, `embedder/`, `store/`, `tests/` (read-only for WP-4; the protocol pins the store hashes).
