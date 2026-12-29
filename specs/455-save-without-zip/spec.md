# Feature Specification: Save from Cowork without a zip

**Issue**: #455

**Feature Branch**: `marvinbuss-save-cycle-without-zip`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #455, "Workbench: save a cycle without the zip, and show where the files go"

## Observed and expected

The live Cowork runs of 2026-12-29 used synthetic data.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | The skill sends one zip, because every file seemed to need its own confirmation. Direct, parallel uploads, one call per file, gave one prompt for 32 files in 14 folders and for 56 files in 17 folders | The files are uploaded directly with one prompt, and nobody has to unpack anything |
| 2 | The message with the target path wasn't visible at the upload. Cowork folds away text right before a tool call, and its prompt shows only file names | The person reads the full target folder before confirming |
| 3 | The first PC commands had placeholders such as `<path>`, no path to the helper and no explanation of the evidence file | Every command can be copied and run as it is |
| 4 | The person can uncheck files in the prompt. Cowork then can't tell a decline from an error | Cowork says which files are missing and offers only those again |

```sdd-scope
{
  "repair": false,
  "expected": "A new project, a draft and a finished cycle leave Cowork by direct upload with one prompt, the person sees the full target folder before it, and the PC gets complete commands that refuse missing or changed files.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People save without unpacking a zip, see the target folder in a question card and get other commands for the PC."},
    "intentChanged": {"value": "yes", "fact": "Issue 455 replaces the zip of issue 430 as the way to save more than one file."},
    "interaction": {"value": "yes", "fact": "The message before the upload becomes text in a question card, the PC path is asked once, and the question about sync is asked in the terminal."},
    "interface": {"value": "yes", "fact": "The helper gets the commands upload prepare, upload check and confirm-access, and cycle handoff returns the list of files and the PC commands."},
    "data": {"value": "yes", "fact": "Every upload contains a new file transfer-files.json with the digests of its files, and locations.localPath gets a value that works for more than one person; the schema stays."},
    "access": {"value": "no", "fact": "The checks of mapping evidence, locks, R5, R6 and the named confirmation stay as they are; the new command only writes the evidence file that people write by hand today."},
    "security": {"value": "yes", "fact": "The helper prints commands with a path and a name that a person typed, so both are checked and quoted; the import reads a list of paths from an uploaded folder and refuses paths outside of it."},
    "privacy": {"value": "yes", "fact": "The stored PC path no longer contains the name of the Windows profile. Until somebody deletes the uploaded cycle folder, everybody with access to the project can read it, as with the zip."},
    "breaking": {"value": "no", "fact": "Existing records, drafts and commands stay valid; a folder without the new list is checked as before."},
    "destructive": {"value": "no", "fact": "Nothing is deleted or overwritten in the project; the list of sources is moved to the private folder after it was registered."},
    "irreversible": {"value": "no", "fact": "Reverting the commit restores the earlier texts and commands; no record is converted."}
  }
}
```

## Clarifications

### Session 2026-12-29

Answered in [this comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/459#issuecomment-8185030154) (P455a).

- Q: What does the last question card of a cycle say about the upload? A: The
  full target folder, without a number and without an extra click. The message
  after the upload names the folder again, because the card can be several
  minutes old by then (Q1: A).
- Q: How does the evidence file come about on the PC? A: `confirm-access` asks
  in the terminal. The file can still be written by hand, as today (Q2: A).
- Q: Where is the PC path stored? A: In `locations.localPath`, with
  `%USERPROFILE%` instead of the profile name (Q3: A).

Visual decision: text in existing question cards and in the terminal, no mockup

Diagram decision: not required

Acceptance scenarios: AC-001 to AC-010 with the edge cases below

## Acceptance criteria

- **AC-001**: Given a new project, a draft or a finished cycle that the helper
  can't write directly, then the skills ask for one upload call per file, all
  in parallel in one step. They rule out a script, creating folders first and
  overwriting. No skill text or guide asks for a zip to save.
- **AC-002**: Given a prepared upload, then it contains a list of its files
  with their digests, and the helper returns the number of files. Cowork
  doesn't count itself and doesn't say how many prompts there were.
- **AC-003**: Given an upload, then the last question card before it names the
  full target folder and says that Cowork's prompt shows only file names. For
  a new project the card also names the exact number of files. No card is
  added if the flow has one anyway.
- **AC-004**: Given an upload, when it ends, then Cowork compares the target
  folder with the list and names the full target folder again. If files are
  missing, it names them, doesn't guess why, and offers only those again in
  one step.
- **AC-005**: Given an uploaded cycle or draft, when it is checked, imported or
  staged on the PC, then a missing, changed or additional file stops it before
  a working copy or lock is made. The message names the files and, if they are
  missing, says to wait for OneDrive and try again. A complete folder in
  `Architecture-drafts` next to `Architecture` is accepted, whatever the name
  of the project folder is.
- **AC-006**: Given an uploaded new project, then one check on the PC names
  missing, changed and additional files before the first save. The project is
  ready with and without the empty standard folders. Every named source is
  registered once, also if the commands are run twice.
- **AC-007**: Given the PC path of the project, then the helper returns the
  commands as complete PowerShell blocks without placeholders, with the path
  to the helper. One command asks the existing question about sync in the
  terminal and writes the evidence file only after the person's own Yes. For a
  shared project it also asks for the check in the browser. `cycle commit`
  comes in a separate block for after the summary.
- **AC-008**: The PC path is asked at most once per project and stored in the
  record without the name of the Windows profile. If it isn't known, Cowork
  asks for it and shows no command with a placeholder. A path from a temporary
  folder is no longer stored.
- **AC-009**: An upload is called a transfer, never a save. A new project is
  saved after the final readiness on the PC, a cycle after `cycle commit`.
  Then Cowork says which folder or file the person can delete, and that until
  then everybody with access to the project can read it.
- **AC-010**: `docs/platform-verification.md` records the observed prompts and
  their limits.

## Edge cases

- The person unchecks files or cancels: the missing files are offered again,
  with one more prompt. Nothing is uploaded twice.
- The target cycle folder already exists from an earlier draft: nothing is
  uploaded into it. Cowork names it and asks the person to delete it.
- The tool can't take all files in one step: Cowork uploads the rest the same
  way and says that one more prompt follows.
- OneDrive hasn't synced the list yet: the import refuses and says to wait.
- OneDrive made a conflict copy: it is named as an additional file.
- The person doesn't know the PC path yet: the upload still works, and the
  commands follow when the path is known.
- The project lies elsewhere on another person's PC, or the helper isn't in
  the usual skill folder: the person says so and gets new commands.
- A path or name contains an apostrophe: the printed command still works. A
  double quote or a line break is refused.
- An answer other than Yes, or a session without a terminal: no evidence file.
  Without a terminal, the message says that a person has to run the command in
  PowerShell. A file written by hand still works.
- The upload isn't possible at all: the files stay in the task's output
  folder, which the import already accepts.
- A manual draft without a verified review: the commands use `cycle stage`
  and contain no commit.

## Scope and non-goals

- This replaces AC-001, AC-002 and AC-006 of #430 and the zip in its AC-003.
  AC-004 and AC-005 of #430 stay.
- No case was found that still needs the zip. The zips for installing the
  skills are something else and stay.
- The checks at import and commit, the locks and the final confirmation by a
  named person stay as they are.
- No additional text in `arch-orchestrator/SKILL.md`.
- Printed commands are for Windows PowerShell. On other systems the guide's
  general commands apply, as today.
- Cowork's own prompts can't be changed, and Cowork can't delete the upload.
- Nothing from #450, no package version, build or installation.

## Success criteria

- **SC-001**: In the next live test, saving a cycle needs one confirmation in
  Cowork and no unpacking on the PC.
- **SC-002**: The person runs the first PC commands unchanged.
