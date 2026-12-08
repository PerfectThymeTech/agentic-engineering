# Concept: Weekly SDD digest as a discussion post

- **Slug**: 069-weekly-sdd-digest
- **Created**: 2026-12-08
- **Recommended option**: none (Option A — do nothing)

## Options

### Option A — Do nothing; rely on what exists

- **Sketch**: Keep the @mention notifications for anything waiting on a
  person, the saved `sdd:needs-input` filter in GitHub Mobile, and the
  optional daily dashboard issue. Maintainers who want the overview on a
  phone subscribe to the dashboard issue or pin it.
- **Appetite**: small (no build work)
- **Trade-offs**: Wins: zero cost, no new workflow, no change to the
  Discussions rule. Sacrifices: no weekly "what moved" summary; the dashboard
  still updates silently.
- **Rabbit holes**: none.

### Option B — Weekly activity comment on the dashboard issue

- **Sketch**: Once a week, the existing dashboard workflow also adds a short
  comment to the `sdd:dashboard` issue listing what happened in the last seven
  days (features opened, gates passed, merges). A new comment notifies the
  issue's subscribers on GitHub Mobile, unlike the in-place body update.
- **Appetite**: small (days)
- **Trade-offs**: Wins: reuses the dashboard's workflow, token, and issue; no
  Discussions, no new category, no new secret. Sacrifices: the dashboard
  needs to reconstruct past events (gate changes, merges), which it doesn't
  collect today; one more safe output (`add-comment`) on the workflow.
- **Rabbit holes**: deriving "gates passed" reliably from label history or
  ledger commits; deciding who should be subscribed.

### Option C — Weekly Discussions post (as proposed)

- **Sketch**: A weekly scheduled agentic workflow creates a new discussion
  with the week's SDD activity in a dedicated category.
- **Appetite**: small to medium (days to a week)
- **Trade-offs**: Wins: a fresh post each week, threaded comments, separate
  from issues. Sacrifices: conflicts in spirit with "agents never act on
  Discussions"; every adopting repository must create a category by hand
  (the API can't); notification reach is similar to a new issue; duplicates
  the dashboard's data gathering.
- **Rabbit holes**: same event-reconstruction problem as B; category setup
  and documentation across the template; revisiting the Discussions policy.

## Recommendation

Recommend **not proceeding** (Option A). The evidence is a single, self-described
throwaway request; the urgent part of the pain is already covered by @mention
push notifications; and the proposed channel (C) adds a manual setup step and
blurs a deliberate policy. If a real, recurring need for a weekly summary
appears later, Option B is the smallest credible build and should be
assessed then.

## Out of Scope (for the recommended option)

- Any new workflow, safe output, or Discussions category.
- Changes to the "agents never act on Discussions" rule.

## Assumptions to Validate

- The maintainer's need is satisfied by notifications and the dashboard, and
  the idea was mainly a test vehicle (issue #69 footnote).
- A new discussion would not reach a phone more reliably than a new issue or
  issue comment.
