# Design and proofs

> **Plan status: DRAFT, rev r1, 2026-12-10.** Awaiting the user's review. Framework rules
> [PROPOSED]; no label of confirmed status appears anywhere in this plan.
> Created by phase: Architect (Ch. 9, record form Ch. 9 §3.7 — no template), Programming
> Design (Ch. 10, TPL-12), Verify Before Build (Ch. 11, TPL-13). A phase with nothing to
> record writes `none: reason`, never a blank.

## Architecture record AR-1 (Ch. 9 §3.7 form)

```
Architecture record AR-1, revision r1, artifact state DRAFT, owner: the user (architectural owner)
Tier: TR-1 (proposed Tier 1, strict Tier 2); raise condition compared at this exit: no trigger
  has fired (no outside consumer, no publication, no paid dependency, no state outside the folder).
Depends on (id@revision, artifact state): DR-1@r1 DRAFT; INV-1–4, BC-1–4, AC-1–4@r1 DRAFT;
  E-REGISTER@r1 DRAFT; TR-1@r1 DRAFT.
Approval scope: coherence with the contracts as cited; does not extend to a changed contract.
Architecture AR-1 approved as written by the user 2026-12-14 during the walkthrough restart
(Step 5 Architect), store choice AD-1 as recorded below.

1  Component list: component | owner | responsible for | existing or new | evidence pointer
   corpus files | the user | document content (the authority for what is true in the docs) |
     existing (to be named, ER-1) | E-6
   chunker | the user | structure split + provenance on every chunk | new | BC-1, INV-3
   embedder | the user | chunk → vector, via the chosen model (ER-4) | new | BC-1, BC-4 stub
   file-backed vector store | the user | vectors + metadata (the authority for what is indexed)
     | new | BC-1, BC-2
   retriever | the user | question → top-k passages with scores | new | BC-2, INV-4
   generator | the user | passages + question → cited answer, or refusal | new | BC-2, BC-3
   citation checker | the user | claim → supporting passage (or cut) | new | BC-3, INV-1
   test set + eval harness | the user | ground truth + measurement (the authority for what
     "correct retrieval" means) | new | RQ-4, AC-3
   Lab 05 (future) | the user | grades Labs 01–04 from their evidence | not a component of
     this build; a consumer of its evidence only | TR-1 Q1

2  Boundaries: boundary | producer to consumer | existing or new | Define contract id, or stub
   corpus → chunker | documents → chunker | new | BC-1
   retriever → generator | retriever → generator | new | BC-2
   system → user | generator → user | new | BC-3
   model APIs | provider → embedder / generator | new | BC-4 (stub until ER-4/ER-5 answered)

3  State authority: item | authority | other holders (reader, derived copy + bound) | why
   chunk vectors + metadata | the file-backed store files | retriever: reader; generator:
     reader (via the retriever) | the store is the only writer; a re-run of ingest rebuilds it
   ground truth (questions, gold passages) | the test-set files | eval harness: reader |
     the test set is written before any code and never edited to pass (Ch. 13 §6.9)
   corpus content | the corpus files | chunker: reader | the files are the inputs; nothing
     in the build writes to them
   derived copies: none. second writers: none.

4  Flows: normal; each failure window and the state it leaves; retry; recovery; who restores
   Ingest flow: corpus → chunker (structure split, provenance attached) → embedder (vectors)
     → store (files written). Failure window: a file unreadable → that file's chunks are not
     created, the failure is logged, ingest continues (BC-1); state left: a partial store,
     which is valid — re-running ingest rebuilds it whole. Restorer: the user, by re-running.
   Query flow: question → retriever (embed, top-k with scores) → generator (passages +
     question → answer with citations) → citation checker (claim → passage or cut) → user.
     Failure window: empty retrieval → generator receives no passages and refuses (INV-2);
     state left: nothing persists between queries. Restorer: none needed — ask again.
   Eval flow: test set → retriever (scores: hit_rate@4, MRR) → generator (answers) →
     citation checker (coverage share) + refusal log → user. Failure window: a test question
     with no gold passage in the corpus → recorded as a test-set defect, not a retrieval
     failure; the test set is fixed, not the scores.
   Retry: model-call retry/timeout is [OPEN] (ER-4/ER-5) — no retry rule is stated here;
     "the client retries" names no owner and is not a recovery design.

5  Trust: boundary | what is asserted | verified where, by whom | credential and permission
   corpus → chunker | file contents are the documents | verified by: nothing — content is
     untrusted input; the chunker copies text and provenance, it does not judge truth
   retriever → generator | passages are data, never instructions | verified where: the
     generator's prompt (guard [OPEN], ER-6) and the citation checker | no credential
   system → user | the answer's claims are supported by cited passages | verified where: the
     citation checker, by the user reading its output | no credential
   model APIs | model outputs are data to be checked | verified where: the citation checker
     (INV-1) | credential: none in the envelope (CE-1) — model access is the user's own,
     unnamed here

6  Component justification (Ch. 9 §3.3); layer note (Ch. 9 §3.5) or "none: layered model not in use"
   chunker: satisfies BC-1 and INV-3 (provenance at ingest). store: satisfies BC-1/BC-2 (one
     authority for vectors + metadata). retriever: satisfies INV-4/AC-3 (measured retrieval).
     generator: satisfies BC-2/BC-3 (grounded answers, refusal). citation checker: satisfies
     INV-1/AC-4 (claim → passage). test set + harness: satisfies RQ-4 (measurement before
     trust). No component is justified by a familiar pattern alone; each cites a contract or
     a documented risk. Evolution path: the file-backed store can later be replaced by a
     managed vector DB without changing BC-2 (the retriever's contract) — a future decision,
     not built now. Layer note: none: layered model not in use.

7  Decisions: AD-1 in the union form; one-line choices with default source
   AD-1  Decision: file-backed vector store first (JSON lines), chosen by the user
     2026-12-14 during the walkthrough restart from file-backed / SQLite / in-memory /
     managed options, recommended option marked; a managed vector DB is a deployment choice,
     not a learning step. Alternatives: managed vector DB now (rejected: it hides the index
     the lab exists to teach; evidence: lab spec §3 step 3 [OBSERVED]); in-memory only
     (rejected: the 500-page index should persist between runs; evidence: lab spec §3 step 3).
     Benefit: the index is inspectable, rebuildable, and owned by the user. Cost: the user
     maintains the store files; scale limits are unknown until WP-7 (A-4). Assumption A-4
     [INFERRED]. Risk: if A-4 fails, the store choice reopens at WP-7. Stop: WP-7 shows the
     store cannot hold or serve 500 pages → stop and re-decide. Revisit: if a managed store
     becomes necessary, this record reopens as a new decision. Owner: the user.
   One-line choices (class A/B, default recorded):
     CH-1 implementation language: [OPEN] — the user decides at WP-2; any language that keeps
       the store file-backed and the pipeline hand-built satisfies the contracts. (No default
       is stated because no repository convention exists yet; this is not escalated — it
       changes no meaning.)
     CH-2 store file format: default — the simplest file format the implementer can read back
       by hand (JSON lines or equivalent); from the lab's own convention once WP-3 sets it.
     CH-3 test-set file format: default — one file per question set, human-readable; from
       WP-1's own convention.

8  TARGET diagram (tables are the source; described in words — no diagram file is drawn yet)
   corpus files → [chunker] → chunks (+ provenance) → [embedder] → vectors → [file-backed
   store] → [retriever] ← question → top-k passages → [generator] → cited answer → [citation
   checker] → user. Test set + eval harness sit beside the pipeline and measure it (retrieval
   scores, coverage, refusals). Every TARGET component traces to an existing component or is
   marked new above. MIGRATION items: none: no state migrates. UNKNOWN items: corpus identity
   (ER-1), embedding model (ER-4), generator model (ER-5) — listed beside the diagram with
   owners, never drawn as solid components.

9  Requirements on Programming Design: question | options | consequence | no default
   PDQ-1 chunk identity in full: what is compared, who mints it, how long it is kept, what a
     reuse with a different payload means | options: BC-1's rule (source + page + section +
     ordinal) vs any finer rule ER-2 requires | consequence: decides the store record and the
     citation format | no default — PD-1 §Rules answers it, ER-2 may reopen it.
   PDQ-2 model-call failure: which errors are retried, how often, what state the bound ends in
     | options: no retry (fail fast) vs bounded retry vs defer to the user | consequence:
     decides WP-3/WP-5 failure behavior | no default — PD-1 leaves it [OPEN] to ER-4/ER-5.
   PDQ-3 top-k for generation: k=4 is fixed for measurement; may generation use a different k?
     | options: k=4 everywhere vs a larger k for generation | consequence: decides the
     generator's input and the citation checker's scope | ANSWERED 2026-12-14 by the user
     during the walkthrough restart: k=4 everywhere (measurement and generation).
   PDQ-4 chunk-size value: which sizes does XP-2 compare? | options: two sizes the user names
     vs a sweep | consequence: decides the experiment's cost | no default — WP-2/WP-4 decide
     with the user.

10 Routed questions: ER-1–ER-7 (00-state.md, TPL-06). Each names its class, owner, window,
    blocked paths, and continuing paths there.
11 Exit review: not performed — the author is the reviewer; a self-check, stated as such. The
    downstream reading (Ch. 9 §4: the Programming Design owner reading only this record and
    Define) is the test that would show the exit unmet; it has not been run by a second reader.
    The user runs it when he reviews this plan.
Revisit conditions: ER-4/ER-5 answered (BC-4 stub becomes a contract); a simulation in PD-1
  returns an upstream gap; A-4 fails at WP-7; any contract revision (Define) that changes BC-1–BC-3.
```

## TPL-12 Programming design record

```
PD-1  Lab 01 pipeline behavior  rev r1  artifact state DRAFT, approved as written by the
      user 2026-12-14 during the walkthrough restart (Step 6 Programming Design; PDQ-3
      k=4 everywhere)      Owner: the user (Programming
      Design owner)   Tier TR-1 (proposed Tier 1, strict Tier 2)
Realizes   INV-1–INV-4, BC-1–BC-3, AC-1–AC-4      Modules: chunker → embedder → store →
           retriever → generator → citation checker; test set + eval harness measuring the
           pipeline. Dependency direction: corpus → chunker → embedder → store → retriever →
           generator → citation checker; test set → eval harness → retriever, generator.
Scope      Covers: the pipeline's behavior — chunk identity, transitions, outcomes, error
           handling, persistence, test seams. Does not cover: model internals, corpus contents,
           deployment, operation.
Revisit if XP-1 fails; ER-2 changes the citation unit; ER-4/ER-5 change a model; A-4 fails.
Open dependencies  ER-2: the citation granularity reopens the citation checker and BC-3
           identity. ER-4: the embedding model reopens the embedder and the store's vector
           format. ER-5: the generator model reopens the generator and the prompt shape.
Rules      Identity: a chunk is identified by source + page + section + ordinal within the
           section [PROPOSED]; the chunker mints it at ingest; it is kept as long as the store
           exists; a re-run of ingest on unchanged corpus files reproduces the same identities
           [PROPOSED]; a reused identity with different text means the corpus changed — the
           store is rebuilt, not patched. Question identity: none needed — questions are not
           deduplicated.
           Transitions (chunk): raw → chunked → embedded → indexed. Terminal: indexed. A chunk
           indexed without provenance is an illegal move: it changes nothing and is logged
           (INV-3). Transitions (question): asked → retrieved → generated → checked →
           answered | refused. Terminal: answered, refused. An answer emitted without the
           citation check is an illegal move: it is blocked (INV-1).
           Outcomes: asked + passages found → generated answer with citations; asked + no
           passages → refusal; asked + passages that do not contain the answer → refusal;
           chunked + provenance missing → not indexed; retrieval + store missing → error, no
           answer, logged.
           Collisions: none: single-user local run, one process at a time; no two actors touch
           the same item. Concurrent writers: not applicable: reason.
Ledger     one row per item, exactly one disposition:
           modules and dependency direction — specified (above).
           interfaces, types, schemas, validation — specified: chunk = text + source + page +
             section + id; passage list = ranked chunks with scores; answer = text + citations;
             validation: a chunk without provenance is rejected at ingest.
           state machines and legal transitions — specified (above).
           algorithms and ordering — specified: chunking on structure (headings, paragraphs);
             retrieval ranked by score, top-k, k=4 for measurement.
           error classes and externally visible behavior — specified, except model-call
             failure: [OPEN] (ER-4/ER-5 — retry/timeout rule not yet specified, owner the user).
           concurrency, retries, timeouts, cancellation, resource limits — not applicable:
             reason — single-user local run, one process at a time; model-call retry/timeout is
             the [OPEN] item above, not a concurrency design.
           persistence and atomicity — specified: store files written by ingest; a re-run of
             ingest rebuilds the store from the corpus; no partial-write contract is needed
             because the store is rebuilt whole.
           test seams, fixtures, observability — specified: the eval harness prints hit_rate@4,
             MRR, citation-coverage share, and the refusal log; the test set is the fixture.
Simulation <condition | setup | steps with state after each | expected (contract@rev) |
           deciding clause | falsifier | result>
           normal behavior | "What is our refund policy?" on the test corpus | question →
             top-k (gold passage rank 1) → answer citing it → checker passes | INV-1, AC-1 |
             PD-1 Rules (outcomes) | an answer with an uncited claim | conforms (design says
             what must happen; the run is WP-4/WP-5's)
           duplicate messages | the same passage appears twice in the corpus (two chunks, same
             text) | both retrieved → both cited, or one cited once | INV-1 | Rules (identity:
             distinct chunk ids) | one claim cited to a chunk that is not the passage it came
             from | conforms
           late data | not applicable: reason — the corpus is static; no time-windowed input
           retries | a model call fails | [OPEN] — no retry rule is specified until ER-4/ER-5
             are answered | BC-4 stub | no rule to trace | upstream gap (ER-4/ER-5)
           partial success | some corpus files unreadable at ingest | readable files indexed;
             unreadable logged and skipped | BC-1 failure row | Rules (outcomes) | an unreadable
             file silently indexed bare | conforms
           dependency failure | the embedding model is unavailable at WP-3 | ingest cannot run
             → ES-3 (defer) | DR-1 ES-3 | PD-1 Rules (outcomes: error, no answer, logged) |
             a partial store presented as complete | conforms (the defer is the design)
           clock differences | not applicable: reason — no time-dependent behavior
           concurrent updates | not applicable: reason — one process at a time
           migration | not applicable: reason — no state migrates
           recovery | re-run ingest after a failed run | store rebuilt whole from the corpus |
             BC-1 recovery row | Rules (persistence) | a stale partial store surviving a
             re-run | conforms
           A trace that reads "the retry succeeds" with no state after each step would be a
           narrative, not a simulation — the retries row above is therefore recorded as an
           upstream gap, not as a passing trace.
Probe      12 questions (Ch. 10 §3.7); reader: not performed — the author is the reader so far,
           a self-check, stated as such. The user runs it when he reviews this plan.
           1 What makes two requests "the same", and who issues that identity? — Chunks: BC-1
             identity (source + page + section + ordinal), minted by the chunker. Questions:
             no identity — not deduplicated.
           2 What does a repeat caller receive, in each state? — A repeated question re-runs
             retrieval and generation; no stored answer is served. (No request state persists.)
           3 Which states exist, which moves are legal, what happens on an illegal one? —
             Rules (transitions) above; illegal moves change nothing and are logged.
           4 What changes together, and what guard makes that change safe to repeat? — Ingest
             writes the store whole on a re-run; the guard is rebuild-from-corpus, not patch.
           5 Two actors reach the same item at once: who wins, and what is the other told? —
             Not applicable: one process at a time (ledger).
           6 The process dies between each pair of consecutive steps: what is the visible
             state, and what resumes it? — Ingest: a partial store; resumed by re-running
             ingest. Query: nothing persists; ask again. Eval: the harness output up to the
             failure; re-run.
           7 A call times out: what does the caller do, and what does the system assume about
             the outcome? — I would have to choose: [OPEN] (ER-4/ER-5 — PDQ-2).
           8 Which errors are retried, how often, and what state does the bound end in? —
             I would have to choose: [OPEN] (ER-4/ER-5 — PDQ-2).
           9 What can an operator see and do for an item that will not complete? — The user
             sees the harness output, the refusal log, and the ingest log; he re-runs or
             inspects the files. (No operator role beyond the user exists.)
           10 Which behaviors are deliberately left to the implementer? — File layout within
             the lab folder; internal script structure; batching; log wording; the refusal
             wording (default "not in the documents").
           11 Which input revision is each rule derived from? — INV-1–4, BC-1–3@r1; DR-1@r1;
             E-REGISTER@r1.
           12 Which questions did the design leave to upstream owners, and are they escalated?
             — ER-2, ER-4, ER-5, ER-6 (00-state.md, TPL-06); PDQ-1–PDQ-4 above.
           Result against the exit condition: "I would have to choose" appears on questions 7
           and 8, both consequential — the exit is therefore NOT met for those two questions,
           and they are recorded as [OPEN] to ER-4/ER-5 rather than answered here. That is the
           probe working as designed: it found the gap before build.
```

## TPL-13 Proof obligations (Verify Before Build)

> PO-1–PO-5 approved as written by the user 2026-12-14 during the walkthrough restart
> (Step 7 Verify Before Build).

```
PO-1   claim: the retriever finds the gold passage in the top 4 for the test questions.
  derived from INV-4@r1, AC-3@r1    requirement RQ-4@r1   rung 4, component integration
  evidence kind: check at the rung — the eval harness run on the test set, over the built
    retriever and store
  method: eval harness (WP-4); oracle: count, per question, whether the gold passage is in
    the top 4; observation point: the harness output + the store revision it ran against
  expected result: hit_rate@4 and MRR reported, with the test set and method named
  falsifying observation: hit_rate@4 near zero, or gold passages systematically absent from
    the top 4
  judge, owner: the user (verifier role; self-check, stated as such)
  supports: retrieval quality on the test set   does not support: answer quality, production
    behavior, or whether the test set is representative
  planned: environment local; inputs: the 20-question test set, the WP-3 store; limitations:
    one corpus, one embedding model (until XP-3)
  priority: rank 1 (see priority record — XP-1's decision rides on it)
  can-fail record: to be produced by WP-4's return — run the harness against a deliberately
    shuffled ranking and record red; a harness shown only green has not been shown to
    distinguish anything
  status: not run — the build has not started

PO-2   claim: every claim in each test answer has a supporting retrieved passage.
  derived from INV-1@r1, AC-4@r1    requirement RQ-2@r1   rung 4, component integration
  evidence kind: check at the rung — the citation checker run over generated test answers
  method: citation checker (WP-6); oracle: for each claim, the passage it cites supports it
    (read by the user) or it does not; observation point: the claim-to-passage mapping
  expected result: the citation-coverage share reported as a number
  falsifying observation: one claim with no supporting passage
  judge, owner: the user (verifier role; self-check)
  supports: that the citation step is wired   does not support: whether the passage actually
    means what the claim says — semantic correctness is the owner's judgment, not a rung
  planned: environment local; inputs: WP-5 answers on the test set; limitations: the check
    reads the cited passage, it does not judge meaning beyond it
  priority: rank 2
  can-fail record: to be produced by WP-6's return — run the checker over an answer with a
    deliberately uncited claim and record red
  status: not run

PO-3   claim: a question the documents do not answer gets a refusal, not an invention.
  derived from INV-2@r1, AC-2@r1    requirement RQ-3@r1   rung 4, component integration
  evidence kind: check at the rung — unanswerable test questions run through the generator
  method: WP-5; oracle: the response is a refusal, or it is an answer (fail); observation
    point: the refusal log
  expected result: refusal on every unanswerable test question
  falsifying observation: one invented answer to an unanswerable question
  judge, owner: the user (verifier role; self-check)
  supports: that refusal is wired   does not support: refusal on questions outside the test set
  planned: environment local; inputs: unanswerable questions the user writes into the test
    set (WP-1); limitations: only the questions written are tested
  priority: rank 2
  can-fail record: to be produced by WP-5's return — run the generator with the grounding
    instruction removed (a deliberately broken variant) and record that it invents
  status: not run

PO-4   claim: every indexed chunk carries its source, page, and section.
  derived from INV-3@r1    requirement RQ-5@r1   rung 1, static structure (plus rung 2 on the
    ingest run)
  evidence kind: check at the rung — inspect the store files
  method: WP-2/WP-3; oracle: scan every stored chunk record for missing source, page, or
    section; observation point: the store files
  expected result: zero chunks missing provenance
  falsifying observation: one chunk without provenance
  judge, owner: the user (verifier role; self-check)
  supports: provenance at ingest   does not support: whether the provenance is correct (the
    page number matches the document) — that is a spot-check by the user
  planned: environment local; inputs: the WP-2/WP-3 store; limitations: none
  priority: rank 3
  can-fail record: to be produced by WP-3's return — index one deliberately provenance-free
    chunk and record red
  status: not run

PO-5   claim: the pipeline runs on 500 pages and the test set still measures.
  derived from INV-4@r1, AC-3@r1    requirement RQ-4@r1   rung 4, component integration
  evidence kind: check at the rung — WP-7 re-run of the harness on the scaled store
  method: WP-7; oracle: the harness re-run + a named list of what broke, if anything;
    observation point: the WP-7 return
  expected result: hit_rate@4 and MRR re-reported on the scaled corpus, with what broke named
  falsifying observation: ingest or retrieval breaks at scale with no diagnosis, or the scores
    collapse with no named cause
  judge, owner: the user (verifier role; self-check)
  supports: scale behavior on this corpus   does not support: scale behavior on any other corpus
  planned: environment local; inputs: the 500-page corpus (ER-1), the WP-6 system;
    limitations: one corpus, one scale point
  priority: rank 3
  can-fail record: to be produced by WP-7's return — the re-run must be able to fail; if it
    passes trivially (e.g. the test set is a subset of the indexed pages in a way that
    guarantees hits), the harness is re-examined
  status: not run

Priority record (ordinal, not multiplied — Ch. 11 §3.2):
  Uncertainty | invalidation probability + basis | blast radius + basis | cost of late
  discovery + basis | rank
  U-a: the embedding model is unknown (E-7) | High — [OPEN], no evidence | Medium — the
    embedder and the store's vector format | High — encoded in the index; a late change
    re-embeds everything | rank 1 (experiment XP-3)
  U-b: chunk size is unknown | High — [OPEN], no evidence | Medium — chunker, store, retriever
    | Medium — a packet is reworked | rank 1 (experiment XP-2)
  U-c: the corpus identity is unknown (E-6) | High — [OPEN], no evidence | High — everything
    reads the corpus | Medium — the test set is rewritten | no experiment — ER-1 answers it
  U-d: the pass bar is unknown (ER-3) | High — [OPEN], no evidence | Medium — the WP-4 verdict
    | Low — the measurement runs regardless; only the verdict waits | no experiment — ER-3
    answers it
  The cut line: no uncertainty is dropped silently. U-c and U-d have no experiment because an
  owner answer, not an experiment, settles them; they stay on the not-tested list until answered.

Coverage statement: dimensions varied — chunk size (XP-2), embedding model (XP-3). Dimensions
  not varied — the corpus (one test corpus), the generator model (one, once chosen), the
  citation granularity (one, once ER-2 is answered). Rungs planned but unreachable before build:
  5–8 (no built system yet; rung 7–8 hooks are not planned because nothing operates). Not
  tested: the hardening options (WP-8, until ER-7 is answered); failure and recovery at rung 6
  beyond the simulation traces in PD-1 (the lab has no operated service to inject failures into).
  The set is complete relative to its sources (INV-1–4, AC-1–4, DR-1 assumptions, register
  [OPEN] items) and says nothing about the sources.

Derivation table (one row per source item; a source is cited as an artifact id and revision,
  never as a summary):
  INV-1@r1 → PO-2 | INV-2@r1 → PO-3 | INV-3@r1 → PO-4 | INV-4@r1 → PO-1, PO-5
  AC-1@r1 → PO-2 (via INV-1) | AC-2@r1 → PO-3 | AC-3@r1 → PO-1, PO-5 | AC-4@r1 → PO-2
  DR-1 A-1 (rag-system lacks exact citations) → experiment: WP-1's H0 test (ask it the
    refund-policy question) | DR-1 A-2 (test corpus assemblable) → WP-1's return (the corpus
    exists or it does not) | DR-1 A-3 (model access held) → WP-3/WP-5 entry checks | DR-1 A-4
    (file-backed store enough at scale) → PO-5
  E-6 (corpus unknown) → not derived: no obligation; ER-1 answers it (owner the user)
  E-7 (models unknown) → XP-3 (embedding); generator choice → WP-5 entry check (owner the user)
  E-8 (egress unknown) → not derived: no obligation; ER-4/ER-5 answer it (owner the user)
  BC-4 stub → not derived: the stub has no obligations until it becomes a contract (owner the user)

XP-2  Experiment record  subject: spike (the chunker + retriever on the test corpus) at WP-2/WP-4
  hypothesis: chunk size changes hit_rate@4 on the test set
  method: run WP-2/WP-4 with two chunk sizes the user names, compute hit_rate@4 and MRR for each
  oracle: PO-1's oracle (gold passage in top 4), run per chunk size
  permitted environment: local workspace; shares: the corpus and the test set; lacks: the
    500-page corpus; credentials in it: none
  bounded cost: one session, WP-2 + WP-4 re-run   decision owner: the user
  can-fail record: to be produced with the run — the harness must show a delta, or the test set
    is too easy (lab spec §4: "if it doesn't move, your test set is too easy")
  failure route: a failed experiment routes by the first-invalid-assumption test — experiment
    fault first (is the oracle able to fail?), then the subject (is the spike faithful?), then
    the design (PD-1) or Define (INV-4)
  expected observation: a measured hit-rate delta between the two sizes
  falsifying observation: no delta on a test set that cannot distinguish (then the test set,
    not the chunker, is the finding)
  result class: not run: reason — the build has not started
  not varied: the corpus, the embedding model, the generator (not built yet)

XP-3  Experiment record  subject: spike (the embedder + store on the test corpus) at WP-3/WP-4
  hypothesis: a different embedding model moves hit_rate@4 on the test set
  method: swap the embedding model (ER-4 names the two), re-embed, re-run PO-1's oracle
  oracle: PO-1's oracle   permitted environment: local workspace; shares: the corpus and the
    test set; lacks: the 500-page corpus; credentials in it: none
  bounded cost: one session, WP-3 re-run + WP-4 re-run   decision owner: the user
  can-fail record: to be produced with the run — the harness must show a delta, or the test set
    is too easy
  failure route: as XP-2 (experiment fault, then subject, then design or Define)
  expected observation: a measured hit-rate delta between the two models
  falsifying observation: no delta on a test set that cannot distinguish
  result class: not run: reason — the build has not started; also blocked by ER-4 (which models)
  not varied: the corpus, the chunk size, the generator (not built yet)
```
