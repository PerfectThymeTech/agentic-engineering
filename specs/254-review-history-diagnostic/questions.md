---
feature: 254-review-history-diagnostic
gate: analyze
round: 7
status: open
presentation_id: P254j
---

# Open questions: analyze round 7

**Presentation ID: `P254j`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254j Q54: A, Q55: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open. `Q54: yes`
or `Q54: recommended` accepts that recommendation. A short answer allows ten
words. Write `accept Q54: <reason>` (likewise Q55) to accept that
MEDIUM or LOW finding as a known risk.

Revision: spec, plan and tasks at commit `246a8a6`, after applying the
`P254i` answers. Pass 7 (an independent read-only review) found 2
findings in 2 decisions, both ready; none is blocked and none is CRITICAL.
None reappeared after a remediation; both concern reader behavior no
earlier pass examined. The review size is within limits (15 tasks, 4
story phases, largest phase 4), so there's no `SIZE` item. Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "246a8a6", "pass": 7, "finding_ids": ["C1", "C2"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| C1 | Underspecification | MEDIUM | research.md:243-250,270; data-model.md:40-41; contracts/transport.md:91; tasks.md:43,74,78 | Reader reads outside both views have no fault assignment or test coverage |
| C2 | Coverage | MEDIUM | research.md:14,262; tasks.md:74; spec.md:243; tooling/ci/triage_sweep.py:162-172,1412 | Sweep stage ignores the sweep's own skip before reading history |

Checked and not raised: every P254i answer (Q52–Q53) and its integration guidance is reflected
in the spec, design and tasks; every task has a `Check:`; no evidence is directed
into `tasks.md`; tests come first within each task; no `[P]` misuse; every
FR and SC maps to a task; no constitution conflict.

Shared cause: none; Q54 and Q55 are independent.

## Ready

### Group 1 of 1 (Q54–Q55)

## Q54: Reader reads outside both views

**Question:** How should faults on reader reads that belong to neither view be classified? (C1, MEDIUM)

Why it matters: Inside the Level 1 read, gates and sweep run `with_group_history` (triage_sweep.py:1196), which sends a GraphQL IssueComment `node(id:)` query through `original_response` (:861), and the collaborator-permission read, which raises `permission unavailable` without a transport fault (:1258,:1264). The pre-check makes `getComment` and IssueComment node reads and decides escalation boundaries with `groupCompleted` (sdd-review-triage.lock.yml:4075,4083,4182). The views are only the REST timeline and the GraphQL label timeline (data-model.md:40), so Q49's "a fault in the source's view" has no view for these reads, and the T001 control has no grouped decision to exercise them.

**Recommended:** Option A: every auxiliary read gets one fixed outcome, the counts and read flags stay tied to the reviewed views, and the tests exercise the reads that decide escalation boundaries.

| Option | Description |
| --- | --- |
| A | research.md R5 (Q50 paragraph and Q49 row), data-model View and transport.md Recording: name these "auxiliary reader reads" (grouped-decision source reads, IssueComment node queries, collaborator permission). They count only in the request caps and never set `View.read` or `pages`; 403/404 stays `access differs`; a non-access fault on a GraphQL auxiliary read → `graphql inconsistent`, on REST `issues/comments/{id}` → `rest incomplete`, a permission fault with no transport fault → `access differs`. Add a grouped-completion case to the T001 control and one fault per auxiliary read in T004, T006 and T008. |
| B | Classify every non-access fault on an auxiliary read as `equivalence not established` (`reader decision differs`), and record in R5 that these reads are outside both views; same control and tests. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [research.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/246a8a6741ecabbef9008de06ecffee3457e330e/specs/254-review-history-diagnostic/research.md), [data-model.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/246a8a6741ecabbef9008de06ecffee3457e330e/specs/254-review-history-diagnostic/data-model.md); C1.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q55: The sweep's own skip before it reads

**Question:** Should the sweep stage apply the sweep's own skip check before reading history? (C2, MEDIUM)

Why it matters: Hosted `--sweep-one` calls `precheck(pr)` (triage_sweep.py:1412, defined :162-172) and reads no history for a closed, draft or fork PR or one labeled `sdd:review-triage` or `sdd:re-triage`. The diagnostic binds sweep directly at `verified_review_history` (research.md R1), so it could print sweep `agree` for a PR the sweep would skip, while the pre-check's equivalent early return is `source skipped` (Q40). #185 currently has none of these labels and is open and not a draft.

**Recommended:** Option A: it runs the sweep's own unchanged check on data the diagnostic already reads, so sweep and pre-check treat an early return the same way.

| Option | Description |
| --- | --- |
| A | research.md R1 and the R5 early-return row: before the sweep stage reads history, evaluate the module's own `precheck(pr)` on the bound `pulls/{pr}` response; a non-empty reason → `source skipped` (`not read`) in both views, with zero history reads. Add a T006 test (closed, draft, fork, lock label, re-triage label) and a quickstart row. |
| B | Record in R1 that the sweep's selection skip is out of scope, with the reason, and have the T014 document state that a sweep `agree` doesn't mean the sweep would currently select the PR. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [research.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/246a8a6741ecabbef9008de06ecffee3457e330e/specs/254-review-history-diagnostic/research.md); C2.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Blocked

None.

## Live reply to P254j

@marvinbuss answered presentation `P254j` (questions at `9918fd9`) in a
live agent session on 2026-12-21: the GitHub Copilot app Project
conversation that coordinates this PR's local follow-up session relayed
the choice Q54 A, Q55 A. As an answer line:

```text
P254j Q54: A, Q55: A
```

The coordinator's integration guidance: give auxiliary reader reads
their specified outcomes without counting them as timeline pages; respect
the sweep's own precheck before history reads; reconcile related cases in
one pass. #258 is designed separately.

## Live reply to P254i

@marvinbuss answered presentation `P254i` (questions at `e7fa580`) in a
live agent session on 2026-12-21: the GitHub Copilot app Project
conversation that coordinates this PR's local follow-up session relayed
the choice Q52 A, Q53 A. As an answer line:

```text
P254i Q52: A, Q53: A
```

The coordinator's integration guidance: keep the fault outcome when a
reader stops early and reserve `source skipped` for intentional
non-reads; remove categories raised only after the Level 1 read.

## Live reply to P254h

@marvinbuss answered presentation `P254h` (questions at `3e3f3d5`) in a
live agent session on 2026-12-21: the GitHub Copilot app Project
conversation that coordinates this PR's local follow-up session relayed
the choice Q46 A, Q47 B, Q48 A, Q49 A, Q50 A, Q51 A. As an answer line:

```text
P254h Q46: A, Q47: B, Q48: A, Q49: A, Q50: A, Q51: A
```

The coordinator's integration guidance: keep the implicit `metadata:
read` distinct from any new permission grant; include offline permission
parity; keep access failures ahead of ordinary source errors and `source
skipped`.

## Live reply to P254g

@marvinbuss answered presentation `P254g` in a live agent session (the
GitHub Copilot app Project conversation that coordinates this PR's local
follow-up session) on 2026-12-21: "Q39 B, Q40 A, Q41 A, Q42 A, Q43 A, Q44
A, Q45 A (recommended)". The answer line, verbatim:

```text
P254g Q39: B, Q40: A, Q41: A, Q42: A, Q43: A, Q44: A, Q45: A
```

Q39 B replaces the Q28 pre-check qualifier: compare the per-view `pages`,
`events` and `locks` counts and whether REST was read (`not required`
means no derived boundaries); leave `needs_triage` uncompared.

## Live reply to P254f

@marvinbuss answered presentation `P254f` in a live agent session (the
GitHub Copilot app Project conversation that coordinates this PR's local
follow-up session) on 2026-12-21: "A for all 17, with the Q28 and Q29
qualifiers (recommended)". The answer line, verbatim:

```text
P254f Q22: A, Q23: A, Q24: A, Q25: A, Q26: A, Q27: A, Q28: A; pre-check cross-check uses needs_triage and its report counts, Q29: A but header check REST only; GraphQL needs error-free success, Q30: A, Q31: A, Q32: A, Q33: A, Q34: A, Q35: A, Q36: A, Q37: A, Q38: A
```

## Settled

Q52 and Q53 were answered by @marvinbuss in a live agent session (the
GitHub Copilot app Project conversation, relayed by its coordinator) to
presentation `P254i` at design revision `86a9412`, recorded in
[Live reply to P254i](https://github.com/PerfectThymeTech/agentic-engineering/blob/042d67a/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254i).
`decisions.py` verified the presentation and settled both (2/2 findings
dispositioned, no reply issues). Applied to the design (`35bcff3`) and
tasks (`143c227`); analyze reruns on the updated artifacts.

- Q52 (`source skipped` after a reader fails closed, B1): A. `source skipped` only for intentional non-reads; a fail-closed unread view keeps the R5 fault outcome. Covers: [research.md R6](research.md), [data-model.md](data-model.md).
- Q53 (grouped-response categories, B2): A. Removed from R5; raised only after the Level 1 read. Covers: [research.md R5](research.md).
Q46–Q51 were answered by @marvinbuss in a live agent session (the GitHub
Copilot app Project conversation, relayed by its coordinator) to
presentation `P254h` at design revision `8acbf27`, recorded in
[Live reply to P254h](https://github.com/PerfectThymeTech/agentic-engineering/blob/59e06f4aa5cc8cb22f9a5394810861f4089e16a8/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254h).
`decisions.py` verified the presentation and settled all 6 (6/6 findings
dispositioned, no reply issues). Applied to the spec (`bf8b5ec`), design
(`d6130e2`) and tasks (`65d5fec`); analyze reruns on the updated artifacts.

- Q46 (permission fit and `metadata: read`, A1): A. Implicit `metadata: read` fits every stage; it is a token property, not a grant. Covers: [research.md R4](research.md), [transport.md](contracts/transport.md).
- Q47 (stage job permissions, A2): B. Reviewed constants, `write` covers `read`, offline parity test. Covers: [transport.md](contracts/transport.md).
- Q48 (R5 access-fault categories, A3): A. GraphQL `errors` and null authors are `access differs`, ahead of source faults and `source skipped`. Covers: [research.md R5](research.md).
- Q49 (outcome-class comparison, A4): A. Covers: [FR-004](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q50 (thread pages, A5): A. Covers: [data-model.md](data-model.md), [transport.md](contracts/transport.md).
- Q51 (eligible boundaries, A6): A. Covers: [FR-004](spec.md#functional-requirements).
Q39–Q45 were answered by @marvinbuss in a live agent session (the GitHub
Copilot app Project conversation) to presentation `P254g` at design
revision `4d69f68`, recorded verbatim in
[Live reply to P254g](https://github.com/PerfectThymeTech/agentic-engineering/blob/101615e59ba364faef541bda15831008e88eea8f/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254g).
`decisions.py` verified the presentation and settled all 7 (7/7 findings
dispositioned, no reply issues). Applied to the spec (`a6234c5`), design
(`d80002f`) and tasks; analyze reruns on the updated artifacts.

- Q39 (pre-check `needs_triage`, U1): B. Compare the per-view report counts and whether REST was read; `needs_triage` isn't compared. Replaces Q28's pre-check qualifier. Covers: [FR-004](spec.md#functional-requirements).
- Q40 (reader fails closed or returns early, U2): A. Fixed reader-category table (research.md R5); a repeated last-page cursor is `partial page`. Covers: [FR-004](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q41 (stage-job scopes, C1): A. An accepted permission set must fit the stage job's compiled permissions. Covers: [research.md R4](research.md), [transport.md](contracts/transport.md).
- Q42 (Q24 B rejection reason, I1): A. Covers: [plan.md](plan.md).
- Q43 (before the first observation, U3): A. `GET /rate_limit` first, the run record second. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q44 (`reference=` on refusal, F6): A. Covers: [outcome-log.md](contracts/outcome-log.md).
- Q45 (`--jq .head.sha`, L2): A. Covers: [transport.md](contracts/transport.md).
Q22–Q38 were answered by @marvinbuss in a live agent session (the GitHub
Copilot app Project conversation) to presentation `P254f` at design
revision `b3ac773`, recorded verbatim in
[Live reply to P254f](https://github.com/PerfectThymeTech/agentic-engineering/blob/d4e44a3711486eee69c6ec51f78de999d0e5a168/specs/254-review-history-diagnostic/questions.md#live-reply-to-p254f).
`decisions.py` verified the presentation and settled all 17 (18/18
findings dispositioned, no reply issues). Applied to the spec (`8e5671a`),
design (`4a77d56`) and tasks (`4a63e13`); analyze reruns on the updated
artifacts.

- Q22 (constitution: linter and rejected alternatives, K1): A. plan.md names actionlint and lists every research.md alternative with its reason. Covers: [plan.md](plan.md).
- Q23 (approval edits between runs, I1): A. Any edited approval is refused (`approval edited`). Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).
- Q24 (request-purpose faults and actor batching, I2, I3): A. Reader read, actor enrichment and diagnostic reads have one fault table; one actor query document per batch of ≤100 IDs; unreadable authorization values refuse. Covers: [FR-002, FR-004, FR-006](spec.md#functional-requirements).
- Q25 (FR-005 wording, Q13 text, I4): A. Only `agree` is the stage's evidence; Q13 marked as refined by Q17; "as metadata" dropped. Covers: [FR-005](spec.md#functional-requirements).
- Q26 (verifiable caps, I6): A. Per-request and Node-child timeouts; run budget from `created_at`; headroom-minus-cost rule. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q27 (refused and stopped log shapes, I7): A. Five stage lines and the run line in every run. Covers: [outcome-log.md](contracts/outcome-log.md).
- Q28 (start and boundary records, U1): A with "pre-check cross-check uses needs_triage and its report counts". One reviewed derivation, cross-checked against the reader's decision (`reader decision differs`). Covers: [FR-003, FR-004](spec.md#functional-requirements).
- Q29 (identity and visibility evidence, U2): A with "header check REST only; GraphQL needs error-free success". Covers: [FR-002](spec.md#functional-requirements).
- Q30 (trust inputs and gates' code selection, U3): A. `SDD_MAINTAINERS` and `BLOCKED_USERS` from repository variables; `pulls/{pr}/files` decides `gates ran PR code`. Covers: [transport.md](contracts/transport.md), [dispatch-and-approval.md](contracts/dispatch-and-approval.md).
- Q31 (workflow before safeguards, C1): A. T012 depends on T013 and follows it. Covers: [tasks.md](tasks.md).
- Q32 (exact field citations, C2): A. Covers: [tasks.md](tasks.md).
- Q33 (FR-003 sources, I5): A. Exhaust only requested sources. Covers: [FR-003](spec.md#functional-requirements).
- Q34 (terminal page without a cursor, I8): A. Covers: [data-model.md](data-model.md).
- Q35 (eligibility guards, C3): A. Covers: [tasks.md](tasks.md).
- Q36 (leak scan over all output, C4): A. Covers: [SC-003](spec.md#measurable-outcomes).
- Q37 (outcome spellings, `input changed`, T1): A. Covers: [outcome-log.md](contracts/outcome-log.md).
- Q38 (FR-014 task mapping, C5): A. Covers: [FR-014](spec.md#functional-requirements).
Q16–Q21 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7921094228)
to presentation `P254e` at design revision `47cd946` and applied to the
spec, design and tasks; analyze reruns on the updated artifacts.

- Q16 (GraphQL actor identity, U2): A. A separately reviewed, bounded read-only `nodes(ids:)` actor query after the reader finishes; it counts against the caps and fails closed (`graphql inconsistent`, `invalid record`). Covers: [FR-004](spec.md#functional-requirements), [research.md R1](research.md).
- Q17 (eligibility-at-later-head rule, I3, I4): A. `incident_head` is no scope gate and is compared only to classify; one predicate and precedence in FR-005, R6 and the state machine, with tests. Covers: [FR-002](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements).
- Q18 (scope mismatch outcome, I5): A. A mismatch at authorization refuses the run (`approval mismatch`); a head that moves later is a stage's `scope mismatch`. Covers: [FR-002](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q19 (pre-check control tests, C2): A. Exact 19/7 counts in both views for every Level 1 stage, plus a skipped-REST pre-check case. Covers: [SC-001](spec.md#measurable-outcomes), [tasks.md T008, T009](tasks.md).
- Q20 (rejecting a different incident, U3): B. The run checks repository, PR and version; the digest file's independent review verifies the incident. Covers: [FR-004](spec.md#functional-requirements).
- Q21 (visibility faults, I6): A. Reader-endpoint 403/404, hidden or `ghost` actors and `null` nodes are `access differs`; only the diagnostic's own completeness and binding reads stop with `visibility uncertain`. Covers: [FR-002](spec.md#functional-requirements), [FR-006](spec.md#functional-requirements).

Q12–Q15 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7919997964)
to presentation `P254d` at design revision `cf365e3` and applied to the
spec, design and tasks; analyze reruns on the updated artifacts.

Q11 was answered (A) by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7913973897)
to presentation `P254c` at spec revision `190c9a0`. Q1–Q7 were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153)
to presentation `P254a` at spec revision `790766f`. Q8–Q10 were answered
in [one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7910254088)
to presentation `P254b` at spec revision `ef78d1f`. All are integrated
under `## Clarifications` in [spec.md](spec.md).

- Q1 (#247 contract dependency): A. Clarify and plan continue; analyze and implementation approval wait until #247's revised contract is human-approved. Covers: [FR-014](spec.md#functional-requirements).
- Q2 (pre-check reader equivalence): A. Run the digest-checked, byte-for-byte extracted trusted script with a read-only client. Covers: [FR-002](spec.md#functional-requirements).
- Q3 (token scopes): A. `GITHUB_TOKEN` with read scopes only; matching effective access needs demonstrated equal read visibility. Covers: [FR-002](spec.md#functional-requirements).
- Q4 (private identity reference): short answer "Compare independently reviewed aggregate digests". The reference stays out of hosted runs; runs compare reviewed aggregate digests. Covers: [FR-004](spec.md#functional-requirements). Q8 and Q9 follow from it.
- Q5 (run approval): B. A dispatch input links the written approval, verified before any read. Covers: [FR-008](spec.md#functional-requirements), [FR-012](spec.md#functional-requirements). Q10 follows from it.
- Q6 (caps): A. 20 pages per view; 60 requests and 3 minutes per stage; 200 requests and 10 minutes per run; 50% rate-limit reserve; 2-minute exit reserve. Covers: [FR-006](spec.md#functional-requirements), [SC-005](spec.md#measurable-outcomes).
- Q7 (outcome location and conclusion): A. Run log only; the conclusion reflects only whether the diagnostic ran safely. Covers: [FR-007](spec.md#functional-requirements).
- Q8 (digest granularity): A. Per view, reviewed start-sequence and boundary-set digests, start and boundary counts and a cut-off; events after the cut-off are drift. Only these, never the private source. Covers: [FR-004](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements).
- Q9 (digest location): A. A versioned default-branch file from its own independently reviewed PR, read only from the trusted checkout. Covers: [FR-004](spec.md#functional-requirements), [FR-008](spec.md#functional-requirements).
- Q10 (approval acceptance): A. A maintainer's comment under the existing rule, naming repository, PR, head SHA and reference version; the approval ID is in the run name and each approval allows one run. The reply adds: prove single use under concurrent attempts, reruns and delayed run visibility, or stop before the diagnostic. Covers: [FR-008](spec.md#functional-requirements), [FR-010](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes). Q11 follows from it.
- Q11 (proof of single use): A. The approval also names the diagnostic workflow file and run number; the job proceeds only when its own workflow and `GITHUB_RUN_NUMBER` match and `GITHUB_RUN_ATTEMPT` is 1. The listing check is an extra refusal, never proof. Covers: [FR-008](spec.md#functional-requirements), [SC-008](spec.md#measurable-outcomes).

- Q12 (boundary eligibility, I1): A. `Boundary.eligible` (per #215's rule) joins the canonical Boundary record and the boundary digest; T004 tests that one flipped eligibility changes it. Covers: [FR-004](spec.md#functional-requirements), [data-model.md](data-model.md#canonical-records-r5).
- Q13 (scope order and head binding, I2): B. Scope first; the live head equals the approval's head only, and `incident_head` is metadata. The reply adds: #185's head moved from `e4da6d6` to `c12efc1`; a boundary-eligibility mismatch at a later head yields `equivalence not established`, never `agree`. Covers: [FR-002](spec.md#functional-requirements), [FR-005](spec.md#functional-requirements), [SC-001](spec.md#measurable-outcomes).
- Q14 (what the reviewed digests encode, U1): A. The complete verified incident set (19 starts, 7 boundaries) in each view's own IDs. Covers: [FR-004](spec.md#functional-requirements).
- Q15 (tests for the reconciled digest fields, C1): A. T004 cites `Reviewed digest set.incident_head` and `.report` and rejects a missing or non-hex head and a missing or empty report. Covers: [tasks.md T004](tasks.md#phase-2-foundational-blocking-prerequisites).
