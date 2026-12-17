# Specification Quality Checklist: Identify the SDD gates run started by triage

**Purpose**: Validate the scope and acceptance criteria before planning.
**Created**: 2026-12-17
**Feature**: [Specification](../spec.md)

## Content Quality

- [x] Describes outcomes rather than implementation details
- [x] Focused on maintainer needs
- [x] Written for non-technical stakeholders
- [x] All mandatory sections completed

## Requirement Completeness

- [x] No unresolved template markers
- [x] Requirements are testable and unambiguous
- [x] Success criteria are measurable
- [x] Success criteria are independent of implementation choices
- [x] Acceptance scenarios cover identification and recovery
- [x] Edge cases are identified
- [x] Scope is clearly bounded
- [x] Dependencies and assumptions identified

## Feature Readiness

- [x] Functional requirements map to acceptance scenarios or measurable outcomes
- [x] User scenarios cover primary flows
- [x] Success criteria define verifiable outcomes
- [x] No implementation design prescribed

## Notes

Before planning, clarify whether FR-001's “triage lock” also covers the
finish dispatch and whether triage may start when FR-004 reports an
unresolved lock run. These are decisions about behavior, not test results.
