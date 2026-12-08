# Implementation Plan: Start review triage from pull request activity

**Branch**: `copilot/feature-start-review-triage-from-pr-activity` | **Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/037-triage-from-pr-activity/spec.md`

## Summary

Add pull request activity triggers to the existing **SDD triage sweep**
workflow and let `tooling/ci/triage_sweep.py` check only the pull request(s)
the event concerns. The decision logic (`plan`, `precheck`, dedupe through the
lock label and the dispatched-run lookup) is reused unchanged, so no new state
is added. The schedule and manual trigger stay as the fallback.

## Technical Context

**Language/Version**: Python 3 (standard library only); GitHub Actions YAML

**Primary Dependencies**: `gh` CLI on the runner; `actions/checkout` (already pinned by SHA)

**Storage**: None (state is the lock label, timeline, and triage run titles)

**Testing**: `unittest` in `tooling/tests/test_gates.py` (`TriageSweepTest`)

**Target Platform**: GitHub-hosted `ubuntu-latest`

**Project Type**: CI tooling

**Performance Goals**: Dispatch within 5 minutes of an event; a no-op run under one minute

**Constraints**: No AI; loop-safe; same-repository pull requests only; all actions pinned to full SHAs

**Scale/Scope**: One workflow file, one script, tests, and docs (`docs/setup.md`, `docs/process.md`)

## Constitution Check

- I Specification before code: spec clarified; implementation waits for approval. Pass.
- III Test-first: tasks put failing tests before code. Pass.
- V Separation of duties: the sweep stays deterministic; triage decisions are unchanged. Pass.
- VI Secure by default: forks skipped; checkout pinned to the default branch so event-time workflow or PR code never supplies the script; no event payload text is used as input except numbers and SHAs. Pass.
- VII Simplicity: reuses existing dedupe, no new state or secrets. Pass.

Re-checked after design: no violations.

## Design

### Triggers (FR-001, FR-007, Q1 = A)

Added to `.github/workflows/sdd-triage-sweep.yml`, besides `schedule` and `workflow_dispatch`:

| Activity | Trigger | Target |
| --- | --- | --- |
| Push, `ready_for_review`, reopen | Covered by the `CI` and `SDD gates` completions below. `pull_request_target` was dropped (#56): GitHub's default policy blocks it on public repositories since 2026-12-02 | `HEAD_SHA` of the run |
| Copilot review requested | `pull_request` (`review_requested`, Copilot as reviewer, added by #56); a `wait` job polls the timeline for up to 10 minutes until Copilot's review lands, then the sweep runs for that pull request. Not held: GitHub attributes the request to a person | `pull_request.number` |
| Person's comment | `issue_comment` (`created`), only when `github.event.issue.pull_request` is set | `issue.number` |
| Check or workflow completing on the head commit | `workflow_run` (`completed`) for `CI` and `SDD gates` (not the sweep itself; `Running Copilot Code Review` was dropped in #56 because its runs are held), and `check_run` (`completed`) | `HEAD_SHA` of the run |

Label events are not triggers. The review events
`pull_request_review` and `pull_request_review_comment` are deliberately not
triggers: their runs use the workflow file from the pull request branch, so
every trigger here runs from the default branch (analyze Q2 = B). The
`review_requested` trigger added by #56 is the exception: its `wait` job only
reads, and the sweep that follows checks out the default branch. See
[research.md](research.md) for the event a Copilot review produces (analyze Q1 = B). `workflow_run` is not held by GitHub for
approval, so a Copilot review is caught when `CI` or `SDD gates` completes on
the same head, even if Copilot's own runs are held.

### Target selection (FR-002, Q2 = A)

The `resolve` job passes `PR` (number) or `HEAD_SHA` (head commit) to the script. A
new `select_prs` step in the script resolves a head SHA to open pull requests
with `GET repos/{repo}/commits/{sha}/pulls`, keeping those whose head SHA
matches. With neither variable, every open pull request is checked
(schedule, as today). All other logic runs unchanged on each selected pull request.

### Dedupe and loops (FR-003, FR-004)

- `plan()` already skips when the lock label or `sdd:re-triage` is set, a
  round started after the latest Copilot review, or triage was dispatched
  since that review and the dispatch is visible (failed dispatches retried at
  most 3 times). The workflow-run lookup may not yet show an accepted dispatch.
- Sweep dispatches and triage replies (made with `GITHUB_TOKEN`) start no
  workflows. Triage's pushes and checks can start `CI` and `SDD gates`, which
  start a sweep; that sweep skips through the lock label or the dispatched
  run, so the chain ends. The sweep is excluded from the `workflow_run` list,
  and its comment (`ask`) is posted at most once per review.
- The three-round cap stays inside triage.

### Concurrency and bursts (FR-002, FR-003; analyze Q1 = B)

Every trigger is first resolved to pull request numbers by a `resolve` job
(`triage_sweep.py --resolve`: a number as is, a head SHA to the open
same-repository pull requests, the schedule to all open ones). A `sweep` job
runs once per number (matrix) under the shared group
`sdd-triage-sweep-pr-<number>` with `cancel-in-progress: false`, so every
trigger for one pull request, including the schedule, queues behind the same
key: one running and at most one pending job. When a queued job starts, the
script re-reads the pull request, timeline, threads, and triage runs. This
fresh read suppresses a duplicate when the earlier dispatch is visible, but
GitHub may delay workflow-run visibility; shared concurrency therefore makes
deduplication best-effort rather than guaranteeing that the queued job sees an
accepted dispatch before it decides. Workflow runs are read only after an
untriaged Copilot thread is found. A test covers overlapping inputs.

### Forks and strangers (FR-005, FR-008)

`precheck()` skips pull requests whose head repository differs from the base.
For the event triggers the job's `if`
also requires `AGENTIC_WORKFLOWS == 'on'`. The checkout is pinned to the
default branch. Event payload text (comment bodies, titles) is never read or
passed to a shell; only integer numbers and hex SHAs go through `env`.

### Cost (FR-006)

The sweep job has no AI. With a target and no untriaged thread, the script
makes one pull request read, one timeline read, and one GraphQL read, and
ends.

### Docs and tests (FR-011)

Update `docs/setup.md` (triage sweep section and summary table row) and
`docs/process.md` (the sweep paragraph and the troubleshooting row). Add
`TriageSweepTest` cases for target selection and for the dedupe and fork
cases through `plan()`.

## Project Structure

```text
specs/037-triage-from-pr-activity/
├── spec.md
├── plan.md
├── research.md
├── tasks.md
├── gates.md
├── questions.md
└── checklists/requirements.md
.github/workflows/sdd-triage-sweep.yml   # triggers, concurrency, env
tooling/ci/triage_sweep.py               # HEAD_SHA/PR target selection
tooling/tests/test_gates.py              # TriageSweepTest additions
docs/setup.md, docs/process.md           # new triggers
```

**Structure Decision**: Modify the existing sweep only; no new files outside this feature directory.

## Complexity Tracking

No constitution violations.
