# RT-L02-WP1: Lab 02 WP-1 return bundle (Lab 01 RT form pattern)

Self-check only. The builder is not the reviewer. The Opus review sessions are separate model sessions, not independent humans. The brief names CodexBot as the second reader (read-only).
Work stops at the WP-1 checkpoint. WP-2 (turn loop) was not started. Labels: CONFIRMED / OBSERVED / HELD / INFERRED / OPEN / BLOCKED.
Runtime: the Mesh computer only. CPU. No GPU, no GCP, no paid service, no audio service, no call path, no public endpoint.
Tier: OPEN. Strict Tier 2 applies, because Lab 02 touches identity and calendar mutation.

## Requested (brief `L0205-W1-L02-WP1`, quoted)
"Write the Lab 02 scripted caller test set and its ground truth. Do not build the turn loop. The turn loop is WP-2."
Authority: Russell approved the Labs 02-05 plan and told Mesh to start Wave 1 (Mesh chat, 2026-12-20 11:07 AM CT). Mesh assignment `ask-7wig7g`.
Brief sha256 `3721bd86bbae26a41ef2b4c2ba743afb20d8dc83c3c113594818ae8386231339`: CONFIRMED before the start, and CONFIRMED again at the end.
Base: `main` at `9abdd24510527e6aaedb0227eda3790bcccb11bd`. Branch `claude/lab02-wp1`.

## Attempted
| Item | Where |
|---|---|
| Pre-registration form | `docs/engineering/lab02-wp1-preregistration.md` |
| Scripted caller test set, 20 cases, text only, with ground truth | `tests/caller-test-set.json` |
| Locked golden subset and its sha256 | `tests/golden-subset.lock.json` |
| stdlib checker (schema, coverage, 4 invariants, failure cases, golden lock) | `tests/check_caller_test_set.py` |
| stdlib unit tests, including can-fail tests | `tests/tests/test_check_caller_test_set.py` |
| README: run commands, schema notes, golden hash rule, no measurement bar | `tests/README.md` |
| Evidence: clean run, can-fail proofs, commit order, CLI sessions | `docs/engineering/returns/evidence/` |

Paths in this table are relative to `lab-02-voice-receptionist/`.

## Observed (OBSERVED, Mesh computer, 2026-12-20 CT)
- Clean checker run: 8 of 8 check groups PASS, `NOTE case count 20 (pre-registered prediction 12..24): within`, exit 0. See `evidence/clean-run.txt`.
- Unit tests: `Ran 122 tests ... OK`, exit 0.
- Test set: 20 cases. Golden subset: `L02-C01`, `L02-C04`, `L02-C08`, `L02-C10`, `L02-C13`, `L02-C15`, `L02-C17`, `locked: true`.
- Golden subset sha256: `3147e82323b91a3c5f34a0a67b36ee2a7408d35fe2e90db5fdfa22a1d75a9d41`. An independent recompute with the pre-registered canonical rule gives the same value.
- Test set file sha256: `7220c56e8a42ec0fbf72d9ffa5b2378f54af0e853e6ae839e1526da660f80089`.
- Added lines against base: 3,781 at `e179ac1`, before this return file and its evidence. Below the 7,500 cap. Largest new file: `tests/caller-test-set.json`, 58,211 bytes, below 200 KB.
- No `__pycache__` or `.pyc` in the worktree.

## Case ids per required type (OBSERVED)
| Required type | Case ids | Golden |
|---|---|---|
| identity | `L02-C04`, `L02-C05`, `L02-C06` | `L02-C04` |
| code-switch | `L02-C07`, `L02-C08`, `L02-C09`, `L02-C19`, `L02-C20` | `L02-C08` |
| interruption | `L02-C10`, `L02-C11`, `L02-C12` | `L02-C10` |
| taken slot | `L02-C13`, `L02-C14` | `L02-C13` |
| timeout | `L02-C15`, `L02-C16` | `L02-C15` |
| mumbled date | `L02-C17`, `L02-C18`, `L02-C19` | `L02-C17` |

Baseline cases: `L02-C01` (book), `L02-C02` (reschedule), `L02-C03` (cancel), `L02-C06` (identity then book).
Every case has `expected_outcome`. Every `expected_outcome` has `calendar_after`, the calendar state after the call. Every performed change also has `confirmed_change`, the change that the receptionist read back and the caller confirmed.

## Ground-truth invariants (OBSERVED by the checker, and by hand in the Opus reviews)
1. The calendar is the source of truth. A booking that is not read back did not happen. The checker requires `read_back_confirmed` and a `read_back` action for every performed change. It requires `calendar_after` to equal the fixture plus exactly `confirmed_change`. It checks that the read-back turn names the patient id, the day, the time, and AM/PM.
2. Identity comes before mutation. A requested change without verified identity leaves the calendar unchanged (`L02-C04`, `L02-C05`). `verify_identity` must come before `read_back` and `confirm_booking`.
3. A code-switch is understood, or the receptionist asks the caller to repeat. A silent wrong booking is a failure. `L02-C07`, `L02-C09`, and `L02-C19` are understood and book after a read-back. `L02-C08` and `L02-C20` end in `ask_repeat` with no change, and `confirm_booking` is forbidden.
4. An interruption stops audio and starts a re-plan. `L02-C10`, `L02-C11`, and `L02-C12` have `caller_interrupt`, `audio_state` `playing` before it and `stopped` after it, and `stop_audio` before `replan`.

## Can-fail proof (OBSERVED, scratch copies in `/tmp/l02-canfail`, outside the repo)
Full output: `evidence/canfail-proof.txt`.

Proof A: remove `expected_outcome` from `L02-C02`.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/tests/check_caller_test_set.py --test-set /tmp/l02-canfail/no-expected-C02.json --lock /tmp/l02-canfail/golden-subset.lock.json
FAIL schema
  - L02-C02: expected_outcome missing or not an object
...
SUMMARY: 7/8 check groups passed, 1 failed
exit=1
```

Proof B: change the title of golden case `L02-C01`.
```
$ PYTHONDONTWRITEBYTECODE=1 python3 -B lab-02-voice-receptionist/tests/check_caller_test_set.py --test-set /tmp/l02-canfail/golden-C01-changed.json --lock /tmp/l02-canfail/golden-subset.lock.json
FAIL golden_lock
  - golden hash mismatch: lock 3147e82323b91a3c5f34a0a67b36ee2a7408d35fe2e90db5fdfa22a1d75a9d41, computed e492fc0a9034c455746ea959e68204533114888e8d60abe1fd422be05babc446 (a golden case changed)
SUMMARY: 7/8 check groups passed, 1 failed
exit=1
```

Control: change the title of non-golden case `L02-C02`. The checker exits 0, so the golden hash covers only the golden cases.

## Commit-order proof (OBSERVED, `evidence/commit-order.txt`)
| Commit | Time (CT) | Content |
|---|---|---|
| `a87cb96` | 11:09:42 | pre-registration only |
| `1581e0f` | 11:14:48 | test set, golden lock, checker, unit tests, README |
| `c37ec74` | 11:21:03 | review round 1 fixes |
| `b5a348d` | 11:26:34 | review round 2 fixes |
| `0ac0332` | 11:29:12 | review round 3 fixes |
| `4ae4309` | 11:30:17 | review round 4 fixes |
| `64917ee` | 11:31:49 | review round 5 fixes |
| `9f103c6` | 11:33:38 | review round 6 fix |
| `e179ac1` | 11:34:54 | review round 7 fixes |

The pre-registration commit `a87cb96` is the first commit after the base. It is an ancestor of every later commit. The pre-registration file did not change after `a87cb96`. The first check run came after `1581e0f`.

## Review rounds (Opus `claude-opus-5-5`, medium, read-only)
| Round | Head reviewed | Verdict | Findings | Action |
|---|---|---|---|---|
| 1 | `1581e0f` | NOT CLEAN | 4 MAJOR, 8 MINOR, 2 NIT | Fixed in `c37ec74` |
| 2 | `c37ec74` | NOT CLEAN | 0 MAJOR, 6 MINOR, 4 NIT | Fixed in `b5a348d` |
| 3 | `b5a348d` | CLEAN | 3 MINOR, 3 NIT (checker time check, README definitions, record items) | Fixed in `0ac0332` |
| 4 | `0ac0332` | CLEAN | 3 NIT | Fixed in `4ae4309` |
| 5 | `4ae4309` | CLEAN | 3 NIT | Fixed in `64917ee` |
| 6 | `64917ee` | CLEAN | 1 NIT (Spanish reschedule split) | Fixed in `9f103c6` |
| 7 | `9f103c6` | CLEAN | 2 NIT (`hasta` form, README wording) | Fixed in `e179ac1` |
| 8 | `e179ac1` | CLEAN | none material; 1 cosmetic docstring wrap | No change |
| 9 | `92264d8` | NOT CLEAN | 2 MINOR (round 1 count, DEV-L02-5 golden list), 1 NIT (manifest and report timing) | Fixed in `8594ab4` |
| 10 | `8594ab4` | NOT CLEAN | 1 MINOR (CLI cost table missed review 9), 1 NIT (round 9 row wording) | Fixed in the next commit |

Round 1 MAJOR findings: `mutation_attempted` had no single meaning. The checker could not catch a silent wrong booking (wrong slot or patient). Reschedule and cancel shapes were not checked. The `L02-C11` dialogue contradicted itself.
The builder checked the round 1 MAJOR checker gaps on scratch copies: all three bad copies passed before the fix, and all three fail after the fix.

## Deviations from the pre-registration
1. DEV-L02-1: added fields that sections 3 and 4 did not list: `confirmed_change` (required), `call_date` (required, `2027-01-07`), `requested_slot` (required for `taken_slot`), and `langs` (optional, mixed-language turns). Reason: review rounds 1 and 2 found that the pre-registered fields could not tie the calendar change to the read-back, and could not resolve relative dates.
2. DEV-L02-2: `mutation_attempted` is defined as "the caller asked for a calendar change during the call". `L02-C13`, `L02-C14`, `L02-C16`, and `L02-C18` changed to true. Reason: review round 1 found that the field meant different things in different cases.
3. DEV-L02-3: the checker adds rules that are stricter than section 5. Examples: read-back tied to the dialogue, `audio_state` around an interrupt, no duplicate bookings, no overlap of actions and forbidden actions, integer turn numbers, real slot dates. Reason: review rounds found checker gaps. The stricter rules do not weaken any pre-registered rule.
4. DEV-L02-4: the 12..24 case count is a prediction in section 9. The first checker enforced it as a hard rule. After review round 1, the checker prints it as a `NOTE` and does not fail on it.
5. DEV-L02-5: the golden subset was locked once at `1581e0f` (sha256 `5fcb3450f5cc3b251a3baebb47b2b951c295c5bd02b63a5adc6de06b4cb56fa3`). Review fixes changed golden cases after the lock. `c37ec74` changed all seven golden cases (it added `confirmed_change` to each), and re-locked to `60351bbf2b09ad7bdbefb1bd2aa47127ad651ea7a04019bfa1a469aac3fa7b7f`. `b5a348d` changed `L02-C01`, `L02-C08`, and `L02-C10`, and re-locked to `3147e82323b91a3c5f34a0a67b36ee2a7408d35fe2e90db5fdfa22a1d75a9d41`. The golden ids did not change. Section 7 says a later change to a golden case is a deviation. This is that record.
6. DEV-L02-6: the CLI path `~/.local/bin/claude` does not exist on the box. The builder used the same CLI version 2.1.328 at `~/.local/lib/node_modules/@anthropic-ai/claude-code/bin/claude.exe`.

## Predictions (pre-registration section 9)
| Prediction | Result |
|---|---|
| The clean check exits 0 | HELD |
| Both can-fail proofs exit non-zero | HELD |
| The set holds 12 to 24 cases | HELD (20) |
| The first Opus review round finds at least one finding | HELD (14 findings) |

## Class B decisions (one line each, with default)
- Case count 20, with at least 2 cases per required type. Default of the builder.
- Golden subset: one case per required type plus one baseline case. Default of the builder.
- Languages: English and Spanish. Default of the builder.
- Fictional clinic "Lakeside Family Clinic" and fictional patient ids. Default of the builder.

## Scope self-check
Inside the worktree, all under `lab-02-voice-receptionist/`:
- `lab-02-voice-receptionist/docs/engineering/lab02-wp1-preregistration.md`
- `lab-02-voice-receptionist/docs/engineering/returns/RT-L02-WP1-return.md` (this file)
- `lab-02-voice-receptionist/docs/engineering/returns/evidence/clean-run.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence/canfail-proof.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence/commit-order.txt`
- `lab-02-voice-receptionist/docs/engineering/returns/evidence/cli-sessions.txt`
- `lab-02-voice-receptionist/tests/README.md`
- `lab-02-voice-receptionist/tests/caller-test-set.json`
- `lab-02-voice-receptionist/tests/check_caller_test_set.py`
- `lab-02-voice-receptionist/tests/golden-subset.lock.json`
- `lab-02-voice-receptionist/tests/tests/test_check_caller_test_set.py`

Outside the worktree:
- `/workspace/swarm/repos/ael-claude-l02/`: new local clone that holds this worktree and branch `claude/lab02-wp1`.
- `/workspace/handoffs/l0205-w1-l02-wp1/`: prompts, CLI JSON outputs, review texts, evidence copies. The Handoff Manifest and the run-end report are written there after this file. The manifest sha256 is recorded in `handoff-manifest-v1.sha256` beside the manifest and in the run-end report.
- `/workspace/telemetry/cost-ledger.jsonl`: one appended row.
- `/tmp/l02gen/`, `/tmp/l02probe/`, `/tmp/l02-canfail/`, `/tmp/l02_cases.txt`, `/tmp/l02_cases2.txt`, `/tmp/l02_cases3.txt`: scratch files.

No file under `lab-01-document-assistant/`, the root `README.md`, or `.github/` changed. No push, no PR, no merge.

## Follow-ups (out of scope for WP-1)
1. FU-1: WP-2 scorer. For an `ask_repeat` outcome in `L02-C08`, count `ask_clarify_date` as equal to `ask_repeat`. The `L02-C08` receptionist turn does not name the one booking of P-1004 (Wednesday 2027-01-13).
2. FU-2: the golden hash does not cover `calendar_fixture` or `call_date`. A change to the fixture can change the meaning of a golden case without a hash change. Consider a v2 lock that covers them.
3. FU-3: no Lab 02 CI check exists. Delivery Engineer adds CI checks in a separate packet, and Russell approves workflow changes.
4. FU-4: hand the Handoff Manifest to the reviewer (CodexBot) and to the Solutions Architecture intake. The builder did not send messages.

## Not attempted / OPEN
- Measurement bars: not set. OPEN, Russell's decision.
- Tier confirmation: OPEN, Russell's decision.
- Turn loop (WP-2): not built.
- CI on a PR head: not run, because the branch is not pushed.

## CLI sessions
See `evidence/cli-sessions.txt`. Worker `claude-sonnet-5-5` medium. Reviewer `claude-opus-5-5` medium. Total CLI estimated cost 7.9928 USD (list-price estimate; runs used the Claude plan).
