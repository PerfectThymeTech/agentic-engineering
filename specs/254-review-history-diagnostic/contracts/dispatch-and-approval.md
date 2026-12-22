# Contract: Dispatch inputs and written approval

## Workflow

- File: `.github/workflows/review-history-diagnostic.yml` (default branch).
- Trigger: `workflow_dispatch` only.
- `run-name`: `Review history diagnostic (PR ${{ inputs.pr }}, approval ${{ inputs.approval }})`.

| Input | Required | Format | Rule |
| --- | --- | --- | --- |
| `pr` | yes | `^[1-9][0-9]{0,6}$` | Target PR in this repository |
| `approval` | yes | `^[1-9][0-9]{0,19}$` | Issue or PR comment ID of the written approval |
| `reference` | yes | `^[a-z0-9][a-z0-9.-]{0,63}$` | Reference version; selects `tooling/ci/review_history_references/<reference>.json` |

Any input that doesn't match stops the run before any API call.

## Approval comment

A maintainer writes one issue or PR comment in this repository whose body
contains exactly one block, each line `key: value`, in this order:

```text
review-history-diagnostic approval
repository: <owner>/<name>
pr: <number>
head: <40-hex SHA>
reference: <reference version>
workflow: .github/workflows/review-history-diagnostic.yml
run-number: <the run number the dispatch will get>
```

Surrounding text is ignored; a second block, a missing or repeated key or
an extra key in the block refuses.

## Checks before any history read (in order; first failure stops)

Read order (Q43): check 1 needs no API read and runs first, as before any
API call. Then `GET /rate_limit` (headroom; unreadable →
`visibility uncertain`, below the reserve → `rate limit reserve`), then the
run record (`GET /actions/runs/{GITHUB_RUN_ID}`) so the run deadline is
known, then the reads of checks 2–7. The run record's values are still
compared at check 6.

1. Inputs match their formats; the job runs on the default branch.
2. `github.actor` is a maintainer: listed in `SDD_MAINTAINERS`, else an
   individual `@user` in `CODEOWNERS` from the trusted checkout, and holding
   `admin`, `maintain` or `write` (collaborator permission read), and not
   listed in `BLOCKED_USERS`.
3. The comment exists in this repository; its author is a maintainer by
   the same rule; the block parses.
4. Named repository, PR and reference equal the inputs; named head equals
   the live PR head. A mismatch refuses the run (`approval mismatch`)
   before any history read; no stage runs. A head that moves after this
   check is a stage's `scope mismatch` (research.md R4).
5. Named workflow equals this run's workflow path from
   `GITHUB_WORKFLOW_REF`; named run number equals `GITHUB_RUN_NUMBER`;
   `GITHUB_RUN_ATTEMPT` is `1`. A missing or unreadable value refuses.
6. `GET /actions/runs/{GITHUB_RUN_ID}`: run number, attempt and workflow
   path equal the environment values; comment `created_at` is before the
   run's `created_at`; comment `updated_at` equals its `created_at`
   (never edited, Q23; otherwise `approval edited`). An edit at any time,
   even between two runs, refuses: it could rebind one approval to a
   later run number.
7. Listing (extra refusal only): any other run of this workflow whose name
   carries this approval ID refuses. An empty, partial or lagging listing
   is not proof and never allows a run that failed checks 1–6.
   The listing must be complete, or the run refuses (`approval reused`,
   review E5016787449): follow `Link: rel="next"` to exhaustion, at most
   20 pages within the run request cap and deadline; every page has the
   same `total_count`, the pages hold exactly `total_count` unique run
   IDs, every page but the last holds 100, the last page holds 1–100
   (Q65), and this run's own ID is listed. Each page is an object with `total_count` and a
   `workflow_runs` list. A repeated or foreign `next` URL, a page of
   another shape, a short middle page, an empty or oversized last
   page, a changed count, a duplicate or
   missing ID or a limit reached first refuses (research.md R7,
   transport.md Pagination). A listing that doesn't yet show this run
   refuses too and consumes the approval: the operator waits until the
   run appears in the run list and requests a new approval (Q59). The
   listing pages share the run request cap with the other checks and
   every stage (Q61).

Any value these checks can't read (a 403 or 404, a missing field, a
non-JSON body) refuses the run with that check's fixed reason (`run
values missing` for checks 5 and 6), before any history read (Q24). No
authorization read is a stage-level `stopped`.

Refusal reasons are fixed strings (see [outcome-log.md](outcome-log.md)).

## Trust inputs (Q30)

The workflow's one step passes the same repository variables the existing
workflows pass, so the hosted run and the tests use the same rule:

```yaml
env:
  SDD_MAINTAINERS: ${{ vars.SDD_MAINTAINERS }}
  BLOCKED_USERS: ${{ vars.GH_AW_GITHUB_BLOCKED_USERS }}
```

No new variable or secret. The workflow inspection test asserts both
lines.
