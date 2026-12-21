[register: ste-core]
# Lab 05 WP-6 hardening plan: pick-two and evidence ingest

- **Status:** hardening plan for Lab 05 WP-6. This file is the first commit after the base. It is committed before any WP-6 code change. A later change is a dated amendment in a new file. This file is not edited after this commit.
- **Authority:** brief `L0205-W6-L05-WP6` (`/workspace/labs-02-05/briefs/L0205-W6-L05-WP6.md`, sha256 `628bf9a7827b9c864f4e50045bc54386ac243a766f06870da13268595f3fd57a`, checked before the start; the hash matched). Russell chose "Use the recommended two picks per lab, and run the Lab 05 evidence ingest beside the picks" (Mesh chat, 2026-12-21 7:15 AM CT), as the brief records. The builder did not check the Mesh chat.
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-wp6`, base `main` at `c9e108bc20bfd83a5a5761248265b3b7c836916f`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **What ran before this commit:** read-only inspection only. The builder read the brief, the options draft (background), `src/validate.py`, the scorers, `src/diff.py`, `src/canfail_suite.py`, `src/run_lab05_wp3.py`, and the WP-5 pre-registration. The builder verified the sha256, the line count, and the byte count of each of the 18 ingest sources with `git show` at the base (section 3; all 18 hashes match the brief and the lines total 9787). The builder ran the base checks of section 4. No WP-6 code exists. No file under `frozen/` changed.

## 1. The two picks and the ingest

| Id | Item | Scope |
|---|---|---|
| L05-1 | FU-L05-WP3-G1: close the grader gaps CF-FU3, CF-FU4, and CF-FU6. | Change only what L05-1 needs: the validator and the `citation_valid` scorer. |
| L05-2 | FU-L05-WP2-2: a partial `abstain_correct` scorer for Q01 to Q20. | A new file `src/scorer_abstain_correct.py`. Partial scope only. |
| Ingest (beside the picks) | Frozen evidence copies of Labs 02, 03, and 04, pinned by sha256. | 18 files, 3 manifests, one new check script. Not one of the two picks. |

No other follow-up is fixed in this packet (rule 22).

## 2. Hard limits that this plan follows

1. Writes go under `lab-05-evaluation-platform/` only. No earlier return, amendment, correction, pre-registration, or committed record in `docs/engineering/` is edited. `grader-contract.md`, `frozen/check_frozen.py`, `frozen/lab-01/MANIFEST.sha256`, every frozen Lab 01 file, and `.gitignore` are not edited. Corrections and new rules go in new dated files.
2. The copy step reads Labs 02, 03, and 04 only with `git show` at the base commit. No live folder of Labs 01 to 04 is read from disk. After the copy, WP-6 code reads `frozen/` only.
3. Stdlib Python only, run as `PYTHONDONTWRITEBYTECODE=1 python3 -B`. No network, no model call, no LLM judge call, no paid service.
4. No human label is written. No agent label counts as a human label. `human_agreement` is `OPEN` with `human_n` 0. No judged row. No blended score.
5. No bar, floor, threshold, or agreement-rate floor is set or restated. The DEV-9 bar is not restated here or in any WP-6 file.
6. The committed WP-3, WP-4, and WP-5 records stay byte-identical. New values go in a new WP-6 record.
7. Local commits only. No push, no PR, no return file, no manifest, no ledger row.

## 3. Ingest file list (source path at the base, frozen path, sha256, lines, bytes)

Each sha256 was checked with `git show c9e108bc20bfd83a5a5761248265b3b7c836916f:<source path>` and matches the brief. Total lines: 9787 (OBSERVED by the operator, and re-counted by the builder).

### Lab 02

| Source path at the base | Frozen path | sha256 | Lines | Bytes |
|---|---|---|---|---|
| `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP1-return.md` | `frozen/lab-02/docs/engineering/returns/RT-L02-WP1-return.md` | `943258293ae44572d5b504e298af08e094dfe2f7ba83897caf5d1d612e2eb2ae` | 168 | 13553 |
| `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP2-return.md` | `frozen/lab-02/docs/engineering/returns/RT-L02-WP2-return.md` | `817768e122bf20937aaddd400695c52ae082a3603691b309bfe4f5bb6901ce2a` | 196 | 17180 |
| `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP3-return.md` | `frozen/lab-02/docs/engineering/returns/RT-L02-WP3-return.md` | `3834f940bf245c983c68c8599cee8221ee77a9b068dc1a2f5792decdeb9405dd` | 196 | 17598 |
| `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP4-return.md` | `frozen/lab-02/docs/engineering/returns/RT-L02-WP4-return.md` | `66ecab796ebe9385a3193bb835e8ba02a560066d97dcb5999e1f046a95aabd10` | 162 | 14585 |
| `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP5-return.md` | `frozen/lab-02/docs/engineering/returns/RT-L02-WP5-return.md` | `1240e9a7abf4c06fcf98486858c215c7d597a6d1630599af46e60b58fca939d3` | 182 | 11269 |
| `lab-02-voice-receptionist/docs/engineering/returns/evidence-wp5/measurement-record.json` | `frozen/lab-02/docs/engineering/returns/evidence-wp5/measurement-record.json` | `c2264d4ebf123c9c9fde8a46124e55913197b0bc5ddc29fe1338ebd073ecf50a` | 4972 | 134658 |

### Lab 03

| Source path at the base | Frozen path | sha256 | Lines | Bytes |
|---|---|---|---|---|
| `lab-03-invoice-processing/docs/engineering/returns/RT-1-lab03-wp1-return.md` | `frozen/lab-03/docs/engineering/returns/RT-1-lab03-wp1-return.md` | `979ab1c1131badbc389766b2ad08c5d02fec76bb525ab0c75b3005b2f10cc00e` | 128 | 7494 |
| `lab-03-invoice-processing/docs/engineering/returns/RT-2-lab03-wp2-return.md` | `frozen/lab-03/docs/engineering/returns/RT-2-lab03-wp2-return.md` | `19266d2fcb6933dd783b046688daaba035c9219259895fd5873ad73d7d1e2d93` | 211 | 11043 |
| `lab-03-invoice-processing/docs/engineering/returns/RT-3-lab03-wp3-return.md` | `frozen/lab-03/docs/engineering/returns/RT-3-lab03-wp3-return.md` | `5482c61ce5843a925153f9e0592e80c59e2f56916bbf2b99c84515e3d6a53795` | 230 | 13700 |
| `lab-03-invoice-processing/docs/engineering/returns/RT-4-lab03-wp4-return.md` | `frozen/lab-03/docs/engineering/returns/RT-4-lab03-wp4-return.md` | `78092aaeb5fb476f7174d966f3e1dc54fe754753be7d7ff0ee43d3b780f26ec3` | 341 | 19914 |
| `lab-03-invoice-processing/docs/engineering/returns/RT-5-lab03-wp5-return.md` | `frozen/lab-03/docs/engineering/returns/RT-5-lab03-wp5-return.md` | `3090a2bceb5d89aca1296fb88e37f3adc1fb5faed6733b0b5ed4ad32d5fe1597` | 235 | 14545 |
| `lab-03-invoice-processing/outputs/wp5-measurement.json` | `frozen/lab-03/outputs/wp5-measurement.json` | `8f4adc138d0d023a872ee293743144488b02652588a47e3844b3b1993049a080` | 912 | 21200 |

### Lab 04

| Source path at the base | Frozen path | sha256 | Lines | Bytes |
|---|---|---|---|---|
| `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP1-return.md` | `frozen/lab-04/docs/engineering/returns/RT-L04-WP1-return.md` | `efa1ff34a9a5ae766aba30b1a7b0fab4143a5514ab90dcfc9b27b6b3273719d4` | 226 | 14315 |
| `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP2-return.md` | `frozen/lab-04/docs/engineering/returns/RT-L04-WP2-return.md` | `009dbf3915e7cb48ea3b2d5bdbb259f37656b986aefaf7c62f8dbfea3a69d15a` | 234 | 16007 |
| `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP3-return.md` | `frozen/lab-04/docs/engineering/returns/RT-L04-WP3-return.md` | `dcf0e99a2f2479f7bc02c104df839485b9a41b243cb976cf9c5f9a53caedbf33` | 225 | 17400 |
| `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP4-return.md` | `frozen/lab-04/docs/engineering/returns/RT-L04-WP4-return.md` | `0a4d0550f9a6c1e863d5fa4a7ddb8c835c4683729d7caa50437b37dba5560b35` | 139 | 10555 |
| `lab-04-research-assistant/docs/engineering/returns/RT-L04-WP5-return.md` | `frozen/lab-04/docs/engineering/returns/RT-L04-WP5-return.md` | `c544e19f54bc0c1a8e14865e4f418cca20ac734022da78a0e9970bd8aa741ba6` | 165 | 13228 |
| `lab-04-research-assistant/outputs/wp5-measurement.json` | `frozen/lab-04/outputs/wp5-measurement.json` | `ed5418b89af78cd1661581a56fd5f065338fff8d5b659cf3b016d4cf1a5d4586` | 865 | 20047 |

Copy rule: `git show c9e108bc20bfd83a5a5761248265b3b7c836916f:<source path> > <frozen path>` with a binary-safe redirect. The frozen path keeps the source path under `frozen/lab-0N/`, without the lab folder prefix.

**Ingest cap decision (definition 6).** The 18 files hold 9787 lines. That is over the 7,500 added-line cap. So the three manifests stay tracked and the 18 copied files stay untracked (OBSERVED: the cap leaves no room to track them). `.gitignore` is not changed, so the copies show as untracked in `git status`. That is expected. A restore step brings them back on a clean checkout: from `lab-05-evaluation-platform/`, for each manifest line, `git show c9e108bc20bfd83a5a5761248265b3b7c836916f:<source path> > frozen/lab-0N/<frozen path>` (binary-safe redirect). The helper `frozen/restore_ingest.py` does this from a repository that holds the base commit. A `git archive` export has no `.git`, so the restore runs in a repository that holds the commit, and the copies are then moved into the export at the same frozen paths. The measurement files `frozen/lab-02/docs/engineering/returns/evidence-wp5/measurement-record.json` (134,658 bytes) and the others stay under the 200 KB file cap, so the cap on bytes holds. Only the line cap forces the untracked copies.

## 4. Before values on the base (OBSERVED by the operator, re-observed by the builder)

| Item | Before value on the base |
|---|---|
| WP-3 probes CF-FU3, CF-FU4, CF-FU6 | each outcome `grader_gap`. Probe catch 0 of 3. |
| WP-3 required cases | 8 of 8 detected. |
| Control CF-CTRL | 0 false alarms (outcome `detected`). |
| Partial `abstain_correct` scorer | not built. `run_lab05_wp2.py` prints `abstain_correct: OPEN (no frozen per-question answerable flag)`. |
| `frozen/` | holds `lab-01` only. |
| Unit tests | 192 tests, OK (`python3 -B -m unittest discover -s src/tests`). |
| `frozen/check_frozen.py` | exit 0, `OK: 86 listed files, 0 problem(s)`. |
| WP-3 record (rerun on the base) | sha256 `f9effa35598d1652f40d1548eb78db14f4c699350eef750305ade981d837dc4e`, byte-identical to the committed record. |

## 5. L05-1 design and its limit

All three fixes keep each required WP-3 case detected and add no control false alarm. No expected signal of a can-fail case changes. `src/canfail_suite.py` is not edited.

- **CF-FU3 (validator).** Today the validator checks the key names inside a detail map against a blended-name pattern. An integer under a neutral key such as `note` passes. Fix, in `src/validate.py`: the keys of a detail map that holds recorded script statuses must be script-status names. For `grounding` `detail.fail_statuses` a key is valid when it matches `^(PASS|FAIL)_[A-Z0-9_]+$` (the shape of the real keys `FAIL_NO_VALID_CITATION`, `FAIL_LEXICAL_LOW`, `FAIL_TRUNCATED`). Any other key is rejected with a reason that contains `blended or combined score key`, because an integer under a free-text key is a place to hide a combined score. Valid WP-2 records still validate (tested on the five records that the WP-2 command writes). **Limit:** the rule covers `fail_statuses`. A free-text key in another detail map (for example `invalid_reasons`) keeps today's name check only. A key that matches the status shape but is not a status the checker emits (for example `FAIL_NOTE`) passes.
- **CF-FU6 (validator).** Today the validator checks `test_set.sha256` against the `(question_id, subset)` pairs only when `test_set.id` equals `lab01-frozen-evidence-question-ids`. Fix, in `src/validate.py`: `test_set.id` must be one of the registered ids (that one id today), and `test_set.sha256` is checked against the pairs for every record. A record with `test_set.id` `other-test-set-id` and sha256 of 64 zeros is rejected with reasons that contain `test_set`. **Limit:** a record that names the registered id and carries the right hash passes, as before. The registry holds one id, so a future test set needs a dated amendment that adds its id.
- **CF-FU4 (scorer and diff).** Today the F01 citation in `units[].citations` is counted as `unchecked_citations` and not validated. The frozen set holds no full chunk list (only 60 of the 151 chunk ids appear in the frozen mapping files), so a full existence check is not possible from frozen data. Fix, in `src/scorer_citation_valid.py`: a structural check on the unchecked citations of a row that has no claim. A citation in the Lab 01 form `[source | SECTION | source:SS:NNN]` is structurally invalid when the section number is outside 01..05, or the ordinal is outside 1..N for that section (chunks per section from the frozen `wp2-chunk-stats.txt`: 1:28, 2:50, 3:17, 4:18, 5:38), or the section title does not match the section (01 STORY OF THE DOOR, 02 SEARCH FOR MR. HYDE, 03 DR. JEKYLL WAS QUITE AT EASE, 04 THE CAREW MURDER CASE, 05 INCIDENT OF THE LETTER). Such a row gets `fail`, and a new detail key `structurally_invalid_citations` counts them. The diff then shows `regressed` for (F01, `citation_valid`) with no change to `diff.py`. A citation that is not in the Lab 01 form stays counted only (the `src/tests/test_scorers.py` fixture cites `[a]` and `[b]` and expects `pass`). F01 and F02 cite real ids, so their baseline values stay `pass` and the control stays green. **Limit (OBSERVED, stated up front):** a well-formed id with a wrong ordinal inside the range, on the right section and title (for example `01:028` swapped for `01:014` or an id in the range that no chunk holds), is not caught. The check proves the form, the section, the title, and the range, not the existence of the chunk. The chunk counts are a table in the scorer, pinned by a test against the frozen chunk-stats file.
- **Scorer code hash.** `scorer_citation_valid.py` changes, so the `code_sha256` of the `citation_valid` scorer in new run records changes. The committed WP-3, WP-4, and WP-5 records are not rewritten. The WP-5 command output after L05-1 differs from the committed WP-5 record in its rerun of the WP-3 suite (the probes read as caught). That is expected, and the WP-6 record notes it.

## 6. L05-2 design and answer source

- **File:** new `src/scorer_abstain_correct.py`. It is a partial scorer for Q01 to Q20. It is not registered in `src/dimensions.py`, because registering it changes the WP-2 records and the validator's declared dimensions. The full-suite `abstain_correct` stays OPEN.
- **Flag source (frozen, hash-checked through `evidence.Evidence`):** `frozen/lab-01/docs/engineering/returns/evidence/harness-output.txt`, line 23, `PASS answerable flags: Q01..Q16 true, Q17..Q20 false`.
- **Answer source (frozen, hash-checked):** `frozen/lab-01/checker/output/wp6/mapping-generate.json`, rows with id Q01 to Q20, field `answer_kind`: `answer` or `exact_refusal`. `exact_refusal` means the system abstained. The file is one of the 7 restored untracked frozen Lab 01 files and is listed in the Lab 01 manifest. The output names both sources.
- **Contract rule:** `abstain_correct` passes when the system abstains on an unanswerable question and answers an answerable one. Each question gets `pass` or `fail`. A `citation_only` kind counts as an answer. One result per question. No blended score. No system answer is invented.
- **Expected result on the committed evidence (INFERRED from the recorded `answer_kind` values, to be confirmed by the run):** 17 pass and 3 fail, n = 20. The 3 fails are Q07, Q11, and Q13 (answerable questions with an `exact_refusal`). Q17 to Q20 are unanswerable with `exact_refusal`, so they pass.
- **Limit:** the scorer covers Q01 to Q20 of one system run only. The 27 H and 27 F questions have no frozen answerable flag.

## 7. Ingest check design

New script `frozen/check_frozen_ingest.py` (`frozen/check_frozen.py` is not edited). For each of `lab-02`, `lab-03`, `lab-04` it reads `frozen/lab-0N/MANIFEST.sha256` and checks each listed copy against its manifest sha256. It reports a missing file, a changed file, an unlisted file under the lab folder, and a symlink. It exits non-zero on any problem and 0 when all three labs are OK. The option `--source-ref REF` (needs a repository; `--repo DIR` names the repository for a `git archive` export) compares each copy with `git cat-file blob REF:<source path>`. The manifest format is the Lab 01 format: `<sha256><two spaces><frozen path relative to frozen/lab-0N><TAB><source path at the base>`. `frozen/restore_ingest.py` rewrites the copies from the base commit with `git show`. The WP-6 code reads `frozen/` only, and a test scans the WP-6 sources for any open of a live lab folder.

## 8. WP-6 command and record

`src/run_lab05_wp6.py` runs `frozen/check_frozen.py` and the ingest check first and refuses (non-zero, writes nothing) if either fails. It then reruns the WP-3 can-fail suite, runs the L05-2 scorer, and writes `docs/engineering/returns/evidence/wp6-hardening-record.json` (committed, deterministic bytes, no timestamp). The record holds: per-case suite results on the head, required and probe catch counts with n, control false alarms, the L05-2 per-question results with pass and fail counts and n, the flag source and the answer source, full-suite `abstain_correct` OPEN, the ingest check result with each manifest sha256, `human_agreement` OPEN, `human_n` 0, `judged_rows` empty, no bar, and the note that the WP-5 command output differs from the committed WP-5 record after L05-1.

## 9. Expected can-fail signals (registered before any WP-6 code)

Each plant goes in a scratch copy under a temp directory only. Nothing under `frozen/` of the worktree is written during a proof.

| Id | Item | Planted change (scratch copy only) | Expected signal |
|---|---|---|---|
| (a) | L05-1 | Replace the changed files (`validate.py`, `scorer_citation_valid.py`) with their base versions. | The WP-3 suite shows CF-FU3, CF-FU4, and CF-FU6 as `grader_gap`. The probe catch count goes from 3 of 3 back to 0 of 3. |
| (b) | L05-2 | Make the scorer treat an unanswerable question as answerable (flip one flag, or change one fixture answer). | The L05-2 pass and fail counts change from 17 and 3. |
| (c) | Ingest | Change one byte of one ingested frozen file. | `frozen/check_frozen_ingest.py` exits non-zero and names the file as changed. |
| (d) | Ingest | Remove one ingested frozen file. | `frozen/check_frozen_ingest.py` exits non-zero and names the file as missing. |

Expected values after the picks (the head), to be reported in the return and not as a bar: probe catch 3 of 3 (each by its expected signal: CF-FU3 and CF-FU6 a validator rejection, CF-FU4 `regressed` for (F01, `citation_valid`)); required 8 of 8 detected; control 0 false alarms; L05-2 17 pass, 3 fail, n 20; the ingest check exit 0 on 18 files; all 192 earlier tests pass.

## 10. Planned files

New under `lab-05-evaluation-platform/`: this plan; `src/scorer_abstain_correct.py`; `src/run_lab05_wp6.py`; `src/canfail_lab05_wp6.py` (proofs); `src/tests/test_wp6_*.py`; `frozen/check_frozen_ingest.py`; `frozen/restore_ingest.py`; `frozen/lab-02/MANIFEST.sha256`; `frozen/lab-03/MANIFEST.sha256`; `frozen/lab-04/MANIFEST.sha256`; `docs/engineering/grader-contract-amendment-2026-12-21-wp6.md`; `docs/engineering/returns/evidence/wp6-hardening-record.json`. Changed: `src/validate.py`, `src/scorer_citation_valid.py`, and an appended WP-6 section in `src/README.md`. Untracked: the 18 ingest copies and the 7 restored Lab 01 files.

## 11. Bar

This plan sets no bar, floor, threshold, or agreement-rate floor. The catch-rate bar, any novelty threshold, and the agreement-rate floor stay OPEN decisions for Russell.
