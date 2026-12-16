# Offline acceptance guide

Run from the repository root with Python 3.11+ after the corresponding
implementation tasks. Use fake clocks, temporary files and mocked GitHub
transports. No token, workflow activation, live rerun or agent request.

```sh
python3 -m unittest discover -s tooling/tests -p 'test_ci_recovery*.py' -v
python3 -m unittest discover -s tooling/tests -p 'test_auto_continue.py' -v
python3 -m unittest discover -s tooling/tests -p 'test_continuation_wait.py' -v
python3 -m unittest discover -s tooling/tests -p 'test_gates.py' -k TriageSweepTest
python3 -m unittest discover -s tooling/tests -p 'test_agent_rules.py' -v
python3 tooling/ci/check_action_pins.py
```

Use `python` where `python3` is not available. For workflow changes, run
the pinned actionlint command in `.github/workflows/ci.yml` on the changed
workflow. The full harness has additional setup documented in that file.

| Replay | Expected observable result |
| --- | --- |
| Custom workflow, platform failure, passing sibling, required summary, then green | Exactly one failed job retry with dependent summary, one updated status, no agent. |
| Human comment on an open PR or numbered manual dispatch, with continuation off | Discovery selects the PR. After a successful sweep, recovery uses the same list. Skipped, failed or empty discovery, waits and handoffs never start recovery. |
| Repeated mapped step failure, duplicate observers, then corrective push | One repair request with current evidence. No verified status until fresh CI and both applicable reviews clear. |
| Older green, manual rerun, changed head, base drift, forged title or incomplete pages | No stale action or stale verification. Ambiguity surfaces a manual remedy. |
| Off, wrong event, fork, draft, other workflow, unapproved, unfinished, live or manual work, pending triage | No competing write. Existing review and continuation paths still work. |
| New pushes across budget, duplicate failure, lost response or altered status | No replay, no more than four automated retries or three agent requests; one stop alert per unchanged cause. |
| Runner missing, timeout boundary, infrastructure error, permission failure, no progress or design change | Stop with a safe next action, never weaken CI or publish sensitive text. |
| A tracked retry loses its session timestamp, its sole closing issue is missing from the response, or its session also names another PR | Keep the original clock. Wait at 19:59, alert once at 20:00 and never repeat the retry. Untracked incidents and runs linked only to other PRs stay quiet. |
| Settings reader absent, shared, denied or no longer opted in | No fallback, relay, retry or disclosure. Only the dedicated reader sees the Variables endpoint; internal handoffs skip recovery entirely. |
| Repair incorporates the current base, checks disagree across revisions, or convergence pauses | Verify inherited ancestry separately, account for all effective checks and original contributors, retain bounded monitoring only for a tracked repair. |

Compare the fake transport's complete action list and status revisions, not
just counts. Inspect the [contract](contracts/recovery.md) for rollout
prerequisites. No live configuration is part of acceptance.
