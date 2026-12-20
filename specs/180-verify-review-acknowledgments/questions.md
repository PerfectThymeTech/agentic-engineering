---
feature: 180-verify-review-acknowledgments
gate: analyze
round: 1
status: open
presentation_id: Pd7a98363
---

# Open questions: analyze round 1

**Pd7a98363** · Answer any or all ready questions in one comment on
[PR #250](https://github.com/PerfectThymeTech/agentic-engineering/pull/250).
For example, to choose all recommendations:
`@copilot Pd7a98363 Q6: A, Q7: A, Q8: A`.
Omitted questions stay open. Implementation approval is separate.

### Analysis scan

```json
{"revision":"ed78d66bd9bd042fb5ef60920ac25e25bde31f60","pass":1,"finding_ids":["I1","U1","C1"]}
```

## Ready

## Q6: Enable publication only with recovery

**Question:** When should the workflow start posting real acknowledgments? (I1, HIGH)

Why it matters: An interruption at the T006 checkpoint could lose the original claim.

**Recommended:** Option A — Exercise the complete publisher without exposing partial writes before recovery works.

| Option | Description |
| --- | --- |
| A | Keep T006 in fixture-only mode with normal live routing; enable publication in T008 after reader and retry tests pass. |
| B | Move the required reader, blocker and retry behavior into T006, leaving broader failure testing in T007–T008. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [FR-006](spec.md#functional-requirements), [reader-first order](tasks.md#dependencies-and-execution-order).

`writer-activation` · T005–T008 activation order.
[I1: tasks.md:33–45](https://github.com/PerfectThymeTech/agentic-engineering/blob/ed78d66bd9bd042fb5ef60920ac25e25bde31f60/specs/180-verify-review-acknowledgments/tasks.md#L33-L45):
T006 enables writes before T007 and T008 can recover them. This contradicts
the reader-first dependency on lines 67–68. The current sweep rotates a
partially published claim rather than retrying it.

## Q7: Original revision of an inline instruction

**Question:** How should a retry verify the original revision if an inline request was interrupted before its first reply? (U1, HIGH)

Why it matters: A later run must not attach old intent to a changed head.

**Recommended:** Option A — Reuse the index to recover the original revision without granting it authority.

| Option | Description |
| --- | --- |
| A | Save and confirm a source, thread and head binding in the existing authenticated index before any thread write. Recheck live authority on retry. |
| B | Use an authenticated existing run record binding source, thread and head; require reconfirmation when that binding cannot be proved. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [FR-004, FR-006](spec.md#functional-requirements), [state transitions](data-model.md#state-transitions).

`inline-revision-binding` · Inline acknowledgment before the first thread write.
[U1: data-model.md:7–10,19–22](https://github.com/PerfectThymeTech/agentic-engineering/blob/ed78d66bd9bd042fb5ef60920ac25e25bde31f60/specs/180-verify-review-acknowledgments/data-model.md#L7-L22)
and [plan.md:57–72](plan.md#source-code-repository-root): inline commands
have no selection code and the first reply may be absent. Neither document
identifies a durable source for the original head. T002 and T007–T008 need
to reject an unprovable binding, never assume the latest head.

## Q8: Exact field references

**Question:** How should the tasks identify the exact evidence fields each check must validate? (C1, HIGH)

Why it matters: Implementers could omit an identity or verification check.

**Recommended:** Option A — Short, consistent names make it easy to check that no binding was skipped.

| Option | Description |
| --- | --- |
| A | Name the fields consistently in the data model and cite each constrained field directly in its implementing task. |
| B | Keep the model table and use its exact full field labels in the implementing tasks, including the missing bindings. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [data-model.md:7–11](data-model.md#review-history-and-publication-state), [foundational prerequisites](tasks.md#phase-2-foundational-prerequisites).

`field-coverage` · T002, T003, T007, T008 and T011 field references.
[C1: tasks.md:22–25](https://github.com/PerfectThymeTech/agentic-engineering/blob/ed78d66bd9bd042fb5ef60920ac25e25bde31f60/specs/180-verify-review-acknowledgments/tasks.md#L22-L25),
42–45 and 55–56: the data model lists compound fields and the tasks use
incomplete shorthand. Examples of missing or shortened citations:

| Task | Fields to identify explicitly |
| --- | --- |
| T002 | `Instruction.original comment ID/URL`, `Instruction.human login`, `Instruction.full head`, `Group claim.original response ID`, `Group claim.complete context digest` |
| T003 | `Fix proof.authenticated review reply ID/URL`, `Fix proof.exact tested head`, `Fix proof.linked workflow/run/attempt/job IDs` |
| T003, T007–T008 | `Effect.originating run/attempt`, `Effect.observed reply ID/URL or resolution evidence` |
| T011 | `Operational summary.source run/attempt`, `Operational summary.distinct effect keys`, `Operational summary.actual request/write counts` |

## Blocked

None.

## Settled

[@marvinbuss chose A for Q1–Q5](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7896778004)
on [P57057207, spec 9791c2b](https://github.com/PerfectThymeTech/agentic-engineering/blob/784a07cf86e399eaa45a35f90fea3dedbf5e546a/specs/180-verify-review-acknowledgments/questions.md).
Those [clarifications](spec.md#clarifications) still govern proof, layout,
dismissals, mixed groups and retry timing. They do not decide Q6–Q8.

### Frozen presentation

The `presented` record, empty prerequisites and empty evidence apply to
each choice. Each linked finding belongs to the scan above.

```json
{
  "presentation": {
    "gate": "analyze", "revision": "ed78d66bd9bd042fb5ef60920ac25e25bde31f60",
    "presentation_id": "Pd7a98363", "ready_ids": ["Q6", "Q7", "Q8"], "prior_ids": ["P57057207"]
  },
  "presented": {
    "gate": "analyze", "revision": "ed78d66bd9bd042fb5ef60920ac25e25bde31f60",
    "presentation_id": "Pd7a98363", "status": "ready"
  },
  "prerequisites": [], "evidence": []
}
```
