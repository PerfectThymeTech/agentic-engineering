# Feature Specification: Experiments and demos with fewer and clearer questions

**Issue**: #521

**Feature Branch**: `marvinbuss-cowork-clearer-questions`

**Created**: 2026-12-30

**Status**: Draft

**Input**: Issue #521, "Cowork Workbench: experiments and demos with fewer and clearer questions"

## Observed and expected

In the live run of 2026-12-30, one project got an experiment, a prototype and a
video for the first time. The result was good, the way there wasn't.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | If experiments or demos are off, the owner has to edit a JSON file | The skill asks once, and the helper switches them on when the cycle starts |
| 2 | "Make an experiment and a video" leads to a card that asks whether | The request is the answer. The first card is the approval of the plan |
| 3 | "Prototype and video" isn't a choice | It's one choice |
| 4 | The plan and the storyboard are in a private draft while the person approves them | They stand as a short table directly above the card |
| 5 | After the experiment: "0 double confirmations in 4,000 invented runs". The meaning came 30 minutes later | Three lines at once: the result, what it doesn't prove, what changes in the design |
| 6 | Some commands in the skills lack `--root <work>` | Every command that a skill writes out can be run as it stands |

```sdd-scope
{
  "repair": false,
  "expected": "A clear request for an experiment or a demo leads to the approval of the plan or storyboard without a question in between if both are switched on. Nobody edits a file to switch them on. The three approvals stay.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People get fewer cards and read the plan, the storyboard and the result in the message."},
    "intentChanged": {"value": "yes", "fact": "A person's clear request now counts as the answer to whether there is an experiment or a demo; so far only a card counted."},
    "interaction": {"value": "yes", "fact": "One new Yes or No question, two cards fewer after a clear request, one reworded choice."},
    "interface": {"value": "yes", "fact": "The start of a cycle takes one new option, and an answer from a request is accepted for two more kinds of questions."},
    "data": {"value": "yes", "fact": "A cycle stores what was switched on at its start."},
    "access": {"value": "no", "fact": "Folder access, locks and the final confirmation stay as they are."},
    "security": {"value": "no", "fact": "Customer data stays switched off, and an experiment still needs the approved plan before it runs."},
    "privacy": {"value": "no", "fact": "No further personal data is stored beyond the name of the person who starts the cycle, which is stored already."},
    "breaking": {"value": "no", "fact": "The new field is optional, and the codes of the choices stay. Saved projects stay valid without conversion."},
    "destructive": {"value": "no", "fact": "Nothing is deleted."},
    "irreversible": {"value": "no", "fact": "A discarded cycle leaves the setting as it was, and reverting the change restores the earlier cards."}
  }
}
```

Acceptance scenarios: with both switched on, a request for an experiment and a video leads to the approval of the plan, and later to the approval of the storyboard, without a card about "whether"; if they are off, one question switches them on for the project, and the save stores it, also after an upload; in an open cycle the helper says that the change applies from the next one; a request that isn't clear still gets the card, where "prototype and video" is one choice; no experiment runs without the approved plan, and no media is saved without the final approval.

## Clarifications

The issue settles the behavior, so there was no question to ask. The
[ledger](gates.md) records the scan.

Visual decision: no new visual; the cards and tables that exist are used with other words, as shown in [contracts/cli.md](contracts/cli.md)

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Ask for it and get it (Priority: P1)

A person writes: "Test whether only one mechanic gets confirmed, and make a video of it."

**Why this priority**: The person has already said what they want.

**Independent Test**: Start a cycle with both switched on, record the request as the
answers, and go on to the approval of the plan and of the storyboard.

**Acceptance Scenarios**:

1. **Given** both are switched on, **when** a person clearly asks for an experiment and a
   video, **then** the next card is the approval of the plan, and no card asks "whether".
2. **Given** a request that isn't clear ("can we show this somehow?"), **then** the card
   is shown, and "prototype and video" is one of its choices.
3. **Given** the assistant only thinks that an experiment would help, **then** the card is
   shown.
4. **Given** the plan or the storyboard waits for approval, **then** it stands as a short
   table directly above the card.
5. **Given** an experiment has ended, **then** the next message has three lines: the
   result, what it doesn't prove, and what changes in the design.

### User Story 2 - Switch it on without a file (Priority: P1)

A person asks for an experiment or a demo in a project where it's off.

**Why this priority**: Today this ends the request.

**Independent Test**: Start a cycle with the new option on a copy, save it as an upload,
and read the setting in the project.

**Acceptance Scenarios**:

1. **Given** it's off and no cycle is open, **when** the person asks for it, **then** one
   Yes or No question asks whether to switch it on for this project.
2. **Given** a Yes, **then** the cycle starts with it, and the save stores it in the
   project with the name and time, directly and after an upload.
3. **Given** a No, or a discarded cycle, **then** the setting stays off.
4. **Given** a cycle is open, **then** nothing is switched, and the message says that it
   applies from the next cycle.
5. **Given** the last confirmation before the save, **then** it says what was switched on.

### Edge Cases

- **Only one of the two is off**: the question names only that one.
- **It's already on**: the option changes and stores nothing.
- **Another setting was changed within a cycle** (customer data, sources): refused as today.
- **A request from another chat** (transfer): never counts as this answer.
- **A test project**: the answer comes from the test agent, as everywhere.
- **"Prototype only", "a walkthrough of the diagram", "a working demo"**: the request
  decides the kind; the card is only for requests that leave it open.
- **A question from an earlier package that still waits**: keeps its words and works.

## Requirements

### Functional Requirements

- **FR-001**: At the start of a cycle, experiments and demos can each be switched on for the
  project. The cycle stores which one; who and when are the person and time of its start. The save writes the setting to the
  project, directly and after an upload.
- **FR-002**: In an open cycle, the helper switches nothing and says that it applies from the
  next cycle. An entry added later and any other change of a permission within a cycle are refused.
- **FR-003**: The summary before the final confirmation says what was switched on.
- **FR-004**: The skill asks once, with Yes and No, and only if somebody asked for an
  experiment or a demo that is off.
- **FR-005**: A person's clear request counts as the answer to whether there is an experiment
  and which demo. It's stored as "answered in the person's request" with their name.
  Suggestions of the assistant, delegated answers and transferred answers don't count. It counts
  as an answer from the request, not as a card that was shown.
- **FR-006**: The card for the demo offers the clickable prototype and the video as one
  choice.
- **FR-007**: The plan and the storyboard stand as a short table in the message directly
  above their card.
- **FR-008**: Right after an experiment, three lines say the result, what it doesn't prove
  and what changes in the design.
- **FR-009**: Every command that a skill writes out with the name of the helper is complete,
  and a test runs each one through the helper's own parser. A short mention names only
  commands and options that exist.
- **FR-010**: The approvals of the plan, the storyboard and the final media stay as they are.
- **FR-011**: Saved projects stay usable without conversion.

### Key Entities

- **Switched on**: the list in a cycle of what its start switched on for the project.

## Success Criteria

### Measurable Outcomes

- **SC-001**: With both switched on, there are zero cards between a clear request and the
  approval of the plan. In the live run it was one, and one more before the storyboard.
- **SC-002**: From a project with both off to a saved experiment and demo, nobody opens a file.
- **SC-003**: All commands written out in the skills pass the parser.
- **SC-004**: All skill texts together aren't longer than before.

## Scope and non-goals

- Only `cowork/architecture-workbench/`.
- #519 puts the experiment and the demo on the pages. #520 changed the look of the media.
- Switching off again isn't part of this; it stays an edit by the owner.
- Who may switch it on doesn't change: the person who leads the project and starts the cycle.

## Assumptions

- The person who starts a cycle may switch experiments and demos on, because each one still
  needs its approvals, and customer data stays off.
