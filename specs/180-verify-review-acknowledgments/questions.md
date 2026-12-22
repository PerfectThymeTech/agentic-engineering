---
feature: 180-verify-review-acknowledgments
gate: analyze
round: 4
status: answered
presentation_id: P1e4f017e
revision: f89e0a66c36c85867c78eb32ade3082a3ccd619d
---

# Open questions: analyze round 4

**P1e4f017e** · Answer any or all ready questions in one comment on
[PR #250](https://github.com/PerfectThymeTech/agentic-engineering/pull/250).
For example, to choose all recommendations:
`@copilot P1e4f017e Q16: A, Q17: A, Q18: A, Q19: A`.
Choose `A` or `B`, `yes` to accept a recommendation, or a short answer of
up to ten words. Omitted questions stay open. Implementation approval is
separate and not requested here.

Analysis pass 4 checks the [E5019016575 design revision](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#discussion_r5019016575)
at `f89e0a6`: [data model](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/data-model.md#comment-metadata),
[contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/contracts/publication.md#inputs-and-trust),
[plan](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/plan.md#source-code-repository-root),
[quickstart](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/quickstart.md)
and [T023](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/tasks.md#phase-6-design-revision---timeline-comment-metadata-e5019016575).
The spec is unchanged. The [approval at `e42a2bd`](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7913975076)
does not cover this revision. Earlier rounds:
[clarify round 2](https://github.com/PerfectThymeTech/agentic-engineering/blob/52b48c6435ed7e4073fc340e14d41b9b29d2905b/specs/180-verify-review-acknowledgments/questions.md)
and [analyze round 3](https://github.com/PerfectThymeTech/agentic-engineering/blob/e42a2bdf69fc1e6a8a7d51e4f7b9e98d4cf9d7cc/specs/180-verify-review-acknowledgments/questions.md).

### Analysis scan

```json
{"revision":"f89e0a66c36c85867c78eb32ade3082a3ccd619d","pass":4,"finding_ids":["U1","I1","L1","C1"]}
```

## Settled

All four answered by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/250#issuecomment-7958288232)
on `P1e4f017e` at design `f89e0a6` (Project form selection, Option A each).
`decisions.py`: 4 settled, 0 reply issues; U1, I1, L1 and C1 each have one
disposition. The presented options are frozen below.

- Q16: A. A recorded edit or minimization on a grouped command earns no
  credit in offline selection and attribution; the live parser is
  unchanged. Covers U1 (HIGH).
- Q17: A. Check a bound claim's conflict before the coverage gap; report
  `unclear_claim` with the timeline `history_gap` row. Covers I1 (HIGH).
- Q18: A. Emit the grouped instruction link only with a recorded
  `minimized: false`. Covers L1 (MEDIUM).
- Q19: A. Exact per-fixture outcomes, `coverage: "untrusted"` asserted and
  both fields on the inline reader literal. Covers C1 (MEDIUM).

## Presented (frozen)


### Q16: Explicitly edited grouped command

**Question:** Should a grouped command with a recorded edit or minimization lose trust, as one with missing metadata does? (U1, HIGH)

Why it matters: Today an edited command still earns `proven_fix` or a `confirmed` reply.

**Recommended:** Option A: The data model already says an edited command earns no credit, so the code must match it.

| Option | Description |
| --- | --- |
| A | T023 also treats a non-null `last_edited_at` or a true `minimized` on a grouped command as ineligible in offline selection and attribution. The shared live parser is unchanged. |
| B | Keep T023 to missing fields. Remove the "value rules are unchanged" sentence and track recorded edits as a separate finding. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [FR-013](spec.md#functional-requirements), [comment metadata](data-model.md#comment-metadata).

`edited-grouped-command` · Offline grouped selection and historical attribution.
[U1: data-model.md:28–29](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/data-model.md#L28-L29)
says a minimized or edited command earns no credit. But in
`tooling/ci/triage_report.py`, grouped selection (~654) and attribution
(~1079–1086) compare `updated_at` with `created_at` and ignore
`last_edited_at`. Setting it on the six.json command still gives six
`proven_fix`. On interrupted.json the reply stays `confirmed`.

### Q17: Claim conflict under an untrusted timeline

**Question:** Should a bound claim that conflicts with a newer response still read `unclear_claim` when the timeline is untrusted? (I1, HIGH)

Why it matters: The design says `unclear_claim` is kept, but the conflict check runs after the coverage check.

**Recommended:** Option A: Reconfirmation is required whatever the coverage, as Q14 and the contract say.

| Option | Description |
| --- | --- |
| A | Check a bound claim's conflict before the coverage gap. Report `unclear_claim` with the timeline `history_gap` row, and test both claim paths. |
| B | Narrow the rule: only missing or unbound indexes keep `unclear_claim`. A conflicting bound claim reads `history_gap`. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [FR-014](spec.md#functional-requirements), [report contract](contracts/publication.md#report).

`claim-conflict-under-untrusted-timeline` · Grouped selection order.
[I1: data-model.md:30–33](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/data-model.md#L30-L33)
and [contract](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/contracts/publication.md#L61-L62):
missing or unbound indexes return reconfirmation before the coverage check
(~611–617). A bound claim that conflicts with a newer eligible response is
found after it (~652). With only the validator fix, that case changes from
`unclear_claim` to `incomplete`.

### Q18: Instruction link with unknown visibility

**Question:** Should the report omit a grouped instruction link when the response's visibility isn't recorded? (L1, MEDIUM)

Why it matters: The contract allows only validated public links, and a comment that isn't proven visible isn't validated.

**Recommended:** Option A: Rows and reasons stay; only the unproven link is left out.

| Option | Description |
| --- | --- |
| A | Emit the grouped instruction link only when `minimized: false` is recorded. Keep rows, reason codes, effects and independently verified thread links. |
| B | Accept as a known risk: a link is a reference, not credit. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [FR-015](spec.md#functional-requirements), [report contract](contracts/publication.md#report).

`link-needs-recorded-visibility` · Link construction.
[L1: contracts/publication.md:39–44](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/contracts/publication.md#L39-L44):
link selection uses `not response.get("minimized")` (~600, ~997–1013), so a
missing field still yields the instruction link on unclear-claim rows and on
uncertain historical effects.

### Q19: Precise T023 outcomes

**Question:** Should T023 and the data model state the exact outcome for each case? (C1, MEDIUM)

Why it matters: The current wording promises uncertain effects missing `history` in every case, which the fixtures can't show.

**Recommended:** Option A: Each check gets an observable outcome, and the full suite stays green.

| Option | Description |
| --- | --- |
| A | six.json cases: no credit and no effects. interrupted.json: blocking uncertain rows missing `history` where the response is identifiable. Assert `coverage: "untrusted"`, and add both fields to the inline reader literal. |
| B | Keep the current wording; the implementer interprets each case. |
| Short | Your own resolution in up to ten words. |

Depends on: none. Covers: [FR-011](spec.md#functional-requirements), [T023](tasks.md#phase-6-design-revision---timeline-comment-metadata-e5019016575).

`t023-expected-outcomes` · Data model wording and the T023 check.
[C1: tasks.md:54–56](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/tasks.md#L54-L56)
and [data-model.md:30–33](https://github.com/PerfectThymeTech/agentic-engineering/blob/f89e0a66c36c85867c78eb32ade3082a3ccd619d/specs/180-verify-review-acknowledgments/data-model.md#L30-L33):
withholding credit in six.json leaves no effects to mark uncertain. An
attributed reply whose response can't be identified misses `source`, not
`history`. The complete-reader test also builds a `commented` event inline,
so updating builders and fixtures alone won't keep it green.

## Blocked

None.

## Context

- Not findings: the spec needs no change. T023 is test-first, with exact
  paths and no evidence in `tasks.md`. Editing this feature's own report
  tests and fixtures keeps SC-008. The 115 current report tests pass.
- After your answers, the agent updates the design and T023, runs a fresh
  pass, and asks for implementation approval separately if it is clean.
