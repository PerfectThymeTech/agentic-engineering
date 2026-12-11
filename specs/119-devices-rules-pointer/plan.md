# Implementation Plan: Point to the agents' rules in the devices guide

**Branch**: `119-devices-rules-pointer` | **Date**: 2026-12-11 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/119-devices-rules-pointer/spec.md`

## Summary

Add one sentence at the end of the introduction in `docs/devices.md` linking to the SDD agents' rules section in `.github/copilot-instructions.md`. Keep the documentation implementation limited to that one link sentence; the remaining changes in this branch are this feature's required planning artifacts.

## Technical Context

**Language/Version**: Markdown; no language runtime required for the documentation change.

**Primary Dependencies**: None.

**Storage**: None.

**Testing**: GitHub Actions CI and SDD gates; directly verify the one relative link resolves to the intended heading and appears exactly once. No Markdown linter or documentation-link checker is configured in CI.

**Target Platform**: GitHub-rendered Markdown.

**Project Type**: Documentation-only change in a repository process template.

**Performance Goals**: Not applicable; one static link.

**Constraints**: Preserve the issue's acceptance boundary: the only implementation change outside this feature's planning artifacts is one sentence in `docs/devices.md`. The destination is the rules section in `.github/copilot-instructions.md`, as answered in clarification round 2.

**Scale/Scope**: One sentence and one relative link.

## Constitution Check

- **Specification Before Code**: Pass. The behavior and link location are specified and clarified before implementation.
- **Humans Own Intent and Decisions**: Pass for planning. Clarify answers are recorded; analyze findings and implementation approval remain human decisions.
- **Test-First, Verifiable Acceptance**: Pass with a static-document check: verify exactly one relative link to the intended heading and that its repository-relative target exists.
- **One Issue, One Feature, One Branch, One Pull Request**: Pass. All planning artifacts remain in `specs/119-devices-rules-pointer/`; the sole delivered documentation change is in `docs/devices.md`.
- **Separation of Duties**: Pass. CI and separate reviewers validate the completed pull request.
- **Secure by Default**: Pass. No executable code, dependencies, or secrets are introduced.
- **Simplicity and Traceability**: Pass. A relative Markdown link is the smallest change and the work is tracked in issue-linked tasks and commits.

**Post-design check**: All gates remain satisfied. No technology stack, storage, or hosting services are introduced by this documentation-only feature.

## Research

See [research.md](research.md). Repository inspection confirmed the destination heading exists and CI does not configure a Markdown or link checker.

## Design and Contracts

- Data model: [data-model.md](data-model.md)
- Reader-facing link contract: [contracts/device-guide-link.md](contracts/device-guide-link.md)
- Validation steps: [quickstart.md](quickstart.md)

## Project Structure

### Documentation (this feature)

```text
specs/119-devices-rules-pointer/
├── contracts/
│   └── device-guide-link.md
├── data-model.md
├── gates.md
├── plan.md
├── questions.md
├── quickstart.md
├── research.md
├── spec.md
└── tasks.md
```

### Source Code (repository root)

```text
docs/
└── devices.md   # Add the single introductory pointer sentence
```

**Structure Decision**: Documentation only. Do not add code, tests, dependencies, or changes outside the feature directory other than the specified sentence in `docs/devices.md`.

## Complexity Tracking

No constitution violations or additional complexity.
