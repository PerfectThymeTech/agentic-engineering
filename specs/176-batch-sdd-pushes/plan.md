# Implementation Plan: Bounded SDD checkpoints and continuation

**Branch**: `copilot/feature-batch-sdd-pushes` | **Date**: 2026-12-18 | **Spec**: [#176](spec.md)

## Summary

**Delivery: ordinary SDD. Product: an offline checkpoint experiment.**
After fresh human approval, use the existing ordinary toolchain to build
T014–T019, including convergence and follow-ups. Never use the candidate
to authorize its own development. Remove the proposed plan-based selector.
No feature, including #176, can select checkpoints in production.

### Selecting the delivery tools before work

1. Keep #221 paused. For a future approved start, the maintainer selects
   an ordinary SDD host **before** loading execution skills or attempting
   any task. Use the trusted `main` toolchain at
   `da212878636310652b7ab2d8a4748d9dae540526`, not the modified copies
   on `copilot/feature-batch-sdd-pushes`. Verify the commit against fetched
   `origin/main` history and compare the relevant tools with current main.
   Stop for review if their behavior changed or provenance cannot be verified.
2. Materialize the pinned `.github/copilot-instructions.md`, `.github/skills/`,
   `.github/hooks/`, `.specify/` and `tooling/ci/` together in an isolated
   ordinary tools directory outside the PR checkout. Use the existing
   ordinary skills, hook and scripts from that root, with the PR worktree
   as the Git working directory and its actual `specs/176-batch-sdd-pushes`
   as the feature input. Do not copy a ledger, replace the PR's files to
   select a runner, or treat the candidate's timer as admission evidence.
   Keep the [decision-reuse changes](research.md#ordinary-toolchain-review)
   together: the shared question template, `decisions.py`, consuming skills,
   status and notifications must come from the same pin.
3. Require the [startup checks](contracts/execution.md#scope-selection)
   on each session, including automatic resumptions. If the host already
   loaded conflicting branch rules or cannot bind the ordinary tools and
   original budget, stop before work and report the host mismatch. Do not
   switch an existing failed session, suppress its checks or reset a clock.
   T014 restores ordinary entry points, not the authority to begin T014.

[#228](https://github.com/PerfectThymeTech/agentic-engineering/issues/228)
owns native admission proof. A separate reviewed enablement change must
follow that proof. Neither is a prerequisite for ordinary delivery or an
outcome of this PR. No settings, permissions or live trial.

## Technical Context

- **Runtime:** Python 3 standard library, Git, existing Bash entry points and
  GitHub CLI/API adapters on local checkouts, Copilot and GitHub-hosted Linux.
  No server, new packages, workflow triggers, permissions or credentials.
- **Delivery controls:** Existing approval and drift checks, writer and
  triage safeguards, one phase and at most ten tasks per session, immediate
  tested task pushes, ordinary base and handoff rules, shutdown reserve,
  five-pass convergence stop and at most eight automatic restarts per
  approval. Do not reassign historical requests or reset existing counters.
- **Test state:** Temporary Git histories, fixed clocks, recorded GitHub data
  and disposable timers only. Three commits/600 seconds and the 16-restart
  model are fixture expectations, never delivery limits. See [data model](data-model.md).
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

1. **Restore the ordinary surface together.** Remove only this branch's
   checkpoint changes from the shared agents' rules, extension and preset
   sources, sync expectations, operator docs, gates, relay and PR renderer.
   Preserve independent changes from main, including #222's decision
   reconciliation, grouped prompts and separate implementation approval.
   Regenerate with the repository
   sync process, never by editing generated files. Keep ordinary tests and
   check the installed behavior, not just source text.
2. **Keep only the experiment under `tooling/tests/`.** Move the pure policy
   to `execution_policy.py` there. Extract only checkpoint-specific evidence,
   recovery and rendering logic into `checkpoint_candidate.py`; use
   `checkpoint_cli.py` for its fixture subprocess. Reuse ordinary parsers
   where suitable; do not duplicate the full production CLI or relay.
   Production must neither import nor dispatch the candidate. No runtime
   switch, approval marker, test override in production or live adapter.
3. **Verify separation.** Compare ordinary behavior against the pinned tools
   and test US1 batching, US2 recovery and US3 stop/status using the
   [offline matrix](quickstart.md). Use real Git only inside the temporary
   fixture. Report observations in research or the PR, not approved task text.

## Execution evidence revision (FR-011–012)

The following checks are **offline model requirements only**.

1. **Collect once per decision.** Drive the candidate subprocess with
   recorded responses, not an injected decision. Never inherit credentials
   or call GitHub. Use isolated fixture history and test stale or partial
   reads. Branch to local timing before any collection for the hook test.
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
   configuration plus required checks in the fixture. Verify each result as
   specified in the [contract](contracts/execution.md). A green published
   head does not validate newer local edits. Preserve per-task tests and
   obtain fresh affected checks; simulate publication only to the fixture's
   bare remote. Never infer readiness from the push.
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
