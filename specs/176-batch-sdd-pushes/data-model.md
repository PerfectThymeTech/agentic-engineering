# Execution state and evidence

Use one decision model with different readers for local Git and the existing
read-only GitHub APIs. No database or additional service.

`Approval.route` is derived, never a writable setting. Bind it to repository,
PR, feature, approval revision and approved plan blob. The
[scope contract](contracts/execution.md#scope-selection) distinguishes
ordinary, bounded and unresolved scope. A new head requires rechecking this
binding. A resolution failure invalidates the decision, not its history.
Ordinary work retains the existing approval-round counters and task/pass
comparison; it does not need any of the bounded capacity fields below.

For bounded work one observation supports three independent answers: confirmed facts for
display, whether an existing batch can be saved, and whether new work is
allowed. Missing capacity affects only the last answer. An unknown writer
also prevents a save, but cannot erase a confirmed remote revision. Never
persist a positive decision to authorize a later action.

| Record | Identity and fields | Invariant |
| --- | --- | --- |
| Approval | `Approval.scope` (repository, PR, feature, human and approved spec/plan/task baseline), `Approval.revision` (transition commit) | Verify the actual transition and unchanged scope using the `sdd_gates.py` drift rules. Repeated log lines cannot create a new allowance. |
| Observation | Repository, PR, feature, head/base refs and SHAs, local tip if applicable, approval, session, trusted relay history, scope, checks and observation time | One decision only. Facts are verified, negative or unknown with a specific cause. A changed identity invalidates the join. |
| Session | Approval, branch, writer, run ID and attempt, `Session.start_revision`, `Session.actor`, `Session.capacity` | Match caller and active owner independently. A local timer ID alone cannot attest ownership. Do not share timers or reservations between attempts. |
| Dependency scope | Approved plan paths, prerequisites, merge base, validated revision, changed paths and target revision | Compute impact from pinned changes; no supplied readiness flag. |
| Check result | Repository, PR, trusted workflow/app, tested SHA, run and attempt, suite, job/check ID, completion and conclusion | Only unambiguous current applicable results for the observed revisions support validation. |
| Published checkpoint | `Checkpoint.sha` (verified remote tip), `Checkpoint.completed` (task IDs in commit order), `Checkpoint.open` (remaining IDs) | Derive from the confirmed revision, never the dirty checkout or highest numbered checkbox. No published task and unavailable history are different states. |
| Pending batch | Previous checkpoint, local tip, `Batch.commits` (ordered task commits), `Batch.start` (monotonic start of oldest pending task), `Batch.outcome` (publication result) | Zero to three completed tasks. Unfinished changes stay separate. Only confirmation advances the checkpoint. |
| Gap | Approved scope, `Gap.expected` (canonical behavior), `Gap.observed` (reproducible failure), supporting check and `Gap.follow_up` (new task ID) | The pair identifies the gap. Keep stable behavior and outcome descriptors across reruns. Neither test/task name, volatile output, pass number nor suspected cause identifies it. |
| Handoff | Existing PR/head/session `Handoff.key`, approval, `Handoff.consumed` (restarts), `Handoff.baseline` (last compared revision), `Handoff.reason` and actor | One trusted automatic request per handoff. Count issued requests conservatively, including an unconfirmed pickup; never refund on retry. |

## Evidence and comparison

- Read the approval revision and the latest session's start and end revisions
  on the confirmed branch. Use the approval as the initial baseline, then
  the most recent verified start or prior consumed checkpoint, whichever is
  later in that history. Never reuse progress from before a manual takeover.
  Require complete ancestry; ignore unrelated base commits. Paginate only
  within existing time limits. Missing, truncated or inconsistent evidence
  cannot establish progress.
- Require a new, still-checked ID with a single corresponding task commit,
  unchanged task wording, issue reference, substantive work and passing
  verification. Bind check evidence to that task's change. A ledger edit
  or uncorroborated checkbox does not qualify. Use feature `research.md`
  for structured evidence where the check is local: one bounded record
  per result with task, check, expected outcome, observed outcome and
  result, tied by the containing commit to the change. For convergence,
  compare the recorded behavior/outcome pair and in-scope source reference
  to a new appended task and reproducible check. Read evidence as data,
  never commands. Records describe the expected evidence; they cannot
  attest success without actual matching results. Reject unverified or
  contradictory results.
- Derive seen task IDs, credited failure pairs and verified closures from
  remote history for the entire approval. Credit a new gap once, or a net
  reduction with a changed failing-to-passing check. Reject renamed repeats,
  reopen/reclose cycles and returns to a prior state of completed tasks and
  unresolved gaps. Compare identities, not just counts. No credit for an
  unsupported task, evidence-only bookkeeping or a pass counter.
- Read existing trusted relay markers with the approval and compared head SHAs.
  Preserve existing handoff and trust checks. Account for earlier trusted
  requests under the same approval even if older markers lack the new fields;
  when attribution or progress cannot be reconstructed, stop for a person
  rather than resetting the count or using legacy eligibility. Checkpoints
  neither create a reservation nor consume a restart. On the bounded path no comparison
  transitions a handoff to an automatic request, even with verified progress.

## Capacity

These are retained requirements for new checkpoint agent work. #176 reports unavailable
inputs and preserves existing accounting; it does not manufacture readings,
mint reservations or add a provider. Proving a positive native observation
and its consumption belongs to #228, not checkpoint acceptance.

For each of time, context and cost, track units, source, scope, observation
time, remaining allowance and upper bound needed for the proposed work.
Use fresh trusted runtime readings first. For a missing reading, require
explicit human-approved per-session maxima and total allowances in the
approved plan or verified approval comment. Do not take limits from a PR
edit after approval. Use consistent units within each dimension.

Reserve a whole session against fallback totals at admission, including
initial and manual sessions. Match a relay to its run only once; deduct
outstanding requests too. Reconstruct spending from verified sessions and
requests rather than trusting a local balance. Reservation counts alone
do not prove usage. Require independently verified consumption and remaining
allowance in matching units for the approved scope, accounting for outstanding
reservations once. Within a reserved session
enforce its limits, including shutdown reserve. Never infer a fresh session's
capacity from the previous session's time left. Missing bounds, unverifiable
usage, stale measurements, invalid quantities or insufficient allowance
block execution. A live exhausted reading cannot be replaced with a bound.
Never substitute a workflow limit or a default requirement for a reading.
Name the missing dimension and field (for example, `context usage unverified`)
without discarding other verified facts.
