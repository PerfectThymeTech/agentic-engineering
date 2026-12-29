# Implementation Plan: Save with one zip and one confirmation

**Branch**: `marvinbuss-save-with-one-zip` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #430](https://github.com/PerfectThymeTech/agentic-engineering/issues/430)

## Summary

Make the reviewed zip the standard way out of Cowork, also for a new project,
and announce it with one message. Only texts and tests change. Paths below are
relative to `cowork/architecture-workbench/`.

## Technical Context

**Language/Version**: Markdown; tests in Python 3, standard library only

**Testing**: `unittest`. CI has no Workbench runner, so the suite runs locally.

**Lint**: `lint-artifacts.py --skills`, `validate-schemas.py --self-check`,
`package-skills.py --layout both --check-only`

**Constraints**: No change in `tools/`; nothing in `arch-orchestrator/SKILL.md`,
because the single-skill package has almost no characters left there

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers all five criteria of the issue and the answered corrections |
| II. Humans own decisions | Pass: implementation waits for approval; the named confirmation on the PC stays |
| III. Test-first | Pass: T001 adds the failing text checks before the texts change |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: no new access; synthetic test data |
| VII. Simplicity | Pass: existing commands in another order, no new command |

## Design

1. **One rule and one message (`commit-modes.md`).** A new short section
   *Save with one zip* comes after *Say what this access allows*. It has the
   rule (more than one file: one zip, never file by file), the message below,
   the place of the zip, and what "transfer" means. It also says where to
   unpack: a new project in the project folder, a cycle in a private folder
   outside OneDrive and outside the record. The commands after the upload name
   that folder with its full path; if it isn't known, Cowork asks. The other
   places refer to this section.
2. **Place and name of the zip.** The zip goes into the project folder, next to
   `Architecture`, never into it. So Cowork doesn't have to create a folder,
   which would need another confirmation. The name has the project, the cycle
   and the time, for example `contoso-pilot-C001-20261229-0510.zip`, so it
   doesn't meet an earlier zip. It holds a private copy of the design and
   Cowork can't delete it. After the final confirmation, one sentence names the
   file and says that the person can delete it.
3. **Finished cycle (`commit-modes.md`, draft step 5).** *One reviewed handoff*
   becomes the standard. The commands stay: `cycle handoff` in Cowork, then
   `cycle import`, `cycle summary` and `cycle commit` on the PC, from the folder
   where the zip was unpacked.
4. **Draft without a helper (`commit-modes.md`, draft step 2).** Cowork writes
   the draft next to the record only if the helper can write that folder
   directly. Otherwise it writes into the task's output folder, as today, and
   sends one zip. An unverified draft stays unverified.
5. **New project (`arch-onboarding/SKILL.md`, steps 4 to 9).** If the helper can write
   the verified, empty folder directly, `init` runs there as today. Otherwise:
   1. In Cowork: `init` in a new folder under `/tmp`, with the web address of
      the final folder in `--sharepoint-url` and the real `--backend`. Steps 5
      to 8 use that copy: source files go to `01-Evidence/sources`, governance
      and capabilities into the manifest. The entries for `add --prefix SRC`
      go into `sources.json` next to `Architecture`. An R8 attestation and
      `--no-material-yet` wait for the PC.
   2. After step 8 and before step 9: zip `Architecture`, with its empty
      folders, and `sources.json`. Copy the zip into the workspace right away,
      because `/tmp` can end with the session. Post the message, upload once.
   3. On the PC (step 9): unpack the zip in the project folder and check that
      `Architecture\00-Start-Here` is directly below it. After sync, verify
      C000 online. For a shared record, the named person first attests R5 and
      R6 with `readiness --write`; it still reports R9 when sources wait. Then
      `add --prefix SRC --file sources.json` and the final `readiness --write`.
      Without material, one `readiness --no-material-yet --write` does it all.
      R6 stays failed until then. Afterwards the person can delete the zip and
      `sources.json`.

   Sources are registered on the PC for every kind of project, because the
   helper refuses `add` in a shared record's temporary copy: the mapping of the
   real folder can't be proven there.

   The fallback row for A4 says the same instead of "upload the tree".
6. **Approve All (`commit-modes.md`, *Choose a mode*).** One sentence: if Cowork
   shows one confirmation for several files, this rule applies; quote its
   exact wording in the chat, so that it can be added to
   `docs/platform-verification.md`.
7. **Operating guide.** A separate section *Save with one zip* after *Know how
   you can save*, with the message and both steps on the PC. *Start a project*
   and *One reviewed transfer* only link to it. #428 edits other parts of the
   guide.

## Message before the save

```text
Save as one zip

1. Here: Cowork asks for one confirmation, to upload contoso-pilot-C001-20261229-0510.zip
   to <full path of the project folder>.
2. On your PC: unpack it and run the commands that I give you. There you give the final confirmation.

Until step 2 is done, this is only a transfer. Nothing is saved in the project record yet.
```

Flow: The person reads the message, confirms one upload in Cowork, gets the commands with the full path to unpack in, unpacks the zip on the PC, checks the result, gives the final confirmation there and can then delete the zip.

Layout: One short chat message with a heading, two numbered steps and one closing sentence; the commands follow after the upload.

Reading order: What happens here, what happens on the PC, then what isn't saved yet.

Accessible use: Plain text with numbers instead of icons or color; the file name and the full path are written out.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| A new command that creates the zip | Python and the shell already do it; the issue excludes a new command |
| Tell the person to run `init` on the PC only | Repeats all values that were collected in Cowork; stays the fallback without Python |
| Put the zip into a new transfer folder | Creating a folder needs one more confirmation |
| Unpack the zip in Cowork's connected folder | Writes every file separately again |
| Register the sources in Cowork before the zip | The helper refuses it for a shared project, and evidence for a folder under `/tmp` would be false |
| Drop the direct save | It writes all files with one command and needs no upload |
| Change design section 21.3 too | It still describes the same modes and folders; #428 edits that document now |

## Project Structure

```text
cowork/architecture-workbench/
  skills/arch-onboarding/SKILL.md
  skills/arch-orchestrator/commit-modes.md
  docs/operating-guide.md
  tests/test_visible_state.py
  CHANGELOG.md
```

Supporting design: [research.md](research.md), [data-model.md](data-model.md)
and [quickstart.md](quickstart.md).

Evidence: {"track":"standard","reason":"intentChanged, interaction","required":["spec","ledger","scope","expected outcome","visual decision","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","flow","layout","reading order","accessible use","tasks","current scope"]}

Rationale: Both saves already work with existing commands. Only the instruction for a new project and the message are missing, so the smallest change is in the texts that Cowork follows.

Checks: The text checks for AC-001, AC-002, AC-004, AC-005 and AC-006 fail before the change and pass after it, in the sources and in both packages. One test creates a shared project and a local test record with a copied source file and a source list, zips them, unpacks them in another folder with and without the empty folders, registers the sources and runs `readiness --write` and `cycle start` there (AC-003); it guards existing behavior and passes from the start. Then every test file of the Workbench (at most four at once) and the three lint commands run locally. The live test checks that Cowork follows the texts.

## Constitution Check (after design)

No change to the results above. No exception is needed.
