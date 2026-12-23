---
feature: 278-timeline-omission-check
gate: clarify
round: 4
status: open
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

## Q12: Head sample placement

**Question:** Where should the check take REST samples of #185's head, given that a change and return between two samples can't be detected in any option? ([FR-007](spec.md), [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5032804408))

Why it matters: more samples narrow the unobserved gap but use more of the 40 history requests.

**Recommended:** Option A: it samples before and after every read, so each
read is bracketed, and leaves about half the request limit for larger
histories.

| Option | Description |
| --- | --- |
| A | Around every read: 5 REST samples; 21 of 40 requests at today's sizes |
| B | Before every REST page: 18 samples; 34 of 40 requests |
| C | Pass boundaries only (old design): 3 samples; 19 of 40 |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: FR-007, US2 scenario 3, SC-002,
[plan *Reads*](plan.md), findings E5032479844 and E5032646269.
Scope, premises and consequences: every option compares every sample,
GraphQL `headRefOid` included, with the authorized head and stops on any
difference or failed read. The size of task T017 and the request headroom
follow from the answer.

## Q13: Trusted entry point

**Question:** Since GitHub can't stop code from another ref from running with a read-only job token, should a result count only when GitHub's run record proves it ran the reviewed default-branch code, or should the feature be blocked? ([FR-010](spec.md), [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5033021150))

Why it matters: option A changes the scope of your decision (a binding on the result instead of on token use); option B stops the hosted check.

**Recommended:** Option A, flagged as a scope change: no design within
FR-011 can bind token use itself ([research R9](research.md#r9-trusted-entry-point)),
but GitHub's own run record, which the executed code can't change, can bind
the result to the reviewed definition and script.

| Option | Description |
| --- | --- |
| A | Count only runs whose GitHub record shows this workflow, `workflow_dispatch`, the default branch, the authorized revision and attempt 1; document that other code can still run with a read-only token |
| B | Block the feature: no further workflow change or dispatch; the ledger records the blocker |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: FR-010, FR-011, US2 scenario 8,
[contracts/workflow.md *Trusted entry point*](contracts/workflow.md),
finding E5032810579.
Scope, premises and consequences: premise from GitHub's documentation that a
dispatch runs the selected ref's definition and every job gets a token
(R9). Option A rewords FR-010 and adds a run-record check to the
maintainer's steps; T018 then documents and tests it. Option B leaves T018 as
the recorded blocker, and Phase 6 implements only T015–T017 if you later
approve them.

## Blocked

None.

## Settled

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
