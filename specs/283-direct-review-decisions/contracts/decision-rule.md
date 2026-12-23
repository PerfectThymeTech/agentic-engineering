# Contract: Direct decision rule

Status: proposed by #283. It replaces the round-start attribution in
[`specs/215-fix-review-history/contracts/review-history.md`](../../215-fix-review-history/contracts/review-history.md).
For selection, it also replaces the lock-sequence checks in
[`specs/253-recover-grouped-claims/contracts/lock-sequence.md`](../../253-recover-grouped-claims/contracts/lock-sequence.md).
Those checks stay in force for preparation, publication and recovery.

## Readers

All six entry points call one function, `triage_sweep.finding_state`,
from the trusted harness at the default-branch revision:

| Reader | Entry point | Uses |
| --- | --- | --- |
| SDD gates | `triage_sweep.py --count-review-threads` | `unresolved`, `escalated`, `escalated_ids` |
| Sweep | `--sweep-one`, `--resolve` | dispatch on `follow`; `sdd:needs-input` on `human` |
| CI recovery | `ci_recovery_github.py` | blocks while any finding isn't `handled` |
| Triage pre-check | `triage_sweep.py --precheck` | `needs_triage` |
| Locked snapshot | lock job → `finding_state` per thread | `threads.json`, `inline_guards`, `decision_line` |
| Publication | `--prepare-group`, `--verify-decisions` | accepts or refuses each guard and reply |

No reader requests lock history to decide a finding's state. The live
`sdd:review-triage` label stays the round's mutual exclusion. Grouped
selection only checks that the label is absent. Preparation, publication
and recovery keep `claim_lock_check`.

## Link lines

A trusted triage reply that acts on finding `E<root>` carries one link,
which may be written on more than one line when every line names the
same decision:

| Line | Links |
| --- | --- |
| `Decision E<root>: [decision](<pr-url>#discussion_r<id>)` | an inline decision in this thread |
| ``Decision E<root>: <action> by `<login>` ([source](<pr-url>#issuecomment-<id>))`` | a verified grouped command naming `E<root>` |
| ``Handoff E<root>: [decision](<url>) on `<branch>` at `<sha40>` `` | the decision handed to the original branch |
| `💬 **Explained** ([question](<pr-url>#discussion_r<id>)):` (prefix) | the `triage: explain` question |
| `Decision E<root>: none` | nothing: the reply acted on no human decision |

Publication rejects a reply that has no link line, links a decision
other than its guard's, or carries lines that conflict (FR-003). The
snapshot supplies the exact line as `decision_line`.

## Rule

`finding_state(thread, decides, grouped)` evaluates these steps in
order. The first match wins:

1. If the read is incomplete or a reply's author or trust can't be
   established, raise `HistoryIncomplete` (stop, FR-009).
2. D is the newest valid decision (inline or verified grouped) for
   `E<root>`. With no D:
   - the latest trusted reply is an escalation → `human(escalated)`;
   - an open thread has no trusted reply → `follow(None)`;
   - otherwise → `handled`.
3. If the root or the latest escalation was edited after D →
   `human(stale)`.
4. L is the latest trusted reply after D whose link set is `{D}`.
   - If D was edited after the first such reply → `human(edited)`.
5. With no L:
   - any later trusted reply is legacy → `human(legacy)`;
   - a second escalation that acted on no decision (`none`) reopens the
     finding → `human(escalated)`, even if D has no outcome yet;
   - otherwise → `follow(D)`.
6. If the latest escalation was written after D and isn't L itself →
   `human(escalated)` (a new occurrence), even if L came later.
7. If L is an escalation (with or without a handoff) → `human(handoff)`
   or `human(escalated)`.
8. If D is `explain` and L answers it: `human(escalated)` if an
   escalation precedes D, otherwise `handled`.
9. If L carries the evidence D's action requires (see the
   [data model](../data-model.md#outcome-receipt)) → `handled`.
   If D's action is `apply` (inline or grouped) and L carries no
   verified fix (for example, only a request, an acknowledgment or a
   `Not applied` line) → `follow(D)`:
   the same decision stays pending (US1 scenario 4). An inline D is
   carried out by a later round and no person decides again; a grouped
   D needs a fresh claim (below). Otherwise → `human(unproven)`.

A grouped decision is carried out only through its own validated claim,
which gives the agent the verified `grouped` payload (author, reason,
audit). Once a claimed round has published, `follow` with a grouped D
(a target it didn't reach, or a linked grouped apply without a verified
fix) stays pending but is never replayed: no reader starts a round for
it, the snapshot shows it without an action, a decision or a guard, and
the SDD gates summary links it and asks for a fresh grouped or inline
decision ([P283c Q13: B](https://github.com/PerfectThymeTech/agentic-engineering/pull/284#issuecomment-8006715757)). The state itself is unchanged.

A request to apply is never proof of a fix. An unproven apply reply
still counts as L for steps 4–8: an edit to D after it makes the
finding `human(edited)` (FR-007), and a newer decision, a stale root
or a new escalation still wins. A thread resolution, a label, a
marker or an index entry is never a decision or a receipt.

## Revalidation and repeat delivery

- The snapshot records, per guard: `source` (the D URL), `action`,
  `edited` (D's `lastEditedAt`), `root`, `thread`, `resolved`, `head` and
  `branch`.
- Publication re-reads the PR and recomputes `finding_state`. A guard is
  publishable only while the state is still `follow`, with the same
  `source`, `action` and `edited`, and the head and branch are
  unchanged. Otherwise nothing that relies on the old decision is
  published, and the newer decision stays `follow`.
- A second delivery of the same dispatch finds D already linked with
  an outcome (steps 7–9: `handled`, a handoff or an escalation) and
  publishes nothing. A linked apply reply without a verified fix is
  not an outcome: D stays `follow`, its guard stays publishable, and a
  later reply that links D with a verified fix handles it. For a grouped
  D that later reply needs a fresh claim (step 9, Q13).

## Examples

### Inline

```text
E901 (Copilot) "Null check missing in parse()"
  🙋 Escalated: … (github-actions, sdd-review-triage footer)    → human(escalated)
  @maintainer: triage: apply                                     → follow(#discussion_r905)
  Applied in abc1234…                                            (github-actions)
  Decision E901: [decision](https://github.com/o/r/pull/7#discussion_r905)
  Evidence: passed at `abc1234def56`: unit tests                 → handled
```

A second maintainer reply `triage: reject -- not needed`, posted while
the round ran, would be newer than r905. It stays `follow` until a
reply links it.

### Grouped

The index lists E901 and E902 at code `@1a2b3c4d5e6f`. In PR comment
4400, the maintainer posts `triage: apply E901 E902 @1a2b3c4d5e6f`.

E901's reply (handled):

```text
Applied in fix(parser): guard the null input.
Evidence: passed on matching patch: the parser regression passed.
Decision E901: apply by `maintainer` ([source](https://github.com/o/r/pull/7#issuecomment-4400))
```

E902's reply (needs a human: handoff):

```text
🙋 **Escalated:** The workflow change cannot be pushed by triage.
Handoff E902: [decision](https://github.com/o/r/pull/7#issuecomment-4400) on `feat` at `0123456789abcdef0123456789abcdef01234567`
Decision E902: apply by `maintainer` ([source](https://github.com/o/r/pull/7#issuecomment-4400))
**Recommended:** Land the workflow change on this branch.
**Evidence:** The regression still needs to pass on the resulting revision.
Maintainer: after the fix lands on this branch, reply `triage: apply` here to recheck.
```

Each finding is decided by its own reply. E902's handoff doesn't affect
E901's outcome (grouped partial completion). Had the round ended before
replying in E902's thread, E902 would stay `follow` with the grouped
decision, never replayed, and the gates summary would link it for a
fresh grouped or inline decision (Q13).

### Legacy

```text
E801 (Copilot)  🙋 Escalated (2026-11, legacy)
  @maintainer: triage: apply                  (r810)
  Applied in …  Evidence: passed …            (legacy reply, no link line)  → human(legacy)
```

The maintainer sees a link to E801 and one action: reply `triage: apply`
(or another decision) in the thread, or name `E801` in the grouped
index. The next trusted reply links that fresh decision, and E801
becomes `handled`. No other finding changes.

## Removed

| Removed | Where | API calls it made |
| --- | --- | --- |
| `lock_times`, `decisive_boundaries`, round logic in `awaited_decision` / `pending_escalation`, `blocked_fix`, `verified_recheck`, `locks` parameters | `tooling/ci/triage_sweep.py` | — |
| `LABELS_QUERY` read in `_read_review_history`; "missing round start", "round starts disagree" | `tooling/ci/triage_sweep.py` | GraphQL `timelineItems` label events |
| Round starts from the REST timeline's `labeled` events | `tooling/ci/triage_sweep.py`, `ci_recovery_github.py` | (the REST timeline is still read for comments) |
| `edited >= max(locks)` | `validate_live_decisions` | — |
| JavaScript pre-check (`starts`, `labelsQuery`, `check`, `groupSource`, `groupCompleted`) | `.github/workflows/sdd-review-triage.md` | GraphQL label `timelineItems`, issue timeline |
| Snapshot rule copy (`locks_q`, `round_start`, boundaries, corroboration) | `.github/workflows/sdd-review-triage.md` | GraphQL label `timelineItems`, issue timeline |
