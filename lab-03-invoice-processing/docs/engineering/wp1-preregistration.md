[register: ste-core]
# Lab 03 WP-1 pre-registration: invoice corpus and ground-truth fields

Packet: `L0205-W1-L03-WP1`. Seat: Gemini Bot. Branch: `gemini/lab03-wp1`. Base: `main` at `9abdd24510527e6aaedb0227eda3790bcccb11bd`.
Authority: Mesh brief `/workspace/labs-02-05/briefs/L0205-W1-L03-WP1.md`, sha256 `a18bf8170c2d7e2d236ac1343d40281dfb11d9f01f2ffe5bfd1615ce7daff116`. Russell approved the Labs 02-05 plan and told Mesh to start Wave 1 (Mesh chat, 2026-12-20 11:07 AM CT).
Pattern: copied from the Lab 01 pre-registration form at the base commit (`lab-01-document-assistant/docs/engineering/wp4b-preregistration.md`). Lab 01 files are not edited.

## Timing note
WP-1 builds a test set. It has no scored model run and no measurement. The corpus and the check script were written before this form. This form fixes the acceptance checks before the recorded acceptance run and before the can-fail proof. It does not claim that it predates the corpus.

## Objective
Write a synthetic invoice corpus and its ground-truth fields. Do not build the extraction pipeline. WP-2 builds the pipeline.

## Fixed inputs
- The corpus is synthetic. It has no real vendor data and no personal data.
- The ground truth uses a schema, not prose.
- The validation rules live in code. Confidence is not validation.
- Money values are decimal strings with 2 decimals. Code uses `decimal.Decimal`.
- The valid date range is `2026-01-01` to `2026-12-31`, inclusive (`corpus/date-range.json`).
- The vendor registry holds 8 fictional vendors (`corpus/vendor-registry.json`).

## Validation rules, fixed now
The check script `tests/check_corpus.py` applies these rules to the ground-truth values:
1. Each line amount equals quantity times unit price. The subtotal equals the sum of the line amounts. A break is `arithmetic`.
2. The total equals the subtotal plus the tax. A break is `wrong_total`.
3. The invoice date is in the valid date range. A break is `date_out_of_range`.
4. The vendor id is in the registry, and the vendor name matches the registry name. A break is `unknown_vendor`.
5. The tax equals the subtotal times the registry tax rate, rounded half up to cents. A break is `tax_mismatch`. Rule 5 does not run for an unknown vendor, because no registry rate exists.
The computed failure list must equal `expected_failures` for each invoice.

## Acceptance checks, fixed now
1. `python3 lab-03-invoice-processing/tests/check_corpus.py` exits 0 on the clean corpus.
2. Can-fail proof: copy the lab folder to a scratch folder outside the repo. Change one total in the scratch copy. The check script exits non-zero on the scratch copy. Record the command, the output and the exit codes.
3. Each failure-case type has at least one invoice: `wrong_total`, `date_out_of_range`, `unknown_vendor`, `tax_mismatch`. List the invoice ids for each type.
4. The golden subset is locked. Its sha256 is recorded in `tests/ground-truth.json` and in `tests/golden-subset.sha256`. The check script recomputes the hash.
5. The unit tests pass: `python3 -m unittest lab-03-invoice-processing/tests/test_check_corpus.py`.
The packet passes WP-1 acceptance only when checks 1 to 5 all hold.

## Predictions, written before the recorded acceptance run
1. The clean-corpus check exits 0 with `problems=0`.
2. A change of one total in a scratch copy makes the check exit 1.
3. Each of the four failure-case types has exactly 2 invoices.

## Not set in this packet
This packet sets no measurement bar and no routing threshold. The bars are Russell's open decision.
This packet builds no extraction pipeline, no router and no OCR step.

## Reporting, fixed now
The return file `lab-03-invoice-processing/docs/engineering/returns/RT-1-lab03-wp1-return.md` records each check with its command, output and exit code. Each claim carries a label: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN or BLOCKED.
