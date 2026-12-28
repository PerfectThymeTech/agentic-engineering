# Feature Specification: Keep a working copy whose cycle can't be read

**Issue**: #411

**Feature Branch**: `marvinbuss-fix-unreadable-cycle`

**Created**: 2026-12-28

**Status**: Draft

**Input**: Issue #411, "cycle discard can delete a partly written commit when a cycle file can't be read"

Restores FR-011 of `specs/233-cowork-research-shared-saves`: fail closed on
conflicts, incomplete verification or ambiguous outcomes. For `cycle discard`,
AC-008 of `specs/382-keep-finished-handoff` applies as well: it fails if the
copy can't be removed.

## Observed and expected

**Observed**: The working folder can be read, but its folder
`11-Cycle-History`, the folder of the open cycle or its `cycle.json` can't.
With Python 3.14, the tool then finds no open cycle. One failed check is
enough. In tests with a simulated permission error:

| Command | Result |
| --- | --- |
| `cycle discard`, commit partly written | Exit code 0, copy deleted. It is needed to finish the commit. |
| `cycle start` after the lock was released | Exit code 0, unfinished copy replaced, also without `--discard` |
| `cycle start` while the lock is held | Refused because of the lock |

By code reading, `cycle import` replaces the copy in the same way as
`cycle start`, and `cycle status` leaves the open cycle out but deletes
nothing. Nobody has seen this with a real unreadable file yet.

The cause is the same as in issue #390, one level deeper: Python 3.14 answers
`False` to "does it exist?" and "is it a folder?" for every read error.

**Expected**: A cycle counts as missing only if that is confirmed. If the
cycle files can't be read, the command fails, deletes and replaces nothing,
and names the path.

```sdd-scope
{
  "repair": true,
  "expected": "A command deletes or replaces nothing and says which path can't be checked when it cannot tell whether the working copy holds an open cycle.",
  "source": {
    "kind": "spec",
    "revision": "0d0b11cd06c7ba2a88ca8d612ff568eee878cfbd",
    "reference": "specs/233-cowork-research-shared-saves/spec.md#FR-011",
    "authority": "The ledger of specs/233-cowork-research-shared-saves records approval: approved by marvinbuss, and the specification is merged on the base branch."
  },
  "impact": {
    "internalOnly": {"value": "yes", "fact": "Only the Workbench tool's own check for an open cycle in its working folder, its tests and one changelog sentence change."},
    "intentChanged": {"value": "no", "fact": "FR-011 of issue 233 already requires ambiguous outcomes to fail closed; no approval or design rule changes."},
    "interaction": {"value": "no", "fact": "Questions, cards, approvals and their order stay the same."},
    "interface": {"value": "no", "fact": "No command, option, output field or exit code is added, removed or renamed; the error uses the existing failure exit code and error stream."},
    "data": {"value": "no", "fact": "No record, work or handoff file changes its content or schema."},
    "access": {"value": "no", "fact": "Lock, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call is involved."},
    "privacy": {"value": "no", "fact": "No data is read, stored or shared that wasn't before; the message names only a path in the operator's own working folder, and tests use synthetic data."},
    "breaking": {"value": "no", "fact": "Every command whose cycle files can be read, or are really missing, behaves as today."},
    "destructive": {"value": "no", "fact": "Nothing more than today is deleted; a copy whose cycle can't be read is now left alone."},
    "irreversible": {"value": "no", "fact": "The change is limited to one tool file, and reverting the commit restores the earlier behavior."}
  }
}
```

## Acceptance criteria

- **AC-001**: Given a partly written commit and one failed check of
  `11-Cycle-History`, the cycle's folder or its `cycle.json`, when
  `cycle discard` runs, then it fails, names the path, and changes neither the
  copy nor the record.
- **AC-002**: Given an unfinished cycle, a released lock and one failed check
  of its `cycle.json`, when `cycle start` runs with or without `--discard`,
  then it fails in the same way and doesn't replace the copy. `cycle import`
  uses the same check.
- **AC-003**: Given a working copy whose cycle files can be read or are really
  missing, then every command behaves as today.
- **AC-004**: The behavior is the same with Python 3.13 and 3.14.

## Scope and non-goals

- Only the question "does this working copy hold an open cycle?" before a copy
  is deleted or replaced. All other reads of the record and the working copy
  stay as they are, including those that can overlook an unreadable cycle.
- No new retry, option or exit code.
- No new package version, build or installation in this change.

## Decisions

- `cycle start` and `cycle import` are included although the issue names only
  `cycle discard`: they also delete the old copy when they replace it.
- `cycle status` deletes nothing. It is included only because it asks the same
  function.
