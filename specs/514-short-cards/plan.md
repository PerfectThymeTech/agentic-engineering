# Implementation Plan: Shorter cards, visible answers and the right next step

**Branch**: `marvinbuss-short-cards` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #514](https://github.com/PerfectThymeTech/agentic-engineering/issues/514)

Paths below are relative to `cowork/architecture-workbench/`.

## Summary

The helper writes two short lines for the cards and the terminal: what the cycle brings and
what is open. The long text of today becomes a complete list that the terminal shows before the
save and that a person gets in the conversation on request. The
skills say that this list and every answer to typed text end the turn, because only the
last message stays visible.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: Nothing new

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: All skill texts together must not get longer (503,487 characters), and
`arch-orchestrator/SKILL.md` stays at 19,295 or below. The sentences about a
stalled upload and about more than 50 files (#517) stay on the card.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers each point of the issue and its comment, one of them as a non-goal |
| II. Humans own decisions | Pass: the approval comes from a person. In the product, only an explicit Upload uploads, and the save is confirmed as before |
| III. Test-first | Pass: each task adds its failing tests before the change. Which text Cowork folds needs the live test |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #514 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: no new source, permission or command |
| VII. Simplicity | Pass: one function writes the two lines for card and terminal; the long text already exists |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","tasks","current scope"]}

Rationale: The long card grew because each fix put one more thing on it, as text before a card is folded. The last message of a turn isn't folded. So the card can be short, if the rest has a place that a person really sees.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most three at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. No package is built or installed. Another session does the live test.

Flow: Card, then Upload, or a visible message with every open point. After the next message of the person the card comes back. The block on the PC shows the same two lines and the complete list, asks once, and prints the sentence for the next conversation.

Layout: The question, then at most five labelled lines with an empty line between them, as today.

Reading order: What is new, what is open, where the files go, what is good to know.

Accessible use: Text labels only, as today. No color, icon or table carries meaning.

### 1. Two lines for card and terminal (FR-001, FR-002, FR-003)

`short_summary(project)` returns the lines *New* and *Open*. What it returns today moves to
`open_points(project)`, without the limit of five entries.

- **New**, from stored fields of the cycle: questions whose last answer is of this cycle and
  counts (`answerEvents`, `answered`; no checkpoint, no proposal), included sources
  (`includedBy.cycle`), experiments and demos that were approved in this cycle (`approvals`
  with CP4 or CP7) or created in it, what was switched on for the project in it (#527), and each
  decision that was made, changed or accepted in it (`history` of the decision point or of its
  record), in the words of `_decision_state` without its ID. So a proposed replacement and a
  decision that isn't accepted yet are called that. Without any of them: "no answer, source or
  decision".
- **Open**: "your sources disagree on N points", then each technology without a final decision:
  those of `_undecided` and the decision points without a choice or with a provisional one, each
  once. Then rules that wait for a person, and the number of questions. Without any: "nothing".
- At most three names per list, each at most 60 characters, then "and N more". No ID.

Both read only stored data, as #469 decided, so the same state gives the same words.

### 2. The end of a round (FR-004)

`round_summary` uses the *Open* line with separate numbers for the lead and for others, and adds
*Continue*, *Stop* and *Target*. *Saved* stays. The number on *Continue* is one list
without duplicates: deciding questions, facts without a question, and the lead's open ones that are
allowed now, by the rules of `question next`. After the last allowed review it's none. All of it
stands in the question, because Cowork doesn't show the descriptions reliably. *Target* is the
web address, or "test record" with the recorded folder.

### 3. The terminal (FR-001, FR-006, FR-007, FR-009)

- `_save_cycle` prints the two lines, then `open_points`, then what it prints today: the number of
  changed files and what the last review closed. Only the warnings "source-only, no current render"
  and `renderer-unavailable` are left out.
- `_SaveRun.finish` prints the sentence for the next conversation after every success, so also after a
  repeated run and for a new project, directly before the line to copy back.
  `cycle handoff` and `upload prepare` return the same sentence.
- The list of folders and all other warnings stay as they are.

### 4. The skill texts (FR-003, FR-005 to FR-008, FR-010, FR-011)

| Text | Change |
| --- | --- |
| `interaction-standard.md` | One rule for the process cards: a typed question or wish isn't the choice. Answer it, or say what you don't do and why, as the last message of the turn, without a card, and end with "Write 'go on' for the card". Then build the card again from the current state. No answer leaves it pending, as today |
| `commit-modes.md`, *Upload the files* | Step 3: on "Not now", show `details` that way. No card of your own about saving first. Step 7: after a matching line, "Open a new conversation and write: {continueWith}". Nothing about deleting beyond what the terminal says |
| `arch-orchestrator/SKILL.md` | *How to continue* names the new conversation. The first thing in a cycle, before any command, is one sentence about what happens. Text is visible while Cowork works and folded later; the live test checks it |
| `arch-onboarding/SKILL.md` | The same closing sentence for a new project |

Every added sentence replaces one; the texts that explain today's long card go.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Post the complete list before the card | Cowork folds text before a tool call |
| A third option "Show details" | One more thing on the card. "Not now" already leaves everything as it is |
| Link to the status page | Before the upload, the person can't open it: it's in a private folder |
| Keep the wording of each contradiction on the card | One contradiction has up to 60 words. It's the first point of the list, which stands in the terminal before the save |
| Only the two lines in the terminal, too | Then somebody could confirm the save without having seen the contradictions |
| Test in Cowork before the merge | A package is only built from the merged branch. The live test follows directly |
| Answer in the card itself | A long answer makes the block that the issue is about |

## Order and size

#527 and #530 change `short_summary` too. The branch takes them in as soon as they are merged, at
the latest before the full suite.

One pull request. The estimate is 90 changed lines in the helper, 150 lines of tests, and
fewer skill texts than today.
