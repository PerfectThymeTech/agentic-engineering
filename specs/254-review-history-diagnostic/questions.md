---
feature: 254-review-history-diagnostic
gate: analyze
round: 5
status: open
presentation_id: P254h
---

# Open questions: analyze round 5

**Presentation ID: `P254h`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254h Q46: A, Q47: B, Q48: A, ..., Q51: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open. `Q46: yes`
or `Q46: recommended` accepts that recommendation. A short answer allows ten
words. Write `accept Q47: <reason>` (likewise Q48–Q51) to accept that
MEDIUM or LOW finding as a known risk.

Revision: spec, plan and tasks at commit `8acbf27`, after applying the
`P254g` answers. Pass 5 (an independent read-only review) found 6
findings in 6 decisions, all ready; none is blocked and none is CRITICAL.
None reappeared after a remediation; all six come from applying Q40 and
Q41 (A1 and A2 from Q41, A3 to A6 from Q40). The review size is within
limits (15 tasks, 4 story phases, largest phase 4), so there's no `SIZE`
item. Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "8acbf27", "pass": 5, "finding_ids": ["A1", "A2", "A3", "A4", "A5", "A6"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| A1 | Inconsistency | HIGH | research.md:148-154; contracts/transport.md:36; quickstart.md:46; tasks.md:114 | Permission-fit rule ignores metadata read, so no stage could reach agree |
| A2 | Underspecification | MEDIUM | research.md:151-154; contracts/transport.md:36; tasks.md:114 | Source and level comparison of gates' and sweep's job permissions undefined |
| A3 | Inconsistency | MEDIUM | research.md:229,232; spec.md:322-329; contracts/transport.md:28; quickstart.md:38-39 | R5 table and FR-002 give different outcomes for the same reader-read faults |
| A4 | Underspecification | MEDIUM | research.md:221-234; spec.md:367-376; data-model.md:24; tasks.md:74,76,80 | Cross-check undefined for differing categories and catch-all body faults |
| A5 | Inconsistency | MEDIUM | research.md:221-223; data-model.md:40-42; contracts/transport.md:61-66 | Thread pages assigned to the GraphQL view conflict with counts, read flag and page cap |
| A6 | Inconsistency | LOW | research.md:216-217; spec.md:365; data-model.md:24; tasks.md:78 | not required compared with all derived boundaries instead of eligible ones |

Checked and not raised: every P254g answer (Q39–Q45) is reflected in the
spec, design and tasks; every task has a `Check:`; no evidence is directed
into `tasks.md`; tests come first within each task; no `[P]` misuse; every
FR and SC maps to a task; no constitution conflict.

Shared cause: Q46 and Q47 both come from the Q41 permission fit; Q48 to
Q51 refine the Q40 cross-check table. Each can be answered independently.

## Ready

### Group 1 of 1 (Q46–Q51)

## Q46: Permission fit and `metadata: read`

**Question:** How should the Q41 permission-fit rule treat endpoints whose accepted set is `metadata=read`? (A1, HIGH)

Why it matters: Every reader reads a decision author's repository permission (`collaborators/{user}/permission`: triage_sweep.py:1254, sdd-review-triage.md:86), which GitHub accepts with `metadata=read`. No compiled permissions block lists `metadata` (sdd-gates.yml:45-53, sdd-review-triage.lock.yml:3886-3887), but every `GITHUB_TOKEN` holds it. As written, no Level 1 stage could ever reach `agree` on #185.

**Recommended:** Option A: it matches what every `GITHUB_TOKEN` really holds, keeps the rule fail-closed for every other scope, and needs no maintained table.

| Option | Description |
| --- | --- |
| A | R4 and transport.md: treat `metadata: read` as always granted to the stage job's `GITHUB_TOKEN` when testing fit; fix the quickstart row; T013 tests that `metadata=read` on the permission endpoint fits `pull-requests: read`, and the T001/T013 fake transport returns GitHub's documented accepted set for each allow-listed endpoint. |
| B | Pin a reviewed table in transport.md of each allow-listed REST endpoint and its documented accepted permission sets, and test the fit against that table instead of the live header. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/spec.md#functional-requirements); A1.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q47: Where gates' and sweep's job permissions come from

**Question:** Where do gates' and sweep's compiled job permissions come from, and how do levels compare? (A2, MEDIUM)

Why it matters: Only the reader bytes are digest-checked for gates and sweep; no workflow file is. The gates job inherits the workflow-level block with `pull-requests: write` (sdd-gates.yml:45-53); the sweep job has its own block (sdd-triage-sweep.yml:371-376). A literal comparison would make `pull_requests=read` not fit `pull-requests: write`, and T013 tests only the pre-check.

**Recommended:** Option B: three reviewed constants checked by an offline test are simpler than parsing workflow inheritance at run time, and the full harness fails if a stage's permissions change.

| Option | Description |
| --- | --- |
| A | R4 and transport.md: name each stage's workflow file and job and the inheritance rule (job block, else workflow block), read them from the trusted default-branch checkout at the pinned revision, and state that `write` covers `read`. T013 adds gates and sweep cases. |
| B | Record the three stage permission sets (gates, sweep, pre-check) as reviewed constants in transport.md, state that `write` covers `read`, and add a test that each constant equals the effective permissions parsed from its workflow or lock file. T013 adds gates and sweep cases. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/spec.md#functional-requirements); A2.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q48: R5 categories that are access faults

**Question:** Which outcome should the R5 table give reader categories that FR-002 already classifies as access faults? (A3, MEDIUM)

Why it matters: Gates raises `partial review history response` only on GraphQL `errors` (triage_sweep.py:1011-1012), and both readers raise `missing triage reply author` / `missing decision author` for null authors (triage_sweep.py:302-304,387-389; sdd-review-triage.md:67,97). R5 maps them to `partial page` and `invalid record`, but FR-002 (Q21, Q29) makes GraphQL `errors` and hidden or `ghost` actors `access differs`, so T006 and T013 assert different outcomes.

**Recommended:** Option A: it keeps the settled Q21 and Q29 classification and changes only the table.

| Option | Description |
| --- | --- |
| A | research.md R5 table: map `partial review history response`, `missing triage reply author` and `missing decision author` to `access differs` (consistent with FR-002); state that a reader-read fault recorded under R4 takes precedence over the R5 row. |
| B | Narrow FR-002's hidden actor to REST `ghost` users, so GraphQL null authors stay `invalid record`; keep GraphQL `errors` as `access differs` and map `partial review history response` to it. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/spec.md#functional-requirements); A3.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q49: What the cross-check compares

**Question:** Should the cross-check compare the view outcome class or the exact fault, and what do catch-all categories expect? (A4, MEDIUM)

Why it matters: The same fault raises different categories in different readers (an out-of-order comment is `review history out of order` in gates, triage_sweep.py:1059-1060, but `invalid review comment` in the pre-check, sdd-review-triage.md:247-248), and a body fault such as a null REST label becomes `review data unavailable or invalid` (triage_sweep.py:1133,1176-1180) with no transport fault to match. As written these become `reader decision differs`, against T007/T009's same-outcome-per-stage expectation.

**Recommended:** Option A: matching the outcome class keeps one outcome per fault in every stage and gives every catch-all category a defined expectation.

| Option | Description |
| --- | --- |
| A | FR-004 and R5: the cross-check compares the view and outcome class (`rest incomplete` or `graphql inconsistent`, `observation changed`, `source skipped`, `access differs`), never the reason; the printed reason comes from the derivation. `review data unavailable or invalid`, `permission unavailable` and the pre-check's untyped errors with no recorded transport fault expect a fault (outcome class) in the source's view. |
| B | Extend the R5 table per stage with the exact category each reader raises for each derivation fault, and compare categories exactly. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/spec.md#functional-requirements), [spec.md measurable-outcomes](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/spec.md#measurable-outcomes); A4.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q50: Review-thread pages and the GraphQL view

**Question:** How should review-thread and comment pages count, given R5 now puts them in the GraphQL view? (A5, MEDIUM)

Why it matters: `View.source` is the GraphQL label timeline only, and the pre-check's report counts label-timeline pages only (sdd-review-triage.md:232-234), while gates and sweep always read threads even when the label view is `not required` (triage_sweep.py:1196-1211). Counting thread pages in the GraphQL view breaks Q39's count comparison, `View.read` and the 20-page cap; not counting them leaves a thread fault in an unread view printing `source skipped`.

**Recommended:** Option A: it keeps the counts, read flag and page cap on the label timeline the reviewed digests describe, and gives thread faults one outcome.

| Option | Description |
| --- | --- |
| A | data-model View and transport.md: only label-timeline pages feed `pages`, `events`, `locks`, `View.read` and the page cap; thread and comment pages count only in the request caps. A thread or comment fault is `graphql inconsistent` with its reason and takes precedence over `source skipped` for the GraphQL view. Tests in T007/T009. |
| B | Add a separate `threads` attribution: thread and comment faults map to the GraphQL outcome but are excluded from the counts and the `read` flag, and `source skipped` still applies when the label timeline wasn't read. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [data-model.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/data-model.md); A5.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q51: `not required` and eligible boundaries

**Question:** Should the pre-check's `not required` match no derived eligible boundaries rather than no derived boundaries? (A6, LOW)

Why it matters: The pre-check reads REST only for boundaries it counts as eligible (sdd-review-triage.md:286-302), but the derived records also hold ineligible boundaries; at a later head where every boundary is ineligible the result would be `reader decision differs` instead of `eligibility at later head`.

**Recommended:** Option A: it matches the reader's rule and the gates/sweep cross-check, with one wording change and one test.

| Option | Description |
| --- | --- |
| A | spec FR-004, R5, data-model and T008: `not required` ⇔ no derived *eligible* boundaries; add a T008 case where every boundary is ineligible. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/8acbf27099ed1528518b9c832efe20e9b02bec12/specs/254-review-history-diagnostic/spec.md#functional-requirements); A6.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Blocked

None.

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
