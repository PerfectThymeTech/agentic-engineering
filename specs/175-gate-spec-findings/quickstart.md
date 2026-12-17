# Verification and rollout

From repository root on Linux with Python 3, Bash, `jq`, Git and the CI
tool versions in `.github/workflows/ci.yml`. Offline tests use synthetic
GitHub responses, no credentials or paid dispatch. Steps 1–4 exercise
active mode with both variables set to literal `on` in fixtures only.

1. Start implementation with `python3 -m unittest -v tooling.tests.test_spec_findings`.
   Before the fix, show that the existing gate still allows the replay
   (not an import error). Afterwards require blockers **2 → 2 → 1 → 0**
   across publication, replay with a mirror, and two valid dispositions.
   Assert the required result and instructions at every step.
2. Run `python3 -m unittest -v tooling.tests.test_gates tooling.tests.test_triage_decisions tooling.tests.test_sweep_replay tooling.tests.test_spec_findings`.
   Cover [the contract](contracts/review.md) with fake clock and API data:
   delayed successes, bot silence, repeated pushes, partial output,
   advisory-only, legacy, forged or wrong-head reviews, invalid or repeated
   `prior_id` links, missing, mismatched or replayed manifests, invalid mixed
   commands, verified fixes, dismissal and queue evaluation. Assert one
   paid request per eligible head and none on exclusions or duplicate events.
3. Compile changed Markdown with the CI-pinned `gh aw compile`, commit
   generated locks alongside sources and verify `gh aw compile --validate --no-check-update`
   leaves them unchanged. Run `python3 tooling/ci/check_action_pins.py`,
   `python3 -m unittest discover -s tooling/tests -v` and the remaining
   harness lint commands from CI (including actionlint on non-lock YAML).
4. **T013 and convergence:** Use the [format fixtures](research.md#regression-evidence)
   in the offline suites above. Verify the #187 queue shape with distinct
   head, parent and queue SHA, and the #190 publisher suffix with a valid
   synthetic record. Reject unrelated suffixes and mismatched provenance.
   Replay a replacement across sweeps: losing both queue entry and ref
   before failure must not allow PR-only dispatch. Check changed targets,
   missing, stale and competing results, then exactly one mock dispatch
   after all matching failures. Replay step 1 through the gate, including
   silent publication. Check that a missing trusted reader fails closed.
   Record replay results and normal hosted CI run, attempt, revision and
   conclusions in ledger history or the PR. Require green CI and no drift.
   **Live GitHub enforcement: not verified.** No separate live PR, queue
   exercise, enqueue, merge or settings change is part of this verification.

## Installation regression (Phase 7)

After renewed approval, **first** run the new cases with step 2's command
against the pre-fix branch. Reproduce the unintended reader requirement,
not a fixture error. Use the [d9373d3 baseline](research.md#default-branch-bootstrap)
for expected results and a local Git fixture with no default-branch reader
and a different gate definition. Do not depend on network or Git history
in shallow CI. Exercise the actual workflow steps and CLI, not only YAML text.

- For a ready PR and its merge group, compare clean, incomplete-ledger,
  unresolved, escalated and locked cases across the [mode matrix](contracts/review.md#activation).
  Unset and `off` with automation on must match the baseline, including
  notices, reviews and ordinary triage, with no structured work. Include
  invalid values, automation off with opt-in on, and scope exclusions.
- With both on, reject that same baseline, a PR-only reader, stale or
  incompatible components, failed attempts and missing evidence. With a
  matching trusted installation repeat steps 1–4, including all three
  regressions. Check mode changes with outstanding findings and stale
  dispatches. Verify generated locks and normal hosted CI on the revision
  under test. Record results in ledger history or the PR. Live GitHub
  enforcement remains **not verified**.

## Separate maintainer rollout

5. [Install inactive, then activate separately](../../docs/setup.md#upgrading-required-spec-reviews)
   only after merge. Follow the refresh, evidence, recovery and rollback
   steps there. A dispatch, label or draft check is not proof. No live
   PR or queue exercise is required for implementation or convergence.

## Review-history retention regression (Phase 8)

Before implementing the revised history design, add the cases to
`tooling.tests.test_spec_findings` and `tooling.tests.test_sweep_replay`.
Use `python3 -m unittest -v tooling.tests.test_spec_findings tooling.tests.test_sweep_replay`
to verify that artifact loss between reservations preserves every known open
finding. When the reservation record is unavailable, first restore the
complete set from verifiable publication history. If that cannot establish
completeness, reject a clean replacement until an authorized human explicitly
requests reconciliation through attributed #154 triage, the trusted
coordinator independently verifies the complete evidence and persists and
reads back both its attestation and the reservation. Unauthorized, unattributed or partial
reconciliation remains blocked, as do missing, incomplete, untrusted or
over-capacity records that cannot be recovered. Expired manifests and failed
or partial earlier publications may be superseded only after complete
authenticated coverage is restored. The new verified review must not drop an
unresolved item.
This is offline evidence only; live GitHub enforcement remains **not
verified**.

## Recovery when reservation history is unavailable

1. Restore the complete outstanding finding set from verifiable publication
   evidence first. Check that the trusted coordinator persisted the complete
   set in the bot-owned reservation before dispatching a fresh review.
2. If that evidence cannot establish completeness, an authorized maintainer
   may request reconciliation through the existing attributed #154 triage
   process. The trusted coordinator independently verifies the complete
   inventory, source reviews and workflow attempts, finding contents and
   subsequent dispositions using the
   [recovery contract](contracts/review.md#recovery-without-a-receipt-and-reservation).
   Confirm it persisted and verified both its immutable attestation and the
   reservation before a fresh review can replace unavailable history.
3. If any finding is unaccounted for, the record is malformed or too large,
   or persistence cannot be verified, keep the gate blocked and provide
   recovery instructions. A clean review, missing metadata, or a new request
   alone is never evidence that the outstanding set is empty.

Expired manifests and failed or partial earlier publications may be
superseded only when the authenticated record proves complete coverage and
the replacement carries every unresolved item forward or verifies its
disposition. Live GitHub enforcement remains **not verified**; this procedure
does not authorize activation, settings changes, a live queue exercise, or
merge.

## Receipt-loss design cases

These are design-level expected outcomes, not evidence that the path is
implemented or that the required GitHub evidence exists in a live repository.
T023 turns them into offline regression tests after approval.

| Surviving evidence | Expected result |
| --- | --- |
| Receipt and reservation absent; complete authenticated coverage, original review and run association, finding content and all dispositions independently verified; valid #154 request | Persist and read back attestation and complete record, then permit re-review; each still-open finding remains a blocker. |
| Manifest and live review agree, but publication association or inventory coverage is missing | Block; neither matching content nor an unedited bot review establishes completeness. |
| A deleted review, expired artifact, missing page, conflicting source, altered review, or unauthenticated checkpoint leaves a gap | Block; a fresh clean review or maintainer assertion cannot fill the gap. |
| A previously dismissed finding's decision or audit is withdrawn or unverifiable | Reopen that finding or block; do not silently discard its history. |
| Wrong workflow, run, attempt, source revision, finding ID or mirror; stale or unauthorized #154 request | Block without persisting an accepted record or dispatching a review. |
| Coordinator attestation upload or read-back fails, record exceeds the limit, or the head or decision changes | Block and retry reconciliation against a fresh snapshot; no partial state authorizes dispatch. |
