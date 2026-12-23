# AI Engineering Lab

Five self-contained engineering labs covering retrieval-augmented generation, a voice receptionist turn loop, invoice processing with OCR and layout normalization, a grounded research assistant, and an offline evaluation platform.

## Labs

| Lab | Folder | What it covers | Docs |
| --- | --- | --- | --- |
| Lab 01 | `lab-01-document-assistant` | Document assistant (RAG) over Project Gutenberg books: test sets, chunker, local ONNX embedder (`jinaai/jina-embeddings-v2-small-en`), file-backed store, retriever, eval harness, and neighbour-window measurement. | [README](lab-01-document-assistant/README.md) |
| Lab 02 | `lab-02-voice-receptionist` | Bilingual English/Spanish voice receptionist turn loop with stdlib fake STT, TTS, and calendar adapters, identity and read-back guards, WP-1 caller cases (20), WP-3 failure cases (15), and can-fail proofs. | [src README](lab-02-voice-receptionist/src/README.md), [tests README](lab-02-voice-receptionist/tests/README.md) |
| Lab 03 | `lab-03-invoice-processing` | Synthetic invoice corpus (32 invoices), fake OCR extraction pipeline, rules-based validator and router (`pass`, `fail`, `human-review`), OCR adapter layer with deterministic PNG rendering, and non-WP-1 layout normalization (`LAY-1`..`LAY-6`, `UNK`). | [README](lab-03-invoice-processing/README.md) |
| Lab 04 | `lab-04-research-assistant` | Synthetic Alder Quay Library question fixtures (18 questions with deliberate disagreements and an instruction-like content line), manifest-checked local search and fetch, rule-based drafting with line citations, and comparison checks. | [tests README](lab-04-research-assistant/tests/README.md), [WP-2 README](lab-04-research-assistant/src/README-wp2.md) |
| Lab 05 | `lab-05-evaluation-platform` | Stdlib rule scorers (`retrieval_hit`, `grounding`, `citation_valid`) and deterministic regression diffs over hash-checked frozen Lab 01 outputs, plus a can-fail suite, calibration slice, measurement harness, and Lab 02 to 04 ingest checks. | [src README](lab-05-evaluation-platform/src/README.md) |

## Architecture Diagrams

Each lab has an Archify data-flow diagram. The PNG below is a static preview. Open the HTML file in a browser for the interactive diagram, or read the JSON spec that defines it.

### Lab 01 — Document Assistant

Chunks Project Gutenberg text, embeds chunks with the local ONNX embedder, stores them in a file-backed store, retrieves with dense and BM25 rank fusion (RRF, `k=60`) plus an optional cross-encoder rerank branch, generates answers with local Llama 3.2 3B, and verifies citations with the WP-6 checker.

![Lab 01 — Document Assistant Architecture](docs/architecture/lab-01-document-assistant.png)

[Interactive HTML](docs/architecture/lab-01-document-assistant.html) · [Archify JSON](docs/architecture/lab-01-document-assistant.dataflow.json)

### Lab 02 — Voice Receptionist

Routes bilingual caller turns from the fake STT adapter (or opt-in Scope B Gemini STT/TTS) through a rule-based turn loop and a guarded calendar tool layer to the fake or file TTS adapter, then scores the turn log with five checks.

![Lab 02 — Voice Receptionist Architecture](docs/architecture/lab-02-voice-receptionist.png)

[Interactive HTML](docs/architecture/lab-02-voice-receptionist.html) · [Archify JSON](docs/architecture/lab-02-voice-receptionist.dataflow.json)

### Lab 03 — Invoice Processing

Runs 32 synthetic text invoices through fake OCR (or opt-in Gemini OCR on rendered PNGs) and a label extractor into rules validation (`V0`–`V5`) and `pass` / `fail` / `human-review` routing, with side branches for the layout adapter and WP-6 signals.

![Lab 03 — Invoice Processing Architecture](docs/architecture/lab-03-invoice-processing.png)

[Interactive HTML](docs/architecture/lab-03-invoice-processing.html) · [Archify JSON](docs/architecture/lab-03-invoice-processing.dataflow.json)

### Lab 04 — Research Assistant

Searches manifest-listed corpus lines with fake search (or opt-in Scope B Gemini web search), verifies fetched sources against the manifest, drafts answers with line citations, and runs WP-3 claim verification plus opposing-verdict checks.

![Lab 04 — Research Assistant Architecture](docs/architecture/lab-04-research-assistant.png)

[Interactive HTML](docs/architecture/lab-04-research-assistant.html) · [Archify JSON](docs/architecture/lab-04-research-assistant.dataflow.json)

### Lab 05 — Evaluation Platform

Restores frozen Lab 01 artifacts against `MANIFEST.sha256`, runs stdlib rule scorers (`retrieval_hit`, `grounding`, `citation_valid`), and compares results with deterministic baseline diffs, while hash-checking Lab 02 to 04 ingest copies on a separate branch.

![Lab 05 — Evaluation Platform Architecture](docs/architecture/lab-05-evaluation-platform.png)

[Interactive HTML](docs/architecture/lab-05-evaluation-platform.html) · [Archify JSON](docs/architecture/lab-05-evaluation-platform.dataflow.json)
## Scope B evidence

Scope B paths are opt-in and require API credentials in the environment. The offline defaults stay unchanged. Bracketed intervals below are Wilson 95% intervals.

- **Lab 02 speech** — [RT-L02-SCOPE-B-SPEECH-return.md](lab-02-voice-receptionist/docs/engineering/returns/RT-L02-SCOPE-B-SPEECH-return.md), [measurement.json](lab-02-voice-receptionist/docs/engineering/returns/evidence-scope-b-speech/measurement.json): Real Gemini STT/TTS run reached exact transcript match `29/118` (`[0.1769, 0.3306]`), normalized `78/118` (`[0.5717, 0.7401]`), WP-1 MATCH `13/20` (`[0.4329, 0.8188]`), WP-3 MATCH `12/15` (`[0.5481, 0.9295]`), all 35 MATCH `25/35` (`[0.5495, 0.8367]`) versus Scope A text `34/35` (`[0.8547, 0.9949]`), with `0` unverified calendar changes.
- **Lab 03 OCR** — [RT-10-lab03-scope-b-ocr-return.md](lab-03-invoice-processing/docs/engineering/returns/RT-10-lab03-scope-b-ocr-return.md), [scope-b-measurement.json](lab-03-invoice-processing/docs/engineering/returns/evidence-scope-b-ocr/scope-b-measurement.json): `gemini-4-helium` on 32 clean rendered PNGs gave transcript exact (normalized) `32/32` (`[0.892821, 1.0]`), all fields match `32/32` (`[0.892821, 1.0]`), strict byte equal `0/32`, routing `24` pass / `8` fail / `0` human-review, `0` wrong routes, and `0` OCR errors.
- **Lab 03 layouts (other text layouts, offline)** — [RT-8-lab03-layouts-return.md](lab-03-invoice-processing/docs/engineering/returns/RT-8-lab03-layouts-return.md): Across 26 text fixtures (`LAY-1`..`LAY-6`, 4 each, plus 2 `UNK`), layout id match was `26 of 26`, each of 9 fields matched `24 of 26`, route match was `26 of 26` (`18` pass / `6` fail / `2` human-review), and `0` wrong values routed to `pass`.
- **Lab 03 layouts follow-up (offline)** — [RT-9-lab03-layouts-fu-return.md](lab-03-invoice-processing/docs/engineering/returns/RT-9-lab03-layouts-fu-return.md): Documents the `LAY-5` leading zero group reading (`F1`), routes repeated labels in `LAY-3` and `LAY-5` to `human-review` (`F2`), and routes a line item after an inserted label line in `LAY-3` to `human-review` (`F3`), with `16` new passing tests.
- **Lab 03 LAY-7 degraded images** — [RT-11-lab03-lay7-images-return.md](lab-03-invoice-processing/docs/engineering/returns/RT-11-lab03-lay7-images-return.md), [lay7-measurement.json](lab-03-invoice-processing/docs/engineering/returns/evidence-lay7-images/lay7-measurement.json): `gemini-4-helium` on 96 degraded PNGs (`rotated`, `low_contrast`, `light_noise`, 32 each) gave overall transcript exact `96/96` (`[0.961524, 1.0]`), all fields match `96/96` (`[0.961524, 1.0]`, `32/32` `[0.892821, 1.0]` per variant), strict byte equal `0/96` (`[0.0, 0.038476]`), routing `72` pass / `24` fail / `0` human-review, and `0` wrong routes.
- **Lab 04 web search** — [RT-L04-SCOPE-B-SEARCH-return.md](lab-04-research-assistant/docs/engineering/returns/RT-L04-SCOPE-B-SEARCH-return.md), [measurement.json](lab-04-research-assistant/docs/engineering/returns/evidence-scope-b-search/measurement.json): `gemini-4-helium` grounded web search over 22 fictional Alder Quay Library probe questions returned `"no source found"` `22/22` (`[0.8513, 1.0000]`), corpus ground truth matches `0/22` (`[0.0000, 0.1487]`), manifest corpus source hits `0/22` (`[0.0000, 0.1487]`), and search queries on `16/22` (`[0.5185, 0.8685]`, `26` total queries).

## CI and offline default

Workflow: [.github/workflows/ci.yml](.github/workflows/ci.yml). Offline fake adapters are the CI default, and CI needs no API keys.

- `verify-test-set` — Verifies Lab 01 WP-1, WP-4b held-out, and WP-4c fresh test sets, runs verifier, isolation-audit, chunker, embedder, and store tests, chunk regeneration checks, and provenance/store scans.
- `pins-and-no-model-checks` — Checks Lab 01 model runtime pins, runs offline eval/retriever/candidate unit tests, re-ranks committed artifacts and recomputes WP-4c step 4 and step 5 results offline, retallies results, and runs the shuffled-ranking can-fail check.
- `checker-tests` — Runs Lab 01 WP-6 citation checker unit tests (stdlib only, no model, no network).
- `generator-tests-no-model` — Runs the Lab 01 WP-5 generator no-model unit tests (skips the model test without `onnxruntime-genai`).
- `real-model-check` — Runs when model pins, the store manifest, runtime pins, WP-4c candidate manifests or selected candidate output files (`d1/run-log.json`, `d1/store/manifest.json`, `d1/seen-results.json`, `d2/run-log.json`), or the workflow change, or when no usable base commit is available; fetches pinned public weights (not a paid API), verifies sha256 hashes, and checks cosine tolerance, WP-4c candidate reruns, WP-4b held-out query vectors, and unit tests.
- `lab-02-checks` — Checks the Lab 02 caller test set, runs source and test-folder unit tests, WP-3, WP-4 (default and `--tts file`), and WP-5 measurement.
- `lab-03-checks` — Checks the Lab 03 corpus, runs unit tests, extraction pipeline, validation, WP-4 checks and compare, WP-5 measurement, WP-6 signals, and follow-up signals.
- `lab-04-checks` — Checks the Lab 04 question set, runs base, WP-2 through WP-6, and follow-up unit tests, WP-2/WP-3/WP-4 runners, and opposing-verdict checks.
- `lab-05-checks` — Restores the 7 untracked Lab 01 frozen files and Lab 02–04 ingest copies, verifies hashes, runs unit tests, and runs WP-2 through WP-6 checks.

## Quick start

Open each lab's own README or docs for local test commands. Lab 02, Lab 04, and Lab 05 have no top-level `README.md`.

- Lab 01: [lab-01-document-assistant/README.md](lab-01-document-assistant/README.md)
- Lab 02: [lab-02-voice-receptionist/src/README.md](lab-02-voice-receptionist/src/README.md), [lab-02-voice-receptionist/tests/README.md](lab-02-voice-receptionist/tests/README.md)
- Lab 03: [lab-03-invoice-processing/README.md](lab-03-invoice-processing/README.md)
- Lab 04: [lab-04-research-assistant/tests/README.md](lab-04-research-assistant/tests/README.md), [lab-04-research-assistant/src/README-wp2.md](lab-04-research-assistant/src/README-wp2.md)
- Lab 05: [lab-05-evaluation-platform/src/README.md](lab-05-evaluation-platform/src/README.md)
