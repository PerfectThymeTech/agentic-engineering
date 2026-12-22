# Data Model: Ready converged SDD bug drafts automatically

No stored data changes. The feature changes one derived value and one
enumerated value.

## Closing issue request type (derived)

| Field | Source | Rule |
| --- | --- | --- |
| labels | `GET issues/{n}/labels` (all pages) | Read once per sweep and once per candidate check |
| eligible | `readiness.eligible_request(labels)` | `("sdd:feature" in labels or "bug" in labels) and "assess:idea" not in labels` |

- A label read that fails or is incomplete raises the existing unavailable
  error, so nothing is promoted or published.
- Phase labels (`sdd:triage`, `sdd:specify`, and so on) don't affect the
  result.

## Readiness handoff kind (enumeration)

`notify.Handoff.kind` gains `issue`, a member of `MANUAL_REASONS`.

| Kind | State | Next actor | Valid PR state |
| --- | --- | --- | --- |
| `issue` | Manual action required | Maintainer | draft |

The kind uses the existing state transitions:

- A held draft (`sdd:hold-ready` or a human return to draft) renders as
  `hold` or `return` through `status_block.current_handoff`, as for every
  other manual kind.
- Once the issue becomes eligible, the next sweep replaces the handoff
  with whatever the normal path yields (`checks`, `ready` and so on).
- `saved_handoff` and `tracked_notice` reconstruct `issue` from its
  canonical marker, with no special case.
- The `issue` kind is never valid on a ready pull request. A draft that
  becomes ready while `publish_handoff` writes the `issue` handoff keeps
  that region with no second write, no stored state and no tracking
  notice; the sweep summary reports it (research R7). It stays until a
  maintainer removes it or a later status refresh rebuilds the block.
