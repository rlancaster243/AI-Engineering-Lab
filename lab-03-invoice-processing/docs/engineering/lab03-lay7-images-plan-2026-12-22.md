[register: ste-core]
# Lab 03 Scope B Packet 2 Plan: LAY-7 Degraded Images and PR 44 Follow-ups F1 to F4 (L03-LAY7-IMAGES)

Date: 2026-12-22 (CT)
Brief: `/workspace/labs-02-05/briefs/L03-LAY7-IMAGES.md` (sha256 `dc72901efbb313c77b51dd31ac1fa1c80a145694e8cc36bb6cfd629db14180de`)
Approved plan: `/workspace/labs-02-05/plan/lab03-scope-b-ocr-plan.md` (sha256 `806a47f6b05df02f471dd1f6e098c12005c5b9932d8260eae6d0440ab48d8aba`)
LAY-7 definition: `/workspace/labs-02-05/plan/lab03-other-layouts-plan.md` section 3
Base commit: `26fec83fd9d0965ac42d8043325a7f9a960dce12`
Branch: `gemini/lab03-lay7-images` (local commits only; no push; no PR)
Models: `gemini-4-helium` primary builder and bounded real OCR run; `gemini-4-neon` advisor.
Spend cap: $25.00 USD carried cap covering both the builder lane and the one bounded real LAY-7 OCR run together.

## Scope and Items

This packet builds the ten items in brief `L03-LAY7-IMAGES`:

| Id | Item | Planned path(s) |
|---|---|---|
| G | LAY-7 deterministic renderer and manifest | `src/render_lay7_images.py`, `fixtures/lay7-manifest.json` |
| R | Opt-in LAY-7 runner support | `src/run_scope_b_ocr.py` (add opt-in `--image-set lay7`; default unchanged) |
| K | LAY-7 compare script with fake OCR arm | `tests/compare_lay7_images.py` |
| F1 | Fail-closed ledger read and `spent()` | `src/gemini_client.py` (valid-ledger behavior unchanged) |
| F2 | Defense-in-depth key scrubbing on mismatch and success | `src/gemini_client.py` |
| F3 | Unit tests for runner on-disk image sha256 guard (clean and LAY-7) | `tests/test_lay7_images.py` |
| F4 | Opt-in on-disk fixture check flag `--check-disk` | `src/render_fixtures.py` (default and `--check` unchanged) |
| T | 100% offline mocked tests with audit hook and 0 sockets | `tests/test_lay7_images.py` |
| L | One bounded `gemini-4-helium` real OCR run on the 96 LAY-7 images | `docs/engineering/returns/evidence-lay7-images/lay7-measurement.json` |
| D | Appended README note and return bundle | `README.md` (append after line 157 only), `docs/engineering/returns/RT-11-lab03-lay7-images-return.md`, `docs/engineering/returns/evidence-lay7-images/` |

## Out of Scope

- `N1` (`src/extractor.py` item after `Subtotal:` routes `pass`): stays untouched for next packet `L03-N1-FU`.
- All other existing `src/` files (`src/extractor.py`, `src/ocr_adapter.py`, `src/run_wp4.py`, `src/gemini_ocr_adapter.py`, `src/layout_adapter.py`, `src/fake_ocr.py`, etc.).
- `.github/` workflow files, root `README.md`, `lab-03-invoice-processing/.gitignore`, other lab folders, WP-1 corpus, earlier tests (Rule 18), earlier returns RT-1 to RT-10, `fixtures/manifest.json`, `fixtures/layouts/`, and all committed `outputs/`.
- No measurement bar, no floor, and no routing threshold is set.

## LAY-7 Variants, Parameters, and Seed

`src/render_lay7_images.py` uses Python stdlib only. It starts from the clean grayscale render produced by `src/render_fixtures.py` for each of the 32 WP-1 corpus invoices and produces 3 degraded variants per invoice (96 PNGs total):

- Fixed integer seed: `20261222`
- Per-image deterministic PRNG seed: derived from `sha256(f"{seed}:{invoice_id}:{variant}")` so two renders produce byte-identical PNGs.
- Variants and parameters:
  1. `rotated`: deterministic rotation angle in degrees chosen per invoice from `[-3.0, -1.5] U [1.5, 3.0]` (signed, rounded to 2 decimal places) with bilinear interpolation and expanded white (`255`) canvas padding so no text is clipped.
  2. `low_contrast`: linear grayscale remap of `[0, 255]` to `[110, 215]` (foreground `110`, background `215`, contrast span `105`).
  3. `light_noise`: deterministic additive uniform pixel noise in `[-28, +28]` plus sparse salt-and-pepper speckles at probability `0.008` (half `0`, half `255`), clamped to `[0, 255]`.
- Modes:
  - Default write: renders all 96 PNGs to `fixtures/images/lay7/<invoice_id>__<variant>.png` and writes `fixtures/lay7-manifest.json`.
  - `--check`: renders the 96 images twice to temporary directories, verifies both renders are byte-identical, and compares all 96 sha256, width, and height values against `fixtures/lay7-manifest.json`.
  - `--check-disk`: reads the 96 on-disk PNGs under `fixtures/images/lay7/` without writing any file and compares their sha256 values against `fixtures/lay7-manifest.json`; exits non-zero on missing, truncated, or modified files.

## Output Paths, Ledger Path, and Fake OCR Arm

- Rendered LAY-7 images (untracked, ignored by existing `.gitignore`): `fixtures/images/lay7/`
- Committed LAY-7 manifest: `fixtures/lay7-manifest.json`
- Default LAY-7 runner output directory (untracked, ignored by existing `.gitignore`): `fixtures/images/lay7-run/` (contains `ocr/<invoice_id>__<variant>.txt`, `lay7-result.json`, and default ledger `fixtures/images/lay7-run/ledger.jsonl`).
- Bounded real run ledger path: stored outside the worktree (or under `fixtures/images/lay7-run/`), never committed; its sha256 is committed in `docs/engineering/returns/evidence-lay7-images/lay7-measurement.json`, RT-11, and `/workspace/handoffs/L03-LAY7-IMAGES/handoff-manifest-v1.json`.
- Fake OCR arm input (item 13): `src/fake_ocr.py` reads plain-text files, not images. The fake OCR arm input is therefore the WP-1 source text `corpus/invoices/INV-xxx.txt` for each invoice, read through the unchanged `src/fake_ocr.py`. This is a clean-text reference arm and cannot measure image degradation; this limit is recorded in the measurement file, README, and RT-11.

## No Measurement Bar

No measurement bar, floor, or routing threshold is set in this packet. The Packet 1 clean baseline (32/32 transcript exact, 32/32 all fields match, Wilson 95% [0.892821, 1.0], routing 24/8/0, 0 wrong routes, $0.2545305 estimated spend) is recorded only as a comparison reference. Any lower count on a degraded variant is reported plainly as a finding.
