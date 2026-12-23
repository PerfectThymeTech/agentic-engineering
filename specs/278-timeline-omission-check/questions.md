---
feature: 278-timeline-omission-check
gate: implement
round: 9
status: answered
presentation_id: P278i
---

# Open question: implement round 9 (answered)

**P278i**: while running T024 (offline validation only) on `79f7225`, I
reviewed the rate cases on failed responses against FR-009 and US2
acceptance 7, as asked in
[PR #282 comment 8006054080](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8006054080).
The artifacts disagree on which reported allowance must be checked before a
source failure, so choosing a reading needs a human decision. I didn't change
the design, the code, the tests or the workflow, and T024 is not ticked.

The agent paused because this decision needs a human. Answer from any device
(GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot`, for
  example: `@copilot P278i Q19: B`. Keep the presentation ID.
- **In a live agent session**, answer in chat when the agent asks.

No answer changes the workflow, dispatches it, authorizes a hosted read,
lifts the FR-010 block (Q13: B), decides a review thread or amends the
[#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897).
Earlier decisions are in the spec, the [ledger](gates.md) and
[P278h](https://github.com/PerfectThymeTech/agentic-engineering/blob/e5241aaf7b9cf1075477f202d2e950989eff0a0d/specs/278-timeline-omission-check/questions.md)
(Q18, approval of design `3d275a7`, which covers T021–T024 only).

## Q19: Rate information on failed responses

**Question:** Which reported allowance must a failed response have checked against the reserve before it stops with `source_unavailable`? (FR-009, US2 acceptance 7)

Why it matters: four failure paths report an allowance below 50% and still
stop with `source_unavailable` instead of `rate_reserve`.

**Recommended:** Option B: FR-009, US2 acceptance 7 and the documentation
already say any failed response that reports its allowance is checked, and
stopping with `rate_reserve` is the more cautious result.

| Option | Description |
| --- | --- |
| A | Keep the narrow reading in plan *Budget*, research R5, data-model and T023: only REST `X-RateLimit-*` headers on a non-200 response and a GraphQL `rateLimit` returned with `errors`. No code change; a docs-only task aligns the wording, then T024. |
| B | Any usable reported allowance: `X-RateLimit-*` headers of every failed REST or GraphQL response (any status, a 200 with `errors`, an unreadable or oversized body, and the `GET /rate_limit` baseline) and a GraphQL `rateLimit` with `errors`; any report below 50% stops with `rate_reserve`. Design revision 4: gates reopen, offline repair with tests first, fresh approval. |
| Short | Give other direction (ten words) |

Depends on: none. Covers: [FR-009](spec.md), US2 acceptance 7,
[plan *Budget*](plan.md), [research R5](research.md),
[data-model](data-model.md), T023, `docs/timeline-omission-check.md`
(*Reserve checks* and the `source_unavailable` row).

Scope, premises and consequences:

- **The disagreement.** FR-009 says "a failed REST or GraphQL response that
  reports usable rate information is checked against the reserve before it
  is treated as a source failure", and US2 acceptance 7 says "any response
  that reports an allowance below the reserve". The docs written in T023 say
  "a failed REST or GraphQL response that still reports its allowance, in
  its rate headers or in the `rateLimit` returned with GraphQL `errors`", and
  the `source_unavailable` row says its response "reported no allowance
  below 50%". The plan, research R5, the data model and T023 name only REST
  headers on a non-200 response and a GraphQL `rateLimit` with `errors`.
- **What the code at `79f7225` does** (fake transport, one request each):
  - Checked before the failure, stops with `rate_reserve`: REST non-200 with
    low headers; REST 200 with an unreadable body and low headers; GraphQL
    502 with low headers; GraphQL `errors` with a low `rateLimit`.
  - Not checked, stops with `source_unavailable`:
    1. a REST 200 whose body is over the 10 MiB limit, with low headers (the
       transport stops before it returns the headers);
    2. a `GET /rate_limit` baseline 200 with an invalid body and low headers
       (the baseline's headers are never read);
    3. a GraphQL 200 with `errors` and no usable `rateLimit`, or with an
       unreadable body, and low `X-RateLimit-*` headers;
    4. a GraphQL 200 with `errors`, a `rateLimit` above the reserve and
       low headers.
- **A:** the four paths stay `source_unavailable`. The plan's named sources
  define FR-009's "usable rate information", GraphQL headers count only on a
  non-200 response, and the docs wording is narrowed to match.
- **B:** the four paths stop with `rate_reserve`. This changes FR-009's
  wording, the plan, research R5, the data model and the docs, adds tasks,
  and needs a fresh implementation approval before the repair.
- Either way, a failure without any usable reported allowance still stops
  with `source_unavailable`, and nothing is retried.

**Answer:** B — by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8006715801)
on 2026-12-23 (P278i): reconcile design revision 4 with FR-009 and US2
acceptance 7 for any usable reported allowance, follow the design gates and
stop for questions or fresh implementation approval. This answer doesn't
approve implementation, change the workflow, dispatch it, authorize a hosted
read, use a hosted result, decide a review thread or amend the #185 hold. Q13:
B, the FR-010 block and the #185 hold are unchanged.
