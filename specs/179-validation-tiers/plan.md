# Implementation Plan: Validation tiers

> **Superseded design; not approved for implementation.** The
> [Q21 rescope](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7891079884)
> makes the deliverable advisory-only. After clarification, replan around
> classification and measured actual performance, preserving all required
> validation and review. Plan how to separate the existing experimental
> execution changes before delivery; do not install or activate them.
> Independent execution remains deferred until benefit and the isolation,
> trusted-source and base prerequisites receive independent review and fresh
> approval. The previous design below is retained as history.

**Branch**: `copilot/run-focused-draft-checks` | **Date**: 2026-12-18 | **Spec**: [#179](spec.md)

## Summary

Run a smaller set of real project tests only for a proven isolated draft.
Preserve the other required checks, require fresh full work at readiness
and in the queue, and show what actually ran in the existing PR status.
The [human decisions](spec.md#clarifications) govern the design. Target
full-only installation and test both policy states offline. Installation
depends on independent trust in the controls, not merely their presence
in this PR. Activation is a separate reviewed change, not an implementation
task or a permission to deploy.

## Technical Context

- **Runtime:** Python 3 standard library, Git and existing `gh` reads on
  GitHub-hosted Ubuntu. Use the existing Actions framework and `unittest`;
  no new service, dependency or consumer build definition.
- **Storage:** Existing Actions metadata, Git objects, readiness record
  and advisory PR status. No reusable result store.
- **Scope:** One mapping, one PR or queue target per evaluation. Bound
  reads to that target and fail closed on incomplete pagination. Compare
  actual runner seconds, not workflow wall time or promised savings.
- **Checks:** [Quickstart](quickstart.md) names targeted commands, the
  Harness suite, pin check, ShellCheck, PowerShell analysis, actionlint
  and lock validation. No separate application build in the template.

## Constitution Check

Before research and after design: no exception requested. I–II: #179 and
two answered rounds precede design; analysis and explicit approval precede
code. III: write failing assertions first within each implementation push.
IV: one dedicated template-CI PR; no generated copies or other feature
directories. V: keep required contexts, independent reviews, queue and human
merge authority. VI: no privileged PR execution, new write grants or secrets;
pin actions and test hostile inputs. VII: one fixed mapping and existing
evidence sources; [research](research.md) records rejected alternatives.

## Project Structure

### Documentation (this feature)

[Data model](data-model.md) · [CI and status contract](contracts/validation.md)
· [Validation guide](quickstart.md) · [Tasks](tasks.md)

### Source Code (repository root)

1. **US1 — selection and execution (FR-001/002/005/009).**
   `tooling/ci/validation.py` separates a pure selector from a fixed test
   runner. `tooling/ci/validation_drivers.py` supplies separate latency
   and duration drivers. Keep a complete reviewed inventory with an
   explicit [Q12, Q14 and Q16 proof scope](contracts/validation.md#assertion-ownership)
   for every variant. Each driver owns its fixtures, all Project assertions
   and the suite verdict. `validation.py` launches
   the candidate only as an isolated, unprivileged subject. The trusted
   process never imports candidate modules or accepts a reported pass.
   Retain both complete original `unittest` modules in mandatory Harness.
   Only the private reader-state privacy check, mocked `open` non-call,
   original live event non-mutation and two pre-publication rate-limit
   memberships rely solely on Harness. Use the [full inventory audit](research.md#whole-suite-observability-audit)
   to trace each assertion through helpers, captures and fixtures.
   Apply [Q18](contracts/validation.md#complete-observation-inventory)
   to both suites: Harness keeps exact in-memory checks. For each remaining
   expectation the driver checks the corresponding observable behavior.
   Bind linked returns to logical inputs, collect in-place results through
   live destinations, own stream captures and serve real fixture operations.
   Verify every comparison independently, including nested callbacks and
   repeated uses. A matching total, earlier copy or successful exit cannot
   substitute for a required observation. Reject missing counterparts
   before crediting a suite. Only a first-attempt,
   verified draft PR with an isolated edit
   to `tooling/repo/actions_latency.py` can run just the latency suite.
   The full selection also runs the delivery-duration suite. Never select
   commands from paths. Keep focusing off until the additional queue proof
   is active. Rollback to full selection never disables a protection.
2. **US2 — lifecycle and enforcement (FR-003–006).**
   Keep `ci.yml` for ordinary PR updates, pushes, dispatch and merge groups.
   Add `.github/workflows/ci-ready.yml` only for `ready_for_review`, with
   a read-only routing step and full jobs for ordinary PRs. Check each
   workflow against the same behavior, not against the other's text.
   Follow the [contract](contracts/validation.md):
   - Check dispatch eligibility in `tooling/ci/readiness_github.py` before
     claiming a manual handoff. A changed workflow can rule out dispatch;
     use native full validation for proven untracked, unreserved cases
     rather than requiring a maintainer to select the route (Q5).
   - Use one positive native predicate for names and execution, including
     the required confirmation job. Leave uncertain routing visible only
     under non-required names. A negative test for sweep is insufficient.
   - Keep partial retries diagnostic. Schedule both suites on a project
     execution rerun, not a duplicate Harness. Require
     **Re-run all jobs** for a complete attempt (Q6).
   - Test each group SHA. In the active stage, also verify the named
     queue entry's ready result against the trusted base workflow.
     Rely on `ALLGREEN` for the other builds; the ref does not identify
     every earlier entry in a combined commit (Q7).
   - Share [Q17 queue resolution](contracts/validation.md#queue-identity-q17-e4980382403)
     between `validation.py` and `validation_evidence.py`. Parse only the
     PR number from the observed branch, treating its suffix as opaque.
     Cross-check the PR head and current queue entry independently of the
     live ref, base, group commit and tested tree. Never substitute the PR
     checkout or derive the status branch from the PR head.
   - Bind the latest lifecycle event separately from the reserved ready
     event in `validation.py`, `validation_evidence.py` and
     `readiness_github.py`. Reject time-only matches in all readers.
   - In both workflows separate trusted preparation, checkout execution
     and fresh final confirmation. Only confirmation owns `Project checks`;
     keep `Build and test` on execution. Update the tracked start reader
     to observe actual work, not the waiting confirmation. A separate
     read-only runner checks the trusted driver records, complete expected
     Project expectation-to-observation mapping and exact preparation/execution
     jobs for this attempt. Require the same attempt's full Harness too. Neither a
     Project verdict nor a green job substitutes for missing obligations.

   Never broaden #165 recovery, change required names or relax queue rules.
3. **US3 — evidence (FR-006–008).**
   `tooling/ci/validation_evidence.py` normalizes observed runs and
   optional workspace reports. `tooling/ci/status_block.py` renders only
   safe fields at the existing refresh points. Count each verified suite
   independently of aggregate success. Count only independently established
   Project verdicts as Project coverage. Show Harness-only obligations
   separately. Identify each unavailable counterpart without leaking
   captured data. Preserve failures, sibling coverage and remaining work.
   Leave `sdd-gates.yml` enforcement and write authority alone.
4. **Verification and rollout.** Put regression and parity tests under
   `tooling/tests/`. Update `docs/setup.md` and `docs/process.md` for the
   project entry point, status interpretation, rollback and safe comparison.
   Exercise the real verifier against different base and candidate sources,
   not a mock returning identical blobs. Stage compatible producer upgrades
   before switching base policy; do not add a bootstrap trust exception.
   Test the initial state with and without separately reviewed base
   controls. Missing trusted controls block installation; never fall back
   to checkout drivers. No new permissions or activation here.
   [Research](research.md#review-decisions-why-the-contract-changes)
   records why pins, bypasses and same-runner confirmation were rejected.
