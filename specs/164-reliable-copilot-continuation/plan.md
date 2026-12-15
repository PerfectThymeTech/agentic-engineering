# Implementation Plan: Reliable Copilot continuation

**Branch**: `marvinbuss-reliable-copilot-continuation` | **Date**: 2026-12-15 | **Spec**: [#164](spec.md)

## Summary

When the existing sweep sees a recorded pause while Copilot is finishing,
dispatch a separate, deterministic five-minute wait for that PR. On verified
completion dispatch one fresh, targeted sweep, never a comment from the
waiter. The normal serialized sweep remains the sole relay writer. Neither
the wait nor the targeted sweep starts another wait.

## Technical Context

- **Language and platform**: Python 3 standard library, `gh` and ordinary
  GitHub Actions on `ubuntu-latest`, as in the existing sweep. No new service.
- **Storage**: GitHub's existing PR, pinned ledger, comments and Actions
  run history. No new persistent marker on the PR.
- **Testing**: `unittest` with fake time and GitHub calls. CI runs
  `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py` and pinned actionlint on
  non-compiled workflows. [Focused commands](quickstart.md).
- **Performance**: One bounded wait per observed eligible handoff, immediate
  first check, then intervals of at most 30 seconds for up to 300 seconds.
  Target a request within 60 seconds of observable completion in both
  reproductions, excluding service and runner queue delays.
- **Constraints**: Preserve opt-in, trust, existing stops and manual recovery.
  No user-controlled code execution, new relay credentials, changes to review
  decisions, agent instructions, readiness, merge or release.

## Constitution Check

Before research and after design: I/IV/VII - one dedicated framework bug
and directory, no adopter or other feature changes. II/V - live human
decisions, explicit approval before code, independent review and human merge.
III - the first task reproduces both failures before the fix. VI - pinned
checkout, default-branch code only, scoped permissions, data-only inputs
and negative tests. No exceptions.

## Project Structure

### Documentation (this feature)

`specs/164-reliable-copilot-continuation/` contains [research](research.md),
[state](data-model.md), [dispatch contract](contracts/handoff.md),
[validation](quickstart.md), the specification, checklist, questions,
ledger and follow-on tasks.

### Source Code (repository root)

- `tooling/ci/auto_continue.py`: reuse eligibility, run selection, stop
  rules and trusted markers. Before a relay, refresh branch sessions,
  comments and PR identity; suppress visible competing work on both paths.
- `tooling/ci/continuation_wait.py` and
  `.github/workflows/sdd-continuation-wait.yml`: isolate wait identity,
  deduplication, bounded polling and a single targeted return dispatch.
  Check elapsed time across reads and sleeps, limit subprocess time to
  remaining budget, and expose the reason for stopping.
- `tooling/ci/triage_sweep.py` and `.github/workflows/sdd-triage-sweep.yml`:
  connect the existing continuation check to the new wait only on normal
  activity. Accept an optional handoff identity for a targeted recheck.
  Keep review dispatch, review waiting, concurrency and priority unchanged.
- `tooling/tests/test_auto_continue.py` and focused wait tests: mock all
  writes, replay real timing offsets and cover stale or unverifiable inputs.
- `docs/setup.md`, `docs/process.md`, `CHANGELOG.md`: costs, limits,
  default-branch upgrade as a unit, diagnostics and recovery.

## Design decisions

Use explicit dispatch, not an assumed dynamic completion event or a list
of project CI names: neither identifies every handoff. Do not sleep inside
the sweep, which would block review, or start a waiter on every push,
which would burn minutes while work proceeds. Do not grant the waiter
relay access or duplicate eligibility policy: re-enter the current sweep
so it reads fresh settings and arbitrates all writers. See [research](research.md).
