# Implementation Plan: Keep a finished result when a temporary folder stays

**Branch**: `marvinbuss-fix-temp-cleanup` | **Date**: 2026-12-27 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #382](https://github.com/PerfectThymeTech/agentic-engineering/issues/382)

## Restored requirement

[FR-010 of issue 233](../233-cowork-research-shared-saves/spec.md#FR-010): the
Workbench supports a single reviewed handoff and one named commit.

## Constitution Check (before design)

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) names the requirement and the failing example |
| II. Humans own decisions | Pass: implementation waits for approval; no approval rule changes |
| III. Test-first | Pass: T001 records the failing test before the fix |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: no access or trust check changes; synthetic test data |
| VII. Simplicity | Pass: one small cleanup helper replaces several unprotected removals |

## Bounded change

Code changes are only in `cowork/architecture-workbench/tools/workbench.py`.

1. **One cleanup helper.** It removes a folder that nobody needs any more,
   tries up to three times (the existing `MAX_WRITE_ATTEMPTS`) with a wait of
   at most 1.5 seconds in total, and returns the reason if the folder stays.
   It never raises an `OSError`.
2. **One temporary folder.** A small context manager uses that helper on exit
   and prints a warning on the error stream. JSON output stays unchanged.
3. **Read-only copies on Windows.** Removal clears the read-only attribute of
   an entry and tries it once more, as Python's own temporary folder does.
   Links are never followed or changed.

Each removal was checked separately:

| Place | Now | After |
| --- | --- | --- |
| Temporary folder for `cycle start`, `import`, `stage`, `handoff` and the import check | A failure discards the result | Item 2 |
| Temporary folders of `transfer apply` and the mediated rehearsal | A failure hides the result | Item 2 |
| Commit copy after a failed preparation | A failure hides the real error and leaves the attempt unrecorded | Item 1 with a warning |
| Commit copy after success | Warning that mixes refresh and cleanup | Retry; separate warning that only asks to delete the folder |
| Earlier working copy after a restart | Warning | Same warning after a retry |
| `cycle discard` | Must succeed | Still must succeed; read-only copies can be removed (item 3) |
| Probe for a folder that supports renames | Must succeed | Unchanged |
| Removal of single files | Part of the work | Unchanged |

**Guidance**: `commit-modes.md`, `docs/operating-guide.md` and `CHANGELOG.md`
say that the warning doesn't change the result and which folder to delete.

## Alternatives rejected

- **`TemporaryDirectory(ignore_cleanup_errors=True)`**: it doesn't say which
  folder stays, so a private copy would remain unnoticed, and it doesn't try
  again.
- **Move the result before the cleanup in `cycle handoff` only**: the import
  check inside it, and the other commands, would keep the problem.
- **Ignore every removal error**: `cycle discard` would report success although
  the working copy is still there.

Rationale: The result is complete before the cleanup starts, so one helper that
warns instead of failing fixes all affected commands without touching a check.

Checks: The named test fails before the fix with the reported message and
passes after it. Then the full Workbench suite, `lint-artifacts.py --skills`,
`validate-schemas.py --self-check` and
`package-skills.py --layout both --check-only` run locally, because CI has no
Workbench runner. No package is built or installed.

Evidence: {"track":"lightweight","reason":"Internal repair of one documented requirement","required":["spec","ledger","scope","expected outcome","requirement link","plan","rationale","checks","tasks","reproducer and linked fix","failed reproduction","passing regression","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
