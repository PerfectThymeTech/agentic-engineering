---
feature: 278-timeline-omission-check
gate: clarify
round: 4
status: answered
presentation_id: P278d
---

# Open questions: clarify round 4

**P278d** covers design revision 2 (spec
[`9ed3403`](https://github.com/PerfectThymeTech/agentic-engineering/blob/9ed3403/specs/278-timeline-omission-check/spec.md)
and the plan revision after it). It applies the four review decisions on this
pull request (spec *Clarifications → Design revision 2*). Two choices need a
person before analyze and a fresh implementation approval.

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278d Q12: A, Q13: B`. Copy the presentation ID P278d.
- **In a live agent session**, answer in chat when the agent asks.

Name either or both ready IDs in one reply. Omitted items stay open.
`Q12: yes` or `Q12: recommended` accepts the recommendation. Short answers
allow five words. Write `defer Qn: <reason>` to defer a low-impact question.

Nothing here authorizes implementation, a workflow change, a dispatch, a
hosted read, a policy or permission change, or a release of the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).

## Ready

None. Both questions are answered; the presented list, with its options and
recommendations, is frozen at
[`e6a4d41`](https://github.com/PerfectThymeTech/agentic-engineering/blob/e6a4d414096f13340269edbb6d1c309f49bcbb8e/specs/278-timeline-omission-check/questions.md).

## Blocked

None.

## Settled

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
