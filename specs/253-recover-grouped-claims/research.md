# Research: Recover failed grouped review claims

All reads were bounded, read-only and scoped to #224 or its triage runs.
No identities, comment bodies or codes are recorded here.

## R1. What stopped #224 (diagnosis)

**Decision**: Treat the incident as a correct refusal with a missing reason,
followed by a retirement that the available evidence could not justify.

**Evidence** (21 December 2026, UTC; REST events/starts, GraphQL
labeled events/starts; harness `7f46fc7`, PR head `662e563`):

| Time | Reader | REST | GraphQL | Local #224 events since previous row |
| --- | --- | --- | --- | --- |
| 00:39:28 | [Claiming sweep job](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50696814941/job/156444760900) | 678/24 | 77/52 | 927 events, 52 starts before this read |
| 00:39:42–44 | Claim written; [triage run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50702311748) created | | | none |
| 00:44:55 | Lock acquired | | | 1: acquisition |
| 00:46:28 | [Locked snapshot](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50702311748/job/156454472323) | 678/24 | 78/53 | |
| 00:50:42 | [Preparation](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50702311748/job/156456653519) refused | 678/24 | 78/53 | none |
| 00:56:51 | Lock released | | | 1: release |
| 02:36:45 | [Sweep](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50715418252/job/156495421057), no rotation | 678/24 | 78/53 | |
| 07:57:51 | [Refresh](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50755571939/job/156622244528) rotated | 679/24 | 78/53 | 1: cross-reference |

- The refusal at `validate_group` covers five short-circuited checks:
  selection, claim, response, "exactly one REST start since the claim",
  and original. No log records which one failed.
- REST did not change through the only two new events, the acquisition
  and release, while GraphQL gained the acquisition. REST later gained
  the cross-reference. Preparation could have seen the acquisition only if
  one earlier visible start vanished with no change in either total. The
  start-count check therefore very likely saw zero.
- Selection, claim and response cannot be shown to have passed at 00:50.
  The only #224 triage run in the window had finished by 01:02. The 02:36
  sweep, inside the window, did not rotate. That fits a selection that was
  still valid with no visible start since the claim. The alternative
  requires the 07:58 extra event to be a long-hidden release rather than
  the new cross-reference.
- Before the claim, hosted REST was missing 249 of 927 events and 28 of 52
  starts. Routine coverage still reported complete because #215 checks only
  decisive reply boundaries for resolved threads.
- Attempt 1 only. Preparation failed, so the agent and `safe_outputs` were
  skipped; the finish job released the lock. The 07:58 rotation was safe in
  outcome, but its lock view could not prove it.
- The hosted omission itself belongs to #241. Its cause is not established here.

**Alternatives considered**: Attributing the failure to #185 or #237, to
token visibility or to pagination. Rejected: none of these is supported by
this evidence.

## R2. Two-source lock sequence per claim

**Decision**: Compare the ordered lock-label acquisitions and releases from
the verified REST timeline and from a GraphQL query for both
`LABELED_EVENT` and `UNLABELED_EVENT`, by kind, node identity and UTC
second. Selection compares only the latest lock event; preparation,
publication and recovery compare everything since the claim time
(inclusive).

**Rationale**: Locally the REST `node_id` and GraphQL `id` of all 53
acquisitions matched one for one, so identity is comparable. Comparing
the events since the claim catches the incident and a hidden second start.
It does not require unrelated history to match. Checking the latest event
at selection prevents a claim that preparation would refuse.

**Ownership**: Triage rounds for a PR share the concurrency group
`sdd-review-triage-<PR>` with `cancel-in-progress: false`, so only one
round runs at a time. Preparation and publication run inside the round
whose lock job added the label. Before claiming, the sweep requires no
queued or active #N triage run. One acquisition since the claim, still
held while that round runs, is therefore that round's. A second
acquisition or a release since the claim breaks the argument and is refused.

**Alternatives considered**:
- Count comparison: rejected. Offline, identical 24/53 totals both passed and failed.
- GraphQL only: rejected; it changes trust (#241 FR-002, #247 hold).
- Full-history equality: rejected; it blocks on old, unrelated omissions (spec FR-002).
- Extending the existing labeled-only routine query: rejected; it would change #215's diagnostics.

## R3. Binding the run and proving that publication never started

> Superseded in part by [R10](#pr-266-review-findings): the binding step shows only that a run received *some* locator. It is not a binding to this claim.

**Decision**: For every #N triage run created at or after the claim time,
list the jobs of every attempt (`/actions/runs/{id}/attempts/{n}/jobs`).
A run is *grouped* when a job's step "Bind the original grouped response
to the locked threads" ran. Publication started when the `safe_outputs`
job ran in any attempt. Missing or incomplete job data is
`run_unverifiable`.

**Rationale**: In `.github/workflows/sdd-review-triage.md`, replies,
resolutions, pushes, labels and the round comment are safe outputs, and
for a grouped run `safe_outputs` runs only after the agent succeeds and on
the snapshot's attempt. The binding step runs only with `decision_id`.
The sweep's per-PR job already has `actions: write`. The run record has no
inputs (observed), so the step is the only binding signal available without
new writes.

**Alternatives considered**:
- Parsing logs: rejected; large, retention-limited, mixed with agent text.
- Activation artifacts: rejected; requires downloads and an unpinned format.
- Timing near the claim: rejected; correlation is not proof.
- Recording the run in the index: rejected; changes the claim timestamp used
  as the lock watermark, and adds a write.

## R4. Effects beyond the jobs record

**Decision**: Also scan every thread for a triage reply, by the trusted
bot only, that cites the claimed response's link. Any such reply blocks
recovery as `publication_possible` unless the round completed successfully.

**Rationale**: The spec says a skipped publisher alone is insufficient.
Grouped audit lines and handoffs always cite the source link. Human quotes
do not count.

## R5. Status line and surfaces

**Decision**: One line, `Grouped decision <stage>: <code>. Next: <actor>. <action>`,
in the failing step's `::error::` and in the sweep's per-PR row (Q2).
Stages are `selection`, `preparation`, `publication` and `recovery`.

**Alternatives considered**: Editing the index to show failure. Rejected:
it changes the index's update time, which is the claim watermark (FR-004).

## R6. Recovery trigger and completed rounds

**Decision**: Recovery runs in the existing claim branch of
`grouped_decision`, so any eligible routine or targeted sweep performs it
(Q1). A grouped run whose `safe_outputs` succeeded keeps today's immediate
rotation (FR-006).

> Revised by Q18 A (R10): the claim branch never retires a failed claim; it
> waits or names the reset. Q1 is superseded. Completed rounds still rotate,
> after the index reread.
>
> Revised again by Q23 A (R11): a completed round no longer rotates. The
> claim stays, nothing is written and the status is `rotation_unproven`.

## R7. Manual reset

**Decision**: Document index deletion as the reset (Q4).

**Evidence**: Offline, after deletion, preparation and publication refused
the old claim. The next sweep posted a new code and the old response was no
longer selectable. [GitHub's documentation](https://docs.github.com/en/communities/moderating-comments-and-conversations/managing-disruptive-comments#deleting-a-comment)
says anyone with write access can delete PR comments, and that deleting one
adds a timeline event. The timeline reader must therefore accept that event.

**Alternatives considered**: A new command (rejected by Q4: adds an
authority path). No reset (rejected by Q4: can block indefinitely while #241 is open).

## R8. Bounds

**Decision**: Lock-event reads are capped at 10 requests of 100 and run
under the existing read deadline. When the tenth page still reports more,
the pager stops before an eleventh request and the read is
`lock_incomplete` (E7). Jobs
listings use `per_page=100` and must match `total_count`.

## R9. Overlap with work already underway

| Work | Relation |
| --- | --- |
| #241 / #247 | Fixes the hosted history. #253 depends on neither; affected claims stop with `lock_disagrees` |
| #180 / #250 | Owns publication recovery. #253 stops at any possible publication |
| #181 / #249 | Escalation and budgets; no shared change |
| #252 | Repair authority; no shared change |

## R10. PR #266 review findings

<a id="pr-266-review-findings"></a>

Nine review threads on #266 were escalated by the review triage at head
`c0823e7` (rounds 1–5). This table maps each one to the revised
requirement, its answer and the task that delivers it. Until the revision
is approved and implemented, the implementation on the branch is not the
approved design.

| ID | Thread root | Finding (sanitized) | Revised requirement and answer | Artifacts and task |
| --- | --- | --- | --- | --- |
| E1 | 5005803594 | Retirement rereads only the index; a triage round can start meanwhile (separate concurrency groups) | FR-005 exclusive control through the final check and write; Q18; Q18 A: no automatic retirement; exclusivity is #267 | spec FR-005, plan 3, recovery-rules row 12, T010, T013 |
| E2 | 5005803702 | An unclassifiable run whose publisher *succeeded* does not block rotation | FR-005 publication proof for runs of unknown kind; FR-006; Q19; Q19 A | spec FR-006, plan 3, recovery-rules row 4, data-model, quickstart 18–19, T010, T013 |
| E3 | 5005803759 | The binding step proves some `decision_id`, not this locator; a stale dispatch qualifies | FR-002 binding definition; FR-005; Q18; Q18 A; only a successful publication binds | spec FR-002/FR-005, R3 note, recovery-rules notes, data-model, T010, T013 |
| E4 | 5005833167 | Recheck for competing writers at the write boundary; the sweep slot excludes no event-triggered triage | FR-005; Q18 (same decision as E1); Q18 A (as E1) | as E1 |
| E5 | 5005833178 | No lock event is tied to the grouped run; an inline round's pair can stand in | FR-002 run, attempt and lock pair binding; Q18; Q18 A; lock result never proves ownership | lock-sequence note, plan 1, recovery-rules, T010, T013 |
| E6 | 5006591144 | An unreadable final index reread leaves no status | FR-004 one line per stopped decision; FR-006 unreadable versus verified replacement; FR-006 reread outcomes | grouped-status `index_unreadable`, recovery-rules reread, quickstart 13 and 17, T010, T013 |
| E7 | 5006591160 | The pager fetches page 11 before the ten-page cap trips | FR-002 bounded read before request 11; FR-002 cap before request 11 | plan 1, lock-sequence, R8, quickstart 16, T011 |
| E8 | 5006591167 | The original-response lookup runs before the claim branch; failures abort recovery or escape at selection | FR-005 spent claims on recovery evidence alone; FR-003 unreadable original at selection; Q20; FR-005 recovery evidence only; Q20 A | plan 5, grouped-status, recovery-rules preamble, quickstart 10 and 20, T010, T012 |
| E9 | 5006825525 | Same as E3 (round 5) | FR-002, FR-005; Q18; Q18 A (as E3) | as E3 |

**Verified facts (read-only, at `c0823e7`)**:

- The triage `run-name` is `SDD review triage: PR #N`. The REST run record
  has no dispatch inputs. No existing trusted field names the locator a run
  checked.
- Triage serializes per PR (`sdd-review-triage-<N>`, no cancel in progress).
  The sweep's per-PR job uses `sdd-triage-sweep-pr-<N>`. Triage's opening
  step adds the lock label with no check that it is free, so the label is
  not a mutex the sweep could share.
- The live-decision check runs inside `safe_outputs`, before publication,
  and refuses a locator that differs from the live claim. A grouped run
  created after the claim, with `safe_outputs` successful and the index
  unchanged since the claim, is therefore bound to this claim. This keeps
  completed-round rotation provable. A failed run before publication has no
  equivalent proof.
- Repository rules require any `.github/` change to land in a dedicated pull
  request, not in this feature.

**Consequence**: Under the current contract, automatic retirement of a
failed-before-publication claim cannot meet FR-005. Q18 A (answered by
`marvinbuss`, P794f0d69) retains the claim with the manual reset and moves
automatic retirement to
[#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267).
Q19 A and Q20 A settle E2 and the selection part of E8. The revised plan,
contracts and tasks T010–T014 carry every finding. The alternatives R3 rejected (logs,
timing and recording the run in the index) remain rejected as proof on
their own. Recording the dispatched run in the index binds the run but not
its lock pair, and gives no exclusive control.

## R11. Completed-round index write (Q23)

<a id="completed-round-index-write"></a>

**Decision**: Never rewrite a claimed index. A completed grouped round
keeps its claim, makes no index read-back or write and reports
`Grouped decision recovery: rotation_unproven` with the manual step:
confirm the round's replies, then delete the decision index so the next
sweep posts a fresh one. Answer: Q23 A by `marvinbuss`
([PR #266 comment 7942986301](https://github.com/PerfectThymeTech/agentic-engineering/pull/266#issuecomment-7942986301),
presentation Pf7ad17c9). This replaces the R10 E6 reread outcomes: with no
write there is nothing to reread, so `index_unreadable` goes.

**Evidence (read-only, at `c9fcd11`)**:

- GitHub's issue-comment update (REST `PATCH /issues/comments/{id}` and
  GraphQL `updateIssueComment`) has no conditional or versioned form, so a
  reread followed by a write can overwrite a person's edit made in between
  (review finding E5009900275).
- The only automated index writer is the sweep's `--sweep-one` job in the
  per-PR concurrency group `sdd-triage-sweep-pr-<N>`; review triage never
  writes the index. That serializes automated writers but not people.

**Alternatives considered**: B, rotate only inside the `--sweep-one`
concurrency group and accept the hand-edit window as a risk. Rejected by
Q23: it can still overwrite a newer decision. Exclusive coordination for
automatic handling stays with
[#267](https://github.com/PerfectThymeTech/agentic-engineering/issues/267).

**Boundary**: Writing the claim to an unclaimed index on dispatch (FR-001,
from #154) is unchanged; Q23 covers claimed indexes only.

**Later review findings (rounds 10–12)**:

| ID | Finding (sanitized) | Outcome | Artifacts and task |
| --- | --- | --- | --- |
| E5009710492 | A recovery-blocked claim might reach the dispatch path and replay a consumed grouped decision | No path: offline regression `test_consumed_grouped_command_never_drives_a_later_inline_dispatch` (commit c9fcd11) | T013 behavior, regression kept |
| E5010131829 | A skipped binding step in one attempt masked an unclassified publishing attempt | Fixed per attempt (commit e4f2d42); contract row 4 and data-model `RunEvidence.grouped` aligned | T013 behavior, regressions kept |
| E5009900275 | The completed-round reread and PATCH are not atomic | Q23 A: no claimed-index write at all | spec FR-006, plan 3, recovery-rules row 5, grouped-status `rotation_unproven`, quickstart 12, 13 and 17, T015, T016 |
| Quickstart 13 | After a person edits a completed claim's index, the sweep reports `waiting`, then `run_missing`, not `rotation_unproven` | Maintainer chose A ([PR #266 comment 7947799111](https://github.com/PerfectThymeTech/agentic-engineering/pull/266#issuecomment-7947799111)): keep `claimed_at` as the index `updated_at`; quickstart 13 covers only an unedited index and quickstart 21 the edited one; zero writes either way | quickstart 13 and 21, recovery-rules notes, T015 regression unchanged |
