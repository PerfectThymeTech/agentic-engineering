---
feature: 254-review-history-diagnostic
gate: clarify
round: 1
status: answered
presentation_id: P254a
---

# Open questions: clarify round 1

**Presentation ID: `P254a`**

Answered: all seven questions were answered by @marvinbuss in
[one reply](https://github.com/PerfectThymeTech/agentic-engineering/pull/257#issuecomment-7909821153)
(Q1: A, Q2: A, Q3: A, Q4: short answer "Compare independently reviewed
aggregate digests", Q5: B, Q6: A, Q7: A) and integrated under
`## Clarifications` in [spec.md](spec.md).

The agent paused because these decisions need a human. Answer them from any
device (GitHub web, GitHub Mobile, VS Code, Copilot CLI, or the Copilot app):

- **On the pull request**, add one comment that starts with `@copilot` and
  names the presentation ID, for example:
  `@copilot P254a Q1: A, Q2: yes, Q6: B, Q7: recommended`.
- **In a live agent session**, answer in chat with the same ID.

Name any or all of Q1–Q7 in one reply, across both groups. Omitted items
stay open. `Qn: yes` or `Qn: recommended` accepts that recommendation. A
short answer allows five words. Write `defer Qn: <reason>` to defer a
low-impact question.

Revision: spec at commit `790766f`
([spec.md](spec.md)). All seven questions are ready; none is blocked or
settled. Issue and pull request prose, including #247's discussion, isn't
treated as a decision for this feature.

## Ready

### Group 1 of 2 (Q1–Q5)

## Q1: #247 contract dependency

**Question:** How should this feature proceed while #247's revised two-level contract isn't yet recorded and approved? ([FR-014](spec.md#functional-requirements))

Why it matters: Building against a contract that may still change risks a
diagnostic that proves the wrong things.

**Recommended:** Option A: Specifying and planning can safely run in
parallel, because neither changes runtime behavior. Blocking the analyze gate
and implementation approval keeps implementation from outrunning the
approved contract.

| Option | Description |
| --- | --- |
| A | Continue clarify and plan now. Block the analyze gate and implementation approval until #247's revised contract is human-approved, then reconcile this spec with it. |
| B | Pause this feature entirely until #247's revision is approved. |
| C | Treat #254's issue text as the contract and reconcile with #247 afterwards. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-001](spec.md#functional-requirements),
[FR-014](spec.md#functional-requirements); [#247 maintainer decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/247#issuecomment-7907034597).
Scope, premises and consequences: the premise is that #247's revision
(FR-007, SC-002 and T008 there) isn't yet recorded. A and B both keep the
#185 hold. C risks rework if #247 lands differently.

## Q2: Pre-check reader equivalence

**Question:** How should the diagnostic run the triage pre-check stage, whose reader is inline JavaScript in `sdd-review-triage.md` rather than the shared Python reader? ([FR-002](spec.md#functional-requirements))

Why it matters: The issue requires reusing pinned trusted reader logic per
stage. A reimplementation wouldn't prove the pre-check stage's behavior.

**Recommended:** Option A: Running the exact trusted bytes is the only
way to prove equivalence without changing the runtime path. A digest
check makes a mismatch visible instead of silent.

| Option | Description |
| --- | --- |
| A | Extract the pre-check script byte-for-byte from the pinned default-branch workflow, check its digest and run it with a read-only client. If extraction or the digest fails, report `equivalence not established`. |
| B | Move the pre-check script into a shared file that both the triage workflow and the diagnostic load. This changes the runtime triage path. |
| C | Diagnose only gates and sweep; always report the pre-check as `equivalence not established`. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-002](spec.md#functional-requirements),
[FR-013](spec.md#functional-requirements).
Scope, premises and consequences: the premise is that the pre-check reads
GraphQL labels first and the REST timeline only when boundaries exist, the
opposite order from the Python reader. B conflicts with FR-013 (no runtime
trust change) and would need its own review. C leaves one Level 1 stage
unverified.

## Q3: Token scopes and effective access

**Question:** Which token scopes may the diagnostic hold, given that the gates and sweep jobs run with pull-request write access but the diagnostic must stay read-only? ([FR-002](spec.md#functional-requirements))

Why it matters: Equal identity and effective access are part of stage
equivalence, but matching write scopes would weaken read-only isolation.

**Recommended:** Option A: Least privilege keeps two barriers (token
scopes and the read-only transport). Equivalence is still checked from
observed read visibility, not from permission declarations.

| Option | Description |
| --- | --- |
| A | Use `GITHUB_TOKEN` with read scopes only. Report a stage's effective access as matching only when the diagnostic demonstrates the same read visibility; otherwise `equivalence not established`. |
| B | Grant each stage's declared scopes, including write, and rely on the read-only transport as the only write barrier. |
| C | Use read scopes only and always report gates and sweep access as `equivalence not established`. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-002](spec.md#functional-requirements),
[FR-009](spec.md#functional-requirements),
[FR-013](spec.md#functional-requirements).
Scope, premises and consequences: the premise is that `sdd-gates.yml`
grants `pull-requests: write` and `issues: write`, the sweep job
`pull-requests: write` and `issues: read`, and the pre-check
`pull-requests: read`. Under A the plan must define how equal read
visibility is demonstrated; if it can't be, A reports what C reports.

## Q4: Private identity reference location

**Question:** Where should the private identity reference live during a hosted run, given that private evidence must stay off GitHub and outputs may hold no identities? ([FR-004](spec.md#functional-requirements))

Why it matters: The comparison needs the reference inside the run, but a
reference in the repository or in outputs would expose identities.

**Recommended:** Option B: An encrypted Actions secret can't be read back
through GitHub, reaches only the run's memory and keeps the repository
free of identities. Choose C if you count any secret as "on GitHub".

| Option | Description |
| --- | --- |
| A | Commit keyed commitments of the reference (no raw identities) after independent review; keep only the key in an Actions secret. |
| B | Keep the whole reference in an encrypted Actions secret; commit only its version and digest. |
| C | Keep the reference entirely off GitHub; hosted runs compare only the two views with each other, and reference agreement stays offline and unverified. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-004](spec.md#functional-requirements),
[FR-007](spec.md#functional-requirements).
Scope, premises and consequences: the premise is that #247's approved
sanitized offline reference (`185-replay-v1`) can't prove live
identities. A reveals which events share values, even without the key.
B needs one new repository secret. C leaves the issue's reference
comparison unproved in hosted runs.

## Q5: Separate written approval for a hosted run

**Question:** How should the diagnostic enforce the separate written approval that every hosted run needs? ([FR-012](spec.md#functional-requirements))

Why it matters: A documented rule that the workflow doesn't check can be
skipped by mistake.

**Recommended:** Option B: It needs no new repository setting, refuses to
start without a verifiable approval and records the link in the run log.

| Option | Description |
| --- | --- |
| A | Gate the job on a new GitHub environment with required reviewers, so GitHub records who approved each run. |
| B | Require a dispatch input linking the written approval; the job verifies a maintainer wrote it for this PR, head and reference version, and that the actor is a maintainer, before any read. |
| C | Both A and B. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-008](spec.md#functional-requirements),
[FR-012](spec.md#functional-requirements).
Scope, premises and consequences: the repository already uses one
environment (`sdd-ci-recovery`) for another purpose; a new environment is a
repository setting that the issue may count as new infrastructure. B's
check is a read and adds requests to the caps.

### Group 2 of 2 (Q6–Q7)

## Q6: Request, page and time caps

**Question:** Which caps and reserves should bound one hosted run? ([FR-006](spec.md#functional-requirements))

Why it matters: The run shares the repository's `GITHUB_TOKEN` rate limit
with normal automation, so an unbounded read could stall reviews.

**Recommended:** Option A: It covers #185's history with a wide margin
and still leaves half the hourly limit for normal automation.

| Option | Description |
| --- | --- |
| A | Per view 20 pages; per stage 60 requests and 3 minutes; per run 200 requests and 10 minutes; stop when REST or GraphQL headroom falls below 50% of the hourly limit; 2 minutes reserved for clean exit. |
| B | Per view 10 pages; per stage 30 requests and 2 minutes; per run 100 requests and 6 minutes; stop below 70% headroom; 2 minutes reserved for clean exit. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-006](spec.md#functional-requirements),
[SC-005](spec.md#measurable-outcomes).
Scope, premises and consequences: the premise is that `GITHUB_TOKEN`
allows about 1,000 REST requests per hour per repository. Hitting a cap
reports `stopped` with a fixed reason, never partial agreement.

## Q7: Output channel and run conclusion

**Question:** Where should the outcomes appear, and what should the run's conclusion mean? ([FR-007](spec.md#functional-requirements))

Why it matters: A failing conclusion or a summary could be read as an
actionable check, which the issue rules out.

**Recommended:** Option A: The run log is the smallest disclosed effect,
and a conclusion that only reflects whether the diagnostic ran safely
can't be mistaken for a verdict on the PR.

| Option | Description |
| --- | --- |
| A | Run log only. The run succeeds when every stage reported an outcome, including disagreement, and fails only when the diagnostic itself couldn't run safely. |
| B | Run log and the job's step summary, with A's conclusion rule. |
| C | Run log only; the run fails on any outcome other than `agree`. |
| Short | Provide a different short answer (5 words) |

Depends on: none. Covers: [FR-007](spec.md#functional-requirements),
[FR-009](spec.md#functional-requirements).
Scope, premises and consequences: a manually dispatched run reports on the
default branch, not on the PR. C makes the conclusion carry a verdict.

## Blocked

None.

## Settled

None.
