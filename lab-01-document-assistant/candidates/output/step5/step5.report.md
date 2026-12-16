WP-4c step 5 fresh-set report

VERDICT for the winner (c) against 23 of 30: FAIL
Winner: c; winner hits: 19/30; baseline hits: 16/30
Outcome table row: row3: nothing reaches 23 of 30 (winner and baseline both below 23)

The fresh set is reported on its own, never pooled with the seen set.

## Side-by-side fresh-set results

| Metric | Baseline (a) | Winner (c) |
| --- | --- | --- |
| hits | 16/30 | 19/30 |
| hit_rate@4 | 0.533333333 | 0.633333333 |
| MRR@4 | 0.347222222 | 0.433333333 |

With n = 30 a hit rate carries a 95% interval of roughly +-17 percentage points; it is reported and not used to move the pass line.

## Per-question ranks

| Question | Baseline gold rank | Winner gold rank | Baseline | Winner | Baseline display rank | Winner display rank |
| --- | --- | --- | --- | --- | --- | --- |
| F01 | 1 | 1 | HIT | HIT | 1 | 1 |
| F02 | 2 | 1 | HIT | HIT | 2 | 1 |
| F03 | 1 | 2 | HIT | HIT | 1 | 2 |
| F04 | 1 | 1 | HIT | HIT | 1 | 1 |
| F05 | 2 | 2 | HIT | HIT | 2 | 2 |
| F06 | 2 | 1 | HIT | HIT | 2 | 1 |
| F07 | - | - | MISS | MISS | - | - |
| F08 | - | - | MISS | MISS | - | 17 |
| F09 | 3 | 4 | HIT | HIT | 3 | 4 |
| F10 | 1 | 1 | HIT | HIT | 1 | 1 |
| F11 | 1 | 1 | HIT | HIT | 1 | 1 |
| F12 | - | - | MISS | MISS | - | - |
| F13 | - | - | MISS | MISS | - | - |
| F14 | - | 4 | MISS | HIT | 7 | 4 |
| F15 | - | - | MISS | MISS | - | 15 |
| F16 | 4 | 1 | HIT | HIT | 4 | 1 |
| F17 | - | 4 | MISS | HIT | 16 | 4 |
| F18 | 4 | 2 | HIT | HIT | 4 | 2 |
| F19 | - | - | MISS | MISS | - | - |
| F20 | 2 | 2 | HIT | HIT | 2 | 2 |
| F21 | - | - | MISS | MISS | - | - |
| F22 | - | - | MISS | MISS | - | - |
| F23 | - | - | MISS | MISS | - | - |
| F24 | - | 4 | MISS | HIT | 12 | 4 |
| F25 | - | - | MISS | MISS | 20 | - |
| F26 | 4 | 2 | HIT | HIT | 4 | 2 |
| F27 | - | - | MISS | MISS | 16 | 6 |
| F28 | 1 | 1 | HIT | HIT | 1 | 1 |
| F29 | 3 | 2 | HIT | HIT | 3 | 2 |
| F30 | 1 | 1 | HIT | HIT | 1 | 1 |

## Questions gained and lost against the baseline

Winner gains (winner HIT, baseline MISS): F14, F17, F24

Winner loses (winner MISS, baseline HIT): none

Baseline gains (baseline HIT, winner MISS): none

Baseline loses (baseline MISS, winner HIT): F14, F17, F24

## Fresh-versus-seen differences (computed from the files)

fresh set: n=30 median=33.5 min=20 max=420 chapters(1..5)=6/9/0/6/9
seen Q01-Q16: n=16 median=101.5 min=45 max=844 chapters(1..5)=7/4/2/2/1
seen H01-H30: n=30 median=74.0 min=28 max=458 chapters(1..5)=6/6/6/6/6
seen 46 together: n=46 median=93.0 min=28 max=844 chapters(1..5)=13/10/8/8/7

The pass line stays 23 of 30; it is not adjusted for these differences.

## Outcome table row

row3: nothing reaches 23 of 30 (winner and baseline both below 23)

## How to regenerate

The scored run (once; refuses when step5.outcome.json exists):

```sh
python3 -B lab-01-document-assistant/candidates/run_step5.py --baseline-model-dir DIR --out NEWDIR
```

The model-free check (writes nothing):

```sh
python3 -B lab-01-document-assistant/candidates/run_step5.py --offline --check --out lab-01-document-assistant/candidates/output/step5
```
