# Idea Intake: Weekly SDD digest as a discussion post

- **Slug**: 069-weekly-sdd-digest
- **Created**: 2026-12-08
- **Source**: https://github.com/PerfectThymeTech/agentic-engineering/issues/69 (host: github.com, policy: allowlisted)
- **Type**: improvement

## Idea (as captured)

> ### The idea
>
> Show a weekly digest of SDD activity (features opened, gates passed,
> merges) as a GitHub Discussions post instead of only the daily dashboard
> issue.
>
> ### Who raised it and why now
>
> The maintainer, while running two features in parallel: the daily dashboard
> is easy to miss on a phone.
>
> ### Evidence and links
>
> The SDD daily dashboard workflow (`.github/workflows/sdd-dashboard.md`)
> already gathers the data.
>
> ### Constraints
>
> No new secrets; reuse the existing agentic workflow setup.
>
> ### Decision needed
>
> Go, kill, or park: is a weekly digest worth building next to the daily
> dashboard?
>
> _Throwaway idea to verify the cloud agent's model and reasoning effort after
> #67; it's closed after the check._

## Restated

Publish a once-a-week summary of what happened in the SDD process (features
opened, gates passed, pull requests merged) as a GitHub Discussions post, in
addition to the existing daily dashboard issue.

## Origin & Context

- **Raised by**: @marvinbuss (issue author, repository maintainer)
- **Trigger**: Running two features in parallel, the maintainer found the
  daily dashboard issue easy to miss on a phone. The issue text also states it
  is a throwaway idea to verify the cloud agent's model and reasoning effort
  after #67, and that it will be closed after the check.

## First-Glance Unknowns

- [NEEDS CLARIFICATION: Is this a real need, or only a test vehicle for the
  agent check described in the issue footnote?]
- [NEEDS CLARIFICATION: Why would a weekly Discussions post be harder to miss
  on a phone than a daily issue? What notification or reading habit is
  assumed?]
- [NEEDS CLARIFICATION: Does the daily dashboard actually gather "activity"
  (events over time: opened, gates passed, merged), or only the current state
  of open work?]
- [NEEDS CLARIFICATION: Is having an agent write to Discussions compatible
  with the repository's "Agents never read or act on Discussions" policy?]
