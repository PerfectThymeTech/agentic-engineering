# Decision records

Keep the current view in `questions.md` with its existing `feature`, `gate`,
`round` and `status` front matter. Preserve links to older revisions in
spec clarifications or `gates.py log` before replacing or superseding a
round. Reload those links even when the current file is not open.

| Record | Required information |
| --- | --- |
| Choice | Feature, stable Q number, decision to make, scope, premises, consequences, prerequisite Q IDs, current options and recommendation with rationale |
| Coverage | Requirement links and every covered finding's pass, ID, severity, location and summary; never use a pass-local ID alone as identity |
| Evidence | Exact answer or binding rule, human author or approver, original link and approved revision, rationale for applying it, matching scope and premises, superseded reference if any |
| Reply | Source and author, feature, stage, presented revision, immutable presentation ID, named Q IDs and individual answers; for live input link the attributed session record and its version |

The same choice keeps its ID when reworded, reordered or reopened. Allocate
new IDs above the highest recorded number, including superseded items.
When older rounds reused numbers, resolve by source revision and scope;
do not guess when a reply has more than one possible target.

## Transitions

- **Ready** if unresolved with all prerequisites satisfied; otherwise
  **blocked** with those IDs. A cycle or unknown prerequisite needs a human
  question about the dependency, not an empty list.
- **Settled** only by applicable evidence. Keep skipped or disputed items
  open. An identical reply is a no-op. A differing answer needs explicit
  replacement of the original or a human resolution of the conflict.
- **Reopened** when a premise, relevant option or evidence changes. Keep
  the superseded version, invalidate dependent answers transitively once,
  and re-evaluate after prerequisites settle. An unrelated revision alone
  does not invalidate an answer. Do not restore dependent answers based
  only on a matching ID.
- **Round status** stays `open` until no unresolved items remain. A replaced
  round is `superseded`, not `answered`. This invalidates its outstanding
  prompts, not independent evidence. Existing gate resets still apply.
- **Presentation identity** stays stable for an unchanged choice across
  unrelated revisions. A changed option mapping or meaning creates a new
  presentation ID, even at the same artifact revision. Replies outside that
  exact presentation are stale or ambiguous and must be surfaced, never
  interpreted against a later option list.
- **Approval** is not reusable evidence. Only a new, attributable response
  to the sole approval prompt for the clean design may authorize implementation.
