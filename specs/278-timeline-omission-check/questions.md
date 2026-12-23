---
feature: 278-timeline-omission-check
gate: analyze
round: 6
status: open
presentation_id: P278f
---

# Open questions: analyze round 6

**P278f** covers design revision 2 at
[`799b3ae`](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md) (spec and plan unchanged since `c150dc5`; `tasks.md`
and `contracts/authorization.md` remediated with the P278e answers).
Analyze pass 4 found one advisory finding and nothing else: no constitution
conflict, every FR and buildable SC has a task, the FR-010 block is stated
wherever a hosted run is described, and no task records evidence in
`tasks.md`.

**Correction:** the Q14 recommendation said the split would let the size
check pass. It doesn't: `size.py measure` now parses `tasks.md`, but counts
five story phases against a limit of four. Q14 Option B (one shared phase)
would have counted three. Q14 stays applied as answered; this question asks
how to deliver with the measured size. If you'd rather reopen Q14 instead,
say so in your reply.

The agent paused because this decision needs a human. Answer it from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278f Q16: B`. Copy the presentation ID P278f.
- **In a live agent session**, answer in chat when the agent asks.

`Q16: yes` or `Q16: recommended` accepts the recommendation. This advisory
has no risk-acceptance or short-answer option.

Nothing here authorizes implementation, a workflow change, a dispatch, a
hosted read, a policy or permission change, or a release of the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "799b3ae", "pass": 4, "finding_ids": ["SIZE"]}
```

## Ready

## Q16: Delivery size

**Question:** How should this feature be delivered now that `tasks.md` has
more story phases than the review-size limit? (SIZE, MEDIUM)

Why it matters: the size advisory asks for a delivery choice whenever a
limit is exceeded; the choice sets whether T015–T020 stay in this pull
request.

| Measurement | Value | Limit | Exceeded |
| --- | --- | --- | --- |
| Tasks | 20 (14 done, 6 open) | 40 | no |
| Story phases | 5 | 4 | **yes** |
| Largest phase | 5 tasks | 15 | no |

Story phases: [Phase 2](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L33) (US1),
[Phase 3](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L74) (US2), [Phase 4](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L126) (US3),
[Phase 6](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L162) (US2), [Phase 7](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L199) (US3).
Largest phase: [Phase 3](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L74), 5 tasks.

**Recommended:** Option B: no slice can merge on its own. Each slice edits
`tooling/ci/timeline_omission.py` and its tests, the proposal below is
strictly sequential (S1 → S2 → S3, no parallel group), and 14 of 20 tasks are
already implemented in this pull request. Keeping one pull request with the
existing checkpoints (one phase per implement session, one commit per task)
holds each review step to at most three tasks.

| Option | Description |
| --- | --- |
| A | Split |
| B | Keep one PR with #176 checkpoints |
| C | Trim scope |

**Split proposal** (validated with `size.py check-proposal`: every criterion
has one owner and an integration check; groups `[S1]`, `[S2]`, `[S3]` run in
sequence). Parent: #278,
[spec at `c150dc5`](https://github.com/PerfectThymeTech/agentic-engineering/blob/c150dc55c8f8afc11aa1f4d290d9cb1fb04e3429/specs/278-timeline-omission-check/spec.md), requirements FR-001–FR-018, shared decisions
Q1–Q15.

| Group | Issue | Scope | Requirements | Owned criteria → expected result | Depends on | Integration check |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | S1: Offline comparison and bounded read-only reader | T001–T014 as implemented (design revision 1) | FR-001–FR-006, FR-011–FR-015, FR-018 | US1/AC1–AC7 → offline examples give the expected classification or stop; US2/AC1 → identical simulated passes classify; US2/AC2 → each broken authorization rule stops before history reads; US2/AC5 → a second attempt stops | none | US1/AC1–AC7, US2/AC1, US2/AC2, US2/AC5: the feature unit tests pass offline |
| 2 | S2: Reader design revision 2 | T015–T017: repeated page digests, reserve before and after each request, head₀–head₄ | FR-007, FR-008, FR-009 | US2/AC3 → a differing head sample stops with `head_changed`; US2/AC4 → a reached limit stops before classification; US2/AC6 → a repeated nonempty page stops with `repeated_page`; US2/AC7 → a response below the reserve stops | S1 | US2/AC1, AC3, AC4, AC6, AC7: reader tests pass with the fake transport |
| 3 | S3: Hosted-run blocker and revised documentation | T018–T020 | FR-010, FR-016, FR-017 | US2/AC8 → the docs state the run is blocked and not dispatched; US3/AC1 → no outcome changes a gate, label, lock or hold; US3/AC2 → the docs say what an ordered omission doesn't decide | S2 | US2/AC8, US3/AC1, US3/AC2: the suite passes and the workflow diff from `e6a4d41` is empty |

Depends on: none. Covers: [tasks.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/799b3ae1e1bff56869de367cfe01a08b3e693654/specs/278-timeline-omission-check/tasks.md#L162); finding SIZE
(MEDIUM, pass 4). Scope, premises and consequences: delivery of #278 in
#282; exceeded `story_phases`; the split slices are sequential and share one
module. Choosing a delivery option doesn't approve implementation.

## Blocked

None.

## Settled

- P278e (analyze round 5) is frozen at
  [`b255e40`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b255e40b4ddbb74b2b8f95b02a39be9d3972be55/specs/278-timeline-omission-check/questions.md),
  scan `{"revision": "c150dc5", "pass": 3, "finding_ids": ["T1", "I1"]}`.
- Q14 (Phase 6 structure): **A**, split into *Phase 6: User Story 2*
  (T015–T017), *Phase 7: User Story 3* (T018–T019) and *Phase 8: Polish*
  (T020); task IDs, wording and dependencies unchanged. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7995586218)) to P278e at `c150dc5`. Covers: finding T1
  (MEDIUM, pass 3). Applied in `799b3ae`; its size premise was wrong (see the
  correction above).
- Q15 (hosted-run wording after the FR-010 blocker): **A**, the Phase 6 and
  Phase 7 goals record the blocker instead of the trusted entry point, the
  Implementation Strategy says the hosted run is blocked and names Phases
  6–8, and `contracts/authorization.md` opens with the block. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7995586218)) to P278e at `c150dc5`. Covers: finding I1
  (MEDIUM, pass 3). Applied in `799b3ae`.

- P278d (clarify round 4) is frozen at
  [`7b11ffe`](https://github.com/PerfectThymeTech/agentic-engineering/blob/7b11ffe7907881935b0835248fca7a245859c129/specs/278-timeline-omission-check/questions.md).

- Q12 (head sample placement): **A**, around every read: REST samples
  before the first read and after each of the four reads (head₀–head₄), 21
  of 40 history requests at the earlier sizes. Answered by @marvinbuss
  ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693))
  to P278d at `e6a4d41`. Covers: FR-007, US2 scenario 3, SC-002, findings
  E5032479844 and E5032646269.
- Q13 (trusted entry point): **B**, block the feature: no further workflow
  change or dispatch, and the ledger records the blocker. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693))
  to P278d at `e6a4d41`. Covers: FR-010, FR-011, FR-016, FR-017, US2
  scenario 8, finding E5032810579.
- Q1–Q5 (clarify round 1,
  [P278a](https://github.com/PerfectThymeTech/agentic-engineering/blob/5d57bc04c4eb5bf10ee8084b69e62e355230e770/specs/278-timeline-omission-check/questions.md)),
  Q6–Q10 (analyze round 2,
  [P278b](https://github.com/PerfectThymeTech/agentic-engineering/blob/0a034d8c0feca352937b419454f7d109d8016d4c/specs/278-timeline-omission-check/questions.md))
  and Q11 (approval round 3,
  [P278c](https://github.com/PerfectThymeTech/agentic-engineering/blob/3d2b417ea33542287f8b5558dc8209bccc95a4d6/specs/278-timeline-omission-check/questions.md)),
  all answered by @marvinbuss and recorded in the spec and the
  [ledger](gates.md). Q11's approval covered design `0a034d8` and doesn't
  carry over to this revision.
- The four review decisions (sampled head stability, repeated page content,
  reserve checks before and after every request, trusted entry point or
  block) are @marvinbuss's inline triage decisions on this pull request,
  recorded in spec *Clarifications → Design revision 2*. Q12 and Q13 only ask
  how to apply them.
