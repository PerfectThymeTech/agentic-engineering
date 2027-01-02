# Feature Specification: Save with one zip and one confirmation

**Issue**: #430

**Feature Branch**: `marvinbuss-save-with-one-zip`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #430, "Workbench: save with one zip and one confirmation, also for a new project"

## Observed and expected

The live Cowork tests of 2026-12-27 and 2026-12-28 used synthetic data.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | Cowork asks for a confirmation for every file. A new project has about 30 files, a finished cycle more than 50 | One zip and one confirmation |
| 2 | For a new project, the skill asks the person to upload the created files and doesn't mention a zip | A zip is the standard way, as for a finished cycle |
| 3 | A draft may be created file by file next to the record | It leaves the chat as one zip |
| 4 | Nobody is told before the save how many confirmations to expect or that a step on the PC follows | One short message says so |

```sdd-scope
{
  "repair": false,
  "expected": "A new project and a finished cycle leave Cowork as one zip with one confirmation, and the person knows before the save that the step on the PC completes it.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People get another instruction for saving a new project and a new message before each save."},
    "intentChanged": {"value": "yes", "fact": "Issue 430 makes one zip the standard way to save more than one file, also for a new project; so far the zip was only recommended for a finished cycle."},
    "interaction": {"value": "yes", "fact": "The person reads one message before the save, confirms one upload and does one step on the PC."},
    "interface": {"value": "no", "fact": "No command, option, exit code, schema or file format changes; the texts use existing commands."},
    "data": {"value": "no", "fact": "The zip contains the files that onboarding and cycle handoff already create, plus the list of sources that add already reads; the record stays the same."},
    "access": {"value": "no", "fact": "Folder checks, mapping evidence, locks and the checks of R5 and R6 stay as they are."},
    "security": {"value": "no", "fact": "No credential, trust boundary or external call changes; the person uploads to the folder that was already selected."},
    "privacy": {"value": "no", "fact": "The zip holds the same private files that the person already saves to the same folder; tests use synthetic data."},
    "breaking": {"value": "no", "fact": "Existing records, drafts and commands stay valid, and a direct save on a verified folder still works."},
    "destructive": {"value": "no", "fact": "Nothing is deleted or overwritten; an existing zip or a folder that isn't empty stops the step."},
    "irreversible": {"value": "no", "fact": "Only instructions change; reverting the commit restores the earlier texts."}
  }
}
```

## Clarifications

### Session 2026-12-29

Answered in [this comment](https://github.com/PerfectThymeTech/agentic-engineering/pull/433#issuecomment-8173608351).

- Q: How does the person learn what happens before a save with one zip? A: One
  short text message in the chat, as in the plan, without a mockup (P430a Q1: A).
- Q: Does the plan need a diagram? A: No (P430a Q2: A).

The same comment corrects three points: when the zip of a new project is made,
where each zip is unpacked, and that the person can delete it afterwards.

Visual decision: one short text message in the chat, P430a Q1
Diagram decision: not required
Acceptance scenarios: AC-001 to AC-005 with the edge cases below

## Acceptance criteria

- **AC-001**: Given a new project or a finished cycle that Cowork can't save
  directly, then the skills offer one zip as the only way to upload it. No
  skill text asks Cowork or the person to upload or create the project files
  one by one, also not for a draft.
- **AC-002**: Given such a save, when it is about to start, then one short
  message comes first. It says that Cowork asks for one confirmation, that one
  step on the PC with the final confirmation follows, and it names the zip and
  the full path of the target folder.
- **AC-003**: Given a new project as a zip, when it is unpacked in the target
  folder on the PC, then the readiness check passes as in a folder that `init`
  created there, and a cycle can start. This holds with and without the empty
  standard folders. Everything collected in Cowork arrives: the copied source
  files are in the zip, and every named source is registered before the first
  cycle.
- **AC-004**: An uploaded zip is called a transfer, never a save. A new project
  is saved after the named person's readiness step on the PC, a cycle after
  the commit on the PC.
- **AC-006**: Given an uploaded zip, when Cowork gives the commands for the PC,
  then it names the full path of the folder to unpack in: the project folder
  for a new project, a private folder outside OneDrive and outside the record
  for a cycle. After the final confirmation, one sentence names the zip and
  says that the person can delete it.
- **AC-005**: Given that Cowork shows one confirmation for several files, then
  the existing rule for **Approve All** applies, and its exact wording is
  recorded.

## Edge cases

- The project folder isn't empty, or an `Architecture` folder is already
  there: stop, as today.
- Unpacking creates one more folder level: the person moves `Architecture` to
  the right place before the check.
- The PC path of the folder isn't known: Cowork asks for it and doesn't guess.
- The upload isn't possible: the person gets the same zip as a download.
- The unpacked files differ from the transfer: a cycle import refuses changed
  files as today; for a new project the readiness check reports missing files.

## Scope and non-goals

- Only texts of `arch-onboarding`, `commit-modes.md` and the operating guide,
  and their tests. `arch-orchestrator/SKILL.md` already points to
  `commit-modes.md` and stays as it is.
- No new command, and no change to the checks at import and commit. The final
  confirmation by a named person stays.
- A direct save stays possible in a verified, writable folder that the helper
  can use. It writes all files with one command and needs no upload.
- Cowork's own prompts can't be changed. Whether the model follows the texts
  can only be seen live.
- No package version, build or installation in this change.

## Success criteria

- **SC-001**: In the next live test, saving a new project needs one upload
  confirmation instead of about 30.
