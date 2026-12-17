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
unavailable. Offline scheduling tests and ordinary CI cannot prove GitHub's
merge-box timing. Verify it separately before rollout, not as a condition
for implementing or converging this branch.

## Regression evidence

These are format fixtures and offline observations at `857e71f`, not proof
of live enforcement:

- [PR #187, queue run 49839383725](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49839383725)
  ran on `gh-readonly-queue/main/pr-187-5bd9a4ff2000ecc21c43d5ffb35f31d4c5676bba`.
  `git show -s --format='%H %P' c89e01e` identifies that suffix as the
  parent of `c89e01ed00810c512c81654e2fb883a2a914745d`. The PR head was
  `2b43e02b46ec6ec837470bd5b58012181fd2ff56`. With a matching simulated
  entry, `queue_target` rejected membership because it built the ref from
  the PR head. Neither that head nor today's base identifies the suffix.
- [PR #190, review 6376211948](https://github.com/PerfectThymeTech/agentic-engineering/pull/190#pullrequestreview-6376211948)
  ends after the workflow footer with
  `[gh-aw-workflow-call-id]: # "PerfectThymeTech%2Fagentic-engineering%2Fsdd-spec-review"`.
  Appending the equivalent reference for the fixture repository to a valid
  synthetic publication prevented a receipt for review 81: “Expected one
  matching bot publication”. Use only the publisher format, not the legacy
  review as structured evidence.
- In the offline `CoordinatorTest` fixture, the first sweep requested
  reruns of PR run 70 and queue run 71. After removing the queue and confirming
  only 70, the next sweep made one mock dispatch. Comparing two recent
  observations misses a target lost before both; retain the original set.

## Default-branch bootstrap

At `d9373d3`, `main` has no `tooling/ci/spec_findings.py`. At `777ba5e` the eligible
path in `.github/workflows/sdd-gates.yml` extracts `tooling/ci` from the
default branch and stops before evaluation without that reader, even if
the general harness uses PR scripts. `trusted_gate_definitions` in
`tooling/ci/triage_sweep.py` also requires matching gate workflow blobs
on the trusted revision and checked targets. Installing only the reader,
relabeling or rerunning this PR cannot solve both conditions.

**Revised decision:** [Install before opting in](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7789738983).
This replaces the separate staging prerequisite for the installation PR,
not the trust checks for active enforcement. Use a second repository variable
like the existing `SDD_AUTO_FIX_CI` opt-in. Don't set it in the automation
installer. Compare raw values exactly: Actions expression equality alone
is case-insensitive.

**Baseline:** At [d9373d3](https://github.com/PerfectThymeTech/agentic-engineering/commit/d9373d3a5af34b372040df8ca6064549be3fea95),
`sdd-gates.yml` selects the ordinary harness, counts review threads and
evaluates the ledger for PRs and merge groups. `sdd-spec-review.md` accepts
ready and label events, skips an already reviewed head, requests code
review and hands off inline comments to triage. `sdd-review-triage.md`
validates decisions without the new reader and can restart spec review.
The sweep handles missed Copilot events independently of spec scheduling.

**Rejected:** Gating only the reader still suppresses native reviews and
breaks ordinary triage helper downloads. Skipping the entire sweep would
strand Copilot threads. Inferring mode from missing files, a PR-provided
validator or an exemption would let a broken installation pass. A variable
change is not a PR event and cannot retroactively replace an old green run;
drain existing work and refresh branches and checks at cutover.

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

## Persisted finding history and replacement reviews

**Decision:** In response to the linked maintainer decisions on
[preserving open findings](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#discussion_r4960161489)
and [recovering after failed historical attempts](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#discussion_r4960161511),
persist a complete, authenticated snapshot of outstanding change findings
in the bounded bot-owned reservation record when publication is verified.
Carry that record across reservations. A fresh verified review may supersede
expired manifests or failed earlier publication jobs only when the record
proves complete coverage and the new review preserves or verifies the
disposition of every open item. Missing, incomplete, untrusted or
over-capacity state blocks with reconciliation instructions.

**Why:** Review artifacts can expire or a publication job can fail after
the latest known findings were recorded. Blocking every failed historical
attempt prevents a valid replacement from restoring readiness, while
skipping unavailable history can silently drop open findings. Persisting the
verified outstanding set separates history retention from current
publication readiness without treating absence as an empty set.

**Rejected:** Discarding missing historical artifacts loses unresolved
findings. Treating missing reservation state as empty violates FR-007.
Keeping every expired or failed artifact permanently blocking prevents
recovery even when a complete authenticated record and verified replacement
are available. An unbounded record or truncating on overflow would make
coverage unverifiable; use the existing bounded reservation-comment size
and fail closed instead.

**Earlier recovery answer:** In response to [Q1:C](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7802558265),
first restore the complete outstanding set from verifiable publication
history. If that cannot establish completeness, only an authorized human's
explicit, attributed reconciliation of the complete known set through #154
triage may seed recovery. The trusted coordinator persists and verifies the
complete reconciled record before a fresh review; otherwise the gate remains
blocked with recovery instructions. A fresh review alone cannot establish
completeness. The later pass-7 answer below narrows this proposal for loss
of both original receipt and authenticated reservation.

**Receipt-loss provenance:** The earlier [Q1:A](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7807383454)
proposed independent verification of a complete inventory and each source,
publication attempt and later disposition. The
[contract](contracts/review.md#recovery-without-a-receipt-and-reservation)
required a trusted coverage boundary and a run-to-review association; neither
could be inferred from a live list or footer. A surviving immutable manifest can
verify content but cannot alone prove publication or completeness. GitHub
artifacts can expire or be deleted, so some histories will remain blocked;
see [GitHub's artifact retention documentation](https://docs.github.com/actions/managing-workflow-runs-and-deployments/managing-workflow-runs/removing-workflow-artifacts).
The [pass-7 Q1:B decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7808931809)
supersedes Q1:A only for loss of both original receipt and authenticated
reservation: remain blocked until original authenticated evidence is restored,
and defer a new alternative provenance mechanism. Preserve verified recovery
when sufficient trusted evidence survives. Reject a fresh clean review, a
human assertion, an editable bot comment or an unkeyed digest as alternative
proof. The same decision requires latest-edit authentication, retained
mirror and closure evidence, and one pinned-publisher-compatible renderer.

**Pass-8 boundary:** The [Q1:B and Q2:A decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7809947968)
keeps the loss-of-evidence rule fail closed. A reservation edit is trusted only
when existing authenticated evidence independently verifies the exact current
record and its repository, PR, revision, request, run and attempt binding;
bot authorship, editor metadata or a recomputable digest is not attestation.
If one of these requirements cannot be proved, restore original authenticated
evidence or remain blocked. Legacy fresh-review recovery is permitted only
when evidence identifies the pre-structured workflow revision and publication
and proves that no later structured history or open finding is discarded.
All uncertainty, including missing records, age and an empty listing, blocks.

**Pass-10 decision:** [Q1:B](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7815565199)
supersedes the pass-8 legacy fresh-review path. An irreconcilable legacy
review remains blocked until original authenticated evidence is restored.
A fresh review, bot identity, timestamp or complete-looking listing cannot
replace missing history; do not assume evidence exists or invent a verifier.
Preserve known findings and receipt-backed recovery when sufficient
authenticated evidence survives.

**Generated and caller provenance:** The reconciled source must compile to
both review-triage and spec-review lock files with no merge markers or
generated drift. The pinned publisher's exact terminal caller marker is
`[gh-aw-workflow-call-id]: # "<percent-encoded-owner/repo/sdd-spec-review>"`.
Summary parsing must retain workflow-run and attempt validation while
accepting this exact marker format; foreign, extra, malformed, truncated or
altered caller identity remains rejected.
