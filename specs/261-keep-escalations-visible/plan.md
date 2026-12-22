# Implementation Plan: Keep pending decisions visible on resolved threads

**Branch**: `marvinbuss-261-keep-escalations-visible` | **Date**: 2026-12-22 | **Spec**: [#261](spec.md)

## Summary

When `View.render()` writes the state of an undecided entry, add `resolved on
GitHub, not a decision` if GitHub shows the thread as resolved. Correct the
sentences that limit Copilot code review's auto-resolution to outdated
threads. One regression test covers the changed and unchanged states.

## Technical Context

- **Runtime:** The existing Python 3 standard-library harness on GitHub
  Actions Linux runners. No new dependency, permission, API call or setting.
- **Storage:** None new. `decision_view` already passes each thread's
  `isResolved` to the index.
- **Limits:** The text adds 38 bytes per resolved, undecided entry. The
  index's 60,000-byte limit and its inline fallback stay unchanged.
- **Verification:** `unittest`. CI runs
  `python3 -m unittest discover -s tooling/tests -v` and
  `python3 tooling/ci/check_action_pins.py`. The harness has no configured
  formatter or build. See the [quickstart](quickstart.md).

## Constitution Check

Before research and after design: **pass**, no exceptions.

- I-II: The spec and the recorded `P261-C1` answers set the scope. Analysis
  and human approval come before implementation.
- III: The regression test is written first and must fail without the fix.
- IV-V: This issue is about the shared harness, so its own pull request
  changes the shared files named below. Reviews stay independent.
- VI: The added text is a constant. No untrusted text is rendered.
- VII: One changed line of behavior. Rejected alternatives are below.

## Project Structure

### Documentation (this feature)

[Research](research.md) records the design choices and the
[quickstart](quickstart.md) the checks. There is no `data-model.md` or
`contracts/`: the change adds no entity or field, and FR-001 already fixes
the exact text.

### Source Code (repository root)

1. `tooling/ci/triage_decisions.py`: in `View.render()`, choose the undecided
   state text by `thread["isResolved"]` (FR-001). The claimed, handoff and
   resolution-pending branches run later and keep replacing it (FR-002).
2. `tooling/tests/test_triage_decisions.py`: one regression test for FR-001
   and FR-002.
3. `docs/process.md` and `docs/setup.md`: correct the cause in the two
   passages about escalations resolved without a decision (FR-004), and name
   the new state text in `docs/process.md`.
4. `tooling/ci/triage_sweep.py`: correct the same claim in one docstring. No
   code change.
5. `CHANGELOG.md`: one entry under `[Unreleased]`.

## Rollout

No migration. The sweep rewrites an index whose text differs from the fresh
render. Until it does, a grouped reply to an index that lists a resolved,
undecided escalation is refused as stale, as after any other index change.
Inline replies keep working. Other indexes render exactly as before.

## Rejected alternatives

- **Unresolve bot:** Out of scope; it adds automation and state, and the
  workflow token can't unresolve threads that someone else resolved.
- **Docs only:** Leaves the index unable to show which threads are collapsed
  (Q1 B).
- **Leave-open line in escalation replies:** Unverified, and a human chose to
  defer it (Q2 B).
- **Separate group or icon only:** A group moves entries; an icon doesn't
  say that resolving isn't a decision (Q3 B and C).
- **Turn off Copilot re-reviews:** A settings change that loses reviews.
- **Change the cloud agent's instructions:** The evidence shows it doesn't
  resolve these threads.
