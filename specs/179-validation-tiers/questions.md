---
feature: 179-validation-tiers
gate: analyze
round: 1
status: open
presentation_id: P179c
---

# Analysis pass 1 · P179c

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with `@copilot P179c Q5: A, Q6: A, Q7: A` for the recommendations.
Name any ready choices; omitted ones stay open. Each also accepts a custom
resolution of up to ten words. All three findings require a fix.

### Analysis scan

```json
{"revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","pass":1,"finding_ids":["I1","I2","U1"]}
```

## Ready

## Q5: Manual CI change ownership

**Question:** Who validates a manually readied cloud PR that changes ci.yml before any reservation? (I1, HIGH)

Why it matters: The [handoff](../../tooling/ci/readiness_github.py#L684-L697)
[rejects changed workflow sources](../../tooling/ci/ci_recovery_github.py#L295-L303).
If the ready workflow stands down too, neither route runs full validation.

**Recommended:** Option A — The existing trust check decides eligibility without another write.

| Option | Description |
| --- | --- |
| A | In the routing contract and T007–T008, check eligibility before claiming ownership. Use native full validation for proven untracked, dispatch-ineligible PRs. |
| B | Require a maintainer to explicitly select native full validation before conversion for those PRs. Document and test the selection in T007–T008. |
| Short | Other resolution in ten words or fewer. |

Depends on: none. Covers [I1, routing contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/a0941cbb10cac6ae40344f9b79e9a1e242139669/specs/179-validation-tiers/contracts/validation.md#L38-L49)
and [FR-003/004](spec.md#L122-L134). Only for a confirmed untracked PR
with no reservation or uncertainty. Neither option replaces a tracked
receipt, retries a request or dispatches an unreviewed workflow.

## Q6: Partial rerun scope

**Question:** What should happen when GitHub reruns only failed jobs? (I2, HIGH)

Why it matters: [Recovery retries failed jobs and dependents](../../tooling/ci/ci_recovery_github.py#L130-L134).
Rejecting a partial attempt prevents a false pass but does not run all the
work required by FR-003. Earlier successes cannot fill the gap.

**Recommended:** Option A — Keep recovery bounded and avoid duplicating Harness work inside Project checks.

| Option | Description |
| --- | --- |
| A | In FR-003, the contract and T008, classify partial retries as diagnostic. Run the full project suite on a project retry and require **Re-run all jobs** for final success. |
| B | Change the contract and T008 to repeat all applicable CI work inside a partial retry before granting final success. Verify actual execution, not inherited conclusions. |
| Short | Other resolution in ten words or fewer. |

Depends on: none. Covers [I2, attempt contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/a0941cbb10cac6ae40344f9b79e9a1e242139669/specs/179-validation-tiers/contracts/validation.md#L50-L56)
and [FR-003/005/006](spec.md#L122-L144). No mixing attempts or expanding
automatic recovery authority.

## Q7: Queue proof unit

**Question:** Which ready results must each queue build verify? (U1, HIGH)

Why it matters: [T009](tasks.md#L43-L44) requires every member's proof, but
the [queue ref](../../.github/workflows/sdd-gates.yml#L17-L24) names just
one PR. The [ALLGREEN queue](../../tooling/repo/rulesets/main.json#L60-L61)
can include earlier entries in the same commit. The design specifies no
source for a complete membership list.

**Recommended:** Option A — Use the existing per-entry queue checks and preserve independent group validation.

| Option | Description |
| --- | --- |
| A | In the contract and T009, verify the named entry's fresh full ready result per build. Require every entry's build to pass and execute full validation on each actual group SHA. |
| B | Require an authoritative, complete member list per group SHA in the contract and T009. Verify every member in each build and block if the list is unavailable. |
| Short | Other resolution in ten words or fewer. |

Depends on: none. Covers [U1, queue contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/a0941cbb10cac6ae40344f9b79e9a1e242139669/specs/179-validation-tiers/contracts/validation.md#L57-L60)
and [FR-004–006](spec.md#L126-L144). Both options retain queue protections
and require the actual tested group commit, not just a PR number.

## Blocked

None.

## Settled

The [versioned clarification record](https://github.com/PerfectThymeTech/agentic-engineering/blob/a0941cbb10cac6ae40344f9b79e9a1e242139669/specs/179-validation-tiers/questions.md)
and [specification](spec.md#clarifications) retain @marvinbuss's P179a
answers for `b0da223` and P179b answer for `7b08f8e`. These decisions
still govern both tiers; they do not decide untracked routing, partial
retry scope or multi-entry proof.

- Q1: A — Narrow Project checks only (FR-001/004/009, SC-001).
- Q2: A — Test shipped template behavior (FR-005, SC-001/003).
- Q3: A — Summary first, expandable check details (FR-007/008, SC-004).
- Q4: A — Only the reserved dispatch receipt and actual jobs confirm a tracked start (FR-003/004/006, SC-003).

<!-- Frozen presentation. The headings, prompts, option tables, recommendations,
scope, premises, consequences and linked requirements above are part of this record.
{
  "presentation": {
    "gate": "analyze",
    "revision": "a0941cbb10cac6ae40344f9b79e9a1e242139669",
    "presentation_id": "P179c",
    "ready_ids": ["Q5","Q6","Q7"],
    "prior_ids": ["P179a","P179b"]
  },
  "presented": {
    "Q1": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"settled"},
    "Q2": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"settled"},
    "Q3": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"settled"},
    "Q4": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"settled"},
    "Q5": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"ready"},
    "Q6": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"ready"},
    "Q7": {"gate":"analyze","revision":"a0941cbb10cac6ae40344f9b79e9a1e242139669","presentation_id":"P179c","status":"ready"}
  }
}
-->
