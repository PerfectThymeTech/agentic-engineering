# Implementation Plan: Checkpoint review pilot (temporary synthetic test)

**Branch**: `marvinbuss-checkpoint-review-pilot` | **Date**: 2026-12-23 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/280-checkpoint-review-pilot/spec.md`

## Summary

Add one Markdown document, `sample-catalog.md`, with three invented records
and a stated total. `quickstart.md` documents a check for each requirement.

## Technical Context

**Language/Version**: Markdown only; no code

**Primary Dependencies**: None

**Storage**: N/A

**Testing**: The documented checks in [quickstart.md](quickstart.md), which
use standard `grep` and `sed`. No test framework, linter or formatter applies,
because no executable content is added. CI's `Harness checks` job must stay
green.

**Target Platform**: Any Markdown viewer

**Project Type**: Documentation

**Performance Goals**: N/A

**Constraints**: Synthetic content only. No changes outside this directory, no
executable files and no workflow changes (issue #280).

**Scale/Scope**: One document with three records

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: issue #280 and this directory. |
| II. Humans own intent and decisions | Pass: implementation waits for approval in `gates.md`. |
| III. Test-first, verifiable acceptance | Pass: `quickstart.md` has a check for each requirement, and every check fails while the catalog doesn't exist. |
| IV. One issue, one feature, one branch, one pull request | Pass: only this directory changes. |
| V. Separation of duties | Pass: the repository's independent reviewers review the change. |
| VI. Secure by default | Pass: no secrets, dependencies or untrusted input. |
| VII. Simplicity and traceability | Pass: one document and one task. |

## Project Structure

```text
specs/280-checkpoint-review-pilot/
├── spec.md
├── plan.md
├── quickstart.md
├── tasks.md
├── gates.md
├── checklists/requirements.md
└── sample-catalog.md        # The deliverable, added by T001
```

**Structure Decision**: The deliverable stays in the feature directory, so the
test can be removed as a unit and changes nothing that the repository ships.

**Data model**: `sample-catalog.md` has a table with the columns `ID` and
`Name`, one row per record, followed by the line `Total records: 3`. A separate
`data-model.md`, `research.md` or `contracts/` isn't needed: there is one
two-column table, no open technical question and no interface.

## Rejected alternatives

| Alternative | Reason rejected |
| --- | --- |
| An automated test script | Issue #280 allows only a documentation-only example, and an executable test would add code to the harness. |
| A catalog under `docs/` | It would put test content in shared documentation. |
| A JSON data file | It isn't documentation, and it would be harder to read on the pull request. |
