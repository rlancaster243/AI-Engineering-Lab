# Deviations from the Lab 01 plan records

The seven plan records in this folder (`00-state.md` to `05-work-packets-and-returns.md`, `AGENTS.snippet.md`) are verbatim copies of the
approved plan, each matching its manifest sha256. They are not edited. Deviations are recorded here instead.

## DEV-1 — corpus changed from Engineering Fidelity chapter 01 to Project Gutenberg

- **What the plan says:** ER-1 (00-state.md) answered 2026-12-12: the starting corpus is Engineering Fidelity chapter 01 (01-fidelity.md, local BRAIN copy).
- **What was done instead:** the WP-1 corpus is Project Gutenberg #43, *The Strange Case of Dr. Jekyll and Mr. Hyde*, chapters 1-5 (9,436 words),
  from the pinned 30-book catalog in `rlancaster243/gutenberg-ngram-vs-transformer` @ `5284a72478394b3eab9bf4b75eaa34336592e2cd`.
- **Authority:** Russell's own words, relayed by Orchestrator · Mastermind (Mesh), DM t1751u, 7:41 AM CT Dec 15 2026: "The source documents should be Gutenberg."
  The corpus change is Russell's decision. The plan records themselves are not revised (they stay verbatim); this entry is where it is recorded.
- **Effects, none decided here:**
  - The provenance unit changes from source + section heading to book + chapter.
  - The plan's "confirm the local copy matches current BRAIN" step does not apply. The corpus copy is checked against a fresh download and the pinned cleaning rules instead.
  - The plan's "~18 pages / 36 headings" corpus description no longer applies. The excerpt is 9,436 words in 5 chapters.
  - The plan text still mentions BRAIN and the refund-policy question in several places (ER-1, DR-1, WP-1 field 7, AGENTS.snippet.md). Those words are unchanged and stale.
  - The 500-page scale-up (WP-7) corpus identity is undecided. This deviation covers only the small corpus.
- **Book and excerpt:** Mesh's brief left the pick to the implementer: Gutenberg #43 is the implementer's pick (not a class B choice; ER-1 is class E). The book #43 pick stands (gate verdict, Mesh and Debug Examiner, 8:50 AM CT Dec 15 2026). The test set uses chapters 1-5 (9,436 words) as the answerable-question excerpt, and the whole cleaned book (25,631 words, `tests/corpus/pg43-cleaned-full.txt`) as the scope of the absence checks for the unanswerable questions.
- **BRAIN:** no BRAIN content was used or kept in this change. A BRAIN-based draft made earlier in the session was deleted before anything was committed or pushed.

## DEV-2 — layout
- The plan says the plan records live "in the Lab 01 folder under docs/engineering/" and the WP-1 write set is `lab-01-document-assistant/tests/`. Both sit under `lab-01-document-assistant/` in this repo, so the path is `lab-01-document-assistant/docs/engineering/`, not a repo-root `docs/engineering/`. Class B; default taken: follow the plan's Lab 01 folder. Moving it is a pure rename.

## DEV-3 — harness script and audits added; swarm
- **Status (Dec 15 2026, 9:53 AM CT):** confirmed by Russell; the checker script stays. See DEV-8. The sentence below saying he had not confirmed it is superseded.
- WP-1 field 3 excludes "no code; no chunker; no model calls". Mesh's brief (DM t1752u relay, 7:54 AM CT) allowed a harness worker to write the verification script and docs, so `tests/harness/verify_test_set.py` (a read-only data check, stdlib only, no model calls) is in the repo. It is not lab-system code. Russell has not confirmed this reading of the exclusion.
- The work was split across six dsh workers plus the integrator under `lab01-wp1-partition.md`. Worker audits are in `tests/audit/` and are findings only.

## DEV-4 — runtime moved to the Mesh computer
- **What the plan says:** the plan's environment is "local" (the user's own machine; for example 00-state.md "Operator: the user | local environment, model access", and "Environment local" in the observed rows of 01-frame-and-understand.md).
- **What was done instead:** WP-1 was built and checked on the Mesh computer (the shared Linux box where the Deepseek Bot agent runs), not on Russell's own machine.
- **Authority:** Russell's word, relayed by Mesh, DM at 7:20 AM CT Dec 15 2026 (his answer to the runtime card). The card text itself was not seen by the implementer; this entry records only what Mesh relayed.
- **Effects:** nothing in WP-1 depends on the machine except where gold passages, hashes and harness runs were produced. The checks are plain stdlib Python over committed files and should give the same result anywhere.

## DEV-5 — A-1 question swap (recorded only; A-1 is not run)
- **Status (Dec 15 2026, 9:53 AM CT):** moot. Russell waived the live A-1 run, so no replacement question is needed. See DEV-7.
- **What the plan says:** the A-1 test asks the existing RAG system (rag-system-GPT-OSS) the refund-policy question "What is our refund policy?" and checks for an exact-passage citation (00-state.md AC-1, 01-frame-and-understand.md DR-1 assumption A-1, 02-decisions.md).
- **Why it does not fit:** the Gutenberg corpus has no refund policy; the question would be unanswerable by construction and would test refusal, not citation.
- **Replacement question the implementer would use:** Q05 of `tests/test-set.json`: "What does Mr. Enfield call the place with the door, and why?" (gold: chapter 1, paragraph 10; answer 'Black Mail House' because he supposes the cheque-drawer is being blackmailed). It has a single gold passage with a distinctive phrase, so an exact-passage citation can be judged.
- **Status:** the question swap is a proposal. `tests/a1-record.md` (A-1 NOT RUN) is deliberately unchanged, and no A-1 run was made. A-1 waits on Russell. Russell has not approved this replacement.

## DEV-6 — CI workflow added under .github/workflows
- **What the plan says:** nothing about CI. WP-1's write set is `lab-01-document-assistant/tests/`; the standing rule is that files under `.github/workflows` need Russell's own approval.
- **What was done:** one workflow file, `.github/workflows/ci.yml`, committed as a separate commit on `deepseek/lab01-wp1`. It runs the harness (`python3 lab-01-document-assistant/tests/harness/verify_test_set.py lab-01-document-assistant`) on pull_request and on push to main, on ubuntu-latest, with actions/checkout, the runner's stock python3, `permissions: contents: read`, no secrets and no pip.
- **Authority:** Russell's own words, card t134s470, 9:02 AM CT Dec 15 2026: "Yes, add the CI workflow to AI-Engineering-Lab PR #1." (relayed by Mesh).
- **Not covered:** no other workflow, no change to repository settings, branch protection or secrets.

## DEV-7 — A-1 live run waived; the stub result stands
- **What the plan says:** WP-1 field 7 requires an A-1 test: ask rag-system-GPT-OSS the refund-policy question and check for an exact-passage citation.
- **Decision:** the live run is waived and the stub result stands: A-1 stays recorded as NOT RUN in `tests/a1-record.md`, with the static code read as its only evidence, and no live run will be made.
- **Authority:** Russell's own answer, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026.
- **Effects:** DEV-5 (the replacement question Q05) is moot. WP-1's A-1 item is closed as waived, not as passed or failed. The plan records are unchanged (verbatim, hash-checked); this entry and `decisions-after-plan.md` carry the decision.

## DEV-8 — DEV-3 confirmed: the checker script stays
- **Decision:** DEV-3 is confirmed. `tests/harness/verify_test_set.py` (a read-only, stdlib-only data check, no model calls) stays in the repo as an allowed exception to WP-1's "no code" exclusion, together with the worker audits under `tests/audit/`.
- **Authority:** Russell's own answer, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026.

## DEV-9 — retrieval pass bar for WP-4 is 12 of 16 answerable questions (75%)
- **What the plan says:** ER-3 (00-state.md, answered 2026-12-12) set a provisional bar of 15 of 20 test questions (hit_rate@4 >= 0.75); the plan's cover message carries the same "15 of 20". (PO-1 in 04-design-and-proofs.md names the metric hit_rate@4 / MRR but carries no numeric bar, as RT-1 also says.)
- **Why it needs changing:** 4 of the 20 questions are unanswerable and cannot be retrieval hits (RT-1, issue 2).
- **Decision:** the ER-3 retrieval pass bar (the one PO-1 measures) for WP-4 is 12 of 16 answerable questions (75%). The ratio is the same as the plan's 15 of 20; the denominator is the 16 answerable questions of `tests/test-set.json`. The rag-system baseline stays a reference point only, and the bar is still revisited at WP-7 scale-up.
- **Authority:** Russell's own answer, Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026.
- **Not done here:** the plan records still say "15 of 20" (verbatim copies, not edited). WP-2 does not measure retrieval, so the bar is not applied in this work packet.

## DEV-10 — no page numbers: provenance is source + section + line range (WP-2)
- **Status (Dec 15 2026, 10:38 AM CT):** ACCEPTED by Russell (item 2 of Mesh DM card t1763s16945, answered by Russell). Line ranges replace page numbers. See DEV-13. The "Not decided here" sentence below is superseded.
- **What the plan says:** RQ-5, INV-3, BC-1, PD-1 Rules and WP-2 field 7 require every chunk to carry source, **page** and section; INV-3's falsifier is "one indexed chunk with missing source, page, or section"; BC-1 says an unreadable **page** is logged and skipped.
- **Conflict with a recorded decision:** the corpus is Project Gutenberg #43 plain text (DEV-1; ER-2 answered 2026-12-12: cited by source + section heading), and DEV-1 already records that the provenance unit becomes book + chapter. Plain text has no pages, and inventing page numbers would be false provenance.
- **What was done:** a chunk carries `source` (file), `section` (chapter number and heading), `ordinal` (paragraph within the section) and `line_start`/`line_end` (1-based lines of the source file) in place of a page; the record has no `page` key. The INV-3 / PO-4 oracle (`chunker/provenance_scan.py`) therefore treats a missing source, section or line range as a missing provenance. A file that cannot be read is logged and skipped instead of an unreadable page.
- **Not decided here:** whether a line range is an acceptable stand-in for "page" for the later citation check (WP-6) and the PO-4 spot-check "the page number matches the document". Russell has not been asked.

## DEV-11 — WP-2 write set widened: scanner, tests, committed output, CI steps
- **What the plan says:** WP-2 field 3: write set = "the chunker script in the lab folder"; field 7's check is "PO-4's oracle (scan)", runner the user.
- **What was done:** besides `chunker/chunker.py` (and its README) the repo has the PO-4 oracle as a script (`chunker/provenance_scan.py`), stdlib unittest suites for both (`chunker/tests/`), the chunk output for the corpus excerpt (`chunker/output/pg43-chapters-1-5.chunks.jsonl`, generated, byte-reproducible), and added steps in the existing `.github/workflows/ci.yml` that run the tests, regenerate and compare the output, scan it, and print five chunks.
- **Authority:** Mesh brief, 9:53 AM CT Dec 15 2026 (steps 5, 6 and 7: stdlib-only; extend CI only by adding steps to the file Russell approved on card t134s470; tests part of CI). The workflow keeps `permissions: contents: read`, no secrets, and no other workflow file was touched.
- **Dependencies:** none (Python 3 standard library only), so there is no dependency to justify.

## DEV-12 — WP-2 acceptance run by the implementer, on the Mesh computer, with an open readability judgment
- **Status (Dec 15 2026, 10:38 AM CT):** the readability question is answered by Russell as option (a) (item 1 of card t1763s16945): paragraph chunks are kept and readability is judged at WP-4 with the retrieval numbers. See DEV-13 and `wp4-entry-and-carry-forward.md` (a written pass/fail threshold must exist before WP-4 measures).
- **What the plan says:** WP-2 field 7: "five chunks printed and readable out of context; every chunk carries source + page + section"; environment local; runner the user.
- **What was done:** the runner is the implementer agent on the Mesh computer (DEV-4). The five printed chunks are an even sample chosen by a fixed rule (`--show 5`), and the provenance scan is a script. Whether a printed chunk is "readable out of context" is Russell's judgment; RT-2 reports what the sample shows (several paragraph chunks are short dialogue lines) and does not claim 5/5.
- **Open, not decided here:** PDQ-4 (chunk-size values for XP-2) is unanswered, so the chunker has no size parameter and never merges paragraphs (ER-2 option a). See RT-2.

## DEV-13 — Russell's answers on card t1763s16945: keep paragraph chunks, line ranges accepted (WP-3 first commit)
- **Authority:** Mesh DM card t1763s16945, 10:38 AM CT Dec 15 2026, answered by Russell; the card outcome was seen by Mesh in its transcript and relayed in the WP-3 brief (Mesh, 10:39 AM CT Dec 15). The implementer did not see the card itself.
- **Item 1 (WP-2 readability finding, RT-2 issue 1):** option (a). Keep the paragraph chunks as they are, add no merge parameter, and judge readability at WP-4 together with the retrieval numbers. Effect: the RT-2 "UNTESTED" entry on "readable out of context" is no longer an open question for WP-2; it moves to WP-4, where a written pass/fail threshold must exist first (see `wp4-entry-and-carry-forward.md`, EI-1; the threshold is not set here).
- **Item 2 (DEV-10):** accepted. Line ranges replace page numbers as the provenance unit for this corpus.
- **Correction (Mesh, from the WP-2 gate):** 16 gold passages each equal exactly one chunk, not 20, because Q17 to Q20 have no gold passage; they have 4 near-miss passages, which also each equal exactly one chunk (16 + 4 = 20 passages). The repo files already said "16 gold passages and 4 near-miss passages" (RT-2 line 25), now made explicit there; the phrase "all 20 gold and near-miss passages" was in the WP-2 gate report and review summaries, not in a committed file.
- **Not changed:** the code and the committed chunk output of WP-2.

## DEV-14 — embedding model chosen by the implementer: jinaai/jina-embeddings-v2-small-en, local ONNX (WP-3)
- **What the plan says:** WP-3 field 2 names "ER-4 answer (embedding model — GATING)". ER-4 was answered 2026-12-12 by Russell only as "local embedding model first (small open model on his machine); no corpus egress; hosted embedder only if local misses the ER-3 bar; XP-3 swap compares embedders". No model is named.
- **What was done:** the Mesh brief (10:39 AM CT Dec 15 2026) tells the implementer to choose the smallest local model that meets the plan and the token limit. Chosen: `jinaai/jina-embeddings-v2-small-en` (33M parameters, 512 dimensions, Apache-2.0, input limit 8,192 tokens) run through its ONNX export. Measurements, the reason and the rejected small models are in `wp3-embedder-choice.md`; the numbers are in `returns/evidence/wp3-token-limit-check.txt`: the largest chunk (`01:008`, 844 words, lines 77 to 139) is 1,042 tokens with the model's own tokenizer, the limit is 8,192, so the brief's STOP condition (limit below about 1,100 tokens, or a chunk over it) did not trigger. The largest chunk of the whole book is the same one.
- **Status (Dec 15 2026, 1:01 PM CT): RESOLVED. Russell (relayed by Mesh; the card text was not seen by the implementer) keeps this model for now; embedders are compared later in XP-3. See DEV-19.**
- **Authority:** the brief's delegation to the implementer; Russell has not named or accepted a model. **Needs Russell:** accept or name another model. A different model changes the store (vector size) and WP-4/XP-3.
- **Not decided:** retrieval quality (WP-4), a hosted embedder, the XP-3 comparison.

## DEV-15 — dependencies and downloaded weights (WP-3)
- **What the plan / brief says:** stdlib-only unless the plan requires otherwise; "a locally run open embedding model is fine"; download open weights once and pip-install what is needed, recording each dependency, pinned version, model revision and weights sha with a justification.
- **Runtime dependencies (only for the machine that runs ingest; none in CI):** `onnxruntime==1.32.0` (MIT; runs the ONNX model on CPU), `tokenizers==0.23.3` (Apache-2.0; the model's own tokenizer, with truncation switched off so the exact token count is known), `numpy==2.5.5` (BSD; pooling and normalisation). Full resolved set (also pulls huggingface-hub, httpx2, pyyaml and others as dependencies of `tokenizers`; not imported by the lab code): `embedder/requirements-lock.txt`; installed into `/workspace/ai-eng-lab-models/venv313` (Python 3.13.5, outside the repo) with `uv`.
- **Model files (not in the repo; 130 MB):** revision `44e7d1d6caec8c883c2d4b207588504d519788d0` of `jinaai/jina-embeddings-v2-small-en` (Apache-2.0), downloaded once from huggingface.co with `curl` on the Mesh computer: `model.onnx` sha256 `974fdefe71fc9889258f569132b35acae6278874c8d09dbdf7806d23ad0b4497` (129,809,014 bytes), `tokenizer.json` sha256 `e9f999ac74497843ed9f4303246a8f43d9f100ee8aab8e133667903f447ceb48` (711,573 bytes). Pinned in `embedder/model-manifest.json`; `LocalOnnxEmbedder` refuses files that do not match. `embedder/fetch_model.py` re-downloads and verifies them (manual use only, never in tests or CI). Also downloaded for a cross-check only, not used by the lab code: `model-w-mean-pooling.onnx` sha256 `c5412c83114b16f121ddead44e2887218f16dece45efb6681dac4dd82e4f3aaa`.
- **Why these and not the alternatives:** the PyTorch / sentence-transformers route would need torch (hundreds of MB, CPU wheel) and `trust_remote_code=True` (the model's own Python is downloaded from the hub and executed); the ONNX route needs one small runtime and executes no downloaded Python. Every file used is hash-pinned.
- **Network use:** only the one-time download (curl, Dec 15 2026, about 10:41 AM CT by the file time). Ingest and the tests make no network call. No API key was used or needed. No hosted embedding API.

## DEV-16 — WP-3 write set widened: independent store scanner, tests, committed store, CI steps, ingest script
- **What the plan says:** WP-3 field 3: write set = "the embedder script + the store files"; field 7's check is "PO-4's oracle", runner the user.
- **What was done:** besides `embedder/embedder.py` and `store/store.py` the repo has `store/ingest.py` (the pipeline corpus -> chunker -> token guard -> embedder -> store), `store/store_scan.py` (the PO-4 oracle for the store, independent of the store code), `embedder/fetch_model.py`, stdlib unittest suites (`embedder/tests`, `store/tests`), the generated store for the excerpt (`store/output/pg43-chapters-1-5.store/`, 1.2 MB, byte-reproducible), and added steps in `.github/workflows/ci.yml`.
- **Authority:** Mesh brief 10:39 AM CT Dec 15 2026 (CI extended only by adding steps to the file approved on card t134s470; tests part of CI). The workflow keeps `permissions: contents: read` and no secrets; no other workflow file touched.
- **Store format:** class B decision (field 5): a directory with `records.jsonl` (one JSON object per chunk: all chunker fields plus `tokens` and `vector`) and `manifest.json` written last, which is plan default CH-2 / AD-1 "JSON lines". No `page` key (DEV-10, accepted).
- **Batching** (class B): one text per model call, no padding, one CPU thread: the result does not depend on batch composition, and a rebuild is byte-identical on the same machine.
- **Vector storage:** L2-normalised (the model's pooled output is not normalised; cosine ranking is unchanged), float32 values written with 9 significant digits.

## DEV-17 — CI does not run the model; it checks the recorded vectors and the loud token guard
- **What the plan says:** WP-3 field 7: "all chunks embedded and stored with metadata; the store rebuilds from the corpus"; check: PO-4's oracle.
- **What was done:** CI would need onnxruntime, tokenizers, numpy (pip) and 130 MB of weights, and the brief says to prefer CI tests that do not need the model. So CI runs: the unit tests with a fake embedder (stock python3, nothing installed); the committed store read back with its sha256 and count check; the committed store's ids and chunk fields compared with chunks regenerated from the corpus in CI; the independent scanner over the committed store (`--expect-chunks`); and a test that fails if any stored `tokens` exceeds the embedder's limit. The live-model tests (re-count tokens, re-embed five chunks against the stored vectors, over-limit refusal, determinism) skip in CI and were run on the Mesh computer (`evidence/wp3-live-model-output.txt`); the full rebuild (twice, byte-identical, equal to the committed store) is `evidence/wp3-ingest-run.txt`. **What CI therefore does not prove:** that the committed vectors are what this model produces; only the Mesh computer run does (OBSERVED there, not re-checked by any other machine).
- **Authority:** brief step "CI: prefer tests that do not need the model, with fixtures or recorded vectors plus a checked hash, and record the choice".

## DEV-18 — WP-3 acceptance run by the implementer on the Mesh computer
- **What the plan says:** WP-3 field 7: environment local, runner the user.
- **What was done:** as in DEV-4 and DEV-12, the implementer ran the checks on the Mesh computer: chunk count stored (151) equals chunker output (151), a re-run of ingest compared byte for byte, PO-4 scan with zero problems. No independent human run. Dsh review sessions are model sessions, not independent humans.

## DEV-19 — Russell's decisions relayed by Mesh at 1:01 PM CT Dec 15: keep the embedder, close EI-1 at the ER-3 bar (WP-4 first commit)
- **Authority:** relayed by Mesh, 1:01 PM CT Dec 15 2026, as Russell's answers. The answer card text was not seen by the implementer (as with DEV-4); this entry records only what Mesh relayed in the WP-4 brief.
- **DEV-14 resolved:** keep `jinaai/jina-embeddings-v2-small-en` for now. Embedders are compared later in XP-3, which first needs a bigger gold set. The embedder, its pins and the WP-3 store are not changed in WP-4.
- **EI-1 resolved:** the readability pass line is the ER-3 bar alone: at least 12 of the 16 answerable questions hit (DEV-9). There is no subgroup gate and no subgroup readout. Written into `wp4-measurement-protocol.md`; EI-1 is closed in `wp4-entry-and-carry-forward.md`.
- **Carry-forward items recorded as OPEN for later work packets (not implemented in WP-4):** CF-3 to CF-7 in `wp4-entry-and-carry-forward.md`.
- **Recorded before any measurement:** this entry, DEV-20 and the protocol document are in the first commit of the branch; no retrieval number existed when they were written.

## DEV-20 — how WP-4 defines a "hit", and the parameters fixed before measuring (WP-4 first commit)
- **What the plan says:** PO-1: "gold passage in top 4"; ER-3 (answered 2026-12-12): "hit_rate@4 >= 0.75"; WP-4 field 7: "hit_rate@4 and MRR reported on the 20-question test set, with the test set and method named"; field 5: k for display beyond the measured k is a class B choice, "measurement stays k=4". DEV-9 set the bar to 12 of the 16 answerable questions. The plan does not say how a gold passage is matched to a chunk, how MRR treats a miss, or what happens to the 4 unanswerable questions.
- **Definitions fixed here (full text in `wp4-measurement-protocol.md`):** a question is a HIT when a chunk whose text equals the question's gold passage text (matched by sha256 of the UTF-8 text, never by chunk id, CF-2) is among the top 4 chunks returned for the verbatim question text. HIT is only defined for the 16 answerable questions. hit_rate@4 = hits / 16. MRR@4 = the mean over the 16 answerable questions of 1/rank of the gold chunk if its rank is 1 to 4, else 0. The 4 unanswerable questions are retrieved and recorded but not scored. The bar is hits >= 12.
- **Parameters, set before the measurement and not changed after seeing numbers:** k = 4 (plan: "Top-k = 4 everywhere"); cosine similarity of unit vectors; ties broken by chunk id ascending; the question is embedded verbatim with no prefix; display k = 20 (class B, shown for information only, never used in the tally); display window = 1 paragraph before and after a hit, same section only (class B, display only: it is never part of the scored top 4).
- **Authority:** the plan text above and DEV-9; the choices in the last bullet are class B (WP-4 field 5).

## DEV-21 — XP-2 (chunk-size experiment) and XP-3 (model swap) are not run in WP-4
- **What the plan says:** WP-4 field 7: "XP-2 and XP-3 run here as the chunk-size and model-swap experiments (their results are part of this return)."
- **What was done instead:** neither is run. XP-2 would change the chunks (their ids, the store and the gold mapping), which the WP-4 brief forbids (any readability fix is at retrieval or display time only). XP-3 is deferred by Russell's decision in DEV-19 (embedders are compared later in XP-3, after the gold set is bigger).
- **Authority:** the WP-4 brief (relayed by Mesh, 1:01 PM CT Dec 15 2026) and DEV-19.

## DEV-22 — WP-4 write set widened: eval harness, driver, vector check, tests, committed artifacts, CI job
- **What the plan says:** WP-4 field 3: write set = "the retriever script + the harness output"; exclusions: generation, citation checking.
- **What was done:** the write set is `retriever/retriever.py` (the retriever), `eval/harness.py` (the eval harness as its own fixed module that knows retrievers only through `retrieve(question, k)`, per the brief), `retriever/run_measurement.py` (the one command) and `retriever/vector_check.py` (cosine tolerance), tests under `retriever/tests/` and `eval/tests/`, the committed artifacts under `retriever/output/`, new steps and jobs in `.github/workflows/ci.yml` and the docs. Nothing under `chunker/`, `embedder/`, `store/` or `tests/` is written (checked in `returns/evidence/wp4-pins-and-store-unchanged.txt`).
- **Authority:** the WP-4 brief (Mesh, 1:01 PM CT Dec 15 2026): "Keep the eval harness its own fixed module", "One command regenerates the top-k results ... Commit both as artifacts Examiner can rerun", the vector-check and CI must-haves.

## DEV-23 — CI: a no-model job and a conditional real-model job, with weights cached by sha256 (ci.yml only)
- **What the plan / brief says:** extend only `.github/workflows/ci.yml` (approved by Russell on card t134s470); keep `contents: read` and no secrets; pin any added action; a real-model check that runs when the model pins, `manifest.json` or the onnxruntime or tokenizers versions in the lockfile change; it may download the public weights in CI, with no secrets; cache the weights by sha256 and verify the hash before use; if caching needs `actions/cache` that is fine inside `ci.yml` and recorded as a deviation.
- **What was done:** two new jobs are added; the existing job is untouched. `pins-and-no-model-checks` runs the WP-4 tests, the offline re-rank check of the committed artifacts, the harness re-tally and the can-fail record with no model and no installs. `real-model-check` first decides from the git diff (paths: `embedder/model-manifest.json`, `embedder/requirements.txt`, `embedder/requirements-lock.txt`, the store `manifest.json`, and `.github/workflows/ci.yml` itself) whether to run; if so it sets up Python 3.13, installs the pinned lockfile, restores a cache keyed by the sha256 of both weight files, runs `embedder/fetch_model.py` (which downloads only what is missing and verifies size and sha256), verifies both hashes again against the manifest, then runs `run_measurement.py --model-dir ... --check` and the live tests. It downloads the public weights from huggingface.co at the pinned revision with no secret and no token.
- **New actions, all pinned to full commit shas:** `actions/checkout@11d5960a326750d5838078e36cf38b85af677262` (v4), `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065` (v5), `actions/cache@0057852bfaa89a56745cba8c7296529d2fc39830` (v4). The older `actions/checkout@v4` line of the first job (WP-1) is not changed (changing it would not be "adding steps").
- **Pins confirmed and recorded:** `onnxruntime==1.32.0` and `tokenizers==0.23.3` (and `numpy==2.5.5`) are exact `==` pins in `embedder/requirements.txt`, in the fully resolved `embedder/requirements-lock.txt` and in `embedder/model-manifest.json` (`runtime`); a test (`retriever/tests/test_pins.py`) fails if they disagree or stop being exact pins, and CI runs it.
- **Network use in CI:** only the real-model job, only when triggered, only for the two pinned public files and the pinned wheels. `fetch_model.py` had never downloaded from the network in a test before; it was run once by hand in WP-4 (Dec 15 2026, about 1:07 PM CT: both files verified, byte-identical to the manually fetched ones).
- **Authority:** the WP-4 brief and card t134s470.

## DEV-24 — WP-4 acceptance run by the implementer; XP-1 verdict is FAIL
- As in DEV-4, DEV-12 and DEV-18, the measurement and all checks were run by the implementer on the Mesh computer, not by Russell. dsh reviews are model sessions.
- **Result of the single measurement run (head 2399dc3, committed as produced in fc2e087):** 9 of 16 answerable questions HIT; hit_rate@4 = 0.5625; MRR@4 = 0.34375; VERDICT FAIL against the bar of 12 of 16 (DEV-9, DEV-19). Nothing (k, window, query text, prefix, model) was changed after seeing it. This is the stop condition of WP-4 field 6 (retrieval below the bar: "retrieval is fixed first"; WP-5 does not start). What to do next is Russell's decision; nothing was tuned here.

- **Superseded WP-3 statements (DEV-23, added after review pass 2):** `embedder/README.md`, `embedder/requirements.txt` and `embedder/fetch_model.py` still say that CI installs nothing, downloads no model, and that `fetch_model.py` is a one-time manual downloader. WP-4 may not write under `embedder/`, so those files were left as WP-3 wrote them. They now describe only the no-model job; the conditional `real-model-check` job installs `requirements-lock.txt` and runs `fetch_model.py` to download the two pinned public files (hash-verified), with no secrets.


## DEV-25 — WP-4b pre-registration first committed with the held-out build commit
- **What was asked:** step 1 (held-out questions) and step 2 (pre-registration) as separate commits whose order is provable from ancestry.
- **What happened:** the pre-registration file was written to disk while the audits ran and was swept into the `git add -A` of commit `41ac48a` (drafts, build script, built set). The audits, the held-out record and the CI step followed in `9679279`. A separate step-2 commit now exists (this note), a descendant of all of step 1.
- **Effect on the measurement:** none. The rule, predictions and reporting text were not changed after the first commit (only a note was added), no rule code and no run exists at or before the step-2 commit, and all 30 questions were unchanged by the audits.


## DEV-26 — held-out questions: two chapters do not follow "two per third"
- **What was asked (my own rule, fixed in `tests/heldout/WRITER-RULES.md` before the writers started):** 6 questions per chapter, 2 from each third of the chapter by paragraph number.
- **What the writers delivered** (thirds by paragraph number <= n/3, <= 2n/3, rest; chapter lengths 28, 50, 17, 18, 38 paragraphs): chapter 1: 2/1/3 (paragraphs 3, 6, 16, 19, 25, 26); chapter 2: 2/2/2; chapter 3: 1/3/2 (1, 7, 9, 10, 14, 16); chapter 4: 2/2/2; chapter 5: 2/2/2. The 6-per-chapter count, the distinct-paragraph rule, the exclusions and the kinds rule hold everywhere; `verify_test_set.py` does not check thirds (pre-run review pass 1 found this).
- **Decision:** not corrected. Replacing a question after the audits would need new writing and a new audit for no gain in validity; the spread across each chapter is still wide (ch1 paragraphs 3 to 26 of 28, ch3 1 to 16 of 17). Recorded here and in `tests/heldout/README.md`. No result of any kind had been seen.


## DEV-27 — Step 4 corrected `embedder/README.md` only; two other WP-3 files still carry the stale CI wording
- **What was asked:** fix the stale "CI downloads no model" line in `embedder/README.md` (named in DEV-23) and make a negative `--window` exit with the usage-error code.
- **What was done:** `embedder/README.md` now describes the no-model jobs and the conditional `real-model-check` job as `ci.yml` has them. A negative `--window` now exits 2 through `parser.error` in the CLI only; `Retriever(..., window=-1)` still raises `RetrieverError` and no ranking code changed. Tests were added for the negative `--window` exit code and for the constructor still rejecting a negative window; no test asserts the README wording.
- **Left as is:** comments in `embedder/requirements.txt` and `embedder/fetch_model.py` that DEV-23 also listed. They were not in the brief, and `requirements.txt` is read by the pin test. They are still stale and are noted for a later packet.
- **Historical notes narrowed by step 4:** the note under DEV-24 labelled "Superseded WP-3 statements (DEV-23)" and DEV-15's "none in CI" and "manual use only, never in tests or CI" wording reflect different times: DEV-15's wording predates the conditional `real-model-check` job, while the DEV-24 note records that the three listed files were still stale after that job was added, until step 4. After step 4 only `embedder/requirements.txt` and `embedder/fetch_model.py` still carry the stale wording; `embedder/README.md` and `store/README.md` no longer do.
- **Authority:** the WP-4b brief, step 4.

## DEV-28 — WP-4b CI additions; acceptance and the scored run were done by the implementer; XP-1 style verdict is FAIL
- **CI (additions only, no removals, no new actions):** `pins-and-no-model-checks` runs `run_window_measurement.py --offline --check`; `real-model-check` runs `run_window_measurement.py --model-dir model-cache --check` (cosine tolerance, never byte identity) next to the PR #4 check. `contents: read`, no secrets, pins unchanged. The held-out verifier step was added in step 1.
- **Implementer-run:** as in DEV-4, DEV-12, DEV-18 and DEV-24, the single scored run (15:47 CT, head `0df0fd8`, CPU, committed in `8288b7a`) and all checks were run by the implementer on the Mesh computer, not by Russell. dsh reviews are model sessions.
- **Result:** seen set 6/16 under WM-1 against 9/16 baseline and a bar of 12 of 16: FAIL; held-out 15/30 against 16/30 baseline. Nothing (rule, k, bar, query text, model) was changed after the run, and the run was not repeated. The post-run docs, CI steps and step 4 changed no ranking code or number.


## DEV-29 — WP-4c fresh set: 20-word gold floor, no chapter 3, quotas instead of "6 per chapter, 2 per third"
- **What was asked:** about 30 new answerable questions over chapters 1 to 5 by the WP-4b method (6 per chapter, 2 per third of each chapter, gold at least 25 words, no overlap with the seen golds), fresh: none of the earlier golds reused.
- **What was possible:** the 16 seen and 30 held-out golds use 46 paragraphs. Only 33 unused paragraphs have at least 25 words (chapters 1 to 5: 3, 14, 0, 6, 10); chapter 3 has none, and its unused paragraphs have 7 to 18 words (short turns, mostly dialogue; no unique answer possible).
- **What was done:** gold floor lowered to 20 words (45 unused paragraphs: 7, 17, 0, 7, 14); no chapter 3 question; six writers with quotas 6, 5, 4, 6, 4, 5 by chapter range (fixed in `tests/fresh/assignments.json` before the writers started; no third rule); 30 questions built (6, 9, 0, 6, 9). The fresh golds are shorter than the seen and held-out golds (median 33.5 words against 101.5 and 74), so results on the fresh set are not directly comparable with those sets.
- **Authority:** the WP-4c brief ("about 30", fresh); the floor and quotas are my decision, made before any writer started and recorded in `lab01-wp4c-partition.md`.

## DEV-30 — WP-4c step 1 data commit follows the partition and sealed manifest commits; patterns file narrowed once
- **Order:** the partition, rules, sealing script and the writers' sealed manifest were committed first (commit P), then a shared pattern file (P2), then the questions, audits, auditors' manifest, session records and audit output (step 1). The writers started after P (the committed evidence is that P precedes the first commit containing any draft; the session start times are in the raw dsh logs on the Mesh computer only).
- **Pattern change after the first export:** the first run of the exporter flagged two results per writer, both the sealed rule files themselves (`WP-1 test-set rules` in RULES.md and `held-out questions` in EXCLUDE.txt). The bare patterns `test-set` and `held-out` were replaced by the file-name form `test-set[\w-]*\.json` and the exporter was re-run; the narrowed file is the one committed. A pattern that would catch the sealed files' own words cannot show a leak; the file-name forms, paths and tool names still can.
- **Two audit defects fixed once** (worker w12 fix 1) after the first audit run on the real records: a stray "/" in a written file body was read as an absolute path, and the auditor assignment check required the writer's name in a prompt that does not contain it. Both were defects of the audit, not leaks; no record changed.

## DEV-31 — WP-4c pre-registration amended before step 4 (5:22 PM CT, Dec 15 2026)
- **What was asked:** the pre-registration of step 2 says nothing in it may change after its commit.
- **What was done:** one amendment, recorded in section 9 of `wp4c-preregistration.md` (the changes themselves are in its sections 1, 2, 3, 7 and the new section 10; three sentences, the section-1 fresh-set bullet, the section-3 step-4 fetch list for d2 and the section-3 d2 tokenizer-comparison wording, were replaced by longer or narrower wording), at the SA room's request relayed by Orchestrator Mesh: added NOT RUN conditions, batch 1 and 1 intra-op and 1 inter-op thread, a peak-RSS (8 GB) and wall-time (30 minutes) ceiling, and the step-4 commit contents with the Examiner rerun tolerance. d1 and d2 were declared measure-only, the fresh-versus-seen differences are to be logged with the pass line unchanged at 23 of 30, and an outcome table was added (section 10), all from Russell's calls relayed at 5:29 PM CT. The unused jina-v2-base entry was removed from `wp4c-hf-pins.json`; README limit 4 says more about /tmp access and the canary check.
- **Why it is safe:** no candidate other than the baseline was implemented, run or scored and no candidate weights were downloaded (only the nomic tokenizer.json, to pin its sha256), and the fresh set is unchanged (same sha256). The amendment only adds constraints and narrows when a candidate counts as run; no prior rule was loosened; the outcome table was written before any run.

