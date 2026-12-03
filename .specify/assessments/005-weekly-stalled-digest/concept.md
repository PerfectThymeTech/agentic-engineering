# Concept: Weekly visibility of human-blocked SDD work

- **Slug**: 005-weekly-stalled-digest
- **Created**: 2026-12-03
- **Recommended option**: none pending human evidence

These are assessment options, not approved behavior or implementation tasks.
They compare the goals in problem.md using research.md's evidence.

## Options

### Option A — Existing visibility, no new reporting

- **Sketch**: The maintainer checks the saved needs-input filter during the
  weekly routine, opening each PR for its next action. No reporting behavior
  changes. [source: research.md, Market & Context]
- **Appetite**: small; no build budget, with a proposed short observation
  period chosen by the maintainer. [ASSUMPTION: the routine is practical]
- **Trade-offs**: Least added noise and upkeep; still requires remembering to
  check and supplies no precise three-day subset. [source: research.md;
  ASSUMPTION for likely user effort]
- **Rabbit holes**: Turning a visibility trial into a notification redesign or
  treating lack of observed misses as proof of sufficiency.

### Option B — Enable the existing daily dashboard

- **Sketch**: Enable the optional dashboard as documented and read its
  “Waiting on you,” next-action, and stalled sections weekly. This is the
  existing daily body update, not a weekly comment.
  [source: research.md, Prior Art]
- **Appetite**: small, bounded below one day for any change; enablement is
  documented as manual. This is a budget, not a measured effort estimate.
  [source: issue #5; research.md, Prior Art]
- **Trade-offs**: Reuses the existing summary, but retains daily cadence and
  inactivity-based staleness. It may not solve discoverability or noise.
  [source: research.md; ASSUMPTION for user impact]
- **Rabbit holes**: Confusing an edited issue body with a delivered Mobile
  reminder, or inactivity with human-wait duration.

### Option C — Weekly human-wait digest comment

- **Sketch**: A weekly comment on the dashboard issue links every eligible PR
  waiting on a human beyond three days and gives its next action, using
  Automations or Actions with no additional service. [source: issue #5]
- **Appetite**: small, strictly less than one day including validation; effort
  remains unverified. If accurate wait-age evidence or reporting exceeds that
  budget, reconsider rather than expand it. [source: issue #5;
  ASSUMPTION for feasibility]
- **Trade-offs**: Directly matches the requested weekly surface. Benefits over
  A/B are unvalidated, while comments add another reporting surface.
  [source: research.md, Evidence Against the Idea]
- **Rabbit holes**: Continuous wait-age interpretation, label removal and
  re-entry, missing age evidence, duplicate scheduled reports, empty weeks,
  ambiguous next actions, and assuming notifications reach Mobile.
  [ASSUMPTION: risks to bound if this option advances]

## Recommendation

Recommend no build option yet. A is the smallest baseline to discuss, B is
the explicit existing alternative, and C most closely matches the request;
the evidence does not establish which improves real outcomes. Ask the human
for an actual need, the necessary reporting surface, and the wait-age rule
before choosing. [source: problem.md, Open Questions; research.md, Gaps &
Open Questions; confidence: low for incremental benefit]

## Out of Scope (for any eventual recommendation)

- New services, work exceeding the appetite, or changes to approval rules.
  [source: problem.md, Non-Goals]
- Broader analytics, cross-repository aggregation, or implementing more than
  one reporting option. [ASSUMPTION: proposed scope bounds]
- Implementation, scheduling changes, or live enablement in this assessment.
  [source: docs/assessment.md]

## Assumptions to Validate

- [NEEDS CLARIFICATION: A real missed-decision problem and an observable
  improvement target exist beyond the harness exercise.]
- [NEEDS CLARIFICATION: The maintainer can identify whether A/B suffice or a
  weekly comment is essential.]
- [NEEDS CLARIFICATION: Age means a defined, measurable human-wait interval;
  confirm continuous time since latest needs-input entry or another rule.]
- ASSUMPTION: Any selected build option can be validated within less than one
  day; no technical feasibility or Mobile delivery trial has established this.
