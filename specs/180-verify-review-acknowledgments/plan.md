# Implementation Plan: Offline review acknowledgment report

**Branch**: `copilot/verify-review-acknowledgments-batches` | **Date**: 2026-12-21 | **Spec**: [#180](spec.md)

**Input**: [FR-011–FR-018](spec.md#functional-requirements), SC-005–SC-008 and [Q10–Q14](spec.md#session-2026-12-21).

## Summary

Delivery 1 answers two questions about a recorded PR: which instructions
have adequate proof, and which replies and resolutions actually landed?
An offline report is not permission to act. It does not publish, replay
or change the live cost of triage.

## Technical Context

- **Runtime:** Python 3 standard library, local or GitHub-hosted Linux.
  Reuse the harness's parsers and `unittest` without a service, SDK,
  additional dependencies, secrets or network access.
- **Storage:** One recorded PR snapshot on standard input; deterministic
  JSON on standard output. No persistence. Commit only synthetic fixtures.
- **Bounds:** Validate all selected and unselected context before assessing
  individual proofs. Keep the existing 1–30 distinct grouped IDs rule.
  Missing coverage cannot prove absence. Never consult the current clock,
  credentials or live PR to fill gaps.
- **CI:** `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py`, `gh aw compile --validate --no-check-update`.
  Only harness tests and `git diff --check` apply here. The existing
  workflow compilation, pin, actionlint and shell checks are unchanged;
  no new lint tool or workflow. See [validation](quickstart.md).

## Constitution Check

Before research and after design: I–II, #180 and the round 2 answers
define scope; fresh analysis and human implementation approval required.
III, tests precede changes. IV, one dedicated triage PR and feature directory;
do not change other features or generated Spec Kit files. V, preserve both
independent reviews and every merge blocker. VI, no permission changes;
test hostile and incomplete histories. VII, reuse existing conventions
and tools. No exception requested.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Data model](data-model.md) ·
[Offline contract](contracts/publication.md) · [Quickstart](quickstart.md) ·
[Tasks](tasks.md)

### Source Code (repository root)

1. **Input and isolation (FR-014–016).** Add `tooling/ci/triage_report.py`
   with a narrow stdin/stdout entry point around pure functions. Live
   readers never import or invoke it. No `gh`, model, mutation or dispatch
   client. Reject malformed input without echoing it. A comment record
   without its visibility and edit metadata makes its source untrusted,
   even when coverage says complete ([data model](data-model.md#comment-metadata)).
2. **Classify (FR-011–012, FR-017).** Use recorded actor access and
   chronological comments. Reuse `triage_decisions.parse`, `View.choose`
   on a private in-memory view and `triage_sweep.is_triage_reply` where
   applicable. Do not invoke `grouped_decision`, rotate codes or generate
   missing indexes. Check the whole group, then evaluate proof independently
   per root. Keep body-only findings separate.
3. **Read effects (FR-013).** Index recorded observations by instruction,
   revision, thread and kind. Compare author, final footer, originating run,
   attempted action and observed result. Preserve historical effects, but
   never promote an old revision, a closed flag or a request to success.
4. **Report and validate (FR-014–016).** Return only the fields defined in
   the contract. Test the command and its functions in
   `tooling/tests/test_triage_report.py` with recorded examples under
   `tooling/tests/fixtures/triage_report/`. Keep every existing test intact.

## Deferred integration (FR-018)

The [earlier design and tasks](https://github.com/PerfectThymeTech/agentic-engineering/tree/352f56e04763efdcd5dfceaa9d357cb3d49e2250/specs/180-verify-review-acknowledgments)
are historical input, not a backlog for this delivery. Do not add
FR-001–FR-010 or SC-001–SC-004 as convergence tasks. Before any live work,
record the [dependency checks](spec.md#dependencies-and-later-integration-checks)
for #185, #253, #249/#181, #165 and #206 in a new spec revision and repeat
clarification, planning, analysis and approval.

## Alternatives rejected

A sweep summary or a live dry-run mode would change the workflow and
couple the report to operational credentials. A ledger push guard would
preempt #249's accounting. Retiring an unclear claim would take over
#253's recovery policy. A green check alone cannot prove a specific fix.
See [research](research.md).
