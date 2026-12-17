# Implementation Plan: Bounded SDD checkpoints and continuation

**Branch**: `copilot/feature-batch-sdd-pushes` | **Date**: 2026-12-18 | **Spec**: [#176](spec.md)

Checkpoint policy: bounded-v1

## Summary

Deliver bounded publication, reconciliation and truthful status independently
of agent admission. A successful push changes the recovery point, not the
approval or session budget. Only the bounded path blocks automatic waits
and relays pending #228. Ordinary SDD features keep their current restarts.

**Bootstrap and handoff.** Execution stays paused for renewed review. After
approval a human contributor can implement and verify the checkpoint tasks
under normal SDD controls without launching an agent to repair its own
preflight. This is not a human-mode flag or a manual agent exemption. No
checkpoint agent starts a task or convergence pass without positive preflight; if
unavailable, report that stop. Keep independent review, CI, convergence and
human merge mandatory. Offline checkpoint acceptance needs no live restart.

[#228](https://github.com/PerfectThymeTech/agentic-engineering/issues/228)
must separately establish the native evidence contract against the reviewed
checkpoint revision containing these interfaces (not an unrelated `main`).
Reuse its observation and save decisions, do not reimplement them. Prove
positive and negative installed-command admission under separate review
before considering any enablement. No setting, retry or rollout here.

## Technical Context

- **Runtime:** Python 3 standard library, Git, existing Bash entry points and
  GitHub CLI/API adapters on local checkouts, Copilot and GitHub-hosted Linux.
  No server, new packages, workflow triggers, permissions or credentials.
- **State:** Confirmed branch history, approved artifacts, existing run and
  trusted comment history. Session timing in the extension's ignored runtime
  directory is disposable. See [data model](data-model.md).
- **Checkpoint limits:** Three task commits or 600 seconds, earlier triggers, existing
  shutdown reserve and five-pass convergence stop. Preserve historical
  reservations and the 16-restart ceiling; issue none. No network calls
  from the per-tool timer. Ordinary work retains its eight-restart cap.
- **Validation:** Test first with `unittest` and temporary Git fixtures.
  Use [quickstart](quickstart.md) for targeted checks and paired replay.
  CI's harness runs `python3 -m unittest discover -s tooling/tests -v`,
  `shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
  PSScriptAnalyzer (`Invoke-ScriptAnalyzer`), `python3 tooling/ci/check_action_pins.py`,
  pinned actionlint on non-lock workflows and `gh aw compile --validate --no-check-update`.
  Preserve dependency review and SDD gates. Project checks currently
  provide no additional application build or formatter.

## Constitution Check

Before research and after design: **pass**, no exception requested.
I–II: the two human answer rounds and the [replan direction](spec.md#clarifications)
define the policy. T001–T013 stand; the revision requires fresh approval.
III: pair failing-first cases with each change and require green checks and
convergence. IV: #176 is the dedicated execution-policy PR; no unrelated
template, assessment or feature edits. V: leave triage, independent review
and merge with their current owners. VI: read untrusted PR data only as
bounded data; no new authority or raw logs. VII: preserve task IDs, checkboxes,
Conventional Commits and issue references. [Research](research.md) records
alternatives and rejection reasons.

## Project Structure

### Documentation (this feature)

`specs/176-batch-sdd-pushes/` owns the spec, checklist, ledger, questions,
this plan, research, data model, [execution contract](contracts/execution.md),
quickstart and task list.

### Source Code (repository root)

**Choose scope first (FR-005).** In `tooling/ci/execution_policy.py` use one
pure classification of the [approved plan](contracts/execution.md#scope-selection).
The explicit line above selects bounded work only upon approval. Use the
existing approval transition and drift checks with revision-pinned Git or
GitHub reads. Resolve the same scope for the CLI, sweep, waiter and status.
No feature-number special case, user-selectable switch or second attempt.

For ordinary work retain the behavior of `main` at `0978b4f`: immediate
per-task pushes, phase/ten-task session limits, existing convergence handoffs,
budget, base checks and automatic restart controls. Restore those semantics
where T001–T013 changed shared defaults. Keep ordinary decisions independent
of checkpoint evidence collection; do not require a new approval format,
provider, marker or migration. Compare both paths using the same inputs.
The numbered checkpoint design below applies only to bounded work.

1. **Local execution (US1).** Put pure decisions in `tooling/ci/execution_policy.py`.
   The source `tooling/speckit/extensions/agentic/scripts/python/gates.py`
   loads it from the known repository layout for execution; keep standalone
   ledger operations and non-execution budgets usable. Expose ordered
   candidates in `progress`, not permission to skip prerequisites. Check
   before actions and after commits; the budget hook reminds, never publishes.
   If safe batching alone is unavailable, publish each tested task immediately.
   Missing authority or capacity instead stops work.
2. **Recovery (US2).** Reconcile remote tip, local ancestry, session ownership
   and base on resume and handoff. Recheck the head before publication and
   confirm afterwards. Do not let a publishing tool include partial edits.
   Base integration is conditional and affected checks must pass again.
   Use isolated bare remotes in tests, not live branch writes.
3. **Continuation stop (US3).** Enforce the bounded stop at the production decision
   shared by `tooling/ci/auto_continue.py`, `continuation_wait.py` and
   status. Reject even an otherwise eligible candidate before scheduling a
   wait, after a returning wait and at the final pre-post check. Retain
   progress and capacity boundary tests as offline policy checks only.
   Preserve the serialized sweep, waiter identity, manual takeover,
   triage priority, no-start timeout and notification deduplication.
   `status_block.py` and `gates.py status` present the same decision. Never
   execute PR code in the sweep or use rendered status as authority.
4. **Rollout.** Align `tooling/speckit` extension commands and preset wrappers,
   the `sdd-agents` block of `.github/copilot-instructions.md`, `docs/process.md`
   and `docs/setup.md`. Keep pre-approval work, assessments and review
   outside the new execution policy. Update affected `tooling/tests` contracts
   with each source change. No hand edits to generated files. Verify a
   disposable sync and committed skill digests through the normal sync process;
   missing evidence cannot authorize checkpoint work. Never switch scope
   to recover from a failed decision.
5. **Evaluation.** Exercise the same inputs against a test-only baseline
   and the real decisions. Record counts and stop reasons in feature research
   or the PR, never in approved task text. No dependency on #201.

## Execution evidence revision (FR-011–012)

1. **Collect once per bounded decision.** Route installed and source `gates.py`
   execution events and execution status through the same bounded read-only
   GitHub/Git observation used by `auto_continue.py` and `status_block.py`.
   Reuse existing authentication, pagination limits and deadlines. Do not
   require a caller to inject `main(execution=...)`. Keep ordinary ledger
   commands usable offline and branch to local timing **before** any collection
   for the per-tool hook. Never run PR code in a privileged reader.
2. **Verify identities.** Resolve exactly one open same-repository PR for
   the feature branch. Pin both tips, compare local and advertised refs,
   reconstruct the approved parent and transition from first-parent history
   and the trusted human comment, and check drift. Independently match
   the invoking session to the current writer and attempt, not just the
   newest branch run. For a save, corroborate the caller's existing runtime
   identity with the active GitHub run, job and attempt for this branch;
   an environment variable, login or editable file alone cannot prove it.
   No binding means inspection only. Join trusted relays under that approval.
   Re-read mutable identities, holds, history and check attempts before
   acting. Discard a mixed observation; never fill gaps from a prior one.
3. **Derive scope.** For #176 the approved dependency paths are
   `tooling/ci/`, `tooling/tests/`, `tooling/speckit/`, `.specify/extensions/`,
   `.specify/presets/`, `.specify/integrations/`, `.github/skills/`,
   `.github/copilot-instructions.md`, `.github/workflows/`, `docs/process.md`,
   `docs/setup.md` and `specs/176-batch-sdd-pushes/`. Read the path set from
   the **approved** plan, not hard-coded for all features. Compare exact files
   and directory prefixes against both sides of renames, deletions and edits
   from merge base to base and from last validated revision to intended tip
   (including pending commits). Check ordered prerequisites in the approved
   tasks. Unknown paths, incomplete history, unclear prerequisites or
   unavailable applicable freshness policy block admission, not a guess
   of unrelated drift. Recompute after integration or dependency changes.
4. **Validate results.** Use the read-only matching rules in
   `tooling/ci/ci_recovery_github.py` and `ci_recovery.py`, not recovery
   actions. Determine applicable checks from trusted CI and SDD gates
   configuration plus required checks for this PR. Verify each result as
   specified in the [contract](contracts/execution.md). A green published
   head does not validate newer local edits. Preserve per-task tests and
   obtain fresh affected checks; publish a safe tested checkpoint when
   remote validation is needed. Never infer readiness from the push.
5. **Decide independently.** Preserve known facts and specific unknowns
   in `execution_policy.py`. Compute safe publication/reconciliation even
   when capacity is unknown, render status without requiring admission,
   and apply all preflight stops to new work, including manual resumes.
   No new trusted context or cost source is available in this design.
   Absent verified readings or verifiable approved fallback, report the
   missing dimension and input; do not schedule a relay. Approval of this
   plan supplies neither readings nor bounds. Use the [operation matrix](contracts/execution.md#observation-and-authority)
   as the acceptance boundary: only `publish` can identify a save; `next`
   never grants work on that basis. Keep the publisher outside the CLI.
