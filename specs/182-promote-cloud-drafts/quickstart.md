# Validate the cloud handoff

## Offline implementation checks

From the repository root on Python 3, use synthetic GitHub responses only.
The readiness implementation is offline-tested; this review revision is
design-only and is not authorization to change code or run live writes. Use
the existing `unittest` runner with synthetic GitHub responses only.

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
| Uncertain ready write with matching or mismatched actor, head, round or incomplete timeline | Confirm only the matching writer/ready actor, same head and round, and complete unchanged history; otherwise manual reconciliation with no retry, reversal or downstream work |
| Automation off with current hold, removed hold, tracking history or human return | Suppress for a hold only while its label is current; its removal restores the reminder unless verified tracking history prevents a duplicate. Return-to-draft remains protected |
| Head, hold, policy, role, approval, author activity or check attempt changes before write | Zero ready calls for the stale decision |
| Push, hold (even if removed) or human return during the call; replay after success or timeout | Actual state and head, maintainer alert, human return preserved; no retry, reversal, dispatch or verification claim |
| First attempt, restart between label and comment, deletion, conflicting edits or label removal | Bot tracking label precedes comment; damaged history requires manual recovery without a fresh attempt or duplicate notice |
| Initial draft and two returns at the same SHA | Three distinct rounds; no carried starts, release or reset of earlier receipts |
| Two CI runs for the same SHA, wrong PR or ready event, superseded attempt, queued jobs | Only the reserved receipt's run with independently matching live PR, revision, round, latest attempt and executing jobs counts |
| Timeout, missing run ID or crash before receipt persistence; replay with another matching SHA run | No redispatch or guessed start; show uncertainty and manual reconciliation |
| Fork, wrong author/branch, manual policy, denied access, missing pages, forged markers | No promotion; reason, revision, actor and safe manual next step or check summary |
| No-push readiness, each missing start, skipped or queued jobs, later evidence | Three separate statuses; suppression immediate, 299 seconds pending, 300 or next later recheck actionable; late evidence clears only its item |
| Post-ready `pull_request_review`, uniquely bound gates recovery dispatch, or rerun | Count only the verified workflow, PR, head, round, current attempt and actual jobs; reruns need a current attempt started after readiness; ambiguous association stays missing |
| Maintainer listed only in `SDD_MAINTAINERS` releases a hold | Status refresh preserves the verified notice; workflow wiring uses the existing variable without changing its value or permissions |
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
jobs, separate hold and tracking labels, default-branch sweep, native review
routes and full CI dispatch receipt support against the [contract](contracts/readiness.md).
Confirm the returned run ID can be read back with attempt-specific jobs
and matched to the exact reservation. Do not add grants.
Keep unsupported deployments manual. Check a held draft first, then a
permitted handoff without another push. Compare the live timeline and three
actual executions with the rendered revision, links and actor. Return it to
draft by hand and recheck: no reversal. Inspect recovery for a missing start
with the offline clock, not by disabling required checks. Record evidence
on the PR, not in tasks. Do not merge, approve, enqueue or deploy as a test.
