# Feature Specification: Scope SDD conflict scans to affected pull requests

**Feature Branch**: `copilot/feature-sdd-conflict-scans`

**Issue**: #202

**Created**: 2026-12-17

**Status**: Draft

**Input**: Reduce repeated reads and unnecessary runner allocations without losing
conflict notices when GitHub suppresses normal pull request checks.

## Clarifications

### Session 2026-12-17

[Round 1 answers on PR #211](https://github.com/PerfectThymeTech/agentic-engineering/pull/211#issuecomment-7791475844):

- Q: Which PRs does a non-default push affect? → A: Check eligible PRs both from and into the pushed branch.
- Q: What if bounded retries remain inconclusive? → A: Fail visibly with manual reconciliation instructions. The next applicable push can also recover the check.
- Q: Where must runner savings be demonstrated? → A: Require fewer started jobs on a reproducible redundant-push workload, allow an unmatched branch lookup job and report distinct-branch bursts separately.
- Q: Which constraint may change if no GitHub-native design can coalesce both workloads without losing case-distinct branch coverage? → A: Keep GitHub-native operation without new services or credentials. Allow pending-run replacement only for a bounded subset where exact ref identity and branch role are provably safe; ambiguous and ineligible refs use the non-replacing path. Do not restrict branch creation or scanning. Preserve reconciliation, freshness, exact notifications and active writers. Retain the goal of fewer started jobs for eligible workloads, and replay actual `main` and `copilot/*` workloads separately, including collisions and role changes, disclosing regressions. Do not treat synthetic-only or API-read savings as proof.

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

### User Story 3 - Recover and measure the change (Priority: P2)

As a maintainer, I want a full check even if no feature push ran, and evidence
that the narrower checks actually save work.

**Why this priority**: Full checks recover missed events and let maintainers
verify the change before keeping it.

**Independent Test**: Omit a branch signal, run a full check, and repeat it
with a mergeable PR still using older review automation.

**Acceptance Scenarios**:

1. **Given** a missed conflict, **When** the default branch changes or a maintainer requests a manual run, **Then** either run independently finds it without needing a PR event.
2. **Given** outdated review automation, **When** full checks overlap branch pushes, **Then** the separate freshness check still requests an update once per change and feature pushes never request one.
3. **Given** the same sequence of events before and after the change, **When** comparing results, **Then** a maintainer can distinguish fewer reads from fewer jobs, see notification gaps and follow documented rollback steps.
4. **Given** a repeatable series of redundant pushes whose refs are eligible for pending-run replacement, **When** comparing started jobs, **Then** fewer start than before. Count unmatched lookup jobs and report different-branch bursts separately.

### Edge Cases

- A renamed branch can leave an old push pending. Follow current PR identity,
  not a stale name, a shared commit or a similarly named branch. A deletion
  must not be mistaken for a default-branch push.
- More matches or earlier notices may exist beyond the first page. Missing
  branch or repository information is not proof of no match.
- A push that cannot start a workflow, or a PR reopened without a push, must
  remain recoverable even when normal PR checks never run.
- A case-folded ref collision or a change between default and non-default
  branch roles must not cause replacement unless exact identity and role are
  proven safe. Ineligible refs remain scannable through the non-replacing path.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every eligible default-branch push and manual run MUST reconcile all open, non-draft, same-repository PRs across all bases, regardless of the manual run's selected branch.
- **FR-002**: A non-default push MUST check the union of eligible PRs whose current head or base is that exact branch in this repository, once per PR, without enumerating unrelated PRs.
- **FR-003**: A confirmed empty match MUST end without broader scanning. Preserve exclusions for forks, drafts, closed PRs, branch deletion, merge queue refs and Dependabot pushes. Treat branch names as data, including slashes, case differences and punctuation.
- **FR-004**: Bound retries for inconclusive reads. Incomplete discovery, unresolved mergeability, unreadable notice history or failed publication MUST fail the run with instructions for manual reconciliation, never report success or a clean result. Continue checking independent matches. A later applicable push can recover the gap; no automatic follow-up is required.
- **FR-005**: Replacing pending work MUST retain coverage for every affected branch and every required full scan. Never cancel an active writer. Competing publications for the same PR MUST run one at a time and recheck current scope, eligibility, head, base, conflict and notice history before posting.
- **FR-006**: Publish once per PR and conflicting head commit, honoring previous automation notices but not lookalike user comments. Mention the closing issue's author (PR author if absent or unreadable) and configured maintainers without duplicates. Explain the missing checks and name the actual base in the Copilot merge request or manual resolution steps.
- **FR-007**: Full runs MUST preserve independent harness freshness checks for mergeable, non-draft, same-repository PRs targeting the default branch, including existing update guidance and once-per-change suppression.
- **FR-008**: Provide a reproducible before/after replay that demonstrates fewer started jobs for eligible redundant pushes. Report actual `main` and `copilot/*` workloads separately, including ineligible refs and regressions. Allow a lookup job for an unmatched branch. Document full recovery, rollback and which events still create workflows even if no job starts.
- **FR-009**: Pending-run replacement MUST be limited to a bounded subset of refs for which both exact ref identity and branch role are provably safe under the scheduler's comparison rules. Ambiguous or ineligible refs MUST use the non-replacing path. This boundary MUST NOT restrict which branches may be created or scanned.

### Key Entities

- **Scan**: A branch-specific or full check, its triggering event and whether its coverage is complete.
- **Conflict notice**: A trusted comment on one PR for one head commit, distinct from a harness freshness reminder.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Across interleaved branch, default and manual runs, retries, conflict appearance and clearance, superseded heads and reopened PRs, compare against independently expected PR/head pairs: zero missed, duplicate, stale or ineligible notices after recovery. Every notice has the expected recipients and recovery instructions.
- **SC-002**: On the same mixed workload with unrelated PRs, total reads decrease. Adding unrelated PRs does not increase branch-only reads; a confirmed no-match push incurs zero individual PR or comment reads.
- **SC-003**: Each full recovery path covers 100% of eligible PRs and preserves all expected freshness reminders. No unresolved check is counted as clean and no active writer is cancelled.
- **SC-004**: Report created workflows, jobs that actually started, API reads, notices and event-to-notice latency separately for both runs. Separate skips and pre-start cancellations from allocations; identify missing timing evidence rather than counting it as zero.
- **SC-005**: On identical redundant pushes and runner availability for eligible refs, at least one fewer job starts than before, with SC-001 and SC-003 still satisfied. Count lookup jobs even for empty results. Replay actual `main` and `copilot/*` workloads separately, including case collisions and default-role changes; use the non-replacing path for ambiguous or ineligible refs and disclose any resulting regressions. Report independent-branch comparisons separately. Synthetic-only results and API-read savings do not establish started-job savings.

## Assumptions

- GitHub Actions only, with existing credentials and permissions. Scope is SDD conflicts, directly related helpers, tests and documentation. Review triage frequency, required checks and merge policy do not change.
- A conflict that disappears before publication is not an eligible notice. A later full run can recover a still-conflicted PR even if its branch never started a check.
- The 26 cancellations in 34 runs reported in #202 motivate comparison, not a runner savings estimate. Compare against #201 when available; it is not a prerequisite.
- Pending-run replacement may use only the bounded eligible-ref subset; branch creation and scan scope remain unrestricted.
