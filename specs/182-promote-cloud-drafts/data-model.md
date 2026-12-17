# Readiness state

| Record | Identity and contents | Invariant |
| --- | --- | --- |
| Candidate | Repository ID, PR number/node, issue, feature, source repo/ref, head SHA, base ref/SHA, open/draft state | One same-repository feature and closing issue. A branch prefix alone proves nothing. |
| Authority | Trusted policy revision, author and writer IDs, current access, blocked users, latest attributable Copilot run, activity | No cached positive decision across attempts. Session start SHA is not the checked head. |
| Draft round | PR creation or latest conversion event ID, ordered label and ready events with actor IDs, current labels | A push does not clear a hold. Missing, conflicting or unordered history cannot release one. |
| Pre-ready evidence | Head-bound artifacts, approver, required contexts/providers, workflow ID/path, PR, run, latest attempt, job, tested head/base and outcome | Every required draft result must be successful. Reject ambiguous, partial, skipped, stale or superseded evidence. |
| Reservation | Repository, PR, draft round, head, operation, attempt, originating sweep run and result | Under the per-PR queue, record before writing. A reservation can prevent a write, never authorize one. |
| Handoff | Ready event ID, time and actor, PR and head at readiness, three start observations | A new draft or revision invalidates old evidence. Never transfer a previous round's starts on the same SHA. |
| Start observation | Kind, target revision, trusted workflow, attempt/job or independent review ID, timestamp, link, state, recovery | Pending, started, suppressed or missing. Outcome is separate; a failed execution can have started. |

## Transitions

1. Closed or unrelated → ignore. Unsupported cloud target → manual. No
   verified eligibility → wait for evidence or explain manual recovery.
2. Human conversion or active label → held. Removing the label clears only
   that hold. A person marking ready ends the conversion hold. Treat any
   ambiguous conversion as held; never automate release.
3. Eligible draft → reserve → recheck → attempt → reconcile. A changed
   snapshot invalidates the decision. Denial stops attempts. An uncertain
   write consumes its reservation even if the worker exits.
4. Already ready or confirmed ready → observe starts. No second ready write.
   Pending becomes missing on the first recheck at elapsed time ≥300 seconds;
   suppression does not wait. Later evidence replaces recovery for that item.

Keep one bot-owned comment per round keyed independently of head for
notice deduplication. Update its head-specific receipts in place; preserve
consumed attempts. Require a unique, consistent bot record and complete
history before acting. Never parse a user comment, label, PR body or
notification as proof of approval, permission or success.
