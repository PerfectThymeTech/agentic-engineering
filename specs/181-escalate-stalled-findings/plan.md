# Implementation Plan: Escalate stalled findings

**Branch**: `copilot/feature-escalate-stalled-findings` | **Date**: 2026-12-20 | **Spec**: [#181](spec.md)

**Input**: [Seven human decisions](spec.md#clarifications), [research](research.md)

## Summary

Replace the round cutoff with two independent checks: can this finding
be handled safely, and is there room for a new evaluation? Keep all
threads visible even when a batch cannot finish. The round number remains
in reports only. Apply after #185 integration, not against a speculative
copy of its code. Recheck #215 and #180 overlap before editing shared files.

## Technical Context

**Platform**: Existing GitHub-hosted Linux Actions jobs. Use Python 3
standard library for history and decisions, the existing JavaScript
pre-check and Bash/`gh` adapters, and the CI-pinned gh-aw compiler.
No new framework, dependencies, switches or permissions.

**Storage and limits**: GitHub PR history, including compact references
to verified work, not repository commits. Process each paginated snapshot
once per observation, then revalidate before writing. Keep existing
timeouts, API deadlines, comment and output limits. Three failed repairs
per finding; 30 automatic evaluations over the PR lifetime, not per batch.

**Validation**: Python `unittest` replays with fake GitHub responses and
the existing embedded-script harness. [Quickstart](quickstart.md) gives
the focused and CI commands, including actionlint and lock validation.

## Constitution Check

Before research and after design: I–II, #181 and Q1–Q7 define intent;
analysis and implementation approval remain separate. III, tests first,
including negative and interrupted paths. IV, one issue and PR, shared
triage files below are the explicit deliverable, not incidental cleanup.
V–VI, preserve independent review, human merge, trust checks, pinned
actions and least privilege. VII, reuse existing writers and history.
No exception requested. Reopen affected gates if #185 changes the design.

## Project Structure

### Documentation (this feature)

`specs/181-escalate-stalled-findings/` owns the spec, research, this plan,
[data model](data-model.md), [contract](contracts/triage.md), quickstart,
tasks, checklist, questions and ledger.

### Source Code (repository root)

1. **Shared interpretation (FR-002–006).** Extend `tooling/ci/triage_decisions.py`
   with a pure projection of verified records to finding budgets, allowed
   actions and per-thread blockers. `tooling/ci/triage_sweep.py` supplies
   complete history, including resolved threads and legacy replies. Use
   this projection for dispatch eligibility, publication, the index and
   `--count-review-threads`, already called by `.github/workflows/sdd-gates.yml`.
   Keep body-only blockers in #185's gate; match only verified mirrors.
2. **Admission (FR-001–006).** In `.github/workflows/sdd-review-triage.md`
   keep pre-activation conservative. Under the existing lock check current
   target and history, reserve only eligible work, then expose per-thread
   actions, attempts and evidence in `threads.json`. The lock lacks contents
   permission: keep its bounded reader inline and test identical inputs
   against the Python projection; never load PR code into a writer. Remove
   only the cutoff and round tier condition. Retain the security, author,
   reply, size, grouped and threat-detection rules. Align the review
   triager's instructions with the same action contract.
3. **Publication (FR-002–007).** Extend the existing isolated
   `--verify-decisions` guard in `safe-outputs.steps` to cover automatic
   work too. After detection and before any proposed writes, compare the
   live projection, target, permissions, patch and output set to the locked
   snapshot. Reject a stale or inadmissible set as a unit. Never read agent
   output from post-steps. Keep both isolated helper bundles complete and
   regenerate `.github/workflows/sdd-review-triage.lock.yml` from source.
   Reconcile actual effects in finish and on the next read; do not treat
   an agent report, a successful job or a lock release as settlement.
4. **Presentation (FR-007–008).** Keep `refresh_index` the index writer.
   Extend `View` and `tooling/ci/notify.py` to derive the same delta.
   Let SDD gates' existing waiting step send review notices, not the sweep
   or agent. The sweep can request a stale gate refresh for unannounced
   work; never dispatch a model for a reminder alone. Preserve unrelated
   question, readiness and intake notices. Update `docs/process.md` and
   `docs/setup.md` with user actions, limits, recovery and tier semantics.

### Alternatives rejected

Run counts and filename keys miscount across revisions. Expiring artifacts
alone lose history. A new store or branch writes add privileges or churn.
Treating the index as authority risks stale consent. A `triage:` reminder
can replace an instruction; periodic notices and a second list repeat
requests. See [research](research.md) for evidence.
