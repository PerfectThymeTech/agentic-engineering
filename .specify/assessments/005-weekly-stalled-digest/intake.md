# Idea Intake: Weekly digest of stalled SDD pull requests

- **Slug**: 005-weekly-stalled-digest
- **Created**: 2026-12-03
- **Source**: https://github.com/marvinbuss/agentic-engineering/issues/5
- **Type**: improvement

## Idea (as captured)

> Post a weekly digest comment on the SDD dashboard issue that lists every pull request that has waited on a human (`sdd:needs-input`) for more than 3 days, with a one-line next action each, so maintainers who check GitHub Mobile once a week don't miss them.

The requester asks whether this is worth building or whether enabling the
existing daily dashboard is sufficient. Constraints: no new services, reuse
Automations or GitHub Actions, and less than one day of work. The issue
explicitly identifies itself as a disposable harness end-to-end test.
[source: issue #5; confidence: high for the request, not proof of demand]

## Restated

Provide a weekly dashboard comment identifying pull requests waiting on human
input for over three days and the next action needed. Compare its value with
enabling the existing daily dashboard.

## Origin & Context

- **Raised by**: @marvinbuss, author of issue #5.
- **Trigger**: The requester reports that the daily dashboard ships disabled
  because daily updates are too noisy. This is a reported rationale, not yet
  measured notification evidence. [source: issue #5; confidence: medium]
- **Initial interaction**: Async issue assignment; round 1 answers were later
  received as recorded below.
- **Evidence links** (sanitized; host `github.com`; policy `allowlisted`):
  - https://github.com/marvinbuss/agentic-engineering/blob/main/tooling/repo/automations/sdd-daily-dashboard.json
  - https://github.com/marvinbuss/agentic-engineering/blob/main/docs/process.md
- **Retrieval**: Issue read through GitHub MCP; linked repository paths are
  available in the checkout for read-only inspection. No arbitrary URL client
  or redirects used.

## Human Clarifications — 2026-12-03

@marvinbuss answered Q1: A, Q2: A, Q3: A: the idea exists only to exercise
the assessment pipeline; weekly saved-filter inspection is sufficient; age
means over 72 continuous hours since the latest needs-input entry, unaffected
by unrelated activity and restarted on leaving/re-entering.
[source: @marvinbuss in PR #6,
https://github.com/marvinbuss/agentic-engineering/pull/6#issuecomment-7392591304;
confidence: high for stated intent, not measured product outcomes]

## First-Glance Unknowns (historical; answered above)

- [NEEDS CLARIFICATION: Is the reported need based on real missed human gates,
  or only a hypothetical scenario for the harness test?]
- [NEEDS CLARIFICATION: Does checking the existing dashboard body or saved
  needs-input filter weekly solve the problem, or is a new comment necessary?]
- [NEEDS CLARIFICATION: Does three days mean continuous time since entering
  needs-input, and what outcome would demonstrate success?]
