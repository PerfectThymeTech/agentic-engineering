# Problem Definition: Weekly visibility of human-blocked SDD work

- **Slug**: 005-weekly-stalled-digest
- **Created**: 2026-12-03
- **Inputs used**: intake.md, research.md

## Problem Statement

The original hypothesis was that maintainers checking GitHub Mobile weekly
may overlook human-blocked SDD work. The requester has now confirmed this is
only a harness exercise and weekly saved-filter inspection is sufficient;
there is no established unmet product need for this request.
[source: @marvinbuss in PR #6, comment 7392591304; confidence: high for
stated intent, not a general claim about other maintainers]

## Affected Users & Stakeholders

- **Users**: Repository maintainers checking Mobile weekly—the audience named
  by the requester. [source: intake.md; confidence: medium]
- **Stakeholders**: @marvinbuss, who raised the idea and must accept or override
  its assessment verdict. [source: issue #5; docs/assessment.md; confidence:
  high]
- ASSUMPTION: Contributors awaiting decisions benefit if avoidable delays
  decrease; no contributor interviews were supplied. (confidence: low)

## Goals

- Make human-blocked work and its next required decision discoverable during
  a weekly check. [source: issue #5; confidence: high for requested outcome]
- Avoid unnecessary reporting noise while retaining human control of gates.
  [source: issue #5; docs/process.md, Human loops; confidence: high for intent]
- Determine whether existing visibility mechanisms suffice before investing
  in another one. [source: issue #5, Decision needed; confidence: high]

## Non-Goals

- Changing human approval rules, answering questions automatically, or merging
  work. [source: constitution, principle II; confidence: high]
- Adding services or exceeding the less-than-one-day appetite.
  [source: issue #5, Constraints; confidence: high]
- Building any reporting behavior in this assessment PR.
  [source: docs/assessment.md; confidence: high]

## Success Metrics

These were proposed measurements, not approved targets or observed results.
Q1: A establishes no product pilot is needed for this harness-only idea;
none of the targets below is promoted to an approved requirement.
[source: @marvinbuss in PR #6, comment 7392591304; confidence: high]

- Fraction of eligible human-blocked PRs the maintainer notices during each
  weekly check (baseline: unknown; proposed target: all).
  [ASSUMPTION: requires human confirmation of relevance and measurement]
- Human-wait duration before the next answer or explicit delegation (baseline:
  unknown; proposed target: improvement relative to the existing weekly
  dashboard/filter routine). [ASSUMPTION: no quantitative reduction established]
- Unnecessary report interruptions per week (baseline: unknown; proposed
  ceiling: one summary, if a new summary is needed).
  [ASSUMPTION derived from weekly cadence in issue #5]
- Resolved: no real unmet need or pilot outcome is asserted for this
  harness-only request. [source: @marvinbuss in PR #6, Q1: A; confidence: high]

## Cost of Inaction

The maintainer confirms weekly saved-filter inspection is sufficient; doing
no new reporting work meets this request's stated need. No measured
waiting-time improvement is claimed. [source: @marvinbuss in PR #6,
comment 7392591304, Q2: A; confidence: high for stated sufficiency]

## Resolved Questions — Round 1

- Q1: A — Harness only; no unmet need established or product pilot required.
- Q2: A — Weekly saved-filter inspection is sufficient; no new reporting.
- Q3: A — Over 72 continuous hours since latest needs-input entry; unrelated
  activity does not reset age; leaving/re-entering restarts it.

[source: @marvinbuss in PR #6, comment 7392591304; confidence: high]
No problem-definition blockers remain. @marvinbuss subsequently accepted the
`kill` verdict in round 2. [source: @marvinbuss in PR #6, comment 7392873792;
confidence: high]
