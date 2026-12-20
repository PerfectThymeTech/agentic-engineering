# Feature Specification: Advisory draft classification and validation measurement

**Feature Branch**: `copilot/run-focused-draft-checks`

**Issue**: #179

**Created**: 2026-12-18

**Status**: Draft

**Input**: [Issue #179](https://github.com/PerfectThymeTech/agentic-engineering/issues/179)
as rescoped by [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884).
Classify draft changes as advice and measure actual validation; do not reduce
or replace required work.

## Current scope and acceptance

The advisory deliverable suggests a possible focus for a draft; it does not
execute an independent project suite or change what runs. It cannot skip work,
award a pass, authorize readiness or substitute for required checks. Keep
existing mandatory full validation, review, readiness, queue and evidence
requirements. Unknown, mixed, shared, policy-changing or incomplete scope
remains full coverage. Commands in untrusted text are never executed.

### User scenarios

1. A draft whose complete change is limited to the mapped path receives a clearly
   labelled suggestion and still runs all required checks. This path condition
   is not evidence of runtime isolation. A draft with mixed
   or uncertain changes receives full-coverage advice. Missing or invalid
   input never becomes a focused suggestion.
2. A maintainer can distinguish an advisory suggestion from actual check
   outcomes, required work and readiness. Ready transitions, later changes,
   reruns and queue entries retain their existing mandatory validation and
   review obligations; stale, skipped, missing or no-op evidence does not
   become a pass.
3. A maintainer can see how many real drafts are eligible, what actually ran,
   and which timing observations are unavailable. A hypothetical comparison
   is labelled as such and cannot establish a speedup.

### Functional requirements

- **A-FR-001**: Classify the complete change against a defined mapping only
  when its inputs and identity are sufficient. Unknown, mixed, shared,
  policy-changing, incomplete or ambiguous changes are full coverage.
  Initially map only `tooling/repo/actions_latency.py`; report zero eligible
  drafts honestly when no real draft meets that scope.
- **A-FR-002**: Present a suggestion as non-authoritative in the existing PR
  status. Preserve Q3's summary of tested revision, coverage, evidence and
  remaining work, with expandable check details. Advice must not select,
  suppress or replace required work, create a passing result, grant readiness
  or alter review, queue or protection behavior.
- **A-FR-003**: Preserve required validation and evidence on draft and ready
  transitions, material pushes, required reruns and each queue entry. Keep
  actual check outcome, coverage, environment, tested revision and tree,
  run and attempt, safe evidence and outstanding work distinguishable.
  Stale, failed, cancelled, skipped, unavailable and pending work must not
  be reported as a successful full check.
- **A-FR-004**: Measure actual eligibility and actual work rather than
  assuming a mapped file was changed alone. Report the observation period,
  population, eligible and ineligible counts, missing data and limitations.
  Use a bounded retrospective sample of real repository drafts; disclose
  zero eligible drafts or unavailable observations rather than waiting for
  future drafts or estimating eligibility.
- **A-FR-005**: Report elapsed time, queue delay and actual runner time as
  separate observations, with attempts, cancellations and missing timings
  explicit. A savings or speedup claim requires comparable measured runs;
  hypothetical or simulated savings must be labelled and never substituted
  for observed results.
- **A-FR-006**: Exclude experimental independent execution, installation and
  activation from this deliverable. Plan their separation from the branch
  before delivery. Any later independent execution requires demonstrated
  benefit, a supported isolation boundary and trusted source, and base
  prerequisites, all independently reviewed, as well as fresh approval.
  Preserve the previous boundary and Project-observation decisions for that
  later work; this rescope is not an isolation approval.

### Acceptance criteria

-   Every sole-mapped regular-file, deletion, symlink, mode-change, mixed, unknown,
  missing-input and policy-change fixture
  receives the correct advisory classification; required checks run
  unchanged in every case.
- Across readiness, push, retry and queue fixtures, advice cannot create
  successful or fresh evidence or bypass mandatory work and review. A queue
  suffix remains opaque; PR and group identities are independently checked.
- Actual eligible-draft counts and observed elapsed, queue and runner times
  are reported separately for a bounded retrospective sample of real
  repository drafts, including zero eligible drafts and unavailable
  observations. No speedup is claimed without comparable measured runs.
- The advisory deliverable contains no independent execution or activation;
  the separation plan accounts for existing experimental changes without
  installing trusted base controls or changing permissions.

### Entities and assumptions

A **classification** identifies the draft and the reason for advice; it is
not check evidence. A **measurement** identifies its population, target,
attempt, observed work and timing availability. Consumers continue to own
their project checks. The consumer sample in the issue is context, not a
baseline or evidence of savings.

## Historical design and decisions

The following clarifications and the former specification are preserved as
history, not current authority to implement focused execution. The Q21
rescope supersedes the former focus-execution scope and Q19 implementation
approval; it does not dismiss the prior findings or authorize isolation,
installation or activation. Applicable protections and earlier decisions
remain constraints unless the human explicitly changes them.

## Clarifications

### Session 2026-12-20

[@marvinbuss's answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7896458159)
to [P179f](https://github.com/PerfectThymeTech/agentic-engineering/blob/8fe1bb20f4e439e425db68bce54299698d57a626/specs/179-validation-tiers/questions.md):

- Q25 (task/model traceability): Cite the exact applicable
  `Draft classification`, `Retrospective sample`, and
  `Attempt timing observation` fields in T027 and T029; record the
  collection timestamp and each candidate's inclusion or exclusion reason.
- Q24 (classification terminology): Describe a complete change limited to
  the mapped path, and state that this is not isolation evidence.
- Q26 (final CI verification): T031 requires the existing Harness and Project
  check outcomes to pass on the final head.
- Q27 (delivery size): Keep one PR with bounded phase checkpoints (Option B),
  not a split or trimmed scope.
- Related maintainer decisions: focused advice requires trusted change status
  and old/new file modes for one regular-file content modification with
  unchanged permissions; deletion, symlink replacement, mode changes,
  unknown metadata, and mixed changes receive no focused suggestion.
- Retry queue delay uses the original run's creation time for attempt 1 only;
  retry delay remains unavailable unless an attempt-specific origin is
  independently verified.
- T028 remains limited to advisory status text. Restore and test the read-only
  coverage summary and expandable check details in a separate T032 after T026.

[@marvinbuss's answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891539513)
to [P179e](https://github.com/PerfectThymeTech/agentic-engineering/blob/09cfa419ce6a5262f3c59e6764237e890bcacda5/specs/179-validation-tiers/questions.md):

- Q22 (A-FR-001): Which paths should the initial advisory mapping cover? → A: Retain only the existing latency path, reporting zero eligible drafts when applicable.
- Q23 (A-FR-004/005): Which real drafts should the initial performance evaluation cover? → A: A bounded retrospective sample of real repository drafts, reporting zero and missing data honestly.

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

[@marvinbuss's review decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7837625268)
on `0140820` refine these obligations, not the prior implementation approval:

- [E4974826919](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4974826919) (FR-004/005): When does Q7's extra ready-proof check apply? → Option 2: stage installation and upgrades under existing protections, then enforce only from a trusted base.
- [E4974827019](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4974827019) (FR-007/008): What survives a failed run? → Option 1: independently verified suite outcomes, never a partial pass for the whole check.
- [E4974914217](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4974914217) (FR-004): When may native readiness claim required work? → Option 1: only after successful explicit native selection, for both naming and execution.
- [E4975040217](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4975040217) (FR-005/006): Who confirms the project result? → Option 1: a fresh trusted job isolated from the tests.
- [E4975131729](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4975131729) (FR-003/006): Which event defines freshness? → Option 1: the latest unique lifecycle event, including a same-second reopen.

After [Q10](https://github.com/PerfectThymeTech/agentic-engineering/blob/c987730c1f8b4e195772fd989cca59bb4cd12ff1/specs/179-validation-tiers/questions.md)
and independent review, @marvinbuss clarified the remaining work:

- [E4976519737](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4976519737) (Q10, FR-005/006): Who establishes completion? → [Trusted, isolated drivers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7841258837) own every Project assertion and verdict for both suites. Separate confirmation verifies that exact execution; job success alone is insufficient.
- [E4976373619](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4976373619) (FR-004): What must match during an upgrade? → [Option 1](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7840494473): require the same mandatory behavior, not identical wording. Keep source verification for the producer that supplies proof.
- [Q12](https://github.com/PerfectThymeTech/agentic-engineering/blob/b738d2eb37d41f7b148d4422b471f0f94a087eb6/specs/179-validation-tiers/questions.md) (FR-005/006, SC-003): Which internal assertions belong only to Harness? → [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7845429240) limited Q10's independent proof requirement to exclude only the reader's private-state privacy check and the mocked file-open non-call, across all their variants. Both remain mandatory in Harness.
- [Q14](https://github.com/PerfectThymeTech/agentic-engineering/blob/3d44d99bbd7d635c846800c3153e0fdf65530bb4/specs/179-validation-tiers/questions.md) (FR-005/006, SC-003): What about rate-limit gaps retained before publication? → [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7846474555) added only the two retained permission and actions gap memberships to Q12. Published gaps, return values and driver-observed interactions still need independent proof.

[@marvinbuss's answers](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7847588819)
to [Q16 and Q17](https://github.com/PerfectThymeTech/agentic-engineering/blob/83fdf1fb33cd74006c4ed838010925793520a198/specs/179-validation-tiers/questions.md):

- Q16 ([E4980382309](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4980382309), FR-005): Who verifies the original live input remains unchanged? → A: Only Harness checks absence of the new origin field on the caller's first event. Project still verifies all observable supplement behavior.
- Q17 ([E4980382403](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4980382403), FR-003/006/007): Does the end of the queue ref identify the PR head? → A: No. Treat it as opaque and verify the PR and queue revisions separately in execution and status.
- [P179d Q18](https://github.com/PerfectThymeTech/agentic-engineering/blob/ecf5192174fbffa887ca7fc1e310b814e53dd44d/specs/179-validation-tiers/questions.md) (O1, FR-005/006, SC-003): What proves an indirect observation? → [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7848561494): Harness keeps exact in-memory checks. Project independently verifies the corresponding observable behavior for every expectation outside the five named exceptions. A missing counterpart blocks success.

> The following user scenarios, execution requirements and success criteria
> are retained as history from the superseded execution scope. The current
> requirements are A-FR-001–006 and the acceptance criteria above; this
> historical material does not authorize independent execution, installation
> or activation.

## Former user scenarios and requirements (superseded scope)

### User Story 1 - Get targeted draft feedback (Priority: P1)

As an adopter, I want an isolated change checked promptly and any uncertainty
to restore the full set of checks.

**Why this priority**: A shorter run is useful only if it covers the change.

**Independent Test**: Run a mapped draft, then repeat with one extra shared
file and again without a mapping. Compare actual work with the full run.

**Acceptance Scenarios**:

1. **Given** an isolated mapped draft change after activation, **When** checks run, **Then**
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
   the new target. Each queue build tests its actual queued revision and,
   once enforcement is active, verifies its named PR's fresh full ready
   result. Every build must pass.
4. **Given** a tracked cloud PR marked ready manually or automatically,
   **When** its reserved request has no verifiable receipt, **Then** even a
   passing run on the same head cannot confirm the start. Report the need
   for manual reconciliation without requesting another run.
5. **Given** a cloud PR that changes the CI workflow, **When** a person
   marks it ready and it is demonstrably untracked, unreserved and
   ineligible for dispatch, **Then** ordinary full validation runs once.
6. **Given** a first installation or upgrade, **When** the proposed checks
   are not yet trusted on the base, **Then** all existing protections and
   full validation remain mandatory. The change cannot certify itself.
   After activation, missing or changed proof blocks rather than reverting
   to installation mode.
7. **Given** a failed or empty ownership decision, **When** readiness is
   processed, **Then** no native work runs or bears a required name, even
   as a skipped check. The routing problem remains visible.
8. **Given** tests that modify their own environment, **When** they finish,
   **Then** they cannot change the independent decision or make missing,
   failed or mismatched work pass `Project checks`.
9. **Given** a ready PR reopened at the same head in the same second,
   **When** only the previous run is visible, **Then** status and the queue
   reject it. Fresh full work bound to the reopen can qualify even at that
   timestamp.
10. **Given** a change that claims success without doing the work,
    **When** execution ends successfully but even one required Project assertion
    lacks an independent verdict, **Then** the suite earns no passing
    coverage and `Project checks` cannot pass.
11. **Given** a staged upgrade of one validation path, **When** mandatory
    behavior is preserved and an eligible unchanged path supplies trusted
    proof, **Then** a compatible difference alone does not block it. Losing
    a required check, assertion or trust guarantee blocks the upgrade.
12. **Given** unchanged external results but a failure of any Q12, Q14 or Q16
    assertion, **When** full validation is evaluated, **Then** Harness
    fails and blocks final success. Conversely, a passing Harness cannot
    excuse a disclosure, incorrect emitted gap, wrong return value,
    unexpected or out-of-order request, wrong request option or missing
    Project verdict in the very same case.
13. **Given** a live group whose ref suffix differs from the PR head,
    **When** execution or status checks the group, **Then** the difference
    alone does not disqualify it. A stale PR head, moved ref, wrong base,
    different group revision or tree, or ambiguous association does.
14. **Given** a test that reads an earlier value after another operation
    or receives output through a caller-owned object, **When** the two
    checks run, **Then** Harness checks the original object and Project
    checks the corresponding observable result at the intended point.
    Missing evidence blocks success even when the totals are correct.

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
3. **Given** either suite passes and the other fails, **When** the result
   is displayed, **Then** both views identify the verified success and the
   outstanding failure. Neither the project result nor final validation passes.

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
  retry is diagnostic, not a required full rerun. Retrying project execution
  runs the full project suite. Retrying confirmation alone cannot replace
  execution. After a partial retry, require **Re-run all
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
  exemption without claiming a fresh scan. Only successful, explicit native
  ownership permits native ready-event jobs to run or carry required names.
  Escalate ambiguity for manual reconciliation.
  Stage installation under full checks, independent review and existing
  queue protections. Defer focusing and the additional named-entry proof
  requirement until a separate reviewed activation after trusted workflows
  exist on the base. During upgrades keep the current protections active
  until trusted successors are available. Never bypass rules or accept
  the proposed change as its own source of trust. Compare mandatory behavior
  across paths independently of verifying the exact source of proof.
- **FR-005**: Require successful execution of all applicable work for the
  current target before final checks can pass. Never count a placeholder,
  partial run, draft success or a status description as proof of completion.
  Before customization, `Project checks` must test existing template
  behavior: a mapped subset for focused drafts and the broader suite,
  including those tests, for full validation. Preserve every case and
  assertion in the latency and delivery-duration suites; no smaller substitute.
  `Harness checks` must run both complete suites. Exactly five assertions
  are Harness-only across variants: the latency reader's private state
  excludes the private marker; the duration report does not call the
  mocked file opener; the rate-limited latency reader retains both
  the permission gap for the unknown user and the actions gap for run 34
  before publication (one assertion each); and supplement processing does
  not add an origin field to the caller's first live event. The origin
  reported in the result still needs independent verification.
  This excludes no case, variant
  or other expectation from the selected Project work. Harness checks
  exact in-memory behavior, including identity, aliasing and mutation.
  For every other selected expectation a trusted driver must independently
  judge the corresponding behavior at a boundary it controls, including
  disclosures in returned evidence and output, emitted gaps, return values
  and actual requests to its fixtures, their options, order and required
  non-calls. For reused values, in-place outputs and captures, check the
  relevant value at each required observation point, not just the last
  return or an earlier copy. If a counterpart cannot be observed, identify
  the expectation and missing evidence, withhold the pass and request a
  decision. Never create an implicit exemption or infer internal state
  or mock interactions
  from disk activity, external results or the change's own reports.
  The change supplies observations only. A successful exit, count, job or
  self-reported verdict is not proof. Only fresh, isolated, read-only
  confirmation of that execution may award `Project checks`.
- **FR-006**: Bind results to the PR or queue target, head, actual tested
  tree and base, validation inputs and policy, readiness transition, latest
  unique lifecycle event, run, attempt, actual jobs, trusted driver and
  expected and observed assertion identities. Bind each expectation to
  its observation point and the division of responsibility in FR-005.
  Neither check substitutes for the other.
  For queue work bind the named PR and its actual head separately from
  the live group ref, base, group revision and tested tree. Never infer a
  revision from the suffix. Reject stale or ambiguous matches in both
  execution and status. A reopen changes this identity even when time and
  head are unchanged; it does not replace
  the original tracked start. Reject conflicting, incomplete or superseded evidence;
  never combine attempts to manufacture a complete result.
- **FR-007**: Summarize tier, tested revision, actual coverage, safe evidence
  links and remaining work in the existing PR status without expanding it.
  Expand for each check's tier, actual scope, environment, revision details,
  run and attempt, outcome, safe evidence link and outstanding work.
  Identify local, restored workspace, PR head,
  candidate merge and queue execution separately. Local and restored results
  guide follow-up only. Mark missing or inapplicable fields explicitly.
- **FR-008**: Distinguish pending, skipped, cancelled, unavailable, failed
  and successful checks. Report each independently verified suite outcome
  even on aggregate failure. Never infer a pass for missing work, discard a
  sibling's verified coverage or hide a failure. Identify stale evidence separately. Never publish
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

- **SC-001**: After activation the isolated draft executes at least one but not all tests in
  the full project suite. Only project coverage differs. The paired
  comparison lists jobs and runner seconds for both tiers
  and the difference, without assuming savings.
- **SC-002**: Every uncertain or shared case in FR-002 selects full validation;
  no instruction in untrusted input changes the work performed.
- **SC-003**: Every required full run in FR-003 executes all applicable work.
  Zero partial, draft-only, stale, wrong-tree, superseded or empty results
  satisfy a final check. Each queue entry needs its own successful build.
  Each tracked readiness transition produces at most one request; neither
  a receipt alone nor an unrelated run proves a start. In the installation,
  upgrade and active cases, zero existing protections are skipped, zero
  unauthorized required contexts appear and no pre-reopen result qualifies.
  Every passed Project suite accounts for its complete expected Project
  assertion set. Exactly the five Q12, Q14 and Q16 assertions stay Harness-only
  across variants. Zero failures or omissions of any qualify for final success.
  Every other selected expectation has an independently checked observable
  counterpart for every applicable variant. Zero unmapped or unobservable
  counterparts are credited as passes.
  Zero incomplete, fabricated or cross-attempt verdicts qualify, including
  when the job reports success. Execution and status agree on all queue
  identity cases in US2 scenario 13.
- **SC-004**: For all five environments and all six outcomes, a reviewer can
  identify coverage and remaining work in the summary and verify individual
  results and evidence gaps in the expanded details. Both mixed-outcome
  cases show exactly the successful suite as passed and the overall failure.
  No private log content or secret appears in the examples.

## Assumptions

- Scope is the template CI and existing PR status (#155). Consumers own
  their jobs. Reuse the distinction between local and remote evidence (#154)
  and keep evidence compatible with #156, #182, #183 and #184.
- No general evidence cache, provider abstraction or replacement for #165
  recovery. The consumer sample in #179 is context, not a baseline or target.
