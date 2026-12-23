# Feature Specification: Checkpoint review pilot (temporary synthetic test)

**Feature Branch**: `marvinbuss-checkpoint-review-pilot`

**Created**: 2026-12-23

**Status**: Draft

**Issue**: #280

**Input**: Issue #280, "Validate checkpoint reviews on an isolated test branch"

> **Temporary synthetic test.** This directory exists only to exercise the
> review flow on the `checkpoint-validation` branch. It isn't a product
> feature, contains no real data, and must not be merged.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Read a synthetic sample catalog (Priority: P3)

A maintainer running the pilot needs a small, harmless document whose
correctness is easy to check, so that reviewers have real content to review
without touching anything the repository ships.

**Why this priority**: The issue is P3 (temporary validation only). This is
the only story.

**Independent Test**: Open the catalog and compare its records and stated
total with the requirements below.

**Acceptance Scenarios**:

1. **Given** the catalog, **When** a maintainer counts its records, **Then**
   there are exactly three: SYN-001, SYN-002 and SYN-003.
2. **Given** the catalog, **When** a maintainer compares the stated total with
   the records listed, **Then** both are three.
3. **Given** the catalog, **When** a maintainer opens it, **Then** the first
   paragraph says that it is synthetic test data.

### Edge Cases

- If the stated total and the listed records differ, the catalog is wrong and
  must be corrected to the three records that FR-001 names.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The catalog MUST list exactly three records, with the
  identifiers SYN-001, SYN-002 and SYN-003, each with a name.
- **FR-002**: The catalog MUST state a total that equals the number of records
  it lists.
- **FR-003**: The catalog MUST say in its first paragraph that its content is
  synthetic test data.

### Key Entities

- **Sample record**: An invented entry with a unique identifier and a name.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer can confirm all three requirements in under one
  minute using the documented checks.

## Assumptions

- The four acceptance criteria in issue #280 describe how the repository's
  review automation behaves once this pull request is ready. They can't be
  met by content in this directory, so they aren't requirements here. The
  pilot measures them separately and reports the results to the maintainer,
  including any blocked or inconclusive result.
- The record identifiers and names are arbitrary and carry no meaning.
- Merging, rollout, workflow changes and changes to `main` are out of scope,
  as the issue states.
