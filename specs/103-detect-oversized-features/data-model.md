# Size and delivery decisions

These are views of existing artifacts, not new persisted records.

| Entity | Identity and fields | Invariants |
| --- | --- | --- |
| Phase | Occurrence of a level-two heading, line, title, task IDs, story marker | Count each nonempty occurrence once, even if titles repeat or it names multiple stories. |
| Measurement | Current tasks revision, total, story phases, maximum, largest phase locations, exceeded dimensions | Include checked and open work. Exceeded dimensions are a set, not a score. |
| Parent | Issue, immutable spec revision and link, requirement IDs, acceptance inventory, shared decision links | One reference for all rows. Use existing criterion IDs or story/scenario anchors within the pinned revision. |
| Draft slice | Local ID, title, scope, requirement references, owned criteria and expected outcomes, prerequisites, integration checks | IDs are not GitHub issue numbers or assignees. Dependencies reference distinct existing slices. |
| Check | Parent criterion references, action and observable result | Can cover a cross-slice criterion without a sole owner. Additional checks may verify an owned criterion. |
| Delivery choice | Stable feature Q ID, original presentation, scope, consequences, premises, options, verified source and answered limits | Current `SIZE` finding, revision and pass are evidence, not an identity. Implementation approval is never part of the choice. |

## Transitions

1. Valid plan within limits → ordinary analysis, no proposal. Invalid input
   → report the defect, never certify smallness. Oversized → one `SIZE`
   disposition, even if several dimensions exceed their limits.
2. New or materially changed basis → ready question with current proposal.
   Verified unchanged choice → settled with citation. Retain prior evidence
   and do not treat a changed commit alone as changed intent.
3. Split → stop the draft at human handoff. Keep → check the checkpoint
   strategy on a fresh pass. Trim → obtain the actual scope reduction,
   reset affected gates and regenerate. None leads directly to implementation.
