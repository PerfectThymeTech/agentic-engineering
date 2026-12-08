# Problem Definition: Weekly SDD digest as a discussion post

- **Slug**: 069-weekly-sdd-digest
- **Created**: 2026-12-08
- **Inputs used**: intake.md, research.md

## Problem Statement

A maintainer running several SDD features in parallel can't easily keep track,
from a phone, of what is in flight and what moved recently, because the daily
dashboard issue is rewritten in place and is easy to miss. It matters now only
if parallel work becomes common; today the urgent "needs you" moments already
reach the phone as @mention notifications.

## Affected Users & Stakeholders

- **Users**: Repository maintainer(s) following SDD work on GitHub Mobile —
  lose the overview of progress across parallel features [source: issue #69]
- **Users**: [NEEDS CLARIFICATION: Do other people (contributors, watchers of
  the template) need a periodic summary, or only the maintainer?]
- **Stakeholders**: Template maintainers — own the rule that agents never act
  on Discussions and the setup steps every adopting repository must follow
  [source: `CONTRIBUTING.md`, `docs/setup.md`]

## Goals

- A maintainer notices, without searching, a periodic overview of SDD
  progress on a phone.
- The overview shows recent movement (opened, gates passed, merged), not only
  the current state.
- No new secrets and no new manual setup beyond what the agentic workflows
  already need [source: issue #69 constraints].

## Non-Goals

- Replacing the @mention notifications for items waiting on a person.
- Real-time or per-event updates.
- Analytics, charts, or long-term metrics.
- Opening Discussions to agent *reading* or acting on discussion content.

## Success Metrics

- The maintainer reports seeing the overview each week without looking for it
  (qualitative; baseline: daily dashboard "easy to miss" [source: issue #69])
- Overview run cost stays in the dashboard's range, about 1 AIC per run
  (baseline: 0.9–1.1 AIC for the daily dashboard [source: `docs/setup.md`
  line 471])
- Zero new secrets or manual setup steps (baseline: 0)

## Cost of Inaction

The maintainer keeps relying on @mention notifications for urgent waits, the
`sdd:needs-input` saved filter, and the optional daily dashboard. Weekly
movement (what merged, which gates passed) stays implicit in the issue and
pull request lists. With one requester and a self-described throwaway idea,
the cost appears low [source: research.md].

## Open Questions

- [NEEDS CLARIFICATION: Is the need real and recurring, or was the idea only a
  vehicle for the agent configuration check mentioned in issue #69?]
- [NEEDS CLARIFICATION: Is "easy to miss" about notifications (the dashboard
  updates silently) or about the content (no activity summary)?]
- [NEEDS CLARIFICATION: Is an agent writing to Discussions acceptable under
  the "agents never act on Discussions" rule?]
