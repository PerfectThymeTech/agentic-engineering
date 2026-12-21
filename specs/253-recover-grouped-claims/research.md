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

**Decision**: Lock-event reads are capped at 10 pages of 100 and run under
the existing read deadline; exceeding them is `lock_incomplete`. Jobs
listings use `per_page=100` and must match `total_count`.

## R9. Overlap with work already underway

| Work | Relation |
| --- | --- |
| #241 / #247 | Fixes the hosted history. #253 depends on neither; affected claims stop with `lock_disagrees` |
| #180 / #250 | Owns publication recovery. #253 stops at any possible publication |
| #181 / #249 | Escalation and budgets; no shared change |
| #252 | Repair authority; no shared change |
