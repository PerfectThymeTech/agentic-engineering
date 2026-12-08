# Decision: Weekly SDD digest as a discussion post

- **Slug**: 069-weekly-sdd-digest
- **Decided**: 2026-12-08
- **Verdict**: kill
- **Artifacts reviewed**: intake.md | research.md | problem.md | concept.md

## Scorecard

| Criterion | Rating | Justification |
|-----------|--------|---------------|
| Problem validity | weak | One requester; the issue calls itself a throwaway idea to test agent configuration (issue #69) |
| Evidence strength | weak | A single stated want; no usage data; the "dashboard already gathers the data" premise is only partly true (it reports state, not weekly activity) |
| Value vs. inaction | weak | Urgent waits already reach the phone through @mention notifications; inaction only loses a weekly "what moved" recap |
| Feasibility / appetite | adequate | Option B or C fits a small appetite, but both must reconstruct past events the dashboard doesn't collect |
| Strategic fit | weak | Option C conflicts in spirit with "agents never act on Discussions" and adds a manual category step to every adopting repository |
| Risk posture | adequate | Risks (policy drift, setup cost, event reconstruction) are understood; not building avoids all of them |

## Verdict & Rationale

**Kill.** The decisive reason: the problem is weak and largely already solved.
The urgent part of "easy to miss on a phone" is covered by the deterministic
@mention notifications, the remaining value is a weekly recap requested by one
person in a self-described throwaway issue, and the proposed channel
(Discussions) would bend a deliberate repository rule and add manual setup.
Concept recommends not proceeding. If a real, recurring need for a weekly
summary appears, re-raise it as a new idea and assess Option B (weekly comment
on the dashboard issue) first.

## If needs-clarification

- Not applicable.

## If go — Handoff to `/speckit-specify`

- Not applicable.
