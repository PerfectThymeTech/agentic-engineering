# Feature Specification: One PowerShell block per save

**Issue**: #468

**Feature Branch**: `marvinbuss-one-block-per-save`

**Created**: 2026-12-29

**Status**: Draft

**Input**: Issue #468, "Workbench: one PowerShell block per save, and one line to copy back"

## Observed and expected

The live Cowork run of 2026-12-29 used synthetic data.

| # | Observed | Expected |
| --- | --- | --- |
| 1 | A new project and a cycle need two PowerShell blocks each. The person copies several hundred lines of JSON back after each one | One block per save, and one short line to copy back |
| 2 | The person reads the summary of a cycle as JSON and confirms by pasting a second block | The block shows a short, readable summary and asks for the final confirmation itself |
| 3 | After the window was closed during an import, the same block refused to run. The way out was two other commands | The same block continues |
| 4 | Private folders of an interrupted run stay, and nobody says which ones can go | The next successful run removes them and names what can be deleted |

```sdd-scope
{
  "repair": false,
  "expected": "A person saves a new project or a cycle with one PowerShell block, confirms a cycle in the terminal after a readable summary, and copies one short line back to Cowork; the same block continues an interrupted run.",
  "source": null,
  "impact": {
    "internalOnly": {"value": "no", "fact": "People paste one block instead of two, read text instead of JSON and answer the final confirmation in the terminal."},
    "intentChanged": {"value": "yes", "fact": "Issue 468 replaces the separate block for the final confirmation from issue 455 with a question in the same block."},
    "interaction": {"value": "yes", "fact": "The final confirmation of an uploaded cycle moves to a question in the terminal, and the person copies one line back."},
    "interface": {"value": "yes", "fact": "The helper gets the command save; pcCommands contains save instead of first and second, and upload prepare and cycle handoff also return savedLine."},
    "data": {"value": "yes", "fact": "The private folder on the PC gets last-save.json and a marker in the temporary folder; the project's schemas stay."},
    "access": {"value": "yes", "fact": "A lock whose run was interrupted before the working copy existed is continued by the same person if the same PC still has that run's private marker."},
    "security": {"value": "yes", "fact": "The final confirmation is read from the terminal and refused without one; the printed block contains a typed path and name, which stay checked and quoted."},
    "privacy": {"value": "yes", "fact": "The full result is written to a private file outside sync, private leftovers of interrupted runs are deleted, and the line for Cowork contains no path or name after a save."},
    "breaking": {"value": "no", "fact": "Records, uploads and single commands stay valid; blocks that were already printed keep working because they call the single commands."},
    "destructive": {"value": "yes", "fact": "After No, a working copy that this run imported is discarded, and a successful save deletes private temporary folders that carry this record's marker."},
    "irreversible": {"value": "no", "fact": "Only private copies are deleted, and the uploaded folder they came from stays; reverting the commit restores the earlier blocks."}
  }
}
```

## Clarifications

Open in [questions.md](questions.md) (P468a). The text below follows the
recommended options.

Visual decision: text in the terminal and one line in the chat, no mockup

Diagram decision: not required

Acceptance scenarios: AC-001 to AC-011 with the edge cases below

## Acceptance criteria

- **AC-001**: Given an uploaded new project or cycle and the PC path, then
  Cowork gets exactly one complete PowerShell block. It finds the helper and
  calls one command, without placeholders.
- **AC-002**: Given an uploaded cycle, when the person runs the block, then it
  checks the upload before it asks anything, asks the existing question about
  sync and access, imports and checks the cycle, and shows a short, readable
  summary: what changes, which findings the last review closed, warnings, and
  as whom the person confirms. Only then does it ask for the final
  confirmation.
- **AC-003**: Given that question, then only the person's own Yes in the
  terminal saves, bound to exactly the state that was shown. After No or
  without a terminal nothing is saved. After No, the same block can be run
  again, and nobody else is kept out of the project. A cycle that can't be
  saved, for example because of an open blocking finding, isn't asked about.
- **AC-004**: Given an uploaded new project, when the person runs the block,
  then it checks the upload, asks about sync and access, registers every named
  source once, and records the final readiness in one run. It stops at the
  first problem.
- **AC-005**: Given a save, then the last line of the output is the line for
  Cowork: what was saved, the number of files and a short check value.
  Cowork continues from it without asking for more. If the line doesn't fit
  this upload, because it is mistyped or belongs to another one, Cowork asks
  for it again.
- **AC-006**: Given a problem, then the last line says that nothing was saved,
  why, and what to do. The output contains no JSON. The full result is in a
  private file whose path is named.
- **AC-007**: Given a run that was interrupted at any point before the save
  began, when the same person runs the same block again on the same PC, then it
  continues without another command, and no source is registered twice. After
  a save, the block only shows the line for Cowork again.
- **AC-008**: Given a lock of another person, of another PC, or without the
  private marker of its run, or a working copy of another upload, then nothing
  is released, replaced or deleted, and the message says what to do.
- **AC-009**: Given a save that was interrupted while it was writing, then the
  same block finishes exactly the confirmed state without a new question. If
  that isn't possible, it stops as today.
- **AC-010**: Given a successful save, then private temporary folders that
  interrupted runs of this project left beside the working copy are deleted.
  The closing message names the private folder and the uploaded files that the
  person can delete.
- **AC-011**: Given an uploaded cycle, then Cowork shows no card for the final
  confirmation. Cowork calls the line the person's report and only the project
  itself proof. It never names a number of prompts, neither before nor after
  the upload. If Cowork writes the project directly, its card stays as it is.

## Edge cases

- Files are still arriving: the block says which ones are missing and to run
  it again. There is nothing to copy back.
- The person closes the window at the final question: the working copy and the
  lock stay, and the same block shows the current summary again.
- After No, Cowork corrects the cycle and uploads it again: the block imports
  the new upload.
- The person changed the working copy in the meantime: the summary shows its
  current state. No doesn't delete it.
- Cowork had no verified review: the block creates the private working copy
  for the review as today, saves nothing, and the line says so.
- Some of the named sources are already registered and others aren't: the
  block stops and names the ones that are missing.
- The PC path becomes known only after a new project was uploaded: the check
  value still fits.
- The upload has no list, or Cowork can't run the helper: Cowork compares
  the cycle and the number of files. The block needs the list.
- The upload isn't possible: the person copies the prepared folder to its
  target by hand and runs the same block.
- A test project outside sync isn't asked about sync and access.
- An agent without a terminal gets the message that a person has to run the
  block in PowerShell.

## Scope and non-goals

- This replaces the two blocks in AC-007 of #455 and the separate commit in its
  AC-009. The other criteria of #455 stay.
- The single commands stay for step-by-step use, with the same results.
- The checks at import and commit, the review rules and the rule that a named
  person confirms stay as they are. An agent still can't answer.
- What the summary says about contradictions, decisions, open questions and
  the next meeting comes from #469. This feature only shows that text.
- Not part of it: the content of the pages, `arch-clarify`, the agenda, the
  backlog and the status page (#469), and the technology decisions (#450).
- The block is for Windows PowerShell. No package version, build or
  installation.

## Success criteria

- **SC-001**: In the next live test, a new project and a cycle each need one
  pasted block and one copied line.
- **SC-002**: The person answers at most three questions in the terminal per
  save.
- **SC-003**: After the window was closed at any point before the final Yes,
  running the same block again leads to the save.
