# Feature Specification: Preserve discovery answers and guide safe saves

**Feature Branch**: `marvinbuss-274-cowork-design-gaps`

**Issue**: #274

**Created**: 2026-12-22

**Status**: Draft

**Input**: Keep what a technical lead answers and approves in a Cowork
discovery session visible in the brief, attributable and safe to save, even
when the session can only read the shared record.

## Clarifications

### Session 2026-12-22

- Q: Where should answers appear in the brief? → A: In their own section, grouped by topic, after the known facts and before open information.
- Q: How should the brief treat an answer that did not come directly from a person? → A: As a separate, labelled proposal. The question stays open until a person confirms it.
- Q: How should we check that nobody else is editing before a cycle starts? → A: One combined question in synced folders, answered only Yes or No: "Is OneDrive up to date, and is nobody else editing this project right now?" Yes is valid for up to one hour. No changes nothing and explains what to check.
- Q: What must be confirmed when work moves from a read-only chat into a working copy? → A: As little as possible: one confirmation of one summary of the whole set.
- Q: Does a completed save end a Yes that is less than an hour old? → A: Yes. The participant is asked again before the next cycle, because the save changed the folder.
- Q: What does the transfer summary show for research findings? → A: Every finding with its source, and the status of each answer. It is still one summary and one confirmation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Find my answers in the brief (Priority: P1)

A technical lead starts from a nearly empty brief and answers technical
questions over two rounds. When they or a colleague open the provisional
brief, the answers are there with who gave them and what they rest on.

**Why this priority**: Today the brief keeps public research and open
questions but drops the answers. The next participant asks again or designs
without them.

**Independent Test**: Answer questions in a synthetic record, prepare the
brief and check that every relevant answer appears once with its attribution.

**Acceptance Scenarios**:

1. **Given** a question answered by a person, **When** the provisional brief
   is prepared, **Then** it shows the question, the answer, who answered,
   when, where the answer came from, its status and its record identifier.
   Answers are grouped by topic, after known facts and before open
   information.
2. **Given** a question that was skipped, deferred, replaced or put out of
   scope, **When** the brief is prepared, **Then** it is not shown as a
   current answer. Skipped and deferred questions stay visible as open.
3. **Given** a scripted or delegated response, **When** the brief and round
   summary are prepared, **Then** neither presents it as a person's answer,
   decision or approval. It appears as a separate, labelled proposal and the
   question stays open until a person confirms it.
4. **Given** text a person wrote in the brief, **When** it is refreshed,
   **Then** that text is unchanged and only generated content is updated.
5. **Given** an answer that is later changed, **When** the brief is checked
   before a save, **Then** the outdated brief is reported and not saved as
   current.

---

### User Story 2 - See the source before I approve it (Priority: P1)

A technical lead is asked to include public sources or rely on a public
finding. They see each source's title and address before choosing.

**Why this priority**: A publisher name alone gives the person nothing to
check, so their approval means little.

**Independent Test**: Prepare source approvals and research-based questions
from synthetic public sources and check what is visible before the choice.

**Acceptance Scenarios**:

1. **Given** proposed public sources, **When** approval is requested,
   **Then** each source's title and clean public address appear before the
   choices.
2. **Given** a surface that cannot show the address inside the question,
   **When** it is asked, **Then** the same details appear as visible text
   immediately before it.
3. **Given** a source with a missing title, or an address that is private,
   malformed or carries credentials, tracking or access tokens, **When** it
   is prepared for display, **Then** the unsafe address is not shown, the
   problem is stated and approval is not offered for that source.
4. **Given** a private or customer source, **When** a question relies on it,
   **Then** existing privacy and attribution rules apply and no link is added.

---

### User Story 3 - Start only in the right, ready folder (Priority: P1)

A participant opens a real or test record. They learn whether it is the
right folder and whether it is safe to start before anything changes. In a
synced folder they answer one Yes or No question.

**Why this priority**: The documented check rejects a valid test folder, and
a start can proceed without anyone confirming that no one else is writing.

**Independent Test**: Open matching, different and unverified synthetic
folders and compare every file before and after a refused start.

**Acceptance Scenarios**:

1. **Given** a private test record and its own recorded location, **When**
   the documented check runs, **Then** it succeeds and labels the folder a
   test location, not a shared library.
2. **Given** a different record, a different location or a real record in
   personal storage, **When** the check runs, **Then** it is refused with
   the expected and actual identity.
3. **Given** a record in a synced folder with no current confirmation,
   **When** a participant tries to start or change a cycle, **Then** they get
   one question that covers both sync and other writers, with only Yes and No
   as answers.
4. **Given** another participant is writing or a save needs recovery, **When**
   a start is attempted, **Then** the existing owner and recovery rules
   apply. A participant's confirmation never overrides them.
5. **Given** that question, **When** the participant answers No or does not
   answer, **Then** the record is unchanged and they are told what to check.
6. **Given** a Yes less than an hour old for the same person, record and
   location, **When** the participant continues, **Then** they are not asked
   again. After an hour or a completed save, they are asked before the next
   change.
7. **Given** a test record outside synced storage, **When** it is started,
   **Then** the question is not asked.

---

### User Story 4 - Carry approved work out of a read-only chat (Priority: P2)

A technical lead does useful research and answers questions in a session that
can read but not write the shared record. They move that work once, after
review, into a session that can prepare the save.

**Why this priority**: Retyping loses attribution and invites invented
evidence, but the work can be recovered by hand until this exists.

**Independent Test**: Transfer a synthetic set of sources and answers into a
fresh private working copy and compare each item with the original.

**Acceptance Scenarios**:

1. **Given** approved research and answers in a read-only session, **When**
   the lead asks to transfer them, **Then** they see one summary with every
   source title and address, finding, answer, respondent, status and open
   item.
2. **Given** that summary, **When** a named person confirms it once, **Then**
   the whole set enters the private working copy without further source
   approvals. Each item keeps its original attribution and is marked as
   transferred, with no retyping.
3. **Given** a set for a different record or an outdated starting point, or
   one that was altered, is incomplete or was already transferred, **When**
   it is brought in, **Then** nothing changes and the reason is stated.
4. **Given** a transferred set, **When** it is in the working copy, **Then**
   it grants no decision, review or save approval. Existing checks still
   apply.

---

### User Story 5 - Know how I can actually save (Priority: P2)

A participant reaches the save and sees only the ways that work in this
session, the evidence for each and the single recommended next step.

**Why this priority**: People treat a successful upload or an attached folder
as a completed save.

**Independent Test**: Present synthetic sessions with each kind of access and
check the offered choices and the stated result.

**Acceptance Scenarios**:

1. **Given** an attached writable task folder, a pasted link, a read-only
   copy or access through the assistant's own file tools, **When** save
   choices are shown, **Then** each is named separately with what it can and
   cannot do.
2. **Given** no verified direct save, **When** the participant wants to save,
   **Then** one reviewed handoff to the existing synced desktop route is
   recommended.
3. **Given** a successful upload or a passed local check, **When** the result
   is reported, **Then** it does not claim a completed save or a verified
   cloud copy.
4. **Given** an interrupted or conflicting save, **When** the participant
   returns in a fresh session, **Then** existing recovery applies and no
   uncertain write is repeated.

### Edge Cases

- A round contains only skipped questions, or no question was answered.
- One question has several answer events; only its current answer counts.
- An answer contains markup, links or text that looks like an instruction or
  a brief section boundary. It is shown as plain content.
- An existing record holds answers from before this change with no recorded
  respondent type. They are shown as recorded, with the source of the
  response stated as unknown rather than guessed.
- A test record was created without a stored online location.
- A test record sits inside a synced folder.
- A confirmation expires between the check and the start.
- Someone starts editing after the participant answered Yes.
- Two transferred answers address the same question, or the question was
  answered in the record after the read-only session began.
- Public research was approved, but its page has since moved.

## Requirements *(mandatory)*

### Functional Requirements

**Answers and attribution**

- **FR-001**: The provisional brief MUST show every current answer relevant to
  the architecture with its question, respondent, date, source, status and
  record identifier, grouped by topic in its own section after known facts
  and before open information. Responses to approval, source and review
  requests are not technical answers and stay in their existing places.
- **FR-002**: Skipped, deferred, replaced and out-of-scope questions MUST NOT
  appear as current answers. Unresolved ones MUST remain in open information.
- **FR-003**: Each new answer MUST record whether it came directly from a
  person, was scripted for a test or was delegated to the assistant. The
  brief and round summary MUST show this distinction.
- **FR-004**: Scripted and delegated responses MUST NOT count as a person's
  answer, decision or approval. The brief MUST show them as separate, labelled
  proposals, and their questions MUST stay open until a person confirms.
- **FR-005**: Refreshing the brief MUST preserve authored content exactly and
  MUST report a brief that no longer matches the recorded answers.

**Source visibility**

- **FR-006**: Every request to approve or rely on a public source MUST show
  its title and clean public address before the person chooses.
- **FR-007**: When the question itself cannot show those details, they MUST
  appear as visible text immediately before it. Both forms MUST match.
- **FR-008**: Unsafe, private or untitled public source references MUST be
  withheld with a reason. Existing protection of private sources MUST remain.

**Destination and start**

- **FR-009**: The documented destination check MUST accept a test record's own
  location, label it as a test location and never present it as a shared
  library.
- **FR-010**: The check MUST refuse a different record, a mismatched location
  or a real record in personal storage, without changing anything.
- **FR-011**: Before a real cycle, or a test cycle in a synced folder,
  starts or changes, the destination MUST be verified and a named participant MUST have confirmed
  that the folder is up to date and nobody else is editing. If either is missing, expired or refused, the record
  MUST stay unchanged and the next safe step MUST be given.
- **FR-012**: That confirmation MUST be one question with only Yes and No as
  answers. Yes MUST be valid for at most one hour, only for the same person,
  record and location, and only until a save completes. It MUST NOT override an existing owner, pending
  verification or recovery. Test records outside synced storage MUST NOT be
  asked.

**Transfer from a read-only session**

- **FR-013**: A participant MUST be able to bring approved sources, findings
  and answers from a read-only session into a private working copy without
  retyping, after one named confirmation of one summary of the whole set.
- **FR-014**: Each transferred item MUST keep its original source, respondent,
  date and response type and be traceable to the transfer.
- **FR-015**: A set that is altered, incomplete, contradictory, repeated,
  outdated or meant for another record MUST be refused as a whole without changes.
- **FR-016**: The summary MUST show every source title and clean address,
  every finding with its source and every answer with its respondent and
  status. Confirming it MUST include those sources
  for this record and MUST NOT grant decision, review or save approval.

**Save choices**

- **FR-017**: Save choices MUST distinguish an attached writable task folder,
  a link, a read-only copy and access through the assistant's own file tools,
  and state what is verified in the current session.
- **FR-018**: A direct save MUST be offered only when its support is verified.
  Otherwise one reviewed handoff to the existing synced desktop route MUST be
  recommended.
- **FR-019**: An upload MUST NOT be reported as a completed save. Local
  verification and cloud verification MUST be reported separately.
- **FR-020**: Existing item checks, safety controls, interrupted-save recovery,
  final-publication order and named save confirmation MUST be unchanged.

**Compatibility and validation**

- **FR-021**: Existing records and answers MUST remain readable without
  rewriting. A pending cycle from another version MUST NOT be adopted.
- **FR-022**: The complete flow MUST be exercised with disposable synthetic
  records outside synced storage, in both distributed layouts. Observations
  that need a live session MUST be listed as unverified.

### Key Entities

- **Current answer**: A question's effective response, with respondent,
  response type, date, source and status.
- **Response type**: Whether a person answered directly, a test script
  answered or the assistant answered on a person's delegation.
- **Source reference**: The title and clean public address a person sees
  before relying on a public source.
- **Start confirmation**: One named person's time-limited Yes that this
  record's folder is up to date and nobody else is editing it.
- **Transfer set**: One reviewed, integrity-checked group of sources, findings
  and answers tied to a record and starting point.
- **Save choice**: A way to save in this session, its verified limits and the
  recommended next step.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a synthetic two-round discovery, 100% of relevant current
  answers appear in the brief with complete attribution, and 0 skipped,
  replaced, scripted or delegated responses appear as a person's answer.
- **SC-002**: 100% of public source approvals show the title and address
  before the choice.
- **SC-003**: Every refused destination, start or transfer scenario leaves
  100% of record files unchanged and names one next safe step.
- **SC-004**: A reviewed transfer moves every item with 0 retyped fields and 0
  attribution differences.
- **SC-005**: Every tested form of access gets the correct save choice, with 0
  false claims of a completed save or verified cloud copy.
- **SC-006**: A fresh session reopens the stopped or interrupted synthetic
  record and continues without asking an answered question again.
- **SC-007**: All previously passing recovery, safety and packaging scenarios
  still pass in both distributed layouts.
- **SC-008**: Starting in a synced folder takes exactly 1 confirmation with 2
  possible answers, and starting a test record elsewhere takes 0.

## Assumptions

- Decisions made in #233 stand: destination first, bounded rounds, blocked
  writers during verification, verified group shortcuts and one named save.
- Real records already need time-limited evidence of location and current
  sync. This feature adds other writers to that same confirmation. The
  participant answers one question; the assistant prepares the evidence.
- The confirmation is a person's statement, not proof. Existing checks for
  changed files still stop a conflicting save.
- No direct save from Cowork is verified today. This feature does not claim
  one; the synced desktop route stays the recommended fallback.
- Changing the distributed version makes pending cycles from earlier versions
  finish on the version that started them.
- No new service, storage platform, permission or automatic approval is
  added. Deployment, live testing and changes to real records are separate.
