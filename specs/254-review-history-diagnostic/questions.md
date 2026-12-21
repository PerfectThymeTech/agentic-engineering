---
feature: 254-review-history-diagnostic
gate: analyze
round: 2
status: answered
presentation_id: P254e
---

# Open questions: analyze round 2

**Presentation ID: `P254e`**

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254e Q16: A, Q17: A, Q18: A, Q19: A, Q20: B, Q21: A`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all ready IDs in one reply. Omitted items stay open. `Q16: yes`
or `Q16: recommended` accepts that recommendation. A short answer allows ten
words. Write `accept Q19: <reason>` or `accept Q21: <reason>` to accept that
MEDIUM finding as a known risk.

Revision: spec, plan and tasks at commit `47cd946`, after applying the
`P254d` answers. Pass 2 found seven findings in six decisions, all ready;
none is blocked. I3 and I4 come from applying Q13 (new wording, not a
reappearance). U2, I5, C2, U3 and I6 were present before and missed by
pass 1. The review size is within limits (15 tasks, 4 story phases,
largest phase 4), so there's no `SIZE` item. Implementation approval is
asked separately after a clean pass.

### Analysis scan

```json
{"revision": "47cd946", "pass": 2, "finding_ids": ["U2", "I3", "I4", "I5", "C2", "U3", "I6"]}
```

| ID | Category | Severity | Location | Summary |
| --- | --- | --- | --- | --- |
| U2 | Underspecification | HIGH | spec.md:265-270; research.md R5; tooling/ci/triage_sweep.py:147-150 | The GraphQL readers request no actor, so `Start.actor_id` has no GraphQL source |
| I3 | Inconsistency | HIGH | spec.md:247-250; contracts/reviewed-digests.md:36-41; data-model.md:17; research.md:135-138 | `incident_head` is "never compared", yet R6 compares it with the live head |
| I4 | Inconsistency | HIGH | spec.md:300-305; data-model.md:100-103; research.md:135-138; tasks.md:76,80 | FR-005 and R6 use different eligibility-only predicates; precedence untested |
| I5 | Inconsistency | HIGH | contracts/dispatch-and-approval.md:43-44; spec.md:417-424; quickstart.md:30 | A scope mismatch is both a run refusal and a stage outcome |
| C2 | Coverage | MEDIUM | tasks.md:78,80; .github/workflows/sdd-review-triage.md:232,292 | Pre-check tests lack exact 19/7 counts and a skipped-REST case |
| U3 | Underspecification | MEDIUM | spec.md:206-208; contracts/reviewed-digests.md:30-34 | Rejecting a different incident has no trusted comparison target |
| I6 | Inconsistency | MEDIUM | spec.md:209-211; research.md:94-97,131; tasks.md:113 | Visibility faults are both `equivalence not established` and `stopped` |

Checked and not raised: the Q12, Q14 and Q15 remediations are consistent
across spec, design and tasks; every FR and SC maps to at least one task;
no constitution conflict; no evidence is directed into `tasks.md`; tests
come first within each task.

## Ready

### Group 1 of 1 (Q16–Q21)

## Q16: GraphQL actor identity

**Question:** How should the GraphQL view establish each start's actor ID, which the unchanged readers never request? (U2, HIGH)

Why it matters: FR-004 verifies actor IDs in both views, but the GraphQL
labels query in `triage_sweep.py` and in the pre-check returns only `id`,
`createdAt` and `label`. FR-002 forbids changing the reader, so the GraphQL
start digest can't be computed from what the reader returns.

**Recommended:** Option A: it keeps the actor check in both views without touching the reader's request or response.

| Option | Description |
| --- | --- |
| A | After the stage's reader finishes, the diagnostic makes one separately reviewed, bounded read-only GraphQL `nodes(ids:)` query for the actor of each labeled event the reader returned, keyed by event ID. It counts against the caps, never alters the reader's request or response, and fails closed (`graphql inconsistent`, `invalid record`) if any actor can't be established. Update FR-004, R1/R5, transport contract and T004/T006/T008 tests with the real response shape. |
| B | GraphQL start records omit `actor_id`; actor identity is verified only in the REST view. Update FR-004, the canonical records and the contract. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-004](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#functional-requirements); U2.
Scope, premises and consequences: either option changes the spec, so clarify, plan, tasks and analyze rerun.

## Q17: One statement of the eligibility-at-later-head rule

**Question:** How should the eligibility-at-later-head rule be stated consistently? (I3, I4, HIGH)

Why it matters: FR-002, the digest contract and Stage binding say
`incident_head` is never compared with the live head, while R6 compares
them to classify. FR-005 checks only that boundaries differ in eligibility;
R6 also requires the same view's start digest and counts to match. Mixed
mismatches have no tested precedence.

**Recommended:** Option A: it keeps your Q13 rule and removes the contradiction.

| Option | Description |
| --- | --- |
| A | State everywhere that `incident_head` is neither an authorization nor a scope gate and is compared with the live head only to classify an eligibility-only difference. Copy R6's full predicate (same view complete and fault-free; start digest, boundary-ID digest and counts match; boundary digest differs) into FR-005 and the state machine. T007/T009 test that drift and head change win, a start mismatch in the same view prevents the special result, and it wins over a mismatch in the other view. |
| B | Drop the eligibility-free digest: at a live head other than `incident_head`, any boundary-digest mismatch in a complete view yields `equivalence not established`. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-002, FR-005](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#functional-requirements); I3, I4.
Scope, premises and consequences: A rewords FR-002 and FR-005, so clarify, plan, tasks and analyze rerun.

## Q18: Scope mismatch outcome

**Question:** Which outcome does a scope mismatch produce: run refusal or a stage's `equivalence not established`? (I5, HIGH)

Why it matters: dispatch check 4 refuses the run when the approval's head
differs from the live head, before any stage runs. SC-001 and the
quickstart promise `equivalence not established` for the same condition.

**Recommended:** Option A: the approval binding stays a run-level stop; a head that moves later is a stage fact.

| Option | Description |
| --- | --- |
| A | At authorization, a repository, PR or head unequal to the approval refuses the run (`approval mismatch`). A stage's `scope mismatch` applies only when, after authorization, the live head no longer equals the approval's before that stage binds. Reword SC-001 and quickstart; T006/T008/T010 test both with zero history requests. |
| B | Remove the head comparison from dispatch check 4; every scope mismatch is a stage outcome. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [SC-001](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#measurable-outcomes), [FR-002](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#functional-requirements); I5.
Scope, premises and consequences: either option changes SC-001, so clarify, plan, tasks and analyze rerun.

## Q19: Pre-check control tests

**Question:** How should the pre-check stage's SC-001 tests be specified? (C2, MEDIUM)

Why it matters: the pre-check reads GraphQL first and REST only when a
boundary needs it. T008/T009 don't assert 19/19 and 7/7, and T007's
skipped-GraphQL case doesn't fit the pre-check.

**Recommended:** Option A: SC-001 names exact counts for every Level 1 stage.

| Option | Description |
| --- | --- |
| A | T008 asserts 19/19 starts and 7/7 boundaries in both views for the pre-check; T009 adds a pre-check case where REST isn't read → `source skipped`; add the row to the quickstart. |
| C | Accept as a known risk (with a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [SC-001](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#measurable-outcomes), [tasks.md T008, T009](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/tasks.md); C2.
Scope, premises and consequences: A rewords T008 and T009, so analyze reruns.

## Q20: Rejecting a different incident

**Question:** How should a reference for a different incident be rejected? (U3, MEDIUM)

Why it matters: an edge case rejects a reference for a different incident
before any read, but the run has no trusted expected incident to compare
the digest file's `incident` with, so the rule can't be tested.

**Recommended:** Option B: the PR binding already keeps #185's reference off other PRs, without another approval field.

| Option | Description |
| --- | --- |
| A | The approval also names the incident; the loader compares it with the file; T004 adds a wrong-incident test. |
| B | The independently reviewed digest PR verifies the incident (provenance); the run checks repository, PR and reference version. Reword the edge case. |
| C | Accept as a known risk (with a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [Edge cases](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#edge-cases); U3.
Scope, premises and consequences: A or B changes the spec, so clarify, plan, tasks and analyze rerun.

## Q21: Visibility faults

**Question:** Which visibility faults are access-equivalence failures and which stop the run? (I6, MEDIUM)

Why it matters: R4 and T013 classify a 403/404, a hidden or `ghost`
actor and a `null` node as `equivalence not established`; the spec edge
case and R6 put uncertain visibility under `stopped`.

**Recommended:** Option A: Q3 A defines effective access as demonstrated equal read visibility.

| Option | Description |
| --- | --- |
| A | On an endpoint the reader used, a 403/404, hidden or `ghost` actor or `null` node → `equivalence not established` (`access differs`). `stopped` (`visibility uncertain`) only when the diagnostic can't read completeness or its own binding reads (authorization, rate limit) fail. Reword the edge case and R6; T005 and T013 test each with distinct reasons. |
| B | Every visibility fault → `stopped` (`visibility uncertain`); remove it from R4's access check. |
| C | Accept as a known risk (with a reason) |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: [FR-002](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#functional-requirements), [Edge cases](https://github.com/PerfectThymeTech/agentic-engineering/blob/47cd946/specs/254-review-history-diagnostic/spec.md#edge-cases); I6.
Scope, premises and consequences: A or B changes the spec, so clarify, plan, tasks and analyze rerun.

## Blocked

None.

## Settled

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
