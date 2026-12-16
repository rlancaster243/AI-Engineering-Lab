# dsh session log — WP-1 (Lab 01)

Source: session files under `~/.dsh/sessions`, decoded with the zstd decoder on the box. Dates are 2026-12-15 CT.
Every session ran on the shared box, from `dsh headless --approval-policy never`, with no `--patch` and no `--from-default-profile`. The model and effort columns are read from each session's own request header.
Tokens: "miss" is the session's summed `inputTokens` (assumed to be the cache-miss input), "hit" is `cacheReadTokens`, "out" is `outputTokens`. USD is **UNKNOWN** (no billing record was read). The "INFERRED USD" column is an estimate at the peak rate: $0.30 per 1M miss, $0.006 per 1M hit, $1.20 per 1M out.
Web-search helper calls (deepseek-v4-flash): none in any session below (column "web helper calls" counts web_search / web_fetch tool calls).
Review sessions ran from isolated `/tmp/lab01-wp1-*` directories; no tool call in any of them referenced a `/workspace` path. Worker and fix sessions ran in their own worktrees; their only `/workspace` references are paths inside their own worktree (and the `.inputs/` staging folder of that worktree).

Session roles
- `tmp:lab01-wp1-review-1`: integrator review of an early head (805c44b, pre-swarm, BRAIN-free); NOT CLEAN, 1 MAJOR, fixed.
- `tmp:lab01-wp1-review-2`: integrator review that was aborted when the run was interrupted; no verdict was produced and it is not counted as a pass.
- `ai-eng-lab-wp1-w01`..`w06`: the worker sessions, in order of start; w01 and w06 have additional fix sessions (w01 three, w06 one).
- `tmp:lab01-wp1-wreview-wNN`, `wreview2-wNN`: per-worker-branch reviews and re-reviews.
- `tmp:lab01-wp1-review-3`, `review-4`: reviews of the integrated head. review-3 CLEAN (MINOR/NIT). review-4 NOT CLEAN on 1 MAJOR (the RT-1 session-log placeholder; this file is the fix) plus MINOR/NIT.
- A final review of the last head runs after this file is committed; it is listed in the PR body and the final report, not here.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp1-review-1 | dded84d3 | deepseek-flash / high | 30 | 291 | 75,559 | 2,111,104 | 66,795 | $0.1155 | 43 | 0 | 0 |
| tmp:lab01-wp1-review-2 | d0749f52 | deepseek-flash / high | 17 | 216 | 94,514 | 1,181,440 | 44,842 | $0.0893 | 40 | 0 | 0 |
| tmp:lab01-wp1-review-3 | a84a1351 | deepseek-flash / high | 32 | 256 | 110,572 | 2,884,608 | 55,351 | $0.1169 | 39 | 0 | 0 |
| tmp:lab01-wp1-review-4 | 0ffabb47 | deepseek-flash / high | 20 | 329 | 113,309 | 2,007,296 | 79,604 | $0.1416 | 59 | 0 | 0 |
| tmp:lab01-wp1-wreview-w01 | b1c8caef | deepseek-flash / high | 16 | 192 | 27,933 | 662,144 | 39,527 | $0.0598 | 25 | 0 | 0 |
| tmp:lab01-wp1-wreview-w02 | 65ff00b5 | deepseek-flash / high | 11 | 265 | 42,657 | 497,024 | 62,906 | $0.0913 | 21 | 0 | 0 |
| tmp:lab01-wp1-wreview-w03 | 89732778 | deepseek-flash / high | 33 | 270 | 49,486 | 1,612,672 | 56,511 | $0.0923 | 32 | 0 | 0 |
| tmp:lab01-wp1-wreview-w04 | d21ed8ed | deepseek-flash / high | 9 | 150 | 50,723 | 342,400 | 34,096 | $0.0582 | 15 | 0 | 0 |
| tmp:lab01-wp1-wreview-w05 | e8d833b2 | deepseek-flash / high | 10 | 197 | 42,385 | 434,560 | 45,798 | $0.0703 | 16 | 0 | 0 |
| tmp:lab01-wp1-wreview-w06 | b6ffdb10 | deepseek-flash / high | 6 | 127 | 26,850 | 80,128 | 27,773 | $0.0419 | 12 | 0 | 0 |
| tmp:lab01-wp1-wreview2-w01 | fd2f3275 | deepseek-flash / high | 15 | 156 | 37,029 | 684,800 | 35,497 | $0.0578 | 24 | 0 | 0 |
| tmp:lab01-wp1-wreview2-w06 | be37ddae | deepseek-flash / high | 7 | 136 | 28,088 | 201,216 | 35,596 | $0.0523 | 13 | 0 | 0 |
| ai-eng-lab-wp1-w01 | 2eeeedc3 | deepseek-flash / high | 26 | 150 | 29,500 | 1,189,888 | 39,033 | $0.0628 | 35 | 7 | 0 |
| ai-eng-lab-wp1-w01 | 4e194288 | deepseek-flash / high | 14 | 102 | 13,886 | 370,048 | 28,132 | $0.0401 | 27 | 6 | 0 |
| ai-eng-lab-wp1-w01 | db7ddc87 | deepseek-flash / high | 12 | 51 | 17,950 | 257,664 | 12,799 | $0.0223 | 20 | 5 | 0 |
| ai-eng-lab-wp1-w01 | f0d464df | deepseek-flash / high | 17 | 105 | 31,431 | 563,328 | 26,415 | $0.0445 | 26 | 1 | 0 |
| ai-eng-lab-wp1-w02 | df5698b9 | deepseek-flash / high | 15 | 107 | 29,254 | 528,256 | 25,204 | $0.0422 | 23 | 1 | 0 |
| ai-eng-lab-wp1-w03 | 2a365987 | deepseek-flash / high | 22 | 150 | 35,668 | 781,184 | 33,175 | $0.0552 | 39 | 0 | 0 |
| ai-eng-lab-wp1-w04 | 57b8cc96 | deepseek-flash / high | 14 | 115 | 40,042 | 631,936 | 27,433 | $0.0487 | 25 | 0 | 0 |
| ai-eng-lab-wp1-w05 | c53b6e9a | deepseek-flash / high | 14 | 162 | 45,831 | 801,280 | 35,313 | $0.0609 | 30 | 0 | 0 |
| ai-eng-lab-wp1-w06 | 5d160af8 | deepseek-flash / high | 10 | 45 | 26,838 | 242,688 | 11,158 | $0.0229 | 22 | 17 | 0 |
| ai-eng-lab-wp1-w06 | cdda91c6 | deepseek-flash / high | 15 | 105 | 24,982 | 412,800 | 23,538 | $0.0382 | 22 | 3 | 0 |
| TOTAL (22 sessions) | | | 365 | | 994,487 | 18,478,464 | 846,496 | $1.4250 | | | |


## Review verdicts (session id prefix -> verdict)
| Review | Target | Verdict | Findings |
|---|---|---|---|
| review-1 dded84d3 | integrator head 805c44b (pre-swarm) | NOT CLEAN | 1 MAJOR (Q13 second valid answer), 3 MINOR, 2 NIT; fixed |
| review-2 d0749f52 | integrator head | aborted, no verdict | - |
| wreview-w01 b1c8caef | w01 branch | CLEAN | 5 MINOR, 2 NIT |
| wreview-w02 65ff00b5 | w02 branch | CLEAN | 7 MINOR, 1 NIT (inaccurate quotes and search lists in audit prose; not fixed) |
| wreview-w03 89732778 | w03 branch | CLEAN | 2 MINOR, 1 NIT (not fixed) |
| wreview-w04 d21ed8ed | w04 branch | CLEAN | 3 NIT (not fixed) |
| wreview-w05 e8d833b2 | w05 branch | CLEAN | 1 MINOR, 2 NIT (not fixed) |
| wreview-w06 b6ffdb10 | w06 branch | NOT CLEAN | 1 MAJOR (audit misread a1-record line 15), fixed by w06 |
| wreview2-w01 fd2f3275 | w01 after fix | CLEAN | 3 MINOR, 3 NIT; fixed in later rounds |
| wreview2-w06 be37ddae | w06 after fix | CLEAN | 4 NIT (not fixed) |
| review-3 (integrated head 7bf142d) | integrated | CLEAN | 5 MINOR, 2 NIT; mostly fixed |
| review-4 (integrated head b15609b) | integrated | NOT CLEAN | 1 MAJOR (this log was a placeholder), 5 MINOR, 1 NIT; fixed |
| review-5 (integrated head 24e52f0) | integrated | CLEAN | 3 MINOR, 3 NIT; doc fixes applied |


## Rework round 1 (after the gate verdict REWORK on PR #1 @ 27cf4f2)
Same source, method and caveats as above. Sessions below were started after the first push, except review-5 (head 24e52f0) and review-6 (the pushed head 27cf4f2, CLEAN), which were missing from the table above (review-5 only had a verdict row, no session row). Worker sessions ran in their own worktrees (w01 continued its branch; w07, w08, w09 are new); w01's tool arguments name /workspace paths only inside its own worktree, plus one placeholder string ('ai-wt-tmp-placeholder', not a real path, apparently from README text); w07-w09 referenced none.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp1-review-6 | ab66b202 | deepseek-flash / high | 43 | 383 | 124,102 | 5,218,944 | 92,872 | $0.1800 | 58 | 0 | 0 |
| ai-eng-lab-wp1-w01 | f52aff41 | deepseek-flash / high | 18 | 116 | 23,193 | 699,520 | 31,650 | $0.0491 | 21 | 8 | 0 |
| ai-eng-lab-wp1-w07 | d0d037c3 | deepseek-flash / high | 16 | 127 | 25,385 | 544,384 | 29,640 | $0.0464 | 26 | 0 | 0 |
| ai-eng-lab-wp1-w08 | 91d3ed8c | deepseek-flash / high | 14 | 97 | 19,853 | 400,896 | 22,758 | $0.0357 | 24 | 0 | 0 |
| ai-eng-lab-wp1-w09 | 37f9e747 | deepseek-flash / high | 14 | 101 | 29,323 | 500,736 | 24,311 | $0.0410 | 22 | 0 | 0 |
| tmp:lab01-wp1-review-7 | e4aa2e87 | deepseek-flash / high | 50 | 260 | 124,492 | 4,627,968 | 57,367 | $0.1340 | 58 | 0 | 0 |
| tmp:lab01-wp1-review-5 (late addition) | 24d2e6f4 | deepseek-flash / high | 16 | 248 | 102,499 | 1,277,312 | 62,779 | $0.1137 | 43 | 0 | 0 |
| ai-eng-lab-wp1-w01 (fix round) | 1c5ee7c2 | deepseek-flash / high | 10 | 54 | 18,072 | 233,216 | 14,577 | $0.0243 | 17 | 10 | 0 |
| tmp:lab01-wp1-review-8 | 5fe16082 | deepseek-flash / high | 51 | 380 | 128,608 | 6,484,224 | 86,357 | $0.1811 | 105 | 0 | 0 |
| tmp:lab01-wp1-review-9 | 1b776c32 | deepseek-flash / high | 53 | 416 | 137,911 | 7,041,408 | 101,530 | $0.2055 | 94 | 0 | 0 |
| tmp:lab01-wp1-review-10 (added in WP-2: it was the last WP-1 review and was missing from this table) | e3d28dfe | deepseek-flash / high | 56 | 373 | 127,547 | 6,946,176 | 87,222 | $0.1846 | 77 | 0 | 0 |
| DELTA (11 sessions) | | | 341 | | 860,985 | 33,974,784 | 611,063 | $1.1954 | | | |

Cumulative with the first table: 33 sessions, INFERRED USD $2.6204. (Corrected in WP-2: an earlier revision of this line said $1.0109 / $2.4359, which was a rounding error of $0.0001 in the sum; the exact sums are $1.0108 for the ten rows then listed and $2.4358 cumulative.) USD is still UNKNOWN (no billing record was read).

Rework review verdicts
| Review | Target | Verdict | Findings |
|---|---|---|---|
| review-6 ab66b202 | pushed head 27cf4f2 | CLEAN | no BLOCKER or MAJOR (the gate nevertheless issued REWORK: it found Q17, Q19, Q20 answered later in the book, which this review, limited to chapters 1-5 for the absence checks, did not catch) |
| review-7 e4aa2e87 | rework head 559c24d | aborted, no report | the run was cut off by the integrator's own tool call being aborted; no final report exists and it is not counted as a pass. The session file shows it was heading to a MAJOR on this log lacking the rework sessions, which is what this section fixes. |
| review-8 5fe16082 | rework head 39e1599 (with ci.yml) | CLEAN | 4 MINOR, 3 NIT, all fixed afterwards: this log (review-5 row, totals), RT-1 line on verdicts, harness raw-mode traceback on a non-object root and default-mode metadata checks (w01 fix round), backstop regexes for Q17/Q19/Q20, why_unanswerable wording, line-count note in the Q17 audit |
| review-9 1b776c32 | rework head 983e201 (after the fix round) | CLEAN | 1 MINOR, 3 NIT, all wording: RT-1 summary of the audits, 'only date form' in RT-1, 'no given name anywhere' in the Q19 and Q20 audits (fixed); the surname check only inspects the word before the surname (a documented limit, kept) |
| review-10 e3d28dfe | rework head 648577b (the head that was pushed and merged) | CLEAN | 1 MINOR, 2 NIT: the USD rounding above (fixed here), the Q17/Q20 audit line range 1668-2522 (should be 1668-2523) and clean_raw's lone-CR handling (both left open: the files were not changed by WP-2) |
| w01, w07, w08, w09 | worker branches | no separate per-worker review | covered by the review of the integrated head; the worker audits report 0 BLOCKER and 0 MAJOR themselves |

The reviews of the final head are listed in the PR body and the final report, not here (this file is committed before they run); review-8 and review-9 above are reviews of earlier heads.

## WP-2 (the chunker), branch deepseek/lab01-wp2
Same source, method and caveats as above. All sessions: model `deepseek-flash`, reasoningEffort `high`, provider `deepseek-official`, read from each session's request header; no `--patch`, no `--from-default-profile`; no web-helper calls (`deepseek-v4-flash`) in any session below. Worker sessions ran in their own worktrees; their tool arguments name /workspace only as their own worktree. Review pass 1 is the row tmp:lab01-wp2-review-1 (isolated /tmp copy). Review passes after pass 3 are listed in the PR body and the final report, not here, because this file is committed before they run. Review pass 1 verdict: CLEAN, 3 MINOR and 4 NIT, all fixed in fix round 2. Review pass 2 (head 2a321d3): CLEAN, 1 MINOR and 1 NIT, fixed in fix round 3. Review pass 3 (head d2319d4): CLEAN, 3 MINOR and 2 NIT: the DEV-9 and decisions-after-plan wording about PO-1, this log's sentence, two RT-2 headings/paths (all fixed in documentation) and the lone-surrogate limit (recorded in RT-2, not fixed).

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ai-eng-lab-wp2-w01 (chunker) | d8d1355e | deepseek-flash / high | 14 | 128 | 23,888 | 512,512 | 39,329 | $0.0574 | 21 | 0 | 0 |
| ai-eng-lab-wp2-w02 (tests) | 3af7fae1 | deepseek-flash / high | 12 | 207 | 50,215 | 374,912 | 62,374 | $0.0922 | 17 | 0 | 0 |
| ai-eng-lab-wp2-w03 (scanner) | 99b7b8ed | deepseek-flash / high | 10 | 106 | 11,587 | 289,408 | 31,935 | $0.0435 | 14 | 0 | 0 |
| ai-eng-lab-wp2-w02 (fix round 1) | fa57d7d2 | deepseek-flash / high | 9 | 65 | 29,638 | 312,704 | 18,069 | $0.0325 | 16 | 2 | 0 |
| ai-eng-lab-wp2-w03 (fix round 1) | 78b0f2ba | deepseek-flash / high | 4 | 9 | 14,914 | 53,504 | 2,149 | $0.0074 | 11 | 2 | 0 |
| tmp:lab01-wp2-review-1 | da978bdc | deepseek-flash / high | 31 | 368 | 125,363 | 3,704,704 | 92,536 | $0.1709 | 75 | 0 | 0 |
| ai-eng-lab-wp2-w01 (fix round 2) | 65ee176e | deepseek-flash / high | 5 | 21 | 10,327 | 69,504 | 5,690 | $0.0103 | 9 | 9 | 0 |
| ai-eng-lab-wp2-w02 (fix round 2) | 6a3b0112 | deepseek-flash / high | 6 | 47 | 28,183 | 168,448 | 13,916 | $0.0262 | 16 | 16 | 0 |
| ai-eng-lab-wp2-w03 (fix round 2) | db0cf2f5 | deepseek-flash / high | 6 | 17 | 15,992 | 105,856 | 4,576 | $0.0109 | 15 | 3 | 0 |
| tmp:lab01-wp2-review-2 | 6eb30356 | deepseek-flash / high | 23 | 267 | 99,925 | 1,967,616 | 66,590 | $0.1217 | 46 | 0 | 0 |
| ai-eng-lab-wp2-w03 (fix round 3) | 91d0c983 | deepseek-flash / high | 7 | 17 | 15,492 | 108,032 | 3,751 | $0.0098 | 12 | 0 | 0 |
| tmp:lab01-wp2-review-3 | 057c269d | deepseek-flash / high | 37 | 336 | 123,788 | 4,289,408 | 82,287 | $0.1616 | 60 | 0 | 0 |
| WP-2 DELTA so far (12 sessions, through review pass 3) | | | 164 | | 549,312 | 11,956,608 | 423,202 | $0.7444 | | | |

Cumulative with the tables above: 45 sessions, INFERRED USD $3.3648. USD is UNKNOWN (no billing record was read).



## WP-3 (embedder + store), branch deepseek/lab01-wp3
Same source, method and caveats as above. All sessions: model `deepseek-flash`, reasoningEffort `high`, provider `deepseek-official`, read from each session's request header; no `--patch`, no `--from-default-profile`; no web-helper calls (`deepseek-v4-flash`) in any session below. The lock file `~/.dsh/profiles/headless/cordis.patch.yml` was checked at the start (sha256 `0dd7bf226cb573892189d4ef100c8ee96860a07d75fdafe67889fe9bbde0766d`, mode 444). Worker sessions ran in their own worktrees; the only /workspace paths in their tool arguments are their own worktree and the read-only model directory and Python of `/workspace/ai-eng-lab-models/` (checked by script: no other /workspace path). Review sessions run from isolated /tmp directories; review passes after review pass 1 are in the PR body and the final report.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|
| ai-eng-lab-wp3-w01 (embedder) | c0860f18 | deepseek-flash / high | 14 | 134 | 22,515 | 574,208 | 34,910 | $0.0521 | 27 | 0 |
| ai-eng-lab-wp3-w02 (store + ingest) | 4be34d79 | deepseek-flash / high | 16 | 238 | 29,779 | 974,848 | 75,098 | $0.1049 | 23 | 0 |
| ai-eng-lab-wp3-w03 (store scanner) | 51028168 | deepseek-flash / high | 13 | 239 | 42,503 | 868,352 | 69,564 | $0.1014 | 22 | 0 |
| ai-eng-lab-wp3-w04 (tests) | 0fb43f81 | deepseek-flash / high | 24 | 440 | 57,589 | 2,851,840 | 122,731 | $0.1817 | 41 | 0 |
| ai-eng-lab-wp3-w04 (fix round 1) | d5aaf809 | deepseek-flash / high | 18 | 90 | 55,334 | 871,424 | 17,195 | $0.0425 | 29 | 0 |
| tmp:lab01-wp3-review-1 | 0120ed03 | deepseek-flash / high | 50 | 420 | 227,861 | 9,318,656 | 94,217 | $0.2373 | 94 | 0 |
| ai-eng-lab-wp3-w02 (fix round 2, ABORTED) | f38aa6e3 | deepseek-flash / high | 6 | 18 | 15,434 | 60,416 | 2,172 | $0.0076 | 10 | 0 |
| ai-eng-lab-wp3-w04 (fix round 2, ABORTED) | 8ad1b450 | deepseek-flash / high | 4 | 18 | 8,862 | 37,888 | 1,181 | $0.0043 | 9 | 0 |
| ai-eng-lab-wp3-w02 (fix round 2) | 71b5670a | deepseek-flash / high | 20 | 115 | 52,269 | 1,130,752 | 30,534 | $0.0591 | 37 | 0 |
| ai-eng-lab-wp3-w04 (fix round 2) | 006636c4 | deepseek-flash / high | 30 | 268 | 82,217 | 3,042,816 | 65,423 | $0.1214 | 48 | 0 |
| tmp:lab01-wp3-review-2 | 5199486a | deepseek-flash / high | 45 | 472 | 190,631 | 8,435,072 | 100,669 | $0.2286 | 72 | 0 |
| ai-eng-lab-wp3-w02 (fix round 3) | fe7aec1b | deepseek-flash / high | 26 | 170 | 45,048 | 1,478,528 | 43,781 | $0.0749 | 38 | 0 |
| ai-eng-lab-wp3-w03 (fix round 3) | add87bfa | deepseek-flash / high | 14 | 69 | 30,270 | 489,600 | 16,910 | $0.0323 | 25 | 0 |
| ai-eng-lab-wp3-w04 (fix round 3) | 51e491a7 | deepseek-flash / high | 34 | 211 | 67,851 | 2,597,888 | 49,766 | $0.0957 | 42 | 0 |
| tmp:lab01-wp3-review-3 | 1e0540a7 | deepseek-flash / high | 85 | 518 | 159,593 | 13,192,320 | 103,516 | $0.2513 | 84 | 0 |
| ai-eng-lab-wp3-w02 (fix round 4) | 35705d5b | deepseek-flash / high | 18 | 89 | 59,414 | 960,256 | 22,724 | $0.0509 | 24 | 0 |
| ai-eng-lab-wp3-w04 (fix round 4) | 4a746a54 | deepseek-flash / high | 21 | 102 | 46,551 | 968,448 | 26,035 | $0.0510 | 36 | 0 |
| WP-3 DELTA so far (17 sessions: 4 workers, fix round 1, review pass 1, fix round 2 with two aborted starts, review pass 2, fix round 3, review pass 3, fix round 4; review pass 4 on the final head is in the PR body) | | | 438 | | 1,193,721 | 47,853,312 | 876,426 | $1.6969 | | |

Cumulative before WP-3: 46 sessions, INFERRED USD $3.5004 (WP-1 $2.6204 through its table, WP-2 $0.8800 including WP-2 review pass 4, which is in the PR #2 body and not in the WP-2 table above). Cumulative with this table: 63 sessions, INFERRED USD $5.1973 (the script flags the review-2 row with 2 /workspace strings in its tool arguments; they are literal grep patterns the reviewer searched for inside its own copy, not opened paths). The two ABORTED rows are fix-round-2 sessions the integrator started by mistake before the contract section they refer to was committed (a chained shell command continued after a failed step); both were killed about 16 seconds in, changed no file, and are counted here because they were billed work. Review pass 1 (head 97746e7): NOT CLEAN, 1 MAJOR, 7 MINOR, 3 NIT, all fixed in fix round 2 (see RT-3). Review pass 2 (head 616603c): NOT CLEAN, 1 MAJOR (write_store rollback could restore a half-deleted old store), 4 MINOR, 2 NIT, all fixed in fix round 3 (contract clarifications 18 to 21; w02, w03, w04). Review pass 3 (head b691e9a, session 1e0540a7): CLEAN (no BLOCKER or MAJOR), 4 MINOR, 3 NIT, all fixed in fix round 4 (contract clarifications 22 to 24; w02, w04). The run was interrupted at about 11:30 AM CT; the three fix-round-3 sessions (fix round 4 is two more) ran as background processes and finished with exit 0, so none was cut off or aborted. USD is UNKNOWN (no billing record was read).

## WP-4 (retriever + measurement), branch deepseek/lab01-wp4
Same source, method and caveats as above. All sessions: model `deepseek-flash`, reasoningEffort `high`, provider `deepseek-official`, read from each session's request header; no `--patch`, no `--from-default-profile`; no web-helper calls (`deepseek-v4-flash`) in any session below. The lock file `~/.dsh/profiles/headless/cordis.patch.yml` was checked at the start (sha256 `0dd7bf226cb573892189d4ef100c8ee96860a07d75fdafe67889fe9bbde0766d`, mode 444). Worker sessions ran in their own worktrees; the only /workspace paths in their tool arguments are their own worktree, the plan, and the read-only model directory and Python of `/workspace/ai-eng-lab-models/`. No worker ran the real-model measurement; the integrator ran it once. Review sessions run from isolated /tmp directories; review sessions appear in the table by their /tmp cwd; the /workspace reference counted for the review session is a regex in a read-only grep, not a path it opened.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp4-review-1 | 85dabbe8 | deepseek-flash / high | 35 | 442 | 171,367 | 6,049,920 | 105,405 | $0.2142 | 68 | 0 |
| tmp:lab01-wp4-review-2 | 9346ec42 | deepseek-flash / high | 57 | 532 | 137,696 | 8,474,496 | 104,393 | $0.2174 | 72 | 0 |
| tmp:lab01-wp4-review-3 | c8152ffb | deepseek-flash / high | 60 | 578 | 210,147 | 11,657,984 | 102,159 | $0.2556 | 89 | 0 |
| ai-eng-lab-wp4-w01 | c21a4fa9 | deepseek-flash / high | 25 | 179 | 37,511 | 1,225,600 | 52,513 | $0.0816 | 30 | 0 |
| ai-eng-lab-wp4-w02 | b7b87182 | deepseek-flash / high | 21 | 297 | 53,833 | 2,065,152 | 94,349 | $0.1418 | 28 | 0 |
| ai-eng-lab-wp4-w03 | 4a098c3f | deepseek-flash / high | 18 | 73 | 43,482 | 772,992 | 16,233 | $0.0372 | 25 | 0 |
| ai-eng-lab-wp4-w03 | 9c0aeb2c | deepseek-flash / high | 22 | 156 | 48,677 | 1,269,504 | 40,807 | $0.0712 | 34 | 0 |
| ai-eng-lab-wp4-w03 | fe53949f | deepseek-flash / high | 23 | 268 | 35,299 | 1,605,632 | 91,855 | $0.1304 | 30 | 0 |
| ai-eng-lab-wp4-w04 | 6ae4f3f6 | deepseek-flash / high | 36 | 509 | 56,376 | 4,480,768 | 155,680 | $0.2306 | 53 | 0 |
| ai-eng-lab-wp4-w04 | ae9f1adc | deepseek-flash / high | 39 | 257 | 105,229 | 3,946,752 | 64,185 | $0.1323 | 47 | 0 |
| ai-eng-lab-wp4-w04 | b1312c91 | deepseek-flash / high | 19 | 113 | 65,178 | 1,020,160 | 26,653 | $0.0577 | 27 | 0 |
| WP-4 DELTA (11 sessions logged up to the last commit of this file; sessions started after it are in the PR body) | | | 355 | | 964,795 | 42,568,960 | 854,232 | $1.5699 | | |

Cumulative before WP-4: 64 sessions, INFERRED USD $5.3788 (= 63 sessions and $5.1973 in the WP-3 table above, plus WP-3 review pass 4, one session of $0.1815 that is in the PR #3 body and not in the WP-3 table). Cumulative with this table: 75 sessions, INFERRED USD $6.9487.


# dsh session log — WP-4b (Lab 01)

Same method as the WP-1 to WP-4 tables above: session files under `~/.dsh/sessions`, decoded on the box; dates 2026-12-15 CT; every session ran from `dsh headless --approval-policy never` with no `--patch` and no `--from-default-profile`; model and effort from each session's own request header (all deepseek-flash / high). USD is **UNKNOWN**; the INFERRED column uses $0.30 per 1M miss, $0.006 per 1M hit, $1.20 per 1M out. "/workspace refs in tool args" counts absolute /workspace paths in tool arguments: the writers and auditors (tmp:lab01-wp4b-ho/*) and reviewers (tmp:*) have none; the worker rows refer to their own worktree paths only. No web helper calls. No session was cut off (none ABORTED).

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp4b-ho/a01 | b6294c21 | deepseek-flash / high | 9 | 41 | 24,201 | 209,408 | 9,957 | $0.0205 | 12 | 0 | 0 |
| tmp:lab01-wp4b-ho/a02 | 9eadb1d5 | deepseek-flash / high | 15 | 107 | 21,076 | 439,040 | 26,444 | $0.0407 | 17 | 0 | 0 |
| tmp:lab01-wp4b-ho/a03 | b855826c | deepseek-flash / high | 13 | 44 | 27,933 | 275,072 | 10,092 | $0.0221 | 16 | 0 | 0 |
| tmp:lab01-wp4b-ho/a04 | 56768c3c | deepseek-flash / high | 12 | 122 | 14,026 | 258,560 | 30,097 | $0.0419 | 13 | 0 | 0 |
| tmp:lab01-wp4b-ho/a05 | 3348a642 | deepseek-flash / high | 8 | 39 | 10,764 | 107,648 | 9,150 | $0.0149 | 11 | 0 | 0 |
| tmp:lab01-wp4b-ho/w01 | 50cfd146 | deepseek-flash / high | 15 | 57 | 11,270 | 263,040 | 13,701 | $0.0214 | 14 | 0 | 0 |
| tmp:lab01-wp4b-ho/w02 | 5171019f | deepseek-flash / high | 8 | 29 | 9,116 | 105,600 | 6,362 | $0.0110 | 9 | 0 | 0 |
| tmp:lab01-wp4b-ho/w03 | fbf1b569 | deepseek-flash / high | 12 | 64 | 11,012 | 200,960 | 15,836 | $0.0235 | 14 | 0 | 0 |
| tmp:lab01-wp4b-ho/w04 | c1cfa527 | deepseek-flash / high | 10 | 55 | 11,555 | 175,744 | 13,306 | $0.0205 | 12 | 0 | 0 |
| tmp:lab01-wp4b-ho/w05 | 9ddd73b6 | deepseek-flash / high | 8 | 46 | 9,168 | 116,608 | 11,137 | $0.0168 | 13 | 0 | 0 |
| tmp:lab01-wp4b-review-1 | 4db856c8 | deepseek-flash / high | 61 | 432 | 185,808 | 9,598,208 | 98,273 | $0.2313 | 82 | 0 | 0 |
| tmp:lab01-wp4b-review-2 | 51c41835 | deepseek-flash / high | 50 | 458 | 163,852 | 7,767,552 | 97,686 | $0.2130 | 77 | 0 | 0 |
| ai-eng-lab-wp4b-w11 | 5110726c | deepseek-flash / high | 19 | 164 | 18,527 | 754,944 | 44,580 | $0.0636 | 22 | 9 | 0 |
| ai-eng-lab-wp4b-w12 | 83e5a674 | deepseek-flash / high | 9 | 55 | 35,154 | 277,504 | 12,723 | $0.0275 | 19 | 0 | 0 |
| ai-eng-lab-wp4b-w13 | 917ae699 | deepseek-flash / high | 13 | 139 | 45,066 | 774,656 | 47,060 | $0.0746 | 21 | 12 | 0 |
| ai-eng-lab-wp4b-w14 | 3b09c585 | deepseek-flash / high | 26 | 542 | 81,616 | 3,953,408 | 168,231 | $0.2501 | 44 | 19 | 0 |
| ai-eng-lab-wp4b-w14 | 99be86a5 | deepseek-flash / high | 26 | 160 | 78,404 | 1,935,744 | 35,766 | $0.0781 | 38 | 2 | 0 |
| ai-eng-lab-wp4b-w15 | 00703921 | deepseek-flash / high | 25 | 319 | 122,761 | 2,733,056 | 58,669 | $0.1236 | 36 | 8 | 0 |
| ai-eng-lab-wp4b-w15 | 1bf26239 | deepseek-flash / high | 53 | 306 | 114,050 | 5,831,296 | 60,689 | $0.1420 | 77 | 5 | 0 |
| ai-eng-lab-wp4b-w15 | dedf71c3 | deepseek-flash / high | 37 | 664 | 111,263 | 6,729,472 | 199,909 | $0.3136 | 55 | 3 | 0 |
| ai-eng-lab-wp4b-w16 | b3dcc5fb | deepseek-flash / high | 7 | 77 | 48,837 | 240,512 | 16,677 | $0.0361 | 20 | 19 | 0 |
| WP-4b DELTA (21 sessions logged up to the last commit of this file; the later review sessions are in the PR body) | | | 436 | | 1,155,459 | 42,748,032 | 986,345 | $1.7867 | | | |

Cumulative before WP-4b: 76 sessions, INFERRED USD $7.1242 (= 75 sessions and $6.9487 in the tables above, plus WP-4 review pass 4, one session of $0.1755 that is in the PR #4 body and not in the WP-4 table). Cumulative with this table: 97 sessions, INFERRED USD $8.9109.

## WP-4c steps 1 and 2 (fresh set and pre-registration), branch deepseek/lab01-wp4c

Sessions logged here: the 12 question sessions (6 writers, 6 auditors, isolated directories under /tmp/lab01-wp4c-ho), the three code workers (w11 verifier, w12 isolation audit with one fix session, w13 exporter). All on deepseek-flash, reasoningEffort high (request header), no web helper call. The review sessions are in the PR #6 body. USD is INFERRED at 0.30/M miss, 0.006/M hit, 1.20/M out; real USD is UNKNOWN.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp4c-ho/a01 | f7ea23ae | deepseek-flash / high | 12 | 98 | 14,047 | 263,552 | 25,013 | $0.0358 | 15 | 0 | 0 |
| tmp:lab01-wp4c-ho/a02 | e9e49159 | deepseek-flash / high | 8 | 33 | 10,557 | 105,600 | 7,282 | $0.0125 | 9 | 0 | 0 |
| tmp:lab01-wp4c-ho/a03 | 28372f66 | deepseek-flash / high | 10 | 51 | 9,773 | 146,944 | 12,838 | $0.0192 | 13 | 0 | 0 |
| tmp:lab01-wp4c-ho/a04 | 5826817d | deepseek-flash / high | 7 | 65 | 22,323 | 158,464 | 16,914 | $0.0279 | 12 | 0 | 0 |
| tmp:lab01-wp4c-ho/a05 | ae9f7152 | deepseek-flash / high | 9 | 62 | 15,173 | 146,432 | 15,677 | $0.0242 | 14 | 0 | 0 |
| tmp:lab01-wp4c-ho/a06 | 369da30e | deepseek-flash / high | 10 | 40 | 11,140 | 144,128 | 9,304 | $0.0154 | 11 | 0 | 0 |
| tmp:lab01-wp4c-ho/w01 | 5ee1e6ee | deepseek-flash / high | 13 | 47 | 10,400 | 182,016 | 10,898 | $0.0173 | 13 | 0 | 0 |
| tmp:lab01-wp4c-ho/w02 | c3f3aacc | deepseek-flash / high | 10 | 80 | 10,454 | 178,560 | 19,771 | $0.0279 | 9 | 0 | 0 |
| tmp:lab01-wp4c-ho/w03 | e222cf85 | deepseek-flash / high | 11 | 46 | 10,126 | 151,424 | 10,018 | $0.0160 | 10 | 0 | 0 |
| tmp:lab01-wp4c-ho/w04 | 79d34c88 | deepseek-flash / high | 11 | 80 | 9,451 | 205,696 | 19,991 | $0.0281 | 17 | 0 | 0 |
| tmp:lab01-wp4c-ho/w05 | 3d3a0086 | deepseek-flash / high | 10 | 45 | 9,618 | 145,536 | 11,188 | $0.0172 | 13 | 0 | 0 |
| tmp:lab01-wp4c-ho/w06 | 9e89049a | deepseek-flash / high | 11 | 47 | 9,387 | 157,056 | 10,880 | $0.0168 | 13 | 0 | 0 |
| ai-eng-lab-wp4c-w11 | 0883282f | deepseek-flash / high | 31 | 227 | 48,651 | 2,049,536 | 64,816 | $0.1047 | 46 | 20 | 0 |
| ai-eng-lab-wp4c-w12 | 1060c268 | deepseek-flash / high | 16 | 123 | 40,301 | 775,424 | 32,200 | $0.0554 | 23 | 16 | 0 |
| ai-eng-lab-wp4c-w12 | ba87933b | deepseek-flash / high | 15 | 369 | 18,766 | 969,728 | 103,960 | $0.1362 | 24 | 1 | 0 |
| ai-eng-lab-wp4c-w13 | 13180059 | deepseek-flash / high | 14 | 152 | 18,284 | 460,416 | 43,617 | $0.0606 | 24 | 27 | 0 |
| WP-4c DELTA (16 sessions logged up to the last commit of this file; the review sessions are in the PR body) | | | 198 | | 268,451 | 6,240,512 | 414,367 | $0.6152 | | | |

Cumulative before WP-4c: 101 sessions, INFERRED USD $9.7537 (all earlier tables plus the WP-4b review sessions in the PR #5 body). Cumulative with this table: 117 sessions, INFERRED USD $10.3689.

## WP-4c steps 4 and 5 (tools w21 to w25 and review passes 1 and 2 of the tools; later review passes are in the PR body)

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp4c45-rev-A | 115c2893 | deepseek-flash / high | 45 | 373 | 167,164 | 6,173,952 | 85,539 | $0.1898 | 62 | 0 | 0 |
| tmp:lab01-wp4c45-rev-A | 28e47e5e | deepseek-flash / high | 4 | 5 | 14,959 | 26,752 | 896 | $0.0057 | 8 | 0 | 0 |
| tmp:lab01-wp4c45-rev-A | e623c969 | deepseek-flash / high | 36 | 304 | 178,047 | 5,543,296 | 70,020 | $0.1707 | 65 | 0 | 0 |
| tmp:lab01-wp4c45-rev-B | 09089d50 | deepseek-flash / high | 31 | 353 | 135,641 | 4,226,432 | 83,381 | $0.1661 | 53 | 0 | 0 |
| tmp:lab01-wp4c45-rev-B | ddb32925 | deepseek-flash / high | 72 | 363 | 178,589 | 10,521,344 | 79,225 | $0.2118 | 71 | 0 | 0 |
| ai-eng-lab-wp4c-w21 | 8c8b2057 | deepseek-flash / high | 16 | 133 | 41,891 | 949,376 | 41,874 | $0.0685 | 22 | 0 | 0 |
| ai-eng-lab-wp4c-w22 | edbd8b11 | deepseek-flash / high | 30 | 512 | 118,682 | 5,438,848 | 154,538 | $0.2537 | 47 | 30 | 0 |
| ai-eng-lab-wp4c-w23 | fd2942a5 | deepseek-flash / high | 25 | 390 | 104,840 | 3,643,648 | 123,390 | $0.2014 | 37 | 0 | 0 |
| ai-eng-lab-wp4c-w24 | 72299849 | deepseek-flash / high | 62 | 334 | 119,699 | 7,722,752 | 77,949 | $0.1758 | 71 | 4 | 0 |
| ai-eng-lab-wp4c-w25 | 08ff6e31 | deepseek-flash / high | 45 | 181 | 90,361 | 4,304,512 | 36,710 | $0.0970 | 52 | 48 | 0 |
| WP-4c steps 4-5 DELTA (10 sessions; one reviewer A session was killed and relaunched, both counted) | | | 366 | | 1,149,873 | 48,550,912 | 753,522 | $1.5405 | | | |

Cumulative with this table: 127 sessions, INFERRED USD $11.9094 (USD is UNKNOWN; rates $0.30/M miss, $0.006/M hit, $1.20/M out). The scored runs and regenerate commands use no model API.

## WP-2b (pre-registration reviews, steps 1 and 2; step 3 implementation reviews, PR #7), branch deepseek/lab01-wp2b
The first six sessions reviewed the pre-registration: reviewer A passes 1 and 2, and reviewer B passes 1 and 2, including two short restarts (2d8fcb30, b823e751). The last four reviewed the step 3 implementation and results: step-3 review pass 1 (s3A: NOT CLEAN, 1 MAJOR, fixed in `49dd235`; s3B: CLEAN) and step-3 review pass 2 (s3A2 and s3B2: both CLEAN). The build, re-chunk, scored run and offline checks used no dsh session. DEV-34, DEV-35 and the session-log commits used no dsh session.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp2b-rev-A | 38901f57 | deepseek-flash / high | 21 | 307 | 70,705 | 1,561,088 | 72,971 | $0.1181 | 34 | 0 | 0 |
| tmp:lab01-wp2b-rev-A | 2d8fcb30 | deepseek-flash / high | 3 | 3 | 1,425 | 14,720 | 459 | $0.0011 | 5 | 0 | 0 |
| tmp:lab01-wp2b-rev-A | 5cfbbd00 | deepseek-flash / high | 15 | 191 | 85,568 | 814,848 | 47,102 | $0.0871 | 26 | 0 | 0 |
| tmp:lab01-wp2b-rev-B | 3f997425 | deepseek-flash / high | 26 | 354 | 94,257 | 1,934,464 | 80,997 | $0.1371 | 38 | 0 | 0 |
| tmp:lab01-wp2b-rev-B | b823e751 | deepseek-flash / high | 3 | 2 | 1,599 | 14,592 | 295 | $0.0009 | 4 | 0 | 0 |
| tmp:lab01-wp2b-rev-B | 402423f7 | deepseek-flash / high | 24 | 322 | 81,811 | 2,054,528 | 74,274 | $0.1260 | 35 | 0 | 0 |
| tmp:lab01-wp2b-rev-s3A | 394f4e71 | deepseek-flash / high | 21 | 206 | 101,638 | 1,715,968 | 43,660 | $0.0932 | 36 | 0 | 0 |
| tmp:lab01-wp2b-rev-s3B | 7e2ad30f | deepseek-flash / high | 28 | 263 | 79,594 | 2,059,648 | 63,790 | $0.1128 | 42 | 0 | 0 |
| tmp:lab01-wp2b-rev-s3A2 | 0bab8394 | deepseek-flash / high | 25 | 165 | 114,742 | 2,289,152 | 35,028 | $0.0902 | 47 | 0 | 0 |
| tmp:lab01-wp2b-rev-s3B2 | 8a92a273 | deepseek-flash / high | 24 | 197 | 73,712 | 1,539,968 | 50,967 | $0.0925 | 39 | 0 | 0 |
| WP-2b DELTA (10 sessions: 6 pre-registration reviews, INFERRED $0.4703; 4 step-3 reviews, INFERRED $0.3887) | | | 190 | | 705,051 | 13,998,976 | 469,543 | $0.8590 | | | |

Cumulative with this table: 137 sessions, INFERRED USD $12.7684 (USD is UNKNOWN; rates $0.30/M miss, $0.006/M hit, $1.20/M out). The re-chunk and the one scored run use no model API.

## WP-5 step 1 (generator design and pre-registration reviews, passes 1 to 3), branch deepseek/lab01-wp5
The six sessions are the two-reviewer dsh reviews of `wp5-preregistration.md`: reviewer A and reviewer B, passes 1, 2 and 3. Pass 1 was NOT CLEAN from both reviewers (A: 1 BLOCKER, 2 MAJOR; B: 1 BLOCKER, 2 MAJOR), fixed in `0924f19`. Pass 2 was CLEAN from both reviewers, with minors and nits only, which were fixed in `d92847f`. Pass 3 was CLEAN from both reviewers, with minors and nits only, left open. The doc writing, the fixes and this session-log commit used no dsh session. The `/workspace` references in the reviewers' tool arguments were to the plan file (`/workspace/ai-eng-lab/lab01-plan-from-muse.txt`) and the model folder (`/workspace/ai-eng-lab-models/wp5/`), which the review prompts allowed. The sessions ran via `node /home/box/.local/lib/node_modules/@deepseek-ai/dsh/lib/bin.js` (dsh 0.2.2-rc.5) while the launcher symlink `/home/box/.local/bin/dsh` was missing after the box restart; two earlier launches failed with exit 127 before any session started and are not counted.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp5-rev-A | d68a9804 | deepseek-flash / high | 23 | 211 | 124,874 | 1,799,680 | 54,853 | $0.1141 | 60 | 27 | 0 |
| tmp:lab01-wp5-rev-B | 8f529673 | deepseek-flash / high | 33 | 289 | 100,179 | 3,022,080 | 77,258 | $0.1409 | 62 | 25 | 0 |
| tmp:lab01-wp5-rev-A2 | f8a179e9 | deepseek-flash / high | 29 | 339 | 102,921 | 2,506,112 | 76,809 | $0.1381 | 64 | 33 | 0 |
| tmp:lab01-wp5-rev-B2 | 4abefbd0 | deepseek-flash / high | 29 | 433 | 114,662 | 3,035,648 | 109,842 | $0.1844 | 51 | 26 | 0 |
| tmp:lab01-wp5-rev-A3 | d93304eb | deepseek-flash / high | 21 | 264 | 110,500 | 1,576,832 | 67,202 | $0.1233 | 51 | 30 | 0 |
| tmp:lab01-wp5-rev-B3 | 3e5ba38d | deepseek-flash / high | 23 | 297 | 91,389 | 1,736,960 | 81,227 | $0.1353 | 55 | 20 | 0 |
| WP-5 DELTA (6 sessions: step 1 review passes 1 to 3) | | | 158 | | 644,525 | 13,677,312 | 467,191 | $0.8361 | | | |

Cumulative with this table: 143 sessions, INFERRED USD $13.6045 (USD is UNKNOWN; rates $0.30/M miss, $0.006/M hit, $1.20/M out). Before WP-5: 137 sessions, INFERRED USD $12.7684. The generator smoke test uses no model API.

## WP-5 step 2 (generator build, fixtures, can-fails, second judge, step-2 reviews), branch deepseek/lab01-wp5
Nine sessions. One is Deepseek's blind second judge for the grounding can-fail packets (`f8612a6d`, run in `/tmp/lab01-wp5-judge-1` holding only the committed Examiner packet; labels P1-P3 all UNGROUNDED). Eight are the two-reviewer dsh reviews of the step-2 diff: reviewer A (code) and reviewer B (rulings, facts, record), passes 1 to 4. Pass 1 was NOT CLEAN (A: 1 BLOCKER, 4 MAJOR; B: 2 BLOCKER, 2 MAJOR), fixed in `8f25882` and `ba12d84`. Passes 2, 3 and 4 were CLEAN from both reviewers (minors and nits only); pass-2 and pass-3 minors were fixed in `c7c4066` and `10f0404`, pass-4 nits in `6d7b9eb` (docs only). The driver, fixtures, runs (Q17-Q20 retrieval, neutral smoke, both can-fails) and this commit used no dsh session; the generator and the retriever run locally and use no model API. The `/workspace` references in the reviewers' tool arguments were to the plan file and the WP-5 model folder, which the prompts allowed, plus read-only version checks in the WP-5 venv (A2 imported `onnxruntime_genai` to print its version; B4 read the dist-info metadata); no reviewer ran the generator. Sessions ran through the restored launcher `/home/box/.local/bin/dsh` (0.2.2-rc.5); each was stopped by its own exit, no kill was needed.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp5-judge-1 | f8612a6d | deepseek-flash / high | 3 | 6 | 5,198 | 23,296 | 1,013 | $0.0029 | 2 | 0 | 0 |
| tmp:lab01-wp5s2-rev-A | 88807ba9 | deepseek-flash / high | 16 | 338 | 100,201 | 1,470,208 | 82,527 | $0.1379 | 35 | 5 | 0 |
| tmp:lab01-wp5s2-rev-B | c9f11b6c | deepseek-flash / high | 27 | 255 | 97,182 | 2,273,664 | 61,911 | $0.1171 | 54 | 4 | 0 |
| tmp:lab01-wp5s2-rev-A2 | 2c1adfca | deepseek-flash / high | 27 | 364 | 95,506 | 2,292,224 | 82,128 | $0.1410 | 44 | 4 | 0 |
| tmp:lab01-wp5s2-rev-B2 | 93afefc4 | deepseek-flash / high | 35 | 404 | 110,514 | 3,657,984 | 96,436 | $0.1708 | 56 | 6 | 0 |
| tmp:lab01-wp5s2-rev-A3 | c86f3d7e | deepseek-flash / high | 24 | 321 | 89,036 | 2,024,192 | 69,349 | $0.1221 | 43 | 5 | 0 |
| tmp:lab01-wp5s2-rev-B3 | e7d32b85 | deepseek-flash / high | 25 | 320 | 97,525 | 2,278,784 | 71,280 | $0.1285 | 44 | 7 | 0 |
| tmp:lab01-wp5s2-rev-A4 | 61cf89ee | deepseek-flash / high | 26 | 410 | 106,429 | 2,847,616 | 97,025 | $0.1654 | 47 | 9 | 0 |
| tmp:lab01-wp5s2-rev-B4 | 50f55a67 | deepseek-flash / high | 34 | 398 | 95,642 | 3,312,512 | 94,396 | $0.1618 | 54 | 11 | 0 |
| WP-5 step 2 DELTA (9 sessions: second judge INFERRED $0.0029; review pass 1 $0.2550, pass 2 $0.3118, pass 3 $0.2506, pass 4 $0.3272) | | | 217 | | 797,233 | 20,180,480 | 656,065 | $1.1475 | | | |

Cumulative with this table: 152 sessions, INFERRED USD $14.7520 (USD is UNKNOWN; rates $0.30/M miss, $0.006/M hit, $1.20/M out). Before WP-5 step 2: 143 sessions, INFERRED USD $13.6045.

## WP-5 step 3 (scored run, descriptive run, rerun, metrics, second judge, step-3 reviews), branch deepseek/lab01-wp5
The generator runs and the metrics use no dsh session (local model, no model API). One session is Deepseek's blind second judge for the Q01-Q16 packets (`48358efa`, run in `/tmp/lab01-wp5s3-judge-1` holding only the committed Examiner packet). Review rows are added as the review passes run. Sessions ran through `/home/box/.local/bin/dsh` (0.2.2-rc.5); each stopped by its own exit.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp5s3-judge-1 | 48358efa | deepseek-flash / high | 4 | 45 | 21,662 | 70,912 | 10,808 | $0.0199 | 3 | 0 | 0 |
| tmp:lab01-wp5s3-rev-A | 2704d786 | deepseek-flash / high | 34 | 316 | 130,021 | 3,945,344 | 71,235 | $0.1482 | 45 | 3 | 0 |
| tmp:lab01-wp5s3-rev-B | 3668fabd | deepseek-flash / high | 53 | 388 | 134,108 | 6,333,952 | 92,445 | $0.1892 | 97 | 7 | 0 |
| tmp:lab01-wp5s3-rev-A2 | 3c8946df | deepseek-flash / high | 25 | 201 | 102,451 | 2,074,880 | 43,772 | $0.0957 | 42 | 3 | 0 |
| tmp:lab01-wp5s3-rev-B2 | d7071643 | deepseek-flash / high | 57 | 429 | 155,204 | 8,089,728 | 98,395 | $0.2132 | 114 | 16 | 0 |
| tmp:lab01-wp5s3-rev-A3 | d536e021 | deepseek-flash / high | 27 | 297 | 101,163 | 2,461,440 | 72,475 | $0.1321 | 38 | 6 | 0 |
| tmp:lab01-wp5s3-rev-B3 | b8e0917b | deepseek-flash / high | 34 | 312 | 126,242 | 4,484,608 | 76,008 | $0.1560 | 50 | 5 | 0 |
| tmp:lab01-wp5s3-rev-A4 | 9cf25f34 | deepseek-flash / high | 29 | 317 | 133,721 | 3,746,048 | 70,368 | $0.1470 | 45 | 4 | 0 |
| tmp:lab01-wp5s3-rev-B4 | ab31be53 | deepseek-flash / high | 38 | 390 | 128,716 | 4,075,264 | 99,198 | $0.1821 | 75 | 9 | 0 |
| WP-5 step 3 DELTA (9 sessions: second judge INFERRED $0.0199; review pass 1 $0.3373, pass 2 $0.3089, pass 3 $0.2881, pass 4 $0.3291) | | | 301 | | 1,033,288 | 35,282,176 | 634,704 | $1.2833 | | | |

Cumulative with this table: 161 sessions, INFERRED USD $16.0353 (USD is UNKNOWN; rates $0.30/M miss, $0.006/M hit, $1.20/M out). Before WP-5 step 3: 152 sessions, INFERRED USD $14.7520. The reviewers' `/workspace` references were to the plan file and the WP-5 model folder, which the prompts allowed. Pass 1: A CLEAN, B NOT CLEAN (1 BLOCKER), fixed in `13f80e1`. Pass 2: both CLEAN. Pass 3 (after Examiner's labels and the two-judge result): both CLEAN, minors fixed in `d3938fa`. Pass 4: both CLEAN; their only minors were the pass-3 rows and commits not yet logged, added in the commit after `d3938fa`. No review session was killed; the two pass-2 sessions interrupted at about 7:22 AM CT ran to their own exit and their outputs were kept.

## WP-5 rulings (8:38 AM CT brief: DEV-45, PR #8), branch deepseek/lab01-wp5
Six sessions, the two-reviewer dsh reviews of the rulings work: reviewer A (consistency and facts) and reviewer B (diff and scope), passes 1 to 3. Pass 1 was NOT CLEAN (A: 1 MAJOR; B: 1 BLOCKER, 2 MAJOR), fixed in `3d919a9`. Passes 2 and 3 were CLEAN from both reviewers (minors and nits only); pass-2 fixes in `039e4ef`. The rulings commit, PR and CI checks used no dsh session. Sessions ran through `/home/box/.local/bin/dsh` (0.2.2-rc.5) from isolated `/tmp` dirs; each stopped by its own exit. The reviewers' `/workspace` references were to the plan file and the WP-5 model folder, which the prompts allowed.

| session label (cwd) | session id | model / effort (request header) | steps | runtime s | miss | hit | out | INFERRED USD | tool calls | /workspace refs in tool args | web helper calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tmp:lab01-wp5r-rev-A | 5e34814c | deepseek-flash / high | 19 | 173 | 79,049 | 1,186,432 | 35,126 | $0.0730 | 41 | 6 | 0 |
| tmp:lab01-wp5r-rev-B | b9d34d0a | deepseek-flash / high | 10 | 120 | 67,899 | 499,456 | 24,919 | $0.0533 | 26 | 7 | 0 |
| tmp:lab01-wp5r-rev-A2 | 0c04d335 | deepseek-flash / high | 23 | 200 | 122,976 | 2,065,024 | 47,571 | $0.1064 | 54 | 6 | 0 |
| tmp:lab01-wp5r-rev-B2 | ffaa504f | deepseek-flash / high | 14 | 151 | 70,280 | 648,576 | 31,427 | $0.0627 | 37 | 6 | 0 |
| tmp:lab01-wp5r-rev-A3 | c4a35ec2 | deepseek-flash / high | 19 | 168 | 96,352 | 1,550,336 | 40,341 | $0.0866 | 31 | 2 | 0 |
| tmp:lab01-wp5r-rev-B3 | 78f11bb5 | deepseek-flash / high | 21 | 198 | 100,765 | 1,723,008 | 37,266 | $0.0853 | 48 | 4 | 0 |
| WP-5 rulings DELTA (6 sessions so far: pass 1 $0.1263, pass 2 $0.1691, pass 3 $0.1719) | | | 106 | | 537,321 | 7,672,832 | 216,650 | $0.4672 | | | |

Cumulative with this table: 167 sessions, INFERRED USD $16.5025 (USD is UNKNOWN; rates $0.30/M miss, $0.006/M hit, $1.20/M out). Before the rulings work: 161 sessions, INFERRED USD $16.0353.
