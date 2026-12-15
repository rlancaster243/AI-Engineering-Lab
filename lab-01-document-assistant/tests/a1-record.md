# A-1 — does rag-system-GPT-OSS cite an exact passage?

**Result: NOT RUN.** Label: UNTESTED. Assumption A-1 ("rag-system does not already cite exact passages", [INFERRED]) is unchanged.

## Why not run
- The system is `rlancaster243/rag-system-GPT-OSS` @ `e04fefb89da9259e6ac2a3959b85a961c144067f` (public). Its answers come from
  GPT-OSS 20B through the **Groq API**, a hosted, managed service that needs a `GROQ_API_KEY`. The brief forbids running A-1 if it needs
  a managed or paid service. No Groq key was set in the session environment that wrote this record, and none was requested.
- Citations are produced by that hosted model, so a retrieval-only run (which needs no key) would not test what A-1 asks.
- It also needs a pip install of CPU torch and a model download, which is not a reason on its own; the hosted generator is.

## Static code read (OBSERVED in code; not an A-1 result)
Read of `rag_app/rag_chain.py` and `rag_app/retrieval.py` at the commit above. Nothing was executed. The model name (GPT-OSS 20B), the Groq key requirement and the install notes in the section above come from that repo's `README.md` and `.env.example`, which were also read, not from these two code files. That no key is set was checked in the shell environment of the session that wrote this record only.
- The prompt asks the model to cite as `[source: filename, type, location]`.
- Two code paths build a location from chunk metadata. The prompt context (`format_documents`, `rag_chain.py:50-55`) uses `Page N` if a `page` key exists, else `Cell N`, else `N/A`.
  The returned sources list (`format_sources`, `retrieval.py:55-62`) uses `Page N`, else `Cell N`, else `Title: ...`, else `N/A`.
  Neither reads a chapter or section key. What metadata a plain-text chunk carries is set at ingest, which was not read; a chunk with none of those keys gets `N/A`.
- `format_sources` returns each retrieved chunk's first 200 characters as a `snippet` (with `...` appended when longer), so the sources list shows chunk openings, not the exact supporting passage. The prompt context itself receives the full chunk text (`rag_chain.py:59-60`).
- This is a code reading only. What the model actually writes was not observed.

## Plan note
The plan's A-1 question is the refund-policy question. That question belongs to a different corpus and is unanswerable over this one.
If A-1 is run later, ask an answerable question from `test-set.json` (for example Q05, "Black Mail House") and check whether the answer names the passage it relies on. The system has no chapter key, so a chapter in the answer could only come from the passage text itself.

## Decision (Dec 15 2026): live run waived
Russell waived the live A-1 run and the stub result stands: A-1 stays NOT RUN, and the static code read above is its only evidence. Authority: Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026. Recorded as DEV-7 in `docs/engineering/deviations.md`. The text above is unchanged.
