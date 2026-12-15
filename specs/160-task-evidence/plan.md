# Implementation Plan: Keep implementation evidence out of approved tasks

**Branch**: `copilot/fix-sdd-gates-evidence-issue` | **Date**: 2026-12-15 | **Spec**: [#160](spec.md)

## Summary

Keep expected outcomes in the task and observed results outside it. Teach
both task generators to name the destination, analysis to flag violations before
approval and implementation to handle older instructions without rewriting
them. Use the [same examples](contracts/evidence.md) for all four commands.

## Technical Context

- **Stack:** Existing Markdown wrappers composed by Spec Kit 1.4.7, shared
  Copilot instructions and Python 3 standard-library `unittest`. These work
  locally and on GitHub-hosted Linux without any new framework, service,
  storage, dependency or runtime check.
- **CI:** `Harness checks` runs `python3 -m unittest discover -s tooling/tests -v`.
  `Project checks` is a placeholder. No dedicated Markdown or Python linter
  or build applies; use `git diff --check` and the [focused checks](quickstart.md).
  Spec Kit sync regenerates and validates installed skills on preset pushes.

## Constitution Check

Before and after design: pass. I, II and IV: this dedicated harness bug has
one spec, branch and PR, a human answer and no implementation until approval.
III and V: start with a failing guidance test; retain CI, convergence,
independent review and human merge. VI and VII: use synthetic examples,
no new permissions or dependencies, and reuse existing checks and destinations.

## Project Structure

### Documentation (this feature)

[Research](research.md) explains the choices; the [model](data-model.md)
distinguishes a planned check from evidence. The contract and quickstart
define the examples and validation steps for task generation.

### Source Code (repository root)

1. Extend `tooling/tests/test_validator_tasks.py` to check the source
   instructions before core generation, during each analysis pass and before
   core implementation. Check `wrapper("converge")` independently of
   `wrapper("tasks")`: removing only the pre-append guidance must fail the
   regression. Extend `tooling/tests/test_agent_rules.py` for the
   shared rule and reuse its pointer test. In `tooling/tests/test_reapproval.py`
   compare the original task plus an indented note against a tick with
   external evidence using the existing approved fixture. Verify that
   appending the [sample follow-up](contracts/evidence.md#convergence-follow-up)
   leaves approved blocks unchanged and reports no approval drift.
2. In `tooling/speckit/presets/agentic-sdd/commands/`, update
   `speckit.tasks.wrap.md` beside verification, `speckit.analyze.wrap.md`
   before reporting findings, and `speckit.implement.wrap.md` beside task
   completion. In `speckit.converge.wrap.md`, state the rule before the
   loop so it applies to every new task, including failed checks and
   in-scope human guidance. Preserve the core append format, clean no-op,
   pass limits and scope-change resets. Do not add a new analysis gate.
3. Add the rule beside approval resets in the marked implementation section
   of `.github/copilot-instructions.md`. Update the preset README and
   `preset.yml` (patch 1.4.1 for a behavior correction), `docs/process.md`
   stages 5 and 7 and `CHANGELOG.md` under Unreleased. Leave generated copies to sync.

## Alternatives rejected

Weakening the gate could hide a changed verification step. An appendix in
the task list violates FR-001. A new scanner would misread examples as
instructions. A second profile rule would drift and contradict the profile
clarification. Relying on initial generation or analysis alone misses tasks
appended after approval.
