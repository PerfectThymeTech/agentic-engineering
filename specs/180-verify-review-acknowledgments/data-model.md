# Review history and publication state

These are projections of GitHub history, not new tables or ledger keys.

| Record | Identity and fields | Validation |
| --- | --- | --- |
| Instruction | Repository, PR, branch, full head, original comment ID/URL, creation time, human login, action, exact reason, ordered root IDs | Re-read the original, not a quote. Check current access, blocked actors, edits, visibility, ordering and thread membership. A dispatch input is only a locator. |
| Group claim | Existing index ID, issued time, nonce, code, original response ID, complete context digest, selected IDs | Bind the whole selection, including unselected context. A claim narrows a response; it cannot grant authority. Never expose a new code for an in-flight claim. |
| Fix proof | Original thread/root, authenticated review reply ID/URL, full landed commit, exact tested head, linked workflow/run/attempt/job IDs | Require an unmodified trusted prior verdict connecting this finding to that fix and the relevant successful jobs. Revalidate job identity, result and tested checkout. No merge-only, patch-only, ambiguous short revision or handoff evidence. |
| Effect | Instruction identity + thread node/root + effect kind (reply or resolution), originating run/attempt, observed reply ID/URL or resolution evidence | Separate intended, confirmed, absent and uncertain writes. A new attempt does not create a new effect. Authenticate the reply, source, action, reason or proof and revision before using it. |
| Operational summary | PR, logical round, source run/attempt, distinct effect keys and actual request/write counts | Deduplicate authenticated summaries and receipts by logical work, not workflow starts. Never reset a guard to zero when history is unavailable. |

## State transitions

1. Validate authority and context before considering proof. Invalid or
   changed selections need **reconfirmation required**; incomplete reads
   block action. Missing or ambiguous fix evidence means **awaiting proof**,
   not a lost response. Only normal triage may establish new proof.
2. A proven fix or authorized reasoned dismissal enters **publication
   pending** until the required effects are confirmed. Record the original
   linkage before writing. An interrupted attempt with unknown outcome
   remains pending until complete fresh history proves presence or absence.
3. After the reply is confirmed, resolve only a still-open thread. Require
   confirmation for a requested resolution. For an already closed thread,
   retain the ordinary reply obligation and existing inline reasoned-reject
   exception. A closure alone never proves a fix. A completed fix is
   **verified**; label completed dismissals separately, not as verified fixes.
4. On head or external context change, preserve historical links, stop the
   old claim and request fresh verification and confirmation of outstanding
   work. Do not undo landed writes, transfer credit, or revive consumed codes.
   Newer human intent must remain visible and independently actionable.

Reconstruct the original group for comparison by removing only authenticated
replies from this exact claim and reversing only its confirmed resolution
transitions in the comparison view. Preserve pre-existing closed state.
Compare the entire normalized view against the frozen digest. If any delta
cannot be explained, stop; never ignore a manual response or an unselected
change. A claim that cannot be reconstructed is not reusable.
