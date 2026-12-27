# Feature Specification: Compare required ruleset checks

**Feature Branch**: `copilot/feature-detect-github-ruleset-differences`

**Issue**: #193

**Created**: 2026-12-16

**Status**: Draft

**Input**: Show maintainers whether GitHub rulesets require the checks in
their checkout. A successful run does not establish a requirement.

## Clarifications

### Session 2026-12-16

[Round 1 answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/196#issuecomment-7779906286)

- Q: How should mixed differences appear? → A: One terminal line per outcome, including the branch, checks, providers and guidance where relevant.
- Q: Which differences should cause exit 1? → A: Only missing coverage, including an unmet provider restriction.
- Q: What if the checkout declares no required checks? → A: An absent rule or empty list means the baseline is unknown; ask the maintainer to verify the checkout.

## User Scenarios & Testing

### User Story 1 - Find missing coverage (Priority: P1)

As a maintainer upgrading the template, I want to see which checks my
default branch requires before relying on them.

**Why this priority**: A green check can hide a gap in merge requirements.

**Independent Test**: Compare a four-check checkout with complete evidence
for three, four and zero required checks.

**Acceptance Scenarios**:

1. **Given** the checkout expects `SDD gates`, `Harness checks`, `Dependency review`
   and `Project checks`, **when** only the other three are required on `main`,
   **then** the report names only `Dependency review` as missing, even if it
   passed on a pull request (the #188 example).
2. **Given** a target whose default branch is `release/current`, **when**
   repository and inherited rules together require exactly those four checks
   with the expected providers, **then** the report confirms an exact match
   on `release/current`, regardless of rule names, order or duplicate entries.
3. **Given** the same checkout, **when** complete evidence establishes no
   required checks, **then** the report identifies all four as missing.

---

### User Story 2 - Distinguish uncertainty from absence (Priority: P1)

As a maintainer with limited access, I want to know what I must check
manually rather than mistake an unreadable policy for an empty one.

**Why this priority**: A false result could lead to unnecessary policy changes.

**Independent Test**: Compare a denied lookup and incomplete evidence with
the confirmed empty case above.

**Acceptance Scenarios**:

1. **Given** an unreadable checkout baseline or unknown default branch,
   **when** the maintainer requests the GitHub report, **then** it identifies
   the unavailable input and how to verify it without guessing a branch or policy.
2. **Given** denied access, a failed later page, malformed data or ambiguous
   provider evidence, **when** the report runs, **then** it explains the
   uncertainty without claiming a match or inferring absence from partial data.
3. **Given** the checkout has no required-check rule or declares an empty list,
   **when** the target requires zero or more checks, **then** the report says
   `UNKNOWN`, asks the maintainer to verify the checkout and reports neither
   a match nor differences.

---

### User Story 3 - Recognize additional policy (Priority: P2)

As a maintainer subject to organization rules, I want to distinguish
stronger requirements from gaps without being advised to weaken policy.

**Why this priority**: Additional checks may be intentional and can coexist
with missing coverage.

**Independent Test**: Add an inherited check and vary the allowed provider
for an otherwise identical check.

**Acceptance Scenarios**:

1. **Given** one expected check is missing, **when** an inherited rule also
   requires `Legal review`, **then** the report names the missing check and
   `Legal review` on separate lines for the same branch and exits 1.
2. **Given** any provider is acceptable locally, **when** the target requires
   a specific provider, **then** the report identifies the stricter restriction,
   not a missing check or exact match, and exits 0 if nothing else fails.
3. **Given** a specific provider is expected, **when** the target accepts
   any provider or requires a different one, **then** the report identifies
   the unmet restriction, shows both sides including any replacement, and exits 1.

### Edge Cases

- Rules unrelated to status checks do not count as required checks.
- Repeated names with distinct provider restrictions must not be collapsed
  into a single unrestricted check.
- Untrusted names must not create misleading terminal lines. A failed
  comparison must not suppress unrelated diagnostics.

## Requirements

### Functional Requirements

- **FR-001**: Only the opt-in GitHub preflight MUST compare the checked-out
  default-branch ruleset with the target repository's actual default branch.
  Offline and compile behavior MUST remain unchanged. No new credentials
  or dependencies may be required.
- **FR-002**: The comparison MUST include all active, applicable rulesets,
  including inherited rules, and MUST NOT use job names, results or ruleset
  names as evidence of enforcement.
- **FR-003**: With valid, complete evidence, the terminal report MUST distinguish
  an exact match, missing requirements and additional or stricter requirements.
  It MUST show both directions together and account for provider restrictions
  as well as check names.
- **FR-004**: The report MUST distinguish verified empty effective policy from
  unavailable, invalid, ambiguous or incomplete evidence. It MUST mark
  unsupported conclusions `UNKNOWN` and explain which input needs verification.
  An absent local check rule or empty local list MUST yield `UNKNOWN` with
  checkout guidance. A verified empty target with a valid, nonempty baseline
  MUST instead show every expected requirement as missing.
- **FR-005**: The report MUST use one line per outcome (exact match, missing,
  additional or stricter, unknown). Each line MUST name the target branch,
  affected checks and provider restrictions where known, give a concise reason and safe manual
  verification step for differences or uncertainty, and omit sensitive data
  and raw responses.
- **FR-006**: The preflight MUST remain read-only. It MUST NOT change settings,
  permissions, rules, checks or workflows, or introduce a new gate.
- **FR-007**: Setup and upgrade guidance MUST explain invocation, outcomes,
  exit behavior, limitations and manual verification. Focused offline tests
  MUST cover the scenarios above without live requests.
- **FR-008**: The report MUST preserve the existing exit convention: any
  `FAILED` finding yields 1, otherwise 0, with 2 for invalid arguments.
  Only confirmed missing coverage (including unmet provider restrictions)
  MUST count as `FAILED` for this comparison. Exact matches, additional
  or stricter requirements and `UNKNOWN` MUST NOT cause failure or clear
  failures from other checks.

### Key Entities

- **Expected requirement**: A check named in the checkout's default-branch
  ruleset, with an optional restriction on who can report it.
- **Effective requirement**: A check and provider restriction required by
  active rules applying to the target's default branch at the time of the report.

## Success Criteria

### Measurable Outcomes

- **SC-001**: In one report a maintainer can identify every missing and
  additional requirement exactly once, including the single gap in #188.
- **SC-002**: No provider mismatch or incomplete comparison is reported as
  an exact match. Every unverifiable case offers a manual next step.
- **SC-003**: Comparing policies changes zero local or remote settings,
  discloses no sensitive values, and adds zero network requests without opt-in.
- **SC-004**: Following the guidance, a maintainer can predict the exit status
  for each outcome alone and alongside an unrelated failure.

## Assumptions

- The checkout expresses the maintainer's intended policy; the #188 snapshot
  is an example, not a permanent list or a request to repair this repository.
- Only ruleset check requirements are compared, not classic branch protection,
  bypass rights, other rule dimensions or whether a particular change can merge.
