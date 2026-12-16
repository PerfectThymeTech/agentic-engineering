# Contract: Cowork-mediated publication

## Operator interface

Only an explicit mediated request selects the route. Explicit draft-only
or output-only constraints must never trigger a probe or write. If intent
conflicts, stop. Keep the existing native status format: outcome first,
concise evidence, one next action, at most one pending decision card.

- `workbench.py mediated check`: read-only. Report `unsupported`, the
  missing guarantees and a safe next action with nonzero status when the
  runtime cannot prove readiness. No caller-supplied trust switches.
- `workbench.py mediated compare --source FILE --download FILE`: compare
  two separate regular files using exact bytes, byte count and SHA-256.
  Report `bytes-match` only for equality and explicitly deny proof of a
  cloud save. A mismatch, absent file, alias or invalid input must fail
  with an actionable reason. Do not print contents, identities or URLs.
- The publication contract below is exercised through Python functions
  and synthetic tests, not a live command that takes arbitrary receipts.
  It may never elevate local input to a verified cloud response.

## Required operations

1. Check private target, authority, exact complete inventory, exclusive
   ownership, conditional creation and replacement, version-bound fresh
   downloads, durable recovery and independent review capability. Missing
   or unknown means unsupported before the first write. Listing and upload
   alone do not establish these guarantees.
2. Prepare the expected bytes with existing helper rules. For onboarding,
   require explicit empty-target authority, a ready test C000 and no prior
   files. For later cycles require a validated base and matching work,
   preserved history and check the final candidate produced from the shown
   snapshot under existing gates. Refuse missing, stale or same-author review
   evidence, unresolved blockers or a substituted confirmation. No invented
   gate or evidence based solely on a name.
3. Bind the request to a single target, owner and base. Cowork, not Python,
   would create only when absent and replace only the expected version.
   No renaming on conflict. Advance one entry at a time in `commit_groups`
   order after matching the previous observation. Stop on unknown delivery.
4. For each entry, check target and operation, path, item and observed
   version against the connector result, and exact downloaded bytes against
   the prepared entry. Do not accept a cached preview, copied source,
   transcribed version or version-unbound byte stream. Require complete,
   distinct evidence for all files. No manifest request until earlier
   entries verify. Recheck the final cycle and released lock.
5. On restart, reconcile the original plan with the live inventory and
   existing verified prefix. Any changed base, owner, evidence or unrelated
   file blocks continuation. Unknown writes require fresh observation,
   never blind replay. An already verified final marker for the same work
   plus full evidence means no further writes. Otherwise preserve partial
   state and escalate if reconciliation is unsafe.

Local fixtures model the connector and gate evidence, including negative
cases. Results must say `rehearsed` or identify the failing condition.
No local result constitutes a remotely authenticated identity, human
decision or committed OneDrive cycle.
