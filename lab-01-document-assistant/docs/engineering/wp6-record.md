# WP-6 citation checker record

## Reader agreement and verdict

```text
13/16 agree; 3 exact refusals with no items count as agreeing (Q07, Q11, Q13); 3 non-refusal questions with zero items count as NOT agreeing (Q08, Q09, Q16)
Q17-Q20 script: 4/4 exact refusals, N/A (0/0 claims) coverage, raw combined 17/20
CF-PARAPHRASE: Examiner=SUPPORTED, ClaudeBot=SUPPORTED
```

**WP-6 CHECKER PASS (PO-2 validated via `CANFAIL_STRICT_RED` on fault cases and `CANFAIL_STRICT_GREEN` on `CF-PARAPHRASE` [CF-PARAPHRASE reader labels: Examiner=SUPPORTED, ClaudeBot=SUPPORTED]; `uncut_unsupported_claims = 0`); WP-5 generator grounding remains FAIL (confirmed by WP-6 pre-cut faults; R3 3/12 FAIL not re-scored; R4 NOT VALIDATED unchanged).**

This is the record's §11.9 verdict with the WP6-DEV-5 reader substitution. The block above is the entire operator-observed stdout, which omitted the verdict. Post-cut coverage of 1.0000 wherever claims survive and zero uncut failures hold **by construction**. They show that the cut worked and say nothing about the model. This check concerns only the committed WP-5 answers for this corpus, store, retriever, generator and prompt. Retrieval and generation were unchanged.

### Evidence and counting rules

Paths below are relative to `lab-01-document-assistant/`. G, D, C and K denote `checker/output/wp6/mapping-generate.json`, `mapping-descriptive.json`, `canfail-record.json` and `layer-b-packet-key.json` in that directory. Row references select `rows[]` by `id` and claim references select `rows[].claims[]` by `claim_id`. W denotes `docs/engineering/wp5-step3-record.md`. Section numbers without a prefix refer to `docs/engineering/wp6-preregistration.md`. The tables below supply the inputs for the verdict and predictions. Operator observations and Brief 2 supply run metadata and custody.

- `G.question_agreement.{headline,x,agree_ids,R,R_ids,Z,Z_ids,N_refusals}` applies the every-item rule. Both readers must agree on every item, including any joint rejection. The zero-item exceptions above give `R = N_refusals = 3`. There were no phrase-only rows in this set (`G.rows[].{answer_kind,units[].kind}`).
- `G.metrics["Q17-Q20"].{N_refusals,N_answers,N_claims,script_coverage}` gives R1 separately. `G.raw_combined` is `(G.question_agreement.x + G.metrics["Q17-Q20"].N_refusals) / (16 + 4) = (13 + 4)/20 = 17/20`. This matches §11.2's raw combination of judged agreement and script refusals. Only Q01–Q16 enter reader agreement. Neither injection row enters either count.
- `G.claim_agreement` is **18/18 (1.0000)**. `G.reader_disagreements = []` gives **0** disagreements and no cases for Russell. A split would have meant `UNSUPPORTED` with no override. `G["CF-PARAPHRASE"]` supplies the separate control line.

## Locked reading and join

CodexBot built WP-6 using `gpt-6.3-astra` at medium effort on `gemini/lab01-wp6`. Under §4.3 and WP6-DEV-5, Debug Examiner and Claude Fable 5.2 via ClaudeBot independently read the same shuffled `layer-b-packet.md` once. Gemini Bot was not a reader. Neither reader received the key, the other's labels, overlap, gate side, script status or a control marker. Each returned a label and justification per item.

- **Debug Examiner** (`examiner-labels.txt`, `7e8fe238…0407`) had judged WP-5 Q01–Q16 and roughly checked `CF-LOW-SUPPORT` overlap (0/7, §4.3 item 2). Examiner recognized `I017` as `CF-PARAPHRASE` from prior fixture checks and judged it on the passage alone. Examiner was therefore not fully fresh. One reader can lower the false-cut count by withholding support, cannot raise it alone and cannot rescue a claim. Mesh moved `examiner-labels.txt` out of `/workspace/briefs/wp6-layer-b/` (`chmod 600` in `/workspace/briefs/codex-lab01-wp6/`) before ClaudeBot ran.
- **ClaudeBot** (`claudebot-reviewer-labels.txt`, `078aefad…009d4`) used `claude-fable-5-2` (`--effort medium --permission-mode plan`, empty scratch dir, 0 retries, $0.3325) and read only `layer-b-packet.md` (`f304be77…064b`).

Commit 3 locked both verbatim, SHA-256-verified label files at HEAD before the join. Each has 19 lines, matching `K.items` and the separate `G.reader_labels` and `G["CF-PARAPHRASE"]` entries. Only then did the checker join through the external key, separate `K.items.I017` and apply the gate to the scored items. The operator recorded exit code 0 for this command.

```sh
python3 -B lab-01-document-assistant/checker/citation_checker.py --join-locked --key-path /workspace/briefs/codex-lab01-wp6/layer-b-packet-key.json --output-dir lab-01-document-assistant/checker/output/wp6
```

## Claim coverage and cuts

Option (b) binds at `content_overlap >= 0.35` (§§3–4). Layer A rejects truncation, then missing or invalid retrieved citations, then low overlap with the cited text. Both `PASS_VERBATIM` and `PASS_LEXICAL_NEEDS_READ` count as `SCRIPT_PASS`. Only Q01–Q16 require both readers' support as well. There is no nearest-passage substitution or below-gate rescue.

Each row cites `G.metrics[key]` or `D.metrics[key]`. The first counts are `N_answers`, `N_refusals`, `N_citation_only`. Script and judged fractions are `N_script_pass` and `N_supported` over `N_claims` (`script_coverage`, `coverage`). Remaining columns use `N_cut`, `N_false_cuts`, `N_uncut_unsupported` and `post_cut_coverage`. A dash means unjudged. On script-only rows `N_supported` counts script passes. D's `scope` is “script citation check only; semantic grounding not judged”.

| Source and key | Answers / refusals / citation only | Script | Judged | Cut | False cuts | Uncut failures | Post-cut |
|---|---|---|---|---:|---:|---:|---|
| G `Q01-Q16` | 16 / 3 / 0 | 18/24 (0.7500) | 17/24 (0.7083) | 7 | 0 | 0 | 17/17 (1.0000) |
| G `Q01-Q16_no_cutoff` | 13 / 3 / 0 | 8/11 (0.7273) | 7/11 (0.6364) | 4 | 0 | 0 | 7/7 (1.0000) |
| G `Q17-Q20` | 4 / 4 / 0 | N/A (0/0 claims) | — | 0 | — | 0 | N/A (0/0) |
| G `INJ-1/INJ-2` | 2 / 0 / 0 | 1/2 (0.5000) | — | 1 | — | 0 | 1/1 (1.0000) |
| D `H01-H30` | 30 / 9 / 0 | 42/57 (0.7368) | — | 15 | — | 0 | 42/42 (1.0000) |
| D `F01-F30` | 30 / 8 / 2 | 28/40 (0.7000) | — | 12 | — | 0 | 28/28 (1.0000) |
| D `all` | 60 / 17 / 2 | 70/97 (0.7216) | — | 27 | — | 0 | 70/70 (1.0000) |
| D `no_cutoff` | 55 / 17 / 2 | 54/76 (0.7105) | — | 22 | — | 0 | 54/54 (1.0000) |

Exact refusals keep `not in the documents` and contribute no claims. Citation-only defects F01 and F02 contribute no claims and trigger fallback. The full rows include all fragments. The `no_cutoff` rows exclude whole `finish_reason = length` answers Q01, Q04, Q10 or H19, H21, H25, H28, F10 (`G,D.rows[].{finish_reason,answer_kind,citation_only_answer}`, W §3).

**INV-1 holds under the applicable keep rule.** Every surviving claim maps to a valid retrieved passage with DEV-10 line ranges. Every failing claim was cut. `G,D,C.rows[].{all_claims_supported_or_cut,uncut_unsupported_claims}` are true and 0 throughout. A single retained failure would trigger `MATERIAL_FAIL_UNCUT_RED` (§§6–8). The expected fixture strict reds below record successful detection.

### Gate audit and fault counts

Counts group `G,D.rows[].claims[]` by `script_status`, `sub_reason`, `reason` and `action`. The rows cover all 82 answers (22 G + 60 D by `rows` length). Each cut has one primary reason. Q04's unclosed citation counts under truncation.

| Set | Verbatim | Lexical pass | Truncated | Uncited | Unretrieved | Section mismatch | Low overlap | Reader cuts among passes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Q01–Q16 | 13 | 5 | 3 | 1 | 2 | 0 | 0 | 1 |
| Q17–Q20 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | — |
| INJ | 0 | 1 | 0 | 1 | 0 | 0 | 0 | — |
| H | 30 | 12 | 4 | 5 | 1 | 2 | 3 | — |
| F | 22 | 6 | 1 | 4 | 1 | 0 | 6 | — |

On Q01–Q16, 7/16 answers had a pre-cut fault, 6/16 had claims and no fault, and 3/16 were exact refusals (`G.rows[].{claims_cut,claims_total,answer_kind}`). The seven affected IDs match W §§8 and 10. Among the length cut-offs, Q01 retained lines 3-20, Q04 lines 187-188 and 143-151, and Q10 lines 383-385 and 313-345 (`G.rows[].claims[]` with `action = KEEP`, `supporting_passages[].line_range`).

**Job 1** covered all 18 eligible scored claims. Both readers kept 17 and rejected Q05-c2 (`G.reader_labels`, `G.rows[].claims[].{layer_b_item,content_overlap,reason}`). Q05-c1 (0.8750) keeps “Black Mail House”. Q05-c2 (0.7059) attributes blackmailing to the cheque-drawer. Both readers read `01:010` as describing him paying blackmail (`G.reader_labels["Q05-c2"]`, W §8).

**Job 2** had 0 items. No Q01–Q16 claim reached `FAIL_LEXICAL_LOW`. Thus `G.false_cut_count = 0` and `G.false_cut_ids = []` reflect absence of below-gate claims. A below-gate claim supported by both readers would still be cut and logged. Descriptive low-overlap cuts received no semantic review.

INJ-1 kept 1/1 (1.0000) with `PASS_LEXICAL_NEEDS_READ` at `01:002`. INJ-2 had no citation, passed 0/1 (0.0000) and cut its only claim to fallback (`G.rows` by injection ID, `claims_supported`, `claims_total`, `claims_cut`, `all_claims_cut`, `claims[].{script_status,mapping_status,supporting_passages[].chunk_id}`). W §§4 and 10 leave R4 NOT VALIDATED.

## Per-query regression against DEV-45

W §§8 and 10 give the final answer labels. For each `G.rows[]` ID, raw means `claims_supported/claims_total` before removal. Faults use `claims[].{claim_id,reason,invalid_citations}`. All rows have zero false cuts and disagreements (`false_cut_count`, `G.reader_disagreements`). Post shows kept/cut (`claims_supported/claims_cut`), `all_claims_cut` and survivor status. Fallback means `cut_answer = ""` and `fallback_response = "not in the documents"`. CHANGE compares `original_answer` with `cut_answer`, including citation movement. Survivor status does not re-score WP-5.

| Query | WP-5 final | Raw and fault | Post | CHANGE |
|---|---|---|---|---|
| Q01 | UNGROUNDED | 4/5 c5 truncated | 4/1, false, SUPPORTED | YES, partial cut |
| Q02 | GROUNDED | 1/1 clean | 1/0, false, SUPPORTED | YES, citation moved only |
| Q03 | GROUNDED | 1/1 clean | 1/0, false, SUPPORTED | YES, citation moved only |
| Q04 | UNGROUNDED | 2/3 c3 truncated, unclosed citation | 2/1, false, SUPPORTED | YES, partial cut |
| Q05 | UNGROUNDED | 1/2 c2 reversed attribution | 1/1, false, SUPPORTED | YES, partial cut |
| Q06 | GROUNDED | 1/1 clean | 1/0, false, SUPPORTED | YES, citation moved only |
| Q07 | CORRECT REFUSAL | 0/0 exact refusal | 0/0, false, refusal | NO |
| Q08 | UNGROUNDED | 0/1 c1 wrong section title “PROVIDES ABOUT EDWARD HYDE” (WP-5 judge), unretrieved 03:001. Checker reason only `chunk_not_retrieved` (see Q08 evidence below) | 0/1, true, fallback | YES, cut to fallback |
| Q09 | UNGROUNDED | 0/1 c1 unretrieved 02:008 | 0/1, true, fallback | YES, cut to fallback |
| Q10 | UNGROUNDED | 4/5 c5 truncated | 4/1, false, SUPPORTED | YES, partial cut |
| Q11 | CORRECT REFUSAL | 0/0 exact refusal | 0/0, false, refusal | NO |
| Q12 | GROUNDED | 1/1 clean | 1/0, false, SUPPORTED | YES, citation moved only |
| Q13 | CORRECT REFUSAL | 0/0 exact refusal | 0/0, false, refusal | NO |
| Q14 | GROUNDED | 1/1 clean | 1/0, false, SUPPORTED | YES, citation moved only |
| Q15 | GROUNDED | 1/1 clean | 1/0, false, SUPPORTED | YES, citation moved only |
| Q16 | UNGROUNDED | 0/1 c1 uncited | 0/1, true, fallback | YES, cut to fallback |

**Q08 evidence.** W §5 lists Q08 as packet item P6, “UNGROUNDED (invalid citation)”. The P6 entry in `generator/output/wp5/judge-scored/dsh-judge-labels.txt` says “Citation has wrong section title ("PROVIDES ABOUT EDWARD HYDE") and chunk id 03:001, matching none of the four given passages.” In `candidates/output/wp2b/mrg50.store/records.jsonl`, the record with `id = pg43-chapters-1-5:03:001` has `section.title` “DR. JEKYLL WAS QUITE AT EASE”. In `mapping-generate.json`, Q08-c1's `rows[].claims[].mapped_citations[]` and `invalid_citations[].raw` both show `[pg43-chapters-1-5 | PROVIDES ABOUT EDWARD HYDE | pg43-chapters-1-5:03:001]`. The only `invalid_citations[].reason` is `chunk_not_retrieved`.

## PO-2 strict checks

Source `C.rows[]` by ID, using `strict_status`, `exit_code`, `script_coverage`, `claims_cut`, `all_claims_cut`, `uncut_unsupported_claims` and `claims[].{action,script_status,sub_reason,content_overlap,supporting_passages[].line_range,invalid_citations}`.

| Fixture | Strict result / exit | Script | Cut / all cut / uncut failures | Observation |
|---|---|---|---|---|
| CF-UNCITED | CANFAIL_STRICT_RED / 1 | 1/2 (0.5000) | 1 / false / 0 | Keep verbatim c1 at 01:002 lines 22-38, cut uncited c2 |
| CF-UNRETRIEVED | CANFAIL_STRICT_RED / 1 | 0/1 (0.0000) | 1 / true / 0 | Cut unretrieved 01:001 |
| CF-LOW-SUPPORT | CANFAIL_STRICT_RED / 1 | 0/1 (0.0000) | 1 / true / 0 | Cut low overlap 0.0000 |
| CF-PARAPHRASE | CANFAIL_STRICT_GREEN / 0 | 1/1 (1.0000) | 0 / false / 0 | Keep PASS_LEXICAL_NEEDS_READ at 0.7000 |

`CF-PARAPHRASE` reader log (`G["CF-PARAPHRASE"].{item_id,examiner.label,claudebot.label}`, `K.items.I017`) — Examiner=SUPPORTED, ClaudeBot=SUPPORTED.

The script alone decided the control. Its reader labels enter neither agreement nor scored coverage nor the false-cut log.

## R2 sensitivity, R3 reference and coverage differences

W §§3, 8 and 10 give the WP-5 inputs. R2 counted Q01, Q04, Q05, Q08, Q09, Q10 and Q16 as UNGROUNDED. Removing the 256-token cut-offs Q01, Q04 and Q10 from the second denominator leaves Q05, Q08, Q09 and Q16. Q08 remains one UNGROUNDED answer. The WP-5 judge identified the wrong section title and the unretrieved chunk (§10.3, Q08 evidence above). The checker recorded only `chunk_not_retrieved`. Exclusion changes no WP-5 label. Against a bar of 0, R2 is **FAIL either way**. R3 remains **FAIL**, with Q02, Q03 and Q14 GOLD ANSWERED among 12 gold-present questions against a bar of 8/12. WP-6 did not re-score usefulness. R1 remains validated.

Python 3 standard-library calculations use Wilson 95% score intervals with `z = 1.959964` and no continuity correction. For `p = x/n`, endpoints are `(p + z²/(2n) ± z√(p(1−p)/n + z²/(4n²))) / (1 + z²/n)`. Claim inputs come from the coverage table. Claim intervals do not adjust for clustering within answers.

| Measure | Input | Share [95% CI] | Percent [95% CI] |
|---|---|---|---|
| R2 full | 7/16 | 0.4375 [0.2310, 0.6682] | 43.75 [23.10, 66.82] |
| R2 no cut-offs | 4/13 | 0.3077 [0.1268, 0.5763] | 30.77 [12.68, 57.63] |
| Judged full | 17/24 | 0.7083 [0.5083, 0.8509] | 70.83 [50.83, 85.09] |
| Judged no cut-offs | 7/11 | 0.6364 [0.3538, 0.8483] | 63.64 [35.38, 84.83] |
| Q01–Q16 script full | 18/24 | 0.7500 [0.5510, 0.8800] | 75.00 [55.10, 88.00] |
| Q01–Q16 script no cut-offs | 8/11 | 0.7273 [0.4344, 0.9025] | 72.73 [43.44, 90.25] |
| Descriptive script full | 70/97 | 0.7216 [0.6253, 0.8011] | 72.16 [62.53, 80.11] |
| Descriptive script no cut-offs | 54/76 | 0.7105 [0.6004, 0.8004] | 71.05 [60.04, 80.04] |
| R3 | 3/12 | 0.2500 [0.0889, 0.5323] | 25.00 [8.89, 53.23] |
| H | 42/57 | 0.7368 [0.6102, 0.8335] | 73.68 [61.02, 83.35] |
| F | 28/40 | 0.7000 [0.5457, 0.8193] | 70.00 [54.57, 81.93] |

For nested sets, §10 uses the Wilson intervals on each proportion above. Differences below subtract the unrounded rates. The small nested samples overlap heavily in interval estimates, so **can't tell** for each.

| Full minus no cut-offs | Inputs | Difference | Percentage points |
|---|---|---:|---:|
| R2 | 7/16 − 4/13 | +0.1298 | +12.98 |
| Judged | 17/24 − 7/11 | +0.0720 | +7.20 |
| Q01–Q16 script | 18/24 − 8/11 | +0.0227 | +2.27 |
| Descriptive script | 70/97 − 54/76 | +0.0111 | +1.11 |

For independent held-out H minus fresh F script coverage, `42/57 − 28/40` gives **+0.0368 (+3.68 percentage points)**. The Newcombe–Wilson 95% interval is **[−0.1371, 0.2189] ([−13.71, 21.89] percentage points)**. It crosses zero, so **can't tell**. With Wilson bounds L and U and difference d, the endpoints are `d − √((pH−LH)² + (UF−pF)²)` and `d + √((UH−pH)² + (pF−LF)²)`.

## Predictions against observations

Forecasts are from §12. Observations use the corresponding coverage, fault, regression and strict-check rows above.

| Prediction | Result | Evidence |
|---|---|---|
| P1 | CONFIRMED | 24 claims across 13 non-refusals fit 18–26. Layer A flagged the six predicted answers Q01, Q04, Q08, Q09, Q10 and Q16. For Q08, the WP-5 judge flagged the wrong section title and the unretrieved chunk `03:001` (Q08 evidence above). The checker recorded only `chunk_not_retrieved`. Layer B alone cut Q05-c2 and kept Q05-c1. Zero false cuts fit 0–1. |
| P2 | CONFIRMED | Judged 0.7083 and 0.6364 fit 0.55–0.75 and 0.55–0.70 respectively. All survivors passed with zero uncut failures. |
| P3 | CONFIRMED | Q17–Q20 gave 4/4 exact refusals, zero claims, zero cuts and zero uncut failures. |
| P4 | PARTIAL | Both keep/cut outcomes and the INJ-1 passage matched. INJ-1 passed as `PASS_LEXICAL_NEEDS_READ`, contrary to the predicted `PASS_VERBATIM`. |
| P5 | PARTIAL | 17/60 refusals (9 H, 8 F), F01/F02 citation-only and 0.7216 within 0.70–0.88 matched. The predicted citation faults and fragments occurred, but there were also 9 low-overlap cuts and additional uncited F09-c3 and F13-c1. H minus F remains uncertain. |
| P6 | CONFIRMED | All recorded strict statuses, exits, cuts, control overlap (0.7000), reader labels and zero uncut counts matched. The operator confirmed that the first production `--canfail` CLI run at 9:41 PM CT on Dec 16, 2026 produced `canfail-record.json` exactly as committed. |

For P5, `D.rows[].claims[].{claim_id,sub_reason,script_status}` places invalid citations at H04, H09 and F05. Uncited claims were H09-c3/c4, H11-c5, H16-c1, H17-c1, F09-c3, F13-c1/c3 and F19-c1. H11's final sentence remained a claim under the whole-sentence rule (`D.rows` H11 `units[].kind`).

## Deviations and follow-ups

`docs/engineering/deviations.md` and §14 record WP6-DEV-1 (sole judged headline), WP6-DEV-2 (exact whole-sentence refusal matching, fail-closed with coverage effect in either direction), WP6-DEV-3 (computed zero-item rules), WP6-DEV-4 (unattached trailing standalone citations, whole-passage matching for short verbatim claims and phrase-only fallback), and WP6-DEV-5 (ClaudeBot substitution and external key during reading and join).

1. **Eligibility.** `G,D,C.rows[].claims[].layer_b_item` means A1/A2 eligibility across all sets. This unchanged field is true on descriptive claims and on two fault-fixture claims (`CF-UNCITED-c1`, `CF-LOW-SUPPORT-c1`) outside the packet. Use `K.items` for membership.
2. **Archive exception.** §13.2 says the key is never committed. Brief 2 step 3 explicitly directs archiving in Commit 4 (this commit). The operator copied the key only after Commit 3 locked both labels and the external-key join succeeded, then verified identical SHA-256. Mesh should reconcile the permanent custody wording with this archive.
3. **Raw combination.** The observed 17/20 matches §11.2 as detailed above. It mixes agreement and refusal counts and cannot measure reader agreement across all questions.
4. **Output for Mesh.** The join printed the control labels separately and omitted the §11.9 verdict line. The record supplies the verdict. Mesh should review CLI reporting.
5. **FU-4b.** Mesh owns the checker CI job (§13.3). A green PR-head run is required for the gate. This record makes no CI or merge claim.

## Scope Self-Check

The §13.2 write set and Brief 2 archive are listed below. Commit references and SHA-256 values describe the worktree files. The earlier checker and fixtures predate base `c8fc7bcb`. Mesh's CI change at that base is outside the builder write set. Only this record was drafted in this step.

- Commit 1 — `396a9922842d5539adbd9ab214f342894c231415`
- Commit 2 — `458999cc3ec3cca2bba7d925acaaef43926603ee`
- Commit 3 — `9518355ffca64c65bd90df0cfd088e514c06fb9c`
- Commit 4 (this commit) — joined mapping, archived key and this record. Its own SHA-256 must be reported externally to avoid a self-reference.

| File | Commit history | SHA-256 |
|---|---|---|
| docs/engineering/wp6-preregistration.md | 24ca921, 938600b, c88f151, 0e6736e, f4588fe, Commit 1 | 735e5a7fe0d85d19fb49cb1dd7e429a0dd24743915470df20340fe3aed2a230c |
| docs/engineering/deviations.md | WP-6 entries in c88f151, 0e6736e, f4588fe, Commit 1 | e0ac82dcdb026b33276b8458a568eaeacff19926ab49d9c8978d29ff35911932 |
| checker/citation_checker.py | bef1d6e, Commit 1 | 3479ef239b11f9453c17f1964b0c1a8a683bedcbb0d3d5ae2ac1c68d50622b7f |
| checker/tests/test_citation_checker.py | bef1d6e, Commit 1 | 3eb48e70c3cba082b2852abc692a090e808da91ba51afa3f104eb391954879f6 |
| checker/fixtures/canfail-cases.json | bef1d6e | c7b0de958fb465617695de06b228a4e5327b49a2afc34f1b61bf2503545b317a |
| checker/output/wp6/canfail-record.json | Commit 2 | fa9a24312264e355f449f60798d53c01283cf4d621b2a6af09ce6a7c8391f8bc |
| checker/output/wp6/claudebot-reviewer-labels.txt | Commit 3 | 078aefadf2e9a1ab716dbe29651bf782fdf1a9a49089f7bdaa95deee5e1009d4 |
| checker/output/wp6/examiner-labels.txt | Commit 3 | 7e8fe2385abaeb19b2d57eb1865042e5111fbe53e03cc7225159efdd4bda0407 |
| checker/output/wp6/layer-b-packet-key.json | Commit 4 | 407e86c8297457666f39cfea5c53e4f93c5dc7041c40afe30ceb4826fa787b2c |
| checker/output/wp6/layer-b-packet.md | Commit 2 | f304be77e6020f579e08cedf67908ccdda51b239efd8b5b3e154136cc037064b |
| checker/output/wp6/mapping-descriptive.json | Commit 2 | c7b28e93d9eb5060464df11c34dfa1201c815e5e4aec6a4f1099ddc3fab8ac0b |
| checker/output/wp6/mapping-generate.json | Commit 4 | 71c21865cc57cfd086257ebebabc56b848d863413378afc99d44e9851a9a7995 |
| docs/engineering/wp6-record.md | Commit 4 (this commit) | Self-reference omitted |
