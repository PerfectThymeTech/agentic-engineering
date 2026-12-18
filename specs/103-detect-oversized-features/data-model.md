# Size and delivery decisions

These are views of existing artifacts, not new persisted records.

| Entity | Identity and fields | Invariants |
| --- | --- | --- |
| Phase | `heading` (occurrence, line and title), `tasks`, `story` | Count each nonempty section once, even if titles repeat or it names multiple stories. |
| Measurement | `total`, `story_phases`, `largest`, `largest_phases`, `exceeded` | Include checked and open work. Exceeded dimensions are a set, not a score. The caller binds the result to the current revision. |
| Parent | `issue`, `spec` (pinned link), `requirements`, `criteria`, `decisions` | One reference for all rows. Use existing criterion IDs or story/scenario anchors within the pinned revision. |
| Slice | `id`, `title`, `scope`, `requirements`, `owns` (criterion → expected result), `depends_on`, `checks` | Local IDs are not issue numbers or assignees. Dependencies reference distinct existing slices. |
| Check | `criteria`, `action`, `result` | Can cover a cross-slice criterion without a sole owner. Additional checks may verify an owned criterion. |
| Choice | `id`, `presented`, `scope`, `consequences`, `premises` (including answered limits), `options`, `evidence` | Use a stable Q ID and original human source. Current `SIZE` finding, revision and pass are evidence, not identity. Approval is never part of the choice. |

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
