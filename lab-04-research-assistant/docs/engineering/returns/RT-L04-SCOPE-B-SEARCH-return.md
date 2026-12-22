[register: ste-core]
# Return: L04-SCOPE-B-SEARCH (Lab 04 Scope B, real Gemini web search)

Date: 2026-12-22 (America/Chicago)
Verdict: **HELD**
Seat: Gemini Bot (`gemini-4-helium` primary, `gemini-4-neon` advisor)
Repo: `rlancaster243/AI-Engineering-Lab`
Branch: `gemini/lab04-scope-b-search` (local only, not pushed, no PR)
Pinned base SHA: `174d4f38a2c756fc660b6247e3fde2f2efcaf224`

## 1. Intake and scope check

This assignment belongs to Gemini Bot as builder for `L04-SCOPE-B-SEARCH`. CONFIRMED.
In scope: the opt-in Gemini web search client, adapter, live runner, offline replay, compare script, and offline unit tests. CONFIRMED.
In scope: one bounded live run on the 22 probe questions, mode-444 snapshots, `MANIFEST.sha256`, `parsed-records.json`, `measurement.json`, packet plan, and this return. CONFIRMED.
Out of scope: Lab 02 speech, Firecrawl comparator, and passing web text to `src/drafter.py` or `src/wp4_loop.py`. CONFIRMED.
Out of scope: edits to existing files, workflows, `.gitignore`, `corpus/`, `outputs/`, question files, other labs, root `README.md`, pushing, PRs, commenting, merging, or cloning. CONFIRMED.

## 2. Verified input hashes

| Artifact | Path | sha256 | Status |
|---|---|---|---|
| Brief | `/workspace/labs-02-05/briefs/L04-SCOPE-B-SEARCH.md` | `75636ef3eb053aacb6bd504686c4e39627474f20952d198f4e4f5baa2f03ed35` | CONFIRMED |
| Plan | `/workspace/labs-02-05/plan/lab04-scope-b-search-plan.md` | `1386dd43e9e61eaffd6d3d1413a81cad32356ffdc0f215243d40db1b6b47650f` | CONFIRMED |
| Probe prompt source | `/workspace/scope-b-test/lab04/grounded.py` | `e45802930194f1d25f2a2a603094301db68c1419a5c2e703b2423f28a583f360` | CONFIRMED |
| Small real test report | `/workspace/scope-b-test/report.md` | `f11037c7839eabb7a5d07e37a5044a21a41b4b951d04e8caaebf6c632fcd8fd2` | CONFIRMED |

## 3. Files touched (new files only, 0 existing files modified)

All new files sit under `lab-04-research-assistant/`. CONFIRMED.

- `lab-04-research-assistant/docs/engineering/lab04-scope-b-search-plan-2026-12-22.md` (commit 1 only)
- `lab-04-research-assistant/src/gemini_search_client.py`
- `lab-04-research-assistant/src/gemini_web_search_adapter.py`
- `lab-04-research-assistant/src/run_scope_b_search.py`
- `lab-04-research-assistant/src/replay_scope_b_search.py`
- `lab-04-research-assistant/tests/fu/compare_scope_b_search.py`
- `lab-04-research-assistant/tests/fu/test_scope_b_search.py`
- `lab-04-research-assistant/docs/engineering/returns/evidence-scope-b-search/snapshots/L04-Q01.json` through `L04-Q18.json` (18 files, mode 444)
- `lab-04-research-assistant/docs/engineering/returns/evidence-scope-b-search/snapshots/WP3-W01.json` through `WP3-W04.json` (4 files, mode 444)
- `lab-04-research-assistant/docs/engineering/returns/evidence-scope-b-search/snapshots/MANIFEST.sha256` (mode 444, sha256 `b20cd6e3115575e77961d9b6e2e867f64e5333c432283e484788372627260aca`)
- `lab-04-research-assistant/docs/engineering/returns/evidence-scope-b-search/parsed-records.json` (sha256 `35038110afba046f31d1db2393b772f7cf5880a9f3dba8bcd1c9afc4f9284d6b`)
- `lab-04-research-assistant/docs/engineering/returns/evidence-scope-b-search/measurement.json` (sha256 `cf44d8dea8dc418edb5a49b788fba5e891b607df18b435a7b80cd70a17224e81`)
- `lab-04-research-assistant/docs/engineering/returns/RT-L04-SCOPE-B-SEARCH-return.md` (this file)

Outside git:
- `/workspace/runs/lab04-scope-b-search/spend-ledger.jsonl` (sha256 `475b859b76e3c82e96960d00ecf2f1983d3e72fc805d0ee1720886bfb1ab66a6`)

## 4. Live search run vs 2026-12-21 probe comparison

The bounded live run executed `src/run_scope_b_search.py` on 2026-12-22 at 3:25 PM CT for all 22 probe questions (`L04-Q01` to `L04-Q18` and `WP3-W01` to `WP3-W04`). OBSERVED.
Requested model: `gemini-4-helium`. Returned `response_model` on all 22 calls: `gemini-helium`. CONFIRMED.
Calls used: 22 of 40 request cap (22 ok, 0 errors). CONFIRMED.

| Metric | Live run (2026-12-22) | Wilson 95% CI | Probe baseline (2026-12-21) | Comparison |
|---|---|---|---|---|
| "no source found" | 22/22 (1.0000) | [0.8513, 1.0000] | 22/22 [0.8513, 1.0000] | Exact match (0 difference) |
| Corpus ground truth matches | 0/22 (0.0000) | [0.0000, 0.1487] | 0/22 [0.0000, 0.1487] | Exact match (0 difference) |
| Manifest corpus source hits | 0/22 (0.0000) | [0.0000, 0.1487] | n/a (expected 0) | Matches contract (0 hits) |
| Questions with search queries | 16/22 (0.7273) | [0.5185, 0.8685] | n/a | 16 issued queries, 6 answered directly |
| Total search queries | 26 | n/a | 32 | 6 fewer queries (live web search is non-deterministic) |

Strict Tier 2 applies. No measurement bar and no routing threshold apply. CONFIRMED.

## 5. Advisor review and hardening verification

- `gemini-4-neon` advisor review: Round 1 fixes applied in commit `d9a335d` and WP-2 Rule 18 fixture fix applied in commit `d4f4520`. Both `advisor-2` and `advisor-3` returned `VERDICT: CLEAN (0 findings)`. CONFIRMED.
- Clean-export offline tests under `unshare -rn` with keys unset: all 7 folders pass (198 tests: 181 existing + 17 new). `check_question_set.py`, `run_wp2/3/4.py`, and `check_fu_opposing.py` pass. CONFIRMED.
- Clean-export integrity: all 4 can-fail proofs pass, 14 protected files stay byte-identical to `174d4f38`, and 0 secret leaks exist. CONFIRMED.
- Ledger hardening verified: `F1` fail-closed, `F1-A` duplicate-key rejection with `object_pairs_hook`, and `CB-1` keeping non-UTF-8 and non-JSONL files untouched (0 bytes written). CONFIRMED.
- Path and key hardening verified: `F2` scrubs `GEMINI_API_KEY` and `FIRECRAWL_API_KEY` everywhere, `R-A` refuses protected paths, and `G-A` refuses symlinks. CONFIRMED.
- Replay and Rule 18 verified: `K-A` exits 2 on snapshot mismatch, missing `GEMINI_API_KEY` exits 2 with 0 output, and runtime `sys.addaudithook` enforces Rule 18. CONFIRMED.
- Offline replay (`src/replay_scope_b_search.py`) and compare (`tests/fu/compare_scope_b_search.py`) pass under `unshare -rn` with `GEMINI_API_KEY` and `FIRECRAWL_API_KEY` unset on the committed snapshots (0 calls). CONFIRMED.

## 6. Spend estimates vs $25 carried cap

All dollar figures below are estimates at Standard rates with cached tokens at the cached rate, not actual charges. Pricing source: `gemini-standard-2026-12-13` from `https://ai.google.dev/gemini-api/docs/pricing` and Russell 2026-12-20 10:48 AM CT.

| Component | Model | Calls | Input tokens | Cached tokens | Output tokens (incl. thinking) | Estimated USD |
|---|---|---|---|---|---|---|
| Builder primary | `gemini-4-helium` | 47 | 571,925 | 370,779 | 77,999 | $0.914520 |
| Builder advisor | `gemini-4-neon` | 22 | 239,773 | 112,319 | 52,980 | $1.193910 |
| Live search run | `gemini-4-helium` (`gemini-helium`) | 22 | 5,725 | 0 | 15,032 | $0.121328 |
| **Total** | | **91** | **817,423** | **483,098** | **146,011** | **$2.229758** |

Total estimated spend is $2.229758 of the $25.00 carried cap (8.9%). CONFIRMED.

## 7. Limits and out-of-scope follow-ups

Limits:
- The Alder Quay Library corpus is fictional and does not exist on the public web. Real web search cannot improve Lab 04 answer counts on this corpus. CONFIRMED.
- This is one bounded live run of 22 questions. Live web results and search query counts change over time. OBSERVED.
- Grounding redirect URIs (`vertexaisearch.cloud.google.com`) can expire over time. Snapshots freeze titles and URIs on 2026-12-22. OBSERVED.
- Dollar totals are Standard-rate estimates, not actual GCP billing charges. CONFIRMED.

Out-of-scope follow-ups:
- Root `README.md` update (next packet in Russell's sequence). OPEN.
- Public or real-world corpus for real web search evaluation if Russell wants web search to answer real questions. OPEN for Russell.
- Optional Firecrawl search API comparator run. OPEN.
- Delivery Engineer push, PR creation, CI check run, and CodexBot second read. OPEN.
