# Implementation Plan: The Workbench asks what is needed and decides the technology

**Branch**: `marvinbuss-workbench-decides-technology` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #425](https://github.com/PerfectThymeTech/agentic-engineering/issues/425)

The numbers Q1 to Q5 point to the answers in
[questions.md](questions.md).

## Summary

One shared list names the candidates for four technology decisions and the
facts that separate them. `arch-clarify` asks for the missing facts, and
`arch-options` decides with the same list. The helper records the decision as
the Workbench's own and refuses a card that asks a person for a technology.
Paths below are relative to `cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Python 3, standard library only, and Markdown skills, as today

**Storage**: Local JSON and Markdown files; five optional fields, no new register

**Testing**: `unittest`. CI has no Workbench runner, so the tests run locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Target Platform**: Microsoft 365 Copilot Cowork, GitHub Copilot CLI and VS Code

**Constraints**: At most 20,000 characters per `SKILL.md`
(`arch-orchestrator` has 19,572) and 20 files per skill. The functions that
#418 changes stay untouched.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the eight criteria of the issue |
| II. Humans own decisions | Pass: the clarify answers and the approval come from a person. The rule is about this repository; in the product, CP5 and CP8 stay with a named person |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #425 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: no new access or external call; synthetic test data |
| VII. Simplicity | Pass: extends one command and two checks; no new command, register or skill |

## Design

### 1. One shared list (FR-002, FR-012)

New file `skills/_shared/technology-decisions.md`, copied into every skill
like `interaction-standard.md`. For each of the four decisions it has a table
of deciding facts with their questions, and a table of candidates, simplest to
run first. Codes such as `QB-AI-12 C` name an answer in the question bank.

The AI platform, as an example of the format:

| # | Candidate | Ruled out by | Check in the documentation |
| --- | --- | --- | --- |
| 1 | No AI, fixed rules are enough | Has to understand or write free text, or to judge cases that rules can't describe (`QB-AI-01` A, B) | Nothing |
| 2 | Agent in Microsoft 365 Copilot | External or no direct users (`QB-USR-01` B, C) · people don't work in Microsoft 365 (`QB-USR-03` B, C) · several steps or own logic (`QB-AI-12` B, C) · rules for the model (`QB-AI-04` B, C) | Knowledge sources, access without a licence, cost |
| 3 | Copilot Studio | Own logic with open steps (`QB-AI-12` C) · model only in the own environment (`QB-AI-04` C) | Channels, connections, required model, region and network |
| 4 | Microsoft Foundry | Nobody can maintain code (`QB-DLV-06` A) · model only in the own environment (`QB-AI-04` C) | Required model and region, network isolation, support status |
| 5 | Own model hosting on Azure | Nobody can maintain code (`QB-DLV-06` A) | Capacity, operation, safety |

| Decision | Candidates, simplest first | Deciding facts |
| --- | --- | --- |
| AI platform | as above | Whether rules are enough, who uses it and where, answers or acts, knowledge and who may see it, steps, rules for the model, number of users, licences, who maintains it |
| Runtime | Power Automate, Azure Logic Apps, Azure Functions, Azure Container Apps | How much happens between start and result, who maintains it, existing Azure foundation, load |
| Data store | Existing system, SharePoint list, Microsoft Dataverse, Azure SQL Database | Own data or only existing data, how it's connected, who maintains it, who may see what, amount |
| Integration | Ready-made connectors, Azure Service Bus or Event Grid, Azure API Management, own code | Whether the user waits, available interfaces, shared use, who maintains it |

**Decision rule**, the same for the model, the helper and the unit test:

1. Facts rule out candidates. A prescribed technology rules out all others
   (Q2), and "fixed rules are enough" (`QB-AI-01` C) rules out every AI
   candidate. What the documentation contradicts is out, too.
2. The weighted criteria compare those that remain. "Simple to run" is always
   one of them, with the highest weight.
3. The highest total wins. On a tie, the earlier one in the list wins.

A need that makes a more complex technology necessary is written down as a
fact that rules out the simpler one, not as a preference. If nothing remains,
the Workbench names the facts that exclude each other and asks which of them
can change. A decision without AI is only shown when a person or a source
brought up AI. The list states no limits, prices or licence terms.

### 2. Questions (FR-001, FR-003, FR-004)

- `arch-clarify` first takes the decisions that the project needs, looks up
  their deciding facts in the list, removes those that the project already
  answers and asks for the rest, the most separating one first.
- A source that lists a technology as undecided names a decision for the
  Workbench, not a question. `arch-context` keeps the note as evidence.
- It asks the person in the conversation first. If they don't know, the question
  is handed over to a customer question for the meeting sheet.
- **Hand-over**: `question follow-up` links an unanswered question to the one
  that replaces it. `_question_chain` follows the link. All lists of open
  questions, the counts and the check for blockers already use this function,
  so the old question disappears from them and the decision waits for the new
  one. Its status, answers, history and place in the round don't change. The
  check for equal titles allows the same title for the customer question.
- Texts that ask for a choice today change at their source:
  `interaction-standard.md` (technical rounds), `arch-clarify`,
  `question-contract.md`, `question.template.md`, `arch-discovery`,
  `arch-research` and `arch-meeting`.

### Question bank

| Questions | Today | Change |
| --- | --- | --- |
| `QB-AI-01` | Whether AI is used, and whether it acts | Whether the solution has to understand or write free text or judge cases that rules can't describe: yes, and it only answers; yes, and it also acts; no, fixed rules are enough |
| `QB-AI-04` | Three model platforms | Which rules apply to the AI model: none; a certain model, region or closed network; only in the own environment |
| `QB-INT-08` | Low-code, API layer or code | Who else uses the same connections: only this solution; several under common rules; partners too |
| `QB-INT-03` | Synchronous, messages or batch | When the other system must know: while the user waits; soon after; collected, for example at night |
| `QB-USR-03` | Channel with product names | Where people work when they need it: Microsoft 365; browser or phone; an existing business application or phone line |
| `QB-BUS-12` | Own data store, platform or orchestration | What it has to build on: nothing; a system in use; several systems |
| `QB-IDN-07` | Managed identity, app registration or agent identity | Which rules apply when software signs in: no stored secrets; secrets with renewal; a named owner per agent |
| `QB-IDN-04`, `QB-AI-06` | The user's rights, own rights or a mix | Who should appear as the one who acted, and whether it must also run when nobody is signed in: the person, only while signed in; the solution, also unattended; the person when reading, the solution for certain actions |
| `QB-DLV-15` | Central or own services | Which central services exist: must be used; offered; none |
| `QB-AI-03`, `-05`, `QB-DAT-08`, `QB-INT-07`, `QB-CST-07`, `QB-DLV-08`, `-11`, `QB-OPS-05`, `-08`, `QB-REL-03`, `-14`, `-15`, `QB-SEC-08`, `QB-BUS-08` | A need, but with technical answers | Same need, answers in plain language |
| `QB-CST-03` | Licences people have | Stays; its consequences no longer name a platform as the result |
| New: `QB-AI-12`, `QB-DAT-11`, `QB-INT-11` (L1) | No question for these facts | How predictable the agent's steps are; how the own data is connected and who maintains it; how much happens between start and result |

Unchanged although they name products, because they ask for facts:
`QB-IDN-01`, `QB-INT-02`, `QB-DLV-03`, `-06`, `-10`, `-12` and `-14`.

### 3. The decision (FR-005, FR-006, FR-009, FR-010; Q1, Q3)

- `arch-options` still compares exactly three options with weighted criteria.
  Then it decides with `option select --reason`. The recommendation must name
  the winner of the decision rule. The three options are the best candidates;
  if fewer than three remain, ruled-out ones fill up and name the facts that
  rule them out (`ruledOutBy`). The helper compares totals only among the
  others.
- A decision point says what it is about: `kind: technology`, or `kind: rule`
  for a rule or a risk. A stated `kind` wins. Without one, the helper sets
  `technology` when an option names a technology of the list or an Azure,
  Microsoft 365 or Power Platform product. The Workbench can decide only
  technology; every other decision point needs a person at CP3.
- `kind: rule` is needed because a rule can mention a product, too ("Data stays
  in SharePoint"). By its option names alone it would count as technology, and
  the Workbench could decide something that must stay with a person (FR-011).
- The selection stores `by: workbench` and the reason, but no card and no CP3
  approval. All checks that need a person's card today accept this form only
  with a matching digest and reason. `workbench` is added to the names that
  never count as a person.
- With an open fact or a conditional recommendation the decision is
  provisional. The checks separate "correctly recorded" from "final": a
  provisional decision can be saved, and only a final one can be accepted.
  When a fact arrives or the comparison or recommendation changes, the check
  asks for a new decision.
- In a first conversation with few facts, the Workbench writes the provisional
  direction as text into the conversation and the brief. The helper keeps
  refusing decision points there.
- CP3 stays for decisions that aren't about technology. The helper refuses a
  new CP3 card for a technology decision. For information questions it only
  warns, because a fact question may name a technology.

### 4. Objections and prescribed technologies (FR-007, FR-008; Q2)

- An objection and its outcome are stored together in one call, also when the
  decision stays. If it changes, the Workbench first updates the comparison.
- A technology that a person names becomes a driver of type `constraint` with
  their words as evidence, as for any statement in a request. It rules out all
  other candidates.
- After an accepted decision record, the comparison stays as it was accepted,
  as today. The Workbench changes only the recommendation and gives the new
  reason. That becomes a proposed replacement, which can be provisional and
  needs CP5. The accepted decision stays in force and is never provisional.
- In a first conversation there is no decision point yet. The objection is
  recorded as the person's statement in the evidence, and the brief says what
  follows from it. A later decision point takes it over with name and time.

### 5. Existing projects (FR-013)

Selections by people keep their card and checks. An open technology question is
handed over to a fact question with `question follow-up`, and an unanswered CP3
card about a technology is closed when the Workbench decides. A technology
that a person already answered counts as their requirement.

### 6. Review

`arch-review` gets two checks that the reviewer judges: no question asks for a
technology (`QQ-04`), and every decision of the Workbench names its deciding
facts and fits the list (`DQ-07`). They use the existing finding types and
routes.

### 7. Example projects (FR-014)

Four projects in `tests/golden-projects/` with neutral names, so that neither
the folder nor the record gives the answer away. Each has inputs, the two
stages of the other examples, `facts.md` with the answers for the live test and
`expected.json` with the expected technologies.

| Example | Facts | Expected |
| --- | --- | --- |
| `handbook-helper` | 300 employees with Microsoft 365 Copilot licences ask about rules that are in SharePoint. It only answers. An office manager looks after it | Agent in Microsoft 365 Copilot |
| `service-desk` | 900 employees without these licences report IT problems in Teams. It opens and updates tickets in fixed steps. Two people who configure tools look after it | Copilot Studio |
| `bike-library` | 37 volunteer mechanics, 2 coordinators, one clinic a week. When a mechanic cancels, a backup is found by skill and availability. One simple list that a coordinator maintains, no IT team, no paid service without the board. The notes list seven open points, among them runtime and data store, as in the live test | No AI, Power Automate, SharePoint list |
| `claims-check` | Customers and clerks check damage claims in an insurer's portal. Own rules with open steps, a certain model in one region, closed network, own developers | Microsoft Foundry |

A unit test reads the candidate tables, rules out candidates by the facts of
each example and expects the earliest remaining one, because the examples have
no other needs than their facts. It proves that list, question bank
and examples fit together. Whether the model does the same is shown by the live
test, with two new checks in `run-golden.py evaluate`: the expected technology
was decided by the Workbench, or named as the provisional direction while the
project has few facts, and no question asked for one.

## How a decision looks (Q4)

```text
Decision: Copilot Studio

Why: Employees report problems in Teams, and the agent opens tickets in fixed steps. Your two administrators can maintain it without code.

Deciding facts: works in Teams (Q-004), fixed steps (Q-006), no developers (Q-009)

This would change it: steps that need own code, or a model that must stay in your own network.

You can object at any time.
```

With a missing fact:

```text
Provisional: Copilot Studio

Missing: who will maintain it (Q-009, IT lead). If developers do and the steps need own code, Microsoft Foundry fits better.
```

Flow: The person answers questions about facts, reads the decision, and continues or objects. After an objection they read the new or confirmed decision with its reason.

Layout: One text block per decision with one labelled line per point. The comparison of the three options stays on the decision page.

Reading order: Decision or "Provisional" first, then why, deciding or missing facts, what would change it, and the note about objecting.

Accessible use: Every point starts with a text label. Nothing depends on color, an icon or a table.

## Delivery

One pull request in two steps with separate commits: first the list and the
questions (T009, T001 and T002), then the decision (T003, T010 and T004 to
T006). A pull request for
the questions alone would leave a state in which CP3 still asks for the
technology that the questions avoid. If the diff without test data becomes
larger than about 1,500 lines, I'll propose the split after T002.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Change only the texts | The helper would still demand a person's selection, and the record would have to claim one |
| Record the decision under the person's name, or as a delegated answer | Not honest: nobody chose it |
| Use the recommendation as the decision, without a selection | Decision records, diagrams and checks need a selection, so each of them would need its own exception |
| A register or command for decisions and objections | The decision point already holds the selection and its history |
| Recognize a technology decision only by product names | Misses technologies that aren't in the list and catches rules that mention a product. The names count only without a stated `kind` |
| Let the helper choose the candidate | Facts come in free text and documentation changes; choosing needs judgment. The unit test uses the rule only for the examples |
| Ask first whether AI is wanted | It's the same choice in other words; the need answers it |
| Let the order of the list decide alone | Amount, cost and load differ by degree and need weights |
| Let the totals decide alone | A technology that can't meet a fixed requirement could win |
| Set replaced questions to obsolete | Breaks the backlog page and the stored rounds; following a link changes one function |
| Remove CP3 | Decisions about rules and risks belong to people (Q1) |
| Refuse every question that names a product | Questions about licences and prescribed technologies need names |
| Put product limits in the list | They become outdated; `arch-research` reads them when needed |

## Limits

- If none of the three options of an accepted decision fits any more, the
  Workbench can only propose one of the other two, as today. New options for an
  accepted decision are outside this change.
- The single-skill package already has the maximum of 20 files. Its copy of the
  shared list becomes a part of the question bank file.

## Project Structure

```text
cowork/architecture-workbench/
  skills/_shared/technology-decisions.md     # new: the shared list
  skills/_shared/interaction-standard.md
  skills/arch-clarify/                       # SKILL.md, question-contract.md, template, question-bank/
  skills/arch-options/                       # SKILL.md, evaluation-criteria.md, template
  skills/arch-orchestrator/                  # SKILL.md, checkpoints.md, modes.md
  skills/arch-adr/, arch-meeting/, arch-discovery/, arch-research/, arch-review/
  tools/workbench.py                         # selection, CP3 card, warning, hand-over, pages
  tools/package-skills.py                    # counts all files, checks both layouts
  schemas/option.schema.json
  tests/test_technology_decisions.py         # new
  tests/golden.py, test_golden_projects.py
  tests/golden-projects/{handbook-helper,service-desk,claims-check,bike-library}/   # new
  docs/implementation-design.md, docs/operating-guide.md, README.md, tests/README.md, CHANGELOG.md
```

Supporting design: [research.md](research.md), [data-model.md](data-model.md),
[contracts/cli.md](contracts/cli.md) and [quickstart.md](quickstart.md).

Rationale: Questions and decisions drift apart when each skill keeps its own idea of the candidates, so both read one list. The record has to say who decided, so the helper gets one honest form for it instead of a workaround through a person's approval.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most four at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. No package is built or installed. Another session does the live test with the four examples.

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface, data","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
