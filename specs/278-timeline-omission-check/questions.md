---
feature: 278-timeline-omission-check
gate: analyze
round: 5
status: open
presentation_id: P278e
---

# Open questions: analyze round 5

**P278e** covers design revision 2 at
[`c150dc5`](https://github.com/PerfectThymeTech/agentic-engineering/blob/c150dc55c8f8afc11aa1f4d290d9cb1fb04e3429/specs/278-timeline-omission-check/spec.md) (spec, plan and tasks after the P278d answers).
Analyze pass 3 found two MEDIUM findings and nothing else: no constitution
conflict, every FR and buildable SC has a task, and no task records evidence
in `tasks.md`. Both need a person before the implementation approval is asked.

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278e Q14: A, Q15: A`. Copy the presentation ID P278e.
- **In a live agent session**, answer in chat when the agent asks.

Name either or both ready IDs in one reply. Omitted items stay open.
`Q14: yes` or `Q14: recommended` accepts the recommendation.
`accept Q14: <reason>` accepts a MEDIUM finding as a known risk. Short answers
allow ten words.

Nothing here authorizes implementation, a workflow change, a dispatch, a
hosted read, a policy or permission change, or a release of the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

## Ready

### Q14: Phase 6 structure

**Question:** How should Phase 6 be structured so the review size can be
measured? (T1, MEDIUM)

Why it matters: Phase 6 has a descriptive title but holds `[US2]` and `[US3]`
tasks ([tasks.md:162](https://github.com/PerfectThymeTech/agentic-engineering/blob/c150dc55c8f8afc11aa1f4d290d9cb1fb04e3429/specs/278-timeline-omission-check/tasks.md#L162)), so `size.py measure` rejects
`tasks.md` and the review size can't be checked. One implement session takes
one phase, so the structure also sets how many sessions Phase 6 needs.

**Recommended:** Option A: each phase then delivers one story's revision, and
the size check passes without labeling story work as shared.

| Option | Description |
| --- | --- |
| A | Split Phase 6 into *Phase 6: User Story 2* (T015–T017), *Phase 7: User Story 3* (T018–T019) and *Phase 8: Polish* (T020). Task IDs, wording and dependencies unchanged; three implement sessions. |
| B | Retitle it *Phase 6: Cross-cutting design revision 2* and keep all six tasks in it; one implement session. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

### Q15: Hosted-run wording after the FR-010 blocker

**Question:** How should the remaining hosted-run wording reflect the FR-010
blocker? (I1, MEDIUM)

Why it matters: the Phase 6 goal still lists "the trusted entry point" as work
([tasks.md:164-166](https://github.com/PerfectThymeTech/agentic-engineering/blob/c150dc55c8f8afc11aa1f4d290d9cb1fb04e3429/specs/278-timeline-omission-check/tasks.md#L164-L166)), the Implementation Strategy says
the hosted path "only runs later under a separate authorization"
([tasks.md:230-232](https://github.com/PerfectThymeTech/agentic-engineering/blob/c150dc55c8f8afc11aa1f4d290d9cb1fb04e3429/specs/278-timeline-omission-check/tasks.md#L228-L232)), and the authorization contract
gives dispatch steps with no mention of the block
([contracts/authorization.md:1-18](https://github.com/PerfectThymeTech/agentic-engineering/blob/c150dc55c8f8afc11aa1f4d290d9cb1fb04e3429/specs/278-timeline-omission-check/contracts/authorization.md#L1-L18)).
A reader could take these as permission to run what Q13 blocked.

**Recommended:** Option A: every place that describes a run then states the
block, matching spec FR-010 and the documentation task T018.

| Option | Description |
| --- | --- |
| A | In `tasks.md`, reword the Phase 6 goal to record the blocker instead of the trusted entry point, and the Implementation Strategy to say the hosted run is blocked (FR-010) and to name Phase 6. Add one line atop `contracts/authorization.md`: these steps apply only after a separate human decision lifts the block. |
| B | Reword `tasks.md` only; leave `contracts/authorization.md` as the procedure for after a lift. |
| C | Accept as a known risk |
| Short | Your own resolution (10 words or fewer) |

## Blocked

None.

## Settled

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
