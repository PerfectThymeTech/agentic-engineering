# Implementation Plan: Compact SDD status table

**Branch**: `marvinbuss-compact-sdd-status-table` | **Date**: 2026-12-16 | **Spec**: [#186](spec.md)

**Input**: [Confirmed mobile layout](spec.md#clarifications)

## Summary

Replace only the four bullets returned by `feature_summary` with the
[Field/Status table](contracts/status-summary.md). Keep the existing value
selection, including review links, continuation commands and fallbacks.
Both new proposals and updates already use this function. No workflow or
template edit is needed.

## Technical Context

- **Language and dependencies**: Python 3 standard library in the existing
  CLI, without a framework. GitHub renders the Markdown; adding a runtime
  renderer would not control the layout on GitHub.
- **Storage and hosting**: The ledger and PR description remain the only
  sources of state. GitHub-hosted Linux runners and developer checkouts
  already run the CLI. No new requests, permissions, services or storage.
- **Tests and lint**: Use `unittest` and `git diff --check` as in the
  [quickstart](quickstart.md). The relevant CI harness command is
  `python3 -m unittest discover -s tooling/tests -v`; CI also runs
  `python3 tooling/ci/check_action_pins.py`, ShellCheck, PSScriptAnalyzer,
  actionlint and `gh aw compile --validate --no-check-update` for shared
  assets. No Python formatter or new CI tool is needed.
- **Scale and constraints**: One header and four rows per SDD description,
  linear work in the text length, no new API calls. Check wrapping at 320
  CSS pixels and desktop width in a browser, not by counting characters.

## Constitution Check

Before research and after design: no exceptions required.

- **I, II**: #186 and the confirmed Q1 define presentation only. Wait for
  a clean analysis and separate human approval before changing behavior.
- **III**: Write regression tests before the renderer change. Verify the
  rendered output, then require convergence and green CI.
- **IV, V**: Keep this dedicated PR isolated from #172 and other features.
  Independent reviewers assess it; a maintainer decides whether to merge.
- **VI, VII**: Test malformed cells, preserve ownership checks and keep
  inputs local or synthetic. Use traceable commits and the existing CLI.

## Project Structure

### Documentation (this feature)

`specs/186-compact-sdd-status-table/` contains the spec, checklist, gate
ledger, questions and this plan. [Research](research.md) explains the
decisions; the [data model](data-model.md), [contract](contracts/status-summary.md)
and [quickstart](quickstart.md) define what `tasks.md` must cover.

### Source Code (repository root)

| File | Planned change |
| --- | --- |
| `tooling/tests/test_pr_state.py` | Adapt bullet assertions, exercise creation, cell boundaries and repeated refresh through `StatusBlockTest`. |
| `tooling/ci/status_block.py` | Format the existing four values in `feature_summary`; keep `render`'s blank lines, evidence and collapsed ledger intact. |
| `docs/process.md` | Replace the mobile "first four lines" guidance in section 3 with the four rows and how to open Gate details. |

**Structure decision**: Keep the formatter at the shared output boundary.
Separate agent and workflow formatters would drift. A static template would
be overwritten on refresh. Expanding the ledger would hide the next action
among gate rows. Raw HTML or CSS cannot guarantee GitHub's mobile layout.
Escaping the entire block would break intentional links and commands.
