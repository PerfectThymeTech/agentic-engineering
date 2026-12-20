# Targeted readiness contract

## Producer

Only an ordinary trusted automatic-policy sweep that successfully published
the activity wait can arm monitoring. Re-read the same open, tracked,
converged cloud draft and verify the bot record and [identity](../data-model.md).
Require the latest dynamic implementing run on the same repository and branch,
with a unique PR association or the existing verified sole-branch fallback.
The run's starting SHA need not equal the final head. Do not arm on ambiguous
activity, triage alone, outstanding requests alone or an unresolved attempt.

Dispatch `sdd-triage-sweep.yml` on the default branch through the existing job
token and receipt API with canonical positive decimal `pr` and `readiness`
(64 lowercase hex characters). Never combine with `handoff`, `wait=true`
or `requested_at`. The digest selects a record; it is not a credential.

## Observer and consumer

- Restrict this mode to `workflow_dispatch`, `AGENTIC_WORKFLOWS=on`, the
  default ref, trusted checkout matching the event SHA and first attempt.
  Pass inputs via environment, never as shell source or raw matrix JSON.
  Invalid combinations must not fall through to discovery or normal jobs.
- The new job uses only read access to contents, actions, issues and PRs,
  no relay secret, a pinned checkout without persisted credentials and a
  seven-minute job timeout. Verify the received run ID against the bot record
  before observing activity. If receipt persistence races startup, allow
  bounded reads within the same deadline, never another dispatch.
- Check immediately and at 30-second intervals with remaining-time limits on
  every call and sleep. Use complete run and timeline evidence; a completed
  run while the timeline still shows activity is not idle. Stop on a different
  head, draft round, session, attempt, hold history, closed PR or uncertain
  evidence. Only confirmed inactivity before 300 seconds emits `idle=true`.
  Expiry, errors and cancellation leave recovery to the ordinary sweep.
- Require success **and** that exact output before admitting one validated
  PR to `sdd-triage-sweep-pr-<number>` with `queue: max`. Re-read the
  receipt, current activity notice, history, session and live PR under lock.
  Reject stale inputs. Run the existing trusted readiness evaluation,
  including before-write verification. Never invoke review wait, discovery,
  triage, continuation, optional CI repair or another watch in this mode.
  Preserve ordinary manual and scheduled rechecks and #182's independent
  post-ready validation and review evidence rules.

## Notice and PR status

Retain the compact manual summary first. For valid unequal gate tree IDs,
compare the corresponding immutable trees under `tooling/ci` and
`.specify/extensions/agentic/scripts/python` against the trusted base.
Include changed, added and removed names from the head and tested merge.
Use one separate Markdown paragraph, for example:

> **Changed gate scripts:** `tooling/ci/readiness_github.py`

Sort and deduplicate. Limit to five validated relative names of at most
160 characters each, with a fixed overflow indication. Use only safe path
components (letters, digits, dot, underscore, hyphen; no traversal). For
unsafe names or incomplete enumeration, identify the verified changed
directory instead. Never interpolate exception text or arbitrary filenames.
Without valid proof of a mismatch, retain existing generic guidance.
Never let missing detail weaken the manual stop. Restore only a canonical
current notice; discard details for superseding states, including holds.
