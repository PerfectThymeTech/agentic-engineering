# Implementation Plan: Confirm that a discarded working copy is gone

**Branch**: `marvinbuss-fix-discard-check` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #390](https://github.com/PerfectThymeTech/agentic-engineering/issues/390)

## Restored requirement

[FR-011 of issue 233](../233-cowork-research-shared-saves/spec.md#FR-011): fail
closed on conflicts, incomplete verification or ambiguous outcomes.

## Constitution Check (before design)

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) names the requirement and the failing example |
| II. Humans own decisions | Pass: implementation waits for approval; no approval rule changes |
| III. Test-first | Pass: T001 records the failing test before the fix |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: no access or trust check changes; synthetic test data |
| VII. Simplicity | Pass: one small check replaces seven uses of `exists()` and `is_dir()` |

## Bounded change

Code changes are only in `cowork/architecture-workbench/tools/workbench.py`.

1. **One check.** A helper reads the state of the working folder with `stat()`.
   `FileNotFoundError` and `NotADirectoryError` mean that it's missing. Any
   other `OSError` becomes a `WorkbenchError` that names the folder, says that
   it may still be there and asks to restore access.
2. **One question for the open cycle.** A second helper returns the open cycle
   of the working folder and uses the first one.

| Place | Now | After |
| --- | --- | --- |
| Open cycle in `cycle discard`, `start`, `import`, `stage`, `preflight` and `status` | Unreadable counts as no cycle | Item 2 |
| `_removable_work`: may this folder be replaced? | Unreadable counts as missing, so yes | Item 1 |
| `_remove_work`: is there something to delete? | Unreadable counts as missing, so nothing to do | Item 1 |

`cycle stage` and `cycle preflight` stay in, because leaving them out would need
an extra special case.

The check fails before anything is deleted, so nothing needs to be undone.

**Guidance**: one sentence in `CHANGELOG.md`.

## Alternatives rejected

- **Fix only the two checks before the removal**: a single failed check would
  still hide an open cycle, skip the protection for a partly written commit
  and keep the lock.
- **Check once more after the removal**: the same unreadable state would again
  look like a missing folder.
- **Retry the check**: a permission error doesn't go away in a second, and the
  operator can simply run the command again.

Rationale: One check that tells "missing" from "unknown" restores the behavior
that Python 3.13 gave by accident, with a message the operator can act on.

Checks: The named test fails before the fix because the command reports the
removal, and passes after it, with Python 3.13 and 3.14. Then the full Workbench
suite, `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and
`package-skills.py --layout both --check-only` run locally, because CI has no
Workbench runner. No package is built or installed.

Evidence: {"track":"lightweight","reason":"Internal repair of one documented requirement","required":["spec","ledger","scope","expected outcome","requirement link","plan","rationale","checks","tasks","reproducer and linked fix","failed reproduction","passing regression","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
