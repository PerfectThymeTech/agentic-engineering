# Implementation Plan: Compare required ruleset checks

**Branch**: `copilot/feature-detect-github-ruleset-differences` | **Date**: 2026-12-16 | **Spec**: [#193](spec.md)

## Summary

Extend `Doctor.github` only. Compare the checkout's intended checks with the
union of active rules returned for the target's actual default branch. Report
each outcome separately. Missing coverage fails; stronger policy and unavailable
evidence do not. No changes to rules, workflows, gates or permissions.

## Technical Context

- Python 3.10+ standard library, existing isolated CLI and authenticated `gh`
  on GitHub.com. No framework, service, storage or new dependency: the doctor
  runs from a trusted checkout, including on Linux runners, with `python3 -I`.
- One target, one branch, one local file. Reuse the repository metadata read
  for the default branch and owner type. Add one paginated rules lookup,
  not a call per rule or provider. Keep `Doctor.run` timeouts and GET-only
  arguments. Hold the snapshot in memory and sort distinct findings for display.
- Use `unittest` with temporary checkouts and mocked command results. Run
  `python3 -m unittest tooling.tests.test_doctor -v` and `git diff --check`.
  CI runs `python3 -m unittest discover -s tooling/tests -v`. No dedicated
  Python linter is configured. CI's ShellCheck, PSScriptAnalyzer, action pin
  check, actionlint and `gh aw compile --validate --no-check-update` cover
  scripts and workflows outside this change.

## Constitution Check

Before research and after design: no exceptions. The [spec](spec.md) and
[answers](spec.md#clarifications) precede code; analysis and explicit approval
still precede implementation (I–II). Write offline tests first for each
behavior (III). Only #193 owns these artifacts and the dedicated doctor change;
independent review and human merge remain separate (IV–V). Use fixed read-only
queries, validate untrusted inputs, test hostile values, avoid raw output and
keep the existing dependency and commit conventions (VI–VII).

## Project Structure

- `tooling/repo/doctor.py`: small helpers for validation and comparison;
  keep input/output in the GitHub path so offline and compile-only invocations
  neither read `tooling/repo/rulesets/main.json` nor request rules.
- `tooling/tests/test_doctor.py`: extend the existing fixtures and command
  assertions, including the metadata response used by secret-name checks.
- `docs/setup.md` and `docs/versioning.md`: explain setup, before/after
  upgrade checks and limits. Do not edit the checked-in ruleset.
- Design: [research](research.md), [comparison model](data-model.md),
  [terminal contract](contracts/report.md) and [verification](quickstart.md).

## Decisions and alternatives

1. Preserve the regular-file, no-symlink and UTF-8 checks for the optional
   baseline, but return an unknown reason instead of using the mandatory
   reader's failure path. Never clear `Doctor.failed` to undo a result.
2. Use the active branch rules endpoint, not ruleset names, branch protection
   summaries or job results: none establishes this specific policy. Encode
   the branch as a single path component. Require complete pages, not filtered
   lines: no output cannot distinguish a failed lookup from zero checks.
3. Compare exact contexts and provider constraints, not names alone. Keep
   distinct providers rather than importing CI recovery, which also requires
   classic protection evidence and rejects empty inventories.
4. Use `Doctor.check` with explicit outcome text, not a new status or exit code.
   Include guidance in the label for verified additions because successful
   checks omit the fix argument. Never suggest removing stronger policy.
