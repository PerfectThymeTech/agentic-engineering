# Tasks: Detect oversized SDD features and propose independent issues

**Input:** [Spec](spec.md), [plan](plan.md), [model](data-model.md),
[contract](contracts/size.md) and [quickstart](quickstart.md).
Paths below are relative to the repository root.

## Phase 1: Setup

Use the existing Python 3 extension and unittest harness. No dependency,
configuration, branch or generated-file setup is needed.

## Phase 2: Foundations

Write tests first within each change and commit them with the behavior.
The focused commands below select suites from the harness in
`.github/workflows/ci.yml` and the quickstart. Run `git diff --check`
per task; expect no whitespace errors. Record observed results in ledger
history via `gates.py log` or on the PR.

## Phase 3: User Story 1 — Measure review size (P1, MVP)

**Independent test:** The six plans in story 1 produce the exact counts
and zero, zero, one, one, one and one advisory candidates respectively.

- [X] T001 [US1] Test the six boundary plans in `tooling/tests/test_feature_size.py`, then implement the read-only `measure` command in `tooling/speckit/extensions/agentic/scripts/python/size.py` using the existing `gates.py` task and section syntax (FR-001–002, SC-001).
  Follow `data-model.md`: Phase.heading, Phase.tasks, Phase.story, Measurement.total, Measurement.story_phases, Measurement.largest, Measurement.largest_phases and Measurement.exceeded. Cover checked work, repeated titles, multi-story sections, empty phases, ties, setup and polish, fenced/commented examples, malformed or missing inputs, duplicate IDs and hostile text.
  Run `python3 -m unittest tooling.tests.test_feature_size tooling.tests.test_gates.GatesLedgerTest`. Expect the fixed limits, diagnostics rather than false small plans, no writes and unchanged progress.

## Phase 4: User Story 2 — Check an independent split (P1)

**Independent test:** The export proposal covers AC1–AC4, with A and B
in parallel and C after both. Removing AC4's only check exposes the gap.

- [X] T002 [US2] Add report-export and invalid proposal tests in `tooling/tests/test_feature_size.py`, then implement `check-proposal` in `tooling/speckit/extensions/agentic/scripts/python/size.py` (FR-004–005, SC-002).
  Validate `data-model.md`: Parent.issue, Parent.spec, Parent.requirements, Parent.criteria, Parent.decisions, Slice.id, Slice.title, Slice.scope, Slice.requirements, Slice.owns, Slice.depends_on, Slice.checks, Check.criteria, Check.action and Check.result.
  Run `python3 -m unittest tooling.tests.test_feature_size`. Expect both valid peer orders, complete coverage and rejection of unknown references, missing scope or checks, conflicts, cycles, malformed or hostile inputs without side effects.

## Phase 5: User Story 3 — Reuse applicable decisions (P2)

**Independent test:** Replay a verified keep decision across fresh passes
and a restart. Separate changed measurements from a changed decision basis.

- [X] T003 [US3] Test and implement comparison of current versus answered limits in `tooling/tests/test_feature_size.py` and `tooling/speckit/extensions/agentic/scripts/python/size.py` (FR-006, SC-003). Expose the comparison to analysis without a local history file.
  Compare `data-model.md` Choice.premises with Measurement.exceeded using `measure --compare`. Run `python3 -m unittest tooling.tests.test_feature_size`. Expect no repeat for 41→42 alone or a subset of answered limits, one reopening for a new dimension even if another drops out, and no size prompt below all limits.
- [ ] T004 [US3] Add repeat-pass tests in `tooling/tests/test_sdd_decisions.py`, then distinguish a verified continuing checkpoint choice from failed remediation in `tooling/speckit/extensions/agentic/scripts/python/decisions.py` (FR-006–007, SC-003–004).
  Use `data-model.md`: Choice.id, Choice.presented, Choice.scope, Choice.consequences, Choice.premises, Choice.options and Choice.evidence. Run `python3 -m unittest tooling.tests.test_sdd_decisions`. Expect one current disposition with original evidence, no reuse for changed dependencies or missing verification, and unchanged protection against failed fixes, mixed findings, stale replies, escalation and implicit approval.

## Phase 6: Cross-cutting integration and verification

- [ ] T005 Test the source wrapper contracts in `tooling/tests/test_feature_size.py`, then wire `tooling/speckit/presets/agentic-sdd/commands/speckit.tasks.wrap.md` and `tooling/speckit/presets/agentic-sdd/commands/speckit.analyze.wrap.md` together per `contracts/size.md` (FR-001–008, SC-001–004).
  Replace the conversion suggestion, measure on generation and each scan, inventory one `SIZE` before grouping and preserve unrelated findings. Validate against independent parent criteria, verify semantic independence, escape untrusted text and show counts, choices and one grouped table. Handle incomplete splits, versioned handoff and stop on resume, verified keep, explicit trim and separate approval. Exercise the helper and real decision reconciler together on the ordinary, oversized and revised plans.
  Run `python3 -m unittest tooling.tests.test_feature_size tooling.tests.test_sdd_decisions tooling.tests.test_validator_tasks`. Expect the quickstart outcomes without issue writes, a second prompt or changes to convergence.
- [ ] T006 Document the thresholds, worked example, manual split handoff, keep and trim behavior and decision reuse in `docs/process.md` and the Unreleased section of `CHANGELOG.md` (FR-001–008). Distinguish the standalone issue conversion command.
  Follow `quickstart.md` after Spec Kit sync; verify generated tasks and analysis skills and their committed manifest digests as described in `tooling/speckit/presets/agentic-sdd/README.md`. Expect matching source behavior and digests. Run `python3 -m unittest discover -s tooling/tests -v` (CI harness); expect no regressions.

## Dependencies & execution order

T001 → T002 → T003 → T004 → T005 → T006. The first three edits share
the helper and test suite; T004 verifies the decision contract used by
T005. Publish the workflow only when all parts are available. No parallel
pushes. Independent checks can compare boundary fixtures (US1), peer
orders (US2), and fresh versus restarted scans (US3) in parallel.

## Implementation strategy

Start with the standalone measurement MVP, then validate coverage and
replay before enabling the user-facing flow. Let Spec Kit sync regenerate
installed files. Verify its actual output, not just workflow completion.
