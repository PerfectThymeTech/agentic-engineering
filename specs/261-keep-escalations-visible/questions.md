---
feature: 261-keep-escalations-visible
gate: analyze
round: 2
status: answered
presentation_id: P261-A2
---

# Open questions: analyze round 2

Design revision 2 (`4713c56`) adds the [data model](data-model.md), the
[index rendering contract](contracts/decision-index.md) and a size boundary
for review threads
[E5016009692](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#discussion_r5016009692),
[E5016062985](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#discussion_r5016062985)
and
[E5016062948](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#discussion_r5016062948).
Analysis pass 2 found one decision that needs a person. The earlier
implementation approval doesn't cover this revision.

Answer on the pull request in one comment that starts with `@copilot`, with
this presentation ID: `@copilot P261-A2 Q5: A`. `Q5: yes` accepts the
recommendation, and `accept Q5: <reason>` accepts F1 as a known risk.

### Analysis scan

```json
{"revision": "4713c56", "pass": 2, "finding_ids": ["F1"]}
```

## Ready

None. @marvinbuss answered Q5 on the pull request
([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7949322028)):
`P261-A2 Q5: A`. The presented question stays below for the record.

### Q5: Residual size fallback (answered: A)

**Question:** When marked entries' excerpts are too short to make room
under the 60,000-byte limit, what should the index show? (FR-001, F1)

Why it matters: the plan keeps every entry and reply option in that case but
drops the marker, which FR-001 says the index MUST show.

**Recommended:** Option A: it keeps every entry and reply option, exactly as
before this fix, and the spec then states the exception instead of the plan
departing from it silently.

| Option | Description |
| --- | --- |
| A | Render every entry unmarked with full excerpts, and add a spec edge case for the whole size boundary (reopens clarify) |
| B | Use the existing inline-only fallback, and add a spec edge case (reopens clarify) |
| C | Keep the plan and spec as they are, and accept F1 as a known risk |
| Short | Provide a different short answer (up to 10 words) |

Depends on: none. Covers: [FR-001](spec.md#functional-requirements); F1
(MEDIUM): [contract step 3](contracts/decision-index.md#size-boundary)
omits the marker that FR-001 requires, and the spec doesn't mention that
marked entries' excerpts can be shortened near the limit.
Scope, premises and consequences: only complete renders that exceed the
limit even with every marked entry's excerpts emptied. The limit stays at
60,000 UTF-8 bytes; the inline-only fallback loses every entry and reply
option. A and B change `spec.md`, which reopens clarify for that edge case
only; C changes nothing.

## Blocked

None.

## Settled

- Q1: A, Q2: A and Q3: A (clarify round 1), recorded in the
  [spec clarifications](spec.md#clarifications). Covers: FR-001 to FR-005.
  Provenance: see below.
- Q4: implementation approval of design revision `f521555`. It doesn't
  cover design revision 2; a fresh approval follows a clean analysis.

## Provenance of the earlier answers

Review thread
[E5016062964](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#discussion_r5016062964)
asked what supports Q1 to Q4. The
[maintainer confirmation](https://github.com/PerfectThymeTech/agentic-engineering/pull/272#issuecomment-7948622314)
shows this, and no more:

- It was posted from @marvinbuss's account by Copilot, with his explicit
  permission, after he confirmed the answers in the Project decision form
  on 2026-12-22. He didn't type it himself.
- It confirms Q1: A, Q2: A, Q3: A and the Q4 approval of the spec, plan and
  tasks at `f521555d2339889ca38d5fdf77849400ef3f76f8`.
- It doesn't approve this revision, and says so.

The Q4 record above ("as relayed by the coordinating session") and the
spec's clarifications rely on that relay. To leave no doubt under
Constitution II, the approval request after a clean analysis will ask
@marvinbuss to post one comment personally, in this form, with the
revision filled in:

`@copilot P261 confirm Q1: A, Q2: A, Q3: A; approve design revision <sha>`
