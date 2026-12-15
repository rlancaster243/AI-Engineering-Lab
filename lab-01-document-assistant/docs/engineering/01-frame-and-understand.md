# Frame and Understand: tier record, Frame record, claims, evidence register

> **Plan status: DRAFT, rev r1, 2026-12-10.** Awaiting the user's review. Framework rules
> [PROPOSED]; no label of confirmed status appears anywhere in this plan.
> Created by phase: Frame (Ch. 5) creates TPL-02 and TPL-07; Understand (Ch. 6) creates
> TPL-03 and TPL-08. A phase with nothing to record writes `none: reason`, never a blank.

## TPL-02 Tier record

```
TR-1  rev r1  change: Lab 01 — Document Assistant, whole build (WP-1–WP-8 as one change:
      local scripts, local file-backed store, test corpus then 500 pages; reviewed, released,
      and reverted together as the lab)
Q1  alters meaning, authority, identity, compatibility, lifecycle, failure behavior, or recovery
    of anything with consumers?   yes, narrowly: Lab 05 (the capstone, same owner) will consume
    this lab's test set and measurements as the evidence base it grades. The consumer is the
    user himself in a later lab, inside the same project — no consumer outside the team or
    repository, no money, safety, legal, or privacy effect. Consequence not substantial.
    If yes: not Tier 1; Tier 3 if the consequence is substantial — not substantial here.
Q2  adds or changes an interface, persisted state, or a dependency?   yes: adds a file-backed
    vector store (persisted state, local files) and dependencies on an embedding model and a
    generator model. If yes: at least Tier 2.
Q3  reaches security, migration, reliability, or operations substantially, or is a new system?
    no: a new system, but a local learning lab with no operated service, no migration, and no
    reliability or operations reach beyond the user's own machine. A new system counts only
    when its consequences are substantial (Ch. 2 §3.5 reading, [PROPOSED, PV-121]).
Q4  reversible, with a stated recovery path and known blast radius?   yes: reversible by
    deleting the lab folder's files; recovery path is re-running ingest from the corpus;
    blast radius is the lab folder (nothing is published, shared, or operated).
Q5  kept low because "mechanical"?   no: the lowering is proposed on reversibility, local-only
    state, and a single consumer (the user), not on a mechanical-equivalence claim.
Substantial (Q1, Q3) [PROPOSED, PV-121]: any of irreversible data loss or exposure; a consumer
  outside the team or repository; a money, safety, legal, or privacy effect; a change to identity
  or authority. None applies here.
Result       Tier 2 — the highest tier any answer indicates (Q1, Q2).
Tier         PROPOSED Tier 1 (small, reversible solo learning lab), unconfirmed.
             Consequence chosen against: local files only; the only consumer is the user
             himself (including Lab 05 as his own later lab); nothing is published, shared,
             operated, or depended on by anyone else; no new paid service is introduced;
             model calls, if any, use access the user already holds.
Raise if     a consumer outside the user appears; any artifact is published, shared, or
             operated; a paid dependency is introduced; state leaves the lab folder; a
             model call sends corpus content somewhere the user has not approved.
Chosen by    the drafting agent (proposing only — an agent proposes and never confirms,
             Ch. 2 §3.5)   Date: 2026-12-10
Baseline     touches no baseline invariant, contract, or identity: there is no prior Lab 01
             baseline; rag-system-GPT-OSS is a reference implementation, not a baseline this
             change inherits a floor from. Its numbers are a comparison point (DR-1), not a
             contract.
If below Result  Assumption: persisted state is local files in the lab folder only; the only
                 consumer of any artifact is the user himself; nothing is published, shared,
                 operated, or depended on by anyone else; no new paid service is introduced.
                 Check date: 2026-12-17, or at WP-1 start, whichever is first.
                 Who may confirm: the decision authority (the user), in a recorded artifact.
Confirmed    proposed, unconfirmed. Only the decision authority confirms a lowering, in a
             recorded artifact; a chat remark is not that artifact.
Waiting      irreversible or outward-facing steps are held at the stricter tier (Tier 2) until
             confirmed. This plan contains no irreversible or outward-facing step: every
             packet step is a reversible local file write. Read-only and reversible steps may
             proceed at the proposed tier once the user has reviewed the plan.
Reconfirmed  (one line per review; none yet)
```

## TPL-07 Frame record and option set

```
FR-1  Frame record  rev r1  artifact state DRAFT; review scope: none yet (no reviewer other
      than the drafter; the user's review is the exit review, a self-check, stated as such)
Tier        TR-1 (proposed Tier 1, strict Tier 2)     Frame bound: the planning bound is this
            plan itself — one drafting pass, 2026-12-10, set by the user asking for the plan
            in the voice call.
Request     the user's voice request, 2026-12-10: "draft the plan to outline how I should start
            the first project for AI Engineering... let's start with project one", followed by
            the direction to follow the Engineering Fidelity framework from BRAIN to create
            the plan to build it. Recorded as received in the parent agent's handoff; the
            request text is the handoff record, not a paraphrase in this file.
            Claims in the request, split per Ch. 5 §3.2:
            P-1 [OBSERVED] the user wants a plan to start project one of the AI Engineering
                series. P-2 [OBSERVED] the plan should follow the Engineering Fidelity
                framework's steps. S-1 solution proposal: build Lab 01 by the framework's
                phases through Plan and Handoff — logged; becomes option O-3. A-1 premise
                claim: the framework's steps apply to a learning lab — UNVERIFIED as a
                premise about the world; the plan tests it by applying the steps, and the
                Learn phase (Ch. 17) will record whether the fit held.
```

### The scenario (Lab 01 solo-artifact voice)

A company hands you 500 pages of its documents — policies, handbooks, contracts. Someone asks:
"What is our refund policy?" Your system should retrieve the relevant passages, generate an
answer based on those documents, and show exactly where the information came from — page and
passage, not a vague "according to the documents." The question this lab answers: **how do you
make an LLM answer from *your* documents instead of from its training data — and prove it did?**

### The model answer (up front)

RAG is three systems bolted together, and the retrieval is the engineering — the generation is
the easy part. (1) **Ingest:** split documents into chunks that respect structure; keep source,
page, and section with every chunk — lose provenance at ingest and you can never cite later.
(2) **Embed and index:** vectors + metadata in a store; the embedding model is a choice with
measurable consequences — test it, don't assume it. (3) **Retrieve:** embed the question, fetch
the top-k, and *show your work* — the retrieved passages are the evidence. (4) **Generate with
grounding:** question *plus* retrieved passages, answer only from them, say "not in the
documents" when the answer isn't there; a confident answer with no supporting passage is a
failure. (5) **Cite:** every claim maps to a passage; a claim with no passage gets cut.
Load-bearing distinction: **retrieval quality decides answer quality.** Measure retrieval first
(hit rate, MRR), then measure answers.

```
Problem     A person with 500 pages of documents cannot get a question answered from those
            documents with the exact passage shown as evidence; answers come from memory,
            hand-searching, or a model's training data, none of which cites the passage.
            No component named.
Consequence If nothing changes, questions about the documents keep being answered without
            evidence, and the user does not learn RAG by building it — the lab series has
            no foundation. Magnitude: [OPEN] — unmeasured; the cost is the user's time and
            an unbuilt skill.
Outcome     When done: asking "What is our refund policy?" returns an answer grounded in the
            documents, every claim citing its exact passage (source, page, section); a
            question the documents do not answer gets a refusal, not an invention; retrieval
            is measured (hit_rate@4, MRR) on a written 20-question test set; the corpus
            scales to 500 pages.
Why now     Lab 01 is the foundation of the five-lab series — labs 02–05 each build on
            retrieval — and the user asked on 2026-12-10 to start fleshing out plans for the
            series, beginning with project one.
Boundary    In: Lab 01 only — local scripts, local file-backed store, ~20-page test corpus
            then 500 pages, in the lab folder. Out: Labs 02–05; deployment; operation;
            managed vector DB; any published or shared artifact.
            May decide: chunking rules, embedding-model choice (by measurement), chunk-size
            experiments, test-set wording, file layout, internal structure.
            Routes to owners: meaning questions → requirement owner (the user, ER-1–3, ER-7);
            boundary/trust questions → architectural owner (the user, ER-6); program-behavior
            questions → Programming Design owner (the user, ER-4–5).
Authority   the user — one named person; the holder is the requester and the owner of the
            lab series (vault notes, lab folder). Lookup: the request names no separate
            authority; the recorded ownership is the user's own series and folder, searched
            by the vault notes and the lab folder (two methods: vault search, folder listing).
            Confirmation: unrecorded — this plan is the draft awaiting his review; changes
            to this Frame are approved by the same person, in a recorded artifact.
Constraints K-1 build-from-scratch-first, stdlib / minimal dependencies, no framework until
            the pipeline is correct by hand; kind: conventional; source: syllabus philosophy
            (rohitg00/ai-engineering-from-scratch) and the series note [OBSERVED].
            K-2 small version first (~20 pages) before scaling to 500; kind: conventional;
            source: lab spec §3 [OBSERVED]. K-3 no new paid service without a decision;
            kind: organizational; source: this plan [PROPOSED]. K-4 corpus stays local;
            kind: organizational; source: this plan [PROPOSED].
Questions   Q1 outcome requested: a Document Assistant that answers from the user's own
            documents with exact citations (see Outcome). Q2 ambiguous terms: "passage"
            (granularity — ER-2), "exact citation" (page + section vs offsets — ER-2),
            "500 pages" (which documents — ER-1), "good enough" retrieval (pass bar —
            ER-3). Q3 evidence distinguishing problem from explanation: the test set
            separates them — if retrieval finds the gold passages and answers still fail,
            the problem is generation; if retrieval misses, the problem is retrieval. Q4
            constraints: see K-1–K-4; all conventional/organizational, none physical or
            contractual. Q5 competing hypothesis H0: rag-system-GPT-OSS already answers
            well enough that a new build adds nothing — [INFERRED] ruled out only if it
            already cites exact passages; the observation that decides it is asking it the
            refund-policy question (DR-1 assumption A-1). Q6 failure invalidating the
            approach: retrieval cannot find the right passages on the small corpus even
            with structure-respecting chunking — then no generator can answer from the
            documents. Q7 testable in a constrained lab: yes — XP-1 below. Q8 stop/narrow/
            defer/configure: see ES-1–ES-4 in the option set.
Experiment  XP-1 <hypothesis: structure-respecting chunking + file-backed retrieval finds the
            gold passage in the top 4 for most of the 20 test questions; method: build the
            chunker, embedder, store, and retriever on ~20 pages (WP-1–WP-4), run the 20
            questions, compute hit_rate@4 and MRR; permitted environment: local workspace,
            model access already held, no live credentials; bounded cost: WP-1–WP-4, one
            build pass each; expected observation: hit_rate@4 at or near the rag-system
            reference 0.875; falsifying observation: hit_rate@4 near zero, or gold passages
            systematically missed; decision owner: the user>
Routed      U-1 which documents form the corpus → ER-1, class E, owner the user; U-2 what
            counts as a passage → ER-2, class E, owner the user; U-3 the retrieval pass bar
            → ER-3, class E, owner the user; U-4 which embedding model → ER-4, class C,
            owner the user; U-5 which generator model → ER-5, class C, owner the user; U-6
            the passage-instruction guard → ER-6, class D, owner the user; U-7 which two
            hardening options → ER-7, class E, owner the user (deferred to WP-8).
Exit record Outside reader's restatement: not performed — one person holds every role, so no
            reader outside the framing group exists; the user's own review of this plan is
            the restatement, and it is a self-check, stated as such. Two-option test: the
            outcome statement is satisfiable by at least two option rows other than the
            proposal (O-2 reuse, O-4 combine) — passes as written; substituting "do nothing"
            leaves the problem statement meaningful (questions still go unanswered).
Output review  Boundary: present. Authority: present, confirmation unrecorded (awaiting
            review). Constraints: present (K-1–K-4, each with kind and source). Option set:
            present, do nothing has a consequence. Tier record: present (TR-1, lowering
            proposed, unconfirmed).
Acceptance  Owner: the user; baseline: this plan r1; scope: Lab 01 planning only; revision r1.
            Approval: none recorded — DRAFT awaiting the user's review.
OS-1  Option set  rev r1
  Id | Option | Existing capability touched | What is known now | What rules it in or out
  O-1 Do nothing: the questions keep being answered from memory or by hand-searching; the
      lab series has no foundation. Known: [OPEN] magnitude unmeasured. Rules out: nothing
      — it is the baseline the other options must beat.
  O-2 Configure/reuse: use rag-system-GPT-OSS as-is. Touched: rag-system-GPT-OSS, reported
      hit_rate@4 0.875, MRR 0.792, 956 chunks [INFERRED from the vault note]. Rules in/out:
      ruled out as the lab outcome — it has no exact-passage citations [INFERRED from the
      spec: the new bar is citations at exact passages]; rules in as the reference to
      compare against and as the H0 test (A-1).
  O-3 Build from scratch, small version first (file-backed store): the lab's stated method.
      Touched: none existing. Known: syllabus philosophy + lab spec steps [OBSERVED].
      Rules in/out: rules in as the chosen direction (DR-1); ruled out only if XP-1 fails
      (ES-1) or H0 holds (ES-4).
  O-4 Combine: reuse rag-system retrieval, build the citation layer new. Touched:
      rag-system retrieval (reusability [OPEN] — not established; needs a read of that
      repo). Rules in/out: [OPEN] until the reuse read is done; becomes the fallback if
      A-1 fails or XP-1 fails.
  O-5 Defer: do Lab 01 later; do Lab 02 first. Known: Lab 02–04 build on retrieval, so
      deferring delays the foundation [OBSERVED, series note]. Rules out: order — the
      series note fixes 01 first.
  O-6 Purchase: a managed RAG service. Not assessed: reason — the lab's purpose is learning
      to build RAG; a purchase would not serve the outcome.
  ES-1 <stop>: XP-1's falsifying observation (retrieval cannot find gold passages on the
      small corpus); observer: the user, reading the WP-4 return; by: WP-4 return review.
  ES-2 <narrow>: the 500-page corpus cannot be assembled; narrow to the ~20-page corpus as
      the finished lab scope; observer: the user; by: WP-7 start.
  ES-3 <defer>: the embedding/generator model access the build needs is unavailable; defer
      until the user names the access; observer: the user; by: WP-3/WP-5 start.
  ES-4 <configure>: H0 holds — rag-system already cites exact passages; configure/reuse it
      instead of building; observer: the user, at WP-1 (A-1 test); by: WP-1 return review.
```

## TPL-03 Claim records and contradiction record

```
Claim     CL-1   Lab 01 is a RAG build over 500 pages with answers citing exact passages.
Label     [OBSERVED] that the vault spec states it   Source vault note "AI Engineering Lab 01
          — Document Assistant.md", §1–§2, as read 2026-12-10   When 2026-12-10
Where     local (vault)   Method read   Scope covers: the lab's stated outcome; does not cover:
          whether the outcome is achievable   Limits none beyond the note itself
Rests on  none

Claim     CL-2   rag-system-GPT-OSS measures hit_rate@4 0.875, MRR 0.792 over 956 chunks.
Label     [INFERRED] — the numbers are as the vault note reports them; the eval was not
          re-run here   Source vault note §1 and series note "Where each lab starts", as read
          2026-12-10   When 2026-12-10   Where local (vault)   Method read
Scope     covers: the reported baseline; does not cover: the eval method, the test set, or
          whether the numbers reproduce   Limits the numbers are a report, not an observation
          made here   Rests on none

Claim     CL-3   The Lab 01 starter folder holds a README only; no code, corpus, or test set
          exists yet.
Label     [OBSERVED]   Source folder listing of
          ~/workspace/ai-engineering-labs/lab-01-document-assistant/ (README.md only), 2026-12-10
When      2026-12-10   Where local   Method read (directory listing)
Scope     covers: the folder as listed; does not cover: any other location
Limits    none   Rests on none

Claim     CL-4   The Dataquest knowledge-base search project covers the same stack (vector DB,
          chunking, hybrid search) and its project page is open through the user's Dataquest
          account; the Dec 10 webinar recording registration is closed.
Label     [OBSERVED]   Source Dataquest email 2026-12-10 11:21 CST + failed Zoom registration
          attempt 2026-12-10 13:43 CST (webinar ended, registration closed; no details entered)
When      2026-12-10   Where local (Gmail + browser result)   Method read
Scope     covers: the project link and the closed registration; does not cover: whether the
          recording is posted elsewhere   Limits none   Rests on none

Claim     CL-5   The RAG paper (Lewis et al., 2020) is in the user's repo database as #109,
          arXiv:2005.11401, mapped to Phase 11 / Lab 01.
Label     [OBSERVED]   Source vault projects/Repo-Database.md (#109) and
          concepts/8 Foundational AI Papers.md, 2026-12-10   When 2026-12-10   Where local
Method    read   Scope covers: the database entry; does not cover: the paper's content
Limits    none   Rests on none

Claim     CL-6   Exact-passage citation is the gap rag-system-GPT-OSS does not cover.
Label     [INFERRED] — inferred from the spec's wording ("this lab raises the bar: citations
          that point at exact source passages") and the series note ("the new bar is citations
          that point at exact source passages"); no direct observation of rag-system's answers
          was made here   Source vault spec §1, series note, as read 2026-12-10
When      2026-12-10   Where local   Method read
Scope     covers: the inference from the spec's wording; does not cover: rag-system's actual
          behavior   Limits tested by A-1 at WP-1   Rests on CL-2

Contradiction  K-1
Claim A / B    none: no two sources disagree on a claim in this register.
Authority      none: reason — no contradiction exists to govern.
Explanations   none: reason.
Resolving      none: reason.
Status         none: reason — no contradiction recorded.
```

## TPL-08 Evidence register

```
ID          E-1
Claim       Lab 01's outcome is a RAG system over 500 pages whose answers cite exact passages.
Label       [OBSERVED] (that the spec states it)   Class fact
Subject     TARGET
Source      vault note "AI Engineering Lab 01 — Document Assistant.md", §1–§2, read 2026-12-10
Observed at 2026-12-10   Environment local (vault)   Method read
Scope       the lab's stated outcome   Limits says nothing about achievability
Needed by   FR-1 outcome, DR-1, INV-1   Resolver the user   Status open (carried as the outcome)

ID          E-2
Claim       rag-system-GPT-OSS measures hit_rate@4 0.875, MRR 0.792 over 956 chunks.
Label       [INFERRED]   Class assumption
Subject     CURRENT
Source      vault spec §1; series note "Where each lab starts"; read 2026-12-10
Observed at 2026-12-10   Environment local (vault)   Method read
Scope       the reported baseline only   Limits eval method, test set, and reproducibility unknown
Needed by   DR-1 (comparison point), AC-3, ER-3   Resolver the user (A-1 test at WP-1)
Status      open

ID          E-3
Claim       No Lab 01 code, corpus, or test set exists yet; the starter folder holds a README only.
Label       [OBSERVED]   Class fact
Subject     CURRENT
Source      folder listing, ~/workspace/ai-engineering-labs/lab-01-document-assistant/, 2026-12-10
Observed at 2026-12-10   Environment local   Method read
Scope       the lab folder as listed   Limits none
Needed by   FR-1, WP-1–WP-8 (all start from empty)   Resolver none needed   Status open

ID          E-4
Claim       The syllabus home is Phase 11 Lessons 06 (RAG), 07 (Advanced RAG), 10 (Evaluation).
Label       [OBSERVED]   Class fact
Subject     TARGET
Source      vault spec header; series note table; read 2026-12-10
Observed at 2026-12-10   Environment local (vault)   Method read
Scope       the lab's syllabus mapping   Limits none
Needed by   FR-1, WP-1–WP-8   Resolver none needed   Status open

ID          E-5
Claim       The Dataquest knowledge-base search project covers the same stack and its project
            page is open; the Dec 10 webinar recording registration is closed.
Label       [OBSERVED]   Class fact
Subject     CURRENT
Source      Dataquest email 2026-12-10 11:21 CST; failed registration 13:43 CST; project link
            https://app.dataquest.io/m/1039/practice-project%3A-building-a-knowledge-base-search-system/1/
Observed at 2026-12-10   Environment local   Method read
Scope       the project link and the closed registration   Limits recording may appear elsewhere
Needed by   FR-1 (companion option, not a dependency)   Resolver none needed   Status open

ID          E-6
Claim       Which documents form the 500-page corpus, and which ~20 pages start it, is not stated
            anywhere in the spec, the series note, or the starter folder.
Label       [OPEN]   Class unknown
Subject     UNKNOWN
Source      vault spec §3 step 1; series note; folder listing; read 2026-12-10
Observed at 2026-12-10   Environment local   Method read (two methods: vault search, folder listing)
Scope       the corpus identity   Limits none
Needed by   WP-1, WP-7, ER-1   Resolver the user   Status open

ID          E-7
Claim       Which embedding model and which generator model the build uses is not stated anywhere
            in the spec, the series note, or the starter folder.
Label       [OPEN]   Class unknown
Subject     UNKNOWN
Source      vault spec §3 steps 3, 5; series note; read 2026-12-10
Observed at 2026-12-10   Environment local   Method read
Scope       the two model choices   Limits none
Needed by   WP-3, WP-5, XP-3, ER-4, ER-5   Resolver the user   Status open

ID          E-8
Claim       Whether model calls send corpus content off the machine depends on the models chosen
            (ER-4/ER-5); until answered, the corpus stays in the lab folder.
Label       [OPEN]   Class unknown
Subject     UNKNOWN
Source      this plan's TR-1 assumption; no source states the models' hosting   When 2026-12-10
Environment local   Method read (absence: no model named, so no hosting stated)
Scope       data egress for the corpus   Limits none
Needed by   TR-1 (raise condition), BC-1 privacy row, ER-4, ER-5   Resolver the user
Status      open

CB-1        none: reason — no two rows contradict each other; see K-1.
Carry-forward  E-6 (corpus identity → ER-1, WP-1/WP-7); E-7 (models → ER-4/ER-5, WP-3/WP-5);
  E-8 (egress → ER-4/ER-5, TR-1); E-2 (baseline as reported → A-1 test at WP-1). All other rows
  are facts carried as the plan's basis. No contradiction is carried.
```

### Current-state model (Understand's output, in words)

- **Architecture state CURRENT:** rag-system-GPT-OSS exists with a reported baseline (E-2,
  [INFERRED]); the Lab 01 folder holds a README only (E-3); the vault holds the spec and series
  note (E-1, E-4); the Dataquest project page is open (E-5). Nothing else is claimed about the
  current system.
- **Architecture state TARGET:** the Document Assistant as specified — ingest, embed/index,
  retrieve, generate with grounding, cite (FR-1 model answer); invariants INV-1–INV-4 hold.
- **Architecture state MIGRATION:** none: no state migrates; the build is new.
- **Architecture state UNKNOWN:** the corpus identity (E-6), the two model choices (E-7), data
  egress (E-8). Each is marked UNKNOWN, never drawn as a solid component.
- **Coverage statement:** not traced — rag-system's internals (not read; only its reported
  numbers are used), the corpus contents (no corpus exists yet), any model API behavior. What was
  not traced is listed here rather than assumed.
