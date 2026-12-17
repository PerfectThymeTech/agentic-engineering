# Feature Specification: Benchmark read-only SDD discovery runners

**Feature Branch**: `copilot/benchmark-ubuntu-slim-vs-ubuntu-latest`

**Issue**: #199

**Created**: 2026-12-17

**Status**: Draft

**Input**: Compare GitHub-hosted `ubuntu-slim` with `ubuntu-latest` for the
short, read-only pull request (PR) discovery step of the SDD sweep. The
[queue delays in #170](https://github.com/PerfectThymeTech/agentic-engineering/issues/170)
motivate the comparison but do not establish which runner starts sooner.

## Clarifications

### Session 2026-12-17

[Maintainer answers on PR #209](https://github.com/PerfectThymeTech/agentic-engineering/pull/209#issuecomment-7791475932)

- Q: How many pairs may one manual request start? → A: Exactly one pair, with all three cases in each job.
- Q: How should readers compare speed and reliability? → A: One table with adjacent rows per window, one per runner, then limitations and the recommendation.
- Q: What is the minimum evidence for a switch? → A: At least 20 comparable pairs in each of two non-overlapping windows.
- Q: What pickup improvement is meaningful? → A: In every window, median pickup at least 2 seconds and 10% lower, with no worse p95 pickup or failure rate.
- Q: Should live jobs verify PR access? → A: Yes, with one separate bounded read per job; keep only success or failure and identify the check in execution timing.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Verify discovery offline (Priority: P1)

A maintainer wants to check discovery without spending runner time or
involving real PRs.

**Why this priority**: A faster job that misses a PR cannot replace discovery.

**Independent Test**: Replay fixed PR records offline and compare with known answers.

**Acceptance Scenarios**:

1. **Given** no matching open PRs, **when** discovery runs, **then** it returns an empty list, not an error.
2. **Given** a matching PR 7 plus closed, fork and unrelated PRs, **when** discovery runs, **then** only 7 is returned.
3. **Given** matching PRs 9, 7 and a repeat of 9 for the same revision, **when** discovery runs, **then** the result is `[7, 9]` and no follow-up starts.

---

### User Story 2 - Authorize a limited comparison (Priority: P1)

A maintainer wants to run the same work on both labels during a chosen
window without changing the production sweep.

**Why this priority**: Only real runner allocations can measure pickup.

**Independent Test**: Check launch conditions and inspect paired sample records,
including one with a missing tool.

**Acceptance Scenarios**:

1. **Given** no explicit authorization, **when** routine repository activity occurs, **then** no benchmark jobs start.
2. **Given** a valid manual request, **when** it runs, **then** exactly one job per label runs all three cases at the same pinned revision and limits, with separately identifiable results.
3. **Given** a missing tool or denied read, **when** a job cannot complete, **then** the report identifies the failed check and preserves the other job's evidence without requesting more privileges.

---

### User Story 3 - Decide whether to retain the runner (Priority: P2)

A maintainer wants to distinguish a repeatable pickup gain from faster
execution, dependency waits or a single quiet period.

**Why this priority**: A runner change needs evidence that others can verify.

**Independent Test**: Compare synthetic job histories with known times, failures
and outputs, without allocating runners.

**Acceptance Scenarios**:

1. **Given** a job eligible after 30 seconds, starting at 37 seconds and finishing at 41 seconds, **when** summarized, **then** dependency wait is 30 seconds, pickup is 7 seconds and execution is 4 seconds.
2. **Given** faster pickup but different results, more failures or insufficient evidence, **when** comparing labels, **then** retain `ubuntu-latest` and explain why.
3. **Given** correct identical results, compatible jobs, no reliability loss and a reproducible pickup gain, **when** the evidence meets the agreed rule, **then** recommend considering `ubuntu-slim` for discovery only. No runner changes automatically.

### Edge Cases

- A runner never starts, times out or is cancelled: show its disposition,
  not a zero duration or an empty discovery result.
- A rerun must not overwrite a failed attempt or pair with a different attempt.
- Unknown eligibility, reversed timestamps, changed inputs or uneven sampling
  can invalidate a comparison. Show exclusions and reasons even if no pairs remain.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Each explicit manual maintainer opt-in authorizes exactly one
  pair of jobs. Require a new request for each repeat. Reject missing or
  out-of-bounds requests. No scheduled traffic or automatic retries.
- **FR-002**: Compare only the two specified GitHub-hosted labels, pairing
  identical read-only sweep discovery at the same trusted commit with the
  same deterministic inputs, expected answers and time limit. Pin any
  actions by full commit SHA. Never run PR-supplied code.
- **FR-003**: Exercise all three discovery cases on each label and check both
  against the expected sorted, unique PR numbers and against each other.
  Check checkout, Python, git, gh, jq, shell, the five-minute discovery
  timeout and read-only contents and PR access. Report incompatibilities.
  Each authorized live job makes one bounded PR read in the benchmark
  repository. Record only success or failure, identify its time within
  execution and never use the response as discovery input. No offline reads
  from GitHub.
- **FR-004**: Record event identity, run, job and attempt IDs, job link, label,
  revision, input identity, UTC window, timing evidence, tool versions,
  check results, matching outputs and outcome per attempt. Identify missing
  evidence explicitly. Do not expose credentials.
- **FR-005**: Separate time waiting on dependencies from pickup (eligibility
  to start) and execution (start to finish). Do not infer queue time from
  overall run duration. Exclude unresolvable timings from the affected statistics.
- **FR-006**: Present one table with two adjacent rows per window, one per
  label. Include job links, output parity,
  median and 95th percentile (p95) for pickup and execution separately,
  sample sizes, failures and failure rates. Explain denominators, exclusions
  and percentile method. Keep failed attempts visible in reliability counts
  even when excluded from paired timings. Follow the table with limitations
  and the recommendation.
- **FR-007**: Flag sparse samples, unavailable runners, skew in time or
  coverage and non-comparable jobs. Compare equivalent pairs within the same
  window. Require at least two non-overlapping windows with at least 20
  comparable pairs each. Smaller samples are exploratory only. This minimum
  of 80 jobs is an evidence threshold, not permission to launch them.
- **FR-008**: Recommend adoption only for correct, identical outputs, compatible
  jobs and sufficient evidence under FR-007. In every window, `ubuntu-slim`
  must reduce median pickup by **both** at least 2 seconds and at least 10%
  relative to `ubuntu-latest`, without increasing p95 pickup or failure rate.
  Otherwise retain `ubuntu-latest`, distinguishing inconclusive evidence
  from a measured regression.
- **FR-009**: Document how to verify fixtures offline, authorize and run the
  bounded live comparison, inspect results, stop further sampling and roll
  back to `ubuntu-latest` if a separate migration is later made.
- **FR-010**: Trigger no downstream actions and make no production changes
  to discovery, agent jobs, required checks, publication, recovery, waiters
  or CodeQL. Require no new credentials, infrastructure, recurring jobs,
  write permissions, paid upgrades or separate reporting feature.

### Key Entities

- **Pair**: Two job attempts, one per label, for the same request, revision and cases.
- **Window**: A declared time interval grouping pairs for a like-for-like comparison.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: All three offline cases reproduce the expected lists on repeat
  runs with zero live requests, writes or follow-up actions.
- **SC-002**: Every requested job is accounted for by a traceable result or
  an explicit missing-result notice. No request starts more than two jobs.
- **SC-003**: A maintainer can reproduce both timing distributions and failure
  rates from the linked evidence, with zero dependency wait counted as pickup.
- **SC-004**: Replaying identical evidence yields the same recommendation.
  Every example with unequal outputs, worse reliability or insufficient
  evidence retains the current runner. With all other criteria met, median
  pickup of 18 vs 20 seconds qualifies; 19 vs 20 and 28 vs 30 do not.

## Assumptions

- Offline examples verify correctness and reporting, not actual pickup times.
  Approval to implement the benchmark does not authorize live sampling.
- [GitHub's runner specifications](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
  describe resources, not queue performance. A finding applies only to the
  measured workload and windows.
