[register: ste-core]
# Lab 04 WP-4 pre-registration (Scope A only)

Brief `L0205-W4-L04-WP4`, sha256 `6fa2a9271c35359d95803deffa46f46c86e402a723f4ee6a26e231d6c89958d1`. Plan `/workspace/labs-02-05/plan/02-full-plan.md`, sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`. Builder Gemini Bot. Branch `gemini/lab04-wp4`, base `0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1`. This form is the first commit after the base. It is committed before any WP-4 code and before the first scored run. A later change to this protocol, or a change to the adapter, the fetch step, the drafter, or the verifier after results are seen, goes in the return as a deviation with a reason.

**CONFIRMED** The brief hash and the plan hash match. The worktree HEAD is the pinned base. **OBSERVED** The builder read the merged WP-2 and WP-3 code, the committed WP-2 drafts and log, and the WP-3 results summary. **HELD** The contract, the fetch rule, the log format, and the expected results below are fixed before the build. **OPEN** The real search pick, tier confirmation, and measurement bars stay Russell's decisions. Strict Tier 2 applies in the meantime.

## 1. Scope (fixed)

- Build Scope A only: the adapter layer, before the dependency pick. Do not build Scope B. Add no real search engine, no real dependency, no package, and no model weights.
- Use stdlib Python and local files only. No network, no paid service, no public endpoint, no GPU.
- Do not change `src/wp2_loop.py`, `src/fake_search.py`, `src/run_wp2.py`, `src/compare_wp2.py`, `src/run_wp3.py`, `src/verify_wp3.py`, `src/safety_wp3.py`, `src/score_wp3/`, or `src/drafter.py`. The WP-4 path imports them. If a change to one of them becomes necessary, record it as a deviation.
- Rule 16 and rule 17 files stay unchanged.
- Rule 18: only the scoring script reads the ground truth in `tests/question-set.json`. The adapter, the selector, the fetch step, the WP-4 loop, the drafter, and the unit tests do not open that file for ground truth. The WP-4 question loader projects only `id` and `text`.

## 2. Adapter contract (fixed)

- Module `src/search_adapter.py`. An adapter has a `name` attribute and a `search(query)` method.
- `search(query)` returns a list of at most 10 hit records. Each hit is a dict with exactly the keys `source`, `start_line`, `end_line`, `score`, and `text`. `source` is a manifest-listed file name. `start_line` and `end_line` are integers, 1-based, inclusive, with `1 <= start_line <= end_line`. `score` is a number. `text` is the snippet.
- Hit order: score descending. For equal scores, source name ascending, then `start_line` ascending. The order is stable for equal scores.
- An adapter error does not raise out of the WP-4 path. The path catches any exception from `search(query)` and also treats a malformed result as an error. It records an error record with `adapter`, `question_id`, and `reason`. The question gets no hits and no fetches, so the draft abstains. The command still exits 0, because a mismatch is a recorded result.
- `FakeSearch` implements the interface as it is. It already returns the hit fields and the order above.
- The contract tests in `tests/wp4/test_adapter_contract.py` define a reusable mixin. Each shipped adapter runs the mixin. The mixin checks the hit fields, the key set, the stable order, the hit limit, and the error behavior.

## 3. Selector (fixed)

- `select_adapter(name, corpus)` returns the adapter for `name`. Registered names: `fake` (the `FakeSearch` adapter). The default is `fake` until Russell makes the pick.
- An unknown name returns an error record with a reason. It does not crash. The command exits 1 only for a usage error of this kind, and it writes no output.
- The return records the adapter that each run used.

## 4. Fetch rule (fixed)

- For each question, the WP-4 path fetches the full source for each distinct hit source, in first-hit order. It uses `Corpus.fetch`, which checks the bytes against `corpus/MANIFEST.sha256`.
- A fetch that fails the manifest check, or that names an unsafe or unlisted source, is logged with `manifest_ok` false and a reason. The failed source is not passed to the drafter. The command continues and exits 0.
- The drafter receives only `FetchedSource` objects. A snippet alone never supports a claim. The snippet text in a hit is not passed to the drafter.
- A citation names a source and a passage. A citation counts as fetched only when the log shows a successful fetch of that source in the same question group, after that question's search.

## 5. Log format (fixed)

- File `outputs/wp4-search-fetch-log.jsonl`. One JSON object per line, UTF-8, newline `\n`.
- Each record has `adapter`, `question_id`, `sequence`, and `event`. `sequence` starts at 1 and increases by 1 across the file.
- Event `search`: `query`, `results` (the hit list).
- Event `search_error`: `query`, `reason`.
- Event `fetch`: `source`, `sha256`, `manifest_ok`, and `reason` when `manifest_ok` is false.
- Each question group is contiguous: its search record, then its fetch records. Each fetch names a source that is in that group's search hits. This ties each fetch to its question (FU-WP2-4).
- The WP-4 path also writes a WP-3-compatible view of the same records, without the `adapter` field and without `search_error` records, for the unchanged verifier. A `search_error` question has no search record in the view, so the verifier records a missing search and gives no support.

## 6. One command and outputs (fixed)

- Command from the repo root: `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-04-research-assistant/src/run_wp4.py . [--adapter NAME]`.
- It runs the 18 WP-1 questions and the WP-3 cases through the selected search path, the fetch step, the unchanged drafter, the unchanged WP-3 verifier, conflict checks, and safety checks, and the WP-4 scoring script.
- Outputs: `outputs/wp4-drafts.json`, `outputs/wp4-search-fetch-log.jsonl`, `outputs/wp4-verifier.json`, and `outputs/wp4-results.json`.
- The scoring script `src/score_wp4/` reuses the WP-3 scorer for the claims and conflicts counts. For each search path it records claims `supported`/`total` and conflicts `found`/`present`, separately for the 18 baseline questions and for the WP-3 cases. It sets no bar. It never writes one blended score.
- The scoring script lists each citation in a WP-4 draft whose source the log does not show as fetched in that question group (`citations_without_fetch`). It also lists each fetch that is outside its question group or that names a source not in that group's hits.

## 7. Expected results (fixed before the first scored run)

- With the default `fake` adapter, the WP-4 drafts for the 18 questions are byte-identical to the committed `outputs/wp2-drafts.json`, apart from file formatting. The WP-4 log, without the `adapter` field, is equal to the committed `outputs/wp2-search-fetch-log.jsonl`.
- Baseline questions: claims 18/18 supported, conflicts 3/3 found, mismatch ids none.
- WP-3 cases: claims 11/11 supported, conflicts 0/3 found, mismatch ids none. These are the committed WP-3 values. The WP-3 cases include planted defect drafts, so 0/3 is the expected recorded value.
- `citations_without_fetch`: empty.
- FU-WP3-3: `WP3-W03` and `WP3-W04` are expected to keep the positive answers and `supports` verdicts on the new path. `WP3-W01` and `WP3-W02` are expected to abstain. This is a record, not a bar.
- Two runs of the WP-4 command give byte-identical outputs.
- The WP-1, WP-2, and WP-3 checks and outputs stay as on the base.

## 8. Can-fail proof (fixed)

- In a scratch copy, make one draft cite a source that the log does not show as fetched for that question. The scoring script must list that citation, and a unit test must fail when the check is removed.
- In a scratch copy, change one corpus source so that its bytes fail the manifest check. The fetch step must log `manifest_ok` false, and the drafter must not use that source.
