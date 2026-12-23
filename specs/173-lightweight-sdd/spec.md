# Feature Specification: Scale SDD evidence with repair risk

**Feature Branch**: `copilot/lightweight-sdd-default`

**Issue**: #173

**Created**: 2026-12-18

**Status**: Draft

**Input**: Maintainers restoring one documented behavior should spend time
proving the regression and its fix, not filling in unrelated designs.
Reviewers still need to see why the evidence is sufficient.

## Clarifications

### Session 2026-12-18

[@marvinbuss answered P173a](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7826263969)
for [the published choices](https://github.com/PerfectThymeTech/agentic-engineering/blob/e84f3dbf2fe31a472cdc3ae9d54b0aa4a953557d/specs/173-lightweight-sdd/questions.md)
on spec `3ce9143`.

- Q1 (FR-001–002): What proves intent? → B: An approved spec or a binding, versioned project contract or manual stating the exact behavior.
- Q2 (FR-003–005): What triggers high risk? → A: Changes to access, security or privacy boundaries, breaking contracts, destructive data changes or changes that cannot be safely reversed.
- Q3 (FR-006): What appears at a glance? → A: Track, short reason and missing items or “none due” in the summary; supporting links in gate details.

Maintainer decisions on review (not implementation approval):

- [E4975753427 and E4975753574](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838024962): Bind proof to each PR head and check the combined queue separately. Retain all plausible obligations after a reset without verified historical scope.
- [E4975914914 and E4975923745](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838082594): Apply the same rule to the installed validator. Reassess and reconverge on the final changes, not before the fixes.
- [E4976189335](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7838127164): Removing an approved task-list constraint reopens tasks and downstream gates, even if individual tasks are unchanged.
- [Safe source verification](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7840239477): read the current spec and approval ledger only through the existing safe regular-file boundary; symlinks and paths outside the repository cannot establish eligibility.
- [P173c Q7 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7840321081): bind completion proof to the checked snapshot and require fresh proof on every track.
- [Resume direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7840541261): reject structural-only or placeholder evidence, pin the reproducer's whole file, allow malformed historical approval metadata to be repaired only after a complete reset and fresh valid approval, and retain all prior obligations conservatively.

### Session 2026-12-23

[@marvinbuss answered converge round 7](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7990002721)
for [Q11 and Q12](https://github.com/PerfectThymeTech/agentic-engineering/blob/579cfc78/specs/173-lightweight-sdd/questions.md) at `579cfc78`. These refine Q1 and FR-003 and
reopen clarification and every later gate.

- Q11 (FR-001): How is a cited manual or contract shown to be binding? → A: It still counts as a requirement link, but without independent binding proof it selects at least standard. Only an approved spec can select lightweight until a binding record is designed.
- Q12 (FR-003, FR-007): Where is the human diagram choice recorded? → A: In the clarified visual decision in `spec.md`, as `required` or `not required`. Missing or unknown keeps the diagram and its index entry required. Agents never supply the choice.

```sdd-scope
{"repair":false,"expected":"Scale evidence with risk without bypassing gates","source":null,"impact":{
  "internalOnly":{"value":"no","fact":"Maintainer workflow"},
  "intentChanged":{"value":"yes","fact":"Replace blanket artifact requests and specify evidence retention at review and in queues"},
  "interaction":{"value":"no","fact":"Existing status summary and gate details per Q3"},
  "interface":{"value":"yes","fact":"Add evidence to status and pass verified queue context to validation"},
  "data":{"value":"yes","fact":"Structured scope, approval history and ledger observations"},
  "access":{"value":"no","fact":"No permission changes"},
  "security":{"value":"no","fact":"Keep existing trusted queue inputs and read-only validation boundary"},
  "privacy":{"value":"no","fact":"No new personal data"},
  "breaking":{"value":"no","fact":"Additive status fields and unchanged ordinary PR invocation"},
  "destructive":{"value":"no","fact":"Preserve prior documents and approval records"},
  "irreversible":{"value":"no","fact":"Revertible rules and commands"}}}
```

Acceptance scenarios: Stories 1–3 cover proof, omissions, combined queue validation, resets and fresh completion evidence.

## User Scenarios & Testing

### User Story 1 - Restore one documented behavior (Priority: P1)

A maintainer fixes an internal calculation that counts the same item twice,
contrary to a linked requirement to count each item once.

**Why this priority**: This demonstrates savings without losing the link
between intent, failure and fix.

**Independent Test**: Follow that repair from intake through final review
without choosing a track by hand. Compare it with the same full-flow repair.

**Acceptance Scenarios**:

1. **Given** the requirement in an approved spec and bounded internal
   scope, **when** work starts, **then** the maintainer sees the lightweight
   track, its reason and a short spec with the expected count, not requests
   for unrelated designs. The same requirement cited only from a versioned
   manual or contract, without independent binding proof, selects standard.
2. **Given** approval, **when** the first task demonstrates two instead of
   one and the fix makes the same test pass, **then** a reviewer can trace
   both results to the requirement without editing the original feature.
3. **Given** a bug label and a one-line change, **when** the requirement
   cannot be verified, **then** lightweight work is not allowed.

### User Story 2 - See why more evidence is needed (Priority: P2)

A reviewer distinguishes a justified omission from a missing design.

**Why this priority**: Less paperwork must not hide changes to what users
see or what other systems rely on.

**Independent Test**: Check an interaction and a contract change with and
without the required designs.

**Acceptance Scenarios**:

1. **Given** changed keyboard navigation, **when** classified, **then**
   the full path requires interaction and accessibility evidence, including
   a human decision on layout and reading order.
3. **Given** interaction work, **when** the human visual decision says a
   diagram is not required, **then** the diagram is a justified omission.
   When it says required, or the choice is missing or unknown, the diagram
   and its index entry are due with the design and block their stage.
2. **Given** a compatible, reversible addition to a shared result format,
   **when** the contract is missing, **then** the summary names the standard
   track, the interface change and the missing contract. Review flags it
   and validation blocks completion.
   Adding an empty contract does not clear the gap.

### User Story 3 - Catch a change in risk (Priority: P2)

A maintainer discovers the repair would irreversibly overwrite stored
records rather than correct an internal calculation.

**Why this priority**: The earlier approval did not cover the new impact.

**Independent Test**: Introduce the rewrite after approval, once before a
restart and once just before completion without restarting.

**Acceptance Scenarios**:

1. **Given** this new scope, **when** either check runs, **then** work stops
   for the affected decisions, the reviewer sees high risk and the need for
   data, rollout and recovery evidence,
   and the earlier approval cannot authorize the rewrite.
2. **Given** approved full work, **when** the remaining diff shrinks,
   **then** its obligations and decision history remain intact.
3. **Given** an approval reset before its scope was recorded, **when**
   someone requests reapproval, **then** every plausible obligation remains
   due until the historical facts are verified, in both source and installed
   checks. A new approval alone cannot erase the earlier obligations.
4. **Given** unchanged task IDs and wording, **when** a list-wide condition
   disappears, **then** approval alone cannot restore eligibility. Reopen
   tasks, analysis, approval, implementation and convergence.
5. **Given** verified proof for one PR, **when** an unrelated code change
   precedes it in the queue, **then** its proof remains valid but the
   combined result must pass independently. An overlapping edit cannot
   rely on unchanged proof; missing or ambiguous attribution blocks passage.
6. **Given** fixes after convergence, **when** completion is checked,
   **then** the earlier result cannot clear the gate. Reassess the final
   changes and complete a fresh snapshot-bound comparison after all fixes
   on every evidence track.
7. **Given** the required documents contain an empty labelled section,
   a header-only table or a clarification placeholder, **when** each
   document is checked, **then** substantive evidence is still missing even
   if another required document is complete.
8. **Given** a repair reproducer file changes independently of the named
   test, **when** the original failure is reused, **then** completion is
   blocked unless the module is isolated or a fresh failure reproduces the
   original behavior.

### Edge Cases

- An inaccessible or conflicting reference is not proof of unchanged intent.
- A change affecting both data and an interface needs both designs.
- A follow-up task can expand scope even if its description calls it a fix.

## Requirements

### Functional Requirements

- **FR-001**: Automatically select the lightest justified track. Lightweight
  requires a verifiable link to one existing requirement, unchanged intent,
  a bounded internal repair and no standard or high-risk trigger. Neither
  labels nor change size qualify it. The link must identify the exact
  behavior in an approved spec or a binding, versioned project contract
  or manual. Without such proof, retain the full path. A self-asserted
  authority is not proof: until a verifiable binding record is designed,
  a manual or contract citation counts as the requirement link but selects
  at least standard. Only an approved spec can select lightweight.
- **FR-002**: Keep the repair's expected and observed behavior, requirement
  link, plan, tasks, decisions and gate ledger in its own feature directory.
  The first task must reproduce the failure with a test and identify the
  follow-up fix. Record actual failing and passing results for that test in
  the ledger, not in approved task text. Pin the whole reproducer file: if
  that file changes after the failure, isolate the case in a stable file or
  record a new failing reproduction. Do not guess fixture dependencies.
  Do not generate or demand placeholder research, contracts, data models,
  quickstarts or diagrams.
- **FR-003**: Use the existing full path for other work. Standard evidence
  must cover every applicable impact: visible interaction → intended flow,
  layout and accessible use; new or changed interface → contract and caller
  compatibility; data change → model, integrity and transition; changed
  intent → revised requirements and acceptance scenarios. Preserve applicable
  visual clarification, accessibility and indexing rules. Nonvisual work
  gains no diagram requirement. For interaction work the clarified human
  visual decision records whether a diagram is `required` or `not required`;
  only `not required` omits it. A missing or unknown choice keeps the
  diagram and its index entry required. Agents never supply that choice.
- **FR-004**: Classify changes to access, security or privacy boundaries,
  breaking contracts, destructive data changes and changes that cannot be
  safely reversed as high risk. Require the full path plus impact, rollout, checks
  for success or failure and rollback or recovery evidence. Apply the
  strictest relevant track. When evidence conflicts or is incomplete, retain
  all plausible obligations and surface unresolved intent for human decision.
- **FR-005**: Reassess the issue, approved scope and actual changes on every
  resume and before completion, including follow-ups. Record the reason for
  escalation. Reopen clarification and downstream gates for changed intent
  or requirements; reopen tasks, analysis and approval for a changed plan.
  Invalidate affected implementation and convergence results. Never continue
  material changes under stale approval or retroactively reduce approved
  obligations, including work without a recorded track. A reset without
  verified historical scope retains all plausible obligations, including
  repair, interface and high-risk evidence. Loss of an approved task-list
  constraint reopens tasks onward. Preserve prior obligations conservatively
  when approval metadata is incomplete or invalid. A complete reset followed
  by fresh, valid approval may repair the metadata, but missing proof never
  authorizes a downgrade. Review fixes invalidate stale completion, and every
  track requires fresh snapshot-bound proof after all implementation changes.
- **FR-006**: Generation, validation, reviewer guidance, documentation and
  status must agree on what is required, legitimately omitted and missing
  at each stage. Validate each required document for substantive content:
  empty structural labels, header-only tables and clarification placeholders
  remain missing, and each contract is checked independently. A valid
  companion cannot hide an invalid one. In the existing status summary, show
  the track, short
  reason and names of missing items (or “none due”) together. Keep the
  next action visible and put supporting links in gate details.
- **FR-007**: Preserve one issue, directory, branch and pull request. Group
  validator-required companion changes in the same verifiable task per
  [#156](https://github.com/PerfectThymeTech/agentic-engineering/issues/156),
  including any required diagram and index entry. Distinguish the planned
  failing reproduction from unrelated failures.
- **FR-008**: Obtain required constitutional review before changing
  obligations. No track bypasses clarification, analysis, explicit approval,
  test-first acceptance, convergence, required CI, independent reviews,
  queue checks or human merge. Attribute proof to the actual PR head.
  Read the current specification and approval ledger through the existing
  safe regular-file boundary; reject symlinks and paths outside the
  repository. Verify the queue base and membership, check for overlapping changes and
  independently validate the combined result. Never pass uncertain attribution.

### Key Entities

- **Track decision**: scope, supporting facts, applicable triggers and
  resulting obligations for this feature, including prior approved scope.
- **Evidence**: a requirement, design or observed result tied to the change
  and the stage at which a reviewer needs it.

## Success Criteria

### Measurable Outcomes

- **SC-001**: For identical repair inputs and answers, report side-by-side
  counts of feature files and distinct clarification questions through
  completion against the pre-change full flow. Lightweight produces fewer
  files, zero placeholders and no questions solely about omitted artifacts.
- **SC-002**: In all four cases (internal repair, visible interaction,
  changed contract, increased risk), compare generated evidence, validation,
  independent review expectations and status against the same expected list.
  No justified omission blocks work; no missing required item passes its
  due stage. Reviewers can identify the reason and next action from status.
- **SC-003**: Both escalation checks in story 3 stop stale work before it
  advances. Repeating either check with unchanged approved scope causes
  neither a downgrade nor a new request for the same decision.
- **SC-004**: The end-to-end repair links the original requirement to a
  failing and then passing test and satisfies every existing gate. Removing
  either result prevents completion; a label alone never changes this outcome.

## Assumptions

- Deliver the repair path first. Larger changes reuse the full flow, not a
  second legacy policy. Adopter migration is out of scope.
- The current constitution governs this work. Any necessary amendment
  requires its own review under the existing governance process.
