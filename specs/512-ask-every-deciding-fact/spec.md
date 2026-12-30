# Feature Specification: Ask for every deciding fact before a round ends, or name it

**Issue**: #512

**Feature Branch**: `marvinbuss-ask-every-deciding-fact`

**Created**: 2026-12-30

**Status**: Draft

**Input**: Issue #512, "Cowork Workbench: ask for every deciding fact before a round ends, or name it"

## Observed and expected

The live run of 2026-12-30 used the build from commit `5337906e`. Nobody was asked
for a technology, and every recorded decision was right.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | `claims-check`, first cycle: five questions, but neither the approved AI model nor how predictable the steps are. Two of the five decided nothing: a fixed date and the clerks' sign-in | The facts that decide come first |
| 2 | The round ended with "no further question could be asked now". The brief says "Not yet known" | A fact that stays open is named: what is missing, who can know it, which technology it decides |
| 3 | The same in a first conversation with few notes | The same |
| 4 | `bike-library`: "fixed rules or free text?" was never asked, and nothing says that the solution needs no AI | The result "no AI needed" is said |
| 5 | Cowork offered a question, and after "Yes" the cycle was closed for questions | Only a question that the cycle can still take is offered |
| 6 | `no-technology-question` fails for the card about Microsoft's documentation | It fails only for a question that asks for a technology |

#473 made the Workbench ask for what a **recorded** decision waits for. In these
cases there was no recorded decision yet, so nothing was known to be missing.

```sdd-scope
{
  "repair": false,
  "expected": "Before a round ends by itself, every fact that can rule out a technology is known, was asked, or is named with who can know it and which technology it decides. No question asks for a technology.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People get other questions first and read what is still missing."},
    "intentChanged": {"value": "yes", "fact": "A round no longer ends by itself while a deciding fact is neither known nor asked, also without a recorded decision."},
    "interaction": {"value": "yes", "fact": "The order of questions, the cards for the end of a round and before the upload, and the brief change."},
    "interface": {"value": "yes", "fact": "The start of a round takes two new arguments, and a question has one new optional field."},
    "data": {"value": "yes", "fact": "A question stores which deciding fact it asks for, and a cycle stores which technologies its round is about."},
    "access": {"value": "no", "fact": "Folder access, locks and approvals stay as they are."},
    "security": {"value": "no", "fact": "No source, site or permission is added."},
    "privacy": {"value": "no", "fact": "No further personal data is stored or shown."},
    "breaking": {"value": "no", "fact": "Both new fields are optional; saved projects stay valid without conversion."},
    "destructive": {"value": "no", "fact": "No statement, answer or decision is deleted."},
    "irreversible": {"value": "no", "fact": "Reverting the change restores the earlier order and texts."}
  }
}
```

Acceptance scenarios: a round about the AI platform asks for the approved model and the predictability of the steps before anything that decides nothing; it can't end by itself while such a fact is neither known nor asked; a fact that stays open is named in the conversation, on the card and in the brief with who can know it and what it decides; if fixed rules are enough, the text says that no AI is needed; no question is offered after the last review of a cycle; the two example projects fail when a deciding fact is neither asked nor named.

## Clarifications

The issue settles the behavior, so there was no question to ask. The
[ledger](gates.md) records the scan.

Visual decision: no new visual; an undecided technology uses the block for a decision that was approved in #473, as shown in [contracts/cli.md](contracts/cli.md)

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Be asked what decides (Priority: P1)

A person describes a project in a few notes.

**Why this priority**: The Workbench can only decide on its own if it asked the
right questions.

**Independent Test**: Run `claims-check` from its notes.

**Acceptance Scenarios**:

1. **Given** a round about a technology, **when** a fact is open that can rule out
   a candidate, **then** it's asked before every question that decides nothing,
   whoever it was meant for.
2. **Given** a fact that already stands in the notes or was answered, **then**
   it isn't asked.
3. **Given** a deciding fact without any question, **when** the round would end by
   itself, **then** the Workbench is told which fact it is, and the round goes on.
4. **Given** the person has stopped, **then** nothing more is asked.
5. **Given** the last review of the cycle is done, **then** no question is offered.

### User Story 2 - Know what is missing (Priority: P1)

The person doesn't know an answer, or stops.

**Why this priority**: "Not yet known" helps nobody to prepare the next meeting.

**Independent Test**: Answer every question of `claims-check` with "I don't know yet".

**Acceptance Scenarios**:

1. **Given** open deciding facts, **when** the card at the end of a round, the card
   before the upload or section 4 of the brief is shown, **then** it names each
   technology that isn't decided, each missing fact and who can know it.
2. **Given** a deciding fact that nobody was asked for, because the person stopped,
   **then** it's named, too.
3. **Given** fixed rules are enough, **then** the same places say that the
   solution needs no AI, and why.

### Edge Cases

- **A technology is already decided or prescribed**: the round isn't about it.
- **A technology is decided as final during the round**: its other facts no longer
  hold the round open. A provisional decision doesn't end the search for facts.
- **The round is about no technology**: the skill says so once, and nothing changes.
- **One question answers part of a fact** ("one approved model", but not which):
  the fact is open while any of its questions was never asked, also if a source
  gives the other part.
- **A question goes to somebody else after "I don't know yet"**: it counts as asked.
- **A draft without Python**: it has to state the technologies of its round, too. The
  check on the PC refuses it otherwise.
- **Cycles without a round, and cycles that are already saved**: as before.
- **The next cycle has no round, or one about no technology**: what is still missing
  from the last round about a technology stays named.
- **All slots are used**: Stop or Continue comes first, as today.

## Requirements

### Functional Requirements

- **FR-001**: A round states which of the four technologies it's about: AI platform,
  runtime, data store, integration, or none.
- **FR-002**: For these technologies, a fact that can rule out a candidate is open
  until it's known from a source or an answer, or was asked.
- **FR-003**: While such a fact is open, only its question is asked, whatever its
  depth level and audience. A round with an open one doesn't end by itself, and
  the Workbench names the facts that have no question yet.
- **FR-004**: The check before the last review and before a save refuses a round that
  left such a fact open, unless the person stopped.
- **FR-005**: The card at the end of a round, the card before the upload, section 4 of
  the brief and the text about decisions name each of these technologies without a final
  decision, with its missing facts and who can know them.
- **FR-006**: If the topic AI doesn't apply, the same places say that the solution uses
  no AI, with the recorded reason and its source.
- **FR-007**: After the last review that the cycle allows, no question is offered.
- **FR-008**: The example projects `claims-check` and `sparse-first-call` fail if a
  deciding fact is neither known, asked nor named.
- **FR-009**: `no-technology-question` accepts a card about sources and a question
  about what a licence or plan includes, and still fails for a question that asks for
  a technology, also if its answers mention licences.
- **FR-010**: Saved projects stay usable without conversion.

### Key Entities

- **Deciding fact**: a fact of the shared list in `technology-decisions.md` that can
  rule out a candidate, named by its code in the question bank.

## Success Criteria

### Measurable Outcomes

- **SC-001**: With the questions of the live run, the first cycle of `claims-check`
  can't end by itself, and the message names the approved model and the
  predictability of the steps.
- **SC-002**: With every answer "I don't know yet", the cards and the brief of
  `claims-check` name each missing fact and who can know it.
- **SC-003**: Both example projects fail for the live run's drafts and pass with the
  facts asked or named.
- **SC-004**: No text asks a person to choose a technology, and all skill texts together
  aren't longer than before.

## Scope and non-goals

- Only `cowork/architecture-workbench/`.
- #514 (shorter cards, next step) follows separately. #513 and #515 change pages; the
  status page stays as it is here.
- The Workbench doesn't judge whether an answer is right or complete.

## Assumptions

- The facts of the shared list that rule out a candidate are the ones that decide.
  The others help to compare and don't hold a round open.
