# Idea Research: Weekly digest of stalled SDD pull requests

- **Slug**: 005-weekly-stalled-digest
- **Created**: 2026-12-03
- **Evidence confidence (overall)**: low for incremental value; high for
  documented dashboard behavior.

## Users & Demand

- The requester describes maintainers who check GitHub Mobile weekly and
  reports daily dashboard noise. This is stated preference, not observed
  notification or missed-gate data. The issue identifies itself as a harness
  test. [source: S1; confidence: medium for preference, low for demand]
- A GitHub MCP query for open issues with `sdd:needs-input` returned zero on
  2026-12-03. It is an issue-only point-in-time result, not a PR inventory or
  historical waiting-time measurement. [source: S4; confidence: high within
  that limited scope]

## Prior Art

- The existing dashboard already lists human-blocked items, links their PRs,
  and names next human actions. Its separate stalled list uses over three
  days without activity, not continuous human-wait duration. It runs daily
  at 06:00 UTC in the definition and ships disabled.
  [source: S2, lines 3–5, 16–22; confidence: high]
- The dashboard replaces an issue body, and its listed tools do not include
  posting a comment. A weekly comment is therefore more than merely enabling
  this definition. Live deployment state was not inspected.
  [source: S2, lines 3, 7–14; confidence: high]
- Setup documents manual dashboard enablement in Agents → Automations. The
  sync script deliberately preserves an existing Automation's enabled state,
  so a checked-in disabled default does not establish live deployment state.
  [source: docs/setup.md, lines 88–89;
  tooling/repo/sync-automations.sh, lines 29–34; confidence: high]
- The checkout extends dashboard coverage to ideas; the fetched `main`
  definition covers features and bugs. Both share the behaviors above.
  Neither version supplies a continuous label-age rule.
  [source: S2; confidence: high]
- No earlier assessment directory or `specs/*/spec.md` was present in the
  checkout before this assessment. GitHub PR search for `dashboard` returned
  #1 (baseline), #3 (assessment harness), and #6 (this assessment); that
  search alone does not establish prior success or failure.
  [source: checkout inspection and S5; confidence: high for search results]

## Market & Context

- The process already recommends the saved Mobile filter
  `is:open label:sdd:needs-input` and supports answering gates from a PR
  comment. Weekly manual inspection is an available alternative; whether it
  suffices for this maintainer is unknown.
  [source: S3, lines 110–120, 251; confidence: high for documented alternative]
- ASSUMPTION: A single weekly comment may be easier to notice than an edited
  dashboard body. Actual GitHub Mobile delivery depends on user notification
  settings and has not been tested. (confidence: low)
- The device guide already advises enabling Copilot-session notifications and
  saving the needs-input filter. It describes the daily dashboard as optional.
  [source: docs/devices.md, lines 51–55, 98–101; confidence: high]
- External market sizing is not necessary to compare these repository-local
  options. No claims about other products or adoption are made.

## Data & Constraints

- No new services and less than one day of work are requester constraints.
  No measured maintenance cost, backlog, or missed-action count was supplied.
  [source: S1; confidence: high for constraints]
- The dashboard's current inputs use last activity. Recent agent activity can
  differ from the start of a human wait; these timestamps cannot be assumed
  interchangeable. Exact wait-age evidence availability and effort remain
  unverified. [source: S2, line 3; confidence: high for input distinction;
  ASSUMPTION for feasibility within the appetite]
- Assessment verdicts require human acceptance; no implementation or live
  Automation changes belong in this PR.
  [source: docs/assessment.md, “The flow at a glance” and “Review and merge”;
  confidence: high]

## Evidence Against the Idea

- Much of the requested summary exists already, so incremental benefit must
  come from cadence, notification/discoverability, or precise wait-age
  filtering—not merely listing PRs and next actions.
  [source: S1–S3; confidence: high for overlap]
- The strongest demand signal is a self-described harness test without
  observed misses or a baseline. This cannot justify treating demand as
  validated. [source: S1; confidence: high]
- ASSUMPTION: A second reporting surface could add duplicate noise and upkeep;
  a weekly check of the existing dashboard or saved filter may be sufficient.
  Neither hypothesis has been tested. (confidence: low)
- Merely enabling the daily body updater would not satisfy the proposed
  weekly comment or continuous-wait interpretation; conversely, those
  differences may not matter to the maintainer. [source: S1, S2; confidence:
  high for behavior differences, unknown for their value]

## Human Clarifications — Round 1

- The requester confirms the idea is solely an end-to-end harness test; no
  real unmet need or pilot success target is asserted. Q1: A resolves the
  demand question without inventing evidence. [source: @marvinbuss in PR #6,
  S6; confidence: high for stated purpose]
- Q2: A confirms weekly saved-filter inspection is sufficient; a new comment
  or daily dashboard enablement is not needed for this request.
  [source: @marvinbuss in PR #6, S6; confidence: high for stated preference]
- Q3: A defines eligibility as currently needing input for over 72 continuous
  hours since latest entry; unrelated activity does not reset age, while
  leaving/re-entering does. This clarifies intent, not implementation
  feasibility. [source: @marvinbuss in PR #6, S6; confidence: high]
- Earlier low-confidence impact and delivery assumptions remain unvalidated.
  They are no longer blockers to deciding not to build for this harness-only
  request. [source: S6; confidence: high for the decision's limited scope]

## Initial Gaps (historical; answered in round 1)

- [NEEDS CLARIFICATION: What real missed human action, if any, motivates this
  beyond the harness test?]
- [NEEDS CLARIFICATION: Is a weekly comment necessary, or would weekly
  inspection of the existing dashboard/filter be sufficient?]
- [NEEDS CLARIFICATION: Should age mean continuous time since the most recent
  entry into needs-input, and what pilot outcome would justify the work?]

## Sources

- **S6**: https://github.com/marvinbuss/agentic-engineering/pull/6#issuecomment-7392591304
  (host: `github.com`, policy: `allowlisted`; GitHub MCP PR comment,
  @marvinbuss, 2026-12-03; Q1: A, Q2: A, Q3: A).
- **S1**: https://github.com/marvinbuss/agentic-engineering/issues/5
  (host: `github.com`, policy: `allowlisted`; GitHub MCP issue and comments).
- **S2**: https://github.com/marvinbuss/agentic-engineering/blob/main/tooling/repo/automations/sdd-daily-dashboard.json
  (host: `github.com`, policy: `allowlisted`; GitHub MCP file read, blob
  `d213ea113281f6dc01abbf54a221f6e27b980180`, plus checkout of the same path).
- **S3**: https://github.com/marvinbuss/agentic-engineering/blob/main/docs/process.md
  (host: `github.com`, policy: `allowlisted`; GitHub MCP file read, blob
  `bd10fab425eff8ac626c440ce602b6166aa31ac8`, plus checkout of the same path).
- **S4**: GitHub MCP `list_issues`, repository
  `marvinbuss/agentic-engineering`, state `OPEN`, label `sdd:needs-input`,
  2026-12-03; zero issues.
- **S5**: GitHub MCP PR search `repo:marvinbuss/agentic-engineering dashboard`,
  2026-12-03; results #1, #3, #6. Semantic issue search for weekly/dashboard/
  stalled returned no results; not evidence of absence.
- Repository sources were read locally or through GitHub MCP. No arbitrary
  URL fetches, redirects, or unrecognized hosts were used.
