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
  - **Repeated content** (design revision 3,
    [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776643)):
    each nonempty page's canonical SHA-256 digest is compared with the
    earlier pages of the same read as soon as the page arrives, before the
    next `rel="next"` link or cursor is followed. A repeat stops with
    `repeated_page`, and no later page is requested, even when the page's
    events have no IDs.
- **Rationale**: Completion is shown by the source itself, not assumed from a
  short page (FR-007, edge case "reports more pages than it returns").
- **Alternatives**: Stopping at the first short page. Rejected: a short page
  doesn't prove the end.

## R3. Ordering

- **Decision**: A source's order is its list order. It must be strictly
  increasing in UTC seconds (`YYYY-MM-DDTHH:MM:SSZ`). Two starts in the same
  second, or times going backwards, stop the check with `ambiguous_order`.
  The classification runs only on complete sequences that passed this check,
  so `C A` with the original times of A and C stops with `ambiguous_order`
  rather than giving *not an ordered omission* (design revision 3,
  [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776633)).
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

  The reserve is checked before and after every request (design revision 2,
  [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5033021100)):
  - REST reports `X-RateLimit-Remaining` and `X-RateLimit-Limit`; each
    request is charged 1.
  - GraphQL reports `rateLimit { cost remaining limit }` in every query.
    Both fixed queries (the authorization edit check and the label-history
    page) ask for at most one connection of at most 100 nodes, which GitHub
    prices at 1 point. The declared charge is 1, and a response reporting a
    higher `cost` stops the run.
  - Before sending: refuse unless `remaining − charge ≥ ⌈limit × 50%⌉` with the
    last reported values. With an unknown allowance the request isn't sent.
  - After every response, the last included: below 50% stops the run.
  - Every reported allowance (design revision 4,
    [P278i Q19: B](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8006715801),
    which widens design revision 3's
    [decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5036776685)):
    a response can report an allowance in its `X-RateLimit-*` headers (both
    APIs, any status, the baseline included) and in its body (a GraphQL
    `data.rateLimit`, also with `errors`, and the baseline's `resources`).
    Each usable one is checked before the response is mapped to a source
    failure, even when the body is unreadable or too large, which is why the
    transport returns the headers with a body cut at `MAX_BODY + 1` bytes and
    reads HTTP error bodies the same way. Any one below 50% stops with
    `rate_reserve`; the most cautious becomes the last known allowance. A
    failure without any usable reported allowance and without a usable
    GraphQL cost above the declared charge stops with `source_unavailable`.
  - Every reported cost (design revision 5,
    [P278k Q21: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009013042)):
    a readable GraphQL body can report `data.rateLimit.cost` with `errors`
    or a non-200 status too. A usable (integer) cost above the declared
    charge stops with `rate_reserve` before the failure is mapped, as the
    `rate_reserve` row of [contracts/output.md](contracts/output.md) says
    without exception. A missing or unusable cost on a failed response
    leaves it `source_unavailable`; on a successful response a cost that
    isn't an integer from 0 to the declared charge still stops with
    `rate_reserve`. Design revision 6
    ([P278l Q22: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009298972))
    puts the rule in FR-009 and applies it even when the response reports
    no usable allowance, a successful response missing its `rateLimit`
    allowance included: the cost is read before a failure is mapped or a
    missing required allowance stops the run.
  - The baselines come from one `GET /rate_limit` before the authorization.
    It reports `resources.core` and `resources.graphql`, and GitHub doesn't
    charge it against the REST allowance. It counts toward the 60 requests in
    total, not toward the history requests, so SC-003's zero history requests
    still hold.
  - Other jobs share the allowance, so a value can drop between two requests.
    The check after each response catches that; the check before sending
    stops a request that would spend the reserve on what is known.
- **Rationale**: FR-009 and SC-003. A limit check that happens before sending
  means a limit is never exceeded, only reached.
- **Alternatives**:
  - Calling `/rate_limit` before each request. Rejected: it doubles the
    request count.
  - Checking only after each response (design `0a034d8`). Rejected by the
    decision: a request at exactly 50% would spend the reserve.
  - Assuming the first request of each API fits. Rejected: the allowance is
    unknown then.
  - Checking only REST headers on a non-200 response and a GraphQL
    `rateLimit` with `errors` (design revision 3). Rejected by Q19: B: a
    REST body that is too large, a baseline with an invalid body, and a
    GraphQL response with `errors` or an unreadable body could report an
    allowance below the reserve and still stop with `source_unavailable`.
  - Checking the cost only on a successful GraphQL response (design
    revisions 2 to 4, option B of P278k). Rejected by Q21: A: a failed
    response that reports a usable cost above the declared charge would stop
    with `source_unavailable`, against the contract's `rate_reserve` row,
    and `rate_reserve` is the more cautious result.
  - Checking a failed response's cost only when it also reports a usable
    allowance (option B of P278l). Rejected by Q22: A: Q21: A asked for any
    usable reported cost above the charge to stop with `rate_reserve`.
  - Keeping only the last of several reports for one API. Rejected: when
    the headers and the body disagree, the higher one could let the next
    request spend the reserve; the most cautious one can't.
  - Requiring headers on every GraphQL response or the baseline. Rejected:
    their bodies already carry the required allowance, and a missing
    optional header must not turn a good response into a failure.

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

## R9. Trusted entry point

- **Question**: can the workflow definition and the script both be bound to
  reviewed default-branch code before the job token is used, within FR-011
  (job token with read access only, no personal token, no new credential or
  infrastructure)? Asked as Q13 ([decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#discussion_r5033021150)).
- **Facts** (GitHub Actions documentation):
  - A manual dispatch runs the workflow definition from the ref the
    dispatcher selects, and `GITHUB_SHA` is that ref's last commit
    ([events: `workflow_dispatch`](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)).
  - GitHub creates a job token at the start of every job
    ([automatic token authentication](https://docs.github.com/en/actions/concepts/security/github_token)).
    Anyone who can push a branch can add a workflow that runs with one.
  - The workflow's `if:` and the script's own branch check are part of the
    selected ref's code, so a changed copy can drop them. A checkout pin is
    part of the same definition.
  - GitHub records each run's workflow path, event, branch, head SHA and
    attempt, and shows them on the run page and in
    `GET /repos/{owner}/{repo}/actions/runs/{run_id}`. The executed code
    can't change that record.
- **Finding**: no workflow design within FR-011 can stop code from another
  ref from running with a job token. What can be bound is whether a result
  *counts*: only a run whose GitHub record shows this workflow's path,
  `workflow_dispatch`, the default branch, the reviewed revision named in the
  authorization and attempt 1 ran the reviewed definition and script. The
  reviewed definition also skips its job before the script starts on any
  other ref or attempt.
- **Decision** (Q13: B, @marvinbuss,
  [reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-7994963693)):
  the hosted run is blocked. The workflow isn't changed further or
  dispatched, no run's result counts, and the ledger records the blocker.
- **Alternatives**:
  - Binding the result through GitHub's run record (Q13 option A). Not
    chosen: it binds whether a result counts, not token use, which the
    maintainer's decision requires.
  - A repository environment limited to the default branch. Rejected: it
    needs a settings change and a changed definition can leave it out, so it
    doesn't close the gap either.

