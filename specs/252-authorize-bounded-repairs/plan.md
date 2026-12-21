# Implementation Plan: Authorize bounded CI repairs

**Branch**: `marvinbuss-repair-authorization-gates` | **Date**: 2026-12-21 | **Spec**: [#252](spec.md)

**Input**: [Human clarification](spec.md#session-2026-12-21),
[analysis decisions](research.md#analysis-decisions) and
[baseline reproduction](research.md).

## Summary

Add a repair obligation alongside, never instead of, the existing convergence
gate. The implementing agent may ask about a confirmed defect and handle a
named answer without first passing the check that needs the fix. The answer
only permits one bounded correction on the question's revision. The normal
completion, independent review, readiness, queue and human merge rules remain.

## Technical Context

- Python 3 standard library, existing Spec Kit commands, Git and GitHub
  CLI reads. Run within existing Copilot and GitHub-hosted Linux contexts.
  Use the existing PR comment channel and feature ledger; no database,
  new service, workflow trigger, token, permission or automatic retry.
- One approved feature and PR, one attributable implementing writer and one
  current question per repair scope. Preserve all time, phase, pass, task
  and recovery limits. Bound reads to the relevant PR, runs and history;
  paginated reads must be complete or stop. No polling loop.
- Test with offline `unittest` fixtures. Follow the existing Harness checks
  including ShellCheck, PSScriptAnalyzer, action pinning, actionlint and
  gh-aw validation. [Quickstart](quickstart.md) lists commands and outcomes.

## Constitution Check

Before research and after design: compatible with I-VII. This is a dedicated
framework change for #252, not a fix on another feature. The human answered
clarification; analysis and explicit implementation approval are still
required. Reproduce first, recheck all evidence, preserve checks and review
independence, and leave merge to a human. Validate untrusted inputs using
existing privileges. Keep each task traceable to one outcome and use
Conventional Commits referencing #252. No exception requested.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [State and evidence](data-model.md) ·
[Repair contract](contracts/repair.md) · [Validation](quickstart.md)

### Source code (repository root)

1. **Record and ask (FR-001/002).** Extend `gates.py` in
   `tooling/speckit/extensions/agentic/scripts/python/` with an optional
   repair state and validated history. Add the question path to
   `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md`
   and `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md`.
   Separate comparison results from authority: preserve `convergence.py`
   gap matching, and never map missing review evidence to a code task.
2. **Decide and constrain (FR-003 through FR-006).** Isolate the read-only
   decision in `tooling/ci/repair.py`, using trusted base code for live
   evidence and fixture inputs in tests. Reuse `ci_recovery.py` attribution,
   `auto_continue.py` trust rules and `sdd_gates.py` approval comparisons;
   check every intervening revision. Do not weaken automatic recovery's
   entry conditions. Before the first edit, a capability check proves
   native writer identity and that the publication route rejects a changed
   head; if either is unproven, stop before editing. A conflict between
   replies needs a fresh question listing each one. The existing start,
   converge and `speckit.implement.wrap.md` commands enforce the same
   [preflight](contracts/repair.md) before task or code changes and before
   publication. Update the shared SDD rules in
   `.github/copilot-instructions.md` to distinguish this manual path.
3. **Verify separately (FR-007).** Keep incomplete work visibly incomplete
   even for older readers. Reject contradictory state in ledger checks,
   `tooling/ci/sdd_gates.py`, `auto_continue.py` and the shared
   `ci_recovery.approved_feature` reader used by readiness. Exercise both
   PR and merge-group evaluation. No repair-only success path in CI.
4. **Explain and validate (FR-008).** Extend `tooling/ci/status_block.py`
   and `docs/process.md`. Read the current question without treating
   the status as authority. Keep existing PR text outside the managed
   region. Use supported Spec Kit sync on source changes, including
   generated prompt and manifest verification; never patch installed
   copies independently.

## Alternatives rejected

- Clearing `awaiting=human`, changing a label or admitting blocked PRs to
  automatic recovery loses independent blockers and invites duplicate work.
- Requiring green merge gates before any correction recreates the deadlock.
  Accepting focused checks as final proof hides unrelated regressions.
- A new lock service, manual override token or workflow permission changes
  the trust boundary. When native ownership cannot be proved, stop instead.
- A branch-wide or reusable grant cannot distinguish selected defects from
  a subsequent regression. An instruction before the current question is
  not a reply to it.
- Checking the head only just before publishing leaves a race window (U1).
  A separate capability study before planning (Q4 B) was not chosen; the
  pre-edit check fails closed instead.
- Letting the newest conflicting reply win decides by timing. A reply that
  lists the replies it replaces (Q5 B) invites partial or mistyped lists;
  the fresh question carries the complete list instead.
