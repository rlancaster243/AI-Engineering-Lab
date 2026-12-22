# Lab 03 — Invoice Processing (WP-1: Corpus & Ground Truth)

This folder contains the synthetic invoice corpus, vendor registry, valid date range, ground-truth labels, locked golden subset, and validation check script for Lab 03 WP-1.

All data in this folder is entirely synthetic. Vendor names, item descriptions, dates, and invoice numbers are invented for testing purposes and do not correspond to real companies, people, or transactions.

## File Layout

- `corpus/vendor-registry.json` — Registry of 8 fictional vendors (`V-001`..`V-008`) and their tax rates.
- `corpus/date-range.json` — Valid invoice date range (`2026-01-01` through `2026-12-31`, inclusive).
- `corpus/invoices/INV-001.txt` .. `INV-032.txt` — 32 fixed-layout plain-text synthetic invoices (24 valid, 8 labeled failure cases covering `wrong_total`, `date_out_of_range`, `unknown_vendor`, and `tax_mismatch`, 2 each).
- `corpus/generate_corpus.py` — Deterministic generator script (Python stdlib only) that builds the corpus, golden subset, checksums, and ground truth.
- `tests/ground-truth.json` — Ground-truth schema and printed invoice values with SHA-256 hashes and expected validation outcomes.
- `tests/golden-subset.json` — Locked golden subset of 8 sorted invoice IDs (6 valid, 2 failure cases of different types).
- `tests/golden-subset.sha256` — SHA-256 checksum for `golden-subset.json`.
- `tests/check_corpus.py` — Validation script checking schema, text-to-ground-truth parity, file hashes, arithmetic/business rules, expected failures, and golden subset integrity.
- `tests/test_check_corpus.py` — Unit tests for `check_corpus.py` using temporary copies of this folder.
- `docs/engineering/wp1-preregistration.md` — Pre-registration form for WP-1.
- `docs/engineering/returns/RT-1-lab03-wp1-return.md` — WP-1 return file.

## Usage

Run the corpus check (stdlib Python 3 only):

```bash
python3 lab-03-invoice-processing/tests/check_corpus.py
```

Run the unit tests:

```bash
python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py
```

Regenerate the corpus deterministically:

```bash
python3 lab-03-invoice-processing/corpus/generate_corpus.py
```

## WP-2: Extraction Pipeline (Fake OCR)

WP-2 adds a stdlib-only extraction pipeline that reads the synthetic plain-text invoices via a fake OCR adapter and records printed values without validating or recomputing them.

### WP-2 Files

- `src/fake_ocr.py` — Reads one invoice text file as UTF-8 and returns its text (no OCR service, no network).
- `src/extractor.py` — Label-based parser producing one record per invoice with a `missing` list for unreadable fields. Does not read ground truth, the vendor registry, or the date range.
- `src/run_pipeline.py` — Runs `fake_ocr` and `extract` over `corpus/invoices/INV-001.txt` .. `INV-032.txt` and writes `outputs/extracted.json`.
- `outputs/extracted.json` — Extracted records produced by running `src/run_pipeline.py`.
- `tests/check_extracted.py` — Structure check for `outputs/extracted.json` (schema, types, formats, and null/`missing` consistency).
- `tests/compare_extracted.py` — Compares `outputs/extracted.json` against `tests/ground-truth.json` (counts only; no threshold or verdict).
- `tests/test_wp2_pipeline.py` — Unit tests for the WP-2 modules using temporary directories and inline invoice text.
- `docs/engineering/wp2-preregistration.md` — Pre-registration form for WP-2.

### WP-2 Usage

```bash
python3 lab-03-invoice-processing/src/run_pipeline.py
python3 lab-03-invoice-processing/tests/check_extracted.py
python3 lab-03-invoice-processing/tests/compare_extracted.py
python3 -m unittest lab-03-invoice-processing/tests/test_wp2_pipeline.py
```

## WP-3: Validation and Router Failure Cases

WP-3 adds a stdlib-only validator and router on the WP-2 extracted records. The validator applies the rules in code. It does not use a confidence value. The router sends each record to `pass`, `fail`, or `human-review`, and each routed record names a field and a reason.

### WP-3 Files

- `src/validator.py` — Rules V0 to V5: field check, line arithmetic, total equals subtotal plus tax, date in range, vendor exists with matching name, tax equals subtotal times the registry rate (half up to cents).
- `src/router.py` — Routes a record from its findings. A missing or unparseable field routes to `human-review`. No routing threshold is set.
- `src/run_validation.py` — One command that validates and routes the 32 invoices and the new failure cases, and writes `outputs/routed.json`.
- `cases/wp3-failure-cases.json` — 8 new failure cases: each labeled failure type, a missing field, an unparseable field, a missing line amount, and a human-review case with a rule break.
- `outputs/routed.json` — Routed records produced by `src/run_validation.py`.
- `tests/compare_validation.py` — Compares routes and failures with `tests/ground-truth.json` and the case labels (counts only; no bar or threshold).
- `tests/test_wp3_validation.py` — Unit tests for the WP-3 modules.
- `docs/engineering/wp3-preregistration.md` — Pre-registration form for WP-3.

### WP-3 Usage

```bash
python3 lab-03-invoice-processing/src/run_validation.py
python3 lab-03-invoice-processing/tests/compare_validation.py
python3 -m unittest lab-03-invoice-processing/tests/test_wp3_validation.py
```

## WP-4: OCR Adapter Layer (Scope A)

WP-4 Scope A adds the OCR adapter layer before the dependency pick. It adds no real OCR engine and installs no package. The default adapter is the fake OCR.

### WP-4 Files

- `src/ocr_adapter.py` — OCR adapter interface result schema, the fake OCR adapter, and the selector. The default adapter is `fake_ocr`. `LAB03_OCR_ADAPTER` or `--adapter` can name another registered adapter.
- `src/render_fixtures.py` — Deterministic stdlib PNG renderer for the 32 text invoices. It writes untracked images to `fixtures/images/` and the committed manifest `fixtures/manifest.json`. `--check` renders to a temporary directory and compares sha256 values.
- `src/run_wp4.py` — One command that runs the selected OCR path, extraction, validation, and routing on all 32 invoices and writes `outputs/wp4-result.json`.
- `outputs/wp4-result.json` — WP-4 result produced by `src/run_wp4.py`.
- `fixtures/manifest.json` — Render tool, settings, and sha256 values for the text and image of each invoice.
- `tests/ocr_contract.py` — Contract checks that each OCR adapter, fake or real, must pass.
- `tests/compare_wp4.py` — Compares `outputs/wp4-result.json` with `tests/ground-truth.json` (counts only; no bar or threshold).
- `tests/test_wp4_ocr.py` — Unit tests for the WP-4 modules.
- `docs/engineering/wp4-preregistration.md` — Pre-registration form for WP-4.

### WP-4 Usage

```bash
python3 lab-03-invoice-processing/src/render_fixtures.py
python3 lab-03-invoice-processing/src/render_fixtures.py --check
python3 lab-03-invoice-processing/src/run_wp4.py
python3 lab-03-invoice-processing/tests/compare_wp4.py
python3 -m unittest lab-03-invoice-processing/tests/test_wp4_ocr.py
```

## Other invoice layouts (L03-LAYOUTS)

Adds layout detection and normalization for 6 non-WP-1 plain-text invoice layouts (`LAY-1` to `LAY-6`) plus unknown-layout routing to `human-review` (`UNK`), without modifying earlier `src/` modules or setting any bar or threshold.

### L03-LAYOUTS Files

- `fixtures/layouts/LAY-1-*.txt` .. `LAY-6-*.txt`, `UNK-*.txt` — 26 synthetic fixtures reusing WP-1 printed values.
- `fixtures/layouts/ground-truth.json` — Layout fixture metadata, printed-as-printed values, WP-1 record values, and expected routes.
- `fixtures/layouts/manifest.json` — SHA-256 manifest for the 26 layout fixtures and `fixtures/layouts/ground-truth.json`.
- `src/layout_adapter.py` — Detects printed layout (`WP-1`, `LAY-1`..`LAY-6`, or `unknown`) and normalizes to the WP-1 template before calling `extractor.extract()`.
- `tests/run_layouts.py` — Runs `fake_ocr`, `layout_adapter`, `validator`, and `router` on the layout fixtures and writes `outputs/layouts-result.json` (or `--out`).
- `tests/compare_layouts.py` — Verifies the manifest and compares records and routes with `fixtures/layouts/ground-truth.json` (counts only; no bar). Also reports unchanged `src/extractor.py` baseline route counts.
- `tests/test_layouts.py` — Unit tests and temporary-copy can-fail tests for the layout adapter, manifest, runner, and compare script.
- `outputs/layouts-result.json` — Result written by `tests/run_layouts.py`.

### L03-LAYOUTS Usage

```bash
python3 lab-03-invoice-processing/tests/run_layouts.py
python3 lab-03-invoice-processing/tests/compare_layouts.py
python3 -m unittest lab-03-invoice-processing/tests/test_layouts.py
```

## Follow-up note: LAY-5 leading zero group (L03-LAYOUTS-FU, F1)

`_clean_money` turns `"$0,018.90"` into `"18.90"` and keeps `"$0018.90"` as `"0018.90"`. The L03-LAYOUTS packet plan line 23 says the adapter keeps the digits as printed, which gives `0018.90`. Brief L03-LAYOUTS item 9 asks for the WP-1 record format. The layout ground truth records `18.90`. The PA gate accepts `18.90` as format normalization. The code does not change.

## Scope B: opt-in real Gemini OCR (L03-SCOPE-B-OCR)

Scope B Packet 1 adds an opt-in real OCR path using `gemini-4-helium`. The offline `fake_ocr` adapter remains the default, is unchanged, and CI requires no API key and no network access. `gemini_ocr` is not registered in `src/ocr_adapter.py`.

Run the opt-in runner (requires `GEMINI_API_KEY` set in the environment only; never stored in code, outputs, or logs):

```bash
python3 lab-03-invoice-processing/src/run_scope_b_ocr.py
```

The runner enforces a pre-call spend cap defaulting to `$25.00` USD (`--cap-usd 25.0`), writes the untracked JSONL ledger and OCR outputs under `lab-03-invoice-processing/fixtures/images/scope-b/`, and refuses output or ledger paths inside the lab folder outside `fixtures/images/`.

Compare the Scope B outputs against the corpus and `tests/ground-truth.json` (counts and Wilson 95% intervals only; no bar or routing threshold is set):

```bash
python3 lab-03-invoice-processing/tests/compare_scope_b_ocr.py
```

## Scope B Packet 2: LAY-7 degraded images and follow-ups (L03-LAY7-IMAGES)

Packet 2 adds deterministic degraded LAY-7 invoice images (96 PNGs) and keeps
the offline `fake_ocr` pipeline as the default with no network or API calls.

- `src/render_lay7_images.py`: renders the 96 LAY-7 PNGs into
  `fixtures/images/lay7/` using the manifest seed. Use `--check` to verify
  re-rendered hashes against `fixtures/lay7-manifest.json`, and `--check-disk`
  to verify existing on-disk PNGs without overwriting them.
- `src/render_fixtures.py --check-disk`: verifies the 32 clean on-disk fixture
  PNGs against `fixtures/manifest.json` without overwriting existing files.
- `src/run_scope_b_ocr.py --image-set lay7`: opt-in runner (requires
  `GEMINI_API_KEY`; default output `fixtures/images/lay7-run/`). Renders only
  missing LAY-7 PNGs, hashes all 96 on-disk PNGs before any API call, stops on
  cap, ledger, model, or billing errors, and writes `lay7-result.json`.
- `tests/compare_lay7_images.py`: compares LAY-7 OCR results against baseline
  outputs for packet reporting.
