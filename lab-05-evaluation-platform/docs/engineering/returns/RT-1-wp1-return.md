[register: ste-core]
# RT-1 - Lab 05 WP-1 return bundle (TPL-16 shell)

Self-check only. The builder is not the reviewer. CodexBot is the second reader, and Solutions Architecture does the intake check. Labels: CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED. Runtime: the Mesh computer only. No paid service, no GCP, no public endpoint. Times are CT, Dec 20 2026.

## Requested (Mesh assignment ask-7wig7g, 11:07 AM CT; brief L0205-W1-L05-WP1)
Write the Lab 05 grader contract. Make a frozen copy of the Lab 01 evidence. Do not build the scorers (WP-2). Branch `claude/lab05-wp1`, base `main` at `9abdd24510527e6aaedb0227eda3790bcccb11bd`. Brief sha256 `1522af2145a521b17e02decf1b3324eeef6cdf4cc0150996a49a6cc2431223ed`. Local commits only. No push.

## Result (OBSERVED)
- Grader contract: `docs/engineering/grader-contract.md`. It states the inputs, the dimensions, and the output format (`l05-run/1`, `l05-diff/1`). It requires per-dimension and per-question diffs and does not allow one blended score. Rule scorers come first. An LLM judge is allowed only for subjective dimensions, with its agreement rate. The test set is independent of the system under test, and the golden subset is locked.
- The contract names the first regression baselines: retrieval best arm 10 of 16 against the 12 of 16 bar (WP-8 record), and the generator grounding FAIL (WP-6 record). It does not change or restate the 12 of 16 bar (DEV-9, Russell's open decision).
- Frozen copy: `frozen/lab-01/` holds all 86 files tracked at the base commit under `returns/`, `wp8/`, and `checker/output/`. `MANIFEST.sha256` lists 86 entries with sha256, frozen path, and source path.
- Check script: `frozen/check_frozen.py` (stdlib only).
- Pre-registration: `docs/engineering/wp1-preregistration.md`, with amendment A1.

## Acceptance (OBSERVED at `984f312`, 11:22 AM CT)
| # | Check | Result |
|---|---|---|
| A1 | Each copy matches its base-commit source | 86 checked, 0 differ (`cmp` against `git show 9abdd24:<path>`). `check_frozen.py --source-ref 9abdd24...` exit 0 |
| A2 | Clean run | `OK: 86 listed files, 0 problem(s)`, exit 0 |
| A3 | Can-fail proof | One byte changed in a scratch copy: exit 1 (below) |
| A4 | Baselines named, bar not restated | Met (contract sections 6 and 7.1) |
| A5 | Lab 01 untouched | No path outside `lab-05-evaluation-platform/` |

## Can-fail proof (OBSERVED)
Scratch copy in `/tmp/l05-canfail-Zexs`, deleted after the proof.
```text
$ python3 -B lab-05-evaluation-platform/frozen/check_frozen.py --root /tmp/l05-canfail-Zexs/frozen/lab-01   (scratch, before change)
OK: 86 listed files, 0 problem(s)
exit=0
--- change one byte in /tmp/l05-canfail-Zexs/frozen/lab-01/wp8/output/gates.json
3097d749bea3417647a1190267f54c02463c28eaa6be0efcf9d7884fb03352f0  .../wp8/output/gates.json
byte offset 14 before '4'
after '5'
09536a62a03bc82b287c7c65fa79e772eda483add911649e1fbd4d47ba6d7885  .../wp8/output/gates.json
... gates.json differ: byte 15, line 1
$ python3 -B lab-05-evaluation-platform/frozen/check_frozen.py --root /tmp/l05-canfail-Zexs/frozen/lab-01   (scratch, after one-byte change)
MISMATCH wp8/output/gates.json manifest=3097d749bea3417647a1190267f54c02463c28eaa6be0efcf9d7884fb03352f0 actual=09536a62a03bc82b287c7c65fa79e772eda483add911649e1fbd4d47ba6d7885
FAIL: 86 listed files, 1 problem(s)
exit=1
--- repo copy after proof
OK: 86 listed files, 0 problem(s)
exit=0
```

## Commit-order proof (OBSERVED, `git log`)
1. `62bdbbe386707c93602c87e3a47c55b9819bbfeb` 11:09:57 - pre-registration (before any check run).
2. `e2141379d55a58193f5edc09033f431b17c2aa22` 11:16:26 - contract, frozen copy, manifest, check script.
3. `984f312c6e2891b6d93223badb3f9f2cd7304636` 11:19:59 - review fixes and amendment A1.
The first check run was at 11:11:45, after commit 1. `62bdbbe` is an ancestor of every later commit. This return file is commit 4.

## Bulky files (OBSERVED)
The 86 files have 15,676 lines. The PR cap is 7,500 added lines, and each file cap is 200 KB. Seven copied files stay untracked and keep their sha256 in the manifest: `checker/output/wp6/mapping-descriptive.json` (241,720 bytes, over 200 KB), `checker/output/wp6/mapping-generate.json`, `wp8/output/unchanged-proof.txt`, `wp8/output/rank.A6.jsonl`, `returns/evidence/wp4-live-model-output.txt`, `returns/evidence/wp4-unittest-output.txt`, `returns/dsh-session-log.md`. They are present in this worktree. A fresh clone does not have them, and the check exits 1 (MISSING) there. Contract section 5.3 gives the restore step.

## Review rounds (OBSERVED)
- Round 1 (`claude-opus-5-5`, medium): 2 MAJOR, 5 MINOR, 4 NIT. All fixed, except NIT 11, which is noted below.
- Round 2 (`claude-opus-5-5`, medium): 1 MINOR, 2 NIT. Fixed in `984f312` (amendment A1, source-path check, deviations).
- Round 3 (`claude-opus-5-5`, medium): 2 NIT, no MAJOR or MINOR. Both are recorded below. No code change.

## Deviations and notes
- Amendment A1 (dated, after review round 2) adds a 250-line reserve for this return file to the untracked-file rule.
- (a) `check_frozen.py` exits 2 also for an invalid `--source-ref` (deviation from pre-registration 3.5).
- (b) It reads source blobs with `git cat-file blob`, not `git show` (deviation from 3.6).
- (c) It exits 1 also for a symlink, an empty manifest, a source mismatch, a directory walk error, and a source blob that cannot be read.
- NIT: the copied `frozen/lab-01/wp8/.gitignore` is a byte-for-byte copy. Git applies it under the frozen tree. No tracked file is affected, and the check still reports unlisted files there.
- NIT: contract section 5.3 uses paths relative to `lab-05-evaluation-platform/`. Run the restore step from that directory.

## Scope self-check
Files in the repo, all under `lab-05-evaluation-platform/`: `.gitattributes`, `.gitignore`, `docs/engineering/grader-contract.md`, `docs/engineering/wp1-preregistration.md`, `docs/engineering/returns/RT-1-wp1-return.md`, `frozen/check_frozen.py`, `frozen/lab-01/MANIFEST.sha256`, and 79 tracked copies plus 7 untracked copies under `frozen/lab-01/`.
Outside the repo: local clone `/workspace/swarm/repos/ael-claude-l05` (new), notes and CLI logs in `/workspace/l05-wp1-notes/`, scratch lists `/tmp/l05_evidence_list.txt` and `/tmp/l05_paths.txt`, handoff files in `/workspace/handoffs/l0205-w1-l05-wp1/`, one appended row in `/workspace/telemetry/cost-ledger.jsonl`.
Not touched: `lab-01-document-assistant/`, root `README.md`, `.github/`, other worktrees.

## Follow-ups (out of scope or OPEN)
1. OPEN: a fresh clone lacks the 7 untracked frozen files, so the check exits 1 there. Solutions Architecture decides.
2. OPEN: the two baseline records (`wp8-record.md`, `wp6-record.md`) and the WP-5 generator outputs are outside the frozen set.
3. OPEN: an independent test set for quality claims.
4. OPEN: DEV-9, the 12 of 16 bar restatement, is Russell's decision.
5. OPEN: the tier is not confirmed. Strict Tier 2 applies.
6. CodexBot second-reader review, push, PR, and CI are other seats' work.

## Verified and not verified
- OBSERVED: A1, A2, A3, A5 as above. Brief sha256 matched before the start.
- Not verified: CI on the head (no push), CodexBot review, behavior on a Windows checkout with `core.autocrlf` (INFERRED safe through `.gitattributes`).
