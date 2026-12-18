---
feature: 173-lightweight-sdd
gate: analyze
round: 1
status: open
presentation_id: P173b
---

# Analysis pass 1 · P173b

Reply on [PR #237](https://github.com/PerfectThymeTech/agentic-engineering/pull/237)
with `@copilot P173b Q4: A, Q5: A` for the recommendations, or change either
choice. Name any ready IDs with a letter, `recommended` or your own fix
(up to ten words each). Omitted items stay open. Both findings require
remediation and a fresh pass; this is not implementation approval.

### Analysis scan

```json
{"revision":"c5b8f40d5e5f6ead7567d346f64db9766073597a","pass":1,"finding_ids":["U1","C1"]}
```

## Ready

## Q4: Existing approvals

**Question:** How should already approved work without a scope record prove its impact? (U1, HIGH)

Why it matters: Adding a record to an approved spec invalidates approval, but treating missing facts as safe could reduce scrutiny.

**Recommended:** Option A - Keep the full evidence burden without resetting an unchanged approval just to add metadata.

| Option | Description |
| --- | --- |
| A | For verified recordless approvals, derive scope from the approved design and current diff on reassessment, log the facts in ledger history and enforce the full minimum. Reopen for changed or unprovable scope. |
| B | Require an explicit scope record in the spec before any further work and reopen the affected gates, even for unchanged work. |
| Short | Another fix in ten words or fewer. |

Depends on: none. Covers: [FR-005](spec.md#functional-requirements), [SC-003](spec.md#measurable-outcomes).

**U1 · HIGH · [contracts/evidence.md:22–27](https://github.com/PerfectThymeTech/agentic-engineering/blob/c5b8f40d5e5f6ead7567d346f64db9766073597a/specs/173-lightweight-sdd/contracts/evidence.md#L22-L27); T003, T008**:
No enforceable transition from an approval without scope facts to the new stage checks.
Approved specs and plans are protected from edits. This determines when a
full-path feature needs reapproval. Update the contract, model and tasks
to test an unchanged prior approval, a removed record and missing history.
Neither choice permits a downgrade or an alternative validation policy.

## Q5: Sync fixture

**Question:** How should the sync check supply the scope required after clarification? (C1, HIGH)

Why it matters: The first push enforcing scope would fail the existing Spec Kit sync check.

**Recommended:** Option A - Keep the smoke test self-contained and cover both acceptance and rejection.

| Option | Description |
| --- | --- |
| A | In T003, give the sync workflow a minimal valid standard scope inline and assert that a missing required scope fails. |
| B | In T003, reuse a valid standard fixture from T001 in sync and check a copy without required scope is rejected. |
| Short | Another fix in ten words or fewer. |

Depends on: none. Covers: [FR-007, FR-008](spec.md#functional-requirements).

**C1 · HIGH · [tasks.md:39–40](https://github.com/PerfectThymeTech/agentic-engineering/blob/c5b8f40d5e5f6ead7567d346f64db9766073597a/specs/173-lightweight-sdd/tasks.md#L39-L40); T003**:
T003 enforces scope at clarification but omits the sync smoke fixture that
claims clarification on a bare spec. [Sync lines 160–165](https://github.com/PerfectThymeTech/agentic-engineering/blob/c5b8f40d5e5f6ead7567d346f64db9766073597a/.github/workflows/speckit-sync.yml#L160-L165)
check a one-line spec with clarification marked passed. The first enforcing
push must keep sync green without weakening validation.

## Blocked

None.

## Settled

[@marvinbuss answered P173a](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7826263969)
on spec `3ce9143`: Q1 B (sources), Q2 A (high risk), Q3 A (summary).
[Frozen options and coverage](https://github.com/PerfectThymeTech/agentic-engineering/blob/f57daebb511cf6b1ff7f2afcf8efe9864000f99f/specs/173-lightweight-sdd/questions.md)
remain [integrated](spec.md#clarifications). Neither finding changes those
choices or derives consent for a new decision from them.

### Frozen presentation

Q4 and Q5 were each presented as `ready` at the revision and pass above.
Their headings name the decisions and scopes. Neither has prior evidence.

```json
{"gate":"analyze","revision":"c5b8f40d5e5f6ead7567d346f64db9766073597a","presentation_id":"P173b","ready_ids":["Q4","Q5"],"prior_ids":["P173a"]}
```
