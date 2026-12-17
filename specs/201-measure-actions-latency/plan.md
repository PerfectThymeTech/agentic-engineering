# Implementation Plan: Measure Actions and SDD handoff latency

**Branch**: `copilot/feature-measure-actions-queue-delay` | **Date**: 2026-12-17 | **Spec**: [#201](spec.md)

**Input**: [Clarified comparison and evidence rules](spec.md#clarifications)

## Summary

Build one on-demand CLI. Collect GitHub metadata, reduce it to distinct
requests and job attempts, then render a Markdown baseline or paired
comparison. Never trigger, retry or modify the work being measured.

## Technical Context

- **Runtime:** Python 3 standard library (`argparse`, `datetime`, `json`,
  `statistics`, `subprocess`) and existing `gh` access for live reads.
  No framework, persistent storage, new credentials or hosting. Runs from
  the repository root on a maintainer's machine or hosted Linux.
- **Scale:** One repository, one or two bounded windows like #201's
  two-hour sample. Fetch each distinct attempt once across both windows.
  Index events by identity before sorting samples. No polling.
- **Tests:** `python3 -m unittest tooling.tests.test_actions_latency -v`;
  [CI](../../.github/workflows/ci.yml) runs
  `python3 -m unittest discover -s tooling/tests -v`. Follow adjacent Python
  style; no Python formatter or linter is configured. Use `git diff --check`.
  Existing ShellCheck, PowerShell and workflow checks remain unchanged.

## Constitution Check

Before research and after design: no exceptions. I–II: #201 and the four
human decisions define scope; wait for analysis and explicit approval.
III: use deterministic examples and failing tests before each behavior.
IV–V: one feature and PR, dedicated reporting tool only, independent review
and human merge. VI–VII: validate hostile input, restrict reads, minimize
retained fields and dependencies, and trace tasks to requirements.

## Phase 0: Evidence and trade-offs

[Research](research.md) documents the job example, trusted sources and
rejected alternatives. No dependency on #195, new workflow or dashboard.

## Phase 1: Design

1. Validate the [CLI contract](contracts/report.md). Use fixed
   `gh api --method GET` argument lists, no shell, prompts, arbitrary
   endpoints, raw logs or echoed subprocess output. Bound time per call
   and stop the affected stream on denial, rate limit or inconsistent pages.
2. Page repository Actions runs by creation range, recheck half-open bounds
   locally and fetch jobs for attempts 1 through `run_attempt`. Request 100
   records per page. Reconcile unique IDs with totals; split capped ranges
   into smaller time slices or mark partial if indivisible. Freeze one UTC
   observation time for both windows. Exclude later endpoints.
3. Read repository events and relevant PR reviews, review comments and
   issue comments, including follow-ups after the cutoff. Discover PRs from
   run associations, events and PRs updated since the earliest bound. Cache
   per PR. Reduce bodies immediately to verified links or gaps. Supplement
   unavailable session, task and action evidence via the same contract.
4. Apply the [data model](data-model.md) independently per window. Render
   the summary first, then grouped measurements, gaps and safe outlier links.
   Use a single reducer for live input and the [offline replay](quickstart.md).

## Project Structure

### Documentation (this feature)

```text
specs/201-measure-actions-latency/
├── spec.md, plan.md, research.md, data-model.md
├── contracts/report.md
└── quickstart.md, tasks.md, gates.md, questions.md, checklists/
```

### Source Code (repository root)

```text
tooling/repo/actions_latency.py
tooling/tests/test_actions_latency.py
tooling/tests/fixtures/actions_latency/comparison.json
docs/actions-latency.md
```

**Structure decision:** Keep read adapters separate from pure calculations
and formatting within the CLI. Do not run CI automation modules or require
the caller to check out the target repository.
