# Contract: grouped decision status

One line, used both as the failing step's error and in the sweep's per-PR row:

```text
Grouped decision <stage>: <code>. Next: <actor>. <action>
```

- `stage`: `selection`, `preparation`, `publication` or `recovery`.
- Never include logins, comment bodies, the single-use code, tokens or raw
  history. Run links may appear only where existing reports already show them.
- Refusals raise `GroupRefusal` (a `ValueError`); `str(err)` is this line.
- Report the first failed check in evaluation order. Never imply that later
  checks ran.
- At the selection stage, the sweep reports a `selection_*` code only when
  an authorized response attempt is refused, and `original_unverified` when
  the winning response's original cannot be read (Q20); nothing is claimed. Routine history and permission
  failures keep their existing sweep rows, so `history_incomplete` and
  `authority_unavailable` apply only at preparation and publication.
- Only rounds with a decision ID report these codes. Inline-only validation
  keeps its existing errors. `validate_group` and `grouped_decision` keep
  raising `HistoryIncomplete` and `PermissionUnavailable`; `main()` turns
  them into the grouped line for grouped preparation and publication.

| Code | Stages | Meaning | Next | Action |
| --- | --- | --- | --- | --- |
| `selection_missing` | all | No usable index or no eligible response | maintainer | Answer the current index or reply inline. |
| `selection_ambiguous` | all | Competing authorized responses at the winning time | maintainer | Post one new response with the current code. |
| `selection_changed` | all | Entries, code or IDs no longer match the index | maintainer | Review the refreshed index and decide again. |
| `claim_mismatch` | preparation, publication | The index does not claim this locator, or claim times are inconsistent | sweep | None; a new decision is required. |
| `response_mismatch` | preparation, publication | The winning response is not the claimed one | sweep | None; a new decision is required. |
| `history_incomplete` | preparation, publication | Routine review history unavailable or invalid | maintainer | The existing review-history message (restore access and refresh on a stable head). |
| `lock_incomplete` | all | Lock events unreadable, unbounded or ambiguously ordered | maintainer | Restore history access; at recovery, confirm nothing was published, then delete the index. |
| `lock_disagrees` | all | The two lock histories differ | maintainer | Reply inline, or wait for #241. At recovery, confirm nothing was published, then delete the index. |
| `lock_held` | selection, recovery | A round holds the lock | triage | Wait for the round to finish. |
| `lock_missing` | preparation, publication, recovery | No acquisition since the claim | maintainer | At recovery, confirm nothing was published, then delete the index. |
| `lock_multiple` | preparation, publication | More than one acquisition since the claim | sweep | None; a new decision is required. |
| `lock_released` | preparation, publication | The acquisition was already released | sweep | None; a new decision is required. |
| `original_unverified` | selection, preparation, publication | The original response cannot be confirmed unedited; at selection, its lookup failed | maintainer | At selection: Restore access and refresh; nothing was claimed. Otherwise: Post a new response with the current code. |
| `checkout_changed` | preparation | Snapshot head differs from the decision | maintainer | Decide again on the new head. |
| `threads_changed` | preparation | Locked threads differ from the decision | maintainer | Decide again. |
| `outputs_invalid` | publication | Output associations failed the existing checks | maintainer | Review the round summary; nothing more was published by this check. |
| `authority_unavailable` | preparation, publication | A permission lookup failed | maintainer | The existing review-history message (retry when access data is available). |
| `waiting` | recovery | Claim inside the three-hour window, or a #N triage run is unfinished | triage while a #N run is unfinished or the lock is held; otherwise sweep | Wait. When the sweep is next, name the UTC recheck time (claim time plus three hours). |
| `run_missing` | recovery | No grouped run since the claim | maintainer | Confirm nothing was published, then delete the index. |
| `run_ambiguous` | recovery | More than one grouped run since the claim | maintainer | Confirm nothing was published, then delete the index. |
| `run_unverifiable` | recovery | Run or job data incomplete, or the grouped run did not end in failure | maintainer | Confirm nothing was published, then delete the index. |
| `publication_possible` | recovery | A grouped publisher started without success, a run of unknown kind ran its publisher in any attempt (success included, Q19), or a triage reply cites the claim | maintainer | Check the cited threads and branch, then delete the index. |
| `index_unreadable` | recovery | The live index reread before a completed-round rotation failed or was malformed | maintainer | Restore access; the claim is kept and nothing was written. |
| `reset_required` | recovery | Expired failed claim with no other blocker; the sweep never retires it (Q18) | maintainer | Confirm nothing was published, then delete the index. Automatic recovery is tracked in #267. |

`waiting` is a status, not a refusal. A verified replacement index found by
the reread produces no line: the newer index is evaluated on its own.
