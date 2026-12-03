# Decision: Weekly digest of stalled SDD pull requests

- **Slug**: 005-weekly-stalled-digest
- **Decided**: 2026-12-03
- **Verdict**: needs-clarification
- **Artifacts reviewed**: intake.md, research.md, problem.md, concept.md

## Scorecard

| Criterion | Rating | Justification |
| --- | --- | --- |
| Problem validity | unknown | The audience and desired outcome are stated, but the harness issue supplies no observed missed gate (research.md, Users & Demand). |
| Evidence strength | weak | Dashboard overlap is verified; incremental demand and Mobile discoverability are not (research.md, Prior Art and Evidence Against the Idea). |
| Value vs. inaction | unknown | Existing filters/dashboard may suffice; neither their effectiveness nor the cost of missed actions is measured (problem.md, Cost of Inaction). |
| Feasibility / appetite | unknown | No new service is proposed, but accurate wait age and comment behavior have not been validated within less than one day (concept.md, Options B/C). |
| Strategic fit | adequate | Human-owned gates and any-device operation align with the constitution and process; this does not prove demand (problem.md, Goals and Non-Goals). |
| Risk posture | weak | Duplicate noise, ambiguous age, and unverified delivery/value are identified but not yet mitigated (concept.md, Rabbit holes and Assumptions to Validate). |

## Verdict & Rationale

**Needs clarification**, not authorization to build. Weak evidence and no
recommended concept preclude `go`. A `kill` is also premature: the existing
dashboard overlaps substantially, but differs in cadence, reporting surface,
and staleness definition, and no human has confirmed those differences are
unnecessary. The unknown validity, value, and appetite scores require answers,
not optimistic assumptions. [source: research.md; problem.md; concept.md]

## If needs-clarification

These are the three blockers, asked as Q1–Q3 in questions.md:

1. **Demand and outcome**: [NEEDS CLARIFICATION: What real missed decision or
   explicit unmet weekly-check need justifies work beyond this harness test,
   and what pilot outcome would count as success?]
   **Revisit stage**: research and define.
2. **Necessary surface**: [NEEDS CLARIFICATION: Would weekly inspection of the
   saved filter or existing daily dashboard suffice, or is a weekly comment
   necessary, and why?]
   **Revisit stage**: shape.
3. **Wait-age meaning**: [NEEDS CLARIFICATION: Is eligibility continuous time
   over 72 hours since latest entry into needs-input, unaffected by unrelated
   activity, or another rule?]
   **Revisit stage**: define and shape.

“Revisit” means refine the existing artifacts after the human answers, then
revise this scorecard and verdict; do not rerun completed stages.
[source: docs/assessment.md, Answer questions]

## Human Gate & Handoff

- No human answers or verdict acceptance have been received. Approval remains
  pending; do not mark the PR ready or implement a digest.
- After clarifications, present any resulting `go` or `kill` for explicit
  human acceptance. The human may instead reply `park` now to accept
  `needs-clarification` as final.
- No SDD handoff exists for this verdict. After accepted verdict and merge,
  `go` opens a separate triageable feature issue; `kill` or parked closes the
  idea as not planned. No outcome is applied before acceptance and merge.
  [source: docs/assessment.md, Verdict acceptance and What happens on merge]
