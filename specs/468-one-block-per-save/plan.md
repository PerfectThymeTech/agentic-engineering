# Implementation Plan: One PowerShell block per save

**Branch**: `marvinbuss-one-block-per-save` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #468](https://github.com/PerfectThymeTech/agentic-engineering/issues/468)

## Summary

One helper command, `save`, does everything on the PC and is the only thing
the printed block calls. It uses the existing functions for import, summary
and commit, shows text instead of JSON and asks for the final confirmation.
Paths below are relative to `cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown; one printed
block for Windows PowerShell 5.1 and later

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: `arch-orchestrator/SKILL.md` must not get longer; no schema
change; the parts that #469 changes stay untouched (step 3 of *Upload the
files*, the lines in `_commit_cycle` that write `cycle-summary.md`,
`arch-clarify`, agenda, backlog, status page)

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the issue |
| II. Humans own decisions | Pass: implementation waits for approval; the commit still needs the named person's own Yes after the summary |
| III. Test-first | Pass: T001 and T002 add the failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: a confirmation needs a terminal; only folders with this record's marker are reused or deleted; synthetic test data |
| VII. Simplicity | Pass: the logic of two printed blocks moves into one tested command; no new store, no option beyond what the block needs |

## Design

1. **`save --root ARCHITECTURE --by NAME [--cycle C001]`.** With `--cycle` it
   saves the uploaded cycle in `<project>\Architecture-drafts\<cycle>`,
   without it the new project. It finds the rest itself: the project folder,
   the slug from the manifest, and the private folder
   `%LOCALAPPDATA%\ArchWorkbench\<slug>` with `access.json`, the working copy
   `<cycle>\work` and `last-save.json`. These are the paths of today's blocks,
   so a run that began with an old block can be continued. Without
   `%LOCALAPPDATA%` it refuses and names the single commands.
2. **One block.** `_pc_commands` returns `{"save": "<block>"}` for a cycle, an
   unverified draft and a new project. The block sets the helper path, checks
   that Python and the helper exist, and calls `save`. The whole logic of the
   earlier blocks goes away: list check, exit codes, the two readiness runs and
   the move of `sources.json`. The parameters `sources` and `reviewed` go away,
   too.
3. **Steps for a cycle.** Each one ends the run at the first problem.
   1. If a commit was interrupted while writing (`RECOVERY_PHASES`), call
      `commit_cycle` with the same name. It checks as today that the snapshot
      and the confirmer are the same, so the final question isn't needed again.
      The commit needs valid access evidence, so `confirm-access` runs before
      it. It asks only if the last answer has expired.
   2. If the record already contains the cycle from this upload (item 4), show
      the line again. If it came from another upload, the message says that
      the cycle is already in the project and this upload isn't.
   3. Compare the upload with its list (`_require_upload`), before any question.
   4. Without a terminal, stop here, before anything is imported. Then ask about
      sync and access (`confirm-access`, unchanged questions).
   5. Without a verified review or helper values, run `cycle stage` as today
      and stop with a line that says so. The review and the single commands
      follow as today.
   6. Import. A working copy from the same upload is resumed instead
      (`start_cycle(..., resume=True)`). Any other working copy stops the run,
      and the message gives the `cycle discard` command of item 5.
   7. Summarize (`_summarize_cycle`, which binds the snapshot as today), write
      the full summary to `last-save.json`, show the text of item 6 and ask.
   8. After Yes, `commit_cycle`. It refuses as today if anything changed since
      the summary.
4. **The same upload.** The import already writes `drafted.from` into
   `cycle.json`: the `handoffDigest`, or the folder's path if there is none.
   Instead of the path it now writes the digest of the upload's list, if there
   is one. The value stays in the working copy and, after the commit, in the
   record. Steps 2 and 6 compare it with the upload.
5. **After No.** `import_draft` writes `_snapshot` of the finished import into
   the private marker of the working copy, as `uploadSnapshot`. The later steps
   only change that marker, which the snapshot leaves out. If the current
   snapshot is still the same, the copy contains nothing that isn't in the
   upload. Then `_discard_cycle` removes it and releases the lock, whether this
   run or an earlier one imported it. If it differs or the value is missing, for
   example after `cycle stage`, both stay, and the message gives the complete
   `cycle discard` command with all paths. They also stay if the access evidence
   has expired by then; the message then says to run the block again and answer
   No. If the window is closed instead, everything stays, and the next run
   continues at step 6.
6. **What the person reads.** Plain text on standard output:
   - `short_summary(project)`: contradictions, decisions, open questions and the
     next meeting. #469 builds it and uses it before the upload, too. If #468 is
     merged first, it adds the function with this name and a two-line text that
     #469 replaces.
   - Around it, from the result of `_summarize_cycle`: how many project files
     change, findings that the last review closed, and warnings, one line each.
     Then the path of `last-save.json` with the details.
   - The question: `Save C001 in <project name> as <name>? [Yes/No]`. Only
     `yes` and `y` count, as in `confirm-access`; both use one function that
     refuses without a terminal.
   - If an open blocking finding or a missing meeting pack rules out the commit,
     the run stops before the question. The checks of `_commit_cycle` for this
     move into a function that both use.
7. **Steps for a new project.** The same functions as the single commands:
   compare the upload with its list; ask about sync and access; record R5 and
   R6 for a shared project; register the sources; lint; final readiness. The
   first readiness, which had to fail today, goes away, because `_readiness` is
   split into the evaluation and its output.
   - The upload check can't pass a second time after `save` has changed files. So
     `last-save.json` keeps the digest of the list that passed. With the same
     digest the check only looks for missing files.
   - Sources: compare title and location of the rows in `sources.json` with the
     register. None registered: register all in one write, as `add` does. All
     registered: go on. Otherwise stop and name the missing ones. `add` itself
     doesn't change. `sources.json` stays where it is, and the closing message
     says that it can be deleted.
   - If the project already has a cycle, the block shows the line again and
     changes nothing.
8. **The line for Cowork and its check value.** After a save:
   `C001 saved, 54 files, check 7f3a9c`. The number is `fileCount`. The check
   value is the first six characters of a SHA-256 over the listed names and
   digests, without the manifest of a new project, because a PC path that is
   added later changes only that file. `upload prepare` and `cycle handoff`
   build the same line with the same function and return it as `savedLine`.
   Cowork compares the pasted text with it. So a mistyped line, one of another
   cycle or one of an earlier upload doesn't fit, and Cowork needs no further
   command. The skill says not to show the expected line. The line proves
   nothing; Cowork reads the record before it relies on the save.
   After a problem the line is `C001 not saved: <reason and next step>` without
   a check value, because nothing follows from it automatically. The label above
   it is "Copy this line into Cowork:". While files are still arriving there is
   no line, only the request to run the block again.
9. **The private result file.** `last-save.json` lies directly in
   `%LOCALAPPDATA%\ArchWorkbench\<slug>`, not in the cycle folder that can be
   deleted. Every run replaces it with its status, the line, the full summary,
   warnings and error details. The output names its path once: before the final
   question, or with the result if there is no question. Nothing else
   reads it except for the digest in item 7.
10. **An interrupted import.** `_stage` writes a marker into its private
    temporary folder before it takes the lock: record, record ID, cycle, work
    path and the `workId` of the lock. If a new run finds a lock of the same
    person and cycle, no working copy, and beside its place a temporary folder
    whose marker has exactly this record, work path and `workId`, it uses that
    `workId` again. `_acquire_lock` already accepts that and doesn't change. The
    marker is only on this PC, so it proves the person's own interrupted run
    without new data in the shared project. The existing mutex on the PC rules
    out a run that is still active. Without such a marker everything stays as
    strict as today. If the new run fails, the lock and the marker stay as they
    were. `cycle start` and `cycle import` use `_stage`, so they benefit, too.
11. **Leftovers.** After a commit without a warning, `save` deletes the folders
    `tmp*`, `previous-*` and `wb-publish-*` beside the working copy if their
    marker names this record and this work path. The working copy itself stays.
    The closing message names `<private>\<cycle>`, and for the project
    `Architecture-drafts\<cycle>` or `transfer-files.json` and `sources.json`,
    as what the person can delete. A folder that can't be deleted is only named.
12. **Texts.** Shorten rather than extend.
    - `commit-modes.md`: steps 5 to 7 of *Upload the files* (one block, compare
      the line, what can be deleted; step 5 also says never to name a number of
      prompts, neither before nor after), the table of modes, *No helper
      receipt*, *Verified helper draft* and *A temporary folder that stays*.
    - `checkpoints.md`: CP8 for an uploaded cycle is the question in the
      terminal; no card in Cowork. The card for a direct save stays.
    - `arch-onboarding`: steps 6, 8 and 9 with one block.
    - `docs/operating-guide.md` (*Save from Cowork* and the recovery table),
      `docs/implementation-design.md` and `CHANGELOG.md`.

Flow: The person pastes one block; it checks the upload, asks about sync and access, shows the summary, asks for the final Yes, saves, and prints one line that the person copies into Cowork.

Layout: Short paragraphs with an empty line between them; the question stands alone; the line for Cowork is the last line, under its label.

Reading order: What is checked, the summary, warnings, the file with the details, the question, the result, what can be deleted, the line for Cowork.

Accessible use: Plain text and keyboard input; no meaning depends on color, an icon or the position on the screen.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Keep the logic in the printed block | Hard to test; most earlier fixes there were about PowerShell quoting and exit codes |
| Keep the card in Cowork and add the question in the terminal | Two confirmations for the same thing |
| Store the computer's name in the lock | It puts a device name into the shared project and needs a schema change |
| Release a lock by itself after a time | A slow run or another PC would lose its lock |
| A command that checks the line | One more call for a comparison of two texts; see question Q2 |
| A check value in the line after a problem | Cowork only reads it, and long text would have to be typed exactly |
| Let the helper delete the working copy after the save | It is the only complete local copy if OneDrive reports a problem later |
| Move `sources.json` | A failed move needed its own message and a manual step; comparing the rows makes it unnecessary |
| Ask for the final Yes before the import | The summary has to show the checked state that is saved |
| Keep every working copy of an earlier run after No | A corrected upload would be refused although the copy holds nothing of its own |
| `--draft` for another folder | Copying the folder to its target by hand is enough |

## Project Structure

```text
cowork/architecture-workbench/
  tools/workbench.py
  skills/arch-orchestrator/checkpoints.md
  skills/arch-orchestrator/commit-modes.md
  skills/arch-onboarding/SKILL.md
  docs/implementation-design.md
  docs/operating-guide.md
  tests/test_direct_upload.py
  tests/test_save_block.py
  CHANGELOG.md
```

Supporting design: [research.md](research.md), [data-model.md](data-model.md),
[contracts/cli.md](contracts/cli.md) and [quickstart.md](quickstart.md).

Evidence: {"track":"high-risk","reason":"intentChanged, interaction, interface, data, access, security, privacy, destructive","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","impact","rollout","success and failure checks","recovery","tasks","current scope"]}

Impact: People who save from Cowork on a Windows PC. A mistake in the question could save without a clear Yes; a mistake in the takeover could release the lock of a run that still counts; a mistake in the cleanup or after No could delete a folder that somebody needs.

Rollout: With the next build after the merge; nothing is installed or switched on by this change. The live test in [quickstart.md](quickstart.md) comes first, with synthetic data.

Success and failure checks: Success is one block and one line per save, and a second run after an interruption that ends with the save. Failure is a save without Yes, a source registered twice, a released lock of somebody else, or JSON in the terminal. Tests cover all of these; only the live test shows how the block looks in a real window and what Cowork does with the line.

Recovery: Install the previous build. Its two blocks use the same private paths. Before the commit the project isn't changed apart from the lock, which `cycle status` shows and `lock release` clears as today. Reverting the commit restores the earlier blocks and texts.

Rationale: The person is an architect, and every extra block and every pasted result is a chance to stop. One command can check, ask and continue, and it can be tested without PowerShell. The rules that protect the project stay in the functions that enforce them today.

Checks: The tests for AC-001 to AC-011 fail before the change and pass after it. They run `save` through the real command line with a simulated terminal and copy the prepared folder as an upload does. They answer Yes, No and nothing. They stop the run before the lock, after the lock, during the copy, at the question and while writing, and then run the same command again. After a stop at the question they also answer No, once with an unchanged working copy and once with a changed one, and run the printed `cycle discard` command. They repeat an interrupted write and a No with expired access evidence. They set up a lock of another person, one without a marker and a marker of another project. On Windows the printed block runs in PowerShell, with an apostrophe in path and name. Then every test file of the Workbench (at most four at once) and the three lint commands run locally.

## Constitution Check (after design)

No change to the results above. No exception is needed.
