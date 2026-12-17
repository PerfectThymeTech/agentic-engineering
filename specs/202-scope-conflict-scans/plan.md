# Implementation Plan: Scope SDD conflict scans

**Branch**: `copilot/feature-sdd-conflict-scans` | **Date**: 2026-12-17 | **Spec**: [#202](spec.md)

**Input**: [Round 1 decisions](spec.md#clarifications)

## Summary

Keep one conflict publisher. Check both ends of a branch; reconcile all on
default pushes and manual runs. Keep harness freshness independent. Save
runner starts by replacing only interchangeable pending workflows before
allocation. See [decisions and rejected alternatives](research.md).

## Technical Context

- **Runtime**: GitHub Actions YAML, Bash and Python 3 standard library on
  GitHub-hosted Ubuntu. Reuse `gh` and pinned checkout. No new framework,
  credentials, service or database. Existing PR comments remain the
  durable record; candidate sets are per invocation.
- **Scale**: Two filtered lists per branch, one list per full run, all pages.
  A complete empty result needs no PR detail, comment or recipient reads.
- **Conflict scan budget**: Within the ten-minute job, use one eight-minute
  deadline including checkout and push settling. Reserve the remainder for
  reporting incomplete work. Check each candidate once before waiting, then
  retry only unresolved PRs in [shared rounds](contracts/conflict-scan.md#polling-and-deadline).
  Waiting separately for 24 PRs could otherwise consume all ten minutes.
  Keep the harness job's polling independent.
- **Verification**: Python `unittest`, actionlint and pin checks as in
  [quickstart](quickstart.md). Replay both admission and actual notifier
  calls. No separate build.

## Constitution Check

Before research and after design: I–II, #202 has human-answered requirements;
implementation still needs approval. III, write failing tests before fixes.
IV–V, dedicated conflicts change only; separate reviews and human merge.
VI, no permission expansion; validate event data, API responses and hostile
refs. VII, keep one notifier and one copy of the jobs, record alternatives
in research and use scoped commits referencing #202. No exception requested.

## Project Structure

### Documentation (this feature)

```text
specs/202-scope-conflict-scans/
├── spec.md, questions.md, gates.md, checklists/requirements.md
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/conflict-scan.md
└── tasks.md
```

### Source Code (repository root)

1. `tooling/ci/notify.py`: extend only conflict handling per the
   [contract](contracts/conflict-scan.md) and [state model](data-model.md).
   Leave `harness` and other notification modes unchanged.
2. `.github/workflows/sdd-conflicts.yml`: keep dispatch, accept local calls
   and handle pushes outside the optimized set. `.github/workflows/sdd-conflicts-push.yml`:
   thin caller for the complementary push set. Retain existing exclusions,
   permissions and checkout settings. In `.github/actionlint.yaml` apply
   the existing unsupported `queue` diagnostic pattern only to this new
   usage in `sdd-conflicts.yml`; test the exact queue policy instead.
3. `tooling/tests/test_pr_state.py` and `tooling/tests/test_conflict_replay.py`:
   unit, workflow and replay coverage. `docs/setup.md` and `docs/process.md`:
   eligibility, costs, upgrade, recovery and rollback.
