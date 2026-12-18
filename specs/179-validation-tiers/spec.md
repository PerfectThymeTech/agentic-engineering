# Feature Specification: Focus draft checks and require full validation at readiness

**Feature Branch**: `copilot/run-focused-draft-checks`

**Issue**: #179

**Created**: 2026-12-18

**Status**: Draft

**Input**: [Issue #179](https://github.com/PerfectThymeTech/agentic-engineering/issues/179).
Give authors faster feedback on isolated changes without lowering the bar for
merge. Reviewers need to know what actually ran and what remains outstanding.

## Clarifications

### Session 2026-12-18

[@marvinbuss's answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826263944)
to [P179a](https://github.com/PerfectThymeTech/agentic-engineering/blob/7fb3e32933db2ebfbeff95e7a517c3e30cc0404e/specs/179-validation-tiers/questions.md)
for specification `b0da223`:

- Q1 (FR-001/004/009, SC-001): Which checks may narrow? → A: Only Project checks. Keep Harness checks complete and Dependency review and SDD gates unchanged.
- Q2 (FR-005, SC-001/003): What should the template test? → A: Existing template behavior, with a mapped subset and a broader full suite.
- Q3 (FR-007/008, SC-004): What should reviewers see first? → A: Summarize tier, tested revision, coverage, evidence links and remaining work. Expand for individual checks.
- Q4 (FR-003/004/006, SC-003): What proves full validation started on a tracked cloud PR? → A: Verify the reserved dispatch receipt and actual jobs; avoid a competing ready-event run. [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826397456), [P179b](https://github.com/PerfectThymeTech/agentic-engineering/blob/09499012c238280c442483fa84737fb5574078eb/specs/179-validation-tiers/questions.md) for `7b08f8e`.

[@marvinbuss's analysis answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7826718770)
to [P179c](https://github.com/PerfectThymeTech/agentic-engineering/blob/5b9680d94662886e4c59f4d05a1fdfcdf31f22c7/specs/179-validation-tiers/questions.md)
for `a0941cb`:

- Q5 (I1, FR-003/004): Who validates an untracked PR ineligible for dispatch? → A: Check eligibility first. Use ordinary full validation at readiness when no reservation or uncertainty exists.
- Q6 (I2, FR-003/005/006): Can a partial retry count as final? → A: No. A project retry runs the full project suite, but final success requires **Re-run all jobs**.
- Q7 (U1, FR-004–006): Which ready result does each queue build verify? → A: Its named entry's. Every build must pass full validation on its own group revision.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Get targeted draft feedback (Priority: P1)

As an adopter, I want an isolated change checked promptly and any uncertainty
to restore the full set of checks.

**Why this priority**: A shorter run is useful only if it covers the change.

**Independent Test**: Run a mapped draft, then repeat with one extra shared
file and again without a mapping. Compare actual work with the full run.

**Acceptance Scenarios**:

1. **Given** an isolated mapped draft change, **When** checks run, **Then**
   Project checks run the mapped tests of shipped template behavior. The
   other required checks run unchanged. Failures are visible, and even
   success leaves deferred project tests listed as required at readiness.
2. **Given** the same draft plus a shared dependency, unknown path or policy
   edit, **When** checks run, **Then** all applicable checks run instead.
3. **Given** missing mapping or incomplete change information, **When** a PR
   asks to run a particular command, **Then** the full set runs without using
   that text to choose or execute work.

---

### User Story 2 - Require fresh validation before merge (Priority: P1)

As a maintainer, I need a ready PR and each queue candidate to earn their
own full validation, even when the author hasn't pushed another commit.

**Why this priority**: A passing draft can omit checks or test a different tree.

**Independent Test**: Mark a passing draft ready at the same head, fail a
previously deferred check, then rerun and test a distinct queue candidate.

**Acceptance Scenarios**:

1. **Given** passing draft checks, **When** a person or automation marks the
   PR ready, **Then** fresh full validation starts without a push and a failure
   prevents merge. Returning to draft and marking ready again repeats the rule.
2. **Given** a ready PR, **When** its head changes or a required check is
   rerun, **Then** draft shortcuts are unavailable. A late success from an
   older attempt cannot override the current result. Retrying just Project
   checks runs the full project suite but leaves a full rerun outstanding.
3. **Given** the same head, **When** the base or candidate merge changes or
   a queue run starts, **Then** prior results cannot satisfy validation for
   the new target. Each queue build verifies its named PR's fresh full
   ready result and tests its actual queued revision. Every build must pass.
4. **Given** a tracked cloud PR marked ready manually or automatically,
   **When** its reserved request has no verifiable receipt, **Then** even a
   passing run on the same head cannot confirm the start. Report the need
   for manual reconciliation without requesting another run.
5. **Given** a cloud PR that changes the CI workflow, **When** a person
   marks it ready and it is demonstrably untracked, unreserved and
   ineligible for dispatch, **Then** ordinary full validation runs once.

---

### User Story 3 - See what ran (Priority: P2)

As a reviewer or reviewing agent, I want to distinguish troubleshooting
evidence from required results without opening private logs.

**Why this priority**: A check name and a green result alone don't show coverage.

**Independent Test**: Compare the PR status for local, restored workspace,
head, candidate merge and queue results for the same change.

**Acceptance Scenarios**:

1. **Given** a local pass and cancelled remote check, **When** status is read,
   **Then** the summary identifies outstanding remote work without expanding
   it, and the check details show both origins and their distinct outcomes.
2. **Given** incomplete evidence, **When** status is refreshed, **Then** it
   identifies the gap rather than inferring success or exposing private data.

### Edge Cases

- A rename crosses the mapped boundary, a deletion affects a dependency, or
  a truncated list hides the last changed path: do not narrow validation.
- A draft run finishes after readiness. It cannot cancel, replace or satisfy
  the full run, even if both report the same head.
- Setup alone, a placeholder success or zero checks executed proves no
  coverage. A documented exemption differs from skipping required work.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Only a confirmed draft with a complete, nonempty change set
  covered by a trusted path-to-check mapping may run a focused subset.
  Include one representative mapping and execute all checks it selects.
  Narrow only the work within `Project checks`; keep `Harness checks`
  complete and `Dependency review` and `SDD gates` unchanged.
- **FR-002**: Use full validation for any unmapped path, shared dependency,
  changed policy or mapping, missing or ambiguous input, or empty selection.
  Include both sides of renames. Treat paths and issue or PR content as
  data only; never accept commands or policy overrides from them.
- **FR-003**: Run full applicable validation on opening or reopening ready,
  every transition to ready, each subsequent ready head change, required
  reruns, recovery dispatches, default-branch pushes and every merge group.
  A full draft fallback does not waive validation at readiness. A partial
  retry is diagnostic, not a required full rerun. If Project checks retry,
  run the full project suite. After a partial retry, require **Re-run all
  jobs** before final success; never borrow results from earlier attempts.
- **FR-004**: Preserve `Harness checks`, `Dependency review`, `Project checks`
  and `SDD gates`, their required purposes, branch protections, independent
  reviews and queue rules. Preserve mandatory pre-ready checks and the
  existing readiness handoff. Check dispatch eligibility before assigning
  ownership. Use ordinary full validation for a confirmed untracked,
  dispatch-ineligible PR with no reservation or uncertainty.
  For tracked cloud PRs use only the reserved
  dispatch at readiness, not a competing ready-event run. Confirm a start
  only after verifying the receipt's exact run, current attempt and actual
  jobs against FR-006. Never repeat an uncertain request or substitute
  another run. A verified start is not a pass. Report the queue's dependency review
  exemption without claiming a fresh scan.
- **FR-005**: Require successful execution of all applicable work for the
  current target before final checks can pass. Never count a placeholder,
  partial run, draft success or a status description as proof of completion.
  Before customization, `Project checks` must test existing template
  behavior: a mapped subset for focused drafts and the broader suite,
  including those tests, for full validation.
- **FR-006**: Bind results to the PR or queue target, head, actual tested
  tree and base, validation inputs and policy, readiness transition, run
  and attempt. Reject conflicting, incomplete or superseded evidence;
  never combine attempts to manufacture a complete result.
- **FR-007**: Summarize tier, tested revision, actual coverage, safe evidence
  links and remaining work in the existing PR status without expanding it.
  Expand for each check's tier, actual scope, environment, revision details,
  run and attempt, outcome, safe evidence link and outstanding work.
  Identify local, restored workspace, PR head,
  candidate merge and queue execution separately. Local and restored results
  guide follow-up only. Mark missing or inapplicable fields explicitly.
- **FR-008**: Distinguish pending, skipped, cancelled, unavailable, failed
  and successful checks. Identify stale evidence separately. Never publish
  secrets, raw command output or private logs.
- **FR-009**: Compare focused and full validation on the same isolated change
  and inputs. Report jobs actually executed, work within them and summed
  runner time per tier, excluding queue wait. Disclose missing timings and
  cancellations rather than treating them as free work.

### Key Entities

- **Validation target**: The change, its lifecycle stage, revision and inputs
  that determine required work.
- **Check evidence**: What a particular attempt actually tested for a target,
  where it ran, its result and how a reviewer can verify it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The isolated draft executes at least one but not all tests in
  the full project suite. Only project coverage differs. The paired
  comparison lists jobs and runner seconds for both tiers
  and the difference, without assuming savings.
- **SC-002**: Every uncertain or shared case in FR-002 selects full validation;
  no instruction in untrusted input changes the work performed.
- **SC-003**: Every required full run in FR-003 executes all applicable work.
  Zero partial, draft-only, stale, wrong-tree, superseded or empty results
  satisfy a final check. Each queue entry needs its own successful build.
  Each tracked readiness transition produces at most one request; neither
  a receipt alone nor an unrelated run proves a start.
- **SC-004**: For all five environments and all six outcomes, a reviewer can
  identify coverage and remaining work in the summary and verify individual
  results and evidence gaps in the expanded details.
  No private log content or secret appears in the examples.

## Assumptions

- Scope is the template CI and existing PR status (#155). Consumers own
  their jobs. Reuse the distinction between local and remote evidence (#154)
  and keep evidence compatible with #156, #182, #183 and #184.
- No general evidence cache, provider abstraction or replacement for #165
  recovery. The consumer sample in #179 is context, not a baseline or target.
