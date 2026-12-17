# Feature Specification: Scope SDD conflict scans to affected pull requests

**Feature Branch**: `copilot/feature-sdd-conflict-scans`

**Issue**: #202

**Created**: 2026-12-17

**Status**: Draft

**Input**: Reduce repeated reads by checking only affected pull requests
without losing conflict notices when GitHub suppresses normal pull request
checks. Report job costs and burst regressions; defer runner-allocation
optimization to #220.

## Clarifications

### Session 2026-12-17

[Round 1 answers on PR #211](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7791475844):

- Q: Which PRs does a non-default push affect? → A: Check eligible PRs both from and into the pushed branch.
- Q: What if bounded retries remain inconclusive? → A: Fail visibly with manual reconciliation instructions. The next applicable push can also recover the check.
- Q: Where must runner savings be demonstrated? → A: Require fewer started jobs on a reproducible redundant-push workload, allow an unmatched branch lookup job and report distinct-branch bursts separately.
- Q: Which constraint may change if no GitHub-native design can coalesce both workloads without losing case-distinct branch coverage? → A: Keep GitHub-native operation without new services or credentials. Allow pending-run replacement only for a bounded subset where exact ref identity and branch role are provably safe; ambiguous and ineligible refs use the non-replacing path. Do not restrict branch creation or scanning. Preserve reconciliation, freshness, exact notifications and active writers. Retain the goal of fewer started jobs for eligible workloads, and replay actual `main` and `copilot/*` workloads separately, including collisions and role changes, disclosing regressions. Do not treat synthetic-only or API-read savings as proof.
- Q: Should #202 keep the runner-allocation target and pending-run replacement with targeted discovery? → A: Split the scope. Keep #202 focused on targeted head/base discovery through one non-replacing route and no extra caller. Preserve full reconciliation, independent freshness, exact notices, active writers and manual recovery; report job costs and burst regressions. Defer the runner-allocation target and pending replacement to #220. Do not claim SC-005 is met or make #202 depend on #220. This decision does not approve implementation, trials, activation or merge.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Check only affected pull requests (Priority: P1)

As a maintainer, I want a feature push to check all affected pull requests
(PRs) without spending time inspecting unrelated work.

**Why this priority**: Today even a branch without a PR causes a full scan.

**Independent Test**: Push a branch shared by two PRs to different bases, then
push an unrelated branch. Compare the PRs inspected and the notices received.

**Acceptance Scenarios**:

1. **Given** two open, non-draft PRs from the pushed branch and a fork with the same branch name, **When** only one local PR conflicts, **Then** both local PRs are checked and only the conflicting one receives a notice.
2. **Given** no matching PR, **When** the lookup completes, **Then** no unrelated PR is inspected and no comment is posted.
3. **Given** an incomplete lookup or unsettled mergeability, **When** bounded retries are exhausted, **Then** the run fails with manual reconciliation instructions, not a clean result. A later applicable push can also recover it.
4. **Given** PRs from `release` and a PR from `fix` into `release`, **When** `release` changes, **Then** check both directions once per PR, excluding `Release` and unrelated branches.

---

### User Story 2 - Get one current, actionable notice (Priority: P1)

As a requester, I need to know why checks stopped and how to resolve the
conflict, even when multiple pushes arrive together.

**Why this priority**: A missing notice can leave a blocked PR silent.

**Independent Test**: Interleave pushes to two branches and the default branch
with a manual run. Change a head and clear a conflict before publication.

**Acceptance Scenarios**:

1. **Given** pending checks for different branches and a full scan, **When** more pushes arrive, **Then** every still-eligible conflict is covered and competing checks publish only one notice per PR and head commit.
2. **Given** a candidate conflict, **When** the PR closes, becomes a draft, changes head or merges cleanly before the final check, **Then** no stale notice is sent. A new conflicting head qualifies independently.
3. **Given** a previously notified PR, **When** it reopens or conflicts again at the same head, **Then** it gets no duplicate. A reopened, unnotified conflicting PR receives a notice at the next applicable check.

---

### User Story 3 - Recover and report execution costs (Priority: P2)

As a maintainer, I want a full check even if no feature push ran, and a clear
account of the reads, job starts and burst costs of targeted checks.

**Why this priority**: Full checks recover missed events. Narrower discovery
reduces unrelated reads, but non-replacing routes can start extra jobs during
bursts; maintainers need both costs reported without claiming runner savings.

**Independent Test**: Omit a branch signal, run a full check, and compare
workflow/job counts, reads and notices for interleaved pushes, including a
mergeable PR still using older review automation.

**Acceptance Scenarios**:

1. **Given** a missed conflict, **When** the default branch changes or a maintainer requests a manual run, **Then** either run independently finds it without needing a PR event.
2. **Given** outdated review automation, **When** full checks overlap branch pushes, **Then** the separate freshness check still requests an update once per change and feature pushes never request one.
3. **Given** the same sequence of events before and after the change, **When** comparing results, **Then** a maintainer can distinguish reads from workflows and started jobs, see notification gaps, understand burst costs and follow documented recovery steps.

### Edge Cases

- A renamed branch can leave an old push pending. Follow current PR identity,
  not a stale name, a shared commit or a similarly named branch. A deletion
  must not be mistaken for a default-branch push.
- More matches or earlier notices may exist beyond the first page. Missing
  branch or repository information is not proof of no match.
- A push that cannot start a workflow, or a PR reopened without a push, must
  remain recoverable even when normal PR checks never run.
- Case-folded ref collisions and changes between default and non-default
  branch roles must not lose a signal; every supported branch remains
  scannable through the single non-replacing route.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every eligible default-branch push and manual run MUST reconcile all open, non-draft, same-repository PRs across all bases, regardless of the manual run's selected branch.
- **FR-002**: A non-default push MUST check the union of eligible PRs whose current head or base is that exact branch in this repository, once per PR, without enumerating unrelated PRs.
- **FR-003**: A confirmed empty match MUST end without broader scanning. Preserve exclusions for forks, drafts, closed PRs, branch deletion, merge queue refs and Dependabot pushes. Treat branch names as data, including slashes, case differences and punctuation.
- **FR-004**: Bound retries for inconclusive reads. Incomplete discovery, unresolved mergeability, unreadable notice history or failed publication MUST fail the run with instructions for manual reconciliation, never report success or a clean result. Continue checking independent matches. A later applicable push can recover the gap; no automatic follow-up is required.
- **FR-005**: Every applicable push MUST use one non-replacing scan route; the route MUST NOT forward through an additional caller or replace pending work. Preserve each distinct branch signal and every required full scan. Never cancel an active writer. Competing publications for the same PR MUST run one at a time and recheck current scope, eligibility, head, base, conflict and notice history before posting.
- **FR-006**: Publish once per PR and conflicting head commit, honoring previous automation notices but not lookalike user comments. Mention the closing issue's author (PR author if absent or unreadable) and configured maintainers without duplicates. Explain the missing checks and name the actual base in the Copilot merge request or manual resolution steps.
- **FR-007**: Full runs MUST preserve independent harness freshness checks for mergeable, non-draft, same-repository PRs targeting the default branch, including existing update guidance and once-per-change suppression.
- **FR-008**: Report workflow creations, started jobs, reads, notices, latency and recovery outcomes separately for before/after traces of actual `main` and `copilot/*` workloads, including distinct-branch bursts. Document the job costs and any burst regressions of the non-replacing route; do not claim runner-allocation savings from reduced reads or modeled results. Document full recovery, rollback and which events still create workflows even if no job starts.

### Key Entities

- **Scan**: A branch-specific or full check, its triggering event and whether its coverage is complete.
- **Conflict notice**: A trusted comment on one PR for one head commit, distinct from a harness freshness reminder.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across interleaved branch, default and manual runs, retries, conflict appearance and clearance, superseded heads and reopened PRs, compare against independently expected PR/head pairs: zero missed, duplicate, stale or ineligible notices after recovery. Every notice has the expected recipients and recovery instructions.
- **SC-002**: On the same mixed workload with unrelated PRs, total reads decrease. Adding unrelated PRs does not increase branch-only reads; a confirmed no-match push incurs zero individual PR or comment reads.
- **SC-003**: Each full recovery path covers 100% of eligible PRs and preserves all expected freshness reminders. No unresolved check is counted as clean and no active writer is cancelled.
- **SC-004**: Report created workflows, jobs that actually started, API reads, notices and event-to-notice latency separately for the before/after `main` and `copilot/*` traces, including distinct-branch bursts. Separate skips and pre-start cancellations from allocations; identify missing timing evidence rather than counting it as zero. Document the job costs and burst regressions of the non-replacing route; do not treat read savings as runner savings.

## Assumptions

- GitHub Actions only, with existing credentials and permissions. Scope is SDD conflicts, directly related helpers, tests and documentation. Review triage frequency, required checks and merge policy do not change.
- A conflict that disappears before publication is not an eligible notice. A later full run can recover a still-conflicted PR even if its branch never started a check.
- The 26 cancellations in 34 runs reported in #202 motivate comparison, not a runner savings estimate. Compare against #201 when available; it is not a prerequisite.
- Runner-allocation savings and pending-run replacement are deferred to #220. SC-005 is not satisfied or waived by #202, and #202 completion does not depend on #220.
