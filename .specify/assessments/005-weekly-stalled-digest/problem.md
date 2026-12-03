# Problem Definition: Weekly visibility of human-blocked SDD work

- **Slug**: 005-weekly-stalled-digest
- **Created**: 2026-12-03
- **Inputs used**: intake.md, research.md

## Problem Statement

Maintainers who check GitHub Mobile weekly may overlook SDD pull requests
waiting for their decisions, prolonging human gates. The requester wants
visibility without daily noise, but actual missed decisions and their cost
have not been established. [source: intake.md; research.md, Users & Demand;
confidence: low for observed impact]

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

These are proposed measurements, not approved targets or observed results.

- Fraction of eligible human-blocked PRs the maintainer notices during each
  weekly check (baseline: unknown; proposed target: all).
  [ASSUMPTION: requires human confirmation of relevance and measurement]
- Human-wait duration before the next answer or explicit delegation (baseline:
  unknown; proposed target: improvement relative to the existing weekly
  dashboard/filter routine). [ASSUMPTION: no quantitative reduction established]
- Unnecessary report interruptions per week (baseline: unknown; proposed
  ceiling: one summary, if a new summary is needed).
  [ASSUMPTION derived from weekly cadence in issue #5]
- [NEEDS CLARIFICATION: What real example and pilot outcome would justify the
  work, given the harness-test context?]

## Cost of Inaction

Existing saved filters and the optional dashboard remain available; their
sufficiency is untested for this maintainer. [source: research.md, Prior Art
and Market & Context; confidence: high for availability] ASSUMPTION:
Undiscovered waits may continue, but no lost time or affected PR count is
known, so urgency cannot be quantified.

## Open Questions

- [NEEDS CLARIFICATION: Is there a real missed-decision problem to address
  beyond the harness test, and how should improvement be measured?]
- [NEEDS CLARIFICATION: Does weekly inspection of existing visibility suffice,
  or is a weekly comment essential?]
- [NEEDS CLARIFICATION: Does “more than three days” mean continuous time since
  the most recent entry into needs-input, independent of other activity?]
