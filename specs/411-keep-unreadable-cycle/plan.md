# Implementation Plan: Keep a working copy whose cycle can't be read

**Branch**: `marvinbuss-fix-unreadable-cycle` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #411](https://github.com/PerfectThymeTech/agentic-engineering/issues/411)

## Restored requirement

[FR-011 of issue 233](../233-cowork-research-shared-saves/spec.md#FR-011): fail
closed on conflicts, incomplete verification or ambiguous outcomes.

## Constitution Check (before design)

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) names the requirement and the failing examples |
| II. Humans own decisions | Pass: implementation waits for approval; no approval rule changes |
| III. Test-first | Pass: T001 records the failing test before the fix |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: no access or trust check changes; synthetic test data |
| VII. Simplicity | Pass: one optional argument, used in two places |

## Who asks for the cycles

`cycle_dirs()`, `cycle_record()` and `open_cycle()` have more than 100 call
sites, all in `tools/workbench.py`: interview, approvals, numbering, checks,
reports, commit, transfers and diagnosis. They read the record as well as the
working copy, and several of them handle only one of the two error types.

A working copy is deleted or replaced in these places only:

| Command | Way to the deletion | Asks for the open cycle in |
| --- | --- | --- |
| `cycle discard`, `cycle start --discard` | `_discard_cycle`, `_remove_work` | `_pending_cycle`, then `cycle_record()` for its status |
| `cycle start` | `_stage` replaces the copy and deletes the old one | `_pending_cycle` |
| `cycle import` | `_stage`, as above | `_pending_cycle` |

`_pending_cycle` comes from issue #390. `cycle status` calls it, too. So do
`cycle stage` and `cycle preflight`, but they accept only a new or empty folder
and refuse any other before they ask for a cycle, so nothing changes for them.

## Bounded change

Code changes are only in `cowork/architecture-workbench/tools/workbench.py`.

1. **Strict reading on request.** `cycle_dirs()`, `cycle_record()` and
   `open_cycle()` get an optional argument `strict`, off by default. With it,
   they use the check from issue #390, which tells "missing" from "unknown"
   and names the path.
2. **Use it before a deletion.** `_pending_cycle` asks strictly, and
   `_discard_cycle` reads the cycle's status strictly.

Rationale: The check sits in `_pending_cycle` because every way to delete or
replace a working copy goes through it, so more than 100 other call sites stay
unchanged.

The strict answer is the one that decides. A separate check before it would
not help, because one failed check is enough and the next one can succeed.

**Guidance**: one sentence in `CHANGELOG.md`.

## What stays as it is

- All other callers can still overlook a cycle whose files can't be read. None
  of them deletes or replaces a working copy.
- `cycle status` deletes nothing. It now fails with the same message, because
  it uses `_pending_cycle`.
- An error while a readable file is being opened already stops the command.

## Alternatives rejected

- **Only `cycle discard`**: `cycle start` and `cycle import` would still
  replace an unfinished copy after the lock was released.
- **Strict for every caller**: it changes the errors of many commands that
  delete nothing.

Checks: The named test fails before the fix because the partly written copy is
deleted, and passes after it, with Python 3.13 and 3.14. Then the full Workbench
suite, `lint-artifacts.py --skills`, `validate-schemas.py --self-check` and
`package-skills.py --layout both --check-only` run locally, because CI has no
Workbench runner. No package is built or installed. The fix itself has not been
tried yet; if the full suite shows a problem, work stops and the plan is
reviewed again.

Evidence: {"track":"lightweight","reason":"Internal repair of one documented requirement","required":["spec","ledger","scope","expected outcome","requirement link","plan","rationale","checks","tasks","reproducer and linked fix","failed reproduction","passing regression","current scope"]}

## Constitution Check (after design)

No change to the results above. No exception is needed.
