# Data model: Recover failed grouped review claims

No new storage. These are in-memory records built from existing GitHub data.

## Claim

From the decision index header and comment metadata.

| Field | Source | Rule |
| --- | --- | --- |
| locator | header claim ID | Must equal the dispatched `decision_id` |
| claimed_at | index `updated_at` | Lock watermark and the start of the three-hour window; never changed to report failure |
| issued | header time | The code's issue time; unchanged |
| code | nonce + view digest | Never printed in diagnostics |

States: `selectable` → `claimed` → `completed` or `blocked`; both keep the
claim until a maintainer deletes the index (manual reset), and the next
sweep then issues a new code. The sweep never writes a claimed index (Q23).
A claim is never selectable again.

## LockEvent

| Field | Rule |
| --- | --- |
| kind | `acquire` (labeled) or `release` (unlabeled), lock label only |
| id | REST `node_id` or GraphQL `id`; required and unique per source |
| at | UTC second via `_ordered_time`; non-decreasing per source |
| source | `rest` or `graphql` |

## ClaimLockSequence

The two ordered lists since `claimed_at` (inclusive), or the latest
event only at selection. See [the lock-sequence contract](contracts/lock-sequence.md).

## RunEvidence

| Field | Source |
| --- | --- |
| id | Triage runs listing; used to list jobs |
| status | Must be `completed` before recovery; otherwise `waiting` |
| conclusion | Names the reset reason only: a grouped run that ended other than `failure`, `cancelled`, `timed_out` or `startup_failure` without publication is `run_unverifiable` |
| run_attempt | Jobs are read for every attempt from 1 to `run_attempt` |
| created_at | Only runs titled `PR #N` with `created_at >= Claim.claimed_at` count |
| grouped | Classified per attempt. `None` (unknown kind) when an attempt without the binding step ran `safe_outputs`, whatever the other attempts show; else `True` when any attempt has the binding step with a conclusion other than skipped; `False` when it was only skipped; `None` otherwise. The binding step proves a locator was supplied, not which one |
| publication | `none`, `succeeded` or `started` (ran but did not succeed in some attempt). For a run of unknown kind, `succeeded` or `started` gives `publication_possible` before the completed-round row (Q19) |
| complete | Every attempt's jobs listed, total matches |

## GroupRefusal

| Field | Values |
| --- | --- |
| stage | `selection`, `preparation`, `publication`, `recovery` |
| code | See [grouped status](contracts/grouped-status.md) |
| actor | `maintainer`, `triage`, `sweep` |
| action | Short instruction from the contract |

Subclass of `ValueError`; `str()` is the one-line status.

## RecoveryOutcome

`waiting` or `blocked(code)`. There is no automatic retirement of a failed
claim (Q18, #267) and no write for a completed round, which is
`blocked(rotation_unproven)` (Q23). No outcome writes. Derived by
[the recovery rules](contracts/recovery-rules.md).
