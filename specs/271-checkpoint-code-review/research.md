# Research: Checkpoint code review

Read-only research on 2026-12-22 against `main` at `8e65ebe`. "Verified" means
observed in code, on GitHub or in a local scratch repository. Nothing live was
changed.

## R1. Coverage by merge result

- **Decision**: `T = git merge-tree --write-tree <reviewed> <merge-base>`,
  then compare `T` with the head's tree.
- **Rationale**: Verified with Git 2.56.1. A clean merge of the base that
  shifts lines in the same file compares equal. An edit slipped into the merge
  commit doesn't, and the file is named. A conflict exits 1.
- **Consequence**: if `main` already absorbed part of the pull request, the net
  diff shrinks but the merge is still clean, so the head stays covered.
- **Unverified**: the runner's Git version. The command needs 2.38; an older
  Git fails closed.

## R2. Which reviews count

- **Decision**: see `CompletedReview` in [data-model.md](data-model.md).
- **Rationale**: Verified that Copilot posts failures as ordinary reviews. On
  #185 at `5dd1e98` it wrote "Copilot encountered an error and was unable to
  review this pull request." CI recovery counts such a review as coverage today.
- Verified that requesting a new Copilot review can dismiss the previous one
  (five times on #234, once on #208), so unneeded requests can remove coverage.

## R3. Who requested

- **Decision**: count workflow-token requests, plus one if the first Copilot
  request after readiness came from another account and the pull request was
  never converted back to draft.
- **Rationale**: Verified that native ruleset requests show the person's
  account, so the event can't tell them from that person's own request. The
  readiness request exists only the first time a pull request becomes ready
  (FR-001); after a return to draft, the first request by another account is
  that person's own and isn't counted (FR-006).
- **Limits**: a person's request that arrives first takes the readiness slot.
  While per-push review is on, native per-push requests aren't counted.

## R4. How to request

- **Decision**: the GraphQL `requestReviews` mutation with the Copilot bot's
  node ID in `botIds` and `union: true`, using the workflow token.
- **Rationale**: Verified that gh-aw v1.4.8 (`add_reviewer.cjs`) does this for
  the spec review's fallback. On #222 its request at 15:11:28Z was followed by
  a Copilot review run at 15:11:44Z.
- **Unverified**: a *second* request after a completed review with this token.
  It is a rollout proof item. If it has no effect, SDD gates stays red and
  names the human step.

## R5. CI recovery would deadlock

- **Finding**: Verified in `review_needed`: it requires all checks to pass
  before it looks for a missing review. With a blocking coverage check, SDD
  gates would wait for the review and recovery would wait for SDD gates.
- **Decision**: while the code review is missing, ignore only `SDD gates`.

## R6. Refresh after a clean review

- **Finding**: Copilot's own review events create held runs with no jobs, so
  SDD gates doesn't rerun. Triage refreshes it only when there are findings.
- **Finding**: every failed or cancelled gates run from a pull request event
  can block the merge box, also beside a newer run that passed
  (`docs/process.md`, troubleshooting). A head can have several.
- **Decision**: extend the run selection of the sweep's `refresh_gates`. On a
  ready pull request, each sweep reruns the oldest (`created_at`) failed or
  cancelled gates run from a pull request event whose latest attempt started
  (`run_started_at`) before the latest completed Copilot review. The next
  sweep takes the next one, until none is left. Then nothing is dispatched.
- **No repeats**: a rerun keeps `created_at` but moves `run_started_at`
  (checked on ten second attempts of `sdd-gates.yml`, 2026-12-22). So a run is
  rerun at most once per review, even if it fails or is cancelled again.
- **Timing**: each further run waits for the next sweep, normally up to about
  15 minutes. Rerunning all of them in one sweep was rejected: it needs more
  code and holds the job for minutes.
- **Not limited to SDD pull requests**: the sweep can't tell them apart
  directly. Another pull request gets at most one harmless rerun per failed or
  cancelled run and review.
  Checking `sdd:` labels was rejected because it depends on them being current.
- **Limit**: the sweep runs only with `AGENTIC_WORKFLOWS=on`. Without it, a
  person reruns SDD gates.

## R7. Sparse checkouts lack file contents

- **Finding**: `actions/checkout` fetches with `blob:none` when
  `sparse-checkout` is set, and these jobs don't keep credentials to fetch the
  rest later.
- **Decision**: full checkouts in the triage finish and recover jobs.

## R8. Draft readiness is unaffected

- Verified: draft promotion needs the gates run to have executed, not passed,
  and evaluates the draft, where coverage doesn't apply.

## R9. Review round 1 decisions

- **Change requests** (E5017235565): GitHub keeps a reviewer's change request
  until that reviewer approves or someone dismisses it; a later comment doesn't
  clear it. `missing_review` in `tooling/ci/ci_recovery.py` already reads
  reviews this way, so coverage reuses that rule for Copilot.
- **Round evidence** (E5017285032): the lock job's `evidence` output records
  the round's starting head (`.github/workflows/sdd-review-triage.md`, lock
  job outputs and `evidence_note`), and `PUSHED_SHA` names its push.
- **Serialization** (E5017285065): the sweep's per-PR triage job already uses
  `concurrency` with `queue: max` (`.github/workflows/sdd-triage-sweep.yml`),
  so queued callers wait instead of replacing each other. Sharing one group
  needs no new permission or state.
- **Forks** (E5017285043): `precheck` and discovery in
  `tooling/ci/triage_sweep.py` exclude forks, so the review refresh never
  reaches them. `refresh_gates` only reruns an existing run, which needs the
  sweep's existing `actions: write` and runs no fork code in the sweep.
  Not proven live: whether GitHub holds such a rerun for approval.

## R10. The readiness fallback repeats the native request

- **Finding** (E5021437724): the spec review's prompt asks for Copilot only if
  no review and no pending request exists, but the agent's GitHub tools omit
  `requested_reviewers`, and gh-aw v1.4.8's `add_reviewer.cjs` doesn't check
  either. The output is applied two to four minutes after the decision.
- **Observed**: on #273 (run 51058878871) and #247 (run 50812856207) it
  repeated a pending native request on the same head. On #276 (run
  51115082576) nothing was pending and it asked correctly. Each repeat also
  spends one of the three automatic requests.
- **Decision**: check the live state between detection and the write
  ([plan item 12](plan.md#revision-4-spec-review-6465362733)). Same place and
  output file as the review triage's own `safe-outputs.steps` guard.
- **Not proven live**: only a new readiness event exercises both outcomes.
  Offline tests run the workflow's own script.

## R11. A change request leaves an earlier pass in place

- **Finding** (E5023292708): the refresh ignores change requests, for forks
  and in the same-repository branch. Including them in its review time isn't
  enough: `refresh_gates` picks only failed or cancelled runs, and so does
  triage's finish step, which otherwise dispatches a run that the merge box
  doesn't use.
- **Copilot's own review events don't help**: of 72 such SDD gates runs, 53
  were `action_required`, 13 failed (10 without a job) and 6 were cancelled.
  They appear about three seconds after the review, so counting one as the
  newest run would hide the stale pass. A person's dismissal does start a run.
- **Timeline**: a dismissed review's `reviewed` event has state `dismissed`;
  the time and the earlier state are only in `review_dismissed`
  (`dismissed_review.review_id` and `.state`). GitHub also dismisses Copilot's
  approval when a new Copilot review is requested, which can make an older
  change request outstanding again.
- **Decision**: [plan item 14](plan.md#revision-5-review-finding-e5023292708).
- **Not proven live**: in the last 60 pull requests Copilot only commented or
  approved, and no fork pull request is open. Offline replays cover it.
