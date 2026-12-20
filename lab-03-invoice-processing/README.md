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
