# Decisions

> **Plan status: DRAFT, rev r1, 2026-12-10.** Awaiting the user's review. Framework rules
> [PROPOSED]; no label of confirmed status appears anywhere in this plan.
> Created by phase: Decide (Ch. 7) creates it. A phase with nothing to record writes
> `none: reason`, never a blank.

## TPL-09 Decision record

```
DR-1  Decision record  rev r1  artifact state DRAFT; provisional on: ER-1 (corpus identity),
      ER-4 (embedding model), ER-5 (generator model) — the decision's assumptions name them;
      the record is DRAFT until the user reviews it, and never CURRENT on a provisional item.
Authority   the user (decision authority, RH-1); source: the user's request of 2026-12-10 and
            the lab series he owns. Approval recorded as an artifact revision: approach O-3
            (build from scratch, small version first) chosen by the user himself on
            2026-12-14 during the plan walkthrough restart, and DR-1 approved as written
            by the user the same evening; contracts, architecture, and work packets still
            await their own review.
Question    Build Lab 01 from scratch (small version first), or reuse/combine what exists?
Scope       What the approval would bind: the strategy in the Decision field, at this revision,
            on the assumptions A-1–A-4 and evidence E-1–E-8 as cited. Not approved: the
            contracts (03 file), the architecture (04 file), the work packets (05 file), or any
            deferred item — each needs its own review.
Review      None yet. The drafter is the reviewer so far — a self-check, stated as such. The
            user's review is the exit review.   Tier TR-1 (proposed Tier 1, strict Tier 2).
Deferred    ER-4 embedding-model choice → WP-3, Programming Design owner (the user), class C.
            ER-5 generator-model choice → WP-5, Programming Design owner (the user), class C.
            ER-7 hardening pick-two → WP-8, decision authority (the user), class E.
            ER-6 passage-instruction guard → WP-5, architectural owner (the user), class D.
            ER-2 passage granularity → WP-2, requirement owner (the user), class E.
            ER-3 pass bar → WP-4 return review, requirement owner (the user), class E.
            ER-1 corpus identity → WP-1, requirement owner (the user), class E.
Inputs      FR-1@r1, TR-1@r1, E-REGISTER@r1 (E-1–E-8), OS-1@r1.   Dependents none yet — Define
            (03 file) will cite this record's id and revision.
Decision    Build Lab 01 from scratch, small version first: a ~20-page test corpus with a
            20-question test set written before any code, a structure-respecting chunker, a
            file-backed vector store, a measured retriever, then a grounded generator with a
            citation check; scale to 500 pages only after the small version measures. (Chosen
            option O-3.)
Alternatives
  O-1 Do nothing — rejected: it leaves the questions unanswered and the lab series without
      its foundation; the consequence is [OPEN] in magnitude but the direction is clear from
      the user's request to start. Evidence: FR-1 outcome; user's request 2026-12-10.
  O-2 Configure/reuse rag-system as-is — rejected as the lab outcome: it has no
      exact-passage citations [INFERRED, CL-6]; kept as the reference to compare against and
      as the H0 test (A-1). Evidence: E-2, CL-6.
  O-3 Build from scratch, small version first — CHOSEN. Evidence: syllabus philosophy
      (build-the-small-version-first) [OBSERVED, series note]; lab spec §3 steps [OBSERVED].
  O-4 Combine (reuse rag-system retrieval, build citations new) — deferred, not rejected:
      reusability is [OPEN] (no read of that repo was made); becomes the fallback if A-1
      fails or XP-1 fails. Evidence: E-2; the reuse read is unattempted, not failed.
  O-5 Defer — rejected: the series note fixes 01 first and labs 02–04 build on retrieval.
      Evidence: series note "Order to do them" [OBSERVED].
  O-6 Purchase a managed RAG service — not evaluated: budget; the lab's purpose is learning
      to build RAG, so a purchase would not serve the outcome. Evidence: FR-1 outcome.
Benefit     Serves the Outcome directly: the user learns RAG by building each piece (ingest,
            embed/index, retrieve, generate, cite) and ends with a system that can prove its
            answers come from his documents. Evidence label: [INFERRED] — the benefit follows
            from the syllabus philosophy (build-the-small-version-first), not from an observation.
Cost        Solo time across eight work packets (WP-1–WP-8); the file-backed store is throwaway
            as a deployment choice (a managed store would be a later decision, not built now);
            the small-version scripts may be rewritten at scale (WP-7). What is closed off:
            nothing permanently — rag-system remains available as a reference and O-4 remains
            a live fallback.
Assumption  A-1 rag-system-GPT-OSS does not already cite exact passages. Label [INFERRED]
            (CL-6). Source: lab spec §1, series note. Where tested: WP-1 — ask it the
            refund-policy question and check for an exact-passage citation. Owner: the user.
            Check date: WP-1 return review. Test confirmed by the user 2026-12-14 during
            the walkthrough restart (chosen over skipping it).
            A-2 a ~20-page test corpus can be assembled from documents the user knows well.
            Label [OPEN] (E-6). Source: lab spec §3 step 1. Where tested: WP-1. Owner: the
            user (ER-1). Check date: WP-1 start.
            A-3 embedding and generator model access the build needs is already held by the
            user. Label [OPEN] (E-7, E-8). Source: none — no source states it. Where tested:
            WP-3 (embedding), WP-5 (generator). Owner: the user (ER-4, ER-5). Check date:
            WP-3 start.
            A-4 a file-backed store is enough for 500 pages at lab scale. Label [INFERRED]
            (lab spec §3 step 3: "start with an in-memory or file-backed store"). Source:
            lab spec. Where tested: WP-7 scale run. Owner: the user. Check date: WP-7
            return review.
Risk        If A-1 fails (rag-system already cites exact passages), the lab's point weakens:
            action — switch to O-2/O-4 (ES-4); the user decides, this record reopens. If A-2
            fails, narrow scope to what exists (ES-2). If A-3 fails, defer the gated packet
            (ES-3). If A-4 fails, the store choice reopens at WP-7 and a managed vector DB
            becomes an option then, as a new decision — not built silently.
Stop        Observation: XP-1's falsifying observation — the retriever cannot find the gold
            passage in the top 4 for most test questions on the small corpus, or gold passages
            are systematically missed. Artifact: WP-4 return (PO-1 result + can-fail record).
            Observer: the user, reading the return. Action: stop — do not build the generator
            on unworkable retrieval. Authority who acts: the user. Watch route: WP-4 return
            review; ES-1.
Revisit     Observation: ER-3 is answered with a number the small version misses, or A-1 fails
            (H0 holds). Artifact: the ER-3 answer record, or the WP-1 return. Observer: the
            user. Action: the user re-examines this decision and may reaffirm it or switch to
            O-4 (combine). Watch route: WP-1 return review (A-1), WP-4 return review (ER-3).
Attachment 1  Evidence disposition — every register item read for this decision:
            E-1 (outcome) used for Decision, Benefit. E-2 (baseline) used for Alternatives
            O-2/O-4 and ER-3; its numbers are a comparison point, not a bar. E-3 (empty
            starter) used for Cost (everything is built). E-4 (syllabus mapping) used for
            Decision (Phase 11 home). E-5 (Dataquest) read, not used: a companion, not a
            dependency. E-6 (corpus unknown) used for A-2, ER-1. E-7 (models unknown) used
            for A-3, ER-4/ER-5. E-8 (egress unknown) used for TR-1 raise condition; read, not
            used for the strategy itself.
Attachment 2  Shared premises, true for every option, each labeled:
            SP-1 the user learns by building the small version first [INFERRED — syllabus
            philosophy, series note]. SP-2 retrieval quality decides answer quality
            [INFERRED — lab spec §2 model answer]. SP-3 a confident answer with no supporting
            passage is a failure, not a success [INFERRED — lab spec §2 item 4]. SP-4 document
            content is untrusted input [INFERRED — lab spec §3, seven-gate framework draft].
            A false shared premise makes every option wrong at once; SP-1 is the premise this
            whole lab rests on, and Learn (Ch. 17) will judge it after WP-8.
```

### PV-129 test (Decide or Architect) — applied to the choices this record touches

- Build-from-scratch vs reuse (O-3 vs O-2/O-4): reversing it would invalidate Define artifacts
  (scope, invariants INV-1–INV-4 are written for a built pipeline) → **Decide**. Recorded here.
- File-backed store first vs managed vector DB: reversing it would change BC-1/BC-2 (what the
  store is, who reads it) → **Decide**. Recorded here (DR-1 Decision field; AD-1 in 04 file
  carries the architecture side).
- Chunk-size value, top-k value, retry counts: reversible without changing a contract →
  **Programming Design** (PD-1) or local log. Not decided here.
- Which embedding/generator model: reverses no contract by itself (BC-4 is a stub either way),
  but changes behavior the design specifies → **Programming Design**, deferred (ER-4/ER-5).
