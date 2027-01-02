# Implementation Plan: Show what is open, explained and saved

**Branch**: `marvinbuss-fix-visible-gaps` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #384](https://github.com/PerfectThymeTech/agentic-engineering/issues/384)

## Summary

Put the text that a person needs into the part of the dialog that Cowork
shows, and stop pages from stating a save status that later becomes wrong. All
code changes are in `cowork/architecture-workbench/tools/workbench.py` and one
optional field in `schemas/question.schema.json`. Paths below are relative to
`cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Python 3, standard library only, as today

**Storage**: Local JSON and Markdown files; one new optional field

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: No new command, mode, stage or file; at most 20,000
characters per skill entry (`arch-orchestrator/SKILL.md` has 19,333)

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers all nine points |
| II. Humans own decisions | Pass: implementation waits for approval; no approval rule changes |
| III. Test-first | Pass: T001 adds the failing tests before any fix |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: unsafe source addresses stay withheld; synthetic test data |
| VII. Simplicity | Pass: text moves to a visible field; two checks are shared instead of copied |

## Design

1. **Context in the question (AC-001).** `render_card` builds the `question`
   field of the native card from the title and one line per point. A point
   without content has no line. `header`, `message`, the options and their
   order stay.
2. **Explain (AC-002, AC-003).** `question answer --choice 5` needs `--text`
   with the explanation. The tool first checks that the pending card is
   unchanged, as today. Then it stores the explanation with the question and
   returns the card, which now contains it. Without `--text` it stops before
   any change:

   > Q-014: Explain needs the explanation. Repeat this command with --text
   > "<what the question means, an example, what each option leads to>".
   > Nothing was recorded and the card is still pending; don't ask the person
   > again.

   So the agent corrects one call and shows the returned card. The text and
   Markdown formats show the explanation too.
3. **Stop or Continue (AC-004).** `question summary` builds the question from
   the open points and the save state, and returns `header` and `message`. At
   most five points per group are named, then "and N more". `options` stays
   `["Stop", "Continue"]`. `saveStatus` says the same as the dialog.
4. **Target path (AC-005).** Text only: `arch-onboarding/SKILL.md`,
   `commit-modes.md` and the orchestrator tell the agent to post the full path
   and the file names before a step that makes Cowork ask for a folder or an
   upload.
5. **Status page (AC-006).** `render_current_status` adds the open major
   findings with CP6 to *Checkpoints waiting for a decision*. A finding whose
   CP6 question is already listed isn't repeated.
6. **Save status on pages (AC-007).** See the next section.
7. **Agenda finding (AC-008).** The function that accepts the question sheet
   of the current pack as proof also accepts `agenda.md` of the same pack. All
   later checks use this function, so nothing else changes.
8. **Options before their decision point (AC-009).** The check that refuses a
   new decision point becomes one function. `add` also calls it for an option
   whose decision point doesn't exist yet.
9. **Refusal in a draft (AC-010).** Without the marker of a private working
   copy, the message names the draft's way: set `handoff: true` and
   `handoffAt` with the current mode and sparse flag in `cycle.json`
   (`commit-modes.md`, draft step 3).

## Pages after a commit (AC-007)

The brief is a hashed input of the review, so a commit must not change it.
Therefore these sentences aren't written in the first place:

- **Cause**: the orchestrator skill says "Say 'pending: not committed' until
  then" without saying where, and the summary template uses "CP8: confirm this
  summary" as its example for *Decision needed*. Both texts change. The save
  status belongs in the chat and in the status line of the summary only.
- **Check**: the existing page check (`render handoff`, before the review)
  refuses such a sentence in the brief, agenda, question sheet and slides, and
  a CP8 request also in the summary. It names the page and the line. The
  pattern is narrow: "The customer has not committed to a date" passes.
- **Commit**: only the summary changes, at the same place as today: in the
  copy that will be published, after the check that the person's confirmed
  copy is unchanged and before the digests for the read-back are computed. It
  gets one more line: `CP8: commit summary confirmed by <name> on <date>`.

So no stored review hash, approval or read-back check changes. A brief from an
earlier cycle that still has such a sentence is refused in the next cycle
until it is corrected there; earlier cycles stay as they are.

## Dialog text

After **Explain**:

```text
Which identity provider should the assistant use?

Explanation: This decides who can sign in. Example: with option A, guests need an invitation.

Why it matters: It sets who can use the pilot.

What we know: IT lead, 2026-12-02: "All staff have an account."

Public sources:
- SRC-004: Identity overview - https://learn.microsoft.com/entra/identity/ (Microsoft, consulted 2026-12-20)
```

At the end of a round:

```text
Stop here or continue with another technical round?

Open for you: Which region hosts the data? (Q-012)

Open for others: How long must records be kept? (Q-015, Compliance lead)

Saved: Your answers are saved in the work folder, but not yet in the project record.
```

Flow: The person sees the question with its context, chooses, and after Explain gets the same question with the explanation. At the end of a round the person sees the gaps and the save state, then chooses Stop or Continue.

Layout: Plain text in the question field, one paragraph per point with its label first; the options stay below it as today.

Reading order: Question, explanation, why it matters, what is known, sources, then options. For Stop or Continue: question, own points, other people's points, save state, then options.

Accessible use: Every point has a text label, nothing depends on color or an icon, and the short heading stays the question alone.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| A stricter rule to post the text in the chat first | The live test showed that the rule isn't followed reliably |
| Correct the brief and agenda at commit | Changes a reviewed page after its review and needs new exceptions in the hash checks |
| Accept Explain without text and only warn | The repeated dialog would again show no explanation |
| Delete options together with a refused decision point | Needs a rollback over two commands; refusing the option first writes nothing |

## Project Structure

```text
cowork/architecture-workbench/
  tools/workbench.py
  schemas/question.schema.json
  tests/test_visible_state.py       # new: one or more cases per point
  tests/test_contracts.py           # card contract and Explain calls
  skills/_shared/interaction-standard.md
  skills/arch-orchestrator/         # SKILL.md, commit-modes.md
  skills/arch-clarify/              # SKILL.md, question-contract.md
  skills/arch-context/, arch-review/, arch-onboarding/, arch-meeting/
  docs/implementation-design.md, docs/platform-verification.md
  CHANGELOG.md
```

Other existing tests that record Explain get the `--text` value. Supporting
design: [research.md](research.md), [data-model.md](data-model.md),
[contracts/cli.md](contracts/cli.md) and [quickstart.md](quickstart.md).

Rationale: The live test showed which field Cowork displays and that written rules alone aren't followed, so the tool puts the text there and refuses what would become wrong. Each other point is one local correction at its cause.

Checks: One named test per point fails before the fix and passes after it. Then every test file of the Workbench (at most four at once), `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and `package-skills.py --layout both --check-only` run locally. No package is built or installed. The live retest checks the dialog layout, the Explain text, the gaps at Stop or Continue and the path before Cowork's own prompts.

Evidence: {"track":"standard","reason":"interaction, interface, data","required":["spec","ledger","scope","expected outcome","requirement link","visual decision","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","tasks","reproducer and linked fix","failed reproduction","passing regression","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
