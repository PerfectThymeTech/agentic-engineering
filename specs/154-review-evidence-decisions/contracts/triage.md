# Review triage contract

## Mobile comment

Count, short revision, summary code, example; then one short block per
entry grouped by next actor. Each block links to the original thread and
evidence and names recommendation, decision and next actor. Human choices
come first. No duplicate round heading, wide decision table or PR body edit.
Use safe plain-text excerpts from trusted escalation replies only. Link to
the source if a recommendation or evidence cannot be extracted reliably.

## Grouped response

One top-level PR comment, one complete line, one action, one or more
distinct listed IDs and the current code. For example:

```text
triage: apply E101 E102 @0123456789ab
triage: resolve E103 @0123456789ab
triage: reject E104 E105 @0123456789ab -- the documented contract excludes this case
```

Require a nonblank reason for reject only. No quotes, ranges, wildcards,
duplicates, edits, mixed actions or free-form instructions. Match the
current displayed version and recompute the full snapshot from live data.
Require original human authorship, current unblocked write access, a newer
response than the published index, and unambiguous ordering. Reject the
whole response if any selection is invalid or context changed. Never fall
back to another meaning for malformed commands. Unrelated PR prose is inert.
Keep the current inline grammar unchanged. A trusted triage acknowledgment
names the ID, action and author and links the actual response. No synthetic
user replies. Verify the source before treating an acknowledgment as final.

A code is single-use. Of competing eligible grouped responses, only the
newest complete response can win before processing. Reject timestamp ties;
never combine actions or revive superseded commands. Unselected entries
remain awaiting input. After consumption or partial publication, require a
fresh code for remaining work. Recheck the winner before publication.

## Evidence and handoff

For each available named check: link, outcome, associated revision and
checkout kind (exact head, merge or unknown), tested revision if known,
and pre-fix or stale qualifier where needed. Keep local results separate,
including denied commands, missing prerequisites and actual failures.
No verification by association. A grouped resolve never creates a patch.

When blocked, one original-thread escalation records the decision link,
branch, revision, reason, proposed fix or suggestion, verification command
or evidence required, and who should reply `triage: apply` after landing it.
Keep the item open. No runner, extra permissions or automatic continuation.
