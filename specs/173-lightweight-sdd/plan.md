# Implementation Plan: Scale SDD evidence with repair risk

**Branch**: `copilot/lightweight-sdd-default` | **Date**: 2026-12-18 | **Spec**: [#173](spec.md)

**Input**: FR-001–008, SC-001–004 and [P173a](spec.md#clarifications).

## Summary

Select evidence from documented behavior and impact, not a user-selected
mode. Start with the internal repair, use existing full planning for other
work and add rollout evidence for high risk. One evaluator returns the
obligations and reasons. Neither status nor a file's presence grants approval.

## Technical Context

- **Stack and hosting:** Python 3 standard library and existing Spec Kit
  Markdown commands run locally, in Copilot and on GitHub-hosted Linux.
  No new service or dependency. Read one feature and relevant Git history.
- **Storage:** use existing versioned spec, plan, tasks and ledger. No
  additional file for repairs or migration of prior work.
- **Verification:** Python `unittest` and existing [CI](../../.github/workflows/ci.yml):
  `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py`,
  `gh aw compile --validate --no-check-update` with no workflow drift,
  `shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
  the pinned actionlint invocation and PSScriptAnalyzer step. Keep dependency
  review, project checks (currently a placeholder) and SDD gates as configured.

## Constitution Check

Before research and after design: compatible with I–VII, subject to human
review of the obligation change **before implementation**. This dedicated
framework PR follows the full process. The repair path retains the spec,
plan (including technology, checks and alternatives), tasks, failing test,
explicit approvals, convergence, CI, independent review, queue and human
merge. No rule changes on the strength of this plan alone. If constitutional
review requires an amendment, stop for the separate governance process in
[research](research.md#governance-and-delivery). No exceptions requested.

## Project Structure

### Documentation (this feature)

See [research](research.md), [scope and transitions](data-model.md),
[evidence contract](contracts/evidence.md) and [validation](quickstart.md).

### Source Code (repository root)

1. **Decision and validation (FR-001–004).** Extend
   `tooling/speckit/extensions/agentic/scripts/python/gates.py` with one
   read-only evidence calculation. Use it in `check`, `status` and the
   generation instructions. Keep assessment dispatch separate.
2. **Generation (FR-001–003, FR-007).** In `tooling/speckit/presets/agentic-sdd/`,
   wrap planning before core execution and keep the common ledger update
   afterwards. Narrow only document production, never the decision loops.
   Align specification, clarification, task, analysis, implementation and
   convergence commands with `.github/copilot-instructions.md` and the
   extension's start command. Regenerate `.specify/` and `.github/skills/`
   through sync with every source change. Preserve validator grouping for
   both initial and appended tasks.
3. **Escalation (FR-005, FR-008).** Compare the actual issue and changed
   behavior with the approved record on resume and before final convergence.
   Use existing ledger resets and check the approval baseline in
   `tooling/ci/sdd_gates.py`, including PR-head history in the merge queue.
4. **Review and status (FR-006).** Consume the same evidence in
   `tooling/ci/status_block.py`; direct independent review in
   `.github/workflows/sdd-spec-review.md` to verify the evidence against
   the diff and cited source, not to execute PR code. Compile its lock.
   Document the flow in `docs/process.md` and `CHANGELOG.md`.
5. **Verification (SC-001–004).** Build independent expected outcomes in
   `tooling/tests/` before changing each behavior. Compare the same cases
   across installed commands, local and hosted checks, status and reviewer
   instructions. Record observations in ledger history, not task text.

## Alternatives

Reject a label shortcut (no proof), cleanup after generation (too late),
separate policy engines (drift), and a legacy mode or new tracking file
(more artifacts and maintenance). [Research](research.md) links the evidence.
