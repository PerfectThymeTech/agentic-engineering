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
| 2 | "Make an experiment and a video" leads to a card that asks whether | Follows separately, see *Scope and non-goals* |
| 3 | "Prototype and video" isn't a choice | It's one choice |
| 4 | The plan and the storyboard are in a private draft while the person approves them | They stand as a short table directly above the card |
| 5 | After the experiment: "0 double confirmations in 4,000 invented runs". The meaning came 30 minutes later | Three lines at once: the result, what it doesn't prove, what changes in the design |
| 6 | Some commands in the skills lack `--root <work>` | Every command that a skill writes out can be run as it stands |

```sdd-scope
{
  "repair": false,
  "expected": "Nobody edits a file to switch experiments and demos on. The plan, the storyboard and the meaning of a result stand in the message, and every command in the skills can be run as it stands. The question whether and the three approvals stay.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People switch experiments and demos on with one answer and read the plan, the storyboard and the result in the message."},
    "intentChanged": {"value": "yes", "fact": "The start of a cycle can switch experiments and demos on for the project; so far only the owner could, in a file."},
    "interaction": {"value": "yes", "fact": "One new Yes or No question, only if something is off, and two reworded choices."},
    "interface": {"value": "yes", "fact": "The start of a cycle takes one new option."},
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

Acceptance scenarios: if experiments or demos are off and somebody asks for one, one question switches them on for the project, and the save stores it, also after an upload; in an open cycle the helper says that the change applies from the next one; the card for the demo offers "prototype and video" as one choice; the plan and the storyboard stand as a table directly above their card, and three lines follow an experiment; no experiment runs without the approved plan, and no media is saved without the final approval.

## Clarifications

The issue settles the behavior, so there was no question to ask. The
[ledger](gates.md) records the scan.

Visual decision: no new visual; the cards and tables that exist are used with other words, as shown in [contracts/cli.md](contracts/cli.md)

Diagram decision: not required

## User Scenarios & Testing

### User Story 1 - Understand what I approve and what came out (Priority: P1)

A person writes: "Test whether only one mechanic gets confirmed, and make a video of it."

**Why this priority**: Nobody can approve a plan that is only in a private draft.

**Independent Test**: Read the two skills and follow them once from the question to the
result.

**Acceptance Scenarios**:

1. **Given** somebody asks for a demo, **then** "prototype and video" is one choice of the
   card.
2. **Given** the plan or the storyboard waits for approval, **then** it stands as a short
   table directly above the card.
3. **Given** an experiment has ended, **then** the next message has three lines: the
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
- **"Prototype only"**: the same choice; the video is left out.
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

- **SC-001**: The plan and the storyboard are readable in the message at the moment of their
  approval, and the meaning of a result is said in the message right after it.
- **SC-002**: From a project with both off to a saved experiment and demo, nobody opens a file.
- **SC-003**: All commands written out in the skills pass the parser.
- **SC-004**: All skill texts together aren't longer than before.

## Scope and non-goals

- Only `cowork/architecture-workbench/`.
- #519 puts the experiment and the demo on the pages. #520 changed the look of the media.
- **A clear request replaces the card for "whether"** (point 2 of the issue, and its first
  point under *Done when*): not part of this. `checkpoints.md` and section 9.4 of the design
  reserve this change for the owner. It follows separately after the owner's answer. The number
  FR-005 stays reserved for it.
- Switching off again isn't part of this; it stays an edit by the owner.
- Who may switch it on doesn't change: the person who leads the project and starts the cycle.

## Assumptions

- The person who starts a cycle may switch experiments and demos on, because each one still
  needs its approvals, and customer data stays off.
