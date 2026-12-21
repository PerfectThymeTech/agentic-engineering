# Implementation Plan: Ready converged SDD bug drafts automatically

**Branch**: `copilot/fix-sdd-bug-draft-prs` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/260-ready-bug-drafts/spec.md`

## Summary

The triage sweep's readiness step accepts only closing issues labelled
`sdd:feature`. Bug-form issues carry `bug`, so converged cloud bug fixes
are skipped and the sweep returns without a word. The fix adds one shared
request-type rule (`sdd:feature` or `bug`, never with `assess:idea`) that
both `candidate()` and `sweep()` use. A converged draft whose closing issue
fails the rule then gets a new **Manual action required** handoff kind,
`issue`, through the existing trusted publication path (sweep summary, PR
status and tracking notice) instead of silence.

## Technical Context

**Language/Version**: Python 3.12 (standard library only, per the constitution's technology constraints)

**Primary Dependencies**: None new. Existing modules `tooling/ci/readiness.py`, `tooling/ci/readiness_github.py`, `tooling/ci/notify.py` and `tooling/ci/status_block.py`

**Storage**: N/A. The PR body's status block and the existing `sdd:ready-tracked` record hold the notice

**Testing**: `unittest` in `tooling/tests/test_readiness.py` (offline GitHub fixtures `DraftFixture` and `SweepFixture`)

**Lint/Format and CI commands**: No dedicated Python linter or formatter is configured for this change; use `git diff --check` locally. `Harness checks` in `.github/workflows/ci.yml` runs `python3 -m unittest discover -s tooling/tests -v` and `python3 tooling/ci/check_action_pins.py`, plus ShellCheck, PSScriptAnalyzer, actionlint and `gh aw compile --validate --no-check-update`, which this change doesn't touch. `Project checks` is a placeholder

**Target Platform**: GitHub Actions, the `SDD triage sweep` workflow on the default branch

**Project Type**: Repository automation scripts (CI tooling)

**Performance Goals**: No added API reads beyond the issue labels the sweep already reads

**Constraints**: No change to workflow permissions, tokens, trusted events, policy or merge controls (FR-007, SC-004). Publication keeps every existing trust check (default-branch checkout, same repository, status-region ownership)

**Scale/Scope**: Two decision sites, one new handoff reason, about six regression tests and two documentation passages

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
| --- | --- | --- |
| I. Specification before code | Pass | Clarified spec with FR-001 to FR-009 |
| II. Humans own intent and decisions | Pass | Eligibility rule, notice scope and wording came from human answers (P260-c1). Merging stays human |
| III. Test-first | Pass | The first task is a failing regression test that reproduces the silent skip |
| IV. One issue, one feature, one branch, one PR | Pass | Issue #260, `specs/260-ready-bug-drafts/`, PR #262. Restores FR-001 and FR-005 of `specs/182-promote-cloud-drafts` without editing that directory |
| V. Separation of duties | Pass | No self-review; readiness isn't approval |
| VI. Secure by default | Pass | No permission, token or trigger change. The `bug` label needs triage access to change after the form sets it. Idea assessments stay excluded |
| VII. Simplicity and traceability | Pass | One shared predicate and one manual reason; no new state, label or workflow |

Post-design re-check: still passes. The design adds no dependency, permission or new publication path.

## Project Structure

### Documentation (this feature)

```text
specs/260-ready-bug-drafts/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── readiness-eligibility.md
├── checklists/requirements.md
├── questions.md
├── gates.md
└── tasks.md             # /speckit-tasks output
```

### Source Code (repository root)

```text
tooling/ci/
├── readiness.py           # eligible_request(labels): shared request-type rule
├── readiness_github.py    # candidate() and sweep() use the rule; sweep publishes the `issue` handoff
└── notify.py              # MANUAL_REASONS["issue"]
tooling/tests/
└── test_readiness.py      # regression coverage (FR-008)
docs/
├── setup.md               # Cloud draft readiness: eligible issue types, new notice
└── process.md             # Automatic readiness paragraph and Manual action examples
```

**Structure Decision**: Change only the existing readiness tooling, its
tests and the two maintainer documents. `tooling/ci/` holds gate scripts,
so this PR's own draft gets the existing `scripts` manual handoff; a
maintainer readies it, as for any gate-script change.

## Complexity Tracking

No constitution violations.
