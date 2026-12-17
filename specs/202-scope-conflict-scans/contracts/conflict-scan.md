# Workflow and notifier contract

## Admission

| Event | Conflict scope | Freshness |
| --- | --- | --- |
| Manual, any selected ref | Full | Independent full check |
| Push to exact payload default | Full | Independent full check |
| Other branch push | Exact current head **or** base | No freshness reads or notices |
| Deleted branch or Dependabot actor | No job | No job |
| Queue ref or tag push | No workflow | No workflow |

The following replacement design is **blocked**, not an instruction to
enable it. Require a demonstrated allocation benefit and explicit approval
before rollout. The [proposed discovery-only split](../plan.md#summary)
would retain the table and both non-replacing queues without a caller.

- The proposed `sdd-conflicts-push.yml` replacement boundary is the existing
  `[a-z0-9]+` set plus a single-segment lowercase `copilot/[a-z0-9-]+` set.
  GitHub's filter documentation does not specify case sensitivity, so neither
  set is eligible until live workflow records prove case variants do not
  enter the replaceable path. All other pushes must remain scannable through
  the non-replacing route; branch creation and scan scope are unrestricted.
- **Default off from the first workflow push.** At workflow concurrency,
  require the repository variable `SDD_CONFLICT_REPLACEMENT` to equal
  `202-v1:<github.repository_id>` (format the expected string, not a
  numeric comparison). Missing, empty, stale or wrong-repository values
  select a unique `sdd-conflicts-isolated-<run_id>` group, not a skipped
  scan. Use the same isolation for every failed eligibility check. A job
  step is too late. Keep caller filters and direct-route exclusions paired.
- **Only in a separately authorized isolated trial after a successful replay,
  live admission proof and explicit test opt-in:** replace pending
  work in a dedicated group keyed by the complete prefixed ref, never a
  running workflow (`cancel-in-progress: false`). Require consistent event
  metadata and a full ref case-insensitively unequal to the configured
  default. Isolate exact defaults and case-fold-equivalent refs, including
  default-role transitions. This leaves default `main` without replacement
  savings. If route admission or role safety cannot be proven, do not enable
  replacement for any ref.
- Both paths enter `sdd-conflicts` with `queue: max` for the entire conflict
  job. Keep `sdd-harness-freshness` separate, also non-replacing so a case
  variant cannot evict a real default push. The existing job condition is
  only a coarse filter: before calling either helper compare the full push
  ref and payload default case-sensitively. `Main` may allocate a freshness
  runner on `main` but must not execute the freshness check. Missing push
  metadata fails visibly, never selects full by omission.
- A proposed replacement policy must use actual event refs for conflict scope
  and freshness eligibility. Native concurrency group comparison folds case;
  never use the group match itself as proof that two refs or run roles are
  equivalent. Compare live workflow/job records for actual `main` and
  `copilot/*` pushes, case collisions and role changes before claiming
  started-job savings. Synthetic-only replay is insufficient.

## Command

- Preserve `python3 tooling/ci/notify.py conflict` (full) and `conflict
  --number N` (one PR). Add mutually exclusive `--branch=REF` for an exact,
  nonempty short name. Pass event values through environment variables and
  quoted arguments, not script interpolation. No ref-derived shell code,
  workflow commands or raw diagnostics.
- For a branch, request open pulls separately by URL-encoded `head=owner:REF`
  and `base=REF`, 100 per page. No unfiltered fallback. Validate paginated
  lists including comments: `[[]]` from `--slurp` is empty; absent, malformed,
  partial or failed reads are not. Continue with known independent candidates.
- Do not infer a conflict from a blocked check alone. Contradictory evidence
  stays incomplete.
- Follow the [state model](../data-model.md). Preserve the marker format,
  closing issue author fallback to PR author, unique human maintainers,
  missing-check explanation and actual-base guidance for Copilot and human
  branches. An empty recipient set is not successful notification.
- Exit zero only for complete scans. On incomplete work, continue independent
  matches within the deadline, return nonzero and identify the failed stage and safe PR number
  where known. Direct maintainers to **Actions → SDD conflicts → Run workflow**
  on the default branch. Never blindly retry a post.

## Polling and deadline

1. Establish one monotonic deadline eight minutes from the conflict job's
   first step, before checkout and the 15-second push settling delay. Pass it
   to the notifier on the same runner. Standalone CLI scans start their budget
   at invocation. Never reset it on discovery, a new round or changed state.
2. Check every candidate once before any polling sleep. Handle confirmed
   conflicts immediately, including the final pre-post validation. Carry only
   unresolved candidates into the next round. Wait five seconds **once** between
   nonempty rounds, never after the last. Allow at most six mergeability polls
   per PR across all rounds (at most five shared waits, 25 seconds total).
3. A final validation read is mandatory before publication, not a new polling
   allowance. If the state changes, discard the prepared notice and requeue
   eligible work within the remaining rounds. Allow at most two discovery
   attempts per query and two publication preparations per PR. Never retry
   an ambiguous write.
4. Check remaining time before each operation. Limit each API subprocess,
   including pagination, recipient reads and publication, to the remaining
   budget. Do not sleep if the next round cannot start in time. On exhaustion,
   stop new work and report unprocessed or unresolved PRs as incomplete with
   the manual recovery action above, before the ten-minute job timeout.
