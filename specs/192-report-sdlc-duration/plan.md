# Implementation Plan: Report SDLC duration and waiting time by stage

**Branch**: `copilot/feature-report-sdlc-duration` | **Date**: 2026-12-16 | **Spec**: [#192](spec.md)

**Input**: [Confirmed layout and timing decisions](spec.md#clarifications)

## Summary

Report one issue and its linked PR on demand. Collect read-only GitHub
metadata and revision-specific SDD evidence, reduce it to timestamped facts
and coverage gaps, then render Markdown. Calculate opening to merge once,
independently of every stage. The dashboard and automation stay unchanged.

## Technical Context

- **Runtime:** Python 3.10+ standard library, no framework, authenticated
  GitHub CLI on a maintainer's machine or Linux runner. Matches the existing
  repository tools without requiring a service or package installation.
- **Storage and scope:** One GitHub.com repository and change per invocation,
  in memory only. Page through linked records; cache by immutable ID for
  this invocation. Limit artifact reads to the selected feature and changed
  revisions. Use timeouts and stop an affected source on denial, truncation,
  inconsistent paging or rate limits. Never treat partial results as complete.
- **Tests:** Python `unittest` with fixed responses and a recording transport,
  no network. Focus: `python3 -m unittest tooling.tests.test_sdlc_duration -v`.
  [CI](../../.github/workflows/ci.yml) runs `python3 -m unittest discover -s tooling/tests -v`
  with its dependency-review checkout. No Python linter, formatter or build is
  configured; use `git diff --check` and follow neighboring Python style.
  Project checks is a placeholder. No workflow or shell changes.

## Constitution Check

Before research and after design: no exceptions to the
[constitution](../../.specify/memory/constitution.md).

- I–II: #192 and its four answers govern the report. Analysis and explicit
  implementation approval are still required.
- III: Write failing assertions first within each implementation task; commit
  with the passing change. Check known durations, gaps, overlap and no writes.
- IV–V: One dedicated reporting PR; only its own artifacts, report, tests
  and user documentation. No changes to shared automation or other specs.
  Independent reviews and human merge remain required.
- VI–VII: Use only caller-authorized reads and a safe output vocabulary.
  Reject unsafe inputs and test hostile responses. No additional dependencies.
  The [research](research.md) records evidence and trade-offs.

## Project Structure

### Documentation (this feature)

```text
specs/192-report-sdlc-duration/
├── spec.md, gates.md, questions.md, checklists/requirements.md
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/report.md
└── tasks.md
```

### Source Code (repository root)
```text
tooling/repo/sdlc_duration.py     # arguments, interval calculations, Markdown output
tooling/repo/sdlc_github.py       # read-only transport and evidence extraction
tooling/tests/test_sdlc_duration.py
docs/process.md                   # usage, example, interpretation and limitations
```

**Structure decision:** Separate fetching from calculation so tests can replay
partial evidence without live access. Use the [event model](data-model.md)
and [CLI contract](contracts/report.md) rather than adding a public import
format or storing raw responses. Reject a dashboard extension or scheduled
collector: neither is needed to inspect one change and both expand scope.

**Verification:** Follow the [quickstart](quickstart.md) after implementation.
