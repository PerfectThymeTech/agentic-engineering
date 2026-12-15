# Continuation state

- **Handoff.pr**: positive decimal pull request number.
- **Handoff.handoff**: lowercase SHA-256 hex digest of repository,
  PR number, exact head branch, full paused commit SHA and latest agent run ID.
  The immutable commit binds the ledger, approval and tasks. The run's
  starting SHA is not the paused SHA. Branch run history is filtered by
  the existing Copilot path, not display name; retain creation time for
  deduplication and manual request ordering.
- **Pending wait**: a default-branch dispatch identified by PR and digest.
  The first matching wait owns the budget. Repeated observations, reruns
  and queued duplicates do not renew it. A changed handoff must qualify
  independently.
- **Relay**: existing trusted markers identify the completed session,
  approval, session count and progress. A visible unblocked writer's manual
  continuation for this handoff supersedes it without consuming a slot.

## Transitions

1. Normal sweep: apply existing review and human gates first. An ordinary
   update or inactive opt-in gets no waiter. If all sessions ended, keep
   ordinary recovery, including cancellation at the time limit.
2. For an active session, require a final `paused` history entry, approved
   agent work and outstanding tasks or in-progress convergence. Only wait
   if completion could yield a relay, not a cap, stall or prior request.
3. During the wait, re-read the PR and branch sessions. Abandon a changed
   identity, loss of eligibility or manual takeover. Never infer completion
   from disappearance. Require the identified latest session and every other
   branch session to be complete before the return dispatch.
4. Re-enter the ordinary sweep once. Re-evaluate current controls, triage,
   ledger, identity, comments, sender and all sessions. Relay once if still
   eligible, otherwise defer or use the existing stop path. A timeout or
   unverifiable decision logs a reason, not a comment. No retries from a
   return dispatch.
