---
feature: 254-review-history-diagnostic
gate: analyze
round: 4
status: open
presentation_id: P254g
---

# Open questions: analyze round 4

**Presentation ID: `P254g`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254g Q39: B, Q40: A, Q41: A, ..., Q45: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open. `Q40: yes`
or `Q40: recommended` accepts that recommendation. A short answer allows ten
words. Write `accept Q41: <reason>` (likewise Q42–Q45) to accept that
MEDIUM or LOW finding as a known risk.

Revision: spec, plan and tasks at commit `4d69f68`, after applying the
`P254f` answers. Pass 4 (an independent read-only review) found 7
findings in 7 decisions, all ready; none is blocked and none is CRITICAL.
None reappeared after a remediation. U1 and U2 come from applying Q28's
cross-check; I1 and U3 come from the Q24 and Q26 integration; C1, F6 and
L2 were present before. The review size is within limits (15 tasks, 4
story phases, largest phase 4), so there's no `SIZE` item.
Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "4d69f68", "pass": 4, "finding_ids": ["U1", "U2", "C1", "I1", "U3", "F6", "L2"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| U1 | Underspecification | HIGH | spec.md:345-350; research.md:111-113,204-206; data-model.md:24; tasks.md:78 | Pre-check cross-check compares needs_triage with a derivation that produces none |
| U2 | Underspecification | HIGH | research.md:200-203,228-236; spec.md:345-350; data-model.md:24,122,140; tasks.md:76,80 | Cross-check undefined when the reader fails closed; REST omission becomes reader decision differs |
| C1 | Coverage | MEDIUM | research.md:135-143,336-338; tasks.md:116; .github/workflows/sdd-review-triage.lock.yml:3886-3887 | Header check can't detect success that relies on scopes the stage job lacks |
| I1 | Inconsistency | MEDIUM | plan.md:167; research.md:56-59; contracts/transport.md:25-31 | Rejection reason for Q24 B contradicts the purpose table |
| U3 | Underspecification | MEDIUM | spec.md:395-400; research.md:301-325; contracts/transport.md:11-13,47,59-62; tasks.md:56 | Headroom rule and run deadline undefined before the first observation |
| F6 | Output contract | LOW | contracts/outcome-log.md:11,21-22,31; contracts/dispatch-and-approval.md:15; spec.md:405-406 | No reference placeholder for a rejected reference input |
| L2 | Underspecification | LOW | research.md:63-72; contracts/transport.md:15-18; tooling/ci/triage_sweep.py:1142-1143,1212 | Transport doesn't name the readers' --jq .head.sha call |

Checked and not raised: every P254f answer (Q22–Q38) is reflected in the
spec, design and tasks; every task has a `Check:`; no evidence is directed
into `tasks.md`; tests come first within each task; no `[P]` misuse; every
FR and SC maps to a task; no constitution conflict.

Shared cause: Q39 and Q40 both concern the Q28 cross-check and can be
answered independently.

## Ready

### Group 1 of 1 (Q39–Q45)

## Q39: Pre-check `needs_triage` in the cross-check

**Question:** How should the pre-check cross-check use `needs_triage`, which no derived record produces? (U1, HIGH)

Why it matters: The Q28 qualifier compares `needs_triage` with "the derivation's", but the derivation outputs only starts and boundaries. `needs_triage` is `pending > 0` over unresolved threads and awaited decisions (sdd-review-triage.md:290,307), so T008's test has no defined expected value.

**Recommended:** Option B: the report counts and the REST-read decision are where the pre-check's boundaries show; deriving `needs_triage` would re-implement the pre-check's pending logic (sdd-review-triage.md:260-291), and any small difference would make the pre-check fail on every run.

| Option | Description |
| --- | --- |
| A | Derive `needs_triage` with #215's "pending triage" rule over the recorded threads, under the pre-check's bound context (`workflow_dispatch` with `item_number`, not decisions-only), and compare it. Add T004 tests: an unresolved thread with no reply, an awaited decision after the round, a resolved thread with a reject. |
| B | Narrow the Q28 pre-check cross-check to the per-view `pages`, `events` and `locks` counts of its `Review history:` report, plus whether it read REST or reported `not required` (which equals "derived boundaries are empty"). Keep `needs_triage` in memory, uncompared. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/spec.md#functional-requirements); U1.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q40: Cross-check when the reader fails closed or returns early

**Question:** What must the cross-check expect when the reader fails closed or returns before reading history? (U2, HIGH)

Why it matters: On a REST omission both readers raise `missing round start` or `round starts disagree` (triage_sweep.py:1205-1209; sdd-review-triage.md:298-299) and return no reply-time set, so as written the core REST-omission fault becomes `reader decision differs` instead of `rest incomplete` (US1-AS2, SC-001). The pre-check also returns early for closed, draft and fork PRs (sdd-review-triage.md:219-221), and both readers reject a repeated cursor even on the last page, which `View.complete` (Q34) accepts.

**Recommended:** Option A: each reader category gets one expected view outcome, so the cross-check stays fail-closed and the REST omission keeps its intended outcome.

| Option | Description |
| --- | --- |
| A | Add a fixed table (FR-004, R5, data-model Stage binding.decision) mapping each reader category to the view outcome the derivation must also show: `missing round start`/`round starts disagree` → the view whose derived starts differ from the reviewed ones; an early return before any history read → `source skipped` (`not read`) in both views; a repeated cursor, even on the last page → `partial page` in that view (refines Q34). `reader decision differs` applies only when they don't match. T007/T009 test removing the latest start before a boundary reply, and the early return. |
| B | When the reader fails closed or returns early, skip the cross-check and take the outcome from the derivation's comparison alone; `reader decision differs` applies only when the reader succeeded and disagrees. Same tests. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/spec.md#functional-requirements), [spec.md measurable-outcomes](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/spec.md#measurable-outcomes); U2.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q41: Diagnostic job scopes vs the pre-check job

**Question:** How should visibility evidence account for the diagnostic job holding read scopes the pre-check job lacks? (C1, MEDIUM)

Why it matters: The pre-check runs in `pre_activation` with `pull-requests: read` only (sdd-review-triage.lock.yml:3886-3887); the diagnostic also holds `contents`, `issues` and `actions` read. The `x-accepted-github-permissions` header lists what an endpoint accepts, so it can't detect a request that succeeds only because of the extra scopes.

**Recommended:** Option A: it keeps the Q29 evidence and fails closed when an endpoint would need a scope the hosted job doesn't hold.

| Option | Description |
| --- | --- |
| A | R4 and transport.md: every REST reader response must have at least one accepted permission set within the hosted stage job's compiled `permissions`, read from the digest-checked workflow or lock bytes; otherwise `access differs`. T013 tests a pre-check response whose header accepts only `issues=read`. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/spec.md#functional-requirements); C1.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q42: Reason for rejecting Q24 B

**Question:** How should plan.md and research.md state why Q24 B was rejected? (I1, MEDIUM)

Why it matters: Both say "the transport classifies HTTP 403/404 the same way for every request", but the purpose table maps a 403/404 to five different results. Constitution VII requires each rejected alternative's reason in plan.md, and this one is false.

**Recommended:** Option A: it states the actual reason without changing any rule.

| Option | Description |
| --- | --- |
| A | Rewrite the reason in plan.md and research.md R1: a 403/404 on the actor query hits the same `/graphql` endpoint as the reader reads, so it means the same access difference; only body faults are specific to enrichment. |
| B | Replace the reason with Q24 A's own justification: one fault table keyed by request purpose gives each fault one outcome. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [plan.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/plan.md); I1.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q43: Rate-limit and deadline checks before the first observation

**Question:** How should the headroom rule and the run deadline apply before anything has been observed? (U3, MEDIUM)

Why it matters: The headroom rule needs a last observation, but none exists before each API's first request, and `/rate_limit` isn't allowed. The run's `created_at` is read only at authorization check 6, after the approval and permission reads. SC-005 is then empty for those requests, or a strict implementation can never send.

**Recommended:** Option A: one read-only call gives both headrooms before anything else, and reading the run record first fixes the deadline; both stay fail-closed.

| Option | Description |
| --- | --- |
| A | Add `GET /rate_limit` (counts in the request caps, not against the rate limit) to the allow-list as the run's first request, giving REST and GraphQL headroom; read the run record (`GET /actions/runs/{GITHUB_RUN_ID}`) next, before the other authorization reads, so the run deadline is known. Tests in T003 and T010. |
| B | State in FR-006, R8 and transport.md that each API's first request is sent without a headroom check and the authorization reads before check 6 run under the job timeout only; reword SC-005 to match. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [spec.md functional-requirements](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/spec.md#functional-requirements), [spec.md measurable-outcomes](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/spec.md#measurable-outcomes); U3.
Scope, premises and consequences: spec change, so clarify, plan, tasks and analyze rerun

## Q44: `reference=` on refused runs

**Question:** What should the stage lines print as `reference=` when the reference input itself is invalid? (F6, LOW)

Why it matters: The refused-run shape (Q27) has fallbacks for counts, `observed` and `revision`, but `reference=<version>` has none; FR-007 allows only validated values.

**Recommended:** Option A: one placeholder keeps every line parseable.

| Option | Description |
| --- | --- |
| A | Allow `reference=<version>|-` and print `-` whenever the input or digest file is rejected; assert it in T005 and T011. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [outcome-log.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/contracts/outcome-log.md); F6.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Q45: `gh api --jq .head.sha` in the transport

**Question:** Should the transport serve the readers' `gh api ... --jq .head.sha` head reads? (L2, LOW)

Why it matters: `_review_head` calls `gh api repos/{repo}/pulls/{n} --jq .head.sha` (triage_sweep.py:1142-1143) at the start for gates and at the end for both Python readers; R2 covers only `--paginate --slurp` and `graphql`, so an implementation could refuse it and break equivalence.

**Recommended:** Option A: it is the exact shape the readers use, and every other filter stays refused.

| Option | Description |
| --- | --- |
| A | R2 and transport.md: serve `--jq .head.sha` on `pulls/{pr}` (raw SHA plus a newline); refuse every other `--jq` filter; test both in T002. |
| C | Accept as a known risk (give a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [research.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/4d69f6871da88cff608148a4bbba87928e8f2bdf/specs/254-review-history-diagnostic/research.md); L2.
Scope, premises and consequences: design change (plan, data model or contracts), so tasks and analyze rerun

## Blocked

None.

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
