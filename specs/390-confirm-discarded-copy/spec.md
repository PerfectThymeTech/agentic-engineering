# Feature Specification: Confirm that a discarded working copy is gone

**Issue**: #390

**Feature Branch**: `marvinbuss-fix-discard-check`

**Created**: 2026-12-28

**Status**: Draft

**Input**: Issue #390, "cycle discard can report a working copy as removed when its folder can't be read"

Restores FR-011 of `specs/233-cowork-research-shared-saves`: fail closed on
conflicts, incomplete verification or ambiguous outcomes. For `cycle discard`,
AC-008 of `specs/382-keep-finished-handoff` applies as well.

## Observed and expected

**Observed**: With Python 3.14, `cycle discard` exits with 0 and says "the
working copy was removed" although the folder is still there, if the folder
can't be read. Reproduced with Python 3.14.10 on Windows after access to the
folder was removed. Python 3.13 stops with a bare `PermissionError` instead.

The cause is that Python 3.14 answers `False` to "does it exist?" and "is it a
folder?" for every read error. The tool takes that for a missing folder.

The same check decides whether a cycle is still open. If it fails only once,
`cycle discard` deletes the copy without its protection for a partly written
commit and keeps the lock. `cycle start` stops at the lock with a message
about the wrong problem, and `cycle status` doesn't mention the open cycle.

**Expected**: A working copy counts as missing only if that is confirmed. If
its state can't be read, the command fails, changes nothing, and says that the
working copy may still be there.

```sdd-scope
{
  "repair": true,
  "expected": "A command fails and says that the working copy may still be there when the state of its folder cannot be read.",
  "source": {
    "kind": "spec",
    "revision": "0d0b11cd06c7ba2a88ca8d612ff568eee878cfbd",
    "reference": "specs/233-cowork-research-shared-saves/spec.md#FR-011",
    "authority": "The ledger of specs/233-cowork-research-shared-saves records approval: approved by marvinbuss, and the specification is merged on the base branch."
  },
  "impact": {
    "internalOnly": {"value": "yes", "fact": "Only the Workbench tool's own check of its working folder, its tests and one changelog sentence change."},
    "intentChanged": {"value": "no", "fact": "FR-011 of issue 233 already requires ambiguous outcomes to fail closed; no approval or design rule changes."},
    "interaction": {"value": "no", "fact": "Questions, cards, approvals and their order stay the same."},
    "interface": {"value": "no", "fact": "No command, option, output field or exit code is added, removed or renamed; the error uses the existing failure exit code and error stream."},
    "data": {"value": "no", "fact": "No record, work or handoff file changes its content or schema."},
    "access": {"value": "no", "fact": "Lock, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call is involved."},
    "privacy": {"value": "no", "fact": "No data is read, stored or shared that wasn't before; a private copy that stays is now named, and tests use synthetic data."},
    "breaking": {"value": "no", "fact": "Every command whose working folder can be read, or is really missing, behaves as today."},
    "destructive": {"value": "no", "fact": "Nothing more than today is deleted; a folder in an unknown state is now left alone."},
    "irreversible": {"value": "no", "fact": "The change is limited to one tool file, and reverting the commit restores the earlier behavior."}
  }
}
```

## Acceptance criteria

- **AC-001**: Given a working copy whose folder can't be read, when
  `cycle discard` runs, then it fails, names the folder, says that it may
  still be there, and changes neither the copy nor the record and its lock.
- **AC-002**: Given an open cycle and a folder check that fails only once, when
  `cycle discard`, `cycle start` (with or without `--discard`) or
  `cycle status` runs, then it fails with the same message instead of treating
  the cycle as missing. `cycle import`, `cycle stage` and `cycle preflight` use
  the same check: if they can't read the folder, they fail with that message
  and change nothing.
- **AC-003**: Given a working copy that is really missing, then `cycle discard`
  still succeeds as today.
- **AC-004**: The behavior is the same with Python 3.13 and 3.14.

## Scope and non-goals

- Only the check of the working folder itself. Read errors for single files
  inside a readable folder stay as they are.
- No new retry, option or exit code, and no change to what is deleted.
- No new package version, build or installation in this change.

## Decisions

- `cycle start`, `import`, `stage`, `preflight` and `status` are included
  although the issue names only `cycle discard`: they use the same check, and
  leaving the wrong answer in the other places would only move the problem.
