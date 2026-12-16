WP-4c step 4 selection report

The 46 seen questions only (Q01-Q16 and H01-H30); k = 4, display_k = 20. The fresh set is not read in step 4.

## Candidate table

| Candidate | Status | Hits | Hits rate@4 | MRR@4 | MRR@4 (exact) | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| a | RAN | 25/46 | 0.543478261 | 0.387681159 | 107/276 | - |
| b | RAN | 34/46 | 0.739130435 | 0.550724638 | 38/69 | - |
| c | RAN | 35/46 | 0.760869565 | 0.532608696 | 49/92 | - |
| d1 | RAN | 28/46 | 0.608695652 | 0.423913043 | 39/92 | - |
| d2 | NOT_RUN | - | - | - | - | ONNX graph does not declare an output named 'last_hidden_state' |

Selection: winner c by rule hits (pre-registration section 4: most hits, then higher exact MRR@4, then fixed order a, b, c, d1, d2; the baseline wins unless another candidate is strictly better; NOT_RUN candidates are excluded).

BASELINE CROSS-CHECK: PASS (a on Q01-Q16: 9/16, committed PR #4 baseline 9/16; a on H01-H30: 16/30, committed PR #5 baseline 16/30)

The baseline cross-check compares candidate a on Q01-Q16 with the committed PR #4 baseline (9 of 16) and on H01-H30 with the committed PR #5 baseline (16 of 30).

## Seen results: a

```
WP-4b set tally: a (46 seen questions)
test set id: lab01-seen46-wp4c
method: k=4, display_k=20; gold chunk matched by text sha256; HIT = gold chunk in top-k; MRR@k as defined in wp4-measurement-protocol.md
n: 46
hits: 25/46
hit_rate@4: 0.543478261
MRR@4: 0.387681159
MRR within display k=20 (informational, not the reported MRR): 0.429701154
informational line (75%): at least 35 of 46; informational verdict: BELOW
Q01: HIT gold_rank=1 gold_rank_display=1
Q02: HIT gold_rank=3 gold_rank_display=3
Q03: HIT gold_rank=1 gold_rank_display=1
Q04: HIT gold_rank=4 gold_rank_display=4
Q05: MISS gold_rank=- gold_rank_display=6
Q06: MISS gold_rank=- gold_rank_display=9
Q07: MISS gold_rank=- gold_rank_display=-
Q08: MISS gold_rank=- gold_rank_display=10
Q09: HIT gold_rank=3 gold_rank_display=3
Q10: MISS gold_rank=- gold_rank_display=8
Q11: MISS gold_rank=- gold_rank_display=-
Q12: HIT gold_rank=3 gold_rank_display=3
Q13: MISS gold_rank=- gold_rank_display=19
Q14: HIT gold_rank=4 gold_rank_display=4
Q15: HIT gold_rank=1 gold_rank_display=1
Q16: HIT gold_rank=1 gold_rank_display=1
H01: HIT gold_rank=1 gold_rank_display=1
H02: HIT gold_rank=1 gold_rank_display=1
H03: HIT gold_rank=1 gold_rank_display=1
H04: MISS gold_rank=- gold_rank_display=17
H05: HIT gold_rank=1 gold_rank_display=1
H06: HIT gold_rank=2 gold_rank_display=2
H07: MISS gold_rank=- gold_rank_display=6
H08: HIT gold_rank=2 gold_rank_display=2
H09: HIT gold_rank=3 gold_rank_display=3
H10: MISS gold_rank=- gold_rank_display=11
H11: HIT gold_rank=4 gold_rank_display=4
H12: MISS gold_rank=- gold_rank_display=-
H13: HIT gold_rank=1 gold_rank_display=1
H14: MISS gold_rank=- gold_rank_display=20
H15: MISS gold_rank=- gold_rank_display=-
H16: HIT gold_rank=1 gold_rank_display=1
H17: HIT gold_rank=1 gold_rank_display=1
H18: MISS gold_rank=- gold_rank_display=9
H19: HIT gold_rank=2 gold_rank_display=2
H20: MISS gold_rank=- gold_rank_display=6
H21: HIT gold_rank=1 gold_rank_display=1
H22: HIT gold_rank=1 gold_rank_display=1
H23: HIT gold_rank=4 gold_rank_display=4
H24: MISS gold_rank=- gold_rank_display=5
H25: HIT gold_rank=1 gold_rank_display=1
H26: MISS gold_rank=- gold_rank_display=-
H27: MISS gold_rank=- gold_rank_display=-
H28: MISS gold_rank=- gold_rank_display=6
H29: MISS gold_rank=- gold_rank_display=5
H30: MISS gold_rank=- gold_rank_display=6
```

## Seen results: b

```
WP-4b set tally: b (46 seen questions)
test set id: lab01-seen46-wp4c
method: k=4, display_k=20; gold chunk matched by text sha256; HIT = gold chunk in top-k; MRR@k as defined in wp4-measurement-protocol.md
n: 46
hits: 34/46
hit_rate@4: 0.739130435
MRR@4: 0.550724638
MRR within display k=20 (informational, not the reported MRR): 0.574247983
informational line (75%): at least 35 of 46; informational verdict: BELOW
Q01: HIT gold_rank=1 gold_rank_display=1
Q02: HIT gold_rank=1 gold_rank_display=1
Q03: HIT gold_rank=1 gold_rank_display=1
Q04: HIT gold_rank=4 gold_rank_display=4
Q05: HIT gold_rank=1 gold_rank_display=1
Q06: HIT gold_rank=2 gold_rank_display=2
Q07: HIT gold_rank=1 gold_rank_display=1
Q08: HIT gold_rank=1 gold_rank_display=1
Q09: HIT gold_rank=2 gold_rank_display=2
Q10: MISS gold_rank=- gold_rank_display=16
Q11: MISS gold_rank=- gold_rank_display=5
Q12: MISS gold_rank=- gold_rank_display=11
Q13: MISS gold_rank=- gold_rank_display=-
Q14: MISS gold_rank=- gold_rank_display=5
Q15: HIT gold_rank=1 gold_rank_display=1
Q16: HIT gold_rank=1 gold_rank_display=1
H01: HIT gold_rank=1 gold_rank_display=1
H02: HIT gold_rank=1 gold_rank_display=1
H03: HIT gold_rank=1 gold_rank_display=1
H04: HIT gold_rank=3 gold_rank_display=3
H05: HIT gold_rank=1 gold_rank_display=1
H06: HIT gold_rank=3 gold_rank_display=3
H07: HIT gold_rank=3 gold_rank_display=3
H08: HIT gold_rank=4 gold_rank_display=4
H09: MISS gold_rank=- gold_rank_display=18
H10: MISS gold_rank=- gold_rank_display=14
H11: MISS gold_rank=- gold_rank_display=17
H12: HIT gold_rank=1 gold_rank_display=1
H13: HIT gold_rank=2 gold_rank_display=2
H14: MISS gold_rank=- gold_rank_display=5
H15: MISS gold_rank=- gold_rank_display=-
H16: HIT gold_rank=2 gold_rank_display=2
H17: HIT gold_rank=1 gold_rank_display=1
H18: HIT gold_rank=3 gold_rank_display=3
H19: HIT gold_rank=1 gold_rank_display=1
H20: HIT gold_rank=4 gold_rank_display=4
H21: HIT gold_rank=1 gold_rank_display=1
H22: HIT gold_rank=2 gold_rank_display=2
H23: MISS gold_rank=- gold_rank_display=7
H24: HIT gold_rank=1 gold_rank_display=1
H25: HIT gold_rank=1 gold_rank_display=1
H26: HIT gold_rank=1 gold_rank_display=1
H27: MISS gold_rank=- gold_rank_display=-
H28: HIT gold_rank=1 gold_rank_display=1
H29: HIT gold_rank=4 gold_rank_display=4
H30: HIT gold_rank=2 gold_rank_display=2
```

## Seen results: c

```
WP-4b set tally: c (46 seen questions)
test set id: lab01-seen46-wp4c
method: k=4, display_k=20; gold chunk matched by text sha256; HIT = gold chunk in top-k; MRR@k as defined in wp4-measurement-protocol.md
n: 46
hits: 35/46
hit_rate@4: 0.760869565
MRR@4: 0.532608696
MRR within display k=20 (informational, not the reported MRR): 0.557876906
informational line (75%): at least 35 of 46; informational verdict: AT OR ABOVE
Q01: HIT gold_rank=1 gold_rank_display=1
Q02: HIT gold_rank=1 gold_rank_display=1
Q03: HIT gold_rank=1 gold_rank_display=1
Q04: HIT gold_rank=1 gold_rank_display=1
Q05: HIT gold_rank=3 gold_rank_display=3
Q06: HIT gold_rank=2 gold_rank_display=2
Q07: MISS gold_rank=- gold_rank_display=7
Q08: HIT gold_rank=3 gold_rank_display=3
Q09: HIT gold_rank=3 gold_rank_display=3
Q10: MISS gold_rank=- gold_rank_display=6
Q11: MISS gold_rank=- gold_rank_display=10
Q12: HIT gold_rank=3 gold_rank_display=3
Q13: MISS gold_rank=- gold_rank_display=15
Q14: HIT gold_rank=3 gold_rank_display=3
Q15: HIT gold_rank=1 gold_rank_display=1
Q16: HIT gold_rank=1 gold_rank_display=1
H01: HIT gold_rank=1 gold_rank_display=1
H02: HIT gold_rank=1 gold_rank_display=1
H03: HIT gold_rank=1 gold_rank_display=1
H04: HIT gold_rank=4 gold_rank_display=4
H05: HIT gold_rank=1 gold_rank_display=1
H06: HIT gold_rank=2 gold_rank_display=2
H07: HIT gold_rank=3 gold_rank_display=3
H08: HIT gold_rank=2 gold_rank_display=2
H09: HIT gold_rank=4 gold_rank_display=4
H10: MISS gold_rank=- gold_rank_display=7
H11: MISS gold_rank=- gold_rank_display=6
H12: MISS gold_rank=- gold_rank_display=11
H13: HIT gold_rank=1 gold_rank_display=1
H14: MISS gold_rank=- gold_rank_display=7
H15: MISS gold_rank=- gold_rank_display=-
H16: HIT gold_rank=1 gold_rank_display=1
H17: HIT gold_rank=1 gold_rank_display=1
H18: HIT gold_rank=2 gold_rank_display=2
H19: HIT gold_rank=2 gold_rank_display=2
H20: HIT gold_rank=3 gold_rank_display=3
H21: HIT gold_rank=1 gold_rank_display=1
H22: HIT gold_rank=1 gold_rank_display=1
H23: HIT gold_rank=3 gold_rank_display=3
H24: HIT gold_rank=1 gold_rank_display=1
H25: HIT gold_rank=1 gold_rank_display=1
H26: MISS gold_rank=- gold_rank_display=7
H27: MISS gold_rank=- gold_rank_display=-
H28: HIT gold_rank=3 gold_rank_display=3
H29: HIT gold_rank=2 gold_rank_display=2
H30: HIT gold_rank=1 gold_rank_display=1
```

## How to regenerate

The scored run (once; refuses when selection.json exists):

```sh
python3 -B lab-01-document-assistant/candidates/run_step4.py --baseline-model-dir DIR --out NEWDIR
```

The model-free check (writes nothing):

```sh
python3 -B lab-01-document-assistant/candidates/run_step4.py --offline --check --out lab-01-document-assistant/candidates/output/step4
```
