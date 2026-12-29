# Implementation Plan: Save from Cowork without a zip

**Branch**: `marvinbuss-save-cycle-without-zip` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #455](https://github.com/PerfectThymeTech/agentic-engineering/issues/455)

## Summary

Cowork uploads the files themselves together with a list of their digests. The
helper makes the list, checks it on the PC and prints the PC commands. The
zip texts go away. Paths below are relative to `cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Python 3, standard library only; Markdown; printed
commands for Windows PowerShell 5.1 and later

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: `arch-orchestrator/SKILL.md` must not get longer; no schema
change; the parts that #450 changes (`arch-decide`, technology decisions and
their test data) stay untouched

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the issue |
| II. Humans own decisions | Pass: implementation waits for approval; only the person's own Yes writes the evidence, and the commit stays separate |
| III. Test-first | Pass: T001 adds the failing tests before the change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: typed paths and names are checked and quoted; listed paths can't leave the folder; synthetic test data |
| VII. Simplicity | Pass: one list, one check and one place that prints commands replace the zip, its message and handwritten commands |

## Design

1. **The list (`transfer-files.json`).** It lies at the root of the uploaded
   folder and holds the relative path and SHA-256 of every other file. For a
   cycle or draft this is the cycle folder. For a new project it is the
   project folder, with `Architecture/...` and `sources.json`. One function
   compares a folder with its list and returns `missing`, `changed` and
   `unexpected`. It refuses absolute paths, `..` and names that Windows can't
   store. The list helps to find what is wrong. `handoffDigest` in
   `cycle.json` stays the binding check of a reviewed cycle, so a folder
   without a list is still accepted if that digest matches.
2. **`upload prepare --folder DIR [--pc-path PATH --user NAME] [--helper-path PATH]`.**
   It recognizes a cycle folder or a new project (C000), writes the list and
   returns `fileCount`, `files` and `pcCommands`. A repeated call replaces the
   list. Without a path, `pcCommands` is empty and `next` says to ask for it.
   For a new project, the path is first stored in its manifest. If it becomes
   known only after the upload, the call returns the commands, nothing is
   uploaded again, and the first import on the PC stores the path.
   `cycle handoff` does the same step itself and takes the path from the
   record.
3. **`upload check --folder DIR`.** For a new project on the PC: exit 0 if the
   folder matches the list, otherwise exit 1 with the names. It writes nothing.
   For a project it looks for additional files only below `Architecture`.
4. **Check before the import (`import_draft`).** Directly after the folder is
   resolved, a folder with a list is compared with it. This covers import,
   stage and preflight, before any working copy or lock. Missing files lead to
   "not there yet: wait until OneDrive has finished, then run it again". The
   list isn't copied into the working copy and doesn't count as skipped. The
   general message about a changed handoff also says to wait for OneDrive,
   because the list itself can be the missing file.
5. **Where the folder lies (`resolve_draft`).** Today a cycle folder in
   `Architecture-drafts` is refused if the project folder isn't named like the
   project's slug. It is now also accepted if `Architecture-drafts` lies next
   to the record. Project and record ID in `cycle.json` still have to match.
   A folder with only the list is accepted here, so that the check above can
   name what is missing.
6. **The person's evidence: `confirm-access --root ARCHITECTURE --by NAME --out FILE`.**
   It asks the existing question ("Is OneDrive up to date, and is nobody else
   editing this project right now?") in the terminal. For a shared project it
   then shows the stored SharePoint address and asks whether the person opened
   it in the browser, sees this project and may change files there. Only Yes
   to all of them writes the file that `--mapping-evidence` reads today, valid
   for 55 minutes. A file that is still valid for the same person, folder and
   cycle is reused without a question. It refuses to run without a terminal,
   so an agent can't answer; the message says that a person has to run it in
   PowerShell. A file written by hand still works. It also refuses a file in a
   synced folder or in the record. The checks that read the file don't change.
7. **Printed commands.** One function builds PowerShell blocks. A block is one
   `& { ... }`, so it is pasted as a whole and stops at the first failure. It
   starts with the paths of helper, project and private folder. The helper is
   `$env:OneDriveCommercial\Documents\Cowork\skills\<skill folder>\scripts\workbench.py`;
   the skill folder comes from the running helper, and `--helper-path` changes
   it. Private files are in `$env:LOCALAPPDATA\ArchWorkbench\<slug>\`. If the
   helper isn't found, the block says so. Typed values are single-quoted, with
   every kind of apostrophe doubled.

   | Upload | First block | Second block |
   | --- | --- | --- |
   | Reviewed cycle or verified draft | `confirm-access`, `cycle import`, `cycle summary` | After reading the summary: `confirm-access`, `cycle commit` |
   | Draft without helper values | `confirm-access`, `cycle stage` | None; the independent review follows as today |
   | New project | `upload check` | `confirm-access`, then the readiness steps of today |

   The readiness steps are: for a shared project with sources the first
   `readiness` with R5 and R6, which ends with exit code 1 because R9 is open;
   `add --prefix SRC`; `lint`; final `readiness`. Without material, one
   `readiness --no-material-yet`. After `add` succeeded, `sources.json` is
   moved to the private folder, so a second run doesn't register it again.
8. **The PC path (`locations.localPath`).** The value is the path of
   `Architecture`. `C:\Users\<name>\` at the start becomes `%USERPROFILE%\`,
   which the commands print as `$env:USERPROFILE`. Other paths stay. `init`
   stores it only on Windows and otherwise leaves it empty. The import on a
   Windows PC sets it from the real folder, as it does for the meeting date,
   so an existing project is asked at most once. The schema already has the
   field, and nothing else reads it.
9. **The upload in the skills.** *Upload the files* in `commit-modes.md`
   replaces *Save with one zip*. It says, in this order: copy the prepared
   folder into the workspace, because uploads read only that; check that the
   target cycle folder doesn't exist; then "Call the OneDrive upload tool
   directly, once per file, with all N calls in parallel in one single step.
   Don't call it from a script, and don't create folders first: the upload
   creates them."; compare names; name the full target folder again; offer
   missing files again; give the returned commands unchanged; name what can be
   deleted after the final confirmation.
   A cycle goes to `<project folder>/Architecture-drafts/<cycle>`, a new
   project to its final folder. The other parts of `commit-modes.md` point
   there instead of repeating it, and the commands with placeholders for the
   person go out. `arch-onboarding` steps 4, 6, 8 and 9 and fallback A4 follow.
10. **The card before the upload.**
    - New project: the PC path is asked last, after `upload prepare`. The card
      says how many files go to which folder and that Cowork's prompt shows
      only their names. "I don't know yet" continues without commands.
    - Cycle: the files are fixed only after the last review, when normally no
      question follows. So the Stop or Continue card and every later card of
      the cycle say to which folder the files will be uploaded. The number
      isn't known there; the prompt lists all files. If no card came up in the
      cycle, one short card names number and folder and asks to go on.
11. **Documentation.** The operating guide gets *Save from Cowork* instead of
    *Save with one zip* and describes `confirm-access` before the JSON example.
    `docs/platform-verification.md` gets the observed prompts and limits.
    `docs/implementation-design.md` names the new value of `localPath`.
    `CHANGELOG.md` gets one entry in place of the zip entry.

Flow: Cowork prepares the files, a question card names the target folder, one prompt uploads them, Cowork compares names, and the person runs a first block on the PC, reads the result and runs the second.

Layout: The existing cards get one short paragraph above the question; the answer shows each PowerShell block separately with one sentence above it.

Reading order: Target folder, what the prompt shows, then the question. On the PC: the first block, its result, then the final confirmation.

Accessible use: Plain text and keyboard input in the terminal; no meaning depends on color or an icon.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Keep the zip as a fallback | No case needs it, and two ways double the texts |
| One more card with the exact number for every cycle | One more click only for a number; the prompt lists the files |
| Print PowerShell code that creates the evidence file | 15 to 20 lines in every answer, without tests |
| One guided command for import and commit | It would mix reading the summary with the final confirmation |
| Don't store the PC path | It would be asked in every cycle |
| Store the path as typed | It contains the person's profile name and fits nobody else |
| No list, only the binding digest | Nobody would learn which files are missing, and a new project has no such digest |
| Put the file check into `confirm-access` | It fails wrongly when the block runs a second time, because readiness changes files |
| Another name for a second upload of the same cycle | The import expects the cycle's own folder; a leftover is rare |

## Project Structure

```text
cowork/architecture-workbench/
  tools/workbench.py
  skills/arch-orchestrator/commit-modes.md
  skills/arch-onboarding/SKILL.md
  docs/implementation-design.md
  docs/operating-guide.md
  docs/platform-verification.md
  tests/test_direct_upload.py
  tests/test_review_fixes.py
  tests/test_visible_state.py
  CHANGELOG.md
```

Supporting design: [research.md](research.md), [data-model.md](data-model.md),
[contracts/cli.md](contracts/cli.md) and [quickstart.md](quickstart.md).

Evidence: {"track":"high-risk","reason":"intentChanged, interaction, interface, data, security, privacy","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","contract","compatibility","integrity","transition","impact","rollout","success and failure checks","recovery","tasks","current scope"]}

Impact: People who save from Cowork, for new and existing projects. A wrong check could accept an incomplete upload or refuse a complete one. A badly quoted value could run as a command on the person's PC.

Rollout: With the next build after the merge; nothing is installed or switched on by this change. The live test in [quickstart.md](quickstart.md) comes first, with synthetic data.

Success and failure checks: Success is one prompt in Cowork, a first block that runs unchanged, and a commit whose readback matches. Failure is a second prompt for a complete upload, a placeholder in a command, or an import that accepts a folder with a missing or changed file. Tests cover everything except Cowork's own prompts.

Recovery: Install the previous build and finish pending work with the build that started it. The record isn't changed before `cycle commit`, so an uploaded folder can be deleted and uploaded again. Reverting the commit restores the earlier texts and commands.

Rationale: Direct upload needs a check that a zip had built in: whether everything arrived. One list gives this check, the number of files and the names to compare. The commands are printed by the helper because the live run showed that handwritten ones have gaps.

Checks: The tests for AC-001 to AC-009 fail before the change and pass after it. They use the real command line and copy the prepared folder as an upload does, without empty folders and into a project folder with another name than the slug. They remove, change and add files before preflight, import and stage. On Windows the printed blocks run in PowerShell, with an apostrophe in path and name. The texts are checked in the sources. Then every test file of the Workbench (at most four at once) and the three lint commands run locally. The live test checks Cowork's prompt, the visible card and the unchanged commands.

## Constitution Check (after design)

No change to the results above. No exception is needed.
