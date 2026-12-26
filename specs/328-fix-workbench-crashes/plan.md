# Implementation Plan: Workbench commands finish or explain why

**Branch**: `marvinbuss-fix-workbench-command-crashes` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: [Issue #328](https://github.com/PerfectThymeTech/agentic-engineering/issues/328)

## Summary

Pass mapping evidence through the two commands that dropped it, and turn a
refused directory rename into a clear error that names a checked folder. All
code changes are in `cowork/architecture-workbench/tools/workbench.py`.

## Technical Context

**Language/Version**: Python 3, standard library only, as today

**Storage**: Local files; no format or schema change

**Testing**: `unittest`; `python -m unittest discover -s cowork/architecture-workbench/tests`.
CI has no Workbench runner, so the suite runs locally.

**Lint**: `cowork/architecture-workbench/tools/lint-artifacts.py --skills`,
`validate-schemas.py --self-check` and `package-skills.py --check-only`

**Constraints**: No new command, dependency, storage layer or approval rule

## Constitution Check

| Principle | Result |
| --- | --- |
| I. Specification before code | Pass: [spec.md](spec.md) covers the changed behavior |
| II. Humans own decisions | Pass: implementation waits for approval |
| III. Test-first | Pass: T001 and T003 add failing tests first |
| IV. One issue, one branch | Pass: base is `feature/cowork-architecture-workbench` |
| V. Separation of duties | Pass: separate reviewers check the pull request |
| VI. Secure by default | Pass: evidence checks are unchanged; synthetic test data |
| VII. Simplicity | Pass: one helper replaces two direct renames |

## Design

1. **Evidence.** Add `--mapping-evidence` to the `route` command and pass the
   value on in `question add`. These are the only two gaps: every other
   command with a `--root` or `--record` already defines the option, and
   `question add` is the only place that builds its own arguments.
2. **One rename helper.** It renames a finished folder into place, keeps the
   existing Windows retries, and turns the final `OSError` into a
   `WorkbenchError`. `_stage` (start, import, stage) and `prepare_handoff` use
   it.
3. **Keep the earlier copy.** `_stage` first renames the finished copy inside
   its own temporary folder, which sits next to the target. A folder that
   refuses renames fails there, before the earlier working copy is removed.
   The existing cleanup then restores the lock and deletes the temporary
   folder.
4. **Name a folder that works.** On failure only, the helper creates and
   renames a small folder in the system temporary location. It names that
   location if this works, it isn't in a synced folder and the refused target
   isn't already inside it. Otherwise it asks for a private local folder
   outside sync.
5. **Guidance.** One changelog entry and one sentence in the operating guide:
   a temporary folder may not outlast the session, so commit or hand off
   before it ends.

The build ID is computed from the packaged files, so it changes with this fix.
Version 2.0.0 is still an unreleased candidate and stays.

## Rejected alternatives

| Alternative | Why rejected |
| --- | --- |
| Copy the files when the rename is refused | An interrupted copy leaves a half-written working copy, so it would need its own recovery |
| Always work in the temporary location | Silently ignores the folder the operator chose |
| Test the folder with an empty directory before starting | A folder with files can behave differently, and the real rename still needs handling |
| Default missing evidence to "none" in `_project` | Hides the gap: evidence that the operator supplied would be ignored |

## Project Structure

```text
cowork/architecture-workbench/
  tools/workbench.py
  tests/test_research_saves.py   # evidence through the real parser
  tests/test_workbench.py        # refused renames
  docs/operating-guide.md
  CHANGELOG.md
```

No data model or contract file is needed: no stored data or command output
format changes, apart from the new error text described above.
