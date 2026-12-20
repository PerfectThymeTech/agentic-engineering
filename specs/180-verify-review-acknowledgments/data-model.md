# Review history and publication state

These are projections of GitHub history, not new tables or ledger keys.

| Record | Identity and fields | Validation |
| --- | --- | --- |
| `Instruction` | `repo`, `pr`, `branch`, `head`, `sourceId`, `sourceUrl`, `createdAt`, `actor`, `action`, `reason`, `rootIds` | Match the full head, original visible, unedited human comment and ordered thread roots. Recheck ordering, write access and blocked actors. Preserve the exact reason; `reject` requires a nonblank one. Dispatch inputs are locators only. |
| `InlineBinding` | `indexId`, `sourceId`, `threadId`, `rootId`, `head` | In the single authenticated PR index, bind the original inline comment to its thread node, root and full head. Confirm by readback before any thread write. Never replace the head for that source. |
| `GroupClaim` | `indexId`, `issuedAt`, `nonce`, `code`, `sourceId`, `contextDigest`, `selectedIds` | Bind the original response to one current code and 1–30 distinct eligible IDs. Include unselected context in the digest. Never expose a new code for an in-flight claim. |
| `FixProof` | `threadId`, `rootId`, `reviewId`, `reviewUrl`, `landedCommit`, `testedHead`, `workflowId`, `runId`, `attempt`, `jobIds` | Require an unmodified trusted prior review reply linking the finding and full landed commit to successful jobs at the exact current head. Revalidate job identity, result and checkout. No merge-only, patch-only, ambiguous short revision or handoff evidence. |
| `Effect` | `instruction`, `threadId`, `rootId`, `kind`, `runId`, `attempt`, `state`, `replyId`, `replyUrl`, `resolutionEvidence` | Key by instruction identity, thread node/root and kind (`reply` or `resolution`), not producing run/attempt. State is `intended`, `confirmed`, `absent` or `uncertain`. Confirmation requires the authenticated reply ID and URL or resolution evidence respectively, matching the instruction, reason or proof and revision. |
| `OperationalSummary` | `pr`, `round`, `runId`, `attempt`, `effectKeys`, `requestCounts`, `writeCounts` | Deduplicate authenticated summaries and distinct effect keys by logical round, not workflow starts. Count actual requests and attempted versus confirmed writes by kind. Unknown is not zero. |

## State transitions

1. Validate authority and context before considering proof. Invalid or
   changed selections need **reconfirmation required**; incomplete reads
   block action. Missing or ambiguous fix evidence means **awaiting proof**,
   not a lost response. Only normal triage may establish new proof.
2. A proven fix or authorized reasoned dismissal enters **publication
   pending** until the required effects are confirmed. Neither an inline
   binding nor a group claim grants authority or proves publication. On retry,
   even before the first reply, compare the saved binding with live history
   using the [publication contract](contracts/publication.md#inline-revision-binding).
   An interrupted attempt with unknown outcome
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
