# Concept: Weekly visibility of human-blocked SDD work

- **Slug**: 005-weekly-stalled-digest
- **Created**: 2026-12-03
- **Recommended option**: Option A — Existing visibility, no new reporting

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

Recommend Option A, with no build or dashboard enablement. The requester
confirmed this is solely a harness test and weekly saved-filter inspection
is sufficient. Options B/C therefore add reporting without an established
unmet need for this request. This is a stated preference, not proof of
effectiveness for all maintainers. [source: @marvinbuss in PR #6,
comment 7392591304, Q1: A and Q2: A; confidence: high]

## Out of Scope (for any eventual recommendation)

- New services, work exceeding the appetite, or changes to approval rules.
  [source: problem.md, Non-Goals]
- Broader analytics, cross-repository aggregation, or implementing more than
  one reporting option. [ASSUMPTION: proposed scope bounds]
- Implementation, scheduling changes, or live enablement in this assessment.
  [source: docs/assessment.md]

## Clarified Assumptions & Remaining Limits

- No real unmet need or product success target is asserted; Option A suffices.
  [source: @marvinbuss in PR #6, Q1: A and Q2: A; confidence: high]
- Age means over 72 continuous hours since latest needs-input entry,
  unaffected by unrelated activity and restarted on leaving/re-entering.
  [source: @marvinbuss in PR #6, Q3: A; confidence: high for intended semantics]
- Feasibility and Mobile delivery of B/C remain unverified; they no longer
  block the no-build recommendation. No implementation is authorized.
