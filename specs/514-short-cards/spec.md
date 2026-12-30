# Feature Specification: Shorter cards, visible answers and the right next step

**Issue**: #514

**Feature Branch**: `marvinbuss-short-cards`

**Created**: 2026-12-30

**Status**: Draft

**Input**: Issue #514 with its comment, "Cowork Workbench: shorter cards, visible answers and the right next step"

## Observed and expected

Live run of 2026-12-30 with the builds from `5337906e` and `f478f9e9`.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | After a save, the same conversation can't start the next cycle, because it still has the old copies. It found out after three minutes, twice. The closing message only says "Continue architecture design for …" | The closing message says at once to open a new conversation, with the complete sentence |
| 2 | "Which technology will we use, and why?", typed into the upload card, was answered in the grey, folded text. The same happened with a sentence that Cowork refused to add. Then the same card came back | The answer or the refusal is a message of its own |
| 3 | The card before the upload has 192 to 280 words in one block and repeats all open questions, also after a cycle that only corrected a name. It doesn't say what is new, not even an experiment and a video | At most five short lines, and the first one says what this cycle brings |
| 4 | The card for Stop or Continue names neither what comes next nor the target. "Up to 5 more questions" was followed by one | It names both, and the number of questions that really wait |
| 5 | The terminal says that the folders can be deleted, Cowork says to keep them | One statement |
| 6 | "Save C001 first" on a card of Cowork's own, then the upload card | One card for one decision |
| 7 | The terminal warns "DIA-001: source-only, no current render" | It leaves out what only says that no image was made |
| 8 | Four to eight minutes pass before the first card of a cycle | One sentence at the start says what happens |

```sdd-scope
{
  "repair": false,
  "expected": "A card has at most five short lines and says what is new, what is open and where the files go. Whatever a person types into a card is answered in a message that stays visible. After a save, the person knows the sentence for the next conversation.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People read other cards and messages."},
    "intentChanged": {"value": "yes", "fact": "The two process cards no longer list every open question, missing fact and requirement; a message and the terminal have them completely."},
    "interaction": {"value": "yes", "fact": "The cards for the end of a round and before an upload, the terminal and the closing message change."},
    "interface": {"value": "yes", "fact": "Results of four existing commands get one more text field."},
    "data": {"value": "no", "fact": "Nothing else is stored in a project."},
    "access": {"value": "no", "fact": "Folder access, locks and approvals stay as they are."},
    "security": {"value": "no", "fact": "No source, site or permission is added."},
    "privacy": {"value": "no", "fact": "Less is shown, nothing more is stored."},
    "breaking": {"value": "no", "fact": "Arguments, stored data and the line to copy back stay as they are."},
    "destructive": {"value": "no", "fact": "Nothing is deleted."},
    "irreversible": {"value": "no", "fact": "Reverting the change restores the longer cards."}
  }
}
```

Acceptance scenarios: with the records of the live run, the card before the upload has at most five lines and starts with what the cycle brings; the terminal starts with the same two lines and then lists every open point; "Not now" leads to a visible message with every open point and typed text to a visible answer; the card for Stop or Continue names what comes next, the target and how many questions wait; after a save the person reads the sentence for a new conversation; only the terminal says what can be deleted; the terminal doesn't warn about a missing image.

## Clarifications

The issue settles the behavior. Two consequences need a confirmation with the approval:
the short cards replace a rule of #469 and #512, and one point of the comment is left out.
Both stand in [questions.md](questions.md).

Visual decision: no new visual; the cards keep their fields and options, as shown in [contracts/cli.md](contracts/cli.md)

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Decide from a short card (Priority: P1)

A person gets the card before an upload or at the end of a round.

**Why this priority**: Nobody reads 280 words in bold, so the choice isn't an informed one.

**Independent Test**: Build both cards from the records of the live run.

**Acceptance Scenarios**:

1. **Given** a cycle with new answers, sources, decisions, an experiment or a demo, or in which
   experiments or demos were switched on for the project, **when** the card before the upload
   is shown, **then** its first line says so.
2. **Given** a cycle without any of them, **then** the first line says that.
3. **Given** contradictions, undecided technologies and open questions, **then** one line
   names the technologies and gives the numbers of the others, contradictions first.
4. **Given** another round is possible, **then** the card says how many questions wait, what
   comes after Stop, and the target.
5. **Given** the PC block asks for the save, **then** the terminal has the same two lines and
   below them the complete list, so nobody confirms without it.

### User Story 2 - Get a visible answer (Priority: P1)

A person types a question or a wish into a card, or chooses "Not now".

**Why this priority**: An answer that nobody sees looks like a refusal to answer.

**Independent Test**: The live test, because only Cowork shows which text is folded.

**Acceptance Scenarios**:

1. **Given** a typed question, **then** the answer is the last thing in Cowork's turn, no
   card follows in the same turn, and the message says what to write to go on.
2. **Given** a wish that can't be met, **then** the message says what isn't done and why.
3. **Given** "Not now", **then** the message lists every open point with who can settle it.

### User Story 3 - Know what comes next (Priority: P1)

The save has worked.

**Why this priority**: Without it, the next cycle starts with a failure.

**Independent Test**: Read the result of the handoff and the output of the block.

**Acceptance Scenarios**:

1. **Given** a matching line from the PC, **then** the closing message says "Open a new
   conversation and write:" with the complete sentence to copy.
2. **Given** folders that nobody needs, **then** only the terminal names them.
3. **Given** diagrams without an image, **then** the terminal doesn't warn about them. Every
   other warning stays.

### Edge Cases

- **Nothing is open**: the line says "nothing".
- **More than three technologies or long names**: the line names the first three, shortens long ones, and gives the number of the others.
- **The number of waiting questions is larger than a round**: "5 of 9".
- **An answer leads to further questions**: the card says that this can happen.
- **The person doesn't answer the card**: it stays pending, as today. No list, no new card.
- **Something changed before the person goes on**: the card is built again from the current state.
- **The cycle can't take another question**: the card says so.
- **Direct saves and output-only runs**: the card for Stop or Continue promises no upload.
- **A typed text answers the card's own question** ("yes, upload"): it isn't the choice
  **Upload**. As today, only an explicit Upload uploads.
- **A question card about the project**: free text stays an answer, as today. Only a question
  or a wish to Cowork gets a message.
- **An upload for a new project**: it has no summary, as today; the closing sentence comes, too.
- **A second run of the block after a failure, or for a cycle that is already saved**: it ends with the
  same sentence for the next conversation.

## Requirements

### Functional Requirements

- **FR-001**: The card before an upload and the terminal before a save start with the same two
  lines: what this cycle brings, and what is open.
- **FR-002**: The card before an upload and the card at the end of a round have at most five
  lines below the question. No line lists questions, statements or requirements. Cards
  for a registered question or a checkpoint stay as they are.
- **FR-003**: The complete list of open points, without a limit and with who can settle each
  one, stands in the terminal before the save, and in a message after "Not now".
- **FR-004**: The card at the end of a round names what comes after Stop, the target, and
  the number of questions that wait, all in the text of the question.
- **FR-005**: A question or a wish typed into a card is answered in a message at the end of
  the turn, which says how to go on. The card comes back after the person's next message.
- **FR-006**: After a save, the person reads a complete sentence for a new conversation.
- **FR-007**: Only the terminal says which folders can be deleted.
- **FR-008**: Before an upload, no other card asks whether to save or upload.
- **FR-009**: The terminal doesn't warn that a diagram has no image. That stays in the details file.
- **FR-010**: A cycle starts with one sentence about what happens until the first card.
- **FR-011**: All skill texts together don't get longer.

## Success Criteria

### Measurable Outcomes

- **SC-001**: For both records of the live run, the card before the upload has at most five
  lines and 120 words (before: 192 and 280 words without the target).
- **SC-002**: The two lines are identical on the card and in the terminal for the same state.
- **SC-003**: Everything that the long card named is in the complete list, also a sixth question.

## Scope and non-goals

- Only `cowork/architecture-workbench/`.
- One card for several repeated approvals isn't part of this; see [questions.md](questions.md).
- The pages, START-HERE and the status page stay as they are (#515, #530).

## Assumptions

- #527 and #530 are merged before the final test run. Both add a line to today's long text; the
  complete list keeps both.
- Cowork folds text that stands before a tool call. The last message of a turn stays
  visible (live tests of 2026-12-27 and 2026-12-30).
