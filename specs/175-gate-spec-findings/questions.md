---
feature: 175-gate-spec-findings
gate: converge
round: 19
status: open
---

# Open questions: converge round 19

Answer from any device by commenting on the pull request with `@copilot Q3:`
and your direction. Keep `SDD gates` blocked until its authenticated review
history can be reconciled; do not bypass or replace the missing history.

## Q3: How should the persistent review-history blocker be resolved?

**Question:** Can you provide or restore an authenticated source that reconciles
the `SDD gates` review-history disagreement, or direct a different safe next
step? (FR-005, SC-004)

Why it matters: the required check must not pass while review history is
incomplete, and the available evidence does not establish which round start
is authoritative.

The check was rerun on stable head `29c8e11` after merging `main` at
`beb46bd` (run `50267489646`) and still reports `round starts disagree`:
timeline coverage is 7 pages / 646 events / 12 locks, while labels are
1 page / 67 events / 19 locks. Earlier stable-head runs `50266284674`
(`2f3eb5f`) and `50261284309` (`a8e5c75`) reported the same reason. No
source was found that permits reconstructing or choosing the missing history.

**Recommended:** Option A. Keep the required check blocked until a maintainer
restores or reconciles the original authenticated history, then rerun it on a
stable head.

| Option | Description |
| --- | --- |
| A | Restore or reconcile authenticated history without bypassing the required check, then request a fresh check. |
| B | Provide a different evidence-backed recovery direction that preserves the fail-closed requirement. |

# Convergence round 14

## Answered Q1: Continue recovery work after five passes?

**Question:** Should the agent implement T044–T046 and run another bounded set of convergence passes under the approved scope?

Why it matters: offline replays found three remaining gaps:

- T044: losing the same evidence again after successful reruns left the
  newer PR and queue checks green.
- T045: losing both the reservation and all evaluation artifacts allowed
  a second automatic dispatch while the original review was active.
- T046: with a malformed reservation and missing publication evidence, the
  sweep requested restoration but the required check suggested a fresh review.

**Recommended:** Option A. Fix the three gaps without changing the approved recovery rules or activating enforcement.

| Option | Description |
| --- | --- |
| A | Implement T044–T046, then run another bounded set of passes. |
| B | Give different direction on the remaining gaps. Scope changes reopen the design gates. |

**Answer:** [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7825860841)
at `f453612`. Implement T044–T046 and resume bounded convergence under the
approved scope. Preserve verified history, prevent duplicate dispatches and
give correct recovery guidance in the required check. Keep enforcement off;
no settings or permission changes, live queue trial or PR merge.

# Convergence round 9

## Answered Q1: Continue receipt-backed recovery work?

**Question:** After five passes with remaining work, should the agent implement
T036 and run another set of convergence passes under the approved design?

Why it matters: if the last covered review's manifest expires before a new
review starts, the collector treats the verified receipt as historical only.
The sweep then blocks a retry or push even when the complete original
evidence survives. This differs from losing the receipt itself.

**Recommended:** Option A. Restore the verified history for replacement
without weakening the missing-receipt block or crediting a stale review.

| Option | Description |
| --- | --- |
| A | Implement T036 and run another set of passes under the existing scope. |
| B | Provide different direction on the remaining recovery gap. |

**Answer:** [@marvinbuss chose A](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7824262156)
at `412e7cd`. Implement T036 and resume bounded convergence under the
approved scope. Restore only complete, authenticated history for replacement;
never credit an old review on a new head. No activation, settings or
permission changes, live queue trial, or PR merge.

# Review-history analysis

## Answered Q1: Renewed implementation approval (analysis pass 9)

**Question:** Do you approve the revised spec, plan, and tasks for implementation?

Why it matters: implementation starts only after explicit renewed approval.
This revision adds the pass-8 edit-provenance and legacy-recovery boundaries
plus the exact pinned caller-marker and generated-lock requirements.
Approval does not activate enforcement, change repository settings or
permissions, run a live merge-queue trial, or merge.

| Option | Decision |
| --- | --- |
| A | `@copilot approve` to start implementation |
| B | `@copilot Q1: <requested changes>` |

## Answered Q1: Proof of the latest coordinator edit (analysis pass 8, HIGH)

The [contract](contracts/review.md#publication) and T023 require the latest
reservation edit to be verified as a trusted coordinator update. The existing
`scheduling_record` reads the bot author and body, while `save_reservation`
edits the comment without persisting an independently authenticated binding
between that edit and its workflow run. GitHub's
[comment fields](https://docs.github.com/en/graphql/reference/issues#comment)
include `editor` and `lastEditedAt`, but those identify an actor and time,
not the workflow, run, attempt or validated contents. Multiple workflows may
use the same bot. A recomputable digest or bot editor alone cannot prove the
requested provenance. Without a concrete evidence source and verification
rule, an implementation cannot distinguish a trusted update from another
bot edit.

**Question:** What evidence should authenticate a specific latest coordinator
edit without accepting an unverified edit or weakening the loss-of-evidence
rule?

**Recommended:** A, if an existing or permitted independently authenticated
source can bind the exact comment, content and edit to the trusted
coordinator run and attempt; otherwise B. Neither option is implementation
approval or a new receipt-and-reservation-loss recovery mechanism.

| Option | Decision |
| --- | --- |
| A | Specify the evidence source, creation and verification of the exact edit-to-trusted-run binding, freshness/replay checks and behavior if the proof is unavailable. Revise the design and analyze again. |
| B | Keep records whose latest edit cannot be independently attributed blocked until original authenticated evidence is restored; defer any new edit-attestation mechanism and specify how verified coordinator edits are recognized with existing evidence. |
| Short | Provide another independently verifiable, fail-closed rule. |

**Answer:** B — The reservation comment is lookup aid only. Existing
authenticated publication receipts, source reviews, verified mirror mappings
and disposition evidence must independently bind the exact current record to
repository, PR, revision, request, run and attempt. Bot authorship, editor,
timestamp or recomputable digest is insufficient. If the binding or complete
set cannot be established, require authenticated restoration or remain blocked.
This answer does not approve implementation.

## Answered Q2: Legacy review recovery boundary (analysis pass 8, HIGH)

[US3 scenario 3](spec.md#user-story-3---resolve-or-recover-without-an-inline-anchor-priority-p1),
FR-010 and SC-004 expect a fresh review to recover irreconcilable legacy
evidence without erasing known findings. The revised
[contract](contracts/review.md#recovery-without-a-receipt-and-reservation)
blocks when both an original verified receipt and authenticated reservation
are unavailable. It does not explicitly distinguish loss of evidence from
an earlier verified structured publication from a legacy review that never
had either record. Applying the block indiscriminately could make the
legacy recovery scenario impossible; permitting a fresh review indiscriminately
could erase unknown structured findings.

**Question:** Which boundary should the design use?

**Recommended:** A, if the system can establish that no earlier verified
structured history is being discarded; otherwise keep the case blocked.

| Option | Decision |
| --- | --- |
| A | Apply the pass-7 loss rule to previously verified structured history; retain legacy fresh-review recovery only when it can be established that no such history or outstanding finding is being discarded. Specify the evidence and fail closed on uncertainty. |
| B | Require original authenticated evidence for both cases and revise the legacy-recovery requirement and downstream gates accordingly. |
| Short | Specify another boundary and how it can be verified. |

**Answer:** A — Permit legacy fresh-review recovery only with authenticated
evidence of the original pre-structured workflow revision and publication,
plus proof that no later structured history or open finding is discarded.
Carry every known finding forward. Missing records, age or an empty listing
does not prove legacy status; uncertainty remains blocked.

## Answered Q1: Verifiable recovery evidence (analysis pass 7, HIGH)

At pass 7 the recovery design required an independently authenticated,
complete history checkpoint and an
exact publishing-run-to-review association. It does not identify a surviving
GitHub source or verifier that proves either when both the receipt and
reservation are lost. The existing
[manifest](../../.github/workflows/sdd-spec-review.md) is uploaded before
publication; the separate receipt is produced after review read-back.
Current review and run listings alone cannot establish that deleted entries
are absent from history. A synthetic positive fixture would assume the very
proof that T023 must establish.

**Question:** How should the design establish a usable, independently
verifiable evidence path without weakening the fail-closed requirement?

**Recommended:** A, if a concrete surviving GitHub source and its verification
can be identified; otherwise B. Neither option authorizes implementation.

| Option | Decision |
| --- | --- |
| A | Identify the surviving GitHub evidence and how the coordinator verifies complete coverage and the exact run-to-review association, including deletions and later dispositions; revise the design, analyze again and request approval. |
| B | Keep receipt-and-reservation loss blocked unless the original authenticated evidence is restored; defer any new provenance mechanism to a separately designed change. |
| Short | Provide another independently verifiable, fail-closed source and verification rule. |

**Answer:** B — [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7808931809)
supersedes the earlier option A only when both the original verified receipt
and authenticated reservation are unavailable. Remain blocked until original
authenticated evidence is restored; preserve verified recovery with sufficient
trusted evidence. The same decision requires verification of the latest
trusted coordinator edit, retained mirror and closure evidence, and one
pinned-publisher-compatible renderer. This is not implementation approval.

## Answered Q1: Provenance when the receipt is lost

The approved recovery contract requires a verified publication receipt for
each outstanding finding, but also allows attributed human reconciliation
after publication history cannot establish completeness. If both a finding's
receipt and its authenticated reservation record are unavailable, what
evidence may establish that finding's provenance?

| Option | Decision |
| --- | --- |
| A | Allow an authorized, attributed #154 reconciliation to supply alternative provenance; specify the required source evidence and how to verify it. Revise the design and obtain fresh approval. |
| B | Require the original verified receipt; remain blocked until it is recovered, even after human reconciliation. |
| Short | Specify another verifiable provenance rule. |

No option permits a fresh review alone to erase findings or authorizes
activation, settings changes, a live queue exercise, or merge.

**Answer:** A — [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7807383454)
requires independent coordinator verification of the complete set from
surviving GitHub evidence, including original review and source, workflow
run and attempt, finding content and later dispositions. Persist and verify
the recovered record before re-review; incomplete or conflicting evidence
blocks. This design decision is not implementation approval.

### Answered Q1 (analysis pass 5): Recovery without a complete authenticated record

**Finding:** The revised contract requires a missing, incomplete, untrusted or
over-capacity record to block, but does not define a trusted way to reconstruct
or seed a complete record when the prior manifests or receipts are unavailable.
A fresh review alone cannot prove that it retained findings from the missing
history (FR-005, FR-010; SC-004).

**Question:** Which recovery path should the implementation support when no
complete authenticated reservation record is available?

Why it matters: Without an approved recovery source, maintainers may be left
with a permanent blocker; allowing a fresh clean review to seed history could
silently clear unknown findings.

**Recommended:** Try to restore the complete set from verifiable publication
history first. If that is impossible, allow only an explicit, attributed
human reconciliation through the existing #154 triage process, with the
trusted coordinator recording the complete reconciled set before a fresh
review. If the full set still cannot be established, remain blocked.

| Option | Description |
| --- | --- |
| A | Restore only from verifiable publication history; if unavailable, remain blocked. |
| B | Allow an authorized human to reconcile the complete set through existing triage and have the trusted coordinator persist it before re-review. |
| C | Use A first, then B only after explicit human reconciliation; otherwise remain blocked. |
| Short | Give another recovery rule (10 words or fewer). |

**Answer:** C — @marvinbuss in [PR comment 7802558265](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7802558265):
restore complete history from verifiable publication evidence first. If that
fails, permit only explicit, attributed human reconciliation of the complete
set through #154 triage; the trusted coordinator must persist it before a
fresh review. If completeness cannot be established, remain blocked with
recovery instructions. This answer does not approve implementation.

The prior implementation approval below applied to Phase 7 and does not
authorize this revised design.

## Answered Q1: Renewed implementation approval

**Question:** Do you approve the spec, plan, and tasks for implementation?

Why it matters: Implementation starts only after explicit approval. Earlier
approvals apply to prior designs and do not authorize this revised recovery
path.

**Recommended:** Review the updated recovery contract and Phase 8 regression
cases before approving.

| Option | Comment on PR #185 |
| --- | --- |
| A | `@copilot approve` to start Phase 8 |
| B | `@copilot Q1: <requested changes>` |

**Prior answer:** @marvinbuss approved Phase 8 tasks T020–T022 at analysis
pass 6 in [PR comment 7802943490](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7802943490).
That approval does not cover this revision.

**Answer:** @marvinbuss approved T023–T024 of the revised design after
analysis pass 9 in [PR comment 7810257972](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7810257972).
Implementation is limited to those tasks and does not authorize activation,
settings or permissions changes, live queue exercise, or merge.

## Previous approval (historical)

### Q1: Approve installation before activation

**Question:** Do you approve the revised spec, plan and tasks at [5c1fd07](https://github.com/PerfectThymeTech/agentic-engineering/commit/5c1fd0737b85f96e79f46d94ef8f49cfd9bdf8ba) for implementation?

**Answer:** A — [@marvinbuss approved Phase 7](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7790168711).

Why it matters: approval starts [Phase 7](tasks.md#phase-7-us2--install-inactive-enforce-only-on-opt-in-p1)
on this draft. The [original approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7778636466)
and [round 3 approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7788213836)
predate the [installation decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7789738983).
Analysis pass 4 found no unresolved findings. All 16 checklist items pass.

The [spec](spec.md) and [plan](plan.md) keep pre-install PR and queue
protections unless both `AGENTIC_WORKFLOWS=on` and `SDD_SPEC_FINDINGS=on`.
T017 tests and restores native routing when inactive. T018 blocks on
untrusted or incompatible components when active. T019 verifies both
modes, the three prior fixes and 2 → 2 → 1 → 0 replay offline and checks
normal hosted CI. **Live GitHub enforcement is not verified.** Approval
does not authorize [activation](quickstart.md#separate-maintainer-rollout),
settings changes, a live test PR, enqueue or merge.

| Option | Comment on [PR #185](https://github.com/PerfectThymeTech/agentic-engineering/pull/185) |
| --- | --- |
| A | `@copilot approve` to start implementation |
| B | `@copilot Q1: B` and describe the requested changes |

## Analyze pass 10: T026 legacy recovery evidence

## Answered Q1: Legacy recovery evidence (analysis pass 10)

**Question:** What existing authenticated GitHub evidence and deterministic verification rule should T026 use to prove the exact legacy workflow revision and publication, complete relevant history, and every known finding before a fresh review?

Why it matters: Without that evidence, implementation cannot distinguish
demonstrable legacy state from lost or incomplete structured history without
discarding findings. No unverified positive path will be added.

**Recommended:** A, only if a concrete existing evidence source and verifier
can establish each binding and completeness requirement. Otherwise choose B.

| Option | Description |
| --- | --- |
| A | Identify the existing evidence source and deterministic verifier; update T026/design as needed, rerun analysis, and obtain renewed approval before implementation resumes. |
| B | Revise FR-010/SC-004 and the recovery contract/tasks so irreconcilable legacy reviews remain blocked until original authenticated evidence is restored; a fresh review cannot replace missing history. |
| Short | Provide another evidence-backed, fail-closed boundary. |

T026 and the recovery contract require authenticated evidence that a specific
pre-structured workflow revision published a legacy review, plus a complete
history boundary proving no later structured publication or known finding is
discarded. The current collector authenticates structured review records and
their receipts in `tooling/ci/spec_findings.py`; it has no verifier for a
legacy publication or the completeness of its unstructured findings. The
pre-structured workflow at `ed08b2a^` publishes a free-form review without
the current structured manifest/receipt path. A positive recovery path based
only on bot authorship, a workflow footer, timestamps, a body digest, a clean
review, or a complete-looking current listing would violate the approved
fail-closed boundary.

**Answer:** B — [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7815565199)
directed that irreconcilable legacy reviews remain blocked until original
authenticated evidence is restored. A fresh review, bot identity, timestamps
or a complete-looking listing cannot replace missing history. Preserve known
findings, receipt-backed recovery when sufficient proof survives, and explicit
recovery diagnostics. Do not invent a verifier or assume evidence existed.
This answer does not approve implementation.

## Answered Q1: Citation for the carried review-attempt record (analysis pass 11)

**Question:** How should the task plan cite the complete finding record carried by each review attempt? (C1, HIGH)

Why it matters: The model requires each attempt to carry the last complete
record across reservations, but the implementing task cites the record entity
without identifying the constrained attempt field. The plan-to-model link
cannot be checked unambiguously.

**Recommended:** A, because T020 is the existing implementing task for
persistence and carry-forward.

| Option | Description |
| --- | --- |
| A | Add an explicit `data-model.md` citation to `Review attempt.complete outstanding-finding record` in T020; retain its completed state and rerun analysis and approval. |
| B | Name another implementing task and add the same exact field citation there; rerun analysis and approval. |
| Short | Specify another unambiguous implementing-task citation. |

`data-model.md` defines `Review attempt.complete outstanding-finding record`
and requires carrying the last complete finding record across reservations.
T020 cites `Outstanding-finding record` and implements persistence and
carry-forward, but does not cite the `Review attempt` field itself. Entity
citations do not substitute for the exact constrained-field citation.

**Answer:** A — [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7816912580)
adds the exact `data-model.md` field citation to the existing completed T020.
No requirement or behavior changes, and this answer does not approve
implementation, activation or merge.

## Answered Q1: Renewed implementation approval (analysis pass 12)

**Question:** Do you approve the revised spec, plan and tasks for implementation?

Why it matters: Analysis pass 12 found no unresolved findings. Explicit
approval is still required before implementing the remaining task T026.
The earlier approval for T023–T024 and the answer to the citation finding do
not approve this revision.

| Option | Description |
| --- | --- |
| A | Approve and start `/speckit-implement`. |
| B | Request changes and describe them. |

Approval authorizes implementation only. It does not activate enforcement,
change settings or permissions, authorize a live queue trial, or approve
merge.

**Answer:** [@marvinbuss approved](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7818058160)
implementation at `9a09dde`, with T026 remaining.
