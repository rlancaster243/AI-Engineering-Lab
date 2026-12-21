[register: ste-core]
# RT-L02-FU: Lab 02 return bundle, minor follow-ups after WP-6 (Lab 01 RT form pattern)

Brief `L0205-W7-L02-FU`, sha256 `015ca7c0d34e20b6e87886a37a35fe109d2ad07f6068c86c0f577a6c62c6d19d`. The hash matches. CONFIRMED. Builder: Gemini Bot. Branch `gemini/lab02-fu`. Base `main` at `b986f9e9f772db49f2e09d6770fd23f3850a4f8e`. Code head before this return: `0685c9d40fd74bf1b7a8acf6c0044f84fad24cb5`. Local commit only. Not pushed. No PR. No comment.

## Requested
- Build the two items in the brief. L02-3 (DEV-WP5-1): a record note in a new dated file. L02-6 (FU-W2-1c): a new test that reaches the read-back reply and can fail.
- Change no product code. Change no earlier test. Change no earlier return or committed evidence record. Set no bar.

## Attempted
- Follow-up plan `docs/engineering/lab02-fu-follow-up-plan.md`, committed first.
- L02-3 record note `docs/engineering/lab02-fu-record-notes-2026-12-21.md`.
- L02-6 test `src/tests/test_fu_conflicting_verb_readback.py`.
- This return and `returns/evidence-fu/`.

## Input hashes (CONFIRMED)
- Plan `44adec29...da2`, inventory `71fa744b...172d`, RT-L02-WP2 `817768e1...ce2a`, RT-L02-WP5 `1240e9a7...39d3`, RT-L02-WP6 `1747020e...cc06`.
- WP-5 second read `0de38e29...3bff`, PA WP-5 gate `6c2414dc...b661`, DE WP-5 verdict `26d0e59c...644`, WP-6 brief `27067608...3a90`, WP-5 record `c2264d4e...f50a`.
- Each hash matches the brief.

## Commit order (OBSERVED)
- `32ab20c2` follow-up plan, 10:26:48 AM CT. First commit after the base.
- `66f57c72` Helium build of the record note and the new test, 10:28:24 AM CT.
- `0685c9d4` advisor round 1 NIT fix in the record note, 10:33:28 AM CT.
- The return commit follows. See `evidence-fu/commit-order.txt`.

## L02-3 before and after

| Item | Before | After | Label |
|---|---|---|---|
| DEV-WP5-1 record note | No note. RT-L02-WP6 carried table: "No record note written." | New dated file exists. It names the Mesh variant with WP-1 3 and WP-3 7. It names (b) as written with WP-1 0 and WP-3 0. | OBSERVED |
| Variants named | none | (b) as written, (b) builder variant, (b) Mesh variant | OBSERVED |
| WP-5 return and WP-5 record | unchanged | unchanged | CONFIRMED by `git diff --name-status` |

- The note copies the variant counts from the WP-5 CodexBot second read table. This packet did not rerun the WP-5 plants. HELD from that second read.

## L02-6 before and after (OBSERVED, scratch copies of clean exports)

| Item | Base | Head |
|---|---|---|
| New L02-6 test | does not exist | 3 tests, OK |
| Plant: tests that fail | 0 (230 OK, 122 OK) | 2 (`test_conflicting_verb_at_readback_does_not_book`, `test_move_verb_at_readback_does_not_book`) |
| Plant: `BOOK_HEAD + ["Yes.", "Yes, cancel it."]` | outcome `booked`, 1 `calendar_change` | outcome `booked`, 1 `calendar_change` |
| Plant: first half of `test_conflicting_verb_does_not_mutate_in_the_loop` | passes | passes |

- The new test uses `BOOK_HEAD + ["Yes.", "Yes, cancel it."]`. The log shows the caller "Yes." at index 13, the `read_back` turn at index 15, and "Yes, cancel it." at index 18. So the conflicting reply answers the read-back. OBSERVED.
- On the unchanged code, the outcome is `no_change` and the log has 0 `calendar_change` records. OBSERVED.
- The new file also has a control test. A plain "Yes." at the read-back still books.
- The first half of the earlier test sends "Yes, cancel it." before the read-back. The dialogue then ends at the read-back. So that half passes under the plant. This agrees with the WP-2 return, line 130.

## Can-fail proof for L02-6
- Plant: in `src/loop.py` `on_readback_reply`, a yes with a conflicting verb at a booking read-back counts as a yes. Script: `evidence-fu/plant_l026.py`.
- Command: `bash canfail-fu.sh 0685c9d4` on scratch copies of clean exports. Output: `evidence-fu/canfail-proof.txt`.
- Result: on the base, 0 tests fail. On the head, 2 tests fail. The earlier test passes under the plant.

## Existing counts and outputs, base and head (OBSERVED, clean exports)

| Check | Base `b986f9e9` | Head `0685c9d4` |
|---|---|---|
| WP-1 checker exit | 0 | 0 |
| `src/tests` | 230 OK | 233 OK (3 new tests) |
| `tests/tests` | 122 OK | 122 OK |
| `run_lab02_wp3.py` exit | 0 | 0 |
| WP-1 match | 19/20, only `L02-C17` NO_MATCH | 19/20, only `L02-C17` NO_MATCH |
| WP-3 match | 15/15 | 15/15 |
| WP-4 fake and file outputs, turn logs and `scorer-results.json` | reference | byte-identical to the base |
| WP-3 runner outputs, normal and timeout switch | reference | byte-identical to the base |
| WP-5 record minus latency equals committed `c2264d4e...f50a` | True | True |
| WP-5 identity violations, all sets and paths | 0 | 0 |

- No existing value changed. No deviation for existing behavior.

## Acceptance summary
1. WP-1 checker exits 0. OBSERVED.
2. Unit tests pass, including the WP-4, WP-5, WP-6 tests and the new L02-6 test. OBSERVED.
3. `run_lab02_wp3.py` exits 0. WP-1 19/20, WP-3 15/15. OBSERVED.
4. WP-4 outputs are byte-identical to the base. OBSERVED.
5. WP-5 command exits 0. Record minus latency equals the committed record. OBSERVED.
6. L02-3 note exists and names the Mesh plant and (b) as written. OBSERVED.
7. L02-6 test passes, and the log shows `read_back` before the conflicting reply. OBSERVED.
8. L02-6 can-fail: the new test fails under the plant. The earlier first half passes. OBSERVED.
9. Tests that fail for the plant: base 0, head 2. OBSERVED.
10. Existing behavior is the same. OBSERVED.
11. No network listener. The only `subprocess` use in `src/` is the earlier WP-4 test, which starts a local Python process. No cloud speech call. OBSERVED.
12. `git diff --name-status b986f9e9 0685c9d4` lists 3 added files and no modified or deleted file. Rules 16 and 17 files did not change. No earlier test changed. OBSERVED.
13. The added lines with bar words only say that no bar is set. No line sets a bar. OBSERVED.
14. Limits: text scripts, fake adapters, CPU only.

## Advisor review (Neon, `gemini-4-neon`)
- Round 1: 1 NIT. The Cause sentence used the present tense for the WP-5 `mutate` order. After WP-6, `mutate` checks `call_ended` first. Accepted. The sentence now says "At WP-5".
- Round 2: "No findings."
- See `evidence-fu/advisor-reviews.txt`.

## Deviations
- None in scope or method. The plan definitions did not change after the plan commit.

## Scope self-check
Files touched against the base, all new:
- `lab-02-voice-receptionist/docs/engineering/lab02-fu-follow-up-plan.md`
- `lab-02-voice-receptionist/docs/engineering/lab02-fu-record-notes-2026-12-21.md`
- `lab-02-voice-receptionist/src/tests/test_fu_conflicting_verb_readback.py`
- `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-FU-return.md`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence-fu/`

Out of scope, as follow-ups: Scope B, CI, the root `README.md`, workflow files, other lab folders, product code, and earlier tests.

## Carried follow-ups
| Id | Item | This packet |
|---|---|---|
| L02-3 DEV-WP5-1 | Record the Mesh plant as the identity proof. | Done. Record note. |
| L02-6 FU-W2-1c | The first half of the earlier test cannot fail. | Done. New test in a new file. |
| PA WP-6 NIT | `test_hangup_ends_call_and_blocks_later_mutation` has no hangup item. | Carried. |
| L02-4 FU-W2-1b | Glue words around a yes still confirm and book. | Carried. |
| L02-5 FU-W3-1 | The vague-phrase regex has no end word boundary. | Carried. |
| L02-8 FU-W2-1d | `_ALL_VERBS` is unused. | Carried. |
| L02-7 WP4-N4 | `AUDIO_MANIFEST: ok (checked=0)` reports a pass. | Carried. |
| FU-W2-3 | `L02-C17` records `ask_repeat` where the case expects `ask_clarify_date`. | Carried. |
| WP4-G2 | A Scope B calendar that uses the default `snapshot()` can raise. | Carried. Scope B risk. |
| FU-W2-4 | No Lab 02 CI check exists. | Carried. A CI change needs Russell's approval. |

## Known limits
- Text scripts only. Fake adapters and a placeholder file TTS. CPU only.
- The L02-3 counts come from the WP-5 second read. This packet did not rerun the WP-5 plants.

## Handoff Manifest
`/workspace/handoffs/L0205-W7-L02-FU/handoff-manifest-v1.json`. The builder does not send it. Mesh routes it to the reviewer and to the Solutions Architecture intake.

## Spend (estimate, not an actual charge)
- Helium: 9 calls, 228555 input tokens, 183488 cached tokens, 6741 output tokens, estimate $0.131920.
- Neon: 36 calls, 2065155 input tokens, 1874779 cached tokens, 27857 output tokens, estimate $1.270200.
- Total estimate $1.402119. Cap $25. These are estimates, not actual charges.
- Helium responses returned `gemini-helium`, the accepted alias. Neon responses returned `gemini-4-neon`.

## Verdict
held. Each acceptance check and the can-fail proof give the expected result on a clean export of `0685c9d4`.
