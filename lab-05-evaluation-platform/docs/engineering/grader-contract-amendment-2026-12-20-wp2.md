[register: ste-core]
# Grader contract amendment, 2026-12-20 (Lab 05 WP-2)

Amends nothing in `grader-contract.md`; it records what WP-2 does beyond the 4.1 example and clarifies 4.2. Label: HELD (open for the contract owner to fold in).

1. **Optional extra fields (4.1).** `test_set.regression_only` (boolean) and `subject.evidence_sha256` (sha256 per evidence path) are optional. The validator checks them when present. A record shaped like the 4.1 example, without them, is valid. WP-2 records write both.
2. **`golden_sha256` is null.** No golden subset is locked, and the gold files are outside the frozen set, so there is no hash to write. `test_set.sha256` pins the (question id, subset) pairs seen in the evidence.
3. **Diff covers the union of dimensions (clarifies 4.2).** The diff covers every dimension in either record. A (question, dimension) pair only in the run is `added`. A pair only in the baseline is `removed`. No pair is dropped without a row. The validator derives the expected pairs from both records' results itself and rejects a diff that lacks any of them.
