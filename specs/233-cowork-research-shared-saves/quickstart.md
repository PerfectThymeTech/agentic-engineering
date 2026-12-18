# Synthetic validation

Use Python 3 from the repository root and a fresh temporary package output
outside the checkout. Do not install skills or use a real shared folder.

```powershell
$wb = 'cowork\architecture-workbench'
python -m unittest discover -s "$wb\tests" -p test_research_saves.py -v
python -m unittest discover -s "$wb\tests"
python "$wb\tools\validate-schemas.py" --self-check
python "$wb\tools\lint-artifacts.py" --skills
$out = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
python "$wb\tools\package-skills.py" --layout both --out $out
```

1. Check the tests open an exact synthetic destination and reject mismatches.
   Start a real discovery cycle with one sentence and no manufactured
   components. Record authorized public evidence and leave tenant behavior
   unverified. Confirm no sensitive fixture terms in proposed public queries.
2. Answer five technical questions, resume at the boundary, continue, then
   stop. Check the pending card, counts, owner and evidence after reopening.
   Repeat with a ten-question round, an early stop and an empty queue.
3. Prepare the provisional brief, use synthetic review receipts without
   supplying a fake diagram, preflight the single handoff, import it, show
   the summary and perform the named synthetic local commit. Check bytes and
   manifest order. Reopen as a second operator in a fresh session. Alter a
   target item in a separate run: the final marker must not advance.
4. Check 13 role archives and a single-skill fallback. Extract each into
   a separate temporary directory. Run `python scripts\workbench.py build-info`
   there; compare build IDs, role versions, research references and schema
   bundle. The combined transport archive is not directly installable.

Synthetic review fixtures do not validate live reviewer independence, search
availability, Cowork controls, actual permissions or SharePoint propagation.

## Review revision: acceptance matrix after implementation

These scenarios are **planned**, not results on the existing candidate.
Use the focused and full commands above. A child process must operate on
disposable synthetic records outside sync, never on a live or pilot folder.
Start from both direct and verified-import work with one named confirmation,
at least three changed files (create and replace) and an unchanged control.

| Exercise | Expected observable result |
| --- | --- |
| Stop the child before intent, after intent but before dispatch, after file replacement, after read-back but before progress, and after verified progress. Restart from disk. | No next write until durable progress is checked. Only never-attempted originals can be written. Exact attempted bytes may be acknowledged without replay. A prior verified item restored to its original contents, a missing new file or an uncertain in-flight original blocks the save. |
| Fail a journal write or read-back; change a binding, confirmer, build, staged byte, later target or earlier verified item. Repeat recovery. | No guessing from current differences, no clobbering or duplicate CP8, no new cycle. Prior evidence and the blocking state survive. |
| Interrupt just before and just after the pending manifest, fail final inventory verification, and lose the final replacement response. Use an unrelated work path as a second operator with no first operator's private files. | Pending is visible and not committed; destination, status, start, resume, import, lock, forced release, discard, readiness and direct record mutations cannot create or change work. An exact completed result is recognized without a second publication. |
| Make the final manifest replacement succeed but force its durability/read-back check to fail. Open the destination and attempt writes from a fresh participant; then alter, remove or make one expected file unreadable. | Before any write, a fresh participant verifies the embedded terminal receipt against the exact manifest, CP8, cycle history and full inventory. An exact match recognizes the original save without replay or another confirmation. Any discrepancy remains blocked for owner reconciliation or verified base restoration. The receipt remains the final shared write; no sidecar or follow-up unlock is written. |
| Reverify the exact pending result, or separately restore the complete pre-save backup as owner. Also test a partial restore and a legacy partial lock. | Only checked completion or a complete verified restoration permits the next writer. Completion advances once; restoration leaves the prior cycle current. A missing receipt, incomplete restore or stale lock never authorizes takeover. |
| Crash during a three-or-more-file save at later intent and verified ordinals, then revert an earlier verified item before retry. | Retry refuses the reversion without rewriting it and preserves journal bytes; the test proves the guard is ordinal-independent. |
| Open a record through a verified read-only mapping and through an unresolved recovery receipt, then run `render current-status`. | Read-only status is available without record mutation, identifies unresolved recovery accurately, and never offers a write or reports the candidate as committed. |
| Open the same record through ordinary library sync and a synthetic `OneDrive - Example` shortcut. Independently bind URL, record and current operator evidence. Test a reader and a writer, then revoke or mismatch one input at a time. | Both verified mappings recover the same context. Only an authorized writer can write. Missing or failed R5/R6, a personal host or path, opaque link, ambiguous folder, copied record, wrong ID, unsafe link, stale access or unknown sync prevents shared publication, including without a prior picker call. |

For both extracted layouts repeat the interrupted-save and second-operator
scenario, verified shortcut and personal rejection. Check one CP8, the
ordered payload writes, the guarded pending manifest and final manifest
as last shared write, no private metadata transfer, and `cloudVerified:
false`. Ensure the existing provisional, draft-only, mediated, history and
review tests still pass. Record results and any platform-specific failures
in ledger history, not beside the tasks.
