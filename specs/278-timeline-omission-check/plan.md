# Implementation Plan: Ordered omission check for the hosted timeline

**Branch**: `copilot/feature-check-hosted-timeline` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**No hosted read is authorized by this plan.** Implementing, approving or
merging it doesn't amend the [#185 hold](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7838024897)
or start the run. FR-017 makes the hosted run a later maintainer action.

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
   each source twice at one unchanged head. A budget object refuses any request
   that would break a limit from FR-009 (User Story 2).
3. **A sanitized reporter** that prints exactly one line from a
   [fixed vocabulary](contracts/output.md) and nothing else (FR-013).

A new manually dispatched workflow runs the module from the default branch
with a read-only job token. A new documentation page explains how to authorize
and start the single run, what each outcome means, and what remains for human
review.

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
| VI. Secure by default | Read-only permissions, actions pinned to SHAs, `persist-credentials: false`, no secrets beyond the job token, the dispatch input validated as digits, and output limited to a fixed vocabulary. Tests use hostile inputs. |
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
  *internal*; one after it is *at the end*.
- **Reads**: in this order:
  1. Verify the authorization ([contract](contracts/authorization.md)).
  2. Check the head.
  3. Read the REST timeline, then the GraphQL history (pass 1).
  4. Check the head.
  5. Read both again (pass 2).
  6. Check the head.

  Each read must prove completion ([R2](research.md#r2-proven-completion)).
  Then both passes must give identical observations.
- **Budget** ([R5](research.md#r5-budget)): one `Budget` object checks each
  request before it is sent: pages per read, history and total counts, both
  deadlines, and the API's last reported reserve. Requests have timeouts no
  longer than the remaining time.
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
