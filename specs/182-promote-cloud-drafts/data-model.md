# Readiness state

Fields below are required unless explicitly conditional. Unavailable or
inconsistent evidence never proves eligibility, release or execution.

| Field | Invariant |
| --- | --- |
| `Authority.policy` | Current trusted default revision and mode: `auto` or `manual`. Only `auto` permits promotion. |
| `Candidate.pr` | Repository ID, number and node ID identify one open, same-repository cloud feature PR with one closing issue. Promotion requires draft state. |
| `Candidate.head` | Supported source ref and exact live SHA; target ref and base SHA match the default branch snapshot. |
| `Authority.author` | Verified Copilot identity or human ID with current write access or higher. |
| `Authority.writer` | Live unblocked relay identity with repository write and PR update capability. Recheck before each ready call. |
| `Authority.maintainers` | Verified maintainer identities from CODEOWNERS and the existing `SDD_MAINTAINERS` variable; use consistently for hold release and status refresh without changing permissions. |
| `Authority.session` | Latest attributable Copilot run completed for this PR and branch; no pending or active work. Its starting SHA need not be the resulting head. |
| `Evidence.design` | Exact-head artifacts prove the approved, complete, converged feature, verified approver and no pause or open questions. |
| `Evidence.check` | One per mandatory draft context including SDD gates: trusted provider, workflow ID/path/source, PR, tested head and applicable base, latest run/attempt and successful job. |
| `Draft.creation` | Immutable PR node ID and creation time identify the initial draft, never a conversion. |
| `Draft.returnEvent` | Latest conversion-to-draft event ID and actor; absent only with complete history proving no conversion. |
| `Draft.round` | Tagged `created` with creation identity or `returned` with latest conversion ID. Neither a push nor label removal starts a round. |
| `Draft.holds` | Current labels plus ordered label, conversion and ready events with verified actors. Include both hold application and removal; maintainer removal releases only the temporary hold, and only human readiness releases a return. |
| `Draft.history` | Complete, paginated timeline from the ready reservation through reconciliation, including pushes, hold applications/removals, conversions and ready events. Missing pages or uncertain ordering cannot confirm an uncertain transition. |
| `Tracking.labelEvent` | One verified Actions-bot application of `sdd:ready-tracked` on the PR before comment creation. No removal or reapplication. Never a human hold. |
| `Tracking.comment` | Unique Actions-bot record bound to repository, PR, comment ID and verified edit history. Only the initializing writer may create it after reserving the label. |
| `Reservation.key` | Repository, PR, draft round, head and operation (`ready` or `dispatch`); dispatch also requires the exact ready event ID. |
| `Reservation.writer` | Persisted identity of the original writer reserving a ready operation; later ready confirmation requires the event actor to match this identity. |
| `Reservation.history` | Verified timeline boundary at reservation and complete readback through reconciliation; no missing interval may be inferred as unchanged. |
| `Reservation.attempt` | Originating sweep run/attempt and operation ordinal, stored before calling. Ready: one call; only a proven pre-call abort may be retried after fresh eligibility. Dispatch: 1 only. An uncertain ready result is never retried. |
| `Reservation.result` | `reserved`, `confirmed`, `denied`, `uncertain` or `disputed`. A crash consumes the reservation. Denial, dispute and an uncertain result without complete actor/history proof forbid retry. |
| `Handoff.event` | Verified ready event ID, time, actor, PR, draft round and head at readiness. For uncertain attempts, actor must equal `Reservation.writer`; a later conversion or push invalidates prior start evidence. |
| `Dispatch.runId` | Positive integer `workflow_run_id` returned directly for this dispatch reservation, stored once. Missing or conflicting receipt means no attribution or redispatch. |
| `Dispatch.attempt` | Latest independently read attempt of that exact CI run. Verify PR, event, revision and actual jobs together; never combine attempts. |
| `GateRecovery.receipt` | Verified recovery `workflow_dispatch` run ID and PR input, with branch/head and complete timeline uniquely binding it to one current draft round and ready event. Missing or ambiguous association is not start evidence. |
| `Start.kind` | One row each for code review, spec review and full validation per undisputed handoff. |
| `Start.proof` | For started work: matching event, PR, head, draft round, trusted workflow, current run attempt, executing jobs or verified independent review ID, timestamp and link. Gates proof accepts verified `pull_request_review`, uniquely bound recovery `workflow_dispatch`, or a rerun whose current attempt started after readiness. Full CI still requires `Dispatch.runId`. |
| `Start.state` | `pending`, `started`, `suppressed` or `missing`. Suppressed and missing require recovery guidance. A failed execution can have started. |

## Transitions

1. Closed or unrelated → ignore. Unsupported cloud target → manual. No
   verified eligibility → wait for evidence or explain manual recovery.
2. Human conversion or active label → held. Removing the label clears only
   that hold. A person marking ready ends the conversion hold. Treat any
   ambiguous conversion as held; never automate release.
3. Eligible draft → reserve → recheck → attempt → reconcile. Any detected
   change before the call aborts it. An in-flight push or hold → disputed:
   report actual state, alert the maintainer and stop. No retry, reversal,
   dispatch or verification claim for the disputed revision, even on replay.
4. Undisputed already ready or confirmed ready → observe starts. No second ready write.
   Pending becomes missing on the first recheck at elapsed time ≥300 seconds;
   suppression does not wait. Later evidence replaces recovery for that item.

Keep one notice per draft round, independent of head, in the tracked PR
comment. Update in place without losing earlier rounds or consumed attempts.
After initialization, missing or conflicting tracking evidence → manual
recovery, never recreation. A reservation can prevent a write, not authorize
one. No comment, label, PR body or notice proves approval or success.
