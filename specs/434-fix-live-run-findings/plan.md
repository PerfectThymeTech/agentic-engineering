# Implementation Plan: Fix the findings of the live run of 2026-12-29

**Branch**: `marvinbuss-fix-live-run-findings` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #434](https://github.com/PerfectThymeTech/agentic-engineering/issues/434)

## Summary

Two arguments for the existing `meeting` command, the same values taken over at
the import, one changed sort order, and corrected or removed text for the rest.
Paths below are relative to `cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: `arch-orchestrator/SKILL.md` must not get longer; no schema change; no
new check that can block a commit after the last review

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers all six points of the issue and the documentation |
| II. Humans own decisions | Pass: implementation waits for approval; Skip never approves a gate |
| III. Test-first | Pass: T001 adds the failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: values are checked before they are written; synthetic test data |
| VII. Simplicity | Pass: an existing command and existing generated text; texts get shorter where possible |

## Design

1. **Set the meeting (`tools/workbench.py`, `meeting`).** New optional
   arguments `--date yyyy-mm-dd|TBD` and `--title TEXT`. The command first
   checks the open cycle and both values, puts the title on one line and saves
   them in `state.nextMeeting`. It creates no pack, so a date set early doesn't
   change the next step that `cycle start --resume` names. If the cycle already
   has a pack, only date and title in its `meeting.json` change. The folder keeps its name and identity, so
   findings, reviews and links that refer to it stay valid, also after the last
   review. A stale summary or generated block is already refused later, so the
   next steps are the normal ones, `render handoff` and `cycle summary`. The
   skill says to set a date as soon as somebody names it, before the pack is
   reserved. The old rule "rescheduling requires a fresh instance" goes away
   for the open cycle; a new cycle still gets its own pack. The page templates
   name date and title only in the generated part, so a page that is already
   written and reviewed stays as it is. A title that the record already has is
   kept unchanged if only the date is given. Once a save has begun, the command
   refuses, because the retry needs the working copy as it was confirmed.
2. **Import (`_overlay`).** The manifest never leaves Cowork, but `meeting.json`
   does. If the imported cycle has a pack, its date and title go into the
   manifest of the new working copy when they differ from it. The existing
   check of cycle and instance follows. A wrong date or a new title with line
   breaks is refused. The digests come from the transferred files and stay the
   same. Import, stage and preflight share this code.
3. **Agenda (`arch-meeting`).** The generated part of the agenda already lists
   the open blocking and major findings, the conflicts and the carried-forward
   findings, and a stale one is refused. So the table "Blocking, major, and
   carried-forward findings" goes out of the template. Step 2 says that the
   generated part lists them and that the authored text may refer to a finding
   but not repeat its status or severity.
4. **Check before the review.** `commit-modes.md` step 5 and the operating
   guide say: `--before-review` is for a draft folder. In a private working
   copy, the last review runs the same check itself, so there is nothing to
   run. The error of `cycle preflight` without `--draft` says the same. Step 7
   of `arch-orchestrator/SKILL.md` names the draft folder instead of "the last
   draft review"; the sentence gets shorter.
5. **Risks in the brief (`arch-discovery`, step 7).** It fills section 11, too:
   every open `RSK-###` from `risks.json`, and "Not yet known" only without
   one.
6. **Stop or Continue (`round_summary`).** A list with more questions than the
   card names (five) is sorted once: first questions without any answer, then
   those that somebody couldn't answer, deferred or only proposed an answer to.
   Within each part the order stays. A shorter list keeps its order.
7. **Skip.** One rule in `interaction-standard.md`: a card that comes back from
   the person without a choice is Skip. An error, a reported cancellation, an
   interruption or a card that is still open is no answer. The recovery rule
   with "I couldn't tell whether you skipped" goes away. `arch-clarify`, its
   question contract, the contract test for Skip and the operating guide follow
   this rule and get shorter. The command stays `question answer --skip`.
8. **Documentation.** `docs/platform-verification.md` gets one row with the
   observed prompt and its limits. The rows about one confirmation per file and
   the open point "one save of several files" are adapted. `CHANGELOG.md` gets
   one entry.

Flow: The person names a date, Cowork sets it before it writes the pack, and the import on the PC takes it over. A card that comes back without a choice is saved as Skip, and the next card follows.

Layout: Unchanged; the Stop or Continue card keeps its parts "Open for you", "Open for others" and "Saved".

Reading order: As today. In a list that the card cuts, questions without any answer come first, then the others in their order today.

Accessible use: Plain text as today; no meaning depends on color or an icon.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| A new command for the date | `meeting` already reads the date and owns the pack |
| A new pack for a new date in the same cycle | The old one stays behind with the old date, fails lint if it is empty, and findings on the agenda lose their page |
| Rename the folder to the new date | Findings, reviews and links name the path |
| Transfer the manifest | It holds the state of the record, not of the draft |
| Refuse or warn about an agenda that repeats a closed finding | The agenda may not change after the last review, so a commit could be blocked without a way out; a word search would also hit correct sentences |
| Let `cycle preflight` run on a working copy | The last review already does the same check |
| Lint for "Not yet known" in the brief | One corrected instruction is enough for a low finding |
| Keep asking after an empty card | The person has already answered; Skip leaves the question open and approves nothing |

## Project Structure

```text
cowork/architecture-workbench/
  tools/workbench.py
  skills/_shared/interaction-standard.md
  skills/arch-clarify/SKILL.md
  skills/arch-clarify/question-contract.md
  skills/arch-discovery/SKILL.md
  skills/arch-meeting/SKILL.md
  skills/arch-meeting/templates/agenda.template.md
  skills/arch-meeting/templates/question-sheet.template.md
  skills/arch-meeting/templates/slide-outline.template.md
  skills/arch-orchestrator/SKILL.md
  skills/arch-orchestrator/commit-modes.md
  docs/implementation-design.md
  docs/operating-guide.md
  docs/platform-verification.md
  tests/contract-tests/default-unknown.test.md
  tests/test_live_run_findings.py
  tests/test_review_fixes.py
  CHANGELOG.md
```

Supporting design: [research.md](research.md), [data-model.md](data-model.md),
[contracts/cli.md](contracts/cli.md) and [quickstart.md](quickstart.md).

Evidence: {"track":"standard","reason":"intentChanged, interaction, interface","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","tasks","current scope"]}

Rationale: The date is already stored in one place and the agenda already has a generated list, so an argument, one transferred value and removed text solve the two important points. The other four need one sort order and corrected texts.

Checks: The tests for AC-001 to AC-007 fail before the change and pass after it. They call the real command line for the date (before and after the pack, after the last review, wrong values), carry it through handoff, import and commit, and close a finding in the last review round before a commit. The texts are checked in the sources. Then every test file of the Workbench (at most four at once) and the three lint commands run locally. The live test checks the Skip button and that Cowork follows the texts.

## Constitution Check (after design)

No change to the results above. No exception is needed.
