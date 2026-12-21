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

1. Inputs match their formats; the job runs on the default branch.
2. `github.actor` is a maintainer: listed in `SDD_MAINTAINERS`, else an
   individual `@user` in `CODEOWNERS` from the trusted checkout, and holding
   `admin`, `maintain` or `write` (collaborator permission read).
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
   run's `created_at`; comment `updated_at` is not after it.
7. Listing (extra refusal only): any other run of this workflow whose name
   carries this approval ID refuses. An empty, partial or lagging listing
   is not proof and never allows a run that failed checks 1–6.

Refusal reasons are fixed strings (see [outcome-log.md](outcome-log.md)).
