# Sweep state and identity

No new persistent data. Event payloads identify work; only verified current
state authorizes it.

| Record | Fields and validation | Lifetime and transitions |
| --- | --- | --- |
| Activity hint | Event kind, repository, source run ID, optional positive PR number or full 40-hex head | Excluded, interchangeable or isolated before allocation. A completion always represents all matching heads, even with one suggested PR. |
| Sweep target | Canonical PR number, fresh state, head repository, branch and revision | Direct or discovered; one serialized check per target. Re-evaluate eligibility under the lock. Dispatch, notify, defer or skip. |
| Review request | PR, recognized reviewer, latest request time, latest review time, wait creation time, optional recovery request time (UTC to seconds) | Native waits have their own group. Recovery identity is PR plus observed request time, not run creation order. Confirm against live reviewer and timeline evidence. Verified completion or timeout leads to a fresh sweep. Never renew from a wait. |
| Paused handoff | Existing digest over repository, PR, branch, paused head and latest dynamic session ID | Eligible pause to earliest verified waiter to fresh locked check. Stop on changed identity, manual action, existing relay, ineligibility, expiry or uncertain evidence. |
| Replay record | Relative time, event, observed public state, active groups, waiting intervals, jobs and effect identities | Test-only. Count creation, admission, waiting and effects independently. Compare both policies on identical inputs. |

An activity key is not a publication key. Events with the same revision
can cover multiple PRs. Events with the same PR can have different waiting
rights. Writer serialization spans all triggers and revisions; an ordinary
recheck must not be replaced by a narrower handoff. A continued session
consumes allowance only when the trusted request is actually posted.
