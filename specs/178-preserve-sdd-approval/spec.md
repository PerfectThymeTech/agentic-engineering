# Feature Specification: Preserve SDD approval for proven editorial changes

**Feature Branch**: `copilot/feature-preserve-sdd-approval`

**Issue**: #178

**Created**: 2026-12-17

**Status**: Draft

**Input**: Reviewers should be able to rewrap prose without asking a person
to approve the same design twice. Maintainers must still see and decide
every change to what was approved.

## Clarifications

### Session 2026-12-17

[Round 1 answers on PR #224](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7809947494) at `8bcfdd8d`:

- Q: What identifies the approved revision? → A: Match an explicit human reply to one unambiguous request naming the exact revision. Uncertain attribution or linkage requires review.
- Q: Which new tasks qualify? → A: Only fixed instructions to complete, correct or test an exact approved obligation with its source and no extra scope. Review other wording.
- Q: Which documents are covered? → A: The specification, plan, tasks, all feature contracts and the data model.
- Q: How should the report read? → A: Lead with decision, approved revision and next action; show locations, changes and rules below. Separate validation.
- Q: Which typography qualifies? → A: Only within-word apostrophes and matching double-quote pairs around unchanged text in unambiguous ordinary prose. Exclude commands, code, identifiers, measurements and other protected or ambiguous content.

### Session 2026-12-18

[Review decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7837625030)
and [additional decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7838024971)
from the maintainer refine the same feature, not its implementation approval.

- Q: Which decisions count? → A: Prove both request publication and approval recording from authenticated GitHub evidence. Ignore edited commands as settlements. Missing proof of timing or relevant authority requires review, not a collector failure.
- Q: What must stay intact? → A: Check the original ledger before candidate execution and require review if it changes. Validate all recognized task IDs on both sides, including nested lines.
- Q: How should reviewers respond? → A: Link to the exact approval question and its instructions rather than suggesting a short reply that may not apply.
- Q: Can command-like sentences qualify as prose? → A: No. Require review for ambiguous imperatives, even when only typography changes.

[Local review batch decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7841258562)
supersedes the pass 3 startup prerequisite, not the runtime safeguards.

- Q: What authorizes building the verifier? → A: A fresh, explicit human approval of this revision under the existing trusted SDD process. The verifier being built cannot authorize its own implementation or claim retention without proof.
- Q: Can later edits restore approval or move its recording? → A: No. A material edit remains blocking after reversion, and later ledger entries cannot move the first transition for the active request.

[Staged delivery decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7846060558)
supersedes same-PR activation. It does not authorize the changed work.

- Q: When does the new verifier become mandatory? → A: Not in this PR. Install and test the complete verifier and evaluator under existing mandatory checks. Only a separate reviewed change may enable them after both are independently trusted on the default branch.

[Additional staged-verifier decisions](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7846798063):

- Q: Which competing notices can affect a short answer? → A: Verify each notice's repository, PR, feature, pass, question and design against the actual originating request. Ambiguous linkage requires an explicit answer naming the full question revision.
- Q: Does trusting the verifier alone permit activation? → A: No. The workflow definition and its execution must also be independently trusted, not controlled by the proposed change.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Retain the original decision (Priority: P1)

As a reviewer, I can tidy approved prose without interrupting implementation
or taking ownership of the decision.

**Why this priority**: Repeating an unchanged decision costs the owner time.

**Independent Test**: Wrap an approved paragraph at a different word boundary
and inspect the decision before and after a second reflow.

**Acceptance Scenarios**:

1. **Given** “We keep records for 30 days.” in ordinary prose, **when** a reviewer
   replaces the space after “records” with a soft line break, **then** the
   comparison names the original revision and the prose wrapping rule, retains
   approval and requests no new decision.
2. **Given** an explicit human reply to one request naming the approved
   revision, **when** ordinary prose changes from `don't` to `don’t` and
   `"keep records"` to `“keep records”`, **then** the report leads with
   retained approval, that revision and no approval action. It lists both
   changes and rules below; validation and independent review remain separate.
3. **Given** a pending or withdrawn approval, **when** the same edits occur,
   **then** the design remains unapproved.

---

### User Story 2 - Catch a material change inside a reflow (Priority: P1)

As a maintainer, I can tell where the design changed and which decision
must be revisited before work continues.

**Why this priority**: A missed change would authorize work nobody approved.

**Independent Test**: Repeat the reflow with a changed limit, then with a
removed negation. Check each result against the original decision.

**Acceptance Scenarios**:

1. **Given** the approved retention period, **when** the reflow also changes
   “30” to “90”, **then** the owner sees the changed limit and the affected
   gates reopen, even if all other edits are harmless.
2. **Given** an approved plan stating “Do not export records”, **when** one
   revision drops “not” and the next only rewraps the sentence, **then** the
   later revision still fails against the approved plan.
3. **Given** a merge group, **when** the originating approval cannot be
   verified, **then** the check requests review rather than treating the
   combined revision as approved.
4. **Given** an unchanged plan, **when** a separate contract changes an
   allowed response or the data model makes an optional field mandatory,
   **then** the report locates the difference and reopens design review.
5. **Given** two plausible requests or an unverifiable author, **when** the
   ledger claims approval, **then** neither the ledger nor a matching name
   suffices. Require review before relying on the decision.
6. **Given** a writer's objection before recording, **when** the author
   backdates the recording, **then** the objection still blocks. Only a
   proven answer to a distinct later question is unrelated.
7. **Given** an approved ledger, **when** candidate code changes it to
   pending, **then** require review, even if all other checks succeed.
8. **Given** an approved design, **when** an intermediate revision changes
   a requirement, plan, model, task or nested contract and a later revision
   restores it, **then** report the material revision and reopen the affected
   gates. A sequence of proven editorial edits alone does not reopen them.
9. **Given** a recorded approval, **when** later log entries repeat the
   approved state, **then** the first recording still bounds the decision.
   Later bookkeeping cannot change which objections or replies count.
10. **Given** a trusted default branch without the new verifier, **when**
    this installation is checked, **then** the existing mandatory process
    still runs and blocks the same violations. The installation cannot
    authorize itself. The staged evaluator separately requires review for
    unverifiable evidence, regardless of the existing check's result.
11. **Given** a competing notice naming a real question but a different
    design, **when** a writer replies with a short answer, **then** do not
    infer consent or settlement. Request the full question revision.
12. **Given** a trusted verifier, **when** the candidate can change which
    checks run or how evidence is collected, **then** the result cannot
    establish independent enforcement or justify activation.

---

### User Story 3 - Finish approved work without expanding it (Priority: P2)

As an implementer, I can tick off work and close proven gaps in the approved
design without slipping a new obligation into the task list.

**Why this priority**: Convergence must still be able to complete existing work.

**Independent Test**: Compare ticking a task, adding a missing check for its
approved outcome and adding an unrelated outcome under the same reference.

**Acceptance Scenarios**:

1. **Given** approved tasks, **when** only completion boxes change or a
   fixed test instruction is appended with the source and exact approved
   retention obligation, **then** approval stands but unfinished tasks
   still block completion.
2. **Given** approval for retention only, **when** a new task also introduces
   export, **then** even a valid retention requirement reference cannot
   authorize it. The owner must approve the expanded design.
3. **Given** two existing tasks, **when** their order reverses, a task is
   deleted or an indented condition changes, **then** approval no longer
   covers the task list, even if the remaining task IDs match.

### Edge Cases

- A paragraph split, an intentional hard break or changed indentation
  inside an example is not a soft wrap.
- Changing only one quote, changing the quoted words, replacing the inch
  mark in `12"` or changing quotes in a command never qualifies.
- A missing artifact, conflicting approval records, duplicate task IDs or an
  uncertain prose boundary must never produce a retained decision.
- Changing `Copy user's file.` to `Copy user’s file.` requires review;
  capitalization and a period do not establish ordinary prose.
- A harmless spec edit cannot mask a changed plan constraint. Multiple
  material changes require all affected gates to reopen.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Compare the entire candidate design with the authenticated
  revision covered by the current explicit human approval for this feature.
  Never substitute the latest text, a previous comparison or a merge-group
  snapshot. Only a new human approval may establish a new baseline.
  Match the explicit human reply to exactly one approval request naming
  that revision. Verify both publication and recording independently of
  author-controlled dates. Edited commands cannot settle competing requests.
  Verify the complete request identity of every competing notice against
  originating history. Require revision-specific approval when a short
  reply cannot be attributed unambiguously.
  Explicit withdrawals remain effective after recording. Require review
  if attribution, timing or linkage is uncertain.
  Keep the first transition from pending to approved for this request;
  do not substitute a later entry that repeats the same approval.
  Include the specification, plan, tasks, data model and every feature
  contract, including additions, removals and renames.
- **FR-002**: Retain that approval automatically only if every difference is
  covered by a documented rule. In an ordinary prose paragraph allow a single
  interword space and a soft line break to replace one another without changing
  words, order or structure. In unambiguous ordinary prose only, allow
  straight and curly apostrophes between letters within a word and matched
  pairs of straight and curly double quotes around unchanged text. No
  other punctuation substitution qualifies.
- **FR-003**: Never apply prose rules to code, identifiers, commands, tables,
  measurements, semantic examples or meaningful whitespace. Treat changes to intent,
  negations, limits, requirements, constraints, contracts, risks and acceptance
  criteria as material, including within otherwise editorial changes.
  Require review for ambiguous imperatives rather than normalizing them.
- **FR-004**: Allow task completion ticks and only proven in-scope convergence
  additions. An added task, phase heading or cited requirement alone is not
  proof. Protect task identity, meaning, order and attached instructions.
  Require a fixed instruction to complete, correct or test one exact
  approved obligation with its source and no additional scope. Send other
  wording for review. Require unique task IDs across every recognized
  task line on each side, even on unchanged or tick-only lists.
- **FR-005**: For material changes reopen clarification and later gates for
  a changed specification or expanded scope, task generation and later gates
  for changes to the plan or its design outputs (contracts and data model),
  and analysis and approval for changed tasks. Clear active
  approval   attribution and reopen implementation and convergence if started.
  Check intervening design revisions as well as the final candidate.
  A subsequent revert does not restore approval; only a new verified
  decision can start a new comparison history.
  Preserve the decision history. Block work and merge on stale approval.
- **FR-006**: Require human review if provenance is missing, a comparison is
  ambiguous or a difference is not covered. Never create, restore or extend
  an approval by inference. Independent checks must block even if the agent
  failed to reset the ledger. Missing permission evidence must reach
  evaluation as unknown, not stop collection or imply a role.
- **FR-007**: Lead with the decision, approved revision (or why unavailable)
  and next human action, including when none is needed. Below, show each
  affected artifact and location, relevant change and exact rule or reason.
  Show current validation separately from approval. For an open approval,
  direct reviewers to the exact question and its applicable instructions.
- **FR-008**: Generated commands, agent reset decisions, pull request checks
  and merge-group checks must apply the same deterministic rules to the same
  positive and negative cases, evaluating the actual candidate in each context.
  Evaluate approval against the original ledger before any candidate code
  runs. Require review if the ledger changes afterward.
  Demonstrate this parity in isolated checks during installation, without
  replacing the live decision path.
- **FR-009**: Retention must not waive constitutional duties, current checks,
  independent reviews or human merge. Keep observed evidence in ledger history,
  feature research or the pull request, never as notes in approved tasks.
  Building this verifier requires fresh human authorization under existing
  trusted SDD, independent of the verifier's own result. That authorization
  cannot satisfy either missing runtime boundary or permit a merge.
- **FR-010**: Deliver the complete verifier and evaluator without enabling
  them in this change. Preserve existing mandatory checks and their failure
  behavior, including approval drift, independent review and readiness.
  No candidate-supplied authority, automatic activation or fallback is
  allowed. Enabling the new path requires separate review after trusted
  installation on the default branch and independent trust in the
  workflow definition and execution path, not just the verifier.

### Key Entities

- **Approval baseline**: The feature, human decision, approver and exact
  request, reply and revision of the specification, plan, ordered tasks,
  contracts and data model that decision covered.
- **Comparison result**: The candidate's differences from that baseline,
  their classification and the resulting gate actions.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All permitted reflows, typography changes, ticks and proven
  follow-ups require zero repeat approvals and preserve the original attribution.
- **SC-002**: No material, mixed, ambiguous or unverifiable case permits work
  under the old approval. Include a changed number and a dropped negation as
  separate failures, plus a changed value in each protected context. Include
  material edits later reverted and unprovable intermediate revisions.
- **SC-003**: Every shared case yields the same approval decision and affected
  gates in the agent, pull request and merge group. No case bypasses a failing
  check, unresolved independent review or human merge decision.
  Show that the same absent boundary prevents a retained result both
  before and after a human separately authorizes building the verifier.
- **SC-004**: For every shared case a maintainer can identify the baseline
  or missing evidence, affected text, reason and next step from the report
  without reconstructing the revision history.
- **SC-005**: With and without the new components present on the trusted
  default branch, installation runs the existing checks, never the new
  mandatory path. Demonstrate an existing pass and an existing failure
  for pull requests and merge groups, plus an independently blocked
  staged decision when either boundary is missing.

## Assumptions

- This PR installs and verifies the capability. A later activation change
  is out of scope, as are rollout, merge and permission changes.
- Scope is implementation approval validity only. No reuse of check results,
  document rewriting, model-based equivalence, adoption flag or migration.
- This is independent of #174. Coordinate shared gate changes with #185
  without changing how review findings are enforced. Keep #160's evidence
  destinations.
