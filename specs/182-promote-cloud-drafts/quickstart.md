# Validate the cloud handoff

## Offline implementation checks

From the repository root on Python 3, use synthetic GitHub responses only.
The readiness module below is **planned**, not present in the design PR yet.
Use the existing `unittest` runner; do not set credentials or call live writes.

```sh
python3 -m unittest tooling.tests.test_readiness -v
python3 -m unittest tooling.tests.test_pr_state tooling.tests.test_gates.NotifyTest tooling.tests.test_sweep_replay -v
python3 tooling/ci/check_action_pins.py
```

| Replay | Expected observation |
| --- | --- |
| Copilot and write-author variants; session or checks finish last | One ready write, no routine click, no pre-ready review requirement |
| Duplicate wakes, two serialized writers, already ready, response lost after success | At most one transition and one notice; reconcile actual state |
| Label added, removed, unauthorized removal, human conversion plus push | Only verified label removal releases a temporary hold; human return persists |
| Head, policy, role, approval, author activity or check attempt changes before write | Zero stale writes; changed head during write never reported verified |
| Fork, wrong author/branch, manual policy, denied access, missing pages, forged markers | No promotion; reason, revision, actor and safe manual next step or check summary |
| No-push readiness, each missing start, skipped or queued jobs, later evidence | Three separate statuses; suppression immediate, 299 seconds pending, 300 or next later recheck actionable; late evidence clears only its item |
| Local, assessment, closed or queue events | No new behavior, permissions, approvals or merge actions |

For final verification follow `.github/workflows/ci.yml` Harness checks:
`python3 -m unittest discover -s tooling/tests -v` with CI fixtures,
`shellcheck tooling/speckit/extensions/agentic/scripts/bash/*.sh tooling/repo/*.sh`,
`Invoke-ScriptAnalyzer -Path tooling -Recurse -Severity Error,Warning`
(no errors), the pin check above, CI's pinned
`go run "github.com/rhysd/actionlint/cmd/actionlint@${ACTIONLINT_REF}" -color "${files[@]}"`
for non-lock workflows and `gh aw compile --validate --no-check-update`
with no generated drift. Project checks currently contain no build command.
Keep Dependency review and all required checks intact.

## Operator capability check (separate from implementation approval)

Before rollout, use a maintainer-authorized test repository and harmless
cloud feature PR. Verify existing actor, policy, branch rules, required
jobs, label, default-branch sweep, native review routes and full CI dispatch
support against the [contract](contracts/readiness.md). Do not add grants.
Keep unsupported deployments manual. Check a held draft first, then a
permitted handoff without another push. Compare the live timeline and three
actual executions with the rendered revision, links and actor. Return it to
draft by hand and recheck: no reversal. Inspect recovery for a missing start
with the offline clock, not by disabling required checks. Record evidence
on the PR, not in tasks. Do not merge, approve, enqueue or deploy as a test.
