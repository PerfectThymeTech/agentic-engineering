# Implementation Plan: Verify checkpoint preflight evidence

**Branch**: `copilot/fix-preflight-dependency` | **Date**: 2026-12-20 | **Spec**: [#228](spec.md)

**Status: Blocked in Phase 0.** [P228a Q2](spec.md#clarifications) requires
native proof, not a diagnostics-only change. No implementation is authorized.

## Summary

The installed command must verify the active Copilot cloud agent session
on resume and before each action. [Research](research.md) found no verified
way to bind fresh context, credit and action demand to that writer and run
attempt using current access. Local sessions are unsupported.

**To resume planning:** Link an existing GitHub-native interface that meets
the [missing contract](research.md#missing-contract) on PR #251. Do not
provide credentials or raw session data. Recheck that source before
designing the integration. Keep #228 open and #244 blocked in the meantime.

## Technical Context

- Keep the existing Python 3 standard-library CLI, Git and GitHub-hosted
  Linux runner. Use the existing ledger and Git history, not a service,
  stored authorization or new credentials. A decision covers one action.
- If unblocked and approved, start with a failing `unittest` regression
  driving the installed subprocesses on a clean synced copy. Compare with
  the [original refusal](gates.md#history). Require native cloud proof for
  SC-001; a fixture can test rejection but cannot prove cloud support.
- [CI](../../.github/workflows/ci.yml) runs `python3 -m unittest discover -s tooling/tests -v`,
  `shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
  PSScriptAnalyzer, `python3 tooling/ci/check_action_pins.py`, actionlint and
  `gh aw compile --validate --no-check-update`. No additional tools proposed.

## Constitution Check

Research only (I–VII): issue-scoped artifacts, human decisions recorded,
test first, independent review, no new access. Phase 1 and its constitution
recheck must wait for FR-004 evidence. Tasks, analysis and explicit approval
must still precede implementation. No change to ordinary SDD or its limits.

## Project Structure

Base: `main` at `7f46fc7`, including #221 (`332def3`). Keep ordinary
delivery independent of checkpoint preflight. The source CLI lives under
`tooling/speckit/extensions/agentic/scripts/python/`; `.specify/` is its
installed copy. Use #176's [contract](../176-batch-sdd-pushes/contracts/execution.md)
and `tooling/tests/` as references, not a live provider. Do not resurrect
the historical branch or duplicate the checkpoint policy. Hand off only
a verified revision and its results to #244 for separate rollout review.
