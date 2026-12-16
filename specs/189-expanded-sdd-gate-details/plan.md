# Implementation Plan: Expanded SDD gate details

**Branch**: `marvinbuss-expanded-sdd-gate-details` | **Date**: 2026-12-16 | **Spec**: [#189](spec.md)

**Input**: [Confirmed layout](spec.md#clarifications)

## Summary

In `status_block.render`, move the existing SDD-only Gate details section
from the end of the block to directly after `feature_summary` and use
`<details open>`. Preserve the complete ledger inside it and leave evidence,
artifact links, actual questions and legacy advice outside it. Both initial
generation and automatic refresh already call this renderer.

## Technical Context

- **Language and framework**: Keep the Python 3 standard-library CLI and
  GitHub Markdown. No framework, dependency, script on the page or custom
  styles are needed for GitHub's native disclosure.
- **Storage and hosting**: Existing feature files and the PR body suffice.
  The CLI runs locally and on GitHub-hosted Linux runners. Toggle state is
  local to the rendered page; no new API requests, permissions or storage.
- **Tests and lint**: Use `unittest` and `git diff --check` per the
  [quickstart](quickstart.md). CI runs `python3 -m unittest discover -s tooling/tests -v`
  and `python3 tooling/ci/check_action_pins.py`, plus ShellCheck,
  PSScriptAnalyzer, actionlint and `gh aw compile --validate --no-check-update`
  for harness assets. No separate Python formatter is configured by CI.
- **Scope and performance**: One existing block per eligible SDD description,
  linear in output length. No migration or new workflow. Validate rendered
  output at 320 and 1280 CSS pixels, including toggling and repeat refresh.

## Constitution Check

Before research and after design: no exceptions.

- **I-II**: #189 and Q1 define the layout. A clean analysis and human
  implementation approval must precede test or production changes.
- **III**: Establish failing regression coverage first, then verify both
  rendering paths, the browser behavior and convergence. CI must pass.
- **IV-V**: Isolate this tooling change and its own feature artifacts.
  No prior specs, assessment work, release assets or unrelated PR changes.
  Independent reviewers assess the result and a human decides on merge.
- **VI-VII**: Keep the same input handling, ownership checks, permissions
  and escaping. Retain hostile-input coverage and use scoped commits.

## Project Structure

### Documentation (this feature)

The [research](research.md), [data model](data-model.md),
[presentation contract](contracts/gate-details.md) and
[quickstart](quickstart.md) live beside the spec, checklist, questions,
ledger and task list in `specs/189-expanded-sdd-gate-details/`.

### Source Code (repository root)

| Path | Planned work |
| --- | --- |
| `tooling/tests/test_pr_state.py` | Extend `StatusBlockTest` for proposals, mobile order, full contents and repeat refresh of older descriptions. |
| `tooling/ci/status_block.py` | Move and open the disclosure in `render` only for SDD. Keep the legacy advisory after the supporting information. |
| `docs/process.md` | Correct section 3 to explain the default view, toggle and location of links and questions. |

**Structure decision**: One renderer keeps both paths consistent. A fixed
heading removes the requested toggle; an attribute-only change leaves the
wrong order. Do not duplicate the ledger or add a workflow formatter: both
can drift and omit optional rows. Manual PR edits do not survive refresh.
Source-only checks cannot verify wrapping; a new rendering stack or custom
CSS would not represent GitHub's actual display.
