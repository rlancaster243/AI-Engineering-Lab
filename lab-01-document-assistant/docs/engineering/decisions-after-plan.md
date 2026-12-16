# Decisions recorded after the plan (rev r1 is unchanged)

The plan records in this folder (`00-state.md` to `05-...md`, `AGENTS.snippet.md`) are verbatim copies and each matches its manifest sha256, so they are not edited. Decisions made after them are listed here and in `deviations.md`. Where a decision and the plan text disagree, the decision applies.

Source of the three decisions below: Mesh DM card t1756s16917, answered by Russell, 9:53 AM CT Dec 15 2026. Verified by Mesh in its transcript.

| Decision | Supersedes in the plan text | Where recorded |
|---|---|---|
| A-1: the live run is waived; the stub result (NOT RUN, static read only) stands | WP-1 field 7 "Also: A-1 test" (05-work-packets-and-returns.md); 02-decisions.md A-1 watch route; 01-frame-and-understand.md A-1 test at WP-1 | DEV-7; `tests/a1-record.md` |
| DEV-3: the checker script stays | WP-1 field 3 "no code" exclusion, for `tests/harness/verify_test_set.py` only | DEV-8 |
| The ER-3 retrieval pass bar for WP-4 (the bar PO-1 measures) is 12 of 16 answerable questions (75%) | "15 of 20 test questions (hit_rate@4 >= 0.75)" in ER-3 (00-state.md); PO-1 in 04-design-and-proofs.md names the metric but no number | DEV-9 |

Other recorded decisions that already apply (not new): corpus = Project Gutenberg #43 (DEV-1); runtime = the Mesh computer (DEV-4); CI workflow approved (DEV-6); passage unit = paragraph, cited by source + section heading (ER-2 option a, answered 2026-12-12).

## Second batch: Mesh DM card t1763s16945, answered by Russell, 10:38 AM CT Dec 15 2026
| Decision | Supersedes in the plan text | Where recorded |
|---|---|---|
| WP-2 readability: keep paragraph chunks (option a); readability is judged at WP-4 with the retrieval numbers | WP-2 field 7 "five chunks ... readable out of context" as a WP-2 acceptance item | DEV-13; RT-2 (Not attempted / UNTESTED); `wp4-entry-and-carry-forward.md` EI-1 |
| DEV-10 accepted: line ranges replace page numbers | "page" in RQ-5, INV-3, BC-1, PD-1 and WP-2 field 7 | DEV-10 status; DEV-13 |

Correction recorded with them: 16 gold passages (Q1 to Q16), not 20, each equal exactly one chunk; Q17 to Q20 have no gold passage (4 near-miss passages instead). See DEV-13.


## Third batch: relayed by Mesh as Russell's answers, 1:01 PM CT Dec 15 2026 (the answer card text was not seen by the implementer)
| Decision | Supersedes in the plan text | Where recorded |
|---|---|---|
| DEV-14 resolved: keep jina-embeddings-v2-small-en; embedders are compared later in XP-3 after the gold set is bigger | WP-4 field 7 "XP-3 run here" | DEV-19, DEV-21 |
| EI-1 resolved: the readability pass line is the ER-3 bar alone (at least 12 of 16 answerable questions hit); no subgroup gate or readout | none (EI-1 was an open entry item of this repo) | DEV-19; `wp4-measurement-protocol.md`; `wp4-entry-and-carry-forward.md` |
| Open items for later work packets: CF-3 to CF-7 | none | `wp4-entry-and-carry-forward.md` |

## Fourth batch: Mesh DM card t1864s17310, answered by Russell, 5:34 AM CT Dec 16 2026 (recommended options picked; relayed and verified by Mesh in the WP-5 step-2 brief; the card text was not seen by the implementer)
| Decision | Supersedes in the plan text | Where recorded |
|---|---|---|
| WP-5 grounding judges: Examiner (Debug Examiner) plus Deepseek's dsh reviewer as the second judge, standing in for the user. Each judge labels without seeing the other's labels; neither judge sees which run or prompt produced an answer; both see the 4 retrieved passages, the gold and `reference_answer_note`. Any disagreement goes to Russell. For R2, any disagreement on UNGROUNDED counts as UNGROUNDED until he rules. Raw agreement is reported as x/20 | the user as WP-5 judge (plan WP-5 item 4); F6 of `wp5-preregistration.md` (implementer plus reviewers, disagreements to Mesh) | DEV-37; `wp5-preregistration.md` section 12 |
| Chunking stays OPEN: not adopted, and the formal close is Russell's call. WP-5 is on record as started on Russell's go even though WP-4 failed | the wording "chunking stays off the table" in line 5 of `wp5-preregistration.md` (not plan text) | DEV-37; `wp5-preregistration.md` line 5 |
