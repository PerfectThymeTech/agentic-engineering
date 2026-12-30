# Implementation Plan: Ask for every deciding fact before a round ends, or name it

**Branch**: `marvinbuss-ask-every-deciding-fact` | **Date**: 2026-12-30 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #512](https://github.com/PerfectThymeTech/agentic-engineering/issues/512)

Paths below are relative to `cowork/architecture-workbench/`.

## Summary

The helper compares the facts that can rule out a technology with what is known and
what was asked. For that, the start of a round says which technologies it's about,
and a question says which fact it asks for. The rules from #473 for a recorded
decision then also work without one.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown skills

**Storage**: Local JSON and Markdown files; one optional field on a question and on a
decision point, and two in `technicalRounds` of a cycle

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: All skill texts together must not get longer (505,706 characters), and
`arch-orchestrator/SKILL.md` stays at 19,295 or below. Another session changes
`_durable_replace`, `_write_cycle`, `commit-modes.md`, and after that the pages (#513,
#515); this change stays out of them.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers each point of the issue |
| II. Humans own decisions | Pass: the approval comes from a person. In the product, only the person's Stop ends the questions early |
| III. Test-first | Pass: each task adds its failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench`, only #512 files |
| V. Separation of duties | Pass: separate reviewers check the pull request, another session tests live |
| VI. Secure by default | Pass: no new source, permission or command |
| VII. Simplicity | Pass: one comparison feeds the order, the end of the round, the texts and the example check |

## Design

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface, data","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","current scope"]}

Rationale: The helper didn't know the open facts, because it only knows what a recorded decision waits for, and a first conversation has none. The question about the model existed, but nothing marked it as deciding. The question about the steps didn't exist, and only a list can show what is absent. More text in the skill wouldn't help: the rule to ask for the missing facts already stands there.

Checks: New tests fail before each change and pass after it. During development only the affected test files run. At the end every Workbench test file runs as its own process, at most three at once with low priority, plus `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only`. No package is built or installed. Another session does the live test.

Flow: The Workbench reads the notes, says which technologies it has to decide, and which facts it already knows. Then it asks for the open ones, one card at a time, the deciding ones first. When none is left, or the person stops, the summary names what is still missing and who can know it.

Layout: The block for a decision from #473. A technology without a decision has the first line "Not decided yet" and the list "Missing". If no AI is needed, one line says so.

Reading order: The technology first, then the missing facts, each with who can know it.

Accessible use: Text labels and lists only, as in #473. No color, icon or table carries meaning.

### 1. What decides (FR-001, FR-002)

`DECIDING_FACTS` in the helper names, for each of the four technologies, the codes that
stand under *Ruled out by* in `technology-decisions.md`, each with its fact in words and
the role that likely knows it (question bank). A test compares the codes with that file,
so the two can't drift apart.

| Technology | Facts |
| --- | --- |
| AI platform | `QB-AI-01`, `QB-USR-01`, `QB-USR-03`, `QB-AI-12`, `QB-AI-04`, `QB-DLV-06` |
| Runtime | `QB-INT-11`, `QB-DLV-13`, `QB-DLV-10`, `QB-DLV-06` |
| Data store | `QB-DAT-01`, `QB-DAT-11`, `QB-DLV-06`, `QB-DLV-10` |
| Integration | `QB-INT-04`, `QB-INT-08`, `QB-INT-03`, `QB-DLV-10`, `QB-DLV-06` |

- `question start --decision "AI platform" --decision Runtime [--known QB-USR-01=EVD-004 ...]`
  states what the round is about and what the sources already say. `--decision none`
  is allowed; leaving it out isn't. `--known` takes only a fact that counts
  (`_fact_problem`, #450).
- A question gets the optional field `decides` with one code. A decision point gets the
  optional field `technology` with one of the four names or `other`. While a round is
  about a technology, `add` refuses a technology decision without it.
- `_fact_states(project, entry)` gives each fact of the round's technologies one state, in
  this order (the questions are those with its code, each followed to its last follow-up):
  1. **open** if one of them was never asked. `_was_asked` and `_lapsed` decide that, as in
     #473, so a handed-over question counts as asked, and an outdated file answer doesn't;
  2. **open, without a question** if there is none and `known` names nothing that still
     counts;
  3. **asked** if one of them has no answer that counts (`answered`);
  4. **known** otherwise.
- A technology isn't looked at if one of its decisions is final (`selection` and not
  `is_provisional`), or for the AI platform if `TOP-ai` has `applies: false`.

### 2. The round (FR-003, FR-004, FR-007)

| Place | Change |
| --- | --- |
| `_deciding_questions` (#473) | Also returns the questions that make a fact open (state 1). So order, audience and depth follow without new rules |
| `question_budget` | New `factsWithoutQuestion` (state 2). While one of the two lists isn't empty, an automatic stop doesn't count, no other question is eligible, and the round is `active`, or `decision` if all slots are used |
| `question start`, `next`, `stop` | Name the facts without a question. `next` says: add one for each from the question bank with `decides`, then run it again. `stop --reason no-blocking-questions` is refused |
| `_preflight` | Refuses with the same words, unless the person stopped |
| `question next` after the last allowed review | `ask` is empty and `next` says that the question belongs to the next cycle |

`_preflight` also refuses a round of the open cycle without `decisions`. An open cycle is
always finished with the package it was started with, so only a draft written by hand can
lack it. Saved cycles aren't checked.

### 3. The texts (FR-005, FR-006)

`_undecided(project)` writes one block per technology in the form of #473:

- "Not decided yet: AI platform", then *Missing* with one line per fact that isn't
  known: the question and who can know it, or the fact in words, the role that likely knows
  it and "nobody was asked". For a technology with a provisional decision, whose own block
  names what it waits for, the first line is "Also open for AI platform", with only the facts
  that the decision's block doesn't name. A final decision has no such block.
- "No AI: *{note}* (*{basis}*)", if `TOP-ai` has `applies: false`. The helper adds no reason
  of its own, because the topic can also be out of scope.

It reads the newest cycle whose round is about a technology, so the text stays after the
save and in the next cycle until a newer round replaces it. Section 4 of the brief,
`option text`, the card at the end of a round and the card before the upload use it; the
cards in one line per technology. The first two return early today if there is no decision
point; that goes away.

### 4. The skill texts

- `technology-decisions.md`: which decisions a project needs, `--decision` and `--known`
  replace the sentences about looking up and asking for missing facts. `QB-AI-04` says
  that a rule without the name of the model is open. If fixed rules are enough, the skill
  records it with `depth --topic TOP-ai --applies no --basis {Q or EVD} --note`; this
  replaces the present rule about showing a decision without AI.
- `arch-clarify`: `decides` in the list of fields; the start of a round has the new
  arguments; a fact in `factsWithoutQuestion` gets a question from the bank; a draft
  written by hand keeps `decisions` and `known`, too.
- `arch-options`: `technology` in the list of fields of a decision point.
- `arch-orchestrator`: offer only the question that `question next` returns.

Every added sentence replaces one. The direction of a first conversation stays, but its
"what is missing" goes away, because the helper writes that.

### 5. The example projects (FR-008, FR-009)

- New check `deciding-facts` in `golden.py`: the round is about the technologies that the
  check names, no fact of them is open unless the person stopped, and section 4 contains
  the helper's block for each one that isn't decided, unchanged. That proves "named",
  because the block has every missing fact with its role. `claims-check` uses it for AI
  platform and runtime, `sparse-first-call` for the AI platform.
- For `claims-check` the check also needs the approved model: known (`waitsFor`), or a
  question that matches `conditionMatches` (both from #473), because the notes give the
  rule without the name.
- `max-question-depth` of `sparse-first-call` doesn't count questions with `decides`. Its
  limit of eight questions stays; six facts decide the AI platform.
- `no-technology-question` skips cards about sources, and accepts a title that asks what a
  plan includes. The answers don't count, so a choice between products with licences still
  fails.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Only a stronger sentence in the skill | The sentence is there and was skipped in two of three projects |
| Record a provisional decision in a thin project | Needs three compared options and a context view before anything is known, and doesn't find a fact without a question |
| Let the helper read `technology-decisions.md` | The file stands in another place in each package layout, and a changed table heading would break the helper |
| Let the helper guess from the topic which question asks for which fact | Wrong in the live run: two questions about AI, one of them deciding nothing |
| Require all facts of the list, not only those that rule something out | 24 facts instead of 14; nobody answers that in a first conversation |
| Recognize the technology of a decision from its title or options | Titles are free ("How the finder runs"); a wrong guess would hide missing facts |
| Store the known facts as answered questions | Possible today with `--evidence`, but six more entries in the list of answers for each project |

## Order and size

One pull request. The estimate is 170 changed lines in the helper, 45 in `golden.py`,
300 lines of tests, and no more skill text than today.
