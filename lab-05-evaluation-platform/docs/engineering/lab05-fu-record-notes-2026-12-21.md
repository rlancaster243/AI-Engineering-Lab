[register: ste-core]
# Lab 05 follow-up record notes, 2026-12-21

- **Status:** two record notes for brief `L0205-W7-L05-FU`, built under `docs/engineering/fu-followup-plan.md` (plan section 5). This is a new dated file. It edits no earlier file and no committed record. It changes no value. It sets no bar.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **Base and head:** base `main` at `b986f9e9f772db49f2e09d6770fd23f3850a4f8e`. The WP-6 base commit is `c9e108bc20bfd83a5a5761248265b3b7c836916f`.

## Note 1: WP-2 output change after L05-1 (WP-6 second read F1, PA WP-6 gate finding 1)

**The change (OBSERVED).** Three WP-2 output files differ between the WP-6 base (`c9e108bc`) and this worktree. Two files gain a detail key on 82 rows and move one scorer code hash. A third file moves its `baseline_sha256`. No value, no status, no label, and no other key changes. The WP-6 return did not name this change.

**Method (OBSERVED).** The WP-2 command `python3 -B src/run_lab05_wp2.py --out <dir>` ran twice, exit 0 each time:

1. on this worktree (after the 7 Lab 01 files and the 18 ingest copies were restored from git);
2. on a scratch export, `git archive c9e108bc20bfd83a5a5761248265b3b7c836916f lab-05-evaluation-platform` into `/tmp`, with the 7 frozen Lab 01 files restored from `9abdd24510527e6aaedb0227eda3790bcccb11bd` with `git show` (the base has no ingest files, and WP-2 does not read them). `check_frozen.py` exited 0 on the export after the restore (86 files).

Each of the 5 output files of the two runs was compared with a recursive JSON walk (dict keys, list items by index, scalar values). Bulky outputs stay untracked. The sha256 values below identify them.

| File | Walk result | Before sha256 (base `c9e108bc`) | After sha256 (this worktree) |
|---|---|---|---|
| `run-lab01-wp6-generator-grounding.json` | 83 differences: key `structurally_invalid_citations` present only after, on 82 `results[]` rows (`detail`); `scorer_set` entry `citation_valid_rule` `code_sha256` | `1fd632e641876c163440483ced01b2da2c0eb030cb335cd471693aec8194e487` | `7a3cc685676bdee18b558e8d9c33f9f294422b4558d77b2666c0f957ad1bf925` |
| `run-lab05-wp2-lab01-frozen-best-arm.json` | 83 differences, the same two kinds | `b26a84a8f09c26f8abd5eb999e112d43823dbb423e36fdcb7e77916918eeefc6` | `49bb4364bd244ec282668cf74e199d01afa76c6e1801d1f5c2f2d6c328b97094` |
| `diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp6-generator-grounding.json` | 1 difference: `baseline_sha256` | `4daf978d1cb7e6bc15b9bb181a63122c2316033e98d4b8eb8ab9c3d875013872` | `5c93e692ec01b5e1f5e7044119e5badb89178732718762e3cfb6abac65bf5b96` |
| `run-lab01-wp8-retrieval-best-arm.json` | 0 differences | `1569d3e93d0f93737af093f3f42e597cfaa6deef7e2ae6447ce7b2e61a557e81` | `1569d3e93d0f93737af093f3f42e597cfaa6deef7e2ae6447ce7b2e61a557e81` |
| `diff-lab05-wp2-lab01-frozen-best-arm-vs-lab01-wp8-retrieval-best-arm.json` | 0 differences | `d9e81cf33c0284f36ef7e02c4c3ef9f4f6e810ab54e65ec39f80bef658c253dd` | `d9e81cf33c0284f36ef7e02c4c3ef9f4f6e810ab54e65ec39f80bef658c253dd` |

Row count of `structurally_invalid_citations`: **82 rows in each of the two changed run files** (`run-lab01-wp6-generator-grounding.json` has 164 result rows and `run-lab05-wp2-lab01-frozen-best-arm.json` has 240; the 82 are the `citation_valid` rows in each). Every one of the 82 values is `0` (OBSERVED).

The scorer hash that moved: `citation_valid_rule` `code_sha256`, from `a1d1c87b4f05c83d3dc13ac4e060f928616f5499175c9dc773c04c699a3adae8` to `2f27177c3989ffcc0bf28d7d49691945ea6263db705c39fcdbab51cb05202488`. The `before` value equals the sha256 of the committed base copy `docs/engineering/wp6-base-versions/scorer_citation_valid.py.base`.

The diff file's `baseline_sha256` equals the sha256 of the run file `run-lab01-wp6-generator-grounding.json` in the same run (before `1fd632e6...e487`, after `7a3cc685...f925`). It moves because that run file moved (OBSERVED).

**Cause (INFERRED from the walk and the L05-1 change).** L05-1 changed `src/scorer_citation_valid.py`. The scorer code hash is part of each run record, and the new detail key is part of the scorer output. The baseline hash in the diff file follows the run file that it names. The walk found no other difference.

**What did not change (OBSERVED).** No result value, no status, no label, and no count moved in any of the 5 files. The committed WP-3, WP-4, WP-5, and WP-6 records are not rewritten. No committed WP-2 record exists to rewrite; the WP-2 outputs are untracked bulky outputs.

## Note 2: stale method sentence in the fresh WP-3 record (WP-6 second read, PA WP-6 gate finding 2)

**The sentence (OBSERVED).** The method text of the WP-3 suite, `src/canfail_suite.py` line 541, ends with:

> No scorer, diff, or validator was changed to close a gap.

The committed WP-3 record `docs/engineering/returns/evidence/wp3-canfail-record.json` holds the sentence once. A fresh WP-3 record (built by `python3 -B src/run_lab05_wp3.py --out <dir>` on this worktree) holds it once too.

**Why it is stale (CONFIRMED by the WP-6 return and the L05-1 change).** After L05-1, the sentence no longer describes the code. L05-1 changed `src/validate.py` and `src/scorer_citation_valid.py` to close the gaps of the three probes CF-FU3, CF-FU4, and CF-FU6. The fresh record shows those three probes as `detected`. The committed WP-3 record shows them as `grader_gap`.

**What is true (OBSERVED).** The sentence was true for the committed WP-3 record on its own date, 2026-12-20, when the three probes were gaps. It is not true for a fresh record. The committed record keeps it unchanged (rule 18).

**Why `src/canfail_suite.py` is not changed.** A change to the method string alters the fresh WP-3 record. The WP-6 record byte test and the new pin test `src/tests/test_fu_probe_pin.py` compare that record. The sentence is a known text difference between the committed WP-3 record and a fresh record. A reader must not take it for a result.

## Limits

- These notes record text and output facts only. They change no value and set no bar.
- Note 1 re-observed the change on this machine in scratch copies under `/tmp`. The hashes are of untracked outputs; a re-run on a clean export gives the same values only if the same inputs are restored.
- The cause in Note 1 is INFERRED. The walk shows what differs, not why. The change set of L05-1 supports the cause.
- OPEN, not closed here: the other carried follow-ups of the brief (full-suite `abstain_correct`, the L05-1 limits, DEV-W4-1, the group membership check, the `wilson()` clamp note, the WP-6 NITs, FU-L05-6, human review, FU-L05-8).
