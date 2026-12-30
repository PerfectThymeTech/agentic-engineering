# Implementation Plan: Ask for the missing deciding fact, and show decisions in a readable text

**Branch**: `marvinbuss-ask-missing-fact` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #473](https://github.com/PerfectThymeTech/agentic-engineering/issues/473)

Paths below are relative to `cowork/architecture-workbench/`.

## Summary

One function already says what a decision misses, and a conditional
recommendation already says which option wins when. The round of questions, the
check before a save, the decision text and the example projects now use both. The
helper no longer accepts a condition that leads nowhere. The rest makes texts
shorter and removes two of them.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: Local JSON and Markdown files; no new field or register, one new
answer code on the finding card

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: All skill texts together must not get longer (506,274
characters), and `arch-orchestrator/SKILL.md` stays below 19,593. #472 changes the
names of test agents, the upload, the review limit, `cycle discard` and
`seed.json` of the examples; this change stays out of them.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the seven points of the issue and the two of its comment |
| II. Humans own decisions | Pass: the approval comes from a person. In the product, a named person still accepts each record and closes each blocking finding |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #473 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: no new source, permission or command; synthetic test data |
| VII. Simplicity | Pass: no new command, argument or field; one exact phrase and one leftover text go away, and three checks no longer look at the audience |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface, data","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","current scope"]}

Rationale: The question about the approved model existed, but rounds only ask questions that are marked for the lead. Nothing connected "this decision waits" with "somebody must be asked". The list of missing facts is that connection, so everything uses it. The second error of the test came from the helper itself: it demanded a condition for every linked question.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most four at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. No package is built or installed. Another session does the live test.

Flow: The Workbench decides. If a fact is missing that can change the choice, the person gets one question for it in the same round. With the answer the Workbench decides again and the decision is final. With "I don't know yet" it stays provisional and names who can know it. The person can stop at any time.

Layout: The approved block. "Deciding facts", "Missing" and "Check before acceptance" are lists with one line per entry; the other parts stay paragraphs. The status page has one line per decision.

Reading order: "Decision" or "Provisional" first, then why, the deciding facts, what is missing with the technology that would win otherwise, what would change it, what to check before the acceptance, and the note about objecting.

Accessible use: Every part starts with a text label, and every list entry is a full line of text. Nothing depends on color, an icon or a table. The finding card has the same six positions as every other card.

### 1. A missing fact can change the choice (FR-004, FR-005)

A conditional recommendation has ordered `routes` with `when` and `option`. Its
conditions stay the only thing that makes a decision provisional, and the helper
never reinterprets a stored one. What changes is what `option select` accepts:

- **A condition with an ID** must be named in the `when` of a route to another
  option. Otherwise the command is refused: name the answer that leads there, or
  list the question after `Check before acceptance:`.
- **A linked open question** (`blocks`, `blockedBy`) that isn't a condition must
  be named after `Check before acceptance:`. Today the command demands a condition
  for it, which is how the runtime of `claims-check` became provisional.
- **A condition in words**, for which no page could be read, has the form
  "{fact} ({role} can know it)", and the route to another option repeats the
  fact. Stored ones without this form stay as they are.
- **An open condition** isn't repeated in the reason, because *Missing* shows it
  with the technology that would win otherwise.

So `missing_facts` no longer counts questions that are only linked. They appear
under *Check before acceptance*, and `_waits_for` still names them, so a record
can't be accepted before they are answered. The review check `DQ-03` (a decision
without its basis) uses `missing_facts`, otherwise it would demand the needless
condition again. An unconfirmed product fact there is
a hint for the person who accepts, as today.

### 2. The round asks for it (FR-001 to FR-003)

`_deciding_questions(project)` lists the open questions that provisional
technology decisions and proposed replacements miss, and that nobody was asked
yet or whose file answer no longer counts (`_lapsed`).

| Place | Change |
| --- | --- |
| Questions of a round (`question_budget`, `question next`) | They are eligible whatever audience and depth they have, and come first |
| Validity of an asked question (round summary, `live_reason_valid`, lint of the round, depth check) | Goes by the recorded round, no longer by the audience. So it stays valid when the answer makes the decision final |
| End of the round | `no-blocking-questions` counts as an end only while the list is empty. One function says so for the budget, `question continue`, resume, lint and `_preflight`. The person's Stop always counts. If all slots are used, Stop or Continue comes first |
| The sentence about the questions | Follows from that state, so it can't say that nothing is left |
| `option select` | Its result lists them under `ask` |
| Check before the last review and before a save (`_preflight`) | Names each one, with or without a round, unless the person stopped or the limit of a first conversation is used up |

A question keeps its audience and role. With "I don't know yet" it goes to the
meeting sheet for that role, as every other unknown answer.

A thin project has no recorded decision, so nothing changes there.

### 3. The text (FR-005, FR-007, FR-008)

`decision_text` keeps its parts and order. Changes:

- **Deciding facts:** one line per fact. If the stored wording starts with the
  question's title and the answer after it has at least four words, only the
  answer is shown. The stored wording doesn't change, so digests and accepted
  decisions stay valid.
- **Missing:** one line per fact: the question, who can know it, and "*{option}*
  wins if: *{when}*" from the route.
- **Check before acceptance:** the skill's words, then one line per linked
  question that they don't name. A check goes away once all questions that it
  names are answered.
- **Objection:** "Outcome: Copilot Studio." The reasoning follows only if the shown
  decision has another one, for example when an accepted decision stays. If the
  choice changed since, the line says so instead of the old reasoning.

`_with_decisions`, the option pages and the records show the lists as lists and
escape each line. `technology-decisions.md` says to name only facts without which
another option could win.

### 4. Pages (FR-009, FR-010)

- `technology-decisions.md` lets a first conversation write "Provisional, no
  decision yet: {technology}", as Cowork already did in the live test, between two
  comment lines that mark its start and end. As soon as one technology is
  decided, `_with_decisions` leaves out what stands between them. Without these
  lines only the line that starts with the words goes away, because a "Why:"
  below it may be a person's. Everything else stays.
- The status page lists the decisions with `_decision_state`, which the short
  summary already uses. Records without a decision point are listed with their
  status. The start page calls the folder "decision records".
- The template for decision records loses "content reviewed by not yet", because
  the line about who accepted it says that.

### 5. The finding card (FR-011)

`_cp6_context` binds the card to a review when it's shown. It now also sets the
three answers: if the finding is in that review's `noLongerDetected`, "Yes, it's
resolved", "No, fix it now" and "Defer to next cycle with owner", otherwise the
ones of today, each with the consequence that belongs to it. The answer code decides in `_cp6_response`, `_cp6_binding`,
`_check_cp6`, `dispose_finding` and the lint, no longer the position. "Yes" or
"It's resolved" in the free text field counts like the first one. The old phrase
stays valid as one of these texts, so saved cycles pass the check, but no skill
asks for it.

### 6. Contradictions and the meeting skill (FR-012, FR-013)

`_open_conflicts` looks for the last question of the chain (`_leaf`) instead of
the original one. `arch-meeting` names `agenda.md`, `slide-outline.md` and the
headings of `meeting-outcome.md`.

### 7. Example projects (FR-006)

- `facts.md` of `claims-check` gets the approved model and its region. The model is
  named, because without a name nobody can look up whether it's offered; it isn't
  one of the candidates. T006 checks on the public model page that it is offered.
- `expected.json` gets `"waitsFor": {"AI platform": "{approved model}"}`: words that occur
  only in this answer. So `evaluate` knows without guessing whether the project
  has the fact: they are in a valid answer or statement, or not.
- `conditionMatches` is a pattern for the question or statement that the decision
  waits for, so that waiting for another fact fails.
- With `waitsFor`, the decision must be provisional while the words are missing and
  final once they are there. Every other expected decision must be final. A
  provisional decision of any kind fails if one of its questions was never asked,
  unless the person stopped.
- `bike-library` names the runtime with no `waitsFor`, so it fails when it waits
  for the maintainer.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Mark every deciding question for the lead when it's created | The skill would have to know in advance what decides; the helper knows it exactly after the decision |
| Leave the question on the meeting sheet and only correct the sentence about the round | Honest, but the decision still waits for something the person might know |
| Refuse to decide until every fact is there | A provisional decision with its reason is worth more than none |
| Let the helper decide from the routes which stored conditions still count | A route in other words would make a decision final by mistake. Refusing at the decision is safe |
| Leave out sentences that name a missing fact | A sentence can say more than the fact. The command is refused instead, and the skill rewrites it |
| Require the exact phrase only for old cards | Two rules for one answer |
| In a thin project, mark the questions of the direction for the lead | They would lose the role that can know them |
| Compute from the shared list which facts change each example | The list only rules candidates out; the example's comparison isn't in it |
| A new field on routes for the fact | The `when` text already names it, and people read it |
| Shorten the stored facts | Accepted decisions are bound to their wording |
| Ask the skill for a short version of each fact | One more text to write, and one more that can differ |
| Let the skill delete the direction | It didn't do so in two of two cycles |
| List every open question on the status page | Decided in #469: the number with a link |

## Order and size

One pull request. Item 1 comes first, because items 2, 3 and 7 use it. The estimate
is 170 changed lines in the helper and `golden.py`, 280 lines of tests, and no more
text in the skills than today.
