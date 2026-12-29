# Implementation Plan: One prompt per upload, test agent only, and a cycle that goes on

**Branch**: `marvinbuss-single-prompt-test-agent` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #472](https://github.com/PerfectThymeTech/agentic-engineering/issues/472)

## Summary

Five small changes in the helper take over what the skills only asked for: it
writes "Test agent" and the test note itself, repeats the upload rule where it
is needed, counts reviews from the newest approved source, and reports what
`cycle discard` did. Texts that become unnecessary go away. Paths below are
relative to `cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: No skill text gets longer; no new field in the project, no new
option and no new card. The content of the generated pages, the status page and
`short_summary` stay with #469.

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the issue |
| II. Humans own decisions | Pass: implementation waits for approval; more reviews are possible only after a person approved a new source |
| III. Test-first | Pass: T001 to T003 add the failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: names are replaced only in projects marked as a test; only the person's own lock is released; synthetic test data |
| VII. Simplicity | Pass: the limit is computed from existing data; instructions are removed |

## Design

1. **Test agent in one place.** After reading the arguments, `main` looks at the
   project behind `--record` or `--root`. If it is marked as a test, `--by`,
   `--user` and `--confirmed-by` become "Test agent", and
   `--response-source human` becomes `scripted`; `delegated` stays. The default
   name of `question answer` is covered, too. `--objection-by`, `--owner` and
   `--evidence` keep their names, because they name people from the notes.
   `cycle reconcile` isn't changed: it checks that the owner of the project
   calls it.
2. **Test agent in places without such an argument.**
   - `init` records "Test agent" as the person who started `C000`. The owner
     stays.
   - Rows for `add` and `update`, also from `sources.json`: `by` under
     `includedBy` and `approval`. `speakerOrAuthor` stays.
   - `upload prepare` prints the PC block for "Test agent" if the draft is a
     new test project, or if the draft's cycle was started by "Test agent",
     because a cycle draft has no manifest. `save` on the PC replaces the name
     itself as in item 1.
3. **Example projects and tests.** Replace the real person in all eight
   `seed.json`, in the input notes and in the tests by invented people.
4. **The upload rule in the result.** `cycle handoff` and `upload prepare`
   return in `next` the same text with the number of files: "Call the OneDrive
   upload tool directly, once per file, with all N calls in parallel in one
   single step. Don't call it from a script: a script needs one prompt per
   file. Don't create folders first: the upload creates them." Then follows, as
   today, comparing the names and giving `pcCommands`, or asking for the path.
   `upload prepare` says it also when no command can be printed yet. Step 4 of
   *Upload the files* in `commit-modes.md` then only points to `next` and keeps
   what to do if the tool can't take all files.
5. **Review limit.** `review_limit(project)` replaces the fixed 3:
   3 + the number of this cycle's reviews that were written before the newest
   approval of a source. Only `includedBy.at` of a source counts that isn't
   public documentation, and no time in the future. So three reviews are
   possible after each new source, and without one the limit is 3 as today.
   A source that is excluded later keeps its `includedBy` and still counts;
   otherwise the review of its withdrawal would be refused.
   Nothing is stored. A source always needs CP1, so a person decides every
   time. Statements in the chat have no `includedBy` and don't count.
   Texts show `n/<limit>`; the check of the review report accepts any limit
   after `n/`, because the limit can rise after the report was written.
   Four schemas lose the maximum of 3 for the number of a review.
6. **What the person reads before the approval.** If the open cycle already has
   a review, `add SRC` returns in `next`: the cycle goes on with its answers and
   approvals; after the approval the review is repeated because it doesn't know
   the source; if the files were uploaded already, delete
   `Architecture-drafts/<cycle>` first, and prepare and upload them again.
   The skill already presents a proposed source to the person (CP1); it adds
   this text to that card.
7. **An older copy on the PC.** If `save` finds a working copy of another upload
   of the same cycle and it is unchanged since its import, it removes it with
   the existing `_drop_copy` and imports the new upload. If the copy was
   changed, `save` stops as today with the command that deletes it.
8. **`cycle discard`.** The result names what happened: `discarded` is the
   cycle or null, `lockReleased` true or false, and `note` says in words
   whether a copy was removed, whether the lock was released, or why it stays
   (nobody holds it, another person holds it, a save was interrupted while
   writing). New: if there is no working copy at the given place and the lock
   belongs to the same person without such an interruption, it is released.
   The note then says that a copy in another folder can be resumed, which takes
   the lock again. `cycle start` and `save` use the same function; only the
   command without a copy behaves differently.
9. **Test note.** One function adds the existing note below the first heading of
   every Markdown page that lacks it. It skips copies of sources
   (`01-Evidence/snapshots`) and pages of earlier cycles, so nothing that was
   saved before changes. It runs in `init`, at the start of a review, before
   the handoff and in the commit. It runs before the fingerprints of the
   review are taken, so it is never a change after the review. A page written
   later, such as `delta.md`, gets the note where it is written.
10. **Texts.** Remove the rule about the test agent from `checkpoints.md`,
    `question-contract.md`, `arch-clarify`, `routing-table.md`, the
    orchestrator, four READMEs of the examples and the operating guide. One
    sentence stays in `checkpoints.md` for drafts that are written without the
    helper. Replace "three reviews per cycle" by "three reviews after the
    newest source" in the skills, the report template and the docs. Update
    `CHANGELOG.md`.

Flow: A person sends a new note after the last review; Cowork says what is repeated and asks for the approval; the same cycle is reviewed, uploaded with one prompt and saved with one block.

Layout: The texts are parts of existing results, cards and pages; the test note is a quote below the heading, as today.

Reading order: On a page the heading, the test note, then the content. Before the approval what goes on, what is repeated, and what to delete.

Accessible use: Plain text; no meaning depends on color, an icon or the position on the screen.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Refuse a real name in a test project | The helper can't recognize one, and a refusal costs another step |
| Replace the names of owners and quoted people, too | The examples need different people to test decisions and contradictions |
| Store a second review counter or an option for more reviews | The approval of the source is already recorded with its time |
| Count answers in the chat as new material | Every answer to a finding would allow three more reviews; the limit would be gone |
| Carry approvals and counts into the next cycle after a discard | Not needed once the cycle goes on; a discard is a person's decision to start again |
| Delete an old upload in OneDrive from Cowork | A deletion the person can't undo with one click; naming the folder is enough |
| Add the note in the function that writes files | It doesn't know the project, and pages written by skills don't pass through it |

## Project Structure

```text
cowork/architecture-workbench/
  tools/workbench.py
  schemas/cycle.schema.json, finding.schema.json, question.schema.json,
    result-envelope.schema.json
  skills/arch-orchestrator/  SKILL.md, checkpoints.md, commit-modes.md,
    routing-table.md, modes.md
  skills/arch-review/  SKILL.md, severity-rubric.md, templates/
  skills/arch-clarify/  SKILL.md, question-contract.md
  skills/arch-context/SKILL.md
  skills/arch-meeting/SKILL.md
  docs/implementation-design.md, docs/operating-guide.md
  tests/  new test_test_projects.py; changed cases and golden-projects/
  CHANGELOG.md
```

Supporting design: [research.md](research.md), [data-model.md](data-model.md),
[contracts/cli.md](contracts/cli.md) and [quickstart.md](quickstart.md).

Evidence: {"track":"high-risk","reason":"intentChanged, interaction, interface, data, access, privacy, destructive","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","impact","rollout","success and failure checks","recovery","tasks","current scope"]}

Impact: People who test the Workbench, and everybody who gets new information late in a cycle. A mistake in the names could hide who approved something in a real project; a mistake in the limit could allow endless reviews; a mistake in the cleanup could delete changed work.

Rollout: With the next build after the merge; nothing is installed or switched on by this change. The live test in [quickstart.md](quickstart.md) comes first, with synthetic data.

Success and failure checks: Success is a late note that ends in a saved cycle of the same number, one prompt per upload, and no real name in a test project. Failure is a replaced name in a real project, a fourth review without a new source, a released lock of somebody else, or a design change reported because of the test note. Tests cover these; only the live test shows whether Cowork follows the text in the result.

Recovery: Install the previous build. It reads everything except an open cycle with more than three reviews, which has to be saved first. Reverting the commit restores the texts and the fixed limit.

Rationale: Each problem came from a rule that Cowork has to remember over a long conversation, or from a limit that didn't know its reason. The helper knows the project, the files and the approvals, so it can apply the rules without asking.

Checks: The tests for AC-001 to AC-009 fail before the change and pass after it. They use the real command line. They give real-looking names in a test and in a real project, run a cycle through three reviews, a new source, a fourth review, handoff and save, and compare answers, approvals and counts. They cover public documentation and a late answer, which don't raise the limit, an old copy with and without changes, every result of discard, and every page of a finished test cycle. An experiment on the base replaced the names in `main` only: 47 of 746 existing cases fail, mostly because they expect another name or response type in a test project. They get the new expectation, or a real project where the case is about real people.

## Constitution Check (after design)

No change to the results above. No exception is needed.
