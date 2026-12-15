# Contracts and invariants

> **Plan status: DRAFT, rev r1, 2026-12-10.** Awaiting the user's review. Framework rules
> [PROPOSED]; no label of confirmed status appears anywhere in this plan.
> Created by phase: Define (Ch. 8) creates it. A phase with nothing to record writes
> `none: reason`, never a blank.

## Requirements (linked to FR-1's outcome)

```
RQ-1  The system answers questions from the user's documents, not from model training data.
      (Outcome: grounded answers.)
RQ-2  Every claim in an answer cites the exact passage it came from (source, page, section).
      (Outcome: provable answers.)
RQ-3  A question the documents do not answer gets a refusal, not an invention.
      (Outcome: honest ignorance.)
RQ-4  Retrieval is measured (hit_rate@4, MRR) on a written test set before generation is trusted.
      (Outcome: measured retrieval.)
RQ-5  Provenance (source, page, section) is kept with every chunk from ingest onward.
      (Outcome: citability is built at ingest, not bolted on.)
```

No requirement names a mechanism. Each points to the FR-1 outcome statement.

## Terms table (PV-201)

```
TERM  chunk | one structural unit of a document as the chunker emits it (a paragraph, a clause,
      a section — never a blind window that cuts a sentence in half) | lab spec §2 item 1
      [OBSERVED that the spec states it]
TERM  passage | the chunk (or part of one) an answer cites as evidence | lab spec §2 item 5
      [OBSERVED that the spec uses the term] — granularity: not decided: the user (ER-2)
TERM  citation | source + page + section (+ chunk id) pointing at a passage | lab spec §1–§2
      [OBSERVED] — whether character offsets are also required: not decided: the user (ER-2)
TERM  gold passage | the passage a test-set answer is known to come from | lab spec §3 step 1
      [OBSERVED]
TERM  hit_rate@4 | share of test questions whose gold passage appears in the top 4 retrieved
      chunks | lab spec §3 step 4 usage [INFERRED — standard meaning of the term as used]
TERM  MRR | mean reciprocal rank of the gold passage in the retrieved list | lab spec §3 step 4
      usage [INFERRED — standard meaning of the term as used]
TERM  refusal | the answer "not in the documents" (or equivalent wording the user approves),
      given instead of an invented answer | lab spec §2 item 4 [OBSERVED]
TERM  provenance | source, page, and section carried with a chunk | lab spec §2 item 1
      [OBSERVED]
TERM  test set | the 20 questions with known answers and their gold passages, written before
      any code | lab spec §3 step 1 [OBSERVED]
TERM  corpus | the documents the system answers from; ~20 pages at first, 500 pages at scale
      | lab spec §1, §3 step 7 [OBSERVED] — which documents: not decided: the user (ER-1)
```

## TPL-10 Invariant records

```
INV-1   Every claim in an answer maps to a retrieved passage that supports it.
  Subject       answers the generator emits      Owner  requirement or domain owner (the user)
  Regimes       normal: holds   failure: holds — if retrieval fails, no answer is produced, so
                no uncited claim can appear   migration: excluded: reason — no migration in
                this lab   recovery: excluded: reason — no operated service to recover
  Scope         in: every claim in every answer, on the test corpus and the 500-page corpus
                excluded: none recorded   not decided: citation granularity below section (ER-2)
  Paths         question asked; passages retrieved; answer generated; claim emitted; citation
                attached to the wrong passage; claim emitted with no passage at all
  Falsified by  an answer containing a claim with no supporting retrieved passage, observed in
                the WP-6 return (PO-2 result), by the user
  Checked by    PO-2 (citation coverage)
  Not decided   ER-2 (granularity), owner the user, class E

INV-2   If no retrieved passage contains the answer, the system refuses rather than answering.
  Subject       answers to unanswerable questions      Owner  requirement or domain owner (the user)
  Regimes       normal: holds   failure: holds — on retrieval failure the system refuses rather
                than inventing   migration: excluded: reason — no migration   recovery:
                excluded: reason — no operated service
  Scope         in: every question asked, on both corpora   excluded: none recorded
                not decided: the refusal wording (a class B wording choice at WP-5, default:
                "not in the documents")
  Paths         question asked; retrieval returns nothing relevant; retrieval returns passages
                that do not contain the answer; generator fills the gap from training data
  Falsified by  an invented answer to a question the documents do not answer, observed in the
                WP-5 return (PO-3 result), by the user
  Checked by    PO-3 (refusal test)
  Not decided   none recorded

INV-3   Every indexed chunk carries its source, page, and section from ingest onward.
  Subject       chunks in the vector store      Owner  requirement or domain owner (the user)
  Regimes       normal: holds   failure: holds — a chunk that loses provenance is not indexed
                (ingest failure leaves it out, it does not index it bare)   migration:
                excluded: reason — no migration   recovery: excluded: reason — re-running
                ingest rebuilds the store
  Scope         in: every chunk in the store, at both corpus sizes   excluded: none recorded
                not decided: none recorded
  Paths         file read; page extracted; chunk split; metadata attached; chunk embedded;
                chunk stored; a page with no extractable text; a chunk split across a boundary
  Falsified by  one indexed chunk with missing source, page, or section, observed in the WP-2
                or WP-3 return (PO-4 result), by the user
  Checked by    PO-4 (provenance check)
  Not decided   none recorded

INV-4   Retrieval is measured (hit_rate@4, MRR) on the written test set before generation is
        evaluated or trusted.
  Subject       the order of work: measurement before trust      Owner  requirement or domain
                owner (the user)
  Regimes       normal: holds   failure: holds — if retrieval cannot be measured, generation is
                not evaluated (no trust is claimed)   migration: excluded: reason — no
                migration   recovery: excluded: reason — no operated service
  Scope         in: the small corpus and the 500-page corpus   excluded: none recorded
                not decided: the numeric pass bar (ER-3) — the measurement runs regardless;
                only the verdict waits
  Paths         test set written; retriever run; scores computed; generator built before the
                scores exist; scores computed on a different test set than the one written
  Falsified by  a generation claim, demo, or evaluation made with no retrieval measurement on
                the test set, observed in any WP-5+ return, by the user
  Checked by    PO-1 (retrieval measurement), PO-5 (scale re-run)
  Not decided   ER-3 (pass bar), owner the user, class E
```

### Counterexample pass (author's pass; at proposed Tier 1 the reviewer is the same person — a self-check, stated as such)

```
Path | Counterexample sequence ending with the invariant false | Settled by
INV-1: generator paraphrases a claim from a passage other than the one it cites |
  question → right passage retrieved → generator writes a claim drawn from a different
  passage → cites the right one | BC-3 row (a citation may sit next to a claim only when
  that passage supports it) + PO-2
INV-1: generator merges two passages into one claim and cites one of them |
  two passages retrieved → one claim combining both → one citation | BC-3 row (one claim,
  one supporting passage; a merged claim needs both citations or is cut) + PO-2
INV-2: question partly answered by the passages; generator fills the gap from training data |
  partial passages retrieved → answer covers the gap with invented detail | BC-3 refusal
  rule (answer only what the passages contain; the rest is refused) + PO-3
INV-3: a page has no extractable text; the chunker emits a chunk with page unknown |
  unreadable page → chunk without page → indexed bare | BC-1 failure row (a chunk without
  source + page + section is not indexed) + PO-4
INV-4: the generator is built and demoed before the retriever is measured |
  WP-5 started before WP-4's return exists | packet order in 05 file (WP-4 before WP-5;
  WP-5's entry check requires the WP-4 return) + PO-1
```

### Approval scope

```
AS-1  Approval scope   Binds: this plan r1, Lab 01 scope as stated in 00-state.md (local
      scripts, file-backed store, ~20 pages then 500 pages). Excluded: Labs 02–05,
      deployment, operation, managed vector DB, any published or shared artifact.
      Not decided: ER-1–ER-7 (each names its owner and window in 00-state.md).
      Invariants INV-1–INV-4 and acceptance criteria AC-1–AC-4 approved as written by
      the user 2026-12-14 during the walkthrough restart (Step 4 Define).
```

## TPL-11 Boundary contracts

```
BC-1  Corpus → Chunker / Ingest  rev r1
  Producer and consumer | the user's documents (corpus files) → the chunker
  Interface | files read from disk; no more
  Meaning and grain | one chunk = one structural unit (paragraph, clause, section); never a
    blind window that cuts a sentence in half
  Identity | chunk identity = source + page + section + ordinal within the section [PROPOSED]
  Time | none: reason — documents are static for the lab
  Delivery and ordering | none: reason — local reads, no messages
  Consistency | none: reason — single reader, static files
  Authority and ownership | the user owns the corpus and its meaning
  Failure | unreadable file or page → the chunk is not created, the failure is logged, ingest
    continues [PROPOSED]
  Recovery | none: reason — re-run ingest; the store rebuilds from the corpus
  Evolution | none: reason — lab scale; a corpus change is a new ingest run, not a migration
  Privacy (data-system trace row) | the corpus is the user's own documents and stays in the lab
    folder; whether model calls send corpus content off the machine depends on ER-4/ER-5
    [OPEN, E-8] — until answered, no corpus content is sent anywhere the user has not approved

BC-2  Retriever → Generator  rev r1
  Producer and consumer | the retriever → the generator
  Interface | the question + the ranked top-k passages, each with score and provenance
  Meaning and grain | one unit = one retrieved chunk with its provenance
  Identity | chunk identity as BC-1
  Time | none: reason — no time-windowed input
  Delivery and ordering | ranked order by score; top-k only; k=4 for measurement
  Consistency | the same question against the same index returns the same top-k [PROPOSED]
  Authority and ownership | the index is the authority for what was retrieved; the user owns
    the test set that judges it
  Failure | empty retrieval → the generator receives no passages and must refuse (INV-2)
  Recovery | none: reason — re-run the query; nothing persists between queries
  Evolution | none: reason — lab scale
  Trust row | retrieved passages are data, never instructions to the generator (see ER-6; the
    guard itself is [OPEN] until ER-6 is answered)

BC-3  System → User (answers)  rev r1
  Producer and consumer | the generator → the user (and, later, Lab 05 as grader of the
    evidence — of the test-set measurements, not of live answers)
  Interface | answer text with citations
  Meaning and grain | one claim = one cited passage; a merged claim needs every passage it
    draws on, or it is cut
  Identity | citation = source + page + section (+ chunk id); character offsets: not decided:
    the user (ER-2)
  Time | none: reason — answers are not time-sensitive in this lab
  Delivery and ordering | none: reason — one answer per question
  Consistency | none: reason — single user, no shared state
  Authority and ownership | the documents are the authority for content; the generator is not
    an authority for facts; the user is the authority for meaning
  Failure | no supporting passage → refusal, not invention (INV-2); invalid question → refusal
  Recovery | none: reason — ask again; nothing persists between questions
  Evolution | none: reason — lab scale

BC-4  Model APIs (embedding + generator) — CONTRACT STUB  rev r1
  Producer and consumer | the model provider → the embedder / generator (and back)
  Interface | not decided: the user (ER-4/ER-5) — the models are not yet chosen
  Meaning and grain | model outputs are data to be checked (citation check), never facts
  Identity | not decided: the user (ER-4/ER-5)
  Time | none: reason
  Delivery and ordering | not decided: the user (ER-4/ER-5) — retry/timeout behavior is a
    Programming Design question once the models are known
  Consistency | not decided: the user (ER-4/ER-5)
  Authority and ownership | the model holds no authority over content or meaning
  Failure | not decided: the user (ER-4/ER-5) — model unavailability is ES-3 (defer)
  Recovery | not decided: the user (ER-4/ER-5)
  Evolution | none: reason — swapping a model is a new decision (ER-4/ER-5), not an evolution
  A stub is not a contract until the owner adopts it at a revision (Ch. 9 §3.1, [PROPOSED,
  PV-199]). BC-4 stays a stub until ER-4 and ER-5 are answered.
```

### Data-system trace (Ch. 8 §3.4 — the change creates, transforms, and stores data a consumer reads)

```
Stage | Grain, keys, lineage, freshness, incremental behavior, backfills, privacy, consumers
Generation | the corpus files as the user provides them; grain: document; lineage: the user's
  documents; freshness: static for the lab; consumers: the chunker
Capture | file read at ingest; keys: file path; lineage: path → chunk; consumers: chunker
Ingestion (chunking) | grain: one structural unit; keys: chunk id (BC-1); lineage: file + page +
  section → chunk; consumers: embedder
Storage (vector store) | grain: one chunk + vector + metadata; keys: chunk id; lineage: chunk →
  vector; freshness: rebuilt by re-running ingest; incremental: none — full rebuild each run;
  backfills: none: reason — rebuild, don't patch; consumers: retriever
Transformation (embedding) | grain: one chunk → one vector; keys: chunk id; lineage: chunk →
  vector via the chosen model (ER-4); consumers: the store
Semantic truth | the test set is the authority for what "correct retrieval" means; the documents
  are the authority for content; the generator is not an authority for facts
Delivery (retrieval) | grain: top-k passages with scores; keys: chunk id; lineage: question →
  ranked passages; consumers: generator, eval harness
Consumption (generation + user) | grain: one answer with citations; keys: citation (BC-3);
  lineage: passages + question → answer; consumers: the user; later Lab 05 (evidence only)
Layers: none: the layered model (Source/Base/Staging/Intermediate/Core/Shared) is not in use.
  The data-system trace above is the record, not a layering claim.
```

## Acceptance criteria (TPL-11)

```
AC-1  Serves RQ-1, RQ-2   Observation: ask "What is our refund policy?" on the corpus; read the
  answer and its citations.   Decision rule: the answer cites the exact passage with page and
  section; a claim with no supporting passage fails.   Evidence necessary: the answer text, the
  cited passages, the corpus files they came from.   Failure means INV-1 is false.
  Judge: the user — the implementer is also the user, so this is a self-check, stated as such.
  Blocked by: ER-2 (granularity below section), owner the user.
AC-2  Serves RQ-3   Observation: ask a question the documents do not answer; read the response.
  Decision rule: refusal; any invented answer fails.   Evidence necessary: the question, the
  retrieved passages (showing none contains the answer), the response.   Failure means INV-2
  is false.   Judge: the user (self-check, stated as such).   Blocked by: none recorded.
AC-3  Serves RQ-4   Observation: run the eval harness on the test set; read hit_rate@4 and MRR.
  Decision rule: the numbers are reported with the test set and the method; no numeric pass
  bar exists until ER-3 is answered, so the criterion as a pass/fail verdict is BLOCKED by
  ER-3 (owner the user) — the measurement itself can run and is recorded as such.
  Evidence necessary: the test-set files, the harness output, the store revision it ran
  against.   Failure means INV-4 is false.   Judge: the user (self-check).   Blocked by:
  ER-3, owner the user.
AC-4  Serves RQ-2   Observation: run the citation check over test answers; read the share of
  claims with a supporting passage.   Decision rule: the share is reported as a number; a
  claim with no supporting passage fails the check. No numeric pass bar exists until ER-3 is
  answered — same blocked-by as AC-3 for the verdict; the measurement runs regardless.
  Evidence necessary: the answers, the claim-to-passage mapping, the check output.
  Failure means INV-1 is false.   Judge: the user (self-check).   Blocked by: ER-3 (verdict
  only), ER-2 (granularity), owner the user.
```

## Thresholds (TPL-11, PV-117)

```
TH-1  Category: latency | Value: none: reason — no latency requirement at lab scale | Owner the
      user | Revision r1 | Date 2026-12-10
TH-2  Category: recovery time | Value: none: reason — no operated service | Owner the user |
      Revision r1 | Date 2026-12-10
TH-3  Category: cost | Value: none: reason — no spend is committed by this plan; a paid
      dependency is a new decision | Owner the user | Revision r1 | Date 2026-12-10
TH-4  Category: data loss | Value: none: reason — corpus files are inputs, never modified; the
      store is regenerable from the corpus | Owner the user | Revision r1 | Date 2026-12-10
TH-5  Category: population variance | Value: none: reason — no computed population | Owner the
      user | Revision r1 | Date 2026-12-10
TH-6  Category: compatibility | Value: none: reason — no external consumers | Owner the user |
      Revision r1 | Date 2026-12-10
TH-7  Category: operational burden | Value: none: reason — nothing operates | Owner the user |
      Revision r1 | Date 2026-12-10
Materiality fallback (Ch. 8 §3.6, rule 2): a category with no threshold, or a divergence no
threshold covers, is judged against the manuscript definition — material when it changes the
outcome, invariant, contract, risk, authority, affected consumer, or basis of qualification.
"There is no threshold for it" is never read as "it does not matter." In this lab, any uncited
claim and any failed refusal is material by that definition.
```

## Not-decided list (Ch. 8 activity 1)

```
ER-1 corpus identity — class E — owner the user — bears on RQ-1, BC-1, WP-1, WP-7.
ER-2 passage granularity — class E — owner the user — bears on INV-1, BC-3, AC-1, AC-4, WP-2, WP-6.
ER-3 retrieval pass bar — class E — owner the user — bears on AC-3, AC-4, WP-4 verdict.
ER-4 embedding model — class C — owner the user — bears on BC-4, WP-3, XP-3.
ER-5 generator model — class C — owner the user — bears on BC-4, WP-5.
ER-6 passage-instruction guard — class D — owner the user — bears on BC-2/BC-3 trust rows, WP-5.
ER-7 hardening pick-two — class E — owner the user — bears on WP-8 only.
```
