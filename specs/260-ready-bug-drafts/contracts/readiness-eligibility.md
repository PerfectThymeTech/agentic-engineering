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
| draft made ready after the pre-write read, before or during the `issue` PATCH | ineligible | the race line below when the write is confirmed; otherwise the neutral line | the `issue` notice this call wrote, left in place (no second write) until a maintainer removes it or a later status refresh rebuilds the block | none; no tracking notice |

Unchanged silent cases (FR-006): closed PRs, non-`copilot/*` heads not
authored by Copilot, `sdd:exempt`, PRs without a valid ledger (keeps the
existing **Waiting for evidence** rule for tracked PRs and design stops),
and paused (unconverged) ledgers.

### Publication race report (`status_block.publish_handoff`)

Applies only to the `issue` kind (including its `hold` or `return`
rendering) once this call has sent its one body PATCH. GitHub has no
conditional write, and no cleanup write is made (P260-a4, Q8: B):

- Each publication sends at most one body PATCH. It never sends a cleanup
  write, never restores an earlier body or handoff and never records a
  tracking notice for the round unless the post-write read confirms a
  draft, as today.
- The PATCH raised or the post-write read failed: the neutral line.
- The post-write read shows a ready pull request: the race line only if
  the revision equals the pre-write snapshot except `draft`, `body` and
  `updated_at`, and the live handoff region, located by the helper
  `with_handoff` uses, equals byte for byte the region this call wrote.
  Otherwise the neutral line.
- The post-write read shows a draft: the existing draft path. A changed
  draft prints the text rendered for its current or held state to the
  summary, with no tracking notice for the old round.
- A pull request already ready at the pre-write read: nothing is written
  or printed (unchanged).

`disputed` and `uncertain` handoffs keep their current behavior.

The race and neutral lines can leave the `issue` notice on a ready pull
request's status. A later SDD gates status refresh normally drops it,
because it rebuilds the handoff from the tracking record, but no refresh
is guaranteed soon and later sweeps stay silent (research R7).

Race line (summary only):

```text
**Manual action required** · `<head12>` · Maintainer: this pull request became ready while the sweep published the ineligible-issue notice, so that notice no longer applies. Remove it from the pull request status; the sweep doesn't remove it.
```

Neutral line (summary only):

```text
**Manual action required** · `<head12>` · Maintainer: the sweep published the ineligible-issue notice but couldn't confirm the pull request afterwards. If the pull request is ready, remove that notice from its status; if it's still a draft, follow the notice.
```

## Notice text (`issue`)

```text
**Manual action required** · `<head12>` · Maintainer: verify all prerequisites are met and no holds remain, then select **Ready for review**. The closing issue isn't an eligible SDD request type. Give it the `sdd:feature` or `bug` label without `assess:idea` so the next sweep rechecks.
<!-- sdd-readiness-observation <head> <round> issue draft -->
```
