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

Unchanged silent cases (FR-006): closed PRs, non-`copilot/*` heads not
authored by Copilot, `sdd:exempt`, PRs without a valid ledger (keeps the
existing **Waiting for evidence** rule for tracked PRs and design stops),
and paused (unconverged) ledgers.

## Notice text (`issue`)

```text
**Manual action required** · `<head12>` · Maintainer: verify all prerequisites are met and no holds remain, then select **Ready for review**. The closing issue isn't an eligible SDD request type. Give it the `sdd:feature` or `bug` label without `assess:idea` so the next sweep rechecks.
<!-- sdd-readiness-observation <head> <round> issue draft -->
```
