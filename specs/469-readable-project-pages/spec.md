# Feature Specification: A summary before the upload, and pages that never contradict each other

**Issue**: #469

**Feature Branch**: `marvinbuss-readable-project-pages`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #469, "Cowork Workbench: a summary before the upload, and pages that never contradict each other"

## Observed and expected

The live test of 2026-12-29 used synthetic data (a tool library) and the build
from commit `cf500ce2`.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | The round of questions ended by itself. The next card already asked about the upload, without a word about the main contradiction in the sources (loans of 7 or 14 days) | Before each question about the upload the person sees what is contradictory, what is open and what comes next |
| 2 | `agenda.md` and `cycle-summary.md` call finding F-002 open, although it is resolved | The state of a finding comes only from generated parts |
| 3 | The backlog says "TBD" for all four questions, and the readiness note "next meeting TBD", although the date is set | Every page shows the date as soon as it's known |
| 4 | The brief says that Dataverse needs a further licence and cites a source that is about Power Automate. Three reviews missed it | A cited source contains the statement |
| 5 | "CP6: Must-driver DRV-004 traces to no component or ADR", in a column called "Question" | Plain words: what is open, who can settle it, what it means |
| 6 | Smaller contradictions: "Decision needed: None" next to four waiting decisions, major findings under "Blockers", old counts in the context summary, an empty list of new sources, "no questions remain" although one was skipped, a check of a Workspace that nobody set up | Each of them is right or gone |

```sdd-scope
{
  "repair": false,
  "expected": "Before each question about the upload a person reads a short summary with contradictions first, and no page of a project contradicts another one, because every state, count and date comes from the registers.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People read other cards, summaries and pages than before."},
    "intentChanged": {"value": "yes", "fact": "The cycle summary, the question sheet and the context summary are no longer written by hand, and a requirement without a part of the solution is reported only once a part of the solution is designed."},
    "interaction": {"value": "yes", "fact": "The card before the upload and the Stop or Continue card show contradictions and open questions, and the status page has one list in plain words."},
    "interface": {"value": "yes", "fact": "One helper command gets an optional argument, one renders another page, and one function is shared with the steps on the PC."},
    "data": {"value": "no", "fact": "No field is added and none changes its meaning; the list of new sources of a cycle is filled as the schema already describes it."},
    "access": {"value": "no", "fact": "Folder access, locks and the named confirmation of a save stay as they are."},
    "security": {"value": "no", "fact": "No source, site, permission or command for people is added. The check whether a source location is a project path gets faster and accepts the same paths."},
    "privacy": {"value": "no", "fact": "The summary shows only content that the person can already read in the same project."},
    "breaking": {"value": "no", "fact": "Existing calls keep their meaning, and saved projects stay valid without conversion."},
    "destructive": {"value": "no", "fact": "No statement, answer or decision is deleted. Pages from the registers are rewritten, and the earlier context summary, which a skill wrote from the same registers, is replaced once; the shared folder keeps its version history."},
    "irreversible": {"value": "no", "fact": "Reverting the change restores the earlier pages at the next refresh."}
  }
}
```

Acceptance scenarios: the card before the upload names contradictions, open questions and the next meeting, also when the round ended by itself; the same state gives the same summary in Cowork and on the PC; no page of the finished cycle names a state, count or date that differs from another page; a product that the cited source doesn't mention is reported; the status page says in plain words what is open, who can settle it and what it means.

## Clarifications

### Session 2026-12-29

The options are in [questions.md](questions.md). The [ledger](gates.md) records
who decided.

- Q: When does the card before the upload appear? A: Always, directly before the
  upload (P469a Q1: A).
- Q: When is a mandatory requirement without a part of the solution a finding?
  A: Only once there is a component inside the solution. A decision alone doesn't
  count; then the status page says in one line that the parts aren't designed yet
  (P469a Q2: A, narrowed by the answer).

Visual decision: no new visual; the cards stay text with one labelled line per point, the status page stays a Markdown page with one table, and both are shown as text in [contracts/cli.md](contracts/cli.md)

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Decide about the upload with the facts in view (Priority: P1)

A person is asked whether the files of a cycle may be uploaded.

**Why this priority**: It's the last moment to answer an open question before
the cycle is handed over, and people didn't know what was open.

**Independent Test**: End a round without a Stop or Continue card and read the
card before the upload.

**Acceptance Scenarios**:

1. **Given** two sources that contradict each other and open questions, **when**
   Cowork asks about the upload, **then** the same card first shows both
   statements with their sources, then the open questions, each with who can
   know the answer, then the decisions and what comes next.
2. **Given** a round that ended by itself, **when** the upload is due, **then**
   the card shows the same summary as after a Stop.
3. **Given** the upload is offered again after a change, **when** the card
   appears, **then** it shows the state of now.
4. **Given** the Stop or Continue card, **when** sources contradict each other,
   **then** the card names that first.
5. **Given** the same state of a cycle, **when** the summary is shown in Cowork
   and later on the PC, **then** it's word for word the same.

### User Story 2 - Read any page and find the same state (Priority: P1)

A person opens the agenda, the question sheet, the summary or the brief.

**Why this priority**: One wrong state makes all other pages doubtful.

**Independent Test**: Resolve a finding, name the meeting date and answer a
question after the pages were written, then compare all pages.

**Acceptance Scenarios**:

1. **Given** a finding was resolved after the agenda was written, **when**
   somebody reads the saved cycle, **then** no page shows it as open.
2. **Given** own text that names a finding, **when** the check before the last
   review runs, **then** it names the page and the place.
3. **Given** the date of the next meeting is set, **when** somebody opens any
   page that shows it, **then** it shows this date. A question with its own
   date keeps it.
4. **Given** a saved cycle, **when** somebody reads its summary, **then** the
   waiting decisions, blocking findings, other findings, approvals and new
   sources are those of the registers.

### User Story 3 - Understand what is open (Priority: P2)

Somebody new to the project opens the status page.

**Why this priority**: This is the first page that people read.

**Independent Test**: Give the page to a person who doesn't know the Workbench.

**Acceptance Scenarios**:

1. **Given** open points of any kind, **when** somebody opens the page, **then**
   one list says what is open, who can settle it and what it means, with IDs last.
2. **Given** a finding about a requirement, question or component, **when** any
   page shows it, **then** it names that thing in its own words.

### User Story 4 - Trust a cited source (Priority: P2)

Somebody checks why a technology fits or doesn't fit.

**Why this priority**: The licence statement decided against an option.

**Independent Test**: Run the review on the brief of the live test.

**Acceptance Scenarios**:

1. **Given** a sentence that names a product and cites evidence, **when** the
   evidence doesn't mention that product, **then** the review reports the
   sentence as a finding that has to be settled.
2. **Given** a sentence whose product is in the cited evidence, **then** nothing
   is reported.

### Edge Cases

- **Nothing is open**: the summary says so in one line.
- **Many open questions**: the first five are named, then how many more.
- **A new project without a cycle**: nothing was found out yet, so its upload
  card stays as it is.
- **A contradiction with its own question**: it's named once, as a contradiction.
- **The helper can't run**: Cowork writes the same points by hand. Pages that it
  has to write itself are replaced on the PC, so nothing stands there twice.
- **Files are missing after an upload**: only these are offered again, without
  another summary.
- **A saved project has an open finding that the new rules no longer report**: the
  next cycle settles it in the review, and nobody has to decide about it.
- **A page has text that a person added**: it stays, below the generated part. If
  it names a finding, the check says where, and the person decides about it.
- **A question on the sheet is wrong**: the question itself is corrected.
- **A source location is a long text with many slashes**: it's checked at once.
- **A first conversation without a solution**: no page says that a requirement
  has no part of the solution yet.
- **A technology is decided, but no part of the solution is designed**: the status
  page says so in one line, with the number of mandatory requirements that wait for
  it. There is no finding per requirement.
- **A product under another common name** in the source, for example "M365
  Copilot" or a plural: not reported.

## Requirements

### Functional Requirements

- **FR-001**: Directly before the files of a cycle are uploaded, one card shows
  the short summary and the full target folder, however the round ended.
- **FR-002**: The summary names, in this order: contradictions between sources
  with both statements and who can settle them, open questions with who can know
  the answer, the decisions with their state, the mandatory requirements, and
  the next meeting. References come last.
- **FR-003**: The summary comes only from the stored project. It doesn't depend
  on the current date, the computer or a folder.
- **FR-004**: The Stop or Continue card names contradictions first.
- **FR-005**: States of findings, dates of meetings, counts, approvals and
  waiting decisions appear only in generated parts. The cycle summary, the
  question sheet and the context summary are generated completely.
- **FR-006**: The check before the last review names every place where own text
  of the brief or the meeting pack mentions a finding.
- **FR-007**: Every page that shows the next meeting shows its current date.
- **FR-008**: A sentence in the brief, or a text of an option, that names a
  product and cites evidence is reported if none of that evidence names the
  product.
- **FR-009**: The reviewer compares every cited statement about the solution
  strategy, the decisions and the options with the words of the evidence. A
  statement without such support becomes an assumption or something to check.
- **FR-010**: The status page has one list of what is open: what it is, who can
  settle it, what it means, reference.
- **FR-011**: Every finding of the automatic checks names the requirement,
  question, component, decision or source in its own words. All pages use this
  wording.
- **FR-012**: A mandatory requirement without a part of the solution is reported
  only once there is a component inside the solution. Before that, if there is
  already a decision, the status page says in one line that the parts aren't
  designed yet and how many mandatory requirements wait for that.
- **FR-013**: The summary separates blocking findings from other findings. The
  sentence about the questions says when one was skipped. The cycle lists the
  sources that were added. A project without a Workspace isn't told to check one.
- **FR-014**: After the date of a meeting is set, the result says that it's only
  in the work folder until the cycle is saved.
- **FR-015**: All skill texts together get shorter.
- **FR-016**: Saved projects stay usable, and text that a person added to a page
  stays. The context summary is the exception: like the backlog it is written
  anew each time, and the page says so. An earlier version, which a skill wrote
  from the evidence, is replaced once.
- **FR-017**: Checking a source location stays fast, however long the text is.

### Key Entities

- **Short summary**: the text of FR-002 for one state of a project.
- **Generated part**: a page or a part of it that is written from the registers.
- **Open point**: a contradiction, waiting decision, finding or question that
  somebody still has to settle.

## Success Criteria

### Measurable Outcomes

- **SC-001**: With the registers of the live test, the card before the upload
  names the contradiction of 7 and 14 days first.
- **SC-002**: After a finding is resolved, a date is set and a question is
  answered late, all pages of the saved cycle agree.
- **SC-003**: With the brief of the live test, the review reports the sentence
  about Dataverse and no other sentence.
- **SC-004**: On the status page of the live test, IDs and names of checkpoints
  stand only in the last column.
- **SC-005**: The skill texts are shorter than the 511,733 characters of today.

## Scope and non-goals

- Only the Cowork Workbench under `cowork/architecture-workbench/`.
- The steps on the PC belong to #468: the terminal, the commands, the import,
  the final confirmation and the message about folders that can be deleted. It
  shows the same short summary.
- The slide outline keeps its written content.
- No package, no installation. Another session does the live test.

## Assumptions

- Cowork shows the text of a card completely, as in the live tests.
- A person can read about five named questions on a card.
