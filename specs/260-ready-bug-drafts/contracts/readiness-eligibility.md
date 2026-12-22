# Contract: closing-issue eligibility and the ineligible-issue notice

## `readiness.eligible_request(labels) -> bool`

- Input: an iterable of the closing issue's label names.
- Returns true if and only if `sdd:feature` or `bug` is present and
  `assess:idea` is absent.
- Pure, with no I/O. `readiness_github.candidate()` and
  `readiness_github.sweep()` both call it (FR-002).

## `candidate()` outcome

| Closing issue labels | Outcome |
| --- | --- |
| `sdd:feature` | Continues (unchanged) |
| `bug` (with any phase labels) | Continues, with identical later checks |
| `sdd:feature` + `bug` | Continues once |
| none of the above, or any set with `assess:idea` | `Ineligible("Expected an eligible SDD request issue")` |

## `sweep()` outcome for a same-repository `copilot/*` PR with a valid, approved and converged ledger

| PR | Closing issue | Summary | PR status handoff | Promotion |
| --- | --- | --- | --- | --- |
| draft | eligible | as for a feature today | as for a feature today | as for a feature today |
| draft | ineligible | **Manual action required** · `<head12>` · the `issue` guidance | same notice, plus the tracking record | none |
| draft, held | ineligible | **Held** notice | **Held** notice | none |
| draft with an unresolved reserved or disputed attempt | ineligible | existing `uncertain` or `disputed` notice | same | none |
| ready | ineligible | nothing (unchanged) | unchanged | n/a |
| draft made ready after the pre-write read, before or during the `issue` PATCH | ineligible | nothing when the cleanup is verified; otherwise the race line below | the handoff region from before the write (or none), with every other concurrent edit kept; left as found when ownership can't be confirmed | none; no tracking notice |

Unchanged silent cases (FR-006): closed PRs, non-`copilot/*` heads not
authored by Copilot, `sdd:exempt`, PRs without a valid ledger (keeps the
existing **Waiting for evidence** rule for tracked PRs and design stops),
and paused (unconverged) ledgers.

### Publication race cleanup (`status_block.publish_handoff`)

Applies only when the original handoff kind is `issue` (including its
`hold` or `return` rendering) and the read after this call's PATCH shows a
ready pull request. The cleanup:

- requires the same number, open state, repository, head SHA and closing
  issue, exactly one status region and handoff region, and a handoff
  region equal byte for byte to the one this call wrote;
- replaces only that region with the pre-write body's handoff region, or
  removes it when there was none, never the whole body;
- writes only if a fresh read matches the post-write read's revision, and
  verifies the cleaned body with a read after the write;
- never records a tracking notice.

`disputed` and `uncertain` handoffs are never cleaned up. When the last
read shows a draft again, the existing draft fallback prints the `issue`
text to the summary.

Race line (summary only, when the cleanup can't be confirmed):

```text
**Manual action required** · `<head12>` · Maintainer: this pull request became ready while the sweep published the ineligible-issue notice, and the sweep couldn't confirm removing it. Remove that notice from the pull request status if it's still there.
```

## Notice text (`issue`)

```text
**Manual action required** · `<head12>` · Maintainer: verify all prerequisites are met and no holds remain, then select **Ready for review**. The closing issue isn't an eligible SDD request type. Give it the `sdd:feature` or `bug` label without `assess:idea` so the next sweep rechecks.
<!-- sdd-readiness-observation <head> <round> issue draft -->
```
