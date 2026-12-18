# Feature Specification: Focus intermediate convergence on changes

**Feature Branch**: `copilot/feature-focus-intermediate-convergence`

**Issue**: #183

**Created**: 2026-12-18

**Status**: Draft

**Input**: [Issue #183](https://github.com/PerfectThymeTech/agentic-engineering/issues/183):
reduce repeated checks after a narrow fix without weakening final verification.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Recheck a narrow fix (Priority: P1)

As an implementer, I want to see which obligations my fix could affect
and check those first without repeating unrelated work.

**Why this priority**: Narrow repairs offer the clearest opportunity to save work.

**Independent Test**: Compare the same sequence of local corrections with full
checks every time and with focused intermediate checks. Include both a
previously passing dependent and an unrelated obligation.

**Acceptance Scenarios**:

1. **Given** an approved, implemented feature, **When** convergence starts,
   **Then** the first report accounts for every obligation, input and gap.
2. **Given** a local fix, **When** the next comparison runs, **Then** it
   rechecks open findings, changed behavior, dependents, affected tests and
   regression risks, but skips the unrelated obligation.
3. **Given** a fix is reverted, **When** its obligation is rechecked, **Then**
   the same gap blocks completion under its existing task ID, even if checked.

---

### User Story 2 - Catch a missed regression (Priority: P1)

As a maintainer, I need proof that the whole final feature works, including
parts that appeared unrelated to the last repair.

**Why this priority**: An incorrect impact prediction must not hide a defect.

**Independent Test**: Introduce a regression outside the predicted impact of
a fix. Let every targeted check pass, then repeat after repairing the regression.

**Acceptance Scenarios**:

1. **Given** a clean focused result, **When** the whole-feature comparison
   exposes the regression, **Then** convergence stays open and the report
   identifies the missed obligation and repair needed.
2. **Given** no known gaps, **When** any applicable test or linter fails or
   lacks a current result, **Then** the feature cannot be declared converged.
3. **Given** the repaired final inputs, **When** every obligation is satisfied,
   all tasks are complete and all applicable checks pass on those inputs,
   **Then** the result is `Converged` without adding an empty phase.

---

### User Story 3 - Resume with trustworthy coverage (Priority: P2)

As a returning maintainer, I want to distinguish current checks from earlier
context and understand why the next pass narrowed, expanded or stopped.

**Why this priority**: A restart must not hide gaps or reset the safety limit.

**Independent Test**: Resume after a bookkeeping update, a shared dependency
change and loss of the original comparison evidence, separately.

**Acceptance Scenarios**:

1. **Given** only a verified ledger progress update, **When** work resumes,
   **Then** that update alone requires no full recheck and supplies no new proof.
2. **Given** a shared dependency changes, **When** its consumers are traced,
   **Then** all affected obligations and tests are included; if the reach is
   broad or uncertain, the report explains the full comparison.
3. **Given** no verifiable baseline, **When** work resumes, **Then** a full
   comparison replaces guesswork. If approval itself cannot be verified,
   work stops for human review instead.

### Edge Cases

- A changed acceptance limit mixed into a formatting edit is material drift.
- A passing attempt on a different tree, or one superseded by a cancelled
  attempt, cannot fill a gap in final evidence.
- A pause after focused checks leaves final verification outstanding. A fifth
  unsuccessful pass still requires human direction even without a new task.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Convergence MUST require explicit approval and completed
  implementation. Start with a full comparison of the actual implementation
  and tests against requirements, acceptance and success criteria, plan
  decisions, every original and follow-up task regardless of checkbox, and
  applicable constitutional rules. Record exact inputs, coverage and open gaps.
- **FR-002**: Intermediate passes MUST default to checking all unresolved
  findings, changes since the last verified comparison, directly and indirectly
  affected obligations, relevant tests and likely regressions. Explain the
  connections and account for intervening changes across sessions, including
  reversions. Earlier results are context only.
- **FR-003**: A missing or unverifiable baseline, broad change or uncertain
  impact MUST trigger a full pass. Only proven bookkeeping with no effect on
  obligations, behavior or checks may be disregarded when selecting coverage.
  It cannot cancel outstanding checks or the final pass.
- **FR-004**: The existing report MUST identify pass type and reason, compared
  revisions and inputs, rechecked and omitted coverage, resolved and open gaps,
  task IDs and next action. Distinguish checks actually run from prior context,
  with scope, environment, head, tested tree/base, run and attempt where
  applicable, outcome, evidence reference and remaining work. Keep failed,
  skipped, cancelled, pending and unavailable results distinct.
- **FR-005**: Preserve task IDs, wording and order. Match recurring gaps by
  obligation and unmet outcome, not wording. A recurrence MUST return to repair
  without a duplicate task. Append only genuinely new in-scope gaps with fresh
  IDs and traceable expected outcomes. Record observations in ledger history,
  feature research or the pull request, never in the task list. Exclude secrets
  and private logs.
- **FR-006**: Compare intent against the authenticated approval, not just the
  preceding pass. Material drift or scope expansion MUST reopen affected human
  gates and invalidate prior approval before further implementation. Uncertain
  approval requires human review. Neither a task tick nor a genuine in-scope
  addition grants fresh approval or proves correctness.
- **FR-007**: Preserve budget checks before each pass, implementation session
  limits and lifetime and nonconverging pass counts across resumes. Skipped
  passes count toward neither. Stop after five nonconverging passes, including
  repeat gaps and failed final validation. Only explicit human direction can
  authorize another set; a pause or routine continuation cannot.
- **FR-008**: Partial coverage MUST never yield `Converged`. Require a clean
  whole-feature comparison on the final inputs, every task complete and all
  applicable tests and linters passing on those inputs. Recheck after relevant
  changes. Report failures as gaps and incomplete evidence as outstanding,
  never as a pass. Preserve independent review, required CI, queue checks and
  manual merge.

### Key Entities

- **Obligation**: A traceable expectation and the behavior and checks that
  depend on it.
- **Pass**: One comparison with identified inputs, coverage, evidence and
  remaining work. The first full comparison establishes the baseline.
- **Gap**: An unmet outcome linked to its obligation and repair task, even
  when the same shortfall returns.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On identical localized repairs, count obligation checks per pass
  and in total against the full-every-time sequence. Intermediate checks repeat
  strictly fewer unaffected obligations, with no missed known dependents and
  identical whole-feature coverage at the start and finish.
- **SC-002**: Every shared-dependency consumer is covered or the comparison
  expands to full. In each resume scenario a maintainer can identify what was
  rechecked, why, what remains and the next action from the report alone.
- **SC-003**: Reverting either an original or follow-up repair blocks completion
  with zero duplicate IDs or tasks. Five unsuccessful passes split across
  sessions stop before a sixth without human direction.
- **SC-004**: A regression outside the predicted impact set is caught before
  convergence despite green focused checks. No incomplete, stale or failing
  final result qualifies; the clean repaired case covers 100% of obligations
  and applicable tests and linters.

## Assumptions

- Scope is implementation-side convergence using the existing ledger and
  evidence. No opt-in mode, stored model judgments or new review workflow.
- Evidence follows #179, approval boundaries follow #178 and destinations
  follow #160. No unmerged capability is assumed.
- Counts measure repeated work on comparable cases, not elapsed time or
  savings inferred from the example 44-task feature.
