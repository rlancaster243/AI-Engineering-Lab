[register: ste-core]
# Lab 05 WP-4 pre-registration: judge calibration slice

- **Status:** pre-registration for Lab 05 WP-4. This file is the first commit after the base. It is committed before any harness code and before the first scored run of this packet. A later change is a dated amendment in a new file. This file is not edited after this commit.
- **Authority:** brief `L0205-W4-L05-WP4` (`/workspace/labs-02-05/briefs/L0205-W4-L05-WP4.md`, sha256 `e33b2516bcb935d8ab3d571274ff4f9102ae9370ab5c400a43b613166e999752`, checked before the start; the hash matched). Russell chose to issue this brief as drafted (Mesh chat, 2026-12-20 11:39 PM CT), as the brief records. The builder did not check the Mesh chat.
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-wp4`, base `main` at `0d5ae22f5204b2a553377f7d2ac7dcdbc70672a1`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **What ran before this commit:** read-only inspection and the restore step only. The builder read the brief, the grader contract, the WP-2 amendment, the WP-3 pre-registration, the WP-2 and WP-3 commands, the validator, and the four frozen Layer B files. The restore step found all 7 untracked frozen files already present in the new worktree. Then `python3 -B frozen/check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0. The builder computed the sha256 of the four Layer B files (they match section 1). No harness exists. No scored run has happened.

## 1. Calibration inputs (frozen, tracked, read through `frozen/lab-01/`)

All four files are under `frozen/lab-01/checker/output/wp6/`. Each is listed in `MANIFEST.sha256`.

| File | sha256 | Role |
|---|---|---|
| `layer-b-packet.md` | `f304be77e6020f579e08cedf67908ccdda51b239efd8b5b3e154136cc037064b` | 19 items (`I001` to `I019`) with question, claim, passage |
| `layer-b-packet-key.json` | `407e86c8297457666f39cfea5c53e4f93c5dc7041c40afe30ceb4826fa787b2c` | maps each item id to a claim id (`I017` is the `CF-PARAPHRASE` control) |
| `examiner-labels.txt` | `7e8fe2385abaeb19b2d57eb1865042e5111fbe53e03cc7225159efdd4bda0407` | agent reference labels, 19 lines |
| `claudebot-reviewer-labels.txt` | `078aefadf2e9a1ab716dbe29651bf782fdf1a9a49089f7bdaa95deee5e1009d4` | agent labels, 19 lines |

OBSERVED: the Lab 01 WP-6 record says Debug Examiner and ClaudeBot (`claude-fable-5-2`) read the packet. Both are agent seats. No file on `main` holds a human-reviewed label (Mesh finding). The harness reads no other label file.

## 2. Judge source

1. No separate judge output file exists. The judge is a recorded label file that the harness reads. No model is called.
2. **Judge (registered):** `frozen/lab-01/checker/output/wp6/claudebot-reviewer-labels.txt`. Writer: ClaudeBot reviewer seat. Writer kind: `agent`. Judge id: `recorded-agent-claudebot-reviewer-wp6`.
3. **Agent reference:** `frozen/lab-01/checker/output/wp6/examiner-labels.txt`. Writer: Debug Examiner. Writer kind: `agent`.
4. So the judge is one of the two agent reader files. The agreement of the judge against its own file is not independent: the judge and that reference are the same labels. The harness reports both, side by side:
   - `agent_agreement`: the judge against the Debug Examiner reference. It is an agent-agreement proxy. It is not a human agreement.
   - `judge_self_agreement`: the judge against its own file. It is marked `independent: false`. It must read 19 of 19 by construction.
5. **Why this file:** it is a recorded, tracked, frozen file with a per-item label for all 19 items, so the run stays deterministic and offline. It is a different seat from the reference, so one proxy comparison is not a file against itself. No better recorded judge file exists inside the frozen set. The Lab 01 WP-5 judge files are outside the frozen set (FU-L05-3).
6. **A live model judge is a later choice for Russell.** It needs a named model and a spend cap. This packet allows no model call, no network, and no paid service.

## 3. Agreement definitions

1. **Per item:** the judge label equals the reference label (`SUPPORTED` or `UNSUPPORTED`) or it does not. Only the label word is compared. The one-line justification is not compared.
2. **Per label source:** `agree/n`, with `n` the number of items compared for that source. An item missing from a source is not compared and not counted in `n`. A source with no file has `n` 0.
3. **`human_agreement`:** `OPEN`, with `human_n` 0. No human label file exists. The builder writes no human label. No agent label counts as a human label (brief rule 20). A label file marked `human` whose writer is an agent seat is rejected or recorded as a gap.
4. **`agent_agreement`:** `agree/n` against the Debug Examiner file, labelled an agent-agreement proxy.
5. **No blended score.** The record holds counts per source and rows per item. It holds no combined number across sources or across dimensions.
6. **No bar.** The brief sets no agreement-rate floor and no measurement bar. This packet sets none, and registers no threshold.

## 4. Judged dimension

`semantic_grounding`: whether the cited passages state or directly imply every part of a claim, without outside knowledge. A dated amendment (new file) names it under contract section 3.3. The rule `grounding` score stays a rule score. This packet writes no judged row in the `l05-run/1` form. The harness checks any judged row in its own code, not in the validator (brief rule 19).

## 5. Expected can-fail signals (registered before the first scored run)

| Id | Planted change (scratch copy only) | Expected signal |
|---|---|---|
| (a) | A judged row without `agreement_rate`. | The harness's judged-row check rejects it. |
| (b) | A label file registered as `human` whose writer is an agent seat. | The register check rejects it, or the harness records it as a gap. |
| (c) | One changed label in the judge file (for example `I001` to `UNSUPPORTED`). | The `agent_agreement` count falls by one (19 of 19 to 18 of 19), and the changed item shows `agree: false`. |
| (d) | One changed byte in a frozen Layer B file, in a scratch copy of the lab. | `frozen/check_frozen.py` exits non-zero, and the WP-4 command refuses to run (non-zero exit, no record written). |

A case that does not go red is a recorded gap with its case id. The harness, the validator, the diff, and the scorers are not changed to make a case go red.

## 6. Rules and scope

1. The command runs the manifest pin and `frozen/check_frozen.py` first. It refuses (non-zero, writes nothing) unless the check exits 0.
2. The calibration record holds no timestamp, absolute path, or random value. Two runs give identical bytes.
3. No scorer, diff, validator, WP-2 command, WP-3 command, or WP-2/WP-3 test changes. No partial `abstain_correct` scorer. No WP-5 or WP-6 work.
4. Stdlib Python only. No network, no model call, no paid service.
5. The human review packet for Russell lists the 19 items with question, claim, and passage. It shows no agent label and has an empty label field per item. The builder does not fill it.
6. The return file, the manifest, and the ledger row are written later by the operator, not by this packet's builder.
