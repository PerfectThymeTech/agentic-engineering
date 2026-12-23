# Implementation Plan: Scale SDD evidence with repair risk

**Branch**: `copilot/lightweight-sdd-default` | **Date**: 2026-12-18 | **Spec**: [#173](spec.md)

**Input**: FR-001–008, SC-001–004, [P173a](spec.md#clarifications) and
converge round 7 answers Q11 A and Q12 A ([session 2026-12-23](spec.md#session-2026-12-23)).

## Summary

Select evidence from documented behavior and impact, not a user-selected
mode. Start with the internal repair, use existing full planning for other
work and add rollout evidence for high risk. One evaluator returns the
obligations and reasons. Neither status nor a file's presence grants approval.

Evidence: {"track":"standard","reason":"intentChanged, interface, data","required":["spec","ledger","scope","expected outcome","acceptance scenarios","plan","rationale","checks","research","data model","quickstart","contract","compatibility","integrity","transition","tasks","current scope"]}

Rationale: This changes the evidence policy, status interface and persisted history, not an internal repair. Retain the full designs and compatibility checks without a new interaction or permission boundary.

Checks: Run the fixture and harness commands below, compare installed and source results, and verify each queue, reset and post-fix case in the quickstart.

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
   Pass the verified base, member revisions and combined revision from
   `.github/workflows/sdd-gates.yml` to the evaluator as described in the
   [contract](contracts/evidence.md#queue-evidence). Check PR proof against
   its own tree, not the queue index. Independently check the combined tree.
   Preserve each grant's obligations after reset, even before reassessment;
   compare list-wide constraints as well as task blocks in both validators.
   Evaluate each successive change and the current working design, retaining
   the strongest outstanding reset until it is satisfied.
   Regenerate the installed validator from source in every affected push.
   Validate the current specification and approval ledger through the safe
   regular-file reader, rejecting symlinks and paths outside the repository.
   Check every required document for substantive content before stripping
   Markdown formatting, and validate each contract independently so a valid
   document cannot hide an invalid companion.
   Preserve the whole-file reproducer pin: changed modules need an isolated
   reproducer or a fresh failure. Replay invalid historical metadata
   conservatively, permitting correction only after a complete reset and
   fresh valid approval. Require fresh snapshot-bound completion proof on
   every track. Follow the [two-stage handoff](contracts/evidence.md#completion-proof)
   in the evaluator and both source and generated commands. Check
   `--through implementation` before `implement=done`; only the final full
   pass can supply proof for `--through completion`. Validate that proof
   before declaring convergence and again at merge.
   After the last fix, reassess the actual final diff and run a fresh full
   convergence pass; prior green checks cannot certify later changes.
4. **Review and status (FR-006).** Consume the same evidence in
   `tooling/ci/status_block.py`; direct independent review in
   `.github/workflows/sdd-spec-review.md` to verify the evidence against
   the diff and cited source, not to execute PR code. Compile its lock.
   Document the flow in `docs/process.md` and `CHANGELOG.md`.
5. **Binding proof and diagram choice (FR-001, FR-003, FR-006–007; Q11 A,
   Q12 A).** In the shared evaluator, a verified `manual` or `contract`
   citation still satisfies the requirement link but never selects
   lightweight: report standard with the reason that binding proof is
   absent. Only a verified approved `spec` citation can select lightweight.
   This is conservative; no binding record is designed here. For possible
   interaction impact, read one `Diagram decision:` line from the current
   spec through the safe regular-file reader (or the grant revision in
   history). Only `not required` omits `diagram`. `required`, a missing,
   duplicate or other value keeps `diagram` and `diagram index` due at plan
   stage, checked as substantive `Diagram:` and `Diagram index:` labels in
   the plan, and grouped in one task per FR-007. Agents never write the
   decision line without the human answer. Align the clarify, plan and
   specify commands, independent review guidance, process documentation and
   both validator copies. The approved-obligation floor still retains a
   diagram that an earlier grant required.
6. **Verification (SC-001–004).** Build independent expected outcomes in
   `tooling/tests/` before changing each behavior. Compare the same cases
   across installed commands, local and hosted checks, status and reviewer
   instructions. Record observations in ledger history, not task text.

## Alternatives

Reject a label shortcut (no proof), cleanup after generation (too late),
separate policy engines (drift), and a legacy mode or new tracking file
(more artifacts and maintenance). [Research](research.md) links the evidence.

The [constitutional review](https://github.com/PerfectThymeTech/agentic-engineering/pull/237#issuecomment-7826718581)
covered the original artifact policy. These safeguards preserve principles
I–VII and all existing gates, require no additional privileges and do not
extend that approval to the revised design. Obtain fresh implementation
approval before making the changes. Q11 A and Q12 A add
conservative checks only; they need no new permission and narrow no
existing obligation. A verifiable binding record for manuals and contracts
is out of scope until separately designed.
