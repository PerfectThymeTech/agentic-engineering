# Feature Specification: Save a cycle whose answers end the sparse context

**Issue**: #381

**Feature Branch**: `marvinbuss-fix-sparse-handoff`

**Created**: 2026-12-27

**Status**: Draft

**Input**: Issue #381, "A Workbench cycle can no longer be saved when its answers end the sparse context"

Restores FR-003 of `specs/233-cowork-research-shared-saves`: a cycle that
began with minimal design information can be committed after its ordinary
review, integrity and confirmation checks.

## Observed and expected

**Observed**: A cycle starts with little evidence, and the post-discovery
handoff records `discovery` and `sparse: true`. The answers of the
clarification then supply enough evidence, so `assess` reports
`sparse: false`. From then on `cycle preflight`, `cycle handoff`,
`cycle commit` and the last `review outcome --write` stop with:

> record the effective mode and sparse flag at the post-discovery handoff

Following that message fails too: `assess --handoff` answers "record the
handoff before creating decision points", although there is no decision point.
No command recovers the cycle.

**Expected**: The operator records the handoff again with the command that the
message names, and the cycle can be reviewed, handed off and committed with all
its answers.

```sdd-scope
{
  "repair": true,
  "expected": "A cycle whose answers end the sparse context can be reviewed, handed off and committed with all its answers after the handoff is recorded again.",
  "source": {
    "kind": "spec",
    "revision": "3be44b53bc8f7e62877c835c64b5df4a9bcbbe6c",
    "reference": "specs/233-cowork-research-shared-saves/spec.md#FR-003",
    "authority": "The ledger of specs/233-cowork-research-shared-saves records approval: approved by marvinbuss, and the specification is merged on the base branch."
  },
  "impact": {
    "internalOnly": {"value": "yes", "fact": "Only checks inside the Workbench tool, its tests and the guidance for its operators change."},
    "intentChanged": {"value": "no", "fact": "FR-003 of issue 233 already requires that such a cycle can be committed; the approval and design rules stay."},
    "interaction": {"value": "no", "fact": "Questions, cards, approvals and their order for the person stay the same; the agent repeats one existing command."},
    "interface": {"value": "no", "fact": "No command, option, output field or exit code is added, removed or renamed; an existing command is accepted again in one more state, and message texts change."},
    "data": {"value": "no", "fact": "The cycle record keeps its schema; the existing mode, sparse, handoff and handoffAt fields are used."},
    "access": {"value": "no", "fact": "Lock, mapping evidence and operator checks are not touched."},
    "security": {"value": "no", "fact": "No trust boundary, credential or external call is involved."},
    "privacy": {"value": "no", "fact": "No personal data is added, moved or published; tests use synthetic data."},
    "breaking": {"value": "no", "fact": "Every cycle that can be saved today can still be saved; existing records are read unchanged."},
    "destructive": {"value": "no", "fact": "Nothing is deleted from a record; refreshing a handoff keeps answers, evidence and reviews."},
    "irreversible": {"value": "no", "fact": "The change is limited to one tool file and guidance, and reverting the commit restores the earlier behavior."}
  }
}
```

## Acceptance criteria

- **AC-001**: Given a cycle with a sparse handoff whose answers end the sparse
  context, when the operator records the handoff again and reviews the cycle,
  then the summary and the commit succeed and all answers are in the record.
  Until then, resuming the cycle names the refresh as the next step.
- **AC-002**: Given the same cycle after two reviews, when the last review is
  recorded before the handoff was refreshed, then it is refused without using
  up a review, and the message names the command that works. After the refresh
  the last review is recorded, including a finding it no longer detects, and
  the cycle can be committed.
- **AC-003**: Given a cycle that was prepared as an early brief or stopped at
  the first-call question limit, when its answers end the sparse context and
  the handoff is refreshed, then the cycle can be committed as an ordinary
  cycle and the recorded stop stays valid.
- **AC-004**: Given a handoff that no longer fits the evidence, when the first
  decision point of the cycle is added, then it is refused and the message
  names the same command. A cycle can't get into a state where its first
  decision point can never be saved.
- **AC-005**: Given a cycle that created a decision point, when the handoff is
  recorded again, then it is refused and the stored handoff stays unchanged.
  Repeating the command without new facts changes nothing.
- **AC-006** (opposite direction): Given a handoff with enough evidence, when
  evidence is withdrawn and the context becomes sparse, then a cycle without
  new decision points can refresh the handoff and be saved as discovery. A
  cycle with new decision points stays refused until current evidence is
  restored or the cycle is discarded, and the message says so.
- **AC-007**: The skill, its mode pages, the guides and the tool describe the
  same order: handoff after discovery, clarification, handoff again if the
  context changed, then options or review.

### Protections that stay

- No target design while the context is sparse.
- A first design only from a `candidate-design` handoff with full L2 coverage.
- No changed handoff once the cycle has created decision points.
- A pending cycle from another build is refused.

## Scope and non-goals

- No migration for a cycle that is already stuck. It belongs to an earlier
  build, is refused on purpose and starts again from its idle record.
- No change to the sparse threshold, the maturity rules, the questions, the
  review limit or the commit steps.
- No new package version, build or installation in this change.

## Decisions

- The handoff is refreshed by the existing command, not silently at the end of
  the clarification. The stored mode decides whether a first design is
  allowed, so it has to change at one visible step.
- "Decision points exist" means decision points that this cycle created, as
  today. Decision points of earlier cycles never blocked a handoff.
