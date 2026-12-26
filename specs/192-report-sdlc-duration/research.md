# Evidence choices for #192

## Reading one change

**Decision:** Follow [doctor](../../tooling/repo/doctor.py) for explicit
GitHub.com reads. Use fixed GraphQL queries for connections and revision
blobs, and GET for REST resources. Follow the identity, pagination and
attempt checks in [CI recovery](../../tooling/ci/ci_recovery_github.py)
(`feature`, `pages`, `connection`, `_jobs`), not its write-capable client.
An explicit repository, issue and PR avoid searching by title or branch.
Check the closing issue reference and feature identity, not mentions in prose.

**Why not a local checkout or dashboard?** Neither proves historical PR
state, and a checkout may be shallow or unrelated. Retrieve only the
selected feature's records, pinned to the PR's revisions. Keep no raw cache.

## Stage evidence

**Decision:** Use the [issue and PR timeline](https://docs.github.com/en/rest/issues/timeline)
and revision history, including retained [push events](https://docs.github.com/en/rest/activity/events)
for published heads. Compare the head to its predecessor to identify
publication and recorded gate transitions. A batch push publishes its final
tree, not each intermediate commit separately. Record event IDs and revisions.
If the relevant history has expired, show gaps. Never substitute authored
dates, a ledger day, PR creation or the latest PR edit.

The [gate round key](../../tooling/ci/sdd_gates.py) and
[notification marker](../../tooling/ci/notify.py) help associate timestamped
requests with the question set and subsequent answers. Check the corresponding
SDD record rather than guessing intent from free text. A notification is
evidence of that request, not the time of an earlier artifact publication.
For example, [this round's notification](https://github.com/PerfectThymeTech/agentic-engineering/pull/195#issuecomment-7779434419)
and [complete answer](https://github.com/PerfectThymeTech/agentic-engineering/pull/195#issuecomment-7779906027)
are 16 minutes 25 seconds apart. Label the specific start used.

**Decision:** Match requests, reviews and thread outcomes by identity. Use
the pure `is_triage_reply` rule in [triage sweep](../../tooling/ci/triage_sweep.py).
A [held review trigger](../../docs/setup.md#copilot-code-reviews-and-the-triage-sweep)
is not an executed triage or a zero-duration job.

**Decision:** Reconstruct the last sustained ready period, not the last green
job. Use [queue events](https://docs.github.com/en/graphql/reference/pulls)
and, where accessible, [historical ruleset versions](https://docs.github.com/en/rest/repos/rules),
checks and review history. The [template ruleset](../../tooling/repo/rulesets/main.json)
illustrates required thread resolution and check contexts, but cannot prove
which rules applied. Current thread state, queue entry and merge alone do
not date prior readiness. If history cannot prove it, retain the merge and
report the gap.

## Concurrent activity

**Decision:** Use [jobs per workflow attempt](https://docs.github.com/en/rest/actions/workflow-jobs).
Report job creation to start as observed queue wait, not a diagnosis of
runner contention. Start to completion measures execution. Reject latest-only
job listings and run update times: they lose retries or measure other activity.

**Decision:** Use [repository agent tasks](https://docs.github.com/en/rest/agent-tasks/agent-tasks)
only when visible to the caller. Match the pull artifact ID and repository,
then read session creation and completion, not task lifetime. This preview
requires Agent tasks read access; installation tokens may not work. Do not
seek different credentials or request session events, logs or transcripts.
Branch matches, commits, run lengths and silent periods do not prove sessions.
