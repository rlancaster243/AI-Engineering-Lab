[register: ste-core]
# RT-6 - Lab 05 WP-6 return bundle (hardening pick-two and evidence ingest)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no model call, no LLM judge call.

## Requested (Mesh assignment ask-wmqeri; brief L0205-W6-L05-WP6)
Build the Lab 05 WP-6 packet. Build the two picks that Russell chose. L05-1 closes the grader gaps CF-FU3, CF-FU4, and CF-FU6. L05-2 builds the partial `abstain_correct` scorer for Q01 to Q20. Beside the picks, ingest frozen evidence copies of Labs 02, 03, and 04, pinned by sha256. Branch `claude/lab05-wp6`, base `main` at `c9e108bc20bfd83a5a5761248265b3b7c836916f`. Brief sha256 `628bf9a7827b9c864f4e50045bc54386ac243a766f06870da13268595f3fd57a`, checked before the start. The hash matched. Commit only. No push, no PR, no comment.

## Result (OBSERVED)
- Hardening plan: `docs/engineering/wp6-hardening-plan.md`. It is the first commit after the base (`66fdfc0`, 2026-12-21 07:45:53 CT). It names the two picks, the ingest list with sha256, the before values, and the expected can-fail signals. It sets no bar.
- L05-1: `src/validate.py` (CF-FU3, CF-FU6) and `src/scorer_citation_valid.py` (CF-FU4). `src/canfail_suite.py` and `src/diff.py` are unchanged.
- L05-2: new file `src/scorer_abstain_correct.py`. It is not registered in `dimensions.py`.
- Ingest: `frozen/lab-02/MANIFEST.sha256`, `frozen/lab-03/MANIFEST.sha256`, `frozen/lab-04/MANIFEST.sha256`, the new check `frozen/check_frozen_ingest.py`, and the restore helper `frozen/restore_ingest.py`. The 18 copies are untracked (see Ingest limits).
- One command: `src/run_lab05_wp6.py`. It runs `check_frozen.py` and the ingest check first, and it refuses (exit 1, writes nothing) unless both pass.
- WP-6 record: `docs/engineering/returns/evidence/wp6-hardening-record.json`, sha256 `d6e9362d5afb40636d938cffdb577365effb9a0a611502c73c020a68ae453230`.
- Contract amendment: `docs/engineering/grader-contract-amendment-2026-12-21-wp6.md`. `grader-contract.md` is unchanged.
- Correction: `docs/engineering/wp6-corrections-2026-12-21.md`.
- Can-fail proofs: `src/canfail_lab05_wp6.py`, with committed base copies in `docs/engineering/wp6-base-versions/`.

## Attempted
The worker (`claude-sonnet-5-5`, medium) wrote the plan, the build, and the fixes. The operator made the worktree and fetched the base read-only. The operator restored the frozen files. The operator ran the read-only reviews (`claude-opus-5-5`, medium) and the clean-export checks. The operator wrote this return.

## Commit order (OBSERVED, git log)
1. `66fdfc0f2f51ea96a35f4475e0f531e3066663fe` hardening plan (first commit after the base)
2. `15c5d5018837532c94c9ab7e0cee642da570d70a` L05-1
3. `04a04e0db298d0c3ec9a1c3a0898bc7d8dff4243` L05-2
4. `dffe1316cb2fc7114970e6cdca14cc1618ad0692` ingest manifests, check, restore helper
5. `66b162867a5ada1f90e29cb451b28303a2bc7e8a` WP-6 command, record, proofs, amendment, README
6. `87c0a601b468e54c3a4355b3f4f0bfd690f3537c` skip the blob comparison test without a repository
7. `3bab6b00d29e086abe6b8a5523e2923c2db94087` proof (a) uses committed base copies
8. `055b9bbe92e58334cd68f7dbe5bda44eb7f17804` base copies test imports testsupport
9. `a10da5194a1da875bb479738eab48b10cc8bb8ef` review fixes
10. This return file is the next commit.

## Restore steps (OBSERVED)
1. Amendment 1: from `lab-05-evaluation-platform/`, restore each of the 7 missing frozen Lab 01 files with `git show 9abdd24510527e6aaedb0227eda3790bcccb11bd:<source path> > frozen/lab-01/<frozen path>`.
2. Ingest (definition 6): from `lab-05-evaluation-platform/`, for each line of `frozen/lab-0N/MANIFEST.sha256`, run `git show c9e108bc20bfd83a5a5761248265b3b7c836916f:<source path> > frozen/lab-0N/<frozen path>`. `python3 -B frozen/restore_ingest.py` does the same step.
3. On a `git archive` export, run both restores in a repository that holds the commits. Then copy the files into the export at the same frozen paths.
4. On the clean export, before the restores, `check_frozen.py` exits 1 (7 missing) and `check_frozen_ingest.py` exits 1 (18 missing). After the restores, both exit 0.

## Before and after per pick (OBSERVED, clean export after the restores)
| Pick | Item | Base `c9e108b` | Head |
|---|---|---|---|
| L05-1 | Probe catch (CF-FU3, CF-FU4, CF-FU6) | 0 of 3 (`grader_gap`) | 3 of 3, each by its expected signal |
| L05-1 | Required WP-3 cases detected | 8 of 8 | 8 of 8 |
| L05-1 | Control false alarms | 0 | 0 |
| L05-1 | WP-5 probe 95% Wilson interval | [0.000000, 0.561497] | [0.438503, 1.000000] |
| L05-2 | Partial `abstain_correct` | not built | built: pass 17, fail 3, n 20 |
| Both | Unit tests | 192 OK | 248 OK (192 earlier, 56 new, 2 skipped on the export) |

- CF-FU3: the validator rejects `detail.fail_statuses = {"note": 75}`. The reason starts with "blended or combined score key". Keys of `grounding` `fail_statuses` must match `^(PASS|FAIL)_[A-Z0-9_]+$`.
- CF-FU6: the validator rejects `test_set.id` `other-test-set-id`. The reason names `test_set.id`. It also checks `test_set.sha256` for every id.
- CF-FU4: the diff shows `regressed` for (F01, `citation_valid`). The scorer checks the structure of unchecked citations on claim-less rows. It checks the section number (01 to 05) and the ordinal (inside the section chunk count). It also checks the section title and that the two source names are equal.
- L05-1 limit (INFERRED): the frozen set holds no full chunk list. A well-formed id with the right title and an ordinal inside the range is not caught, even if no chunk holds it. The CF-FU3 check covers `fail_statuses` only, not `invalid_reasons`.
- The WP-5 Wilson values are recorded here, because rule 23 keeps the committed WP-5 record unchanged. The WP-6 record holds the probe counts, but not the intervals.

## L05-2 results (OBSERVED)
- Flag source: `frozen/lab-01/docs/engineering/returns/evidence/harness-output.txt` line 23 (`PASS answerable flags: Q01..Q16 true, Q17..Q20 false`), sha256 `6e9d2bb3418e1e518831f298b5633fef68e7370db27324b05ba38a012df2c294`.
- Answer source: `frozen/lab-01/checker/output/wp6/mapping-generate.json`, rows Q01 to Q20, field `answer_kind`, sha256 `71c21865cc57cfd086257ebebabc56b848d863413378afc99d44e9851a9a7995`. `exact_refusal` means the system abstained. No answer was invented. The file is one of the 7 restored frozen Lab 01 files.
- Counts: pass 17, fail 3, n 20. The fails are Q07, Q11, and Q13. Each is answerable, and the system abstained.
- One result per question. No blended score. The full-suite `abstain_correct` stays OPEN, because the H, F, and INJ rows have no frozen answerable flag.

## Ingest (OBSERVED)
Each copy matches its manifest sha256 and its source blob at the base (`check_frozen_ingest.py --source-ref c9e108bc20bfd83a5a5761248265b3b7c836916f --repo <worktree>` exits 0).

| Lab | Frozen path | Source path at the base | sha256 |
|---|---|---|---|
| 02 | `frozen/lab-02/docs/engineering/returns/RT-L02-WP1-return.md` | `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP1-return.md` | `943258293ae44572d5b504e298af08e094dfe2f7ba83897caf5d1d612e2eb2ae` |
| 02 | `frozen/lab-02/docs/engineering/returns/RT-L02-WP2-return.md` | `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP2-return.md` | `817768e122bf20937aaddd400695c52ae082a3603691b309bfe4f5bb6901ce2a` |
| 02 | `frozen/lab-02/docs/engineering/returns/RT-L02-WP3-return.md` | `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP3-return.md` | `3834f940bf245c983c68c8599cee8221ee77a9b068dc1a2f5792decdeb9405dd` |
| 02 | `frozen/lab-02/docs/engineering/returns/RT-L02-WP4-return.md` | `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP4-return.md` | `66ecab796ebe9385a3193bb835e8ba02a560066d97dcb5999e1f046a95aabd10` |
| 02 | `frozen/lab-02/docs/engineering/returns/RT-L02-WP5-return.md` | `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP5-return.md` | `1240e9a7abf4c06fcf98486858c215c7d597a6d1630599af46e60b58fca939d3` |
| 02 | `frozen/lab-02/docs/engineering/returns/evidence-wp5/measurement-record.json` | `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp5/measurement-record.json` | `c2264d4ebf123c9c9fde8a46124e55913197b0bc5ddc29fe1338ebd073ecf50a` |
| 03 | `frozen/lab-03/docs/engineering/returns/RT-1-lab03-wp1-return.md` | `lab-03-invoice-processing/docs/engineering/returns/RT-1-lab03-wp1-return.md` | `979ab1c1131badbc389766b2ad08c5d02fec76bb525ab0c75b3005b2f10cc00e` |
| 03 | `frozen/lab-03/docs/engineering/returns/RT-2-lab03-wp2-return.md` | `lab-03-invoice-processing/docs/engineering/returns/RT-2-lab03-wp2-return.md` | `19266d2fcb6933dd783b046688daaba035c9219259895fd5873ad73d7d1e2d93` |
| 03 | `frozen/lab-03/docs/engineering/returns/RT-3-lab03-wp3-return.md` | `lab-03-invoice-processing/docs/engineering/returns/RT-3-lab03-wp3-return.md` | `5482c61ce5843a925153f9e0592e80c59e2f56916bbf2b99c84515e3d6a53795` |
| 03 | `frozen/lab-03/docs/engineering/returns/RT-4-lab03-wp4-return.md` | `lab-03-invoice-processing/docs/engineering/returns/RT-4-lab03-wp4-return.md` | `78092aaeb5fb476f7174d966f3e1dc54fe754753be7d7ff0ee43d3b780f26ec3` |
| 03 | `frozen/lab-03/docs/engineering/returns/RT-5-lab03-wp5-return.md` | `lab-03-invoice-processing/docs/engineering/returns/RT-5-lab03-wp5-return.md` | `3090a2bceb5d89aca1296fb88e37f3adc1fb5faed6733b0b5ed4ad32d5fe1597` |
| 03 | `frozen/lab-03/outputs/wp5-measurement.json` | `lab-03-invoice-processing/outputs/wp5-measurement.json` | `8f4adc138d0d023a872ee293743144488b02652588a47e3844b3b1993049a080` |
| 04 | `frozen/lab-04/docs/engineering/returns/RT-L04-WP1-return.md` | `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP1-return.md` | `efa1ff34a9a5ae766aba30b1a7b0fab4143a5514ab90dcfc9b27b6b3273719d4` |
| 04 | `frozen/lab-04/docs/engineering/returns/RT-L04-WP2-return.md` | `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP2-return.md` | `009dbf3915e7cb48ea3b2d5bdbb259f37656b986aefaf7c62f8dbfea3a69d15a` |
| 04 | `frozen/lab-04/docs/engineering/returns/RT-L04-WP3-return.md` | `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP3-return.md` | `dcf0e99a2f2479f7bc02c104df839485b9a41b243cb976cf9c5f9a53caedbf33` |
| 04 | `frozen/lab-04/docs/engineering/returns/RT-L04-WP4-return.md` | `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP4-return.md` | `0a4d0550f9a6c1e863d5fa4a7ddb8c835c4683729d7caa50437b37dba5560b35` |
| 04 | `frozen/lab-04/docs/engineering/returns/RT-L04-WP5-return.md` | `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP5-return.md` | `c544e19f54bc0c1a8e14865e4f418cca20ac734022da78a0e9970bd8aa741ba6` |
| 04 | `frozen/lab-04/outputs/wp5-measurement.json` | `lab-04-research-assistant/outputs/wp5-measurement.json` | `ed5418b89af78cd1661581a56fd5f065338fff8d5b659cf3b016d4cf1a5d4586` |

Manifest sha256 values:
- `frozen/lab-02/MANIFEST.sha256`: `6611b4ef8ab9e9a38f14fcea11ea101ccb51e4120cd006532f8a626b3dcc909f`
- `frozen/lab-03/MANIFEST.sha256`: `05796e668e4b7aaff74dda96f93b0f18a785b2d7076719f9ce88a3f4ab0363c8`
- `frozen/lab-04/MANIFEST.sha256`: `eeccba1e2d43ad3b7c91c9de944e35638d7b487a5af5c9b1c969adc9f5dbf93a`

Check result: `check_frozen_ingest.py` prints `OK: 18 listed files in 3 labs, 0 problem(s)` and exits 0.

### Ingest limits
- The 18 copies hold 9,787 lines. With the WP-6 code, tracking them passes the 7,500 added-line cap. So definition 6 applies: the three manifests are tracked, and the copies stay untracked. `.gitignore` is unchanged, so `git status` shows the 18 copies as untracked. That is expected.
- The restore step above restores the copies from the base commit. A clean checkout needs this step before the ingest check.
- The grader and the WP-6 code read `frozen/` only. The source paths appear only in the manifests and as git arguments of the restore helper. No WP-6 code opens a live folder of Lab 02, 03, or 04 at grade time (OBSERVED by a test that intercepts file access, and by code reading).

## Agreement (reported separately, no blended score)
- Human agreement: OPEN, `human_n` 0. No human label was written. No agent label counts as a human label.
- Agent agreement: WP-6 did not recompute it. The WP-4 record reports 19/19 as an agent-agreement proxy.
- Judged rows: 0.

## Acceptance (OBSERVED on a clean git archive export, after both restore steps; final head is the return commit, rerun after this commit)
| # | Check | Result |
|---|---|---|
| 1 | `frozen/check_frozen.py` | `OK: 86 listed files, 0 problem(s)`, exit 0 |
| 2 | WP-2, WP-3, WP-4 commands | exit 0 each. Committed WP-3 record `f9effa35...dc4e` and WP-4 record `0d0a471d...b094` unchanged. The fresh WP-3 output is `afcaf3e3...31f2`, because the three probes are now detected. The WP-4 rerun is byte-identical. |
| 3 | WP-5 command | exit 0. Committed WP-5 record `ce9fbfc2...ead6` unchanged. The fresh WP-5 output is `c5db78f9...3eae`. |
| 4 | Unit tests | 248 OK (2 skipped on the export, both because no repository holds the base commit). Each module passes when run alone. |
| 5 | L05-1 probes | 3 of 3 caught, each by its expected signal. Base: 0 of 3. |
| 6 | Required and control | 8 of 8 required detected. Control 0 false alarms. Base: the same. |
| 7 | L05-2 | pass 17, fail 3, n 20. Flag source named. Before: not built. |
| 8 | L05-2 no blended score | no blended score. Full suite OPEN. |
| 9 | Ingest hashes | 18 of 18 match the manifests and the base blobs. Ingest check exit 0. |
| 10 | Frozen reads only | WP-6 code reads `frozen/` only. |
| 11 | Lab 01 frozen set | `frozen/lab-01/`, its manifest, and `check_frozen.py` unchanged. |
| 12 | Can-fail proofs | (a) to (d) red as expected. See below. |
| 13 | No bar | the record holds `"bar": null`. No line in the diff sets a bar, a floor, or a threshold. The DEV-9 bar phrase does not appear in the diff. |
| 14 | Rules 16 and 18 | unchanged. See scope self-check. |
| 15 | No model call | none. No LLM judge call, no paid service. |
| 16 | Restore and ingest limits | recorded above. |

Two unit tests skip on the export: the git-blob comparison of the base copies, and the restore helper test. Both need a repository. In the worktree they run.

## Can-fail proofs (OBSERVED, clean export, scratch copies only)
```
(a) remove the L05-1 fix: the three probes are not caught again
command: python3 -B src/run_lab05_wp3.py --out <scratch out>   (head files, scratch copy)  exit 0
output: probes: CF-FU3=detected, CF-FU4=detected, CF-FU6=detected; probes caught 3 of 3; required detected 8 of 8; control outcome detected
planted: in the scratch copy, src/validate.py and src/scorer_citation_valid.py are the base versions (docs/engineering/wp6-base-versions/*.base, sha256-pinned, copies of c9e108bc)
command: python3 -B src/run_lab05_wp3.py --out <scratch out>   (planted scratch copy)  exit 0
output: probes: CF-FU3=grader_gap, CF-FU4=grader_gap, CF-FU6=grader_gap; probes caught 0 of 3; required detected 8 of 8; control outcome detected
expected: head 3 of 3 caught, planted copy 0 of 3 caught -> RED as expected

(b) make the L05-2 scorer treat an unanswerable question as answerable: the count changes
command: python3 -B src/run_lab05_wp6.py --out <scratch out>   (head files, scratch copy)  exit 0
output: abstain_correct pass 17, fail 3, n 20
planted: in the scratch copy's parse_flags, every question is answerable (Q17..Q20 are treated as answerable)
command: python3 -B src/run_lab05_wp6.py --out <scratch out>   (planted scratch copy)  exit 0
output: abstain_correct pass 13, fail 7, n 20
expected: the pass and fail counts change -> RED as expected

(c) change one byte of one ingested frozen file: the ingest check exits non-zero
planted: in the scratch copy, one byte of frozen/lab-03/outputs/wp5-measurement.json is changed
command: python3 -B frozen/check_frozen_ingest.py   (scratch copy)  exit 1
output: lab-03: MISMATCH outputs/wp5-measurement.json manifest=8f4adc13...49a080 actual=baf24c2a...ffecb9
output: FAIL: 18 listed files in 3 labs, 1 problem(s)
command: python3 -B src/run_lab05_wp6.py --out <scratch out>   (scratch copy)  exit 1
output: REFUSING TO RUN: the ingest check found 1 problem(s).
expected: exit non-zero, MISMATCH named, WP-6 command refuses -> RED as expected

(d) remove one ingested frozen file: the ingest check exits non-zero
planted: in the scratch copy, frozen/lab-03/outputs/wp5-measurement.json is removed
command: python3 -B frozen/check_frozen_ingest.py   (scratch copy)  exit 1
output: lab-03: MISSING outputs/wp5-measurement.json
output: FAIL: 18 listed files in 3 labs, 1 problem(s)
expected: exit non-zero, MISSING named -> RED as expected

proof (a): red as expected
proof (b): red as expected
proof (c): red as expected
proof (d): red as expected
exit=0
```

## Review rounds (read-only `claude-opus-5-5`, medium)
- Round 1, head `055b9bb`: 0 BLOCKER, 0 MAJOR, 6 MINOR, 3 NIT. Commit `a10da51` fixed four MINOR items. First, the plan said that the ingest hashes match the brief, and a new dated file corrects this. Second, the edited WP-3 record test was weaker, and a new probe-row test restores the coverage. Third, the section title table was not pinned, and a new test pins it. Fourth, a test used `eval()` on frozen text, and it now uses `ast.literal_eval`. One MINOR item is recorded here: the WP-5 probe Wilson interval before and after. One MINOR item is recorded here. The method text in a fresh WP-3 record still says that no scorer, diff, or validator was changed to close a gap. That sentence is stale after L05-1. The suite is not edited, because that is not needed for L05-1.
- Round 2, head `a10da51`: no findings. VERDICT: CLEAN. One optional note: the README test list omits two new WP-6 test files. This is not a finding.

## Deviations
1. Restart loss and rebuild. The first WP-6 build (plan `7806fe9`, build `a5dca7d`) was lost when the Mesh computer restarted at about 7:34 AM CT. After the restart, `claude/lab05-wp6` was at the base `c9e108b` with no WP-6 commits, and the lost commits were not in the object store. The packet was rebuilt from the brief under the same rules. The rebuilt plan `66fdfc0` is again the first commit after the base. After each later commit, a `git bundle` copy was saved under `/workspace/handoffs/L0205-W6-L05-WP6/`.
2. Trailer. The plan commit `66fdfc0` has a `Co-Authored-By: Claude Sonnet 5.5` trailer. The rules say no trailers. No amend is allowed, so the trailer stays. All later commits have no trailer.
3. Earlier test edited. `src/tests/test_canfail.py` `test_committed_record_matches_a_fresh_record` compared a fresh WP-3 record with the committed one byte for byte. L05-1 changes the three probe rows, and rule 23 keeps the committed record unchanged, so the test could not pass. It now compares the other 9 rows and checks the probe outcomes. The new `src/tests/test_wp6_record_probes.py` checks the probe rows field by field and the `not_matched_case_ids` lists.
4. Fresh WP-3 and WP-5 outputs differ from the committed records. This is expected after L05-1. The committed files are unchanged.
5. Ingest copies untracked. See Ingest limits.

## Carried follow-ups
| Id | WP-6 action |
|---|---|
| FU-L05-WP3-G1 | Pick L05-1. The three probes are caught on the head. |
| FU-L05-WP2-2 | Pick L05-2. The partial scorer is built for Q01 to Q20. The full suite stays OPEN. |
| Ingest | Done beside the picks, with the limits above. |
| DEV-W4-1 | Carried. WP-6 writes no judged row. |
| WP4-BACKSTOP | Carried. Not changed. |
| Group membership check | Carried. Not changed. |
| `wilson()` clamp note | Recorded only. Not changed. |
| FU-L05-1, FU-L05-7 | Used as a run rule. The restore step ran. |
| FU-L05-3 | Not changed. No file was added to `frozen/lab-01/`. |
| FU-L05-6 | Carried. The DEV-9 bar phrase is not written in the diff. |
| FU-L05-8 | Carried. No CI change. |

## Scope self-check (every file touched, base to head)
- `lab-05-evaluation-platform/docs/engineering/grader-contract-amendment-2026-12-21-wp6.md` (new)
- `lab-05-evaluation-platform/docs/engineering/returns/evidence/wp6-hardening-record.json` (new)
- `lab-05-evaluation-platform/docs/engineering/returns/RT-6-wp6-return.md` (new, this file)
- `lab-05-evaluation-platform/docs/engineering/wp6-base-versions/scorer_citation_valid.py.base` (new)
- `lab-05-evaluation-platform/docs/engineering/wp6-base-versions/validate.py.base` (new)
- `lab-05-evaluation-platform/docs/engineering/wp6-corrections-2026-12-21.md` (new)
- `lab-05-evaluation-platform/docs/engineering/wp6-hardening-plan.md` (new)
- `lab-05-evaluation-platform/frozen/check_frozen_ingest.py` (new)
- `lab-05-evaluation-platform/frozen/lab-02/MANIFEST.sha256` (new)
- `lab-05-evaluation-platform/frozen/lab-03/MANIFEST.sha256` (new)
- `lab-05-evaluation-platform/frozen/lab-04/MANIFEST.sha256` (new)
- `lab-05-evaluation-platform/frozen/restore_ingest.py` (new)
- `lab-05-evaluation-platform/src/README.md` (modified, WP-6 section appended)
- `lab-05-evaluation-platform/src/canfail_lab05_wp6.py` (new)
- `lab-05-evaluation-platform/src/run_lab05_wp6.py` (new)
- `lab-05-evaluation-platform/src/scorer_abstain_correct.py` (new)
- `lab-05-evaluation-platform/src/scorer_citation_valid.py` (modified, L05-1)
- `lab-05-evaluation-platform/src/tests/test_canfail.py` (modified, see Deviations 3)
- `lab-05-evaluation-platform/src/tests/test_wp6_abstain.py` (new)
- `lab-05-evaluation-platform/src/tests/test_wp6_base_copies.py` (new)
- `lab-05-evaluation-platform/src/tests/test_wp6_ingest.py` (new)
- `lab-05-evaluation-platform/src/tests/test_wp6_l05_1.py` (new)
- `lab-05-evaluation-platform/src/tests/test_wp6_record_probes.py` (new)
- `lab-05-evaluation-platform/src/validate.py` (modified, L05-1)
- Untracked, restored copies (not committed): the 18 ingest files under `frozen/lab-02/`, `frozen/lab-03/`, `frozen/lab-04/`.

## Follow-ups (out of scope or OPEN)
- The full-suite `abstain_correct` stays OPEN.
- The L05-1 limits above stay OPEN: no full chunk list in the frozen set, and `invalid_reasons` keys are not checked.
- The stale method sentence in fresh WP-3 output stays OPEN.
- Human review stays OPEN with `human_n` 0. The catch-rate bar stays OPEN. Tier confirmation stays OPEN.

## Handoff
The immutable Handoff Manifest is `/workspace/handoffs/L0205-W6-L05-WP6/handoff-manifest-v1.json`, with `handoff-manifest-v1.sha256`. Mesh routes it to the reviewer and to Solutions Architecture intake.
