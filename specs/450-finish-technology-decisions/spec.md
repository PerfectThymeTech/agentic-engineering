# Feature Specification: A technology decision becomes final when its facts are there

**Issue**: #450

**Feature Branch**: `marvinbuss-final-technology-decision`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #450, "Cowork Workbench: a technology decision stays provisional although its facts are there"

## Observed and expected

The live test of 2026-12-29 used synthetic data and the build from commit
`c98a9416`. The technology was right in all four example projects, but no
decision became final.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | `service-desk`: both missing facts arrive in a written note. The question stays open, because "a real person has to confirm" what the note says | The note answers the question |
| 2 | `handbook-helper` and `claims-check`: every deciding fact is there, but no decision can be recorded, because other topics of the project are still thin | The decision depends only on its own facts |
| 3 | Every page of public product documentation needs its own approval | One approval per project for the maker's official documentation |
| 4 | A test agent can never reach a final decision, and its approvals were recorded under the owner's name | In a test project its answers count, under the name of a test agent |
| 5 | The brief says "No decision points or ADRs yet" next to three stored decisions | No page says so when there are decisions |
| 6 | A decision names a missing fact in its text but formally depends on another one | Text and conditions are the same |
| 7 | The conversation shows a summary: the deciding facts were in 1 of 11 answers | The conversation shows the stored text |
| 8 | An open approval of sources is called CP6 on the status page and CP1 elsewhere | One name for one open decision |
| 9 | Two example projects can't become final with their own fact sheets | Each fact sheet has all deciding facts |

```sdd-scope
{
  "repair": false,
  "expected": "A technology decision becomes final as soon as its own facts are there, whether a person said them, answered a card or provided them in a file, and every page and the conversation show the same stored text.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People see final decisions, the stored decision text in the conversation and one approval for public documentation."},
    "intentChanged": {"value": "yes", "fact": "Three deliberate rules change: a written fact closes a question, a test agent's answers count in a test project, and one approval covers all official documentation pages of a project."},
    "interaction": {"value": "yes", "fact": "The source card offers one approval for the whole project, and the conversation shows the stored decision text instead of a summary."},
    "interface": {"value": "yes", "fact": "Three helper commands get an optional argument or input form, and one prints the decision texts; only the free text for a new decision no longer takes the parts that the helper writes."},
    "data": {"value": "yes", "fact": "An answer can name the evidence behind it, a decision its deciding facts, and an approval can cover official documentation; all are additions."},
    "access": {"value": "no", "fact": "Folder access, locks, mapping evidence and the named confirmation of a save stay as they are."},
    "security": {"value": "no", "fact": "Public pages stay untrusted data and the check of search terms is unchanged; the approval covers a fixed list of three official sites, can be withdrawn and permits reading only."},
    "privacy": {"value": "no", "fact": "No project content is sent to a public site, and no further personal data is stored."},
    "breaking": {"value": "no", "fact": "Existing projects, answers, approvals and decisions stay valid without conversion; earlier test proposals stay proposals."},
    "destructive": {"value": "no", "fact": "Nothing is deleted; only the generated parts of the brief are rewritten, as today."},
    "irreversible": {"value": "no", "fact": "Reverting the change restores the earlier rules; every new entry is an ordinary dated answer or approval."}
  }
}
```

Acceptance scenarios: a fact from a note answers its question; a decision is final when its own facts are there, also in a thin project; its text and its conditions name the same missing facts; the conversation and the brief show the stored text; one approval covers the official documentation; a test agent takes a test project to an accepted decision and a save, and a real project refuses that save.

## Clarifications

### Session 2026-12-29

The options are in [questions.md](questions.md). The [ledger](gates.md) records
who decided.

- Q: Does a decision become final in a project that is still thin? A: Yes. It
  depends only on its own facts. While one is missing in a thin project, it
  stays a direction in text (P450a Q1: A).
- Q: Is a decision final while the documentation doesn't confirm a product fact?
  A: No, but only if another option would win without this fact. The decision
  names the fact and what was looked for. Everything else is listed as something
  to check before the acceptance (P450a Q2: A, narrowed by the answer).
- Q: Which sites does one approval cover? A: learn.microsoft.com without its
  forum, support.microsoft.com and azure.microsoft.com (P450a Q3: A).
- Added with the answers: one check before the save is enough for names of test
  agents in real projects. The helper writes the brief's sections about
  decisions; older text there is labelled as earlier and isn't repaired.

Visual decision: no new visual; the decision text keeps the block and reading order approved in #425 (P425a Q4), and only who writes its first line, the deciding facts and the missing facts changes

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Get a final decision (Priority: P1)

A person has given everything that decides the technology. The Workbench
decides, says so, and only the acceptance by a named person is left.

**Why this priority**: This is the part that is still missing from #425.

**Independent Test**: Give the facts of each example project once as answers
and once as a note.

**Acceptance Scenarios**:

1. **Given** an open question, **when** a file that a person provided contains
   the fact, **then** the question is answered with the statement, its author,
   its date and its source, and it isn't shown as an answer in the conversation.
2. **Given** a project in which all facts of one technology decision are there
   but other topics are thin, **when** the Workbench decides, **then** that
   decision is recorded as final. The rest of the design stays open.
3. **Given** a provisional decision, **when** its last missing fact arrives,
   **then** the Workbench decides again in the same run, and the mark is gone.
4. **Given** a decision whose text names a missing fact, **when** any page or
   check lists its conditions, **then** it lists the same facts.
5. **Given** an answer that rests on a file, **when** that statement is replaced
   or contradicted, **then** the fact is missing again. An accepted decision
   stays in force, can still be saved, and the review reports what changed.

### User Story 2 - Read the decision (Priority: P1)

A person asks which technology it is and why.

**Why this priority**: People act on what they read in the conversation.

**Independent Test**: Compare the shown text with the stored text and the brief.

**Acceptance Scenarios**:

1. **Given** a stored decision, **when** Cowork shows it, **then** it is the
   stored text, unchanged: the technology, why, the deciding facts, what is
   missing and what would change it.
2. **Given** a stored decision, **when** somebody opens the brief at any point
   of the cycle, **then** it shows that decision and never says that there is none.

### User Story 3 - Approve product documentation once (Priority: P2)

A person allows the Workbench to read the maker's official documentation.

**Why this priority**: Without it, each page costs one more question.

**Independent Test**: Approve once, use two pages in two cycles.

**Acceptance Scenarios**:

1. **Given** no approval yet, **when** the first official page is needed,
   **then** one card offers to approve this documentation for the whole project.
2. **Given** that approval, **when** further official pages are used, **then**
   nobody is asked, and each page is listed with title, address and date.
3. **Given** any other page or source, **when** it is needed, **then** it needs
   its own approval as today.
4. **Given** the approval, **when** a person withdraws it, **then** no further
   page is included without asking.

### User Story 4 - Test the whole way (Priority: P2)

A test agent runs a test project up to an accepted decision and a save.

**Why this priority**: Otherwise a live test can't check the last step.

**Independent Test**: Run `service-desk` with a test agent only.

**Acceptance Scenarios**:

1. **Given** a test project, **when** a test agent answers or approves,
   **then** it counts, and every place that names who did it says "Test agent".
2. **Given** a test project, **when** somebody opens any of its pages, **then**
   the page says that it is a test.
3. **Given** a real project, **when** a cycle with a test agent's name or answer
   is to be saved, **then** the save is refused, also when it came from another
   chat, a draft or an edited file, or when the test agent confirms the save.

### Edge Cases

- **"You choose"**: a choice that a person left to the Workbench is still only
  a suggestion for facts. It doesn't count.
- **The note is unclear or an inference**: it doesn't answer the question.
- **Two sources contradict each other**: the question stays open until the
  conflict is settled.
- **The file names no author**: the source stands in for the author.
- **Several questions rest on one note**: each one names its own statement.
- **Official documentation doesn't answer it or can't be read**: if another
  option would win without this fact, the decision names it as missing, says
  what was looked for, and stays provisional. Otherwise it's final and lists the
  fact as something to check before the acceptance.
- **A page on an official site that users write**, such as a question and answer
  forum: it needs its own approval.
- **A first conversation with few facts**: unchanged. The provisional direction
  is text, without options.
- **An early technology decision**: discovery goes on in the same cycle, no
  further architecture views are demanded for it than the context view, and the
  later first design still gets its options and views.
- **A decision without any recorded fact**: refused. "Nothing is missing" needs at
  least one fact that counts.
- **The brief already has text in the sections about decisions**, from an older
  version or as the direction of a first conversation: it stays, below a line
  that says that it was written earlier.
- **A test agent's name in a real project**: it can stand in the private working
  copy, where it's visible. The save is refused, so it never reaches the record.
- **A test project from an earlier version**: its suggestions stay suggestions
  until they are answered again.

## Requirements

### Functional Requirements

- **FR-001**: One rule decides whether a fact counts, and every check uses it.
  It counts when a person said it in the conversation, answered it on a card or
  provided it in a file. A suggestion that nobody confirmed, an assumption and
  an inference don't count.
- **FR-002**: An answer from a file shows the statement, author, date and
  source, and is never shown as said in the conversation. It counts only as
  long as the statement is current and not contradicted.
- **FR-003**: A technology decision is final when it names at least one deciding
  fact and none of its own facts is missing. Open topics elsewhere in the
  project don't keep it provisional.
- **FR-004**: When the last missing fact arrives, the Workbench decides again in
  the same run. The review reports a decision that is still provisional
  although nothing is missing.
- **FR-005**: The deciding and the missing facts in the decision text are the
  recorded facts and conditions of the decision. They come from one source and
  are always the same.
- **FR-006**: A product fact is a missing fact only if another option would win
  without it. The decision then says what was looked for. Every other unconfirmed
  product fact, and every open question that concerns only the acceptance, is
  listed as something to check before the acceptance and doesn't keep the
  decision provisional.
- **FR-007**: In a test project, answers and approvals of a test agent count at
  every checkpoint.
- **FR-008**: A test agent is always named as such, and every page of a test
  project says that it is a test.
- **FR-009**: The record of a real project contains no answer, approval or name
  of a test agent, whichever way it arrives. This is checked before each save.
- **FR-010**: One approval per project covers public product documentation on a
  short fixed list of official sites. It can be given on a card or in the
  person's own words, and withdrawn.
- **FR-011**: Every page that is used is listed with title, address and date.
- **FR-012**: Every other source keeps its own approval.
- **FR-013**: No page says that there are no decisions when there are some. Text
  that was written before the first decision is labelled as earlier.
- **FR-014**: The conversation shows the stored decision text unchanged.
- **FR-015**: An open decision has the same name on every page. A checkpoint is
  named only when that checkpoint is waiting.
- **FR-016**: The fact sheets of the four example projects contain every fact
  that their decisions need, without naming a technology as an answer.
- **FR-017**: Existing projects stay usable. Their answers, approvals and
  decisions keep their meaning.

### Key Entities

- **Fact**: something that counts under FR-001, with who said it and where.
- **Missing fact**: a question or product fact that a decision waits for.
- **Documentation approval**: a person's permission to read the listed official
  sites in this project.
- **Test agent**: whoever acts for people in a test project.

## Success Criteria

### Measurable Outcomes

- **SC-001**: All four example projects reach final decisions, once with the
  facts as answers and once as a note, also while other topics are thin.
- **SC-002**: One example project runs from start to save with a test agent
  only, and its record names no real person as the one who answered or approved.
- **SC-003**: Two official pages in two cycles need one approval.
- **SC-004**: In every state of a decision, the missing facts in the text equal
  its conditions.
- **SC-005**: A technology decision needs no question about technology, as today.

## Scope and non-goals

- Only the Cowork Workbench under `cowork/architecture-workbench/`.
- Saving, importing and the commands for the PC belong to #455.
- The rule that an incomplete decision text only causes a warning stays (#436).
- Decisions about rules and risks stay with a person.
- No package, no installation. Another session does the live test.

## Assumptions

- Cowork can search and read public pages, as in the live test.
- Cowork can still shorten a text that it is told to show unchanged. The live
  test checks this; the helper can't enforce it.
