# Feature Specification: Keep a finished result when a temporary folder stays

**Issue**: #382

**Feature Branch**: `marvinbuss-fix-temp-cleanup`

**Created**: 2026-12-27

**Status**: Draft

**Input**: Issue #382, "A Workbench handoff is thrown away when a temporary folder cannot be removed"

Restores FR-010 of `specs/233-cowork-research-shared-saves`: the Workbench
supports a single reviewed handoff and one named commit.

## Observed and expected

**Observed**: `cycle handoff` finishes and checks the handoff in a temporary
folder. If that folder, or the one for the import check, can't be removed, the
command stops before it moves the result to its destination:

> could not prepare the private handoff: [Errno 39] Directory not empty: '…/tree'

Other commands lose or misreport finished work in the same way: `cycle start`
starts no cycle, `transfer apply` reports a failure although the set was added,
and a failed commit reports the cleanup error instead of its own. On Windows, a
commit also reports a cleanup problem if a folder of the record is read-only,
because the copy takes over that attribute.

**Expected**: The command tries the removal again briefly, then succeeds with a
warning that names the folder. Real errors while writing, checking or moving
still fail, and nothing half-finished appears at the destination.

```sdd-scope
{
  "repair": true,
  "expected": "A command whose work is done succeeds with a warning that names the folder when a temporary folder cannot be removed.",
  "source": {
    "kind": "spec",
    "revision": "3be44b53bc8f7e62877c835c64b5df4a9bcbbe6c",
    "reference": "specs/233-cowork-research-shared-saves/spec.md#FR-010",
    "authority": "The ledger of specs/233-cowork-research-shared-saves records approval: approved by marvinbuss, and the specification is merged on the base branch."
  },
  "impact": {
    "internalOnly": {"value": "yes", "fact": "Only the removal of the Workbench tool's own temporary folders, its tests and the guidance for its operators change."},
    "intentChanged": {"value": "no", "fact": "FR-010 of issue 233 already requires a reviewed handoff and a named commit to work; no approval or design rule changes."},
    "interaction": {"value": "no", "fact": "Questions, cards, approvals and their order stay the same; an operator may see one more warning."},
    "interface": {"value": "no", "fact": "No command, option, output field or exit code is added, removed or renamed; warnings use the existing error stream and the existing warnings field."},
    "data": {"value": "no", "fact": "No record, work or handoff file changes its content or schema."},
    "access": {"value": "no", "fact": "Lock, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call is involved; only folders the tool created are unlocked for removal."},
    "privacy": {"value": "no", "fact": "A folder that stays holds the same private copy as today, in the same place, and is now named so that the operator can delete it; tests use synthetic data."},
    "breaking": {"value": "no", "fact": "Every command that succeeds today still succeeds with the same result."},
    "destructive": {"value": "no", "fact": "Nothing more than today is deleted: the same temporary folders and working copies, never a record."},
    "irreversible": {"value": "no", "fact": "The change is limited to one tool file and guidance, and reverting the commit restores the earlier behavior."}
  }
}
```

## Acceptance criteria

- **AC-001**: Given a reviewed cycle, when no temporary folder of
  `cycle handoff` can be removed, then the command succeeds, the handoff at the
  destination passes the import check, and a warning names each folder.
- **AC-002**: Given a removal that is refused only briefly, then the command
  succeeds without a warning and no temporary folder stays.
- **AC-003**: Given a real error while the handoff is prepared or moved, when
  the cleanup fails too, then the real error is reported and nothing appears
  at the destination.
- **AC-004**: Given `cycle start` or `transfer apply`, when a temporary folder
  can't be removed, then the finished result stays and a warning names the
  folder. `cycle import`, `cycle stage` and the mediated rehearsal use the same
  cleanup.
- **AC-005**: Given a successful commit, when its temporary copy can't be
  removed, then the result stays `committed` and its warning only asks to
  delete that folder. If the local refresh failed, the existing warning still
  asks to keep both folders.
- **AC-006**: Given a commit that fails before publication starts, when its
  temporary copy can't be removed, then the real error is reported and the
  attempt is recorded as `failed`.
- **AC-007**: Given a read-only folder on Windows, then its copy is removed
  after the commit without a warning.
- **AC-008**: `cycle discard` still fails if the working copy can't be removed.
- **AC-009**: The guides say that such a warning doesn't change the result.

## Scope and non-goals

- No change to what is checked, written, moved or committed.
- No search for folders that earlier runs left behind.
- The check for a folder that supports renames still rejects a folder in which
  its own cleanup fails.
- `install-skills.py` is a separate tool and stays as it is.
- No new package version, build or installation in this change.

## Decisions

- Why the folder in the live test couldn't be removed isn't proven. The change
  therefore doesn't depend on the reason.
- A leftover folder is a warning, not an error, because the result is complete.
  It is always named, because it holds a private copy of the design.
