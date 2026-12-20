[register: ste-core]
# Lab 05 WP-1 pre-registration: grader contract and frozen Lab 01 evidence copy

- **Status:** pre-registration for Lab 05 v1 WP-1. This file is committed before any check run of this packet. Every rule below is frozen at this commit. A later change is a dated amendment that changes no earlier rule.
- **Authority:** brief `L0205-W1-L05-WP1` (`/workspace/labs-02-05/briefs/L0205-W1-L05-WP1.md`, sha256 `1522af2145a521b17e02decf1b3324eeef6cdf4cc0150996a49a6cc2431223ed`). Russell approved the Labs 02-05 plan and told Mesh to start Wave 1 (Mesh chat, 2026-12-20 11:07 AM CT). Plan `/workspace/labs-02-05/plan/02-full-plan.md` sha256 `44adec2920395bf202dee284376efcefe504675600b8e22d179779d641fd4da2`.
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-wp1`, base `main` at `9abdd24510527e6aaedb0227eda3790bcccb11bd`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED (brief common rule 13).
- **What ran before this commit:** read-only inspection only (`git ls-tree`, `wc`, `sha256sum`, file reads). No copy, no check script, and no check run.

## 1. Frozen evidence set

1. The frozen set is every file that git tracks at the base commit under these three directories:
   - `lab-01-document-assistant/docs/engineering/returns/` (38 files)
   - `lab-01-document-assistant/wp8/` (41 files)
   - `lab-01-document-assistant/checker/output/` (7 files)
2. The frozen set has 86 files. This count is OBSERVED by `git ls-tree -r` at the base commit.
3. Each file is copied byte for byte to `lab-05-evaluation-platform/frozen/lab-01/<path relative to lab-01-document-assistant/>`.
4. `lab-05-evaluation-platform/frozen/lab-01/MANIFEST.sha256` lists each copied file. Each line has the sha256, two spaces, the frozen path relative to `frozen/lab-01/`, a tab, and the source path in the repo at the base commit.
5. No file under `lab-01-document-assistant/` changes.

## 2. Size caps and bulky files

1. Each PR has at most 7,500 added lines. Each new file has at most 200 KB (204,800 bytes).
2. The 86 files have 15,676 lines and 1,407,892 bytes in total (OBSERVED by `wc`).
3. `checker/output/wp6/mapping-descriptive.json` has 241,720 bytes. It is over the 200 KB cap.
4. Rule: a copied file is committed when it is at or below 200 KB and the PR stays at or below 7,500 added lines. A copied file that breaks a cap stays untracked. It is listed in `MANIFEST.sha256` and in `.gitignore` under `lab-05-evaluation-platform/`. Its sha256 is committed in the manifest (brief common rule 9).
5. Untracked files are chosen by size, largest first, until both caps hold. The choice is mechanical. The return lists each untracked file.
6. Conflict: rule 4 keeps the byte-for-byte copy on disk in the worktree, but a fresh clone of the branch does not have the untracked files. This is OPEN for Solutions Architecture.

## 3. Check script

1. Path: `lab-05-evaluation-platform/frozen/check_frozen.py`. It uses stdlib Python only.
2. The script reads `MANIFEST.sha256`. It recomputes the sha256 of each listed frozen file.
3. Exit 0: every listed file is present and matches its manifest sha256, and no unlisted file is in `frozen/lab-01/`.
4. Exit 1: a listed file is missing, a sha256 differs, a manifest line is malformed, or an unlisted file is present.
5. Exit 2: the manifest is missing or unreadable.
6. The script does not read `lab-01-document-assistant/`. An optional `--source-ref 9abdd24510527e6aaedb0227eda3790bcccb11bd` compares each copy with its source blob at that commit through `git show`.

## 4. Acceptance checks (registered before any run)

| # | Check | Pass condition |
|---|---|---|
| A1 | Each copy matches its source | For each of the 86 files, sha256 of the copy equals sha256 of `git show 9abdd24:<source path>` |
| A2 | Clean run | `PYTHONDONTWRITEBYTECODE=1 python3 -B lab-05-evaluation-platform/frozen/check_frozen.py` exits 0 |
| A3 | Can-fail proof | In a scratch copy outside the repo, change one byte in one copied file. The check script exits non-zero. Record the command and the output. |
| A4 | Baselines | The contract names the Lab 01 FAIL results as the first regression baselines. It does not change or restate the 12 of 16 bar (DEV-9, Russell's open decision). |
| A5 | Lab 01 untouched | `git diff --name-only 9abdd24510527e6aaedb0227eda3790bcccb11bd..HEAD` has no path outside `lab-05-evaluation-platform/` |

## 5. Grader contract requirements

`lab-05-evaluation-platform/docs/engineering/grader-contract.md` must state:
1. The grader inputs, the dimensions, and the output format.
2. Per-dimension and per-question regression diffs are required. One blended score is not allowed.
3. Rule scorers come first. An LLM judge is allowed only for subjective dimensions.
4. The test set is independent of the system under test. The golden subset is locked.
5. The first regression baselines are the recorded Lab 01 FAIL results: retrieval best arm 10 of 16 against the 12 of 16 bar, and the generator grounding FAIL.
6. The scorers are not built in this packet. They are WP-2.

## 6. Predictions (calibration only, no verdict rests on them)

- P1: all 86 copies match their sources (A1).
- P2: the clean check exits 0 (A2).
- P3: the one-byte change makes the check exit 1 (A3).
- P4: at least one copied file stays untracked because of the caps (section 2).

## 7. Order

1. Commit this pre-registration.
2. Copy the frozen files and write the manifest, the check script, and the contract.
3. Run the checks A1 to A5.
4. Run the review loop. Fix each finding.
5. Write the return file.

## 8. Amendment A1 (2026-12-20, after review round 2)

This amendment was written after the check runs and after review round 2. It changes no earlier rule except to add the reserve described below.

Review round 2 found that the 250-line reserve for the return file was not registered.

Rule added: the 7,500 added-line cap counts every file of this PR, including the return file. The untracked-file choice (section 2 rules 4-5) keeps a reserve of 250 lines for the return file, so copied files are untracked, largest first, until the added lines of the other files are at or below 7,250.

Result: 7 copied files stay untracked (mapping-descriptive.json, mapping-generate.json, unchanged-proof.txt, rank.A6.jsonl, wp4-live-model-output.txt, wp4-unittest-output.txt, dsh-session-log.md).

Dated deviations (2026-12-20) that change no check outcome:

- (a) check_frozen.py exits 2 also for an invalid --source-ref.
- (b) It reads source blobs with git cat-file blob instead of git show.
- (c) It exits 1 also for a symlink, an empty manifest, and a source mismatch.
