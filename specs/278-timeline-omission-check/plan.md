# Implementation Plan: Ordered omission check for the hosted timeline

**Branch**: `copilot/feature-check-hosted-timeline` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**No hosted read is authorized by this plan.** Implementing, approving or
merging it doesn't amend the [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
or start the run. FR-017 makes the hosted run a later maintainer action.

**Design revision 2** (2026-12-23) follows the maintainer's review decisions
recorded in the [spec](spec.md#design-revision-2-review-decisions-2026-12-23):
sampled head stability (FR-007), repeated page content (FR-008), reserve
checks before and after every request (FR-009) and a trusted entry point
(FR-010). The P278d answers settle the two choices: REST head samples around
every read (Q12: A), and the hosted run is **blocked** because no trusted entry
point can be established within FR-011 (Q13: B). The workflow isn't changed
further or dispatched. The implementation from design `0a034d8` stays on the
branch, but no code changes until the revised design is approved again.

**Design revision 3** (2026-12-23) follows four later maintainer review
decisions recorded in the [spec](spec.md#design-revision-3-review-decisions-2026-12-23):
`C A` with its original times stops with `ambiguous_order` and only validated
sequences are classified (US1 acceptance 5, FR-002); the Q13 attribution names
option B; each nonempty page is checked for repetition before the next page is
requested (FR-008); and rate information on error responses is checked before
a generic source failure (FR-009). The implementation from design `b8c5c56`
stays on the branch. The reader repair (FR-008, FR-009) and the aligned
ordering test are one offline change, made only after this design is approved
again. The FR-010 block and the workflow are unchanged.

**Design revision 4** (2026-12-23) follows the answer to P278i
([Q19: B](spec.md#design-revision-4-implement-question-2026-12-23)): every
usable allowance a response reports, in its headers or its body, is checked
against the reserve, whatever its status, for both APIs and the baseline
read, including a GraphQL response with `errors` and a body that is
unreadable or too large (FR-009, US2 acceptance 7). It replaces the narrow
error-response rule of design revision 3 (*Budget* below). The
implementation from design `3d275a7` stays on the branch; the reader repair
is one offline change, made only after this design is approved again. The
FR-010 block and the workflow are unchanged.

**Design revision 5** (2026-12-23) follows the answer to P278k
([Q21: A](https://github.com/PerfectThymeTech/agentic-engineering/pull/282#issuecomment-8009013042)):
a usable integer GraphQL cost above the declared charge stops with
`rate_reserve` whatever the response's status, before GraphQL `errors` or a
non-200 status is mapped to `source_unavailable` (*Budget* below,
[contracts/output.md](contracts/output.md) `rate_reserve` row). A missing or
unusable cost keeps its specified result. The spec is unchanged: FR-009
doesn't mention the cost. The implementation from design `7f75f56` stays on
the branch; the reader repair is one offline change, made only after this
design is approved again. The FR-010 block and the workflow are unchanged.

**Design revision 6** (2026-12-23) follows the answer to P278l
([Q22: A](spec.md#design-revision-6-analyze-question-2026-12-23)): the
spec now states the cost rule. FR-009, US2 acceptance 7, the edge cases and
SC-003 say that a usable GraphQL cost above the declared charge stops with
`rate_reserve` whatever the response's status, with or without `errors`,
and even when the response reports no usable allowance; a failure that
reports neither a usable allowance nor such a cost stops with
`source_unavailable`. *Every reported cost* below already checks the cost
before a failure is mapped; it now says so for a response without a usable
allowance, a successful one included. T026 gains the one-request cost-2
control without an allowance. The FR-010 block and the workflow are
unchanged.

## Summary

Add one standard-library Python module that answers one question: are
the review starts in #185's REST timeline an exact, strictly shorter, ordered
subsequence of the review starts in its GraphQL label history? The module has
three parts:

1. **A pure comparison** with no network access. It turns each source's events
   into ordered *review starts*, rejects anything incomplete, untrusted or
   ambiguous, and classifies the result. It runs entirely in offline tests
   (User Story 1).
2. **A bounded reader.** It verifies the written authorization, then reads
   each source twice, sampling #185's head along the way. A budget object
   refuses any request that would break a limit from FR-009, the reserve
   included, before it is sent (User Story 2).
3. **A sanitized reporter** that prints exactly one line from a
   [fixed vocabulary](contracts/output.md) and nothing else (FR-013).

A new manually dispatched workflow runs the module from the default branch
with a read-only job token; its hosted run is blocked by FR-010 (Q13: B). A
new documentation page states that blocker first, then explains how to
authorize and start the single run, what each outcome means, and what
remains for human review.

## Technical Context

**Language/Version**: Python 3.12 on `ubuntu-latest`, standard library only,
like every other helper in `tooling/ci/`. HTTP goes through `urllib.request`,
not the `gh` CLI, so the code sees every request, page link and rate-limit
header and can count them ([research R1](research.md#r1-http-client)).
**Primary Dependencies**: None new. It reuses `notify.maintainers()` for the
maintainer list ([R6](research.md#r6-listed-maintainers)).
**Storage**: None. The result appears only in the job log and the step summary.
**Testing**: `unittest` in `tooling/tests/test_timeline_omission.py`, with
an in-memory fake transport and no network access. CI already runs
`python3 -m unittest discover -s tooling/tests -v`.
**Lint**: CI's actionlint and `tooling/ci/check_action_pins.py` cover the new
workflow. The repository has no Python linter.
**Target Platform**: GitHub-hosted Linux runner, through `workflow_dispatch` only.
**Project Type**: Repository tooling (a CLI module and a workflow).
**Performance Goals**: Within FR-009: ≤ 10 pages per read, ≤ 40 history
requests, ≤ 60 requests in total, ≤ 3 minutes for history, ≤ 5 minutes per job,
and a 50% reserve for each API.
**Constraints**: Job token with read access to actions, contents, issues and
pull requests only. First attempt only, default branch only, and no output
beyond the fixed vocabulary.
**Scale/Scope**: One pull request (#185). The earlier run needed 7 REST pages
and 1 GraphQL page.

## Constitution Check

*Checked before research and again after design: no violations.*

| Principle | How the plan complies |
| --- | --- |
| I. Specification before code | Every module behavior traces to FR-001–FR-018. Nothing is added beyond the spec. |
| II. Humans own decisions | Clarify answers are in the [spec](spec.md#clarifications). The hosted run, the hold amendment and the authorization stay human actions. Nothing in the plan triggers them. |
| III. Test first | Each task writes failing offline tests before the code. Every stop reason and classification has a test (SC-001). |
| IV. Isolation | The changes are this feature's directory, one new module, one test file, one workflow and one docs page. Existing readers (`triage_sweep.py`, `sdd-gates.yml`, triage) are not changed (FR-015). |
| V. Separation of duties | The usual review agents and the merging maintainer review the change, using the [review checklist](contracts/review-checklist.md) (FR-018). |
| VI. Secure by default | No trusted entry point can be established within FR-011, so the hosted run is blocked (FR-010, Q13: B) and the design claims none. Read-only permissions, actions pinned to SHAs, `persist-credentials: false`, no secrets beyond the job token, the dispatch input validated as digits, and output limited to a fixed vocabulary. Tests use hostile inputs. |
| VII. Simplicity | One module, no new dependencies, and no shared state. Rejected alternatives are listed below. |

## Project Structure

### Documentation (this feature)

```text
specs/278-timeline-omission-check/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/
│   ├── output.md            # output lines and fixed stop reasons
│   ├── authorization.md     # authorization comment format and checks
│   ├── workflow.md          # trigger, permissions, limits
│   └── review-checklist.md  # FR-018 review topics
├── checklists/requirements.md
├── gates.md, questions.md
└── tasks.md                 # /speckit-tasks
```

### Source Code (repository root)

```text
tooling/ci/timeline_omission.py              # new: comparison, budget, reader, reporter, CLI
tooling/tests/test_timeline_omission.py      # new: offline tests (fake transport)
.github/workflows/timeline-omission-check.yml  # new: workflow_dispatch, read-only
docs/timeline-omission-check.md              # new: authorize, run, interpret, what stays human
```

**Structure Decision**: Follow the existing helper layout (`tooling/ci/*.py`
with tests in `tooling/tests/`). The module imports only the standard library
and `notify.maintainers`. It doesn't import or change `triage_sweep.py`, so
the live readers can't be affected (FR-015).

## Design

- **Starts.** A REST `labeled` event and a GraphQL `LabeledEvent` for
  `sdd:review-triage` each become a `ReviewStart`
  ([data model](data-model.md)). Event identity is the global node ID: REST
  `node_id` and GraphQL `id`, the same pairing `triage_sweep` already uses.
  Actor identity is the numeric account ID with the Bot account type (REST
  `actor.id` and `actor.type`; GraphQL `actor { __typename ... on Bot { databaseId } }`).
  The actor node ID isn't used, because its format can differ between the APIs.
- **Order and checks** ([R3](research.md#r3-ordering), [R4](research.md#r4-trusted-actor)):
  each source's own order, which must be strictly increasing in UTC seconds.
  Any tie, missing field, repeated event, untrusted actor or empty source stops
  the check.
- **Classification**: match timeline starts to history starts by event identity,
  then require every compared property to be equal and the matched history
  indices to be strictly increasing. Equal lengths give *agreement*, fewer
  timeline starts give *ordered omission*, and anything else gives *not an
  ordered omission*. A missing history start before the last match is
  *internal*; one after it is *at the end*. Only complete sequences that pass
  the checks above are classified: `compare` validates before it calls the
  classifier, so `C A` with the original times stops with `ambiguous_order`
  (design revision 3).
- **Reads**: in this order:
  1. Read `GET /rate_limit` once for the REST and GraphQL baselines (see
     *Budget*).
  2. Verify the authorization ([contract](contracts/authorization.md)).
  3. Pass 1: the REST timeline, then the GraphQL history.
  4. Pass 2: the same again.

  Head samples are REST reads of #185's head, plus the `headRefOid` that every
  GraphQL page reports. Every sample must equal the head named in the
  authorization; a differing, missing or unreadable sample stops with
  `head_changed` or `source_unavailable`. The REST samples bracket every read
  (**Q12: A**):

  ```text
  head₀ → REST₁ → head₁ → GraphQL₁ → head₂ → REST₂ → head₃ → GraphQL₂ → head₄
  ```

  With the earlier sizes that is 16 history pages plus 5 REST samples, 21 of
  the 40 history requests; each GraphQL page's `headRefOid` is a sample too.
  head₀ replaces the old pass-start sample, and head₁ to head₄ follow each
  read. A REST timeline page carries no revision, so a head change and return
  between two samples can go undetected (FR-007); sampling before every page
  (Q12 option B) would narrow that gap but not close it. Each read must prove completion ([R2](research.md#r2-proven-completion)).
  Then both passes must give identical observations.
- **Repeated pages** ([R2](research.md#r2-proven-completion)): within one read,
  each nonempty page's parsed content is serialized canonically (sorted keys,
  no whitespace) and hashed with SHA-256. A digest seen earlier in the same
  read stops with `repeated_page`, whether or not the page's events have IDs.
  The check runs on each page as it is received, before the reader follows
  the next REST `Link` or GraphQL cursor, so a repeat stops at once and no
  later page is requested (design revision 3). Pass 2 starts a new set, because it re-reads the same pages on purpose. The
  existing checks on links, cursors and event IDs stay.
- **Budget** ([R5](research.md#r5-budget)): one `Budget` object checks each
  request before it is sent: pages per read, history and total counts, both
  deadlines, and the reserve. Requests have timeouts no longer than the
  remaining time. The reserve is checked twice for each request:
  - **Before sending**: the request is refused with `rate_reserve` unless
    `remaining − charge ≥ ⌈limit × 50%⌉` for its API, using the last
    reported values. The charge is 1 for a REST request and the declared cost
    of the fixed query for GraphQL (1 point for each of the two queries,
    [R5](research.md#r5-budget)). The baselines come from one
    `GET /rate_limit` at the start, which reports both APIs and isn't charged
    against the REST allowance; it counts toward the 60 requests in total
    only. An unknown allowance refuses the request.
  - **After the response**: every response's reported allowance is checked,
    the last included, and below 50% stops with `rate_reserve`. A GraphQL
    response must also report `rateLimit.cost` no higher than the declared
    charge, or the run stops with `rate_reserve` (for a failed response, see
    *Every reported cost*).
  - **Every reported allowance** (design revision 4, replacing the
    error-response rule of design revision 3): the transport returns the
    status, headers and body of every response, an HTTP error included, and
    reads each body to at most `MAX_BODY + 1` bytes, so a body that is too
    large still comes back with its headers. For each response, whatever
    its status, the reader first collects every usable allowance it reports:
    - its `X-RateLimit-Remaining` and `X-RateLimit-Limit` headers, for the
      API of the request (the baseline `GET /rate_limit` counts as REST);
    - from a body within `MAX_BODY` that parses as JSON: a GraphQL
      `data.rateLimit` (with or without `errors`, any status), or the
      baseline's `resources.core` and `resources.graphql`.

    An allowance is usable when `remaining` and `limit` are both integers
    with `0 ≤ remaining ≤ limit` and `limit ≥ 1`; an unusable one is
    ignored. Every usable allowance is checked, and any one below 50% stops
    with `rate_reserve` and no further request. Of several for one API, the
    most cautious (the least `remaining − ⌈limit × 50%⌉`) becomes the last
    known allowance for the next check before sending. Then the GraphQL
    cost is checked (*Every reported cost*), and only then is a failed
    response mapped: a non-200 status, a body over `MAX_BODY`, invalid JSON
    or GraphQL `errors` or missing `data` stop with `source_unavailable`. A
    response that succeeds still needs its required source: REST headers for
    a REST read, the `rateLimit` allowance for GraphQL (its cost follows the
    rule *After the response*), and both `resources` for the baseline; a
    missing or unusable required source stops with `source_unavailable`, as
    before. A transport failure without a response reports no allowance and
    stops with `source_unavailable`. Nothing retries.
  - **Every reported cost** (design revision 5, P278k Q21: A; design
    revision 6, P278l Q22: A): after the
    allowances and before a failed GraphQL response is mapped or a missing
    required allowance stops the run, the reader
    reads `data.rateLimit.cost` from a body within `MAX_BODY` that parses as
    JSON, whatever the status and with or without `errors`. A cost is usable
    when it is an integer (a JSON boolean isn't). A usable cost above the
    declared charge stops with `rate_reserve` and no further request, even
    when the response reports no usable allowance (FR-009). A
    missing or unusable cost, or a usable one no higher than the charge,
    changes nothing here, so a failed response still stops with
    `source_unavailable` (unless an allowance already stopped it), and a
    successful one keeps the rule above: a cost that isn't an integer from 0
    to the declared charge stops with `rate_reserve`. A successful response
    without its required allowance and without a usable cost above the
    charge still stops with `source_unavailable`. REST and baseline
    responses report no cost.
- **Trusted entry point** (FR-010, **Q13: B**): the job token is issued to
  every job GitHub starts, and a manual dispatch runs the workflow definition
  and checkout of the selected ref. Within FR-011 (read-only job token, no
  new credential or infrastructure) no workflow can stop a definition from
  another ref from running with a job token
  ([research R9](research.md#r9-trusted-entry-point)). The hosted run is
  therefore blocked: the workflow file stays as approved in design `0a034d8`
  and isn't changed or dispatched, the ledger records the blocker, and the
  documentation says first that no run's result counts
  ([contracts/workflow.md](contracts/workflow.md)). Lifting the block is a
  separate human decision outside this feature.
- **Output**: `main()` catches every exception and prints one line from the
  vocabulary. It never prints tracebacks, response bodies, identifiers or
  logins. A classification exits with 0 and a stop exits with 1.

## Complexity Tracking

No violations. Rejected alternatives:

| Alternative | Why rejected |
| --- | --- |
| Extending `triage_sweep.py` or `sdd-gates.yml` | Couples the check to the live gate path (FR-015). |
| `gh api --paginate` | Hides the page count, link headers and rate limits, so FR-009 couldn't be enforced or proven. |
| Comparing counts, digests or timestamps only | Can't establish identity or order (FR-001). This is what #257 already does. |
| Accepting login `github-actions[bot]` as the trusted actor | A login isn't immutable identity (FR-001, FR-004). |
| Ordering same-second starts by list position | The order isn't established by the evidence (spec edge case). Stopping is safer. |
| Writing the result to a file, an artifact or the PR | Adds a publication path and a write permission (FR-013, FR-014). |
| A workflow input for the PR number | Only #185 is in scope (FR-006). The number is a fixed constant. |
| A reusable read client shared with other helpers | Not needed for one diagnostic, and it would widen the review surface. |
