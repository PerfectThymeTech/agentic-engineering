# Implementation Plan: A technology decision becomes final when its facts are there

**Branch**: `marvinbuss-final-technology-decision` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #450](https://github.com/PerfectThymeTech/agentic-engineering/issues/450)

Q1 to Q3 point to the answers in [questions.md](questions.md). Paths below are relative to `cowork/architecture-workbench/`.

## Summary

One function in the helper says whether a fact counts, and one says what a
decision still misses. Everything else uses these two: the gates, the pages, the
review and the text that Cowork shows. Two special cases go away: the
suggestions of test agents and the approval per documentation page.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: Local JSON and Markdown files; optional fields, no new register

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: `arch-orchestrator/SKILL.md` must not get longer (the
single-skill entry has about 80 characters left). The save and import functions,
`commit-modes.md` and the PC commands belong to #455 and stay untouched, apart
from three conditions (design item 3: the order of assessment and decision point,
and a thin project; design item 2: the name that confirms a save) and one
sentence in
`commit-modes.md` that still calls a scripted answer a suggestion. That sentence
changes only on a base that contains #455. If this pull request merges first,
the one for #455 takes it over.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the six expected points and the three small ones of the issue |
| II. Humans own decisions | Pass: the clarify answers and the approval come from a person. In the product, a named person still accepts each decision record and each save of a real project |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #450 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: a fixed list of sites, reading only; a real project refuses test agents; synthetic test data |
| VII. Simplicity | Pass: extends existing commands and fields; removes two special cases and several texts |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface, data","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","current scope"]}

Rationale: A decision stayed provisional because three places had their own idea of a fact: the questions, the state of the whole project and the free text of the decision. One function for facts and one for missing facts remove the difference at its source.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most four at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. No package is built or installed. Another session does the live test.

Flow: The person gives facts in the conversation, on a card or in a file. After the last one they read the final decision, and a named person accepts its record. They approve the official documentation once, when it's first needed.

Layout: The approved block with one labelled line per point. *Check before acceptance* is a new line of the same kind, only if there is something to check.

Reading order: "Decision" or "Provisional" first, then why, the deciding facts, what is missing, what would change it, what to check before the acceptance, and the note about objecting.

Accessible use: Every point starts with a text label. Nothing depends on color, an icon or a table, and the test notice is a sentence.

### 1. One rule for facts (FR-001, FR-002)

`answered` in `tools/workbench.py` becomes the only place that decides whether a
question is answered. `unresolved` keeps no conditions of its own.

An answer counts when one of these is true:

| Where it comes from | Stored as | Counts while |
| --- | --- | --- |
| Said in the conversation or answered on a card | `human` | always, unless it's partial or an assumption |
| Provided in a file | `file`, new, with the evidence ID | the evidence is current, isn't an inference, and is in no open conflict |
| Test agent in a test project | `scripted` | the project is a test project |
| "You choose" | `delegated` | never; it stays a suggestion |

`question answer --evidence EVD-###` records an answer from a file. The helper
takes author and statement from the evidence. It accepts only statements from an
included source that isn't public documentation. `arch-context` answers the open
questions that a new file covers, in the step that records the evidence.

- **Same view everywhere:** `current_answers`, the question counts and the
  status page use `answered` instead of reading the stored status. Pages show
  "from a file" with the date of the source. The entry's own time is the moment
  of recording, because the checks before a save need it.
- **Rounds:** an answer from a file isn't a question that was asked. It counts
  like a fact from the request, uses no slot and never answers a pending card.
- **Binding:** the evidence ID belongs to the answer event, and
  `_matching_answer` compares it. Another statement needs a new answer.
- **Accepted records stay accepted:** for an accepted decision record, an answer
  from a file counts if it was there at the time of the acceptance. Both times
  are stored, and answers are append-only. So the record can still be saved when
  the statement is contradicted later. The review then reports it, and a
  proposed replacement is the way forward, as today. A new acceptance and a
  proposed replacement always use the facts of today.

### 2. Test projects (FR-007 to FR-009)

- In a test project, a `scripted` answer answers the question, also on a
  checkpoint card. Approvals take the test agent's name. The helper stores a
  scripted answer always as `Test agent` or `Test agent for <name>`, so a
  fictional or real name can't stand alone.
- **CP6** has three places that treat a scripted answer as a suggestion:
  `_cp6_binding`, `dispose_finding` and `_check_cp6`. In a test project they
  take the same way as for a person, with the same binding to card, review and
  finding.
- **Real projects:** one check. `lint_tree`, which already runs before every
  save, reports a name that begins with "Test agent" in a register, the cycle
  record or the manifest. The name that confirms the save is the only one that
  is recorded afterwards, so the existing check of this name refuses it, too.
  As today, a real project refuses `scripted` answers and drafts with another
  test mark.
- **Pages:** the test notice of the start page also goes into the generated part
  of the brief, decision pages, decision records, agenda, question sheet,
  slides and summary.
- The skills say one thing: in a test project, "a person" includes the test
  agent. If the request says that a test agent acts, use "Test agent" wherever a
  name is needed, never the account's name.
- Suggestions of earlier test projects stay suggestions.

### 3. A decision needs only its own facts (FR-003; Q1)

**Its facts are recorded.** A technology decision point gets `facts`, the list of
questions, statements and requirements that decide it. At least one is needed,
and each one must count under item 1. Approved product documentation also counts
here, if its conclusion isn't open, but never as an answer to a question. So
"nothing is missing" can't mean "nothing was written down".

**Early decisions carry a mark.** If the normal gates would refuse a technology
decision point, the helper records it with `early: true`. In a thin project it
does so only when nothing is missing. In any other project the decision can also
be provisional. A full design has begun when a decision point without this mark
exists, or when an assessment that was saved after a decision point said
`candidate-design`. An older assessment doesn't count. Both are stored facts, so no check has to guess later what
was true when the decision was made. Decision points of earlier builds have no
mark, so nothing changes for them.

| Today | For an early decision |
| --- | --- |
| Refused below three facts per topic, and before all core topics are known in detail | Not checked |
| Must come after the saved assessment, and freezes it for the rest of the cycle | Neither. Discovery goes on, and the assessment can be repeated |
| Counts as the first design, so `candidate-design` is skipped | Doesn't count until a full design has begun |
| Can raise the maturity to M2 or higher, which demands four more architecture views | M2 needs a full design that has begun |
| Refused by the check before a save in a thin project | Allowed, with its options and its record |

The provisional context view stays required, as for every save after discovery.
Rules, risks and every other part of a design keep all gates. The brief for a
first conversation (`cycle provisional`) ends when a decision point is recorded.

**Options with their decision point:** options alone are still refused in a thin
project. So `add --prefix DP` also accepts the three options themselves and
creates everything in one step. Nothing can stay behind, and the skill needs one
command instead of three.

### 4. One source for the text and the conditions (FR-004, FR-005, FR-006; Q2)

`missing_facts(project, dp)` returns the open questions that are linked to the
decision, the `facts` that no longer count, and the open conditions of the
recommendation.

**Conditions** are IDs. A question is open until it's answered. A product fact
points to the research entry that couldn't confirm it (`conclusion: unresolved`).
Such an entry already holds what was looked for and where, so the helper takes
the words from it. The condition is settled when a newer entry replaces it with
another conclusion. Words without an ID are allowed only if no page could be
read at all; they stay missing until the next research removes them.

**Which product facts are conditions.** Only those without which another option
would win. The conditional recommendation already demands an ordered route for
each option, so the other option is named there.

**Check before acceptance** is a separate part of the text and never makes a
decision provisional. The helper lists the open questions of the proposed
record there, and the skill adds the other unconfirmed product facts in words,
not as questions of the record. `adr accept` waits for the missing facts and for
the open questions of the record, as today.

- The helper writes the first line, *Deciding facts* from `facts`, and *Missing*
  from `missing_facts`. The skill provides only *Why*, *This would change it* and,
  if needed, words for *Check before acceptance* in `--reason`. A text with one of the generated parts is refused, with the
  advice where the fact belongs.
- A question named as a condition is linked to the decision automatically.
- A decision is provisional exactly while its recommendation is conditional or
  `missing_facts` returns something.
- The decision stores its deciding facts as ID and wording, and its digest
  includes both. If an answer or statement changes under the same ID, the
  helper asks for a new decision. For a proposed replacement the function looks
  at the replacement; the accepted decision keeps its wording and its digest.
  Digests of earlier decisions have no facts and stay valid.
- `question answer` names the decisions that now miss nothing and says to decide
  again. If that doesn't happen, the review reports it as a finding for
  `arch-options` (`DQ-08`, major), before the save.
- A decision of an earlier build has no `facts`. Its stored text is shown, with
  the first line and the *Missing* part of today.

### 5. The same text everywhere (FR-013 to FR-015)

- `option select` returns the decision text, and `option text` prints the text
  of one or all decisions. The skills say only: show it unchanged. The rules for
  writing a summary of a decision go away.
- As soon as there is a decision point, the helper writes sections 4 (the
  decision texts) and 9 (the decision records) of the brief completely, and the
  skills write nothing there. The part at the top links to section 4 instead of
  repeating it. `option select`, `adr accept` and `render handoff` refresh both.
  This happens before the last review, like every change of a decision.
- Text that already stands in these sections stays below the line "Written
  earlier". This is the direction of a first conversation (#425), which has no
  decision point yet, or the text of an older version. Nothing is searched for
  or removed.
- The status page calls a major finding a finding. It names CP6 only for a
  blocking finding or an open CP6 card, and CP1 for sources that wait for an
  approval.

### 6. One approval for documentation (FR-010 to FR-012; Q3)

- `approve --checkpoint CP1 --official-docs` stores an ordinary approval with a
  scope instead of source IDs. It takes a card answer or the person's own words,
  as CP1 does today. The decision `exclude` withdraws it.
- `_documentation_approval(project)` finds the latest one across all cycles.
  `_source_permission` accepts it for a page on the list, after its checks for
  excluded sources and allowed source types, which keep the last word. The
  source shows who approved the documentation, and the current time and cycle as
  its inclusion, so the order of the entries is right.
- If every proposed source is on the list and no approval exists, the source
  card offers "for the whole project", "only these pages" and "none".
- With the approval, a page on the list is included when it's registered. The
  helper compares host and path; the forum on learn.microsoft.com is excluded.
- The checks for clean addresses and for search terms stay. The brief already
  lists each used page with title, address and date.

### 7. Texts and examples (FR-016)

- Shorter: `technology-decisions.md` (*Show a decision*), `arch-options`,
  `arch-research`, `arch-context`, `checkpoints.md`, `routing-table.md`,
  `question-contract.md`.
- `handbook-helper` gets the fact that people ask in their own words, and
  `bike-library` which licences the volunteers have.
- The example tests run each project three times: facts as answers, facts as a
  note, and with thin other topics. The prepared projects were complete until
  now, so the tests couldn't find the gates of item 3.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Lower the limit of three facts per topic | Moves the problem; a decision would still depend on unrelated topics |
| Let the note count without closing the question | Two rules for facts again; the question would stay on the meeting sheet |
| Record the note as a person's answer in the conversation | Not honest: nobody said it there |
| Ask the person to confirm what their file says | One more question for a fact that is already there |
| Mark test agents with a new field | Every page and check would have to read it; a name is visible everywhere |
| Keep suggestions of test agents and add a "test acceptance" | A second way through every gate that only tests use |
| Store the documentation approval in the project settings | Settings can't change inside a cycle, and the approval would have no history |
| Read the *Missing* part from the text | Free text can't be compared reliably; writing it is simpler than checking it |
| Let the helper decide again on its own | The choice may change with the new fact and needs a reason |
| Delete earlier text in sections 4 and 9 | It can contain reasons of people |
| Treat every unconfirmed product fact as missing | Most of them change nothing; decisions would stay provisional again |
| Count answered questions as facts per topic, so that small projects aren't thin | Helps only near the limit; `handbook-helper` with a note alone would stay at 2.8 |
| Reopen a question when its statement becomes invalid | An accepted decision could no longer be saved, and the history would change |
| Check names of test agents at the start of each command and at each write | An honest name in the private working copy is visible and does no harm. The check before the save keeps it out of the record |
| Search old briefs for the sentence that there are no decisions and remove it | Repair code for a few test projects; a label is enough |
| Tell from the current state whether a decision was early | The state changes in the same cycle, and a view that the maturity demands would be the sign for the maturity |

## Order and size

Two steps in one pull request: items 1 to 4 make decisions final, items 5 to 7
make them visible and cheaper to reach. The estimate is about 500 lines in the
helper and the skills, and 700 lines of tests. If the diff without test data
gets larger than about 1,500 lines after T004, I propose a split after that task.
