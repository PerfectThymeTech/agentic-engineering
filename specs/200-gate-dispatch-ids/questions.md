---
feature: 200-gate-dispatch-ids
gate: analyze
round: 1
status: open
---

# Open questions: analyze pass 1

The [B/A/A clarification answers](spec.md#clarifications) are recorded.
Answer the new question on [PR #210](https://github.com/PerfectThymeTech/agentic-engineering/pull/210)
with `@copilot Q1: A` or another choice. Implementation approval is separate.

## Q1: Test coverage in the first workflow change

**Question:** How should we ensure invalid and hostile dispatch responses are tested in the same change that first reads them? (C1, CRITICAL)

Why it matters: [T002](tasks.md#phase-3-user-story-1--follow-the-right-attempt-p1-mvp) introduces receipt validation, but [T003](tasks.md#phase-4-user-story-2--recover-safely-p1) first specifies hostile-link and conflicting-field tests, leaving the first push short of [constitution principles III and VI](../../.specify/memory/constitution.md#iii-test-first-verifiable-acceptance-non-negotiable).

**Recommended:** Option A - Test the parser before it ships while keeping recovery scenarios independently verifiable.

| Option | Description |
| --- | --- |
| A | Move invalid IDs, hostile URLs, duplicate keys and conflicting identity tests into T002 before implementation. Keep transport, cancellation, head changes and cleanup in T003. |
| B | Combine the implementation and all negative fixtures in T002. Use T003 to verify recovery and cleanup end to end with the offline harness. |
| Short | Provide another test-first approach in ten words or fewer. |
