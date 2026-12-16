# Design decisions for #175

## Publication and attribution

**Decision:** Use the supported `COMMENT` review body for a visible, versioned
finding list and a deterministic publication receipt for its GitHub identity.
After detection, persist the validated proposal's digests in an immutable
run-attempt manifest before processing safe outputs. The completion job
cannot rely on another job's local file or detect omissions from read-back
alone. Compare the actual publication with the manifest. Keep the
receipt on the trusted run, not in the contributor's branch.

**Why:** `.github/workflows/sdd-spec-review.md` permits one submission and
30 inline comments. The compiled `submit_pull_request_review` schema accepts
a sanitized body, not arbitrary finding fields. The numeric review ID exists
only after submission. The guard in `sdd-review-triage.md` demonstrates
`safe-outputs.steps` with `steps.setup-agent-output-env.outputs.GH_AW_AGENT_OUTPUT`.
Use the same boundary, never agent post-steps. Test with actual compiled
output and a read-back sample before enabling enforcement.

**Rejected:** `REQUEST_CHANGES` is refused in repositories with review limits.
A footer or bot name alone can be copied; a label has neither revision nor
finding identity. Agent-written hidden comments may be stripped. Requiring
an inline comment for every change fails for unchanged lines and overflow.

## Scheduling and required checks

**Decision:** Use the existing per-PR serialized sweep as coordinator and
the existing spec workflow on the trusted default branch as publisher.
Use full reruns of the matching required runs for state changes. Require
completed failure for the pending reservation on the current required PR
and active queue checks, with no competing success, **before** starting
a replacement review. An accepted or in-progress rerun cannot prove that
GitHub stopped counting the previous success.

**Why:** `sdd-gates.yml` has Actions read, not write. The sweep already has
Actions write, a default-branch checkout and per-PR serialization. It sees
gate completions and can recover missed signals. `triage_sweep.refresh_gates`
prefers failed or cancelled runs; that selection alone cannot invalidate an
earlier success. The [rerun endpoint](https://docs.github.com/en/rest/actions/workflow-runs#re-run-a-workflow)
accepts a run ID, not a fresh SHA. Recheck the live association and attempt.
`docs/setup.md` describes squash queue builds with independent required checks.

**Rejected:** A standalone dispatch is not the PR check (`docs/process.md`,
“After each round”). Waiting only for a review event misses bot publications;
adding a paid `synchronize` trigger alone duplicates existing requests and
misses suppressed events. `pull_request_target`, a new required check and
new token permissions are not options. Reruns are asynchronous and may be
unavailable. Confirm actual merge-box behavior on a controlled branch;
offline scheduling tests alone cannot prove GitHub's transition timing.

## Decisions with no thread

**Decision:** Extend #154's `triage_decisions.View` with a finding source as
an alternative to a thread. Keep the single index and snapshot code. Use
the existing triage round summary to record a linked outcome where there
is no thread, leaving thread replies mandatory where there is one.

**Why:** `triage_sweep.decision_view`, `validate_group` and
`triage_decisions.check_outputs` already bind selections to live authority,
context and publication. Keep those checks and the verification-only
`resolve` path. In `docs/assessment.md` the accepted verdict and its
supporting evidence are human decisions, not autonomous fixes.

**Rejected:** Fabricated threads misdirect replies and closure. A second
command grammar, bot rejection or a mutable index as the only record would
lose attribution. Treating a later clean review as a fix would discard
unresolved findings without evidence.
