# Audit — `tests/a1-record.md` against the rag-system-GPT-OSS source read

**Auditor:** w06. **Method:** read-only inspection (`cat`, `sed`, `grep`, Python JSON read); no source file was run, no git, no network.
**Sources checked:** `lab-01-document-assistant/tests/a1-record.md` (22 lines); `.inputs/rag_chain.py` (127 lines); `.inputs/retrieval.py` (66 lines).
**Not available here:** repo/commit metadata, `rag_app/models.py`, `rag_app/config.py`, `rag_app/vectorstore.py`, ingest/chunker code, `requirements`. Claims depending on those are marked NOT SUPPORTED by the two supplied files, not proven false.

## Claim-by-claim check of code statements in `a1-record.md`

| # | Claim (a1-record line) | Evidence in `.inputs/` | Verdict |
|---|---|---|---|
| 1 | Prompt asks for `[source: filename, type, location]` (L14) | `rag_chain.py:22` exact string | **SUPPORTED** |
| 2 | `format_sources` location rule: `Page N` → `Cell N` → `Title: ...` → `N/A` (L15) | `retrieval.py:55-62`; keys are `page`, `cell_index`, `title` | **SUPPORTED** |
| 3 | Same location rule applies to the prompt context the model sees (L15) | Prompt context is built by `format_documents` (`rag_chain.py:98`, template `26-31`, prompt `101`), which has only `page` → `cell_index` → `N/A` (`rag_chain.py:50-55`); no `title` branch | **NOT SUPPORTED** |
| 4 | There is no chapter or section key (L16) | `grep` of both files: metadata reads are only `source`, `file_type` (`rag_chain.py:47-48`; `retrieval.py:49-50`), `page`/`cell_index` (`rag_chain.py:52-55`; `retrieval.py:55-58`), `title` (`retrieval.py:59-60`); no `chapter`/`section` key | **SUPPORTED** |
| 5 | Plain-text Gutenberg corpus location would likely be `N/A` (L16) | Only the conditional default is in the files (`rag_chain.py:51-55`; `retrieval.py:55-62`); whether ingest adds page/title metadata is in code not supplied. Hedged with "likely" | **NOT SUPPORTED** by supplied files |
| 6 | `format_sources` returns each chunk's first 200 chars as `snippet` (L17) | `retrieval.py:51`: `page_content[:200] + "..."` if `len > 200`, else full `page_content`; return is a list of dicts with `filename`, `file_type`, `snippet`, `location` (`retrieval.py:44-62`) | **SUPPORTED** (see F5) |
| 7 | Sources list shows chunk openings, not the exact supporting passage (L17) | `retrieval.py:51` truncates to a 200-char prefix; `sources` is that output (`rag_chain.py:121,125`) | **SUPPORTED** |
| 8 | Default answer model is Groq GPT-OSS (L7) | Docstring "defaults to Groq GPT-OSS" (`rag_chain.py:79`); `get_llm` import/call (`rag_chain.py:11,104`) | **SUPPORTED** at docstring level |
| 9 | Model is GPT-OSS **20B**, hosted/managed, needs `GROQ_API_KEY` (L7-8) | None of "20B", `GROQ_API_KEY`, or hosted/managed appears in the two files; `get_llm`/config are in unread modules | **NOT SUPPORTED** by supplied files |
| 10 | Citations are produced by the hosted model (L9) | Prompt asks the model to cite (`rag_chain.py:22`); model is the chain component (`107-118`); answer returned as-is (`123-126`); whether it obeys is unobserved (L18) | **SUPPORTED** structurally |
| 11 | A retrieval-only run needs no key (L9) | Retrieval calls `get_vectorstore()` (`retrieval.py:9,28`); embedder/config not supplied | **NOT SUPPORTED** by supplied files |
| 12 | Needs a pip install of CPU torch and a model download (L10) | Not in the two files; no requirements or model config supplied | **NOT SUPPORTED** by supplied files |
| 13 | Files are `rag_app/rag_chain.py` and `rag_app/retrieval.py` (L13) | Imports `rag_app.retrieval` (`rag_chain.py:12`), `rag_app.config`, `rag_app.vectorstore` (`retrieval.py:8-9`) support package name; exact directory prefix not in copies | **SUPPORTED** indirectly |

**Non-code claims checked:** repo URL/commit/public (L6) not verifiable here. The plan's A-1 question is the refund-policy question (L21): supported by `05-work-packets-and-returns.md:143-144`; it is stale under DEV-1 (`deviations.md:17`) and "refund" occurs 0 times in the Gutenberg excerpt. Q05 (L22) exists, its question is "What does Mr. Enfield call the place with the door, and why?", and its reference note/gold passage contain "Black Mail House" (`test-set.json:116,126`).

## Judgment

**Is "NOT RUN" consistent with WP-1 field 7 and the stated rules?** Yes. Field 7 requests the A-1 test (`05-work-packets-and-returns.md:143-144`), but the same packet excludes model calls from WP-1 (`:131`), CE-1 has no live credential (`:91-92`) and denies egress except model calls the user already uses, gated by ER-4/ER-5 (`:96-98`). TR-1 allows no new paid service and only already-held model access (`01-frame-and-understand.md:39-40`); TH-3 commits no spend (`03-contracts-and-invariants.md:280`). The supplied chain defaults to Groq GPT-OSS (`rag_chain.py:79`) and calls `get_llm()` (`:104`). `GROQ_API_KEY` is unset in this session (read-only env check). NOT RUN and label UNTESTED are therefore consistent; the record's reason is sound, though cited to an external "brief" rather than the packet itself (F6).

**Any claim stronger than a code read can support?** Yes, but bounded: L15's location rule is stated once for both the prompt and the sources list, while the prompt path (`format_documents`) lacks the `title` branch; L16's "likely N/A" needs unread ingest metadata; L7-10's 20B/key/torch details need unread model/requirements files; L9's "retrieval-only needs no key" needs the unread embedder config. The record appropriately labels the section a static code read and says model output was not observed, so it does not pass the code read off as an A-1 result.

**Missing.** (a) The prompt path `format_documents` is never named, and its location behavior differs from `format_sources`. (b) The LLM context receives full `doc.page_content` (`rag_chain.py:59-60`); the 200-char truncation is only in the returned `sources` list (`retrieval.py:51`). This distinction matters to whether an answer can cite an exact passage. (c) The field-7 request vs field-3 "no model calls" exclusion and the plan citations for NOT RUN are not recorded in `a1-record.md`.

## Findings

| ID | Severity | Finding | Evidence |
|---|---|---|---|
| F1 | **MAJOR** | L15 conflates the prompt location rule with the sources-list location rule and never names `format_documents`. A title-only chunk yields `Title: ...` in the sources list (`retrieval.py:59-60`) but `N/A` in the prompt (`rag_chain.py:50-55`). | `a1-record.md:15`; `.inputs/rag_chain.py:50-55,98`; `.inputs/retrieval.py:55-62` |
| F2 | MINOR | L16's "would likely be `N/A`" is not established by the two files; it depends on ingest metadata not supplied. Only the conditional default is shown. | `a1-record.md:16`; `.inputs/rag_chain.py:51-55`; `.inputs/retrieval.py:61-62` |
| F3 | MINOR | L7-10 claims 20B, hosted/managed, `GROQ_API_KEY`, and CPU torch/model download; none are in the two files. Only the "Groq GPT-OSS" docstring is supported. | `a1-record.md:7-10`; `.inputs/rag_chain.py:79,104`; no models/config/requirements supplied |
| F4 | MINOR | L9 says a retrieval-only run needs no key; `retrieve_documents` uses `get_vectorstore()` whose embedder/config is unread, so even that assumption is unverified. | `a1-record.md:9`; `.inputs/retrieval.py:9,28` |
| F5 | MINOR | L17 omits that `format_sources` returns a dict per chunk with `filename`, `file_type`, `snippet`, `location`, and that `snippet` appends `"..."` when over 200 chars (203 chars). | `a1-record.md:17`; `.inputs/retrieval.py:48-62,51` |
| F6 | MINOR | The NOT RUN reason cites an external "brief" but not the packet's own basis: WP-1 no model calls, CE-1 no credential/egress gate, TR-1 no new paid service, TH-3 no cost. The field-7 request vs field-3 exclusion conflict is unnamed. Conclusion still holds. | `a1-record.md:7-10`; `05-work-packets-and-returns.md:91-98,114,131,143-144`; `01-frame-and-understand.md:39-40`; `03-contracts-and-invariants.md:280` |
| F7 | MINOR | Missing: the model's prompt receives full `doc.page_content`; only the returned `sources` snippet is truncated to 200 chars. Relevant to judging whether the model could cite an exact passage. | `a1-record.md:17-18`; `.inputs/rag_chain.py:59-60`; `.inputs/retrieval.py:51` |
| F8 | NIT | "No Groq key is present on the shared box" was verifiable only as far as this session's environment (`GROQ_API_KEY` unset), not the whole box; "none was requested" is outside the files. | `a1-record.md:8`; read-only env check |

AUDIT RESULT: 8 findings (0 BLOCKER, 1 MAJOR)
