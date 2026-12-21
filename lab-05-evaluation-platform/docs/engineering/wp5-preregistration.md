[register: ste-core]
# Lab 05 WP-5 pre-registration: measurement

- **Status:** pre-registration for Lab 05 WP-5. This file is the first commit after the base. It is committed before any WP-5 code and before the first scored WP-5 run. A later change is a dated amendment in a new file. This file is not edited after this commit.
- **Authority:** brief `L0205-W5-L05-WP5` (`/workspace/labs-02-05/briefs/L0205-W5-L05-WP5.md`, sha256 `e58791e9b221dd16d7d7e9910712e3eb7ed2f377741895c9834522d93e30ac8f`, checked before the start; the hash matched). Russell chose to issue all four WP-5 briefs: measure now on the Scope A paths, no bar set, same builders as WP-4 (Mesh chat, 2026-12-21 12:56 AM CT), as the brief records. The builder did not check the Mesh chat.
- **Repo state:** repo `rlancaster243/AI-Engineering-Lab`, branch `claude/lab05-wp5`, base `main` at `dcf0d7a9c12ab2f792ec2d6c566b529997127f94`.
- **Tier:** OPEN. Strict Tier 2 applies until Russell confirms the tier.
- **Labels:** CONFIRMED, OBSERVED, HELD, INFERRED, OPEN, BLOCKED.
- **What ran before this commit:** read-only inspection and the restore step only. The builder read the brief, the WP-4 pre-registration, the WP-3 suite source (`src/canfail_suite.py`), the WP-3 command, the record writer, and `src/README.md`. The builder computed the sha256 of the four inputs in section 1 (they match). The restore step found all 7 untracked frozen files already present in the worktree, and `python3 -B frozen/check_frozen.py` printed `OK: 86 listed files, 0 problem(s)` and exited 0. The WP-3 suite and every WP-5 piece of code did not run. No WP-5 code exists. No scored run has happened.

## 1. Inputs (paths relative to `lab-05-evaluation-platform/`)

| Path | sha256 |
|---|---|
| `docs/engineering/returns/evidence/wp3-canfail-record.json` | `f9effa35598d1652f40d1548eb78db14f4c699350eef750305ade981d837dc4e` |
| `docs/engineering/returns/evidence/wp4-calibration-record.json` | `0d0a471d9220f2702fb793cab6075bb3a6b3672f61a50d3b6fe8e96bfb8ab094` |
| `docs/engineering/wp4-label-register.json` | `179e609db575f38468911bea246adf794c2ce0040f0e6c16a5e4fd822e62c8ba` |
| `docs/engineering/returns/RT-4-wp4-return.md` | `81eb3e26534f5a46dbe0416876a4148654cd1865f4d442603ca9aca755c0e51b` |

The grader reads `frozen/lab-01/` only (manifest of 86 files). The WP-5 code reads no label file and no human file.

## 2. Seed set

The seed set is the 12 WP-3 cases in `src/canfail_suite.py` (`CASES`). No new seed is added. So the brief's new-seed comparison (definition 8) does not apply, and the record says so.

| Group | Cases | n |
|---|---|---|
| control | `CF-CTRL`. It is not a regression. It measures false alarms. | 1 |
| required | `CF-EV-RH`, `CF-EV-GR`, `CF-EV-CV`, `CF-REC-BLEND`, `CF-REC-NOPQ`, `CF-REC-MISSPAIR`, `CF-REC-BASE`, `CF-FROZEN` | 8 |
| probe | `CF-FU3`, `CF-FU4`, `CF-FU6` | 3 |

**Limit (OBSERVED):** this measurement is not blind. The builder already knows the committed WP-3 record: it shows the 8 required cases detected and the 3 probes as grader gaps. The seeds were written by the same team that wrote the grader, after the grader behaviour was visible. So the seeds are not independent of the grader, and the catch count says how many of these 12 known seeds the grader catches. It does not say how many unseen regressions the grader would catch.

## 3. Catch definition

1. A seeded case is **caught** when the WP-3 suite marks it `detected`: its observed signal matches its expected signal, as WP-3 defines `detected` (`src/canfail_suite.py`).
2. A probe that stays a grader gap is **not caught**. CF-FU3, CF-FU4, and CF-FU6 count as not caught if the suite reports them as it did in the committed record. The builder does not fix them (rule 19).
3. The catch count is `caught/n`, reported separately for the required group (n = 8) and for the probe group (n = 3). The control is not in either count. Its `caught` is null.
4. **False alarms:** the number of `regressed` rows that the control CF-CTRL shows. The record also reports whether the control outcome is `detected` (the control stayed green).
5. No blended score. Catch counts, false alarms, novelty scores, and agreement values stay separate.

## 4. Novelty score (registered definition)

For each of the 12 cases `c`, the feature set `F(c)` is the set of distinct case-folded word tokens (maximal runs of `[a-z0-9_]`) in the three case fields `group`, `planted_change`, and `expected_signal`. The fields come from the WP-3 case table in `src/canfail_suite.py` (`CASES`).

`novelty(c) = |F(c) minus the union of F(o) over all other cases o| / |F(c)|`, rounded to 6 decimals.

It measures how much of a case description is unique to that case among the seeded cases. It uses no model call. It sets no novelty threshold. The record reports the score beside the catch result for each case.

## 5. Relation to arXiv:2612.29384

The paper "Self-Induced Livelock in LLM Agent Harnesses" (arXiv:2612.29384v1, 17 Dec 2026) defines novelty for a progress monitor: a tool result counts as progress only if the call identifier is new and previously unseen lines supply enough new text, and a write counts if the combination of tool and arguments is new to the session. The WP-5 score borrows only the idea of "previously unseen" content. It does not follow the paper's monitor, its line test, or its character and percent conditions, because the paper defines no novelty score for seeded regression cases. WP-5 does not follow the paper. The score in section 4 is the builder's own definition.

## 6. Interval method

95% Wilson score interval, `z = 1.959963984540054` (the 0.975 standard normal quantile), computed with stdlib `math`. With `p = k/n`:

- `centre = (p + z^2/(2n)) / (1 + z^2/n)`
- `half = z * sqrt(p(1-p)/n + z^2/(4n^2)) / (1 + z^2/n)`
- `low = centre - half`, `high = centre + half`, each rounded to 6 decimals.

For `n = 0` the interval is null. The record reports one interval for the required group and one for the probe group. With `n` of 8 and 3 the intervals are wide. A reader must not treat a catch count as a rate bar.

## 7. Expected can-fail signals (registered before the first scored run)

Each plant goes in a scratch copy under a temp directory only. Nothing in `frozen/lab-01/` of the worktree is written.

| Id | Planted change (scratch copy only) | Expected signal |
|---|---|---|
| (a) | Disable the detection of one required seeded regression: force `CF-EV-RH` to `detected` false in the scratch copy's suite. | The required catch count drops by one (8 of 8 to 7 of 8). |
| (b) | Make the control show a `regressed` row in the scratch copy's suite (a planted change to the control's scratch evidence). | The false-alarm count is more than 0, and the control outcome is not `detected`. |
| (c) | Change one byte of a restored frozen file in a scratch copy of the lab. | `frozen/check_frozen.py` fails (non-zero), and the WP-5 command refuses to run (non-zero exit, no record written). |
| (d) | Feed the Wilson function a known input. | The result equals a value that the builder computed by hand, below. |

**Hand-computed Wilson values (computed by the builder before any code exists).** `z^2 = 3.841459`.

- **8 of 8:** `p = 1`, `z^2/n = 0.480182`, denominator `1.480182`. `low = n/(n + z^2) = 8/11.841459 = 0.6756`. `high = 1.0000` (for `p = 1` the centre plus the half-width is exactly 1). So the interval is about `[0.6756, 1.0000]`.
- **0 of 3:** `p = 0`, `z^2/n = 1.280486`, denominator `2.280486`. `low = 0.0000` (the centre equals the half-width, `0.280748`). `high = z^2/(n + z^2) = 3.841459/6.841459 = 0.5615`. So the interval is about `[0.0000, 0.5615]`.

The unit test compares the function to these hand values (to 4 decimals) and to the closed forms (`n/(n+z^2)` and `z^2/(n+z^2)`).

A case that does not go red is a recorded gap with its case id. No scorer, diff, validator, or WP-3 suite code is changed to make a case go red.

## 8. Rules and scope

1. The WP-5 command runs the manifest pin and `frozen/check_frozen.py` first. It refuses (exit 1, writes nothing) unless the check exits 0.
2. The measurement record holds no timestamp, absolute path, or random value. Two runs give identical bytes. It holds `"catch_rate_bar": null`, `human_agreement` `OPEN`, `human_n` 0, no judged row, and no blended score.
3. This packet sets no bar, floor, threshold, or agreement-rate floor, and registers none (brief rule 21). The catch-rate bar and any novelty threshold stay OPEN decisions for Russell.
4. `human_agreement` is `OPEN` with `human_n` 0. The builder writes no human label. No agent label counts as a human label (rule 20). The WP-4 `agent_agreement` is a proxy and the measurement record does not use it.
5. No scorer, diff, validator, WP-2/WP-3/WP-4 code, or earlier test changes (rule 19). New files only. `src/README.md` gets a short appended WP-5 section.
6. Stdlib Python only. No network, no model call, no LLM judge call, no paid service.
7. DEV-W3-4 carries over: the WP-3 evidence cases score scratch copies through the scorer modules, not through the WP-2 command. The WP-5 catch count inherits that limit.
8. The return file, the manifest, and the ledger row are written later by the operator, not by this packet's builder.
