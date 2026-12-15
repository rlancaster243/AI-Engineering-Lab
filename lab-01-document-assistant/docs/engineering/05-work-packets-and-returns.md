# Work packets and returns

> **Plan status: DRAFT, rev r1, 2026-12-10. NOT ISSUED.** Work packets WP-1–WP-8 approved
> by the user 2026-12-14 during the walkthrough restart (Step 8 Plan and Handoff), with his
> instruction: send the plan to Mesh over the bridge when all decisions are complete
> (ER-5, ER-6, ER-7 remaining at approval time).
> Framework rules [PROPOSED]; no label of confirmed status appears anywhere in this plan.
> Created by phase: Plan and Handoff (Ch. 12) creates TPL-14 and TPL-15; Execute (Ch. 13)
> creates TPL-16. This plan ends at Handoff: the packets below are written, not issued, and
> no return exists yet. A phase with nothing to record writes `none: reason`, never a blank.

## Plan and Handoff — shared packet terms (apply to WP-1–WP-8)

```
Issuer: the user. The issuer and the decision authority are the same person — recorded here,
  as Ch. 12 §3.8 requires. The issuer is not the decision authority by default; here one
  person holds both functions, and the issue record says so.
Tier: TR-1 (proposed Tier 1, strict Tier 2). The stricter tier governs irreversible or
  outward-facing steps until the decision authority confirms the lowering; this plan contains
  no such step — every packet step is a reversible local file write.
Human checkpoint cadence: the user reads every packet return (he is the reviewer; a self-check,
  stated as such). Checkpoints: after each exemplar (WP-1, WP-2, WP-4) and at the WP-4 return
  (the XP-1 decision point — ES-1 may fire there). No packet starts its next kind before the
  checkpoint outcome is recorded.
Kinds of work (Ch. 12 §3.1 — two items are one kind if a misunderstanding in the first would
  repeat in the second): ground-truth (WP-1); pipeline piece (WP-2, WP-3, WP-5, WP-6);
  measurement (WP-4, WP-7 re-run); scale (WP-7); hardening (WP-8).
Exemplars: WP-1 (ground-truth kind), WP-2 (pipeline-piece kind), WP-4 (measurement kind).
  Work stops after each exemplar for the user's checkpoint read.
Order: WP-1 → WP-2 → WP-3 → WP-4 → WP-5 → WP-6 → WP-7 → WP-8. Dependencies decide the order;
  WP-4 is placed before WP-5 because it exercises the assumption the later packets share
  (INV-4: measurement before trust).
```

## TPL-15 Context packet and capability envelope

```
CX-1  Context packet  rev r1   packets WP-1–WP-8
Input id | Revision | Content hash | Artifact state at issue | Owner | Source pointer (not a copy)
  | Cited sections with hashes | Items that depend on it | Evidence-age bound
  FR-1 + OS-1 | r1 | hash: not recorded — the vault is a working copy, not a registry; re-resolve
    at issue | DRAFT | the user | docs/engineering/01-frame-and-understand.md | §TR-1, §FR-1,
    §OS-1 | WP-1–WP-8 | not applicable (a plan record, not a description of the world now)
  TR-1 | r1 | hash: not recorded (as above) | DRAFT | the user | 01-frame-and-understand.md |
    §TPL-02 | WP-1–WP-8 | not applicable
  E-REGISTER | r1 | hash: not recorded (as above) | DRAFT | the user | 01-frame-and-understand.md |
    §TPL-08 | WP-1–WP-8 | not applicable
  DR-1 | r1 | hash: not recorded (as above) | DRAFT | the user | docs/engineering/02-decisions.md |
    §TPL-09 | WP-1–WP-8 | not applicable
  DEFINE (INV-1–4, BC-1–4, AC-1–4, TH) | r1 | hash: not recorded (as above) | DRAFT | the user |
    docs/engineering/03-contracts-and-invariants.md | all sections | WP-1–WP-8 | not applicable
  AR-1 | r1 | hash: not recorded (as above) | DRAFT | the user | docs/engineering/04-design-and-proofs.md |
    §AR-1 | WP-2–WP-8 | not applicable
  PD-1 | r1 | hash: not recorded (as above) | DRAFT | the user | 04-design-and-proofs.md | §TPL-12 |
    WP-2–WP-8 | not applicable
  PO-1–5, XP-2, XP-3 | r1 | hash: not recorded (as above) | DRAFT | the user (verifier role) |
    04-design-and-proofs.md | §TPL-13 | WP-2–WP-8 | not applicable
  Vault spec "AI Engineering Lab 01 — Document Assistant.md" | as read 2026-12-10 | hash: not
    recorded — working copy | n/a (source note, not a plan artifact) | the user |
    ~/workspace/obsidian-vault/projects/AI Engineering Lab 01 — Document Assistant.md | §1–§4 |
    WP-1–WP-8 | not applicable
  Vault series note "AI Engineering Labs.md" | as read 2026-12-10 | hash: not recorded (as above) |
    n/a | the user | ~/workspace/obsidian-vault/projects/AI Engineering Labs.md | whole note |
    WP-1–WP-8 | not applicable
  Engineering Fidelity book baseline v3.2, blob c94b3c4 | v3.2 | blob c94b3c4 | DRAFT (book state) |
    the user (via BRAIN) | ~/workspace/study-corpus/BRAIN/engineering-fidelity/ | OVERVIEW.md,
    Ch. 2, Ch. 5–12 | this plan only | not applicable
  "Inputs are current", tested in both senses (Ch. 12 §3.5, [PROPOSED, PV-232]): artifact-state
    part — no input is CURRENT yet (all are DRAFT), so no packet is issuable until the user
    reviews the plan; architecture-state part — no input describes the world as it is now
    except E-3 (the empty starter folder, observed 2026-12-10) and E-6/E-7/E-8 (unknowns, not
    descriptions), so no evidence-age bound applies.
Manifest   Acceptance checks, fixtures, expected values, thresholds, test command, configuration
           closure: the eval harness + test set (WP-1, WP-4), the citation checker (WP-6), the
           thresholds TH-1–TH-7. File and hash: not yet computed — the files do not exist until
           WP-1/WP-4 build them; the manifest is computed from a pristine checkout at issue and
           held by the issuer (the user). Until then this row reads: manifest: not yet existent.

CE-1  Capability envelope  rev r1   author: the user (packet author)   operator: the user
Row     part | allowed or denied | rating per (tool, operation, target) | enforcer, or none
        (advisory, rated R3) | probe | justifying item
  environment: local workspace (the lab folder + docs/engineering) | allowed | R1 (reversible
    in the workspace) | enforcer: the user, by inspection | probe: not run — the operator is
    the user | WP-1–WP-8
  tool: file read/write inside the lab folder and docs/engineering | allowed | R1 | enforcer:
    the user | probe: not run | WP-1–WP-8
  tool: file write outside the lab folder and docs/engineering | denied | R3 | enforcer: none
    (advisory — no harness enforces it; the user holds the boundary) | probe: not run | none
  tool: shell commands in the lab folder | allowed | R1 | enforcer: the user | probe: not run |
    WP-2–WP-8
  credential: none in the envelope — no live credential is named, scoped, or held here | n/a |
    n/a | n/a | n/a | none. Model access (ER-4/ER-5) is the user's own, unnamed in this plan.
  data class: the corpus (the user's own documents) | allowed, local only | R1 | enforcer: the
    user | probe: not run | WP-1, WP-7. Egress: denied until ER-4/ER-5 answer whether model
    calls send corpus content off the machine (E-8).
  egress: network, except model calls the user already uses | denied | R3 | enforcer: none
    (advisory) | probe: not run | none — no packet step needs egress except model calls, which
    are gated by ER-4/ER-5.
  shared resource: none — no shared service, queue, or store is touched.
Irreversible  none, because no live credential is in the envelope and every packet step is a
           reversible local file write. The only irreversible-adjacent act would be sending
           corpus content to a model provider — gated by ER-4/ER-5 and E-8, and held until
           the user answers.
Gaps       none: no sandbox is used — the work runs directly in the workspace, so there is no
           sandbox-vs-live gap to list. (If a sandbox is introduced later, its gaps are
           recorded here first.)
Probe record  not run: the operator is the user; probes are run at issue, not at planning time.
```

### Budgets (Ch. 12 §3.7)

```
Time: no ceiling set — sizing basis: no prior packet, a guess; the user sets the ceiling at
  issue. Tool use: no ceiling set (same basis). Cost: none committed (TH-3); a paid dependency
  is a new decision. Scope: the lab folder + docs/engineering (CE-1); the reserve is a path
  allowance for the checkpoint and return files inside docs/engineering. No-progress limit K=3
  (default, [PROPOSED, PV-143]): one check failing 3 times on unchanged inputs becomes an
  escalation. Escalation window: one working day (default, [PROPOSED, PV-143]). Only the
  decision authority raises a budget, by a new packet revision.
```

## TPL-14 Work packets (ordered; each packet is one observable outcome)

```
WP-1  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: a ~20-page test corpus the user knows well, plus a 20-question test set with
    known answers and the gold passage each answer comes from. Requirement: RQ-4@r1, RQ-5@r1.
 2 Boundary, inputs: BC-1@r1 (ingest boundary); inputs: FR-1@r1, DR-1@r1, E-REGISTER@r1,
    ER-1 answer (corpus identity — GATING: WP-1 cannot write gold passages without it).
 3 Scope: write set — lab-01-document-assistant/tests/ (questions, gold passages, corpus
    files or pointers to them). Exclusions: no code; no chunker; no model calls.
 4 Dependencies, owners: ER-1 answer (owner: the user); implementer: the user; check owner:
    the user; reviewer: the user (self-check).
 5 Permitted decisions: question wording (class B — preserves the outcome); file layout inside
    tests/ (class B); which unanswerable questions to include (class B — PO-3 needs them).
    Each recorded in one line with its default.
 6 Escalation list: ER-1 (class E, corpus identity — blocks WP-1's content, not its method);
    ER-2 (class E, passage granularity — blocks gold passages, not the question list).
 7 Acceptance evidence: Requested — "20 questions, each with a known answer and its gold
    passage, over ~20 named pages." Observation: read the test-set files; count questions and
    gold passages; check each gold passage exists in the named pages. Environment: local.
    Check: the test set itself (no harness yet); expected result: 20/20 questions with a
    gold passage; runner: the user (self-check). Also: A-1 test — ask rag-system-GPT-OSS the
    refund-policy question and record whether it cites an exact passage.
 8 Failure, rollback, recovery: failure behavior — a question with no gold passage is a
    test-set defect, fixed in the test set, never by adjusting scores later. Rollback: delete
    the test files. Recovery: none needed — no live effect.
 9 Return format: TPL-16 shell with Requested, check, environment, expected filled in above;
    the Define threshold that makes a difference material: any question without a gold passage.
10 Tier, cadence, kinds: TR-1; checkpoint after this packet (exemplar of the ground-truth kind).
    Kind: ground-truth. Exemplar: yes — work stops after WP-1 for the user's checkpoint read.

WP-2  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: a chunker that splits on structure and keeps source + page + section on every
    chunk. Requirement: RQ-5@r1, INV-3@r1.
 2 Boundary, inputs: BC-1@r1; inputs: WP-1 return, PD-1@r1, ER-2 answer (passage granularity
    — GATING for the chunk unit).
 3 Scope: write set — the chunker script in the lab folder. Exclusions: embedding, store,
    retrieval, generation.
 4 Dependencies, owners: WP-1 return (test corpus); ER-2 answer (owner: the user);
    implementer / check owner / reviewer: the user (self-check).
 5 Permitted decisions: internal script structure (class B); chunk-size parameter values used
    in XP-2 (class B — the value is measured, not fixed); log wording (class A).
 6 Escalation list: ER-2 (class E — blocks the chunk unit if unanswered); PDQ-4 (chunk-size
    values for XP-2 — owner the user, by WP-2 start).
 7 Acceptance evidence: Requested — "five chunks printed and readable out of context; every
    chunk carries source + page + section." Observation: read five printed chunks; scan the
    chunk output for missing provenance. Environment: local. Check: PO-4's oracle (scan);
    expected result: 5/5 readable, zero chunks missing provenance; runner: the user.
 8 Failure, rollback, recovery: failure behavior — a chunk without provenance is not indexed
    (INV-3); an unreadable page is logged and skipped (BC-1). Rollback: delete the chunker
    and its output. Recovery: re-run on the corpus.
 9 Return format: TPL-16 shell as above; material threshold: one chunk without provenance.
10 Tier, cadence, kinds: TR-1; checkpoint after this packet (exemplar of the pipeline-piece
    kind). Kind: pipeline piece. Exemplar: yes.

WP-3  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: chunks embedded and stored with metadata in the file-backed store.
    Requirement: RQ-5@r1, INV-3@r1.
 2 Boundary, inputs: BC-1@r1, BC-4 stub@r1; inputs: WP-2 return, PD-1@r1, ER-4 answer
    (embedding model — GATING).
 3 Scope: write set — the embedder script + the store files. Exclusions: retrieval, generation.
 4 Dependencies, owners: WP-2 return; ER-4 answer (owner: the user); implementer / check owner
    / reviewer: the user (self-check).
 5 Permitted decisions: batching of embedding calls (class B); store file format (class B —
    default CH-2); log wording (class A).
 6 Escalation list: ER-4 (class C — blocks WP-3); ES-3 (model access unavailable → defer the
    packet, owner the user).
 7 Acceptance evidence: Requested — "all chunks embedded and stored with metadata; the store
    rebuilds from the corpus." Observation: count stored chunks vs chunker output; re-run
    ingest and compare. Environment: local. Check: PO-4's oracle; expected result: chunk
    counts match, zero missing provenance; runner: the user.
 8 Failure, rollback, recovery: failure behavior — model unavailable → defer (ES-3), no partial
    store presented as complete. Rollback: delete the store files. Recovery: re-run ingest.
 9 Return format: TPL-16 shell as above; material threshold: one chunk missing or one chunk
    without provenance.
10 Tier, cadence, kinds: TR-1; no exemplar stop (same kind as WP-2; WP-2 was the exemplar).
    Kind: pipeline piece. Exemplar: no.

WP-4  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: a retriever that embeds the question and returns the top-k with scores, measured
    on the test set. Requirement: RQ-4@r1, INV-4@r1.
 2 Boundary, inputs: BC-2@r1; inputs: WP-3 return, PD-1@r1, PO-1@r1, XP-1 (Frame experiment),
    XP-2, XP-3.
 3 Scope: write set — the retriever script + the harness output. Exclusions: generation,
    citation checking.
 4 Dependencies, owners: WP-3 return (store); implementer / check owner / reviewer: the user
    (self-check).
 5 Permitted decisions: score display format (class B); k for display beyond the measured k=4
    (class B — measurement stays k=4); harness output layout (class B).
 6 Escalation list: ER-3 (class E, pass bar — blocks the verdict, NOT the measurement; the
    numbers are reported regardless); ES-1 (XP-1 falsifying observation — stops the build
    before WP-5).
 7 Acceptance evidence: Requested — "hit_rate@4 and MRR reported on the 20-question test set,
    with the test set and method named." Observation: read the harness output; check the
    can-fail demonstration (harness red on a shuffled ranking). Environment: local. Check:
    PO-1; expected result: two numbers + the can-fail record; runner: the user. XP-2 and XP-3
    run here as the chunk-size and model-swap experiments (their results are part of this return).
 8 Failure, rollback, recovery: failure behavior — empty retrieval returns no passages (the
    generator is not built yet, so nothing can invent). Rollback: delete the retriever and
    scores. Recovery: re-run the harness.
 9 Return format: TPL-16 shell as above; material threshold: any number reported without the
    test set and method, or a missing can-fail record.
10 Tier, cadence, kinds: TR-1; checkpoint after this packet — THE XP-1 decision point (ES-1 may
    fire; WP-5 does not start until this return is read). Kind: measurement. Exemplar: yes.

WP-5  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: a generator that answers only from retrieved passages and refuses when the
    passages do not contain the answer. Requirement: RQ-1@r1, RQ-3@r1, INV-2@r1.
 2 Boundary, inputs: BC-2@r1, BC-3@r1, BC-4 stub@r1; inputs: WP-4 return (entry check: the
    WP-4 return must exist — INV-4), PD-1@r1, ER-5 answer (generator model — GATING), ER-6
    answer (passage-instruction guard — GATING for the prompt design).
 3 Scope: write set — the generator script + the prompt. Exclusions: citation checking (WP-6),
    retrieval changes.
 4 Dependencies, owners: WP-4 return; ER-5/ER-6 answers (owner: the user); implementer / check
    owner / reviewer: the user (self-check).
 5 Permitted decisions: prompt wording that preserves the grounding instruction (class B —
    wording preserving approved behavior); refusal wording (class B — default "not in the
    documents"); internal structure (class B).
 6 Escalation list: ER-5 (class C — blocks WP-5); ER-6 (class D — blocks the prompt design);
    ES-3 (model access unavailable → defer).
 7 Acceptance evidence: Requested — "answers only from retrieved passages; refusal on
    unanswerable questions." Observation: run test questions + unanswerable questions; read
    answers and the refusal log. Environment: local. Check: PO-3; expected result: refusal on
    every unanswerable test question; can-fail: the generator with the grounding instruction
    removed invents (recorded red). Runner: the user.
 8 Failure, rollback, recovery: failure behavior — an invented answer is a PO-3 failure, not a
    prompt tweak to hide it; the check is not weakened to pass. Rollback: delete the generator.
    Recovery: re-run the questions.
 9 Return format: TPL-16 shell as above; material threshold: one invented answer.
10 Tier, cadence, kinds: TR-1; no exemplar stop (same kind as WP-2). Kind: pipeline piece.
    Exemplar: no.

WP-6  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: a citation check — for each claim in an answer, verify a retrieved passage
    supports it; report the share of claims with a supporting passage. Requirement: RQ-2@r1,
    INV-1@r1.
 2 Boundary, inputs: BC-3@r1; inputs: WP-5 return, PD-1@r1, PO-2@r1, ER-2 answer (granularity
    — GATING for what the check verifies).
 3 Scope: write set — the citation checker script + the claim-to-passage mapping output.
    Exclusions: retrieval changes, generator changes.
 4 Dependencies, owners: WP-5 return (answers); ER-2 answer (owner: the user); implementer /
    check owner / reviewer: the user (self-check).
 5 Permitted decisions: check implementation (class B); output layout (class B).
 6 Escalation list: ER-2 (class E — blocks what the check verifies).
 7 Acceptance evidence: Requested — "the citation-coverage share reported; every claim maps to
    a passage or is cut." Observation: read the mapping; count claims with and without a
    supporting passage. Environment: local. Check: PO-2; expected result: the share as a
    number + the can-fail record (checker red on a deliberately uncited claim). Runner: the user.
 8 Failure, rollback, recovery: failure behavior — a claim with no passage is cut from the
    answer, not cited to the nearest passage. Rollback: delete the checker. Recovery: re-run
    the check.
 9 Return format: TPL-16 shell as above; material threshold: one claim with no supporting
    passage that was not cut.
10 Tier, cadence, kinds: TR-1; no exemplar stop (same kind as WP-2). Kind: pipeline piece.
    Exemplar: no.

WP-7  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: the corpus scaled to 500 pages; the test set re-run; what breaks is named and
    fixed. Requirement: RQ-4@r1, INV-4@r1.
 2 Boundary, inputs: BC-1@r1, BC-2@r1; inputs: WP-6 return, PO-5@r1, ER-1 answer (the full
    500-page corpus — GATING).
 3 Scope: write set — the scaled store files + the re-run harness output. Exclusions: new
    pipeline pieces; hardening (WP-8).
 4 Dependencies, owners: WP-6 return (the working small system); ER-1 full-corpus answer
    (owner: the user); implementer / check owner / reviewer: the user (self-check).
 5 Permitted decisions: batching and order of ingest (class B); re-run layout (class B).
 6 Escalation list: ER-1 (class E — blocks the scale-up); A-4 failure (the file-backed store
    cannot hold or serve 500 pages → the store choice reopens as a new decision; a managed
    vector DB becomes an option then — not built silently).
 7 Acceptance evidence: Requested — "test set re-run on the 500-page store; what broke is named."
    Observation: read the re-run scores and the breakage list. Environment: local. Check: PO-5;
    expected result: re-reported hit_rate@4 and MRR + a named list of what broke (or "nothing
    broke"); runner: the user.
 8 Failure, rollback, recovery: failure behavior — fix the break, not the symptom (lab spec §3
    step 7). Rollback: delete the 500-page store; the small version remains. Recovery: re-run
    ingest from the corpus.
 9 Return format: TPL-16 shell as above; material threshold: a break with no named cause, or
    scores reported without the method.
10 Tier, cadence, kinds: TR-1; checkpoint after this packet (the scale decision point).
    Kind: scale (and measurement re-run). Exemplar: no — WP-4 was the measurement exemplar.

WP-8  Work packet  rev r1  artifact state DRAFT, not issued   Issuer: the user
 1 Objective: a hardening pass — two of: hybrid retrieval, re-ranking the top-k, a chunk-size
    experiment with measured hit-rate deltas. Requirement: RQ-4@r1 (measured improvement).
 2 Boundary, inputs: BC-2@r1; inputs: WP-7 return, ER-7 answer (which two — GATING).
 3 Scope: write set — the hardening code + the measured deltas. Exclusions: any third
    hardening option; any change to the contracts.
 4 Dependencies, owners: WP-7 return; ER-7 answer (owner: the user); implementer / check owner
    / reviewer: the user (self-check).
 5 Permitted decisions: experiment order (class B); output layout (class B).
 6 Escalation list: ER-7 (class E — blocks WP-8). Note: if the chunk-size experiment is one of
    the two, WP-8 extends XP-2 to the 500-page corpus rather than repeating it.
 7 Acceptance evidence: Requested — "measured hit-rate deltas reported for each chosen
    hardening." Observation: read the deltas; each is a number with its method. Environment:
    local. Check: PO-1's oracle re-run per option; expected result: one delta per chosen
    option; runner: the user.
 8 Failure, rollback, recovery: failure behavior — a hardening that does not move the score is
    reported as no delta, not tuned until it does. Rollback: delete the hardening code; the
    WP-7 system remains. Recovery: re-run the experiments.
 9 Return format: TPL-16 shell as above; material threshold: a delta reported without its method.
10 Tier, cadence, kinds: TR-1; checkpoint after this packet (the lab's close: the evidence base
    Lab 05 will grade is the WP-1–WP-8 returns). Kind: hardening. Exemplar: no.
```

### Handoff contract (Ch. 12 §3.8 — one line per side, per row)

```
Inputs: decision side — cited revisions are DRAFT, not CURRENT; no packet is issuable until the
  user reviews the plan. Implementation side — stop dependent items when an input drifts.
Questions: decision side — ER-1–ER-7 have owners (the user) who answer by artifact revision
  inside the window, or the issuer waits, descopes, or reassigns. Implementation side —
  classify before acting; stop a class C–E path and write the record.
Envelope: decision side — the envelope is CE-1 as written; widened only by a new packet revision.
  Implementation side — stay inside it; report an operation outside it as a deviation.
Evidence: decision side — acceptance evidence is runnable by the user (the implementer is also
  the user, so every check is a self-check, stated as such). Implementation side — return in the
  shell; do not edit checks.
Spend: decision side — budgets are stated in §Budgets above (ceilings unset: no prior packet, a
  guess; the user sets them at issue). Implementation side — stop at a recoverable boundary and
  report exhaustion.
Stops: decision side — the stops after the exemplars (WP-1, WP-2, WP-4) and at the WP-4 XP-1
  decision point are real stops, with the user reading the evidence. Implementation side — do
  not start the next kind before the checkpoint outcome is recorded.
```

### Readiness review RDY-1

```
Not performed: the plan is DRAFT awaiting the user's review. The readiness test (a reader with
no conversation context restates, per packet, what to build, what may be decided, what must be
escalated, what evidence closes it, and whom to ask) is for the user to run when he reads the
plan. A fresh-context agent reader is a partial degree of independence (a self-check with a fresh
read), recorded as that if used. Findings, dispositions, reviewer, and independence are recorded
here when the review runs.
```

### Issue record

```
Not issued: no packet is CURRENT. Issue awaits (a) the user's review of this plan, (b) the tier
confirmation (TR-1 lowering, in a recorded artifact), and (c) the ER answers that gate WP-1
(ER-1, ER-2). When issued, this record holds: issuer, revision, input revisions, reviewer,
date, tier, exemplars. Refusal is a normal outcome and is recorded here if the user declines to
issue. Items independent of a failing criterion may be issued as a smaller packet — here, WP-1's
method (not its content) could proceed while ER-1 is open, but its gold passages cannot.
```

## TPL-16 Return bundle and intake check

```
RT-1  Return bundle — none: Execute (Ch. 13) has not started.
  The shell is written in each packet's field 7 (acceptance evidence) and field 9 (return
  format) above. When work runs, each return is recorded here as Requested (quoted), Attempted
  (diff or command pointer), Observed (pointer to a harness-recorded call, with environment,
  revision, time), Verified (check id, fingerprint, result — labeled a self-check). The intake
  check (outside the implementer) cannot be performed by the implementer himself; the user
  performs it as reviewer, and it is a self-check, stated as such. No status says complete
  beside a not-attempted row. Local log LD-1: none yet. Escalations: ER-1–ER-7 as in 00-state.md.
  Deviations: none yet. Claims: none yet.
```
