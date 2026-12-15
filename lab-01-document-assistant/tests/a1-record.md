# A-1 — does rag-system-GPT-OSS cite an exact passage?

**Result: NOT RUN.** Label: UNTESTED. Assumption A-1 ("rag-system does not already cite exact passages", [INFERRED]) is unchanged.

## Why not run
- The system is `rlancaster243/rag-system-GPT-OSS` @ `e04fefb89da9259e6ac2a3959b85a961c144067f` (public). Its answers come from
  GPT-OSS 20B through the **Groq API**, a hosted, managed service that needs a `GROQ_API_KEY`. The brief forbids running A-1 if it needs
  a managed or paid service. No Groq key is present on the shared box, and none was requested.
- Citations are produced by that hosted model, so a retrieval-only run (which needs no key) would not test what A-1 asks.
- It also needs a pip install of CPU torch and a model download, which is not a reason on its own; the hosted generator is.

## Static code read (OBSERVED in code; not an A-1 result)
Read of `rag_app/rag_chain.py` and `rag_app/retrieval.py` at the commit above. Nothing was executed.
- The prompt asks the model to cite as `[source: filename, type, location]`.
- `location` is built from metadata: `Page N` if a `page` key exists, else `Cell N`, else `Title: ...` (sources list), else `N/A`.
  There is no chapter or section key. For a plain-text corpus like the Gutenberg excerpt, location would likely be `N/A`.
- `format_sources` returns each retrieved chunk's first 200 characters as a `snippet`, so the sources list shows chunk openings, not the exact supporting passage.
- This is a code reading only. What the model actually writes was not observed.

## Plan note
The plan's A-1 question is the refund-policy question. That question belongs to a different corpus and is unanswerable over this one.
If A-1 is run later, ask an answerable question from `test-set.json` (for example Q05, "Black Mail House") and check whether the answer cites chapter and the exact paragraph.
