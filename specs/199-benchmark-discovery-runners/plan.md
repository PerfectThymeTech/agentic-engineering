# Implementation Plan: Benchmark read-only SDD discovery runners

**Branch**: `copilot/benchmark-ubuntu-slim-vs-ubuntu-latest` | **Date**: 2026-12-17 | **Spec**: [#199](spec.md)

**Input**: [Round 1 decisions](spec.md#clarifications). Approval to implement and authorization to sample are separate.

## Summary

Run the existing discovery path against fixed PR pages offline first. For an
authorized sample, run the same replay on two independent hosted jobs and
check live read access separately. Collect evidence after completion from a
maintainer's workstation; compare saved pairs offline. There is no reporting
job, automatic repeat or production migration.

## Technical Context

- **Stack**: Python 3 standard library and `unittest`, matching the resolver
  and harness; Bash and a plain GitHub Actions workflow, not a new service.
  Use installed git, gh and jq and release-verified full-SHA checkout with a
  version comment. No installations in measured jobs.
- **Hosting and storage**: GitHub-hosted `ubuntu-latest` and `ubuntu-slim`
  only. Use existing job logs and metadata, local JSON and Markdown on stdout.
  No artifact action, persistent database, new credentials or write grants.
- **Limits**: One pair per confirmed default-branch dispatch; five minutes
  per job. Compare at least 20 valid pairs in each of at least two disjoint
  UTC windows at a single SHA. Apply both median thresholds and p95 and
  reliability guards per window, never pooled.
- **Verification**: [Quickstart](quickstart.md) covers offline acceptance.
  The relevant Harness checks in `.github/workflows/ci.yml` are
  `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py` and pinned actionlint on non-lock
  workflows. Project checks have no application build. Do not change CI.

## Constitution Check

Pre-research and post-design: **pass**, no exceptions.

- I–II: Issue #199 and five human decisions define scope. Stop before code
  for analysis and explicit approval. No automated sampling or migration.
- III: Within each implementation task write failing offline assertions
  first and restore green in the same push. Exercise invalid records and
  failed jobs, not just successful pairs.
- IV–V: This dedicated benchmark PR owns only feature 199's artifacts and
  the proposed benchmark changes below. Independent reviews and human merge
  remain required. No changes to the production resolver or workflows.
- VI–VII: Fixed inputs, trusted checkout, bounded reads, no token in replay,
  no raw responses in reports. Reuse discovery and the existing checks;
  [research](research.md) explains rejected alternatives. Reference #199
  in each Conventional Commit.

## Project Structure

### Documentation (this feature)

```text
specs/199-benchmark-discovery-runners/
├── spec.md, gates.md, questions.md, checklists/requirements.md
├── plan.md, research.md, data-model.md, quickstart.md
├── contracts/benchmark.md
└── tasks.md
```

### Source Code (repository root)

1. `tooling/ci/discovery_benchmark.py` isolates the existing resolver from
   live data, emits fixture results and provides local collection and reporting
   per the [contract](contracts/benchmark.md) and [data model](data-model.md).
2. `.github/workflows/discovery-benchmark.yml` invokes only the probe
   portion. Use a fixed two-label matrix with fail-fast off, no dependencies
   or serialization, and a dedicated name outside the sweep's trigger list.
3. `tooling/tests/test_discovery_benchmark.py` exercises the CLI, sample
   records, workflow constraints and decision boundaries offline.
4. `docs/setup.md` explains permission, sampling, interpretation and rollback;
   `CHANGELOG.md` notes the opt-in feature under Unreleased.
