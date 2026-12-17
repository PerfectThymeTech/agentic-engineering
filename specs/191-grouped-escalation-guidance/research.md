# Research: Which choices can a notice safely offer?

## Use the current view, not a matching heading

**Decision:** For an escalation that is due, read the PR, paginated threads
and timeline with the existing sweep helpers. Rebuild `decision_view` over
**all** threads after `with_group_history`. Only then intersect selectable
entries with the notified thread IDs.

**Rationale:** `triage_decisions.View` binds the code to the revision, branch
and all entries. `triage_sweep.decision_view` distinguishes handoffs,
pending actions and pending resolutions. A resolved thread can still need
input. `review_thread_counts` supplies notification IDs, not selectable IDs.

**Alternatives:** Parsing Markdown or checking just the head misses changed
context. Passing an earlier count-step snapshot alone misses later claims
and adds a transport for review data.

## A response is not a reusable choice

**Decision:** Require the published, visible, unclaimed index to match the
complete current rendering. Share the sweep's check for a later authorized
top-level `triage:` attempt. If one exists, defer to inline guidance until
the sweep processes it or publishes a fresh choice.

**Rationale:** `triage_sweep.grouped_decision` either claims a valid response
or rotates an invalidated choice. `View.choose` returning no winner alone
cannot distinguish no response from a tie or invalid command. A refreshed
index with a new usable code can offer choices again.

**Alternatives:** Calling `grouped_decision` even as a probe can rotate,
publish or claim. Trusting `selectable` alone ignores outstanding claims.
Neither belongs in a notification.

## Keep the existing notification boundary

**Decision:** Enrich `notify.cmd_waiting` only after `something_new` and
recipient selection. Use the same blocked-user variable and cached write
checks as the sweep. Retain safe root details independently of the index.

**Rationale:** `sdd-gates.yml` already supplies thread IDs but currently
passes `BLOCKED_USERS` to counting, not notification. `fetch_threads`
already returns the original author and numeric root ID. No new query
fields, credentials, permissions or dependencies are necessary.

**Alternatives:** Recounting to change who is notified would change policy.
Polling for publication delays the notice. Copying review prose or the
live code creates stale instructions and risks unintended mentions.
