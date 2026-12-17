# Implementation Plan: Verify the opening SDD gates dispatch

**Branch**: `copilot/capture-native-workflow-dispatch-ids` | **Date**: 2026-12-17 | **Spec**: [#200](spec.md)

**Input**: [Round one decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/210#issuecomment-7791475901) (B/A/A).

## Summary

Replace the opening lock step's branch/time search with one native dispatch
and verify the returned run before allowing the thread snapshot. Leave the
closing path unchanged. If verification fails, skip the agent, show recovery
instructions and let normal cleanup release the lock.

## Technical Context

- **Runtime**: Native GitHub Actions on the existing Ubuntu runner. Keep
  Bash label handling and use isolated inline Python 3 (standard library)
  with `gh api` as in the adjacent evidence step. No framework, new action,
  checkout of PR code, dependency, permission or credential needed.
- **State**: One target and receipt in memory per opening step. Only a
  positive step output and an operator summary are needed.
- **Performance**: No extra request or sleep to discover the ID. Count
  targeted verification and the existing completion wait separately.
- **Validation**: Python `unittest` with mocked `gh` and clock, CI action
  pin check and pinned gh-aw validation. See [commands](quickstart.md).
  No live dispatches, reruns or settings changes during development.

## Constitution Check

Before research and after design: no exceptions required.

- I–III: Trace tests to #200 and the human answers. Write failing
  fixtures first; no implementation before analysis and explicit approval.
- IV–V: One feature and PR; the workflow and its tests are the direct
  subject. Independent reviews, required checks and queue policy stay intact.
- VI–VII: Reuse the existing job token, validate untrusted fields and
  avoid extra state. Keep changes issue-linked and record alternatives below.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Run state](data-model.md) ·
[Dispatch and summary contract](contracts/dispatch.md) · [Validation](quickstart.md)

### Source Code (repository root)

1. Extend `TriageWorkflowTest` in `tooling/tests/test_gates.py` to execute
   the actual opening step offline. Simulate competing runs, invalid data,
   changed heads and transport failures. Assert job conditions in both
   source and generated workflow, including the finish job.
2. In `.github/workflows/sdd-review-triage.md`, give the opening step an
   ID and read `steps.checks.outputs.evidence` via the environment. Check
   the captured branch and SHA against the live PR before dispatch. Request
   details once; validate the receipt and that exact run, never a candidate
   from a list. Retain `gh run watch` for completion with a timeout inside
   the lock job budget. Re-read the run and PR before allowing the snapshot.
3. Require an explicit positive output on `snapshot`. For handled uncertainty,
   write the recovery summary without that output and end the step normally.
   The skipped snapshot cannot request an upload or agent. Keep `finish`
   eligible for cleanup and its existing check refresh, not a retry of the
   opening dispatch. Keep the earlier evidence scan separate.
4. Regenerate `.github/workflows/sdd-review-triage.lock.yml` with the
   compiler pinned in CI. If #185 lands, integrate its source first, preserve
   both flag modes and recompile rather than combining generated locks by hand.

## Alternatives

Branch/time fallback cannot distinguish simultaneous runs. A second POST
can cancel the first. Parsing human CLI output depends on formatting.
Continuing with a warning contradicts Q1; a summary table contradicts Q2;
changing the finish dispatch contradicts Q3. Removing completion waits
would change sequencing outside #200.
