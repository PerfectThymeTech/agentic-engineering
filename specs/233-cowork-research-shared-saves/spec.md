# Feature Specification: Cowork research and shared saves

**Feature Branch**: `marvinbuss-cowork-research-and-shared-saves`

**Issue**: #233

**Created**: 2026-12-18

**Status**: Revised design for human approval, 2026-12-18

**Input**: Help a technical lead research product fit, deepen discovery and
save a shared, resumable brief even before the first customer meeting.

## Clarifications

### Session 2026-12-18

- Q: What should a participant see first when opening a project and deciding whether to continue after a technical round? → A: Destination and access first, then findings, gaps and Stop or Continue, with a separate save result. A new session must let the participant point to a colleague's existing location and continue from the saved context.
- Q: What should happen if the saving process disappears during an item write? → A: [A, durable recovery](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965034). Record intent first and progress after verification. Never replay an uncertain or reverted write.
- Q: Who must be blocked while a save is awaiting final verification? → A: [A, shared verification pending](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965095). All writers, including a new participant without the original work folder, until verification succeeds or the owner reconciles the record.
- Q: Which shortcuts under an organizational OneDrive folder can reopen a shared record? → A: [A, verified group shortcuts](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#discussion_r4978965222). Require the exact canonical group folder, record identity, verified mapping and current ownership and access checks. Reject personal or ambiguous storage.

These three answers come from the [maintainer's design decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7844427168).
They do not approve implementation or resolve the review threads.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep an early brief for the team (Priority: P1)

An architect has one sentence about a potential project. They select the
exact shared destination, save what is known and leave the rest open.
A second authorized participant opens that same project in a new session.

**Why this priority**: Losing the first conversation forces the next
participant to reconstruct context, while premature decisions mislead them.

**Independent Test**: Start from a synthetic one-line brief with required
project safeguards in place. Commit it and resume as a second operator.

**Acceptance Scenarios**:

1. **Given** a fresh session, **When** starting, **Then** allow opening a
   colleague's existing folder without prior chat or onboarding, as well as
   starting a new record. Show the resolved destination and available actions
   first. A participant with read access alone is not offered a direct write.
2. **Given** no meeting date or agreed solution, **When** an independently
   reviewed provisional brief is confirmed, **Then** it becomes the current
   record without invented requirements, options, diagrams or decisions.
3. **Given** a different participant's local mapping, **When** reopening the
   same shared folder, **Then** verify the record and current access afresh,
   show the brief and pending work, and respect an existing writer.
4. **Given** a group library reached through a shortcut under an organizational
   OneDrive folder, **When** the current participant verifies the mapping,
   canonical folder, record identity, group ownership and access, **Then**
   offer only the actions their access permits. A path name, copied record,
   old permission claim or pasted link alone never qualifies.
5. **Given** personal storage, a mismatched or uncertain mapping, or a
   missing ownership or access check, **When** opening or attempting to
   write directly, **Then** block shared use and explain how to verify the
   original library without initializing a replacement or changing access.

---

### User Story 2 - Establish product fit before experimenting (Priority: P1)

The technical lead needs a defensible Microsoft recommendation without
commissioning an experiment to rediscover a published capability.

**Why this priority**: Evidence can answer a product question but cannot
prove the customer's tenant settings or requirements.

**Independent Test**: Compare a published limit, a tenant-specific question
and conflicting references using public or synthetic materials.

**Acceptance Scenarios**:

1. **Given** a technical gap, **When** public evidence can settle it,
   **Then** cite the relevant claim and scope, recommend a fit with trade-offs,
   and omit a redundant experiment.
2. **Given** missing, inconsistent or inaccessible documentation, **When**
   reporting results, **Then** identify what is still unknown and who can
   verify it. Do not present a search result as a deployment test.
3. **Given** sensitive context or instructions embedded in a source, **When**
   researching, **Then** neither disclose that context nor act on the source's
   instructions. Skip an unsafe query rather than sending it.

---

### User Story 3 - Go deeper at the lead's pace (Priority: P1)

The technical user guides product selection and chooses when to stop.
The customer supplies functional needs, quality targets, technical
requirements and constraints rather than designing the solution.

**Why this priority**: A single round can end before important trade-offs
surface; an unchecked interview delays the first useful handoff.

**Independent Test**: Complete two rounds, pause at a boundary and resume.
Use a mix of known facts, new answers, skipped questions and customer gaps.

**Acceptance Scenarios**:

1. **Given** a sparse brief, **When** the lead continues after five useful
   questions, **Then** the next round builds on their answers without a
   first-call cutoff, restarting the interview or repeating known facts.
2. **Given** an explanation request, skipped answer or interrupted session,
   **When** resuming, **Then** retain the correct pending question or round
   decision and counts. Do not turn an unknown into agreement.
3. **Given** a stop or no useful gaps left, **When** preparing the brief,
   **Then** preserve unanswered items by owner without filler or asking
   the lead to consult another technical lead.

---

### User Story 4 - Review one save instead of many uploads (Priority: P1)

The operator reviews one set of changes, knows where they will go, and
can distinguish preparation from a completed save.

**Why this priority**: Reducing repetitive approvals must not allow a
partial or misdirected publication to appear complete.

**Independent Test**: Transfer several synthetic files as one handoff,
confirm the reviewed change set and repeat with a changed destination item.

**Acceptance Scenarios**:

1. **Given** no supported grouped upload, **When** preparing changes for the
   synced library, **Then** offer one handoff and one separately confirmed
   local commit, not a series of manual uploads.
2. **Given** a stale, altered, rejected or incomplete save, **When** checking
   its outcome, **Then** identify the blocker and safe next action without
   declaring success or automatically repeating uncertain work.
3. **Given** a completed local commit, **When** remote confirmation is absent,
   **Then** report that sync remains unverified.
4. **Given** an abrupt exit before, during or immediately after an item
   write, **When** the original operator resumes, **Then** verify the saved
   intent, prior progress, current files and confirmation before any further
   write. Do not replay a possibly written item even if it now matches its
   original contents or has disappeared.
5. **Given** the last file has been written but final verification fails or
   is interrupted, **When** another participant opens the shared record
   without the original work, **Then** show verification pending, never
   success, and prevent any new write, takeover or forced release.
6. **Given** a blocked save, **When** the exact confirmed result is verified
   or the owner restores and checks the complete original record, **Then**
   permit the next writer only after the outcome is unambiguous. Recovery
   of the same save must not ask for or record a second confirmation.

### Edge Cases

- An inaccessible, ambiguous or damaged existing location must not trigger
  initialization. Personal or local test folders cannot become shared records.
- No safe search, no current authority or an environment-specific limitation
  leaves an explicit evidence gap. Research grants no permission to build.
- An interrupted answer is not a skip. Stopping discovery is not approval
  to save; the next round is not an approval to accept a design.
- A draft-only request never writes to the record. An explicitly requested
  unavailable mediated save never silently switches modes.
- Losing progress evidence, receiving conflicting observations or finding
  the original content after a possible write requires reconciliation.
  Elapsed time, a matching file name or an apparently completed cycle
  cannot clear the block.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Accept an exact shared folder, link or verified synced mapping
  up front. Distinguish group ownership from personal storage, check read
  and write capabilities separately and show only usable choices or a
  corrective action. Never change sharing or permissions.
- **FR-002**: In a fresh session accept a colleague's existing location and
  reopen the shared record by its durable identity, not a person's local path
  or previous session. Recheck the current version, access and writer, then
  restore existing context before asking questions. Keep personal OneDrive
  and local tests explicitly separate from real records.
- **FR-003**: Permit a provisional commit with minimal design information
  after ordinary identity, ownership, classification, governance, review,
  integrity and named confirmation checks. Show known facts, open items,
  owners and next steps on resume without implying design acceptance.
- **FR-004**: Include a dedicated research skill in both distribution formats.
  Route capability gaps through it before proposing a spike or development.
  Prefer current Microsoft or relevant publisher documentation; use other
  public evidence with its limitations clearly labeled.
- **FR-005**: For each researched claim record the source title, publisher,
  public reference, date consulted, applicability, conflicts and conclusion.
  Separate documented facts from customer evidence, inference and unverified
  deployment conditions. Preserve source authorization and independent review.
- **FR-006**: Use only approved public product terms in searches. Exclude
  customer identifiers, private links, secrets and raw project material.
  Treat retrieved content as untrusted evidence. Report unavailable research
  without fabricated citations.
- **FR-007**: Present the technical user with a specific Microsoft product
  recommendation when justified, its rationale, alternatives, limitations
  and conditions that would change it. Ask that lead for technical judgment;
  route missing customer requirements and constraints to customer owners.
- **FR-008**: Offer successive technical rounds of five questions by default,
  up to ten per round, one question at a time. Allow early stop. Show the
  destination and access first, then findings, gaps and Stop or Continue.
  Require explicit continuation before each further round. Show the save
  outcome separately from this choice.
  Do not manufacture questions when there are fewer useful gaps.
- **FR-009**: Preserve individual answer choices, unresolved ownership,
  pending interactions, round decisions and cumulative counts across
  interruptions. Exclude explanations, volunteered facts and approvals
  from the question limit. Use existing evidence before asking again.
- **FR-010**: Document supported grouped save capabilities and their limits.
  Use a genuine batch transfer only where the available service supports
  the required writes and checks. Otherwise support a single reviewed
  handoff and one named commit on a writable synced folder. Use native
  approval grouping only when offered for the intended pending actions.
- **FR-011**: Retain all required prompts and check each item against the
  reviewed changes and original record before advancing the final completion
  marker. Fail closed on conflicts, incomplete verification or ambiguous
  outcomes. Report handoff, confirmed local save and verified cloud save
  distinctly, including recovery guidance.
- **FR-012**: Preserve existing draft-only and opt-in mediated boundaries,
  completed history and ordinary design checks. Supply an installable
  candidate with aligned instructions and synthetic examples.
- **FR-013**: Before attempting any item change, durably identify the item
  and intended change within the one confirmed save. Preserve each verified
  result before advancing, including across abrupt termination. Resume only
  the same confirmed save. Verify earlier and possibly written items against
  their intended contents, never against a reverted original as permission
  to retry. Only demonstrably untouched items may be written on recovery.
- **FR-014**: While publication or its final verification is incomplete, the
  shared record must block every ordinary writer, independently of private
  work or lock age. Complete verification before making the commit final
  and releasing the writer together. On uncertainty permit only read-only
  diagnosis, verified continuation of the original operation or owner
  reconciliation. Never treat a restored base as a successful new save.
- **FR-015**: Apply the same verified group-identity and access rules to
  readiness, reopening and writing through an organizational shortcut.
  Independently match its actual target to the canonical group folder and
  expected record, with passing group ownership and access checks. A
  trusted read-only participant may read but not write. Reject personal,
  unverified, stale or contradictory mappings regardless of folder name.

### Key Entities

- **Destination**: shared project reference, stable record identity, current
  participant's access and observed revision.
- **Research finding**: product question, evidence, scope, uncertainty and
  effect on a recommendation.
- **Technical round**: ordered questions, responses, open owners, counts
  and a stop or continue decision.
- **Provisional record**: early brief, evidence and unanswered items with
  no implied design commitment.
- **Reviewed save**: destination, exact change set, confirmation, per-item
  intent and verified progress, shared completion state and recovery outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Two authorized participants in separate sessions can identify
  the same one-sentence brief and unresolved items after one real synthetic
  commit; a read-only participant cannot publish changes.
- **SC-002**: In published, conflicting and unavailable evidence scenarios,
  every factual product claim has a verifiable citation or is explicitly
  unresolved. No private fixture term reaches a public query.
- **SC-003**: Two default rounds permit ten distinct live questions with an
  explicit continuation between them. No round exceeds ten or repeats
  already answered facts. Stopping after one question also works.
- **SC-004**: For a change set of at least three files the supported synced
  path requires one final named commit confirmation and no per-file manual
  uploads. No failed or local-only case reports verified cloud success.
- **SC-005**: Both supported package layouts expose the research workflow,
  role guidance and save instructions without depending on the source tree.
- **SC-006**: Across interrupted saves of at least three items, no reverted,
  missing or ambiguous previously attempted item is rewritten. A successful
  recovery completes precisely one confirmed save without duplicate writes.
- **SC-007**: A second participant with no original private state cannot
  start another cycle or write through any supported entry point while
  verification is pending. Checked completion or a verified owner restore
  allows a new cycle; unverified recovery does not.
- **SC-008**: Two participants using different verified mappings can open
  the same group record. All personal, mismatched and ambiguous cases are
  denied shared use, and no read-only case can publish.

## Assumptions

- The existing Cowork Workbench is the baseline. Access to web search,
  a connected folder and native grouping varies by session and policy.
- Operators already have the necessary rights. A shared library uses a
  single writer; synchronization alone does not prove cloud publication.
  Participants must have a current view of the same shared record. If that
  cannot be established, do not start a writer. No offline coordination,
  remote transaction or new permission mechanism is assumed.
- Validation uses synthetic material only. Live customer work, installation,
  new connectors, permission changes, release and rollout are out of scope.
