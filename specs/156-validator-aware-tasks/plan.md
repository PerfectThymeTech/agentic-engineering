# Implementation Plan: Validator-aware tasks

**Branch**: `marvinbuss-validator-aware-spec-kit-tasks` | **Date**: 2026-12-15 | **Spec**: [#156](spec.md)

## Summary

Make the task planner and analyzer reason about what the project checks
after **each** push, not just at the end of a story. Use a preset wrapper
to apply the rules before task generation while retaining the core template
and ledger update. Add the corresponding read-only check to every analyze
pass. Keep the task format and the implementer's existing limits.

## Technical Context

- **Language and framework**: Markdown command templates and YAML in the
  existing `agentic-sdd` preset. Use the repository-pinned Specify CLI
  (1.4.7); bump the preset from 1.3.1 to 1.4.0 for the new capability.
- **Storage and hosting**: Existing Git-tracked descriptions and gate
  ledger only. Local and cloud Copilot sessions use the skills generated
  on GitHub-hosted Linux runners by Spec Kit sync. No service or new state.
- **Testing**: Python 3 standard-library `unittest` prompt contract and
  compatibility cases plus the [scenario matrix](quickstart.md). Use
  `git diff --check` for whitespace. CI runs `python3 -m unittest discover
  -s tooling/tests -v`, `python3 tooling/ci/check_action_pins.py`, ShellCheck,
  PSScriptAnalyzer, actionlint and `gh aw compile --validate --no-check-update`.
  Only the harness tests apply to these prompts. Project checks is a
  placeholder here, not an instruction to run its sample commands.
- **Scope and cost**: Follow only relevant paths and check entry points;
  no exhaustive search, execution of discovered checks, new gate or
  mandatory configuration. Reason about shared files and dependencies
  rather than enumerating all permutations.

## Constitution Check

Before research and after design: I and IV, a dedicated issue and feature
directory for this shared preset change. II and V, human clarification,
remediation and approval, separate review and human merge. III, add tests
before or with each prompt change; confirm they fail against the old prompt.
VI, no new dependencies or permission to execute project content. VII,
retain core composition and standard task text. No exceptions needed.

## Project Structure

### Documentation (this feature)

`specs/156-validator-aware-tasks/` holds the [spec](spec.md), this plan,
[research](research.md), [data model](data-model.md), [contract](contracts/task-checks.md),
[quickstart](quickstart.md), tasks, checklist, questions and ledger.

### Source Code (repository root)

- In `tooling/speckit/presets/agentic-sdd/`, switch the tasks entry in
  `preset.yml` from append to wrap, move `commands/speckit.tasks.append.md`
  to `commands/speckit.tasks.wrap.md` and retain the reset logic after
  `{CORE_TEMPLATE}`. Extend `commands/speckit.analyze.wrap.md` before the
  report and human decision. Keep the two skills usable independently.
- Test the source contract under `tooling/tests/` and check the generated
  skills after the branch push. Only Spec Kit sync writes generated files.
  Document each capability with its change in the preset README,
  `docs/process.md` and `CHANGELOG.md`.

## Alternatives

Appending planning instructions after the core completion report risks
committing the list before applying them. A new parser, command runner
or mandatory registry cannot infer project-specific semantics reliably
and would make adoption harder. Batching tasks or ignoring red CI defeats
per-push feedback. See [research](research.md).
