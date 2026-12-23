---
feature: 278-timeline-omission-check
gate: analyze
round: 12
status: open
presentation_id: P278l
---

# Open questions: analyze round 12

**P278l** covers design revision 5 at
[`461f887`](https://github.com/PerfectThymeTech/agentic-engineering/blob/461f88750b2bf1601debb86a96c601b8ad81fc1a/specs/278-timeline-omission-check/plan.md)
(the plan, research, data model, contracts, quickstart and tasks revised for
the P278k Q21: A
[answer](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009013042);
`spec.md` unchanged since `7f75f56`). Analyze pass 8 found one finding that
needs a human and the settled size advisory. There is no constitution
conflict, every FR-001–FR-018 maps to tasks (FR-009 → T023, T025, T026), and
no task records evidence in `tasks.md`.

The agent paused because this decision needs a human. Answer it from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278l Q22: A`. Copy the presentation ID P278l.
- **In a live agent session**, answer in chat when the agent asks.

`Q22: yes` or `Q22: recommended` accepts the recommendation. A short answer
allows ten words. I1 is HIGH, so it can't be accepted as a known risk.

Nothing here approves implementation, changes the workflow, dispatches it,
authorizes a hosted read or the use of a hosted result, lifts the FR-010
block (Q13: B), decides a review thread or amends the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Implementation approval is asked separately after a clean pass.

### Analysis scan

```json
{"revision": "461f887", "pass": 8, "finding_ids": ["SIZE", "I1"]}
```

## Ready

## Q22: Cost above the charge on a failure without a usable allowance

**Question:** How should a failed GraphQL response stop when it reports a usable cost above the declared charge but no usable allowance? (FR-009, I1, HIGH)

Why it matters: the spec and the revised plan give different stop reasons
for this response, so T026 can't test it against one rule.

**Recommended:** Option A: Q21: A asked for *any* usable reported cost above
the charge to stop with `rate_reserve`, and that is the more cautious result,
as Q19: B chose for allowances.

| Option | Description |
| --- | --- |
| A | Amend the spec: FR-009 adds that a GraphQL response reporting a usable integer cost above the request's declared charge stops with `rate_reserve`, whatever its status and with or without `errors`, even without a usable allowance; its last sentence becomes "A failure without any usable reported allowance and without a usable cost above the charge stops with `source_unavailable`". The US2 edge case and SC-003 say the same. T026 adds a test: a failed response with cost 2 and no usable allowance stops with `rate_reserve` after 1 request. A spec change reopens clarify, so a fresh clarify scan, the plan and tasks check and a new analyze pass come before approval. |
| B | Keep the spec and narrow the plan: in *Budget* → *Every reported cost* and the `rate_reserve` and `source_unavailable` rows of contracts/output.md, a failed response's cost is checked only when the response also reports a usable GraphQL allowance; without one it stops with `source_unavailable`, as FR-009 says. T026 adds that case as a positive control. Plan-level only: tasks, analyze and approval reopen. This departs from "any usable reported cost" in Q21: A for this one case. |
| Short | Your own resolution (10 words or fewer) |

Depends on: none. Covers: finding I1 (HIGH, pass 8):
[spec.md FR-009](https://github.com/PerfectThymeTech/agentic-engineering/blob/461f88750b2bf1601debb86a96c601b8ad81fc1a/specs/278-timeline-omission-check/spec.md#L398-L401),
[plan *Every reported cost*](https://github.com/PerfectThymeTech/agentic-engineering/blob/461f88750b2bf1601debb86a96c601b8ad81fc1a/specs/278-timeline-omission-check/plan.md#L244-L255),
[contracts/output.md](https://github.com/PerfectThymeTech/agentic-engineering/blob/461f88750b2bf1601debb86a96c601b8ad81fc1a/specs/278-timeline-omission-check/contracts/output.md)
(`rate_reserve` and `source_unavailable` rows),
[T026](https://github.com/PerfectThymeTech/agentic-engineering/blob/461f88750b2bf1601debb86a96c601b8ad81fc1a/specs/278-timeline-omission-check/tasks.md#L340-L362).

Scope, premises and consequences:

- **The conflict (I1, Inconsistency).** FR-009 ends: "A failure without any
  usable reported allowance stops with `source_unavailable`." The plan's
  *Every reported cost* (design revision 5) says a usable cost above the
  declared charge stops with `rate_reserve` on any failed GraphQL response,
  and the revised `source_unavailable` row in contracts/output.md follows the
  plan. For a failed response with, for example, `data.rateLimit` =
  `{"cost": 2}` and no usable `remaining` or `limit`, the spec says
  `source_unavailable` and the plan says `rate_reserve`. T026 doesn't test
  this case.
- **Not affected:** a failure that reports a usable allowance (above or
  below the reserve), a failure without a usable cost, and every successful
  response. Their stop reasons are the same under A and B.
- **P278k Q21: A** covered a response with errors or a non-200 status that
  reports an adequate allowance; it didn't consider a response without a
  usable allowance, so it doesn't decide this case.
- Either way, nothing is retried, no request follows the stop, the workflow
  isn't changed or dispatched, and implementation waits for a separate
  approval.

## Blocked

None.

## Settled

- Q16 (delivery size): **B**, keep one PR with #176 checkpoints. Answered by
  @marvinbuss ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7996228544))
  to P278f at `799b3ae`. Covers: finding SIZE (MEDIUM, pass 8). Pass 8
  measures 26 tasks, 9 story phases (limit 4) and a largest phase of 5
  tasks (Phase 3, `tasks.md` line 74); `size.py measure --compare` against
  the answered `["story_phases"]` adds no limit, so this is the verified
  continuing keep. Not a size reduction, a risk acceptance or
  implementation approval.
- Q21 (GraphQL cost on a failed response): **A**, answered by @marvinbuss
  ([reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009013042))
  to the implement question P278k, frozen at
  [`b32edf1`](https://github.com/PerfectThymeTech/agentic-engineering/blob/b32edf100835e37dd2f8a16d49a2ed929f812220/specs/278-timeline-omission-check/questions.md).
  Applied as design revision 5 in `dc23412` and `461f887`.
- Q20 (approval, P278j, frozen at
  [`2357107`](https://github.com/PerfectThymeTech/agentic-engineering/blob/2357107891e66676c1e6afed3bebd0a49f109ef7/specs/278-timeline-omission-check/questions.md))
  approved design `7f75f56` for T025 and T024 only. It doesn't carry over to
  design revision 5.
- Earlier decisions (P278a–P278i: Q1–Q19) are recorded in the spec's
  *Clarifications*, the [ledger](gates.md) and their frozen
  `questions.md` versions linked there.
