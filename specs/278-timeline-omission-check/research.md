# Research: Ordered omission check for the hosted timeline

Nothing below comes from a new hosted read of #185. The facts about #185 come
from the earlier [hosted gates run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/51188555169)
cited in the spec. API facts come from GitHub's REST and GraphQL documentation
and from how this repository already uses those APIs.

## R1. HTTP client

- **Decision**: Use `urllib.request` with the job token in an
  `Authorization: Bearer` header. Behind it sits a small `Transport` interface
  that tests replace with recorded-style responses.
- **Rationale**: FR-009 needs exact counts of pages and requests, the `Link`
  header and rate-limit headers. `gh api --paginate` hides all of these. The
  token is never logged: errors map to fixed reasons (FR-013).
- **Alternatives**: `gh api` without `--paginate`, one page at a time. This
  hides headers unless `-i` is used, and parsing that output is fragile.
  Rejected.

## R2. Proven completion

- **Decision**:
  - **REST timeline**
    (`GET /repos/{owner}/{repo}/issues/185/timeline?per_page=100`): follow
    `rel="next"` links only. Proven completion means the first page's
    `rel="last"` page number (or 1 if there's no link), exactly that many
    pages read, the final page with no `rel="next"`, and no empty page before
    the last. If `rel="last"` is more than 10, stop before reading on
    (`page_limit`).
  - **GraphQL** (`timelineItems(itemTypes: [LABELED_EVENT], first: 100)`):
    request `totalCount` and `pageInfo`. Proven completion means the final page
    has `hasNextPage: false`, the number of nodes equals `totalCount` (the
    same on every page), and every cursor is new.
- **Rationale**: Completion is shown by the source itself, not assumed from a
  short page (FR-007, edge case "reports more pages than it returns").
- **Alternatives**: Stopping at the first short page. Rejected: a short page
  doesn't prove the end.

## R3. Ordering

- **Decision**: A source's order is its list order. It must be strictly
  increasing in UTC seconds (`YYYY-MM-DDTHH:MM:SSZ`). Two starts in the same
  second, or times going backwards, stop the check with `ambiguous_order`.
- **Rationale**: Neither API documents an order for events in the same second,
  so list position isn't evidence of order (spec edge case).
- **Alternatives**: Breaking ties by event ID. Rejected: IDs aren't
  documented to be monotonic.

## R4. Trusted actor

- **Decision**: The trusted actor is GitHub Actions' bot, identified by the
  numeric account ID `41898282` and the Bot account type. The REST timeline
  gives `actor.id` and `actor.type` (`Bot`). The GraphQL query adds
  `actor { __typename ... on Bot { databaseId } }` (`__typename` `Bot`). Every
  start in either source must match both values. Otherwise the check stops
  with `untrusted_actor`. The actor's node ID isn't used, because REST and
  GraphQL can return different node ID formats for the same account.
- **Rationale**: Q1 (spec Clarifications), and analyze Q6 (P278b, answered A by
  @marvinbuss). The triage workflow adds the lock with its own job token
  (`.github/workflows/sdd-review-triage.md`), and that token acts as this bot.
  The numeric account ID is immutable and the same in both APIs. The login is
  never used for identity (FR-001).
- **Alternatives**: Also matching the actor node ID, with a header asking both
  APIs for the same format. Rejected (Q6): it depends on a format header and
  pins a second constant without binding identity any better.

## R5. Budget

- **Decision**: A `Budget` counts every request:
  - pages per read (≤ 10);
  - history requests, meaning timeline pages, GraphQL pages and head checks
    (≤ 40);
  - all requests, history and authorization alike (≤ 60). The one
    authorization head read (authorization check 8) counts here only, not as a
    history request, so a run without a valid authorization makes zero history
    requests (SC-003; analyze Q7, P278b, answered A by @marvinbuss);
  - a 3-minute deadline that starts with the first history request;
  - a 5-minute deadline that starts when the job's script starts. The
    workflow also sets `timeout-minutes: 5`.

  Before each request it checks the last reported reserve for that API. REST
  uses `X-RateLimit-Remaining` and `X-RateLimit-Limit`. GraphQL uses
  `rateLimit { remaining limit }` in every query. If remaining is below 50% of
  the limit, the next request isn't sent. The first request to each API checks
  the reserve right after it returns.
- **Rationale**: FR-009 and SC-003. A limit check that happens before sending
  means a limit is never exceeded, only reached.
- **Alternatives**: Calling `/rate_limit` before each request. Rejected: it
  doubles the request count.

## R6. Listed maintainers

- **Decision**: Use the `SDD_MAINTAINERS` variable, passed into the job's
  environment, or else the people in `.github/CODEOWNERS` on the default
  branch, through the existing `notify.maintainers()`. Bind the comment author
  by account ID: the author's login must be in the list, and the permission
  lookup (`GET /repos/{o}/{r}/collaborators/{login}/permission`) must return
  the same account ID with `admin`, `maintain` or `write`.
- **Rationale**: Q2. This is the same list the SDD workflows use
  (docs/setup.md, "The maintainers"). The same permission endpoint already
  runs with job tokens in `readiness_github.py` and `triage_sweep.py`.

## R7. Unedited and timely authorization

- **Decision**: Read the comment over REST (`issues/comments/{id}`). Require
  that its `issue_url` is #185, that it was created before the run started
  (`GET actions/runs/{run_id}` gives `run_started_at`), and that a GraphQL
  check of `IssueComment.lastEditedAt` returns `null` (`includesCreatedEdit`
  false).
- **Rationale**: REST `updated_at` isn't a reliable edit signal. GraphQL
  records edits directly.

## R8. Workflow isolation

- **Decision**: `on: workflow_dispatch` with one input, `authorization` (the
  comment's numeric ID). The job runs only when `github.ref` is the default
  branch and `github.run_attempt == 1`. Permissions are `actions`,
  `contents`, `issues` and `pull-requests`, all `read`. Checkout is pinned to
  a SHA with `persist-credentials: false`. The input goes through `env`, never
  through `${{ }}` in a script. Concurrency has one group and doesn't cancel.
- **Rationale**: FR-010 and FR-011, the workflow instructions file, and the
  existing pinned checkout in `sdd-conflicts.yml`.
