# Review and gate contract v1

## Activation

Use the exact raw Actions variable values in step environments, not
case-insensitive expression comparisons, labels, filenames, dispatch
inputs or PR content. Missing, empty, mixed-case and padded values are
not literal `on`. Do not change the automation switch's existing jobs.

| `AGENTIC_WORKFLOWS` | `SDD_SPEC_FINDINGS` | Behavior |
| --- | --- | --- |
| Not `on` | Any | No structured enforcement; preserve existing automation and manual review policy. |
| `on` | Not `on` | Native independent reviews and thread triage, no structured work. |
| `on` | `on` | Apply the rest of v1 to eligible targets only; preserve all exclusions. |

- **Inactive:** Use the pre-install PR and merge-group harness selection,
  ledger, approval history, thread counts, locks, status and notices.
  No structured import, trusted reader download, definition comparison,
  snapshot, stamp, evaluation artifact, reservation or finding dispatch.
  Retain same-repo and actor checks, native ready/label and triage
  re-review triggers, same-head duplicate suppression, Copilot requests,
  inline `COMMENT` review, labels and direct default-ref triage handoff.
  Keep the ordinary sweep, #154 thread guards, replies, reruns and notices.
  Refuse structured-only inputs in this mode rather than translating
  them to native requests. Do not erase prior evidence or interpret a
  mixed decision as a thread-only command.
- **Active:** Pass both values to gate collection and evaluation, both
  sweep steps, reviewer and triage guards, publication and finish jobs.
  Bind prompts and writes to the validated route, not just nonempty inputs.
  Check the trusted default revision for compatible v1 gate, reader,
  sweep, publisher and triage support (including both locks) before
  accepting evidence or dispatching. Pin these reads to one current
  default-branch commit. Check explicit opt-in protocol support in
  helpers and workflow definitions, not file existence alone; verify
  source/lock agreement in CI. Require matching gate definitions on
  checked revisions and recheck the trusted revision before success or
  admission, as well as live target and attempt checks.
  Missing or mismatched support, lookup failure or conflicting route
  blocks with recovery; never retry using PR code or the inactive path.
  Preserve ordinary thread work and both independent reviewers.
- **Cutover:** Configuration is not a live cancellation signal. Follow the
  [operator procedure](../../../docs/setup.md#upgrading-required-spec-reviews)
  to drain old runs and obtain fresh checks. No history deletion, implicit
  disposition or reuse of a prior-mode pass.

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

   For a repeated change, include the original stable ID alongside the new
   local key, e.g. `"id":"F2","prior_id":"R123F1"`. Validate `prior_id` both
   before publication and on read-back against the verified open history
   of this repository and PR. Require a one-to-one match to the same
   required change; reject unknown, foreign, closed, duplicate or conflicting
   links. Never infer a link from text or local key. Without `prior_id` a
   new occurrence gets a new ID; omitted open items remain outstanding.
   Replay a verified publication by its original identity, not as a new
   occurrence. Never carry a dismissal to another occurrence.
2. Use unique `F` plus positive integer keys within one submission. Prefix
   each proposed inline mirror with its key. Allow at most 30; omit uncertain
   anchors and put remaining items in the body. Verify corresponding review,
   author, root ID, key and content before pairing. A missing proposed
   mirror is a partial publication: keep the item actionable and require
   recovery. An intentionally body-only item is complete. A conflicting
   mirror is never silently deduplicated.
3. In `safe-outputs.steps`, validate detected output against the authorized
   PR, reservation and checkout before processing. The trusted validator
   must first upload an immutable manifest unique to this run and attempt.
   Include the target, reservation ID, run ID and attempt, canonical record
   SHA-256, count and proposed mirror keys with SHA-256 digests of their
   content and anchors. Use the same canonical JSON encoding at both ends
   (UTF-8, sorted object keys, no insignificant whitespace, array order
   preserved). Include `prior_id` when present. Store no raw agent output.
   Pin the review publisher to the workflow bot.
4. After submission, `start_triage` verifies the manifest's trusted producer,
   successful upload step, owning workflow run and attempt, live reservation
   and target. Read back the unique bot review, final gh-aw workflow/run
   footer, actual commit, review ID, body and mirrors. Allow the pinned
   publisher's single terminal `[gh-aw-workflow-call-id]: # "…"` reference
   only for the exact encoded trusted `owner/repo/sdd-spec-review` identity.
   Preserve existing attempt checks, including when execution metadata is
   absent. Reject duplicate, foreign, malformed or extra trailing content.
   The reference never authenticates a review. Verify the expected
   head and compare the record digest, count and exact mirror set and digests
   to the manifest. Missing, ambiguous, replayed or mismatched manifests,
   edits or head movement mean no receipt. Never trust agent-supplied
   provenance. Bind the separate receipt to the default-branch spec workflow run
   and attempt using an immutable Actions artifact with a unique attempt
   name. Include target, request, review ID, canonical SHA-256 of the
   record, verdict, count and mirror map. No raw logs or credentials.
   Before accepting the publication, the serialized coordinator must persist
   the complete outstanding change findings in the active bot-owned
   reservation record. Carry forward every still-open item from the previous
   complete record, apply only verified dispositions, then add findings from
   this verified publication. Retain each stable finding ID, source review
   and item identity, source target and request, severity, intent, location
   or requirement, rationale and canonical item digest. Bind the record to
   the repository and PR, its predecessor record, and the verified receipt
   or independently verified recovery provenance below for each finding;
   bind new findings to the current reviewed target and
   request. Include an explicit completeness marker, item count and canonical
   digest. An empty set is an explicit complete record with count zero. On
   every read, verify the single reservation comment's bot/App authorship,
   marker, repository, PR, predecessor, target and request, schema, count,
   digest and provenance links. The digest checks integrity, not provenance by
   itself. Keep the serialized comment within the existing 65,000-byte
   limit; on overflow, never truncate or accept the publication, and block
   with recovery instructions.
5. Consumers verify the artifact's owning run, trusted repository/workflow
   path, default ref and workflow revision, event, attempt and successful
   publication steps against GitHub, and compare with live review data.
   Bound artifact reads and parse only the expected data file. No execution
   or arbitrary extraction. Paginate all sources. Separate current publication
   readiness from historical artifact availability: a verified current
   replacement may supersede an expired manifest or failed earlier
   publication only when the authenticated reservation record proves
   complete coverage of every outstanding change finding and the replacement
   carries each item forward or verifies its disposition. A failed or partial
   attempt cannot erase findings or establish completeness. If the record is
   absent, malformed, incomplete, untrusted, over capacity, or fails to cover
   a known item, block and give actionable reconciliation instructions; never
   interpret missing evidence as an empty set. When no complete authenticated
   reservation record is available, first attempt to restore the complete
   outstanding set from verifiable publication history. If that cannot
   establish completeness, remain blocked until an authorized human explicitly
   reconciles the complete set through the existing #154 attributed triage
   process and the coordinator independently verifies the evidence below.
   A fresh-review request or a clean review alone is not reconciliation.
   If the full set cannot be established, remain blocked with recovery
   instructions. Treat untrusted copies as unrelated, not blockers or approval.

### Recovery without a receipt and reservation

This path applies only after complete restoration from verified publication
history fails. A #154 decision is a request to reconcile, not proof of
completeness or a dismissal. Bind its original, unedited, explicit selection
to the current repository, PR, head and evidence snapshot; revalidate its
author's current write access, blocklist status, single-use code and source
before persistence. Reject stale, blanket, edited, replayed or unauthorized
requests.

The trusted default-branch coordinator independently verifies all of the
following from surviving GitHub evidence, not from the decision's assertion:

1. Establish a complete, bounded inventory of all relevant publication
   attempts, reviews, and subsequent disposition attempts for this PR through
   the recovery snapshot. Paginate every source. An authenticated surviving
   checkpoint must establish the start and coverage of the inventory, including
   deleted or unavailable entries; a current list alone cannot prove that
   nothing was deleted. Missing pages, inaccessible history or unexplained
   gaps block. A checkpoint is acceptable only if its trusted producer,
   repository, PR, covered interval and unaltered contents are independently
   verifiable, not merely because it has a bot author or a digest.
2. For every publication, verify the original GitHub review ID, repository,
   PR, reviewed full SHA, source branch and request against the live review
   and surviving trusted evidence. Verify the default-branch publishing
   workflow identity and revision, run ID and attempt, its expected event,
   successful validation and publication steps, and the association of that
   exact run and attempt with that exact review. A copied footer, matching
   timestamp or author name is not that association.
3. Verify the complete canonical finding list, count, stable IDs, source
   keys, severity, intent, location or requirement, rationale, carry-forward
   links and any inline mirror identities against the original unedited
   review and a surviving immutable run-attempt manifest or equivalent
   independently authenticated publication evidence. Verify that evidence's
   owning trusted run and attempt through GitHub. Compare the canonical
   content, not only a human-supplied digest. Conflicting, edited, ambiguous
   or missing source content blocks; do not infer identity from text alone.
4. Replay every subsequent publication and disposition in the established
   order. For each fix verify its landed commit and relevant passing
   head/matching-patch checks; for each dismissal verify the original
   unedited #154 decision, eligible human, reason and trusted published
   audit bound to that finding and snapshot. Preserve the evidence and
   history even for closed items. If proof is withdrawn, missing or
   contradictory, reopen the item or block; never treat it as closed.

A surviving GitHub artifact is usable only after verifying its owning
repository, trusted workflow revision, run, attempt and successful producing
steps. GitHub lists, logs, manifests or checkpoints that cannot prove their
own coverage or a run-to-review association are insufficient, even in
combination with an editable bot comment, an unkeyed digest, a maintainer
assertion or a fresh clean review. These sources can expire or be deleted;
the design does not assume that a suitable checkpoint or association exists.
When they cannot establish the complete set, remain blocked.

Under the existing per-PR serialization, bind the reconciled inventory,
source and disposition evidence, decision, full coverage boundary and
derived outstanding set to the current target. Persist an immutable
coordinator-produced recovery attestation as an Actions artifact and the
bounded reservation record, then read both back and verify the attestation's
trusted producer, run and attempt and all bindings before admitting a fresh
review. Store stable source references and digests, not credentials or raw
logs. Recheck the live head, decision and evidence before acceptance and on
subsequent reads; a mutable reservation and its digest cannot authenticate
themselves. Failure, overflow, concurrent change or unavailable attestation
blocks without dispatch. This path does not add permissions or activate
enforcement.

## Scheduling and refresh

- Scope by [active mode](#activation), live same-repository, non-draft,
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
  persist the pending request first, including the required PR target and
  each active queue target (entry ID, ref and queue SHA). Retain this set
  across retries of the same reservation and coordinator restarts. Never
  infer a PR-only reservation from missing data. On any added, lost or
  changed target during polling or final admission, stop for reconciliation
  rather than shrinking or rewriting the reservation. Rerun the actual latest applicable
  `sdd-gates.yml` PR check and each affected active queue check. While the
  reservation is pending, each gate must fail and identify the reservation
  and target in its evaluation. **Before starting a replacement review**,
  match each new run attempt to the current required `SDD gates` check for
  that PR head or queue ref and SHA. Verify a completed `failure` caused
  by this reservation on every target and no competing effective success.
  Recheck the live target set and reservation at admission. A queued or
  running rerun, unrelated failure, stale attempt, label, dispatch or API
  acknowledgement is not proof. On ambiguity or timeout, stop and request
  a fresh PR event or maintainer-managed queue rebuild.
- On publication, failure, changed review or disposition, explicitly
  request reconciliation from reviewer/triage finish and use the sweep as
  fallback. Compare the input digest with the last evaluation for each
  target. Wait for active attempts with a bounded deadline, then rerun
  only stale matching checks. Do not loop on unchanged blockers. Recheck
  live PR, attempt and digest immediately before a successful return.
  Isolate concurrency by check target so stale work cannot cancel a new head.
- For `merge_group`, verify the active entry's ID, PR number and live PR
  head. Require one exact `gh-readonly-queue/<base>/pr-<number>-<40 hex>`
  ref; its suffix is not proof of the PR head or current base. Bind the ref
  object to the entry's queue commit and match the event/run ref and SHA.
  Evaluate the PR's own paths and review
  using that head; keep the queued ledger and separate approval history.
  Preserve the queue's per-entry required checks. Do not equate a synthetic
  SHA to the PR or use it to start reviews. Ambiguous membership blocks.
- If a matching check is missing, reruns are unavailable or the transition
  cannot be observed, stop publication and report the specific limitation.
  Request a fresh PR event (new commit if needed) or a maintainer-managed
  queue rebuild. A warning is **not** proof that an old green was revoked.
  Do not resume merges without demonstrating the required transitions.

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
