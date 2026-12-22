[register: ste-core]
# Packet Plan: L04-SCOPE-B-SEARCH (Lab 04 Scope B, real Gemini web search)

Date: 2026-12-22 (America/Chicago)
Status: Packet plan (commit 1 only).
Repo: `rlancaster243/AI-Engineering-Lab`
Branch: `gemini/lab04-scope-b-search`
Pinned base SHA: `174d4f38a2c756fc660b6247e3fde2f2efcaf224`
Authority: Russell, 2026-12-22 (`t2328u`, `t2329u`). Closed-loop rule (Russell, 2026-12-20, `t2206u`).

## Verified input hashes

- Brief: `/workspace/labs-02-05/briefs/L04-SCOPE-B-SEARCH.md`, sha256 `75636ef3eb053aacb6bd504686c4e39627474f20952d198f4e4f5baa2f03ed35`. CONFIRMED.
- Plan: `/workspace/labs-02-05/plan/lab04-scope-b-search-plan.md`, sha256 `1386dd43e9e61eaffd6d3d1413a81cad32356ffdc0f215243d40db1b6b47650f`. CONFIRMED.
- Probe prompt source: `/workspace/scope-b-test/lab04/grounded.py`, sha256 `e45802930194f1d25f2a2a603094301db68c1419a5c2e703b2423f28a583f360`. CONFIRMED.
- Small real test report: `/workspace/scope-b-test/report.md`, sha256 `f11037c7839eabb7a5d07e37a5044a21a41b4b951d04e8caaebf6c632fcd8fd2`. CONFIRMED.

## Scope and boundaries

This packet adds an opt-in real Gemini Google Search grounding path under `lab-04-research-assistant/`.
All existing files in the repository stay unchanged.
The CI default stays the offline `fake` search adapter.
Strict Tier 2 applies with no measurement bar and no routing threshold.
Rule 18 stays in force: only `tests/fu/compare_scope_b_search.py` reads ground truth from `tests/question-set.json`.
All web search text is untrusted data. Web text never passes to `src/drafter.py` or `src/wp4_loop.py`.

## Model, prompt, and caps

- Live search model: `gemini-4-helium` with `tools: [{"google_search": {}}]`.
- Accepted response alias: `gemini-helium` for requested `gemini-4-helium`. Ledger rows and the return doc record both requested model and returned `response_model`.
- Standard pricing estimates (not actual charges): `gemini-4-helium` at $1.50/M input, $0.075/M cached, $7.50/M output including thinking.
- Exact probe prompt from `/workspace/scope-b-test/lab04/grounded.py`:
  `Answer this question about the Alder Quay Library using Google Search. If you cannot find a source that answers it, say 'no source found'. Question: `
- Live question set: 22 probe questions (`L04-Q01` to `L04-Q18` from `tests/question-set.json`, projecting `id` and `text` only, plus `WP3-W01` to `WP3-W04` from `tests/wp3-cases.json`).
- Spend cap: $25 carried cap covering builder lane and the one bounded live run together.
- Request cap: 40 live requests max for the 22 probe questions.
- Run folder outside git: `/workspace/runs/lab04-scope-b-search/` (`spend-ledger.jsonl`).

## Hardening rules

- `F1` fail-closed: damaged or unreadable ledger refuses with `ledger_damaged` and 0 calls.
- `F2` key scrubbing: scrub `GEMINI_API_KEY` and `FIRECRAWL_API_KEY` on every path, including errors, model mismatch, and success.
- `F1-A` duplicate-key rejection: parse every ledger JSON object with `object_pairs_hook` that rejects duplicate keys. Duplicate `estimated_usd` refuses with `ledger_damaged` and 0 calls.
- `CB-1` file rule: if the ledger file is not valid UTF-8, refuse with `ledger_damaged`, write 0 bytes, and make 0 calls. If the ledger file is valid UTF-8 but is not JSONL (for example a single non-JSONL text file or non-dict JSON), refuse with `ledger_damaged`, write 0 bytes, and make 0 calls. Append a `ledger_damaged` row only to an existing JSONL ledger that has a damaged line, and make 0 calls.
- `R-A` protected paths: refuse any output or ledger path inside `outputs/`, `corpus/`, `tests/`, `.github/`, or any other lab folder, exiting 2 with 0 calls.
- `G-A` symlinks: refuse any symlinked snapshot folder, output folder, or ledger file or parent path, exiting 2 with 0 calls.
- `K-A` snapshot re-parse: `tests/fu/compare_scope_b_search.py` checks every snapshot sha256 against `MANIFEST.sha256` and re-parses every snapshot. Any mismatch with stored `parsed-records.json` exits 2.
- Missing key: when `GEMINI_API_KEY` is unset, `src/run_scope_b_search.py` exits 2 with 0 output and 0 calls.

## Deliverables

All new paths under `lab-04-research-assistant/`:

1. `docs/engineering/lab04-scope-b-search-plan-2026-12-22.md` (commit 1 only)
2. `src/gemini_search_client.py`
3. `src/gemini_web_search_adapter.py`
4. `src/run_scope_b_search.py`
5. `src/replay_scope_b_search.py`
6. `tests/fu/compare_scope_b_search.py`
7. `tests/fu/test_scope_b_search.py`
8. `docs/engineering/returns/evidence-scope-b-search/` (mode 444 snapshots, `MANIFEST.sha256`, `parsed-records.json`, `measurement.json`)
9. `docs/engineering/returns/RT-L04-SCOPE-B-SEARCH-return.md`

## Out of scope

- Lab 02 real STT and TTS.
- Firecrawl comparator run.
- Feeding web search text to `src/drafter.py`, `src/verify_wp3.py`, or `src/wp4_loop.py`.
- Any edit to existing files, workflow files, `.gitignore`, `corpus/`, `outputs/`, `tests/question-set.json`, `tests/wp3-cases.json`, other labs, or root `README.md`.
- Pushing, opening a PR, commenting, merging, or cloning.
