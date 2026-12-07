# Feature Specification: Supply-chain checks

**Feature Branch**: `copilot/feature-supply-chain-checks`

**Created**: 2026-12-07

**Issue**: #38

**Status**: Clarified

**Input**: User description: "Issue #38: Supply-chain checks: required dependency review and PowerShell linting"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Block vulnerable dependencies (Priority: P1)

As a maintainer, when a pull request adds or updates a dependency with a known vulnerability of high severity or worse, I see a failing required check that names the dependency and the advisory.

**Why this priority**: A vulnerable dependency reaching the default branch unnoticed is the main risk.

**Independent Test**: Open a pull request that adds a dependency with a known high or critical advisory and confirm the "Dependency review" check fails and names both.

**Acceptance Scenarios**:

1. **Given** a pull request that adds a dependency with a known high or critical vulnerability, **When** its checks run, **Then** the required "Dependency review" check fails and its output names the package and the advisory.
2. **Given** a pull request without dependency changes, **When** its checks run, **Then** the "Dependency review" check passes quickly.

---

### User Story 2 - Keep the merge queue moving (Priority: P1)

As a maintainer, the merge queue keeps merging: the new required check reports a result for queued pull requests instead of waiting until the timeout.

**Why this priority**: A required check that never reports for queued commits stalls every merge.

**Independent Test**: Put a pull request in the merge queue and confirm "Dependency review" reports a result for the queued commit.

**Acceptance Scenarios**:

1. **Given** a pull request in the merge queue, **When** the queue builds it, **Then** the "Dependency review" check reports a result for the queued commit.

---

### User Story 3 - Lint PowerShell scripts (Priority: P2)

As a maintainer, when a pull request changes a PowerShell script so it has a lint error, CI fails and names the rule and the line.

**Why this priority**: Bash scripts are linted, PowerShell scripts are not.

**Independent Test**: Introduce a lint error in a PowerShell script and confirm CI fails naming the rule and location; confirm the current scripts pass.

**Acceptance Scenarios**:

1. **Given** the PowerShell scripts in the repository, **When** CI runs, **Then** errors fail CI with the rule name and location, and the current scripts pass.

### Edge Cases

- Generated PowerShell scripts under `.specify/` have upstream findings that cannot be fixed by editing the generated copies.
- A pull request that cannot be analyzed for dependencies (for example, a repository with the dependency graph disabled).
- A queued commit where the base and head comparison differs from a pull request's.

## Clarifications

### Session 2026-12-07

- Q: At which severity should "Dependency review" fail a pull request? → A: High and critical only; lower severities don't fail the check.
- Q: How should PSScriptAnalyzer treat the generated `.specify/` PowerShell scripts? → A: Exclude upstream-generated copies under `.specify/`; lint the repository-owned scripts (including the sources in `tooling/`).
- Q: Which PSScriptAnalyzer severities fail CI? → A: Errors fail CI; warnings are reported only.
- Q: What does "Dependency review" do on merge-queue events? → A: Same check name, the review is skipped for the queued commit and the check reports success, because the pull request was already reviewed.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A required check named "Dependency review" MUST fail a pull request that introduces or updates a dependency with a known vulnerability of high severity or worse, and its output MUST name the package and the advisory.
- **FR-002**: The "Dependency review" check MUST pass quickly for pull requests without dependency changes.
- **FR-003**: The "Dependency review" check MUST report a result for merge-queue commits.
- **FR-004**: The default-branch ruleset (`tooling/repo/rulesets/main.json`) MUST require the "Dependency review" check, and `tooling/repo/setup-repo.sh` MUST apply it.
- **FR-005**: CI MUST lint the repository's PowerShell scripts, fail on errors with the rule name and location, and the current scripts MUST pass.
- **FR-006**: Generated PowerShell scripts under `.specify/` MUST NOT be edited directly; findings in them MUST be handled through their sources in `tooling/speckit/` or without editing the copies.
- **FR-007**: Both checks MUST work for the merge queue and in a public repository without secrets, and every action MUST be pinned to a full commit SHA with a version comment.
- **FR-008**: The docs MUST describe both checks and how to handle a finding.
- **FR-009**: The "Dependency review" check MUST fail only for vulnerabilities of high or critical severity.
- **FR-010**: PowerShell linting MUST exclude the upstream-generated scripts under `.specify/`, cover the repository-owned scripts (including sources in `tooling/`), and fail CI only on error-severity findings (warnings are reported).
- **FR-011**: On merge-queue events the "Dependency review" check MUST report success under the same check name without re-running the review.

### Out of scope

License policies beyond the check's defaults, automatic fixes, and dependency update tooling.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of pull requests that add a high or critical known-vulnerable dependency fail the required check naming package and advisory.
- **SC-002**: The merge queue never waits for the "Dependency review" check until the timeout.
- **SC-003**: A seeded PowerShell lint error fails CI with rule name and location; all current scripts pass.

## Assumptions

- Dependabot already covers dependency updates.
- The repository is public, so no secrets are needed.
