# Review state for #175

| Entity | Key and facts | Invariant |
| --- | --- | --- |
| Review target | repository ID, PR number, source branch, full head SHA, eligibility | Two PRs sharing a commit are not the same target. A queue SHA is a check target, not a reviewed head. |
| Review attempt | target, request ID, trusted workflow ID, run ID and attempt, expected checkout, reserved check targets, complete outstanding-finding record | One automatic request per target. Bind the PR and any active queue entry ID, ref and commit at reservation. Carry the last complete finding record across reservations. Explicit recovery creates a new request. Delivery order cannot choose the winner. |
| Publication | attempt, GitHub review ID and URL, body digest, verdict, count, finding list, published inline IDs | Only a complete, verified publication for the active request satisfies review. A clean review lists zero findings. |
| Finding | PR-local stable ID, source review and local key, prior_id, severity, intent, requirement or location, rationale, optional thread root | Body and inline sources describe one item. Same text alone never merges items. |
| Outstanding-finding record | repository and PR, predecessor record, verified receipt or authenticated retained evidence per finding, source target and request per finding, completeness marker, count, canonical digest, finding identities and source digests, mirror root IDs and digests, closure history and evidence, latest trusted coordinator edit | Stored in the single bot-owned reservation comment. Verify repository, PR, predecessor, provenance and latest edit; bot authorship and digest alone do not authenticate current contents. Preserve closed items and their evidence; revalidate mirrors against live comments and dispositions against their sources. An explicit empty is complete only with verified coverage. Enforce the 65,000-byte serialized-comment limit without truncation. |
| Disposition | finding, source snapshot, action, actor, source link, reason or proof, verified revision and time | History is append-only. Preserve original decision links and raw-reason digests; rendered display is not authority. Current status is derived, not supplied by the reviewer. Withdrawal reopens the item or blocks. |
| Evaluation | target, required run and attempt, queue ref and SHA if applicable, snapshot digest, blockers, advice, recovery | Success requires a complete unchanged snapshot and all pre-existing checks. |

## Transitions

- `Review target` eligibility includes the [two-switch condition](contracts/review.md#activation).
  Derive it from repository configuration and live scope, not stored
  requests. Inactive → active requires fresh evaluation; old passes are
  not evidence. Active → inactive stops new structured work, not history.
  Neither transition disposes of a finding. Reconcile open items and
  in-flight attempts before new work; never reuse stale authorization.
- **Outside scope** → existing gate policy. **Eligible** → awaiting current
  review → scheduled → running → published and verified, or blocked pending
  recovery. Missing data is not an empty list. A failed automatic attempt
  requires deliberate recovery, not another dispatch on every sweep.
- A replacement stays pending until the live targets match the reserved
  set and every required check has completed with failure for that
  reservation with no competing success. Lost or changed targets require
  reconciliation, not a smaller set reconstructed on a later sweep.
- A new head invalidates the old pass, unused selection codes and pending
  authorizations. Retain prior open items until specifically disposed.
  A verified dismissal remains historical for that exact item, not a grant
  for a new occurrence. Do not transfer verification to a changed patch.
- A later verified review can supersede an incomplete publication for
  readiness, not erase its known findings. Optional `prior_id` must match
  one previously open required finding on this PR by stable ID, at most
  once per review. Retain its ID and append the new source. Reject unknown,
  closed, foreign or conflicting matches. Without a link, keep the new and
  prior items distinct. Repeated identical input has no side effects.
- At verified publication, persist the full change and closure history and its
  verified source and mirror identities in the reservation record before accepting the
  result. Carry every item forward until a verified fix or authorized
  dismissal. A replacement may supersede expired manifests or failed
  historical publication attempts only when this authenticated record proves
  complete coverage and the replacement reconciles every open item. Missing,
  malformed, incomplete, untrusted, unverified-edit or over-capacity records
  block; never substitute an empty set. When both original receipt and
  authenticated reservation are lost, restore original authenticated evidence
  rather than creating alternative provenance from a human decision.
- **Required** → awaiting triage → fix awaiting verification, or awaiting
  human → verified fixed or dismissed with reason. An explanation,
  escalation, failed publication, thread resolution or label alone never
  closes a finding. If proof is withdrawn or contradicted, block and
  reconcile again. **Advisory** never enters the action queue.
- Preserve ordinary thread obligations. Count the union of open findings
  and outstanding threads, identifying a mirrored pair by the verified
  root. Show one row with all outstanding actions for a pair. A closed
  finding cannot hide a still-open thread, or vice versa.
