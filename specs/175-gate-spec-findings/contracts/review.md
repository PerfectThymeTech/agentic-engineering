# Review and gate contract v1

## Publication

1. For an eligible target, submit one `COMMENT` with the human verdict
   and exactly one visible fenced `sdd-review-v1` JSON object. Use the
   structured list as the full finding list, not a second prose inventory.
   Example payload (the second item has no inline anchor):

   ```json
   {
     "version": 1,
     "verdict": "changes-requested",
     "count": 2,
     "findings": [
       {"id":"F1","severity":"MAJOR","intent":"change","location":"FR-003","rationale":"The index omits open items.","disposition":"open"},
       {"id":"F2","severity":"MAJOR","intent":"change","location":"FR-007","rationale":"The old pass survives a push.","disposition":"open"}
     ]
   }
   ```

   Permit `conformant` only with no required items. Use `BLOCKING`, `MAJOR`
   or `MINOR`; only `MINOR` can be `advice` with disposition `advisory`.
   All `change` items start `open`. Require nonblank location or requirement
   and rationale. Reject duplicate object keys, unknown values, inconsistent
   counts, verdicts, dispositions, truncation or invalid types. Stay within
   the compiled body limit including surrounding text. Never drop overflow.
2. Use unique `F` plus positive integer keys within one submission. Prefix
   each proposed inline mirror with its key. Allow at most 30; omit uncertain
   anchors and put remaining items in the body. Verify corresponding review,
   author, root ID, key and content before pairing. A missing proposed
   mirror is a partial publication: keep the item actionable and require
   recovery. An intentionally body-only item is complete. A conflicting
   mirror is never silently deduplicated.
3. In `safe-outputs.steps`, validate detected output against the authorized
   PR and checkout before processing. Pin the review publisher to the
   workflow bot. After submission, the trusted completion job reads back
   the unique bot review, final gh-aw workflow/run footer, actual commit,
   review ID, body and mirrors. Compare with the validated proposal and
   expected head; reject edits or movement. Never trust agent-supplied
   provenance. Bind the receipt to the default-branch spec workflow run
   and attempt using an immutable Actions artifact with a unique attempt
   name. Include target, request, review ID, canonical SHA-256 of the
   record, verdict, count and mirror map. No raw logs or credentials.
4. Consumers verify the artifact's owning run, trusted repository/workflow
   path, default ref and workflow revision, event, attempt and successful
   publication steps against GitHub, and compare with live review data.
   Bound artifact reads and parse only the expected data file. No execution
   or arbitrary extraction. Paginate all sources; incomplete access, expired
   receipts or legacy data require fresh review, not presumed success.
   Carry forward identifiable open items before superseding prior records.
   Treat untrusted copies as unrelated, not blockers or approval.

## Scheduling and refresh

- Scope by `AGENTIC_WORKFLOWS == 'on'`, live same-repository, non-draft,
  non-exempt feature, bug or assessment. For this scope route ready,
  re-review and triage requests through the same default-branch coordinator
  as pushes. Keep the original manual and excluded paths. Trigger from
  existing sweep activity and explicitly signal from bot finish jobs;
  scheduled reconciliation covers missed events. Preserve an eligible
  unblocked write actor in `aw_context`; missing authority means recovery.
- Under the per-PR sweep serialization, reread the head, eligibility,
  current review, active attempts and previous requests. Reserve the
  automatic request keyed to repository, PR and full SHA in a bot-owned
  scheduling record before dispatch; an explicit retry uses a new request
  ID. This is deduplication state only, never evidence of conformance.
  A lost dispatch response requires lookup or manual recovery, not a
  second paid run. Pre-activation must match the live reservation and
  target before inference. Coalesce superseded requests; never publish
  against a floating checkout different from the requested head.
- Gate missing, running, failed, malformed or outstanding evidence from
  the first eligible check. For a replacement on a previously green head,
  persist the pending request first. Rerun the actual latest applicable
  `sdd-gates.yml` PR check, including a prior success, and any affected
  active queue check. Require confirmation that the relevant result no
  longer permits merge **before admitting the review**. Never treat
  `workflow_dispatch`, a label or the rerun API response as that confirmation.
- On publication, failure, changed review or disposition, explicitly
  request reconciliation from reviewer/triage finish and use the sweep as
  fallback. Compare the input digest with the last evaluation for each
  target. Wait for active attempts with a bounded deadline, then rerun
  only stale matching checks. Do not loop on unchanged blockers. Recheck
  live PR, attempt and digest immediately before a successful return.
  Isolate concurrency by check target so stale work cannot cancel a new head.
- For `merge_group`, verify the queue ref and active entry against the
  live PR head and queued revision. Evaluate the PR's own paths and review
  using that head; keep the queued ledger and separate approval history.
  Preserve the queue's per-entry required checks. Do not equate a synthetic
  SHA to the PR or use it to start reviews. Ambiguous membership blocks.
- If a matching check is missing, reruns are unavailable or the transition
  cannot be observed, stop publication and report the specific limitation.
  Request a fresh PR event (new commit if needed) or a maintainer-managed
  queue rebuild. A warning is **not** proof that an old green was revoked.
  Do not enable rollout without demonstrating the required transitions.

## Decisions and output

- Assign `R<review-id>F<n>` on first publication, retaining that ID on
  verified explicit carry-forward. Extend #154's existing selector to
  accept these IDs alongside `E<root-id>`. Keep the latter for existing
  threads; a mirrored finding maps to one index entry and one action.
  Include both source identities in the snapshot; never synthesize a
  GitHub thread. Revalidate the whole mixed selection before any write.
- Triage handles clear, allowed fixes first. Escalate ambiguity, protected
  changes, assessment verdict/evidence changes and the autonomous limit.
  Existing `triage: apply`, `resolve` and `reject … -- <reason>` commands,
  selection limits, latest eligible reply, blocklist, single-use code and
  original unedited human comment checks apply. Neither autonomous reject
  nor unreasoned dismissal is valid for a required spec finding.
- Mirror outcomes on the thread when present. For body-only findings use
  a keyed audit line in the trusted triage round summary linking the review,
  ID, source decision and reason or landed commit and relevant passing
  head/matching-patch evidence. Verify actual publication, bot identity,
  final workflow footer and source evidence before credit. Keep the index
  a view, not authority. Reconcile partial writes per ID without replaying
  completed work; leave unverified fixes open with an original-branch handoff.
- Start the check with blocker count and reviewed/current revisions, then
  one row per blocker: ID, next actor, action, source and index link.
  Separate advice. For absent index, tell maintainers how to refresh triage;
  for failed, legacy or inconsistent reviews, explain `sdd:re-review` and
  how to confirm a fresh publication. Escape untrusted Markdown, mentions
  and workflow commands. No partial result may certify success.
