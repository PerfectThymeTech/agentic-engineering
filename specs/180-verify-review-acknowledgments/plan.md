# Implementation Plan: Verify review acknowledgments in batches

**Branch**: `copilot/verify-review-acknowledgments-batches` | **Date**: 2026-12-20 | **Spec**: [#180](spec.md)

**Input**: [Clarified requirements](spec.md#functional-requirements) and [decisions Q1–Q5](spec.md#clarifications).

> **Superseded (2026-12-21):** This plan, its research, data model,
> contract, quickstart and tasks describe the deferred integration
> (FR-001–FR-010) analyzed at `352f56e`. They are not approved. A new plan
> for Delivery 1 follows clarify round 2; keep these files as design input.

## Summary

Separate the original instruction, prior verification and actual publication
in existing triage history. Under the PR lock, acknowledge proven fixes and
explicit dismissals before model activation. Keep only work requiring
judgment in the model snapshot. Never push an operational-only update.

## Technical Context

- **Runtime:** GitHub-hosted Linux, existing GitHub Actions and gh-aw jobs,
  Python 3 standard library, `gh` and the existing JavaScript pre-check.
  These support offline `unittest` fixtures and live PR reads without new
  dependencies, permissions, credentials or services.
- **Storage:** Existing authenticated review history, job evidence, thread
  replies, round summaries and refreshed index. Git retains only material
  changes and necessary design history. No cross-revision replay.
- **Bounds:** One valid selection of 1–30 threads per PR, 30 replies and
  30 resolutions shared with fallback. Six proven fixes take one pass,
  zero model requests (including detection) and zero pushes. Bound reads
  within the lock timeout; on incomplete coverage retain pending work.
- **CI:** `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py`, `gh aw compile --validate --no-check-update`.
  Follow `.github/workflows/ci.yml` for pinned actionlint on non-lock YAML,
  ShellCheck and `Invoke-ScriptAnalyzer` on harness scripts. See [validation](quickstart.md).

## Constitution Check

Before research and after design: I–II, #180 and the five verified answers
define scope; analysis and human implementation approval still required.
III, tests precede changes. IV, one dedicated triage PR and feature directory;
do not change other features or generated Spec Kit files. V, preserve both
independent reviews and every merge blocker. VI, no permission changes or
untrusted checkout in the publisher; test hostile inputs. VII, reuse existing
controls, history and tools. No exception requested.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Data model](data-model.md) ·
[Publication contract](contracts/publication.md) · [Quickstart](quickstart.md) ·
[Tasks](tasks.md)

### Source Code (repository root)

1. **Baseline.** After #185 integrates, compare merged finding and thread
   contracts with [research](research.md). Sequence shared workflow, index
   and counter edits with #181. Preserve body-only blockers and deduplicate
   mirrors using the merged identity rules. Reopen affected gates if the
   approved design must change. Never consume another PR's unmerged code.
2. **Classify (FR-001–003, FR-007).** Extend `tooling/ci/triage_decisions.py`
   and `triage_sweep.py` beside `View.choose` and `verified_review_history`.
   Retain the full validated claim and partition its members by proof only
   after all pass authorization. Reserve the whole group before oldest
   human requests and other work. Use identical conformance vectors for
   these readers and the isolated workflow snapshot.
3. **Publish (FR-004–007).** In `.github/workflows/sdd-review-triage.md`,
   route native events with pending acknowledgments to the existing
   default-branch dispatch once, without activating their agent. Reuse the
   existing target and actor checks; only dispatches at the trusted ref
   publish deterministically and never redispatch themselves. Use inline
   Python in the lock step after verified opening gates, with the same
   history, checks and writer exclusions as the sweep (excluding only this
   owned lock). Recheck before each mutation. No PR code, arbitrary model
   output or branch write on this path. Preserve finish cleanup and gate
   refresh on skips and failures.
4. **Residual work.** Set `run_agent` only for remaining normal work.
   Update `validate_group`, snapshot binding and `check_outputs` together:
   revalidate the full original claim, restrict allowed targets and output
   budgets to its outstanding subset and reserved independent work. Keep
   `resolve` push-free and isolated. Never forward unsafe or uncertain
   writes to the model. Agent writes still require successful detection
   and attempt-bound safe outputs.
5. **Recover and display (FR-006–008).** Teach pre-check, sweep, lock and
   `--count-review-threads` to agree on pending effects, even on closed
   threads. Recover via existing sweeps or manual retries, not a new
   schedule. Refresh `View.render` in place, preserving grouped eligibility,
   stable IDs, attribution and links. Keep distinct instructions separate
   from interchangeable refreshes and respect the #165 writer exclusion.
6. **Accounting (FR-009–010).** Replace operational ledger instructions in
   the workflow prompt. Before processing any agent push validate actual
   patch commits, including rounds without decision guards. Deduplicate
   round history in the lock and use it in `tooling/ci/status_block.py`
   rather than presenting legacy ledger counts as live. Keep distinct
   totals in the index and finish summary. Update `docs/process.md` and
   `docs/assessment.md` for shared ledger semantics. Regenerate the workflow
   lock from source; test both via `tooling/tests/`.

## Alternatives rejected

A second lock or independent sweep publisher would race existing writers.
An agent prompt alone cannot prevent a model request or enforce patch
contents. A second receipt database or replaying a consumed code would
duplicate authority. A green check alone does not prove a finding was
fixed. A counter-only rebase still creates the #216 collision. See
[research](research.md) for the evidence and integration constraints.
