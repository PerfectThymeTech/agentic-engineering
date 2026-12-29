# Feature Specification: The Workbench asks what is needed and decides the technology

**Issue**: #425

**Feature Branch**: `marvinbuss-workbench-decides-technology`

**Created**: 2026-12-28

**Status**: Draft

**Input**: Issue #425, "Cowork Workbench: ask what the solution needs, and decide the technology itself"

## Observed and expected

Both live tests of the bike library (a volunteer group without an IT team)
used synthetic data. Row 6 and 7 come from the project files of the test on
2026-12-28.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | "How should the finder run?" with three products as choices | The Workbench asks who looks after it and how complex the steps are, and decides |
| 2 | "Where should mechanics' skills and availability be kept?" with a spreadsheet, a list and a database | It asks who maintains the data and how it's connected, and decides |
| 3 | "Do you confirm Power Automate cloud flows ... as the runtime?" | It shows its decision with the reason. Nobody has to confirm it |
| 4 | The question bank asks where AI models run and names three platforms | It asks which rules apply to the AI model |
| 5 | A person must select one of three options, also when the answers already settle it | The Workbench selects, and a person can object |
| 6 | "Should the finder use AI or agent behavior at all?" | It asks whether the solution has to understand or write free text, or to judge cases that rules can't describe, and decides |
| 7 | The project notes list runtime and data store as "not decided yet by the technical lead", and both notes became questions | It treats such a note as a decision that it has to make |

```sdd-scope
{
  "repair": false,
  "expected": "The Workbench asks for the facts that separate the candidate technologies, decides the technology itself and shows what decided it.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People in Cowork and readers of the meeting sheet see different questions and a decision instead of a choice."},
    "intentChanged": {"value": "yes", "fact": "Today a person selects every option at CP3 and arch-options never decides; for technology the Workbench now selects."},
    "interaction": {"value": "yes", "fact": "Question cards change, technology choices disappear and a short decision text appears in the conversation and on pages."},
    "interface": {"value": "yes", "fact": "The helper command that records a selection accepts a decision of the Workbench with its reason and an objection."},
    "data": {"value": "yes", "fact": "A decision point stores who decided, the reason and objections; existing records stay valid."},
    "access": {"value": "no", "fact": "Folder access, locks, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call changes; the named approvals for decision records and saving stay as they are."},
    "privacy": {"value": "no", "fact": "Objections are stored in the project record like every other answer; all test data is synthetic."},
    "breaking": {"value": "no", "fact": "Helper and skills ship in one package, earlier selections by people stay valid, and existing records need no migration."},
    "destructive": {"value": "no", "fact": "Nothing is deleted; replaced questions and earlier selections stay in the history."},
    "irreversible": {"value": "no", "fact": "Reverting the change restores the earlier texts and checks; a person can overrule every decision."}
  }
}
```

Acceptance scenarios: no question asks for a technology; the deciding facts lead to a decision with its reason; a missing fact makes it provisional; an objection is recorded with its outcome; three example projects lead to three AI platforms and a fourth to none.

## Clarifications

### Session 2026-12-29

The options are in [questions.md](questions.md). The [ledger](gates.md) records
who decided.

- Q: Which decisions does the Workbench make itself? A: Every technology
  decision. Rules and risks stay with a person at CP3 (P425a Q1: A).
- Q: What if a person names a technology on their own? A: It's their
  requirement and binds the decision. The Workbench says what follows from it
  (P425a Q2: A).
- Q: Does the Workbench name a technology in a first conversation with few
  facts? A: Yes, as a provisional direction in text with the missing facts,
  without options, decision record or target architecture (P425a Q3: B).
- Q: How does a decision look? A: One short text block with the decision first,
  then why, the deciding facts and what would change it (P425a Q4: A).
- Q: Is a diagram needed? A: No (P425a Q5: B).
- Added with the answers: whether AI is needed at all is a technology decision,
  too. The bike library becomes the fourth example project. Questions about the
  identity that a solution uses ask for the need behind it.

Visual decision: one short text block with the decision first, P425a Q4

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Answer questions about needs, not products (Priority: P1)

A person who knows the users, data, rules and budget works with the Workbench.
They are asked only what they know.

**Why this priority**: This is what went wrong in both live tests.

**Independent Test**: Read every question of the question bank, and run a
conversation. No question asks for a choice between technologies.

**Acceptance Scenarios**:

1. **Given** any project, **when** the Workbench asks a question, shows a card
   or prepares a meeting sheet, **then** none of them asks to choose, confirm
   or rank a product or a technology.
2. **Given** an answer that already contains a deciding fact, **when** the
   Workbench prepares the next question, **then** it asks only for the facts
   that are still missing.
3. **Given** a question about a deciding fact, **when** the person asks for an
   explanation, **then** it says in plain language what the answer changes.
4. **Given** a person in the conversation who doesn't know a deciding fact,
   **when** they say so, **then** the question goes to the person who can know
   it.

5. **Given** a source that lists a technology as undecided, **when** the
   Workbench reads it, **then** it decides this itself from the facts and
   doesn't turn it into a question.

### User Story 2 - Get a decision with its reason (Priority: P1)

The person gets a technology decision that they can understand and pass on.

**Why this priority**: Deciding is what people expect from the Workbench.

**Independent Test**: Run the four example projects with their fact sheets.

**Acceptance Scenarios**:

1. **Given** all deciding facts, **when** the Workbench compares the
   candidates, **then** it selects one and shows in short sentences what it
   chose, why, which facts decided it and what would change it.
2. **Given** a missing deciding fact, **when** the Workbench shows the
   decision, **then** it is marked as provisional, names the missing fact and
   says what depends on it.
3. **Given** a provisional decision, **when** the missing fact arrives,
   **then** the Workbench decides again and the mark disappears.
4. **Given** the three example projects, **when** only their facts are
   answered, **then** they lead to an agent in Microsoft 365 Copilot, to
   Copilot Studio and to Microsoft Foundry.
5. **Given** a solution for which fixed rules are enough, such as the bike
   library, **when** the Workbench decides, **then** it uses no AI and still
   decides the runtime and the data store. It says why there is no AI if a
   person or a source brought it up.

### User Story 3 - Object, or prescribe a technology (Priority: P2)

A person disagrees with a decision, or says that a technology is prescribed.

**Why this priority**: People stay in control without having to choose first.

**Independent Test**: Object to a decision twice, once with a reason that
changes it and once with one that doesn't.

**Acceptance Scenarios**:

1. **Given** a decision, **when** a person objects, **then** their words, their
   name and the outcome are recorded: the decision changes, or it stays with a
   reason.
2. **Given** a person who names a technology on their own, **when** the
   Workbench decides, **then** it treats this as that person's requirement and
   names it among the deciding facts.
3. **Given** a decision of the Workbench, **when** its decision record is to be
   accepted or the cycle is to be saved, **then** a named person still does
   both.

### Edge Cases

- **A fact rules out a candidate**: it can't win, however well it does
  otherwise. A prescribed technology rules out all others.
- **Two candidates fit equally**: the one that is simpler to run wins, and the
  decision says so.
- **Nobody mentions AI and rules are enough**: the Workbench shows no decision
  about AI. It may still ask for the need, for example whether the solution has
  to understand free text.
- **No candidate fits**: the Workbench names the facts that exclude each other
  and asks which of them can change. It doesn't ask for a technology.
- **Documentation doesn't confirm a capability**: the decision stays
  provisional and names what is unconfirmed.
- **An existing project has an open technology question**: it isn't asked
  again. The question about the deciding fact replaces it, and the old one
  stays in the history.
- **An existing project has a selection by a person**: it stays valid.
- **A fact question has to name products**: allowed for licences that people
  have, tools that they use today and technologies that are prescribed.
- **An accepted decision record gets an objection**: the accepted record and its
  comparison stay in force, and don't become provisional, until a named person
  accepts its successor.
- **Somebody objects in a first conversation with few facts**: their statement is
  recorded with their name, and the brief says what follows from it.
- **The helper isn't available** (chat-only draft): the decision text is the
  same, and it's marked as not yet recorded.

## Requirements

### Functional Requirements

- **FR-001**: No question, card or meeting sheet may ask anybody to choose,
  confirm or rank a product or a technology. This covers whether AI is used at
  all, AI platforms, runtimes, data stores and integration services. It also
  holds when a source lists a technology as undecided.
- **FR-002**: For each of these four decisions, one shared list names the
  candidates and the facts that separate them. "No AI" is the first candidate
  for the AI platform. Questions and decisions use the same list.
- **FR-003**: The Workbench asks only for deciding facts that the project
  doesn't contain yet. An unknown fact goes to the person who can know it.
- **FR-004**: Questions about deciding facts use plain language. Their
  explanation says what the answer changes. They name products only to ask for
  a fact: existing licences, tools in use or prescribed technologies.
- **FR-005**: When the deciding facts are there, the Workbench selects the
  technology itself. It shows what it chose, why, which facts decided it and
  what would change it.
- **FR-006**: While a deciding fact is missing, the Workbench names it, says
  what depends on it and works with a decision that is marked as provisional.
  In a first conversation with few facts, the provisional direction appears
  only as text, without options or a target architecture.
- **FR-007**: A person can object at any time. Their words, their name, the
  time and the outcome with its reason are recorded, also when the decision
  stays.
- **FR-008**: A technology that a person names on their own is recorded as
  their requirement and binds the decision. If it conflicts with other facts,
  the Workbench says what follows from it.
- **FR-009**: The record shows a decision of the Workbench as its own, never as
  a person's choice or approval.
- **FR-010**: Accepting a decision record (CP5) and confirming the save (CP8)
  stay with a named person. A provisional decision can't be accepted.
- **FR-011**: Decisions that aren't about technology, such as accepting a risk,
  stay with a person as today.
- **FR-012**: Statements about what a product can do come from current public
  documentation. The shared list says what to look up and states no limits,
  prices or licence terms.
- **FR-013**: Existing projects stay usable. Selections that a person made stay
  valid, and open technology questions are replaced by questions about facts.
- **FR-014**: Four example projects with fact sheets are part of the test data:
  one for each of the three platforms, and the bike library without AI. The
  fact sheets name no technology as an answer.

### Key Entities

- **Deciding fact**: something people know about their users, data, rules,
  skills or budget that separates candidate technologies.
- **Candidate**: a technology that can fulfil the need, with the facts that
  exclude it and what to check in the documentation.
- **Decision**: the chosen candidate, who decided, the reason, the deciding
  facts, what would change it and whether it is provisional.
- **Objection**: a person's words against a decision, with the outcome.

## Success Criteria

### Measurable Outcomes

- **SC-001**: 0 questions in the question bank offer technologies as answers.
- **SC-002**: Three example projects lead to three different AI platforms, and
  the bike library to none, with 0 questions about a technology.
- **SC-003**: Every decision of the Workbench names its reason, at least one
  deciding fact and what would change it.
- **SC-004**: 100% of recorded objections have a name, the person's words and an
  outcome with a reason.
- **SC-005**: 0 decisions of the Workbench appear as a person's choice or
  approval in the project record.
- **SC-006**: In the live test, a person without technical knowledge gets a
  technology decision and never has to name or confirm one.

## Scope and non-goals

- Only the Cowork Workbench. The Spec Kit skills and everything in `.github/`
  stay as they are.
- Questions that ask how something is built, although they are not about one of
  the four technologies, are reworded only where the answer is really a need.
- No price or licence calculation.
- No new package version, build or installation. Another session does the live
  test.

## Assumptions

- The person in Cowork knows the project at least partly. They don't have to be
  a technical expert.
- Three options per decision stay the rule. They show what was compared.
- Existing rules for a first conversation with few facts stay, apart from the
  provisional direction in FR-006.
