# Idea Research: Weekly SDD digest as a discussion post

- **Slug**: 069-weekly-sdd-digest
- **Created**: 2026-12-08
- **Evidence confidence (overall)**: low

## Users & Demand

- One requester: the maintainer, who found the daily dashboard issue easy to
  miss on a phone while running two features in parallel — [source: issue
  #69, @marvinbuss] (confidence: medium; stated want, single data point)
- The issue itself says it is a "throwaway idea to verify the cloud agent's
  model and reasoning effort after #67; it's closed after the check" — so the
  demand signal may be incidental to a tooling test — [source: issue #69]
  (confidence: high that this caveat exists; unknown whether the need is real)
- No other issues, pull requests, or discussions ask for a digest or a
  Discussions feed — [source: issue search "dashboard digest discussion
  weekly" in PerfectThymeTech/agentic-engineering returned only #69]
  (confidence: medium)
- Whether a Discussions post is actually more visible on a phone than an issue
  is unproven: a new discussion in a category notifies only people watching
  the repository or subscribed to it, much like a new issue — ASSUMPTION
  (confidence: low)

## Prior Art

- **SDD daily dashboard** (`.github/workflows/sdd-dashboard.md`): an opt-in
  gh-aw workflow (`SDD_DASHBOARD=on`, off by default) that rewrites one
  `sdd:dashboard` issue each day with "Waiting on you", "In progress", and
  "Stalled" sections — [source: `.github/workflows/sdd-dashboard.md`,
  `docs/setup.md` line 387] (confidence: high)
  - It reports the **current state** of open work (phase labels, needs-input,
    last activity). It does not track **events over a period** (features
    opened, gates passed, merges), so the issue's claim that it "already
    gathers the data" is only partly true — [source: prompt steps 1–3 in
    `.github/workflows/sdd-dashboard.md`] (confidence: high)
  - It updates the same issue body in place (`update-issue`), which does not
    produce a fresh notification each day; this may be the real reason it is
    easy to miss — ASSUMPTION (confidence: medium)
- **Deterministic @mention notifications** (`tooling/ci/notify.py`, posted by
  `SDD gates` and the intake `notify` job): every time work waits on a person,
  one comment @mentions the requester and maintainers, delivered to web,
  email, and GitHub Mobile push — [source: `docs/setup.md` "Notifications",
  `docs/devices.md` line 31] (confidence: high). This already covers the
  urgent "needs you" case on a phone.
- **Saved filter** `is:open label:sdd:needs-input` in GitHub Mobile is the
  documented way to see everything that needs a person — [source:
  `docs/devices.md` "See everything that needs you"] (confidence: high)
- **gh-aw safe outputs** compiled into this repository's lock files already
  include a `create_discussion` output path — [source:
  `.github/workflows/sdd-dashboard.lock.yml` lines 2307–2308] (confidence:
  medium; shows the capability exists in the installed gh-aw, not that it is
  configured)
- No earlier assessment or `specs/` directory covers digests or Discussions —
  [source: `.specify/assessments/` contains only this assessment; `specs/`
  holds 037 and 038, unrelated] (confidence: high)

## Market & Context

- Today the maintainer copes with: the @mention notifications, the saved
  needs-input filter, and the optional daily dashboard issue — [source:
  `docs/devices.md`] (confidence: high)
- Cost of doing nothing: an activity history (what merged this week) stays
  implicit in the issue and pull request lists; urgent waits are still
  surfaced by notifications — ASSUMPTION (confidence: medium)

## Data & Constraints

- **Constraint from the issue**: no new secrets; reuse the existing agentic
  workflow setup — [source: issue #69]. The dashboard already uses only
  `COPILOT_GITHUB_TOKEN` and a cheap model (`claude-haiku-5.5?effort=low`,
  about 0.9–1.1 AIC and 5 minutes per run) — [source: `docs/setup.md` lines
  405 and 471] (confidence: high)
- **Policy tension**: the repository states "Agents never read or act on
  Discussions"; Discussions are reserved for outside contributors' *Ideas* and
  *Q&A* — [source: `CONTRIBUTING.md` line 16, `docs/setup.md` line 18,
  `.github/DISCUSSION_TEMPLATE/ideas.yml` line 8] (confidence: high). Posting
  (write-only) is not reading or acting, but it blurs a deliberately simple
  rule — ASSUMPTION about intent (confidence: medium)
- **Setup cost**: a digest needs a suitable category (for example
  *Announcements*); `setup-repo.sh` notes the API can't create categories, so
  each adopting repository would need a manual step — [source:
  `tooling/repo/setup-repo.sh` lines 57–73] (confidence: high)
- **Permissions**: the dashboard runs with `issues: read`,
  `pull-requests: read`; a discussion safe output would add a write path for
  discussions — ASSUMPTION about the exact permission gh-aw grants (confidence:
  low)

## Evidence Against the Idea

- The stated pain (missing the dashboard on a phone) is already addressed for
  urgent cases by @mention push notifications — [source: `docs/setup.md`
  "Notifications"].
- A weekly cadence is *slower* than the daily dashboard; it doesn't help with
  anything time-sensitive — ASSUMPTION.
- Activity data (gates passed, merges over a week) is not what the dashboard
  gathers today, so the "reuse" premise is weaker than stated — [source:
  `.github/workflows/sdd-dashboard.md`].
- Writing to Discussions conflicts in spirit with the documented "agents never
  act on Discussions" rule and needs a manual category per repository —
  [source: `CONTRIBUTING.md`, `tooling/repo/setup-repo.sh`].
- The idea is self-described as throwaway, raised to test agent
  configuration, with a single requester — [source: issue #69].

## Gaps & Open Questions

- [NEEDS CLARIFICATION: Is there a real, recurring need for a weekly activity
  summary, beyond the agent check?]
- [NEEDS CLARIFICATION: Would a fresh notification (for example, a new
  dashboard comment or a new issue each week) solve "easy to miss" without
  using Discussions?]
- [NEEDS CLARIFICATION: Is an agent posting to Discussions acceptable under
  the "agents never act on Discussions" rule?]

## Sources

- https://github.com/PerfectThymeTech/agentic-engineering/issues/69 (host:
  github.com, policy: allowlisted; read with the GitHub MCP server)
- Repository files (read-only): `.github/workflows/sdd-dashboard.md`,
  `.github/workflows/sdd-dashboard.lock.yml`, `docs/setup.md`,
  `docs/devices.md`, `CONTRIBUTING.md`,
  `.github/DISCUSSION_TEMPLATE/ideas.yml`, `tooling/repo/setup-repo.sh`
