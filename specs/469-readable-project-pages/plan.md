# Implementation Plan: A summary before the upload, and pages that never contradict each other

**Branch**: `marvinbuss-readable-project-pages` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #469](https://github.com/PerfectThymeTech/agentic-engineering/issues/469)

Q1 and Q2 point to [questions.md](questions.md). Paths below are relative to `cowork/architecture-workbench/`.

## Summary

Nearly every contradiction of the live test was in a part written by hand that
repeats what the generated part above it already says. So these parts go away:
the helper writes the summary, the question sheet and the context summary from
the registers. The same functions give the text of the card before the upload
and the list on the status page.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: Local JSON and Markdown files; no new field, no new register

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: `arch-orchestrator/SKILL.md` must not get longer (the
single-skill entry has about 80 characters left). #468 changes `upload prepare`,
the import, `cycle summary`, the commit and `confirm-access`. This change stays
out of them, apart from the lines of the commit that write the cycle summary, the
new sources and the readiness, and step 3 of *Upload the files* in `commit-modes.md`.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the five expected points and the low findings of the issue |
| II. Humans own decisions | Pass: the clarify answers and the approval come from a person. In the product, a person still decides about the upload and each save |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #469 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: no new source, permission or command for people; synthetic test data |
| VII. Simplicity | Pass: three written pages and their templates go away; no new command, field or register |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","tasks","current scope"]}

Rationale: The state of a project was written twice: by the helper from the registers and by the skill from memory. The second copy got old after each review. Removing it is simpler and safer than checking it.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most four at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. No package is built or installed. Another session does the live test.

Flow: The round of questions ends, by itself or with Stop. Cowork finishes the work and shows one card with the summary, the target folder and the choice to upload or not. After the upload, the person sees the same summary on the PC before the final confirmation. In the saved project, the status page and every other page show the same state.

Layout: On the card one labelled line per point. The status page has one table with four columns. Findings, questions and contradictions start with their own words, and the reference is in the last column or in brackets at the end.

Reading order: On the card the question first, then contradictions, open questions, decisions, requirements, the next meeting, the target folder and what the choice means. On the status page contradictions, waiting decisions, blocking findings and other findings, then the number of open questions with a link.

Accessible use: Every point starts with a text label. Nothing depends on color or an icon, tables have a header row, and no cell is only an ID except in the column for references.

### 1. The short summary (FR-001 to FR-004; Q1)

`short_summary(project: Project) -> str` in `tools/workbench.py` returns one
labelled paragraph per point: *Your sources disagree*, *Still open*, *Decided*,
*Required*, *Next*. A point without content is left out; if nothing is open, it
says so. It works with and without an open cycle and reads only the registers
and the manifest.

- A new function `_open_conflicts(project)` gives the two statements with
  sources, the question and who can settle it. The summary, the Stop or Continue
  card, the brief, the agenda and the status page all use it.
- Long lists are cut like today's list of open questions (`_named_gaps`). A
  question that belongs to a contradiction isn't named a second time.
- *Decided* is one line per decision: its title, the choice, and whether it's
  provisional, waits for its acceptance or is in force. The full decision text
  is still shown unchanged where it's asked for (#450).
- *Next* names the next meeting. If no date is known, it says that.
- Nothing in it comes from the clock, the path or the names of files. #468 calls
  this function for the terminal and adds its own words about saving.

`question summary --upload-to "<folder>"` returns the card before the upload:
question, summary, target folder, what the choice means, and the options
*Upload* and *Not now*. It also works without technical rounds.
`commit-modes.md`, step 3, then says only: show this card directly before each
upload of a cycle and send it unchanged. The rule to repeat the target folder
above every earlier card goes away. If the helper can't run, the skill writes
the same points by hand.

The Stop or Continue card gets *Your sources disagree* as its first point.

### 2. Generated pages (FR-005 to FR-007, FR-013, FR-014)

| Page | Today | From now on |
| --- | --- | --- |
| Cycle summary | Generated part, and below it a written one with status, counts, review, approvals and "Decision needed" | Generated: waiting decisions, blocking findings, contradictions, open questions, other findings, decisions, approvals, new sources, views, review, next meeting |
| Question sheet | Generated part, and below it the same questions as tables | Generated, with the question first and its ID last, and without internal counts |
| Context summary | Written, with counts | Generated from the evidence: what we know per topic, contradictions, topics with little evidence, replaced statements, sources |
| Agenda | Generated part, and written tables for decisions and conflicts | The written part keeps goal, people, items with minutes, and next steps |
| Slide outline | Generated part and written content | Unchanged, but names no finding |
| Backlog | "TBD", unless the question has its own date | The question's own date, otherwise the next meeting |

- The templates of the first three pages and the instructions for them go away.
  If a cycle summary or question sheet already has own text below the generated
  part, it stays.
- **Drafts written without Python:** the import needs these pages, but doesn't
  write them. One sentence in the skills covers this: write the page from the
  registers, and for the summary and the question sheet put everything between
  the two marks of the generated part. The first `render handoff` on the PC then
  replaces it, so no second copy stays.
- **A wrong question on the sheet** is a finding about that question, no longer
  about the page, and is settled by correcting the question. Findings of earlier
  cycles about a page are still settled as today.
- The context summary is handled like the backlog: `render handoff` writes it,
  the check before the transfer compares it, and it isn't an input of the review.
  It has no date of its own, so it changes only when the registers change.
  An earlier version, which `arch-context` wrote from the evidence register, is
  replaced once. The first line says that changes in the page are overwritten.
- The commit still changes the status, adds who confirmed, and lists people's
  decisions about findings after the last review. The block with carried
  findings goes away, because they are among the open findings of the generated
  part. The page takes the new sources from the source register. The commit also
  fills `inputs.newSources` with them, and refreshes the stored readiness checks
  together with the stored readiness.
- `_authored_problems` gets one rule: a finding ID (`F-###`) in the own text of
  the brief, the agenda or the slide outline is a problem and is named with its
  line, before the last review. The generated part still lists the IDs, so the
  checks that look for them in the pack stay. The rule in `arch-meeting` about
  not repeating a status goes away.
- The sentence about the questions says "no further question could be asked now",
  and how many were skipped and stay open.
- A project without the name of a Workspace has nothing to check there: R8 is
  `not-applicable`, and the start page doesn't mention it. With a name, R8 is an
  exception until somebody has verified it, as today.
- `meeting` returns `saveStatus`, the sentence that `question summary` already uses.

### 3. Statements and their sources (FR-008, FR-009)

- **Helper, `EV-06`:** today it compares a statement in the evidence register
  with its source. It now does the same for sentences that cite `EVD-###`: each
  product name that the helper already knows (`TECHNOLOGY_RE`, `PLATFORM_RE`)
  must occur in the statement or source text of at least one cited item. Common
  other names and plurals count.
  - It reads the own text of the brief, the texts of the options and the reason
    of a decision, each at its source. It doesn't read generated lines, such as
    the list of documentation pages with their limits, nor text below "Written
    earlier".
  - The finding names where the sentence stands as well as the cited evidence: the
    option (`OPT-###`), the decision (`DP-###`) or the brief. So the same evidence
    in two places gives two findings, and leaving out a false one hides no other.
  - The finding is major. So it goes back to be corrected, and after the third
    review it stays visible as open, like every major finding.
  - Tried on the live test's brief, this finds the sentence about Dataverse and
    nothing else.
- **Reviewer, new `EV-07`:** the statements about strategy, decisions and options
  that cite evidence say what the evidence says. The checklist gets one row and
  the skill one item in its list.
- `arch-options` gets one sentence: cite only evidence that says it; otherwise
  write it as an assumption or under what to check.

### 4. Plain words (FR-010 to FR-012; Q2)

- `_named(item)` gives the item's own words with the ID behind them:
  `'Member data is deleted 12 months after the membership ends.' (DRV-006)`. All
  texts of `deterministic_checks` use it, and no text says "traces to",
  "must-driver" or the name of a checkpoint. Type, severity, route and the key of
  a finding stay the same, so known findings are recognized. `review checks
  --write` refreshes the wording of a known finding that nobody has decided about.
  One with a person's decision keeps its wording, because the decision is bound to it.
- The status page gets one table instead of four: *What is open*, *Who can settle
  it*, *What it means*, *Reference*. The role of a question, the owner of a
  finding or the project's owner is who can settle it. The checkpoint name moves
  into the reference. The table of question counts becomes one sentence with a
  link to the backlog.
- The notes of the readiness checks become full sentences.
- `CV-01` (a mandatory requirement without a part of the solution) is raised only
  if there is a component inside the solution (Q2). Inside means every kind except
  person, external system and software system, which is the one box of the context
  view. A decision alone doesn't count, because a first conversation can end with one.
- If there is a decision point or a decision record but no such component, the
  status page has one line below the table: "The parts of the solution haven't been
  designed yet; 6 mandatory requirements wait for that." The number counts the
  requirements that `CV-01` would report. The same function gives both, so nothing
  is lost or named twice.
- A full design still gets this check: it can't be saved without a container view,
  and that view is made of components.
- **Findings of saved projects:** today a finding is settled only if an earlier
  review of the same cycle detected it. A finding that was saved in an earlier
  cycle and that the changed check no longer reports would therefore stop the
  second review. `_check_resolution` accepts it now, because the saved record itself
  shows that it was raised. The rule that the first review looks at the untouched
  copy stays (`_check_baseline`).

### 5. A slow pattern (FR-017)

`PROJECT_PATH_RE` allows a slash both between and inside the parts of a path. For
a long text with slashes and no extension at the end, the time doubles with each
slash. The new pattern allows it only between the parts:

`^(?![A-Za-z][A-Za-z0-9+.-]*:)(?![\\/])[^\s:*?\"<>|\\/]+(?:[\\/]+[^:*?\"<>|\\/]+)+\.[A-Za-z0-9]{1,8}$`

It needs 27 ms for 40,000 slashes. In 1.2 million random texts it differs from the
old one only for a doubled slash directly before a name that is nothing but an
extension (`a//.md`), which no project has.

### 6. Skills and documents (FR-015)

`arch-meeting` (steps 2, 3 and 8), `arch-context` (step 10), `arch-orchestrator`
(step 10), `arch-review` and `commit-modes.md` lose the instructions that the
helper now carries out. Two lists get back their indentation:
`arch-clarify`, *Who answered*, and `arch-context`, *Add items with*. The
design document, the operating guide, the changelog and the tests' README are
updated.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Check the written parts for old states | Free text can say "open" in many ways. A part that doesn't exist can't be wrong |
| Refresh the written parts after the last review | Reviewed text would change without a review |
| A new command for the summary | `question summary` already returns the card at the end of a round |
| Return the card from `upload prepare` | That command belongs to #468, and it knows only the files, not the target folder |
| Print the summary only in a message | Text before a tool call is folded away; only the text of a card stays visible |
| Let the helper compare the whole sentence with the evidence | Without understanding language, this reports every paraphrase. Product names are reliable; the reviewer judges the rest |
| Report `CV-01` in a first conversation, but with better words | Nobody can settle it there, and it fills the first pages with points about a solution that doesn't exist |
| Generate the slide outline and the agenda, too | Their content is a choice of what to talk about, not a state |

## Order and size

One pull request. Items 1 and 2 come first, because item 4 uses their functions.
The estimate is 350 changed lines in the helper, 400 lines of tests, and fewer
lines in the skills than today. No split is needed. Item 5 is independent and gets
its own commit.

Whoever merges second takes in the base once. If #468 merges first, it brings a
two-line version of `short_summary`, which this change replaces.
