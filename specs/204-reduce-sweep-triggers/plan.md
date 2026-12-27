# Implementation Plan: Audit SDD sweep completion triggers

**Branch**: `copilot/reduce-redundant-checks` | **Date**: 2026-12-17 | **Spec**: [#204](spec.md)

## Summary

Compare the current sweep against removing one notification at a time.
Keep the result, PR history and other deliveries fixed. Audit `check_run`
first, then CI, SDD gates and SDD review triage completions separately.
Test narrower filters where broad removal loses work. Publish the evidence
even if every candidate fails. Do not implement #205.

## Technical Context

- **Runtime and storage**: Python 3 standard library, `unittest` and mocked
  GitHub responses in the existing Linux harness. Keep synthetic traces in
  tests, state in memory and evidence in Markdown. No service, package,
  new credentials, persistent state, new workflow or polling.
- **Measurement**: Use #201 definitions and its read-only report where
  evidence exists; do not change the collector. Normalize by the original
  workload, never the reduced number of sweeps. Keep both historical
  windows separate from synthetic results.
- **Acceptance**: Require documented coverage and positive replay savings
  in creations or runner starts. Check each action against its original
  deadline or, only when none exists, at most 60 seconds extra on the same
  clock excluding external runner queues. Retain on uncertainty about safety.
- **CI**: See [validation commands](quickstart.md). The existing harness
  runs Python discovery, action pin checks, ShellCheck, PSScriptAnalyzer,
  actionlint on plain workflows and gh-aw lock validation. No project build
  or formatter is configured for this work.

## Constitution Check

Pre-research and post-design: no exceptions required.

| Principles | Application |
| --- | --- |
| I–II | #204 and its clarification answers govern the design. No implementation before explicit approval; no automatic merge. |
| III | Write each failing assertion first and restore green in the same task. Test rejection as well as acceptance. Require convergence and CI. |
| IV | Only #204 artifacts now. This dedicated sweep PR covers its replay, operator guidance and a conditional minimal filter; no unrelated shared changes. |
| V–VI | Keep independent reviews, required checks, human stops, trusted default-branch writes and current permissions. Test missing, malformed and misleading event fields. |
| VII | Use the existing harness and one evidence report. No second router. See [research](research.md) for alternatives. |

## Project Structure

### Documentation (this feature)

[Research and audit evidence](research.md), [trace model](data-model.md),
[comparison contract](contracts/comparison.md), [validation](quickstart.md)
and [tasks](tasks.md) live with the specification.

### Source Code (repository root)

1. **Inventory (US1)**: Record the revision, subscriptions, downstream
   consumers and gaps in `research.md`. Distinguish delivered notifications
   from events GitHub suppresses. Do not infer producers from timing alone.
2. **Replay (US2)**: Extend `tooling/tests/test_sweep_replay.py` using its
   event, grouping and publication helpers. Freeze the pre-change policy
   and verify it against the workflow before testing alternatives. Keep
   #172's historical comparison intact. Check new scenarios against explicit
   expected actions, not just agreement between two models. Exercise
   `tooling/ci/triage_sweep.py` with local responses and reuse continuation
   and CI recovery fixtures rather than duplicating their policy.
3. **Decision (US3)**: Prefer check completions and the narrowest proven
   scope. Use a native trigger filter where supported; otherwise align job
   admission and concurrency grouping so skipped events cannot evict useful
   work. If none qualify, change no workflow. Recheck #185 and the integrated
   base before applying any filter. Bind regression tests to the actual
   `.github/workflows/sdd-triage-sweep.yml` and repeat the comparison.
   Document the result in `research.md` and operator guidance in `docs/setup.md`.
