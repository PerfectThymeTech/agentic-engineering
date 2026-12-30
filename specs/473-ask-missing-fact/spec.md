# Feature Specification: Ask for the missing deciding fact, and show decisions in a readable text

**Issue**: #473

**Feature Branch**: `marvinbuss-ask-missing-fact`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #473 and its comment, "Cowork Workbench: ask for the missing deciding fact, and show decisions in a readable text"

## Observed and expected

The live test of 2026-12-29 used four example projects with synthetic data and
the build from commit `997c8c08`. The technology was right in all four, and no
card asked for one.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | `claims-check`: the choice depends on the approved AI model. The question about it was never put to the person, because it was marked for somebody else. The summary said that no questions remain | The person is asked. If they don't know it, the decision stays provisional and says who can know it |
| 2 | `claims-check`: the runtime was provisional because of a question (Azure foundation) that leads to no other technology in its own comparison | Only a fact that can change the choice keeps a decision provisional |
| 3 | The example projects count a provisional decision as decided, and `claims-check` has no answer about the model | They know which decision must be final or provisional, and when |
| 4 | "Deciding facts" is one very long line that repeats whole questions. One check stands there twice, joined by ".;". The conversation leaves the part out | One short fact per line, nothing twice |
| 5 | "Provisional, no decision yet" stands right below four decisions | No page says that there is no decision when there is one |
| 6 | The card "Is finding F-002 resolved?" has no answer for "yes" and demands an exact phrase | A plain "yes" is enough |
| 7 | The status page only counts records, also replaced ones. The start page speaks of accepted decisions when none is accepted | The status page names each decision with its technology and state |
| 8 | An objection shows a code as its outcome, ends with "..", and repeats the whole reasoning | The outcome is the name, once |
| 9 | After a partial answer, a contradiction names nobody who can settle it, and its question is listed a second time | The follow-up question belongs to the contradiction |

```sdd-scope
{
  "repair": false,
  "expected": "As long as a technology decision waits for a fact that nobody was asked for, the Workbench asks for it. Only a fact that can lead to another technology keeps a decision provisional, and the decision text shows one short fact per line and nothing twice.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People get other questions and read other texts and cards than before."},
    "intentChanged": {"value": "yes", "fact": "A round also asks for a missing deciding fact that somebody else would normally answer, an open question that leads to no other technology no longer keeps a decision provisional, and the direction of a first conversation goes away once there is a decision."},
    "interaction": {"value": "yes", "fact": "The round of questions, the finding card, the decision text and the status page change."},
    "interface": {"value": "yes", "fact": "Results of existing helper commands get one field, and one card gets other answers; no command or argument is added."},
    "data": {"value": "yes", "fact": "The finding card stores a new answer code; stored decisions, facts and answers keep their form."},
    "access": {"value": "no", "fact": "Folder access, locks and the named confirmation of a save stay as they are."},
    "security": {"value": "no", "fact": "No source, site or permission is added, and a blocking finding is still closed only by a named person."},
    "privacy": {"value": "no", "fact": "No further personal data is stored or shown."},
    "breaking": {"value": "no", "fact": "Saved projects stay valid without conversion."},
    "destructive": {"value": "no", "fact": "No statement, answer or decision is deleted. Only the direction of a first conversation, marked as \"no decision yet\", is replaced by the decision that followed from it; the shared folder keeps its version history."},
    "irreversible": {"value": "no", "fact": "Reverting the change restores the earlier rules and texts at the next refresh."}
  }
}
```

Acceptance scenarios: a decision that waits for a fact is followed by the question for it in the same round, whoever would normally know the answer; without an answer the decision says who can know it and which technology would win otherwise; a question that leads to no other technology keeps nothing provisional; the decision text has one fact per line and nothing twice; the finding card takes a plain yes; the status page names each decision with technology and state; the example projects detect a decision that is final too early or provisional for no reason.

## Clarifications

The issue settles the behavior, so there was no question to ask. The
[ledger](gates.md) records the scan.

Visual decision: no new visual; the decision text keeps the block and reading order approved in #425 and only its lists get one line per fact, as shown in [contracts/cli.md](contracts/cli.md)

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Be asked what decides (Priority: P1)

A person describes a project. One fact that decides the technology is missing.

**Why this priority**: Without the question, a decision waits for something that
nobody knows about.

**Independent Test**: Run `claims-check` without the approved model.

**Acceptance Scenarios**:

1. **Given** a technology decision that waits for an open question, **when** the
   round goes on, **then** this question comes first, whoever it was meant for
   and however deep it is.
2. **Given** a round that already ended by itself, **when** a decision made after
   it waits for a question that nobody was asked, **then** the round goes on
   with it.
3. **Given** the person doesn't know the answer, **when** the decision is shown,
   **then** it's provisional, says who can know it and which technology would win
   otherwise, and the question isn't asked again.
4. **Given** the person has stopped the questions, **then** they are asked
   nothing more in this cycle.
5. **Given** such a question was never asked, **when** the cycle is checked
   before the last review or a save, **then** the check names it.
6. **Given** a question that was meant for somebody else was asked and answered,
   **when** the decision is final and the cycle is saved, **then** the question
   still counts as properly asked.

### User Story 2 - Trust "final" and "provisional" (Priority: P1)

An architect reads whether a decision is final.

**Why this priority**: A decision that is provisional for no reason costs trust.

**Independent Test**: Use the two decisions of `claims-check`.

**Acceptance Scenarios**:

1. **Given** an open question that leads to another technology in the
   comparison, **then** the decision is provisional.
2. **Given** the Workbench wants to record a decision as provisional because of a
   question that leads to no other technology, **then** it's told to name the
   answer that leads there, or to list the question as a check before the
   acceptance. It's never moved silently, so no decision becomes final by
   mistake.
3. **Given** an example project, **when** it's evaluated, **then** a decision that
   is final without its deciding fact, or provisional for no reason, fails.

### User Story 3 - Read a decision (Priority: P1)

A person asks which technology it is and why.

**Why this priority**: The text was too long for the conversation, so the facts
were left out.

**Independent Test**: Show the decisions of the live test.

**Acceptance Scenarios**:

1. **Given** a decision, **when** its text is shown anywhere, **then** each fact is
   one line, an answered question appears as its answer, and nothing stands twice.
2. **Given** an objection, **when** the page shows it, **then** it names the
   technology that applies, once.
3. **Given** a first conversation ended with a direction marked "no decision yet",
   **when** a decision is made, **then** the direction no longer stands on the
   page.
4. **Given** the status page, **then** it names each decision with its technology
   and whether it's provisional, waits for acceptance or is in force.

### User Story 4 - Say yes (Priority: P2)

A person is asked whether a blocking finding is resolved.

**Why this priority**: The natural answer was rejected.

**Independent Test**: Answer "Yes, it is resolved".

**Acceptance Scenarios**:

1. **Given** the last review no longer raises a blocking finding, **when** the
   card appears, **then** its first real answer is yes, and it closes the finding
   under the person's name.
2. **Given** the review still raises it, **then** the card stays as it is.

### Edge Cases

- **All slots of a round are used**: Stop or Continue comes first, as today.
- **The fact arrives in a file or in the request**: the question isn't asked.
- **A thin project**: there is no recorded decision, only a direction in words.
  The order of questions stays as it is; the direction names what is missing and
  who can know it.
- **Several decisions wait for the same question**: it's asked once.
- **A decision of an earlier version waits for a question that leads nowhere**: it
  stays provisional until the question is answered or the Workbench decides
  again. Nothing is reinterpreted.
- **All slots are used and the round had ended by itself**: Continue works.
- **An answer from a file no longer counts**: the question may be asked again, as
  today.
- **An answer that says little alone** ("yes", "few"): the question stays in front
  of it.
- **An accepted decision**: its facts and state don't change, only how they are
  shown.
- **A person writes "Yes, it is resolved" in the free text field**: it counts like
  the choice.
- **A new review arrives between creating and showing the card**: the card's
  answers follow the new review.
- **Text of a person in the sections about decisions**: it stays below its label.
  Only the direction goes away.

## Requirements

### Functional Requirements

- **FR-001**: An open question whose answer a provisional technology decision waits
  for is asked in the round, before all others, whatever its depth level and
  whoever it was meant for. If the person doesn't know the answer, it stays with the role
  that can know it.
- **FR-002**: While such a question was never asked, the round isn't over, and no
  text says that nothing is left to ask. Only the person's Stop ends it.
- **FR-003**: The check before the last review and before a save names such a
  question.
- **FR-004**: A question or product fact keeps a technology decision provisional
  only if the comparison says which answer leads to another option. The Workbench
  must state this when it decides. Every other open question of the decision is
  listed as something to check before the acceptance, and the acceptance waits
  for it.
- **FR-005**: For each missing fact, the decision text says who can know it, which
  technology would win otherwise, and when.
- **FR-006**: The example projects state which decision waits for which fact. The
  evaluation fails for a decision that is final without it, provisional although
  it's there, or provisional because of a question that was never asked.
- **FR-007**: The decision text has one line per fact. An answered question
  appears as its answer, if the answer can stand alone. No fact, question or
  check stands twice.
- **FR-008**: An objection shows its outcome by the name of the technology. Its
  reasoning is shown only if the decision doesn't already show the same.
- **FR-009**: The direction of a first conversation goes away as soon as a
  decision is recorded. Every other earlier text stays below its label.
- **FR-010**: The status page has one line per decision with technology and
  state. A replaced record isn't counted, and no page calls a record accepted
  that isn't.
- **FR-011**: If the last review no longer raises a blocking finding, its card
  offers yes, no and later. A plain yes closes it under the person's name.
- **FR-012**: A contradiction names who can settle it also after a partial
  answer, and its follow-up question isn't listed a second time.
- **FR-013**: The skill for meetings names the pages that it writes itself.
- **FR-014**: Saved projects stay usable. Accepted decisions stay in force.

### Key Entities

- **Missing fact**: an open question or unconfirmed product fact that can lead to
  another technology.
- **Direction**: the provisional text of a first conversation, before there is a
  recorded decision.

## Success Criteria

### Measurable Outcomes

- **SC-001**: `claims-check` without the approved model leads to the question about
  it, and to a final decision after the answer.
- **SC-002**: With the records of the live test, the runtime of `claims-check` can't
  be recorded as provisional because of its question, and the platform can.
- **SC-003**: In the decision texts of the live test, no line has more than one
  fact, and no question is repeated in front of its answer.
- **SC-004**: `evaluate` fails for the live test's draft of `claims-check` and
  passes after the fact.
- **SC-005**: No text asks a person to choose a technology, as today.

## Scope and non-goals

- Only the Cowork Workbench under `cowork/architecture-workbench/`.
- #472 changes the names of test agents, the upload, the review limit, the test
  note, `cycle discard` and the seed data of the examples. Not part of this.
- The status page keeps the number of open questions with a link to the backlog.
- No package, no installation. Another session does the live test.

## Assumptions

- A decision text of about ten short lines is shown completely in the
  conversation. The live test checks this; the helper can't enforce it.
