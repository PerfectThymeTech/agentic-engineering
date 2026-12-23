---
feature: 278-timeline-omission-check
gate: implement
round: 11
status: answered
presentation_id: P278k
---

# Open question: implement round 11 (answered)

**P278k**: while running T024 (offline validation only) on `2357107`, I
checked the review observation in
[review 6486458244](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#pullrequestreview-6486458244)
with an offline fake response, as asked in
[PR #282 comment 8007933154](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8007933154).
The observation holds: a GraphQL response with `errors`, an adequate
allowance and a cost above the declared charge stops with
`source_unavailable`, while
[contracts/output.md](contracts/output.md) lists "a GraphQL response reports
a cost above the declared charge" under `rate_reserve` without exception.
Choosing which artifact governs needs a human decision. I didn't change the
design, the code, the tests, the docs or the workflow, and T024 is not
ticked.

The agent paused because this decision needs a human. Answer from any device
(GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278k Q21: A`. Keep the presentation ID.
- **In a live agent session**, answer in chat when the agent asks.

No answer changes the workflow, dispatches it, authorizes a hosted read or
the use of a hosted result, lifts the FR-010 block (Q13: B), decides a
review thread or amends the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Earlier decisions are in the spec, the [ledger](gates.md) and
[P278j](https://github.com/PerfectThymeTech/agentic-engineering/blob/2357107891e66676c1e6afed3bebd0a49f109ef7/specs/278-timeline-omission-check/questions.md)
(Q20, approval of design `7f75f56`, which covers T025 and T024 only).

## Q21: Cost above the declared charge on a GraphQL response with errors

**Question:** Must a GraphQL response that reports a usable `rateLimit.cost` above the declared charge stop with `rate_reserve` even when it also carries `errors` or a non-200 status? (FR-009, plan *Budget*, contracts/output.md)

Why it matters: today such a response stops with `source_unavailable`, and
the contract's `rate_reserve` row says it should stop with `rate_reserve`.

**Recommended:** Option A: the contract's `rate_reserve` row, the data model
and the docs already state the cost rule without exception, and stopping
with `rate_reserve` is the more cautious result, as Q19: B chose for
allowances.

| Option | Description |
| --- | --- |
| A | Any usable reported cost: a GraphQL body's integer `data.rateLimit.cost` above the declared charge stops with `rate_reserve` before `errors` or a non-200 status is mapped to `source_unavailable`. A missing or unusable cost on a failed response still stops with `source_unavailable`; on a successful response it still stops with `rate_reserve`. Design revision 5 at plan level: tasks, analyze and approval reopen, offline repair with tests first, fresh approval. |
| B | Successful responses only: the cost check stays part of a successful GraphQL response's required source, as the plan's *Budget* reads now. A response with `errors` or a non-200 status stops with `source_unavailable` whatever its cost. No code change; contracts/output.md, the data model and the docs are narrowed to "a successful GraphQL response"; tasks, analyze and approval reopen for that docs-only task. |
| Short | Give other direction (ten words) |

Depends on: none. Covers: [plan *Budget*](plan.md),
[contracts/output.md](contracts/output.md) (`rate_reserve` and
`source_unavailable` rows), [data-model](data-model.md) (*Budget*),
[research R5](research.md), T025 ("keep ... the GraphQL cost check"),
`docs/timeline-omission-check.md` (*Reserve checks* and the
`stopped=rate_reserve` row). FR-009 in the spec doesn't mention the cost.

Scope, premises and consequences:

- **The disagreement.**
  - [contracts/output.md](contracts/output.md) `rate_reserve`: "... or a
    GraphQL response reports a cost above the declared charge", with no
    status or `errors` exception. Its `source_unavailable` row ("a request
    fails ... and its response reports no usable allowance below 50%")
    doesn't mention the cost, so both rows match the probe.
  - The data model: "After a response: refuse when the reported allowance is
    below 50% or a GraphQL cost exceeds the declared charge."
  - The docs: "After each response, ... and so does a GraphQL response that
    reports a cost other than 0 or 1."
  - The plan *Budget*: "After the response: ... A GraphQL response must also
    report `rateLimit.cost` no higher than the declared charge", but later
    "A response that succeeds still needs its required source: ...
    `rateLimit` (with its `cost`) for GraphQL", after a failed response,
    GraphQL `errors` included, is mapped to `source_unavailable`.
- **What the code at `2357107` does** (`FakeGitHub` from
  `tooling/tests/test_timeline_omission.py`, one GraphQL history request
  each, `known_budget()`; the probe lived in `/tmp` and isn't committed):

  | Case | `rateLimit` | Stop |
  | --- | --- | --- |
  | Probe: 200 with `errors` | cost 2, 4990 of 5000 | `source_unavailable` |
  | Ordinary cost control: 200 without `errors` | cost 2, 4990 of 5000 | `rate_reserve` |
  | Control: 200 with `errors` | cost 1, 4990 of 5000 | `source_unavailable` |
  | Control: 200 with `errors` | cost 2, 10 of 5000 | `rate_reserve` |
  | 502 with a readable body | cost 2, 4990 of 5000 | `source_unavailable` |
  | 200 with `errors` | no cost, 4990 of 5000 | `source_unavailable` |

  `Reader._send` checks every usable allowance, then maps `errors` in
  `Reader.graphql` to `source_unavailable` before `Budget.charged` reads
  the cost.
- **A:** the probe and the 502 case stop with `rate_reserve`. The plan's
  *Budget* says the cost is checked before a failure is mapped; the
  contract, data model and docs keep their wording. New task, tests first,
  then T024.
- **B:** the code stays. The contract's `rate_reserve` row, the data model
  and the docs say the cost rule applies to a successful GraphQL response,
  and a docs-only task aligns them before T024.
- Either way, nothing is retried, every usable allowance is still checked
  first (Q19: B), and no request follows the stop.

**Answer:** A — by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009013042)
on 2026-12-23 (P278k): enforce any usable reported integer cost above the
declared charge as `rate_reserve` before GraphQL `errors` or a non-200
status is mapped to `source_unavailable`, and keep the specified missing or
unusable cost behavior. Revise the plan, tasks and analysis offline and ask
for fresh approval before implementation. This answer doesn't approve
implementation, change the workflow, dispatch it, authorize a hosted read,
use a hosted result, activate anything or amend the #185 hold. Q13: B, the
FR-010 block and the #185 hold are unchanged.
