---
feature: 271-checkpoint-code-review
gate: analyze
round: 6
status: answered
---

# Approval question: answered

Review round 6 escalated E5018566993: a checkpoint could request another
Copilot review while Copilot's change request on an unrepaired head was still
outstanding. Your decision changes FR-003, so clarify, plan, tasks and analyze
ran again (clarify round 3 below, analyze pass 6 found nothing else), and
implementation waits for this approval. Answer from any device:

- **On the pull request**, comment `@copilot approve`, or `@copilot Q14: B`
  with the changes.
- **In a live agent session**, answer `approve`, or describe the changes.

## Q14: Approve the change-request request rule

**Question:** Do you approve FR-003's new change-request rule, plan item 11,
data model `Repair`, the contract's `blocked` outcome and task T016?

Why it matters: T016 is the only new work. The approval covers the design
artifacts at the design revision in the pull request status. It doesn't
authorize merging, a live experiment, settings or ruleset changes, thread
closures or a history rewrite.

| Option | Description |
| --- | --- |
| A | Approve: implement T016 as written |
| B | Request changes (describe them) |

What to know before you approve:

- **Rule:** while Copilot's latest decisive review requests changes, both
  requesters stop with `blocked` unless FR-004's comparison of the live head
  against the commit that review covered succeeds and finds a material path.
  Unchanged, ledger-only, missing, rewritten and uncomparable revisions are
  no proof. After a proven repair the pending, deduplication and budget checks
  still apply.
- **Budget notice:** `blocked` comes before `exhausted`, so it never posts
  the budget notice either. The change request already blocks `SDD gates`
  and names the next step, so a second notice would add noise.
- **Unchanged:** coverage still needs a later approval or a dismissal;
  triage's `moved` and `unproven` checks keep their order; CI recovery keeps
  stopping earlier on any outstanding change request; no permission changes.
- **E5019034909:** the recovery job keeps `pull-requests: write`. GitHub's
  permission table lists that permission for posting a pull request's
  conversation comment, and #148's 403 came from `pull-requests: read`.

## Answers

### Design choice for spec review 6465362733

@marvinbuss chose option A for E5021437724 in the live session's `ask_user`
form on 2026-12-22: "Fix it in #273 with a scripted check; I'll ask you to
approve the changed plan line and T003 check." Not
chosen: B, ship the other three repairs, document the duplicate as a known
limitation and fix it in a separate issue; C, remove the fallback, which needs
a spec change and leaves some pull requests without a review at readiness. It
is a design choice, not implementation approval.

### Clarify round 1

The questions and options are in this file at commit `238b202`.

Reply to `P271-c1` (revision `4affed8`): **Q1: A, Q2: B, Q3: A, Q4: A, Q5: A**.

- Author: @marvinbuss, who selected the options in the Project clarification
  form on 2026-12-22. The coordinator session
  `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed them to this session; there
  is no pull request comment to link.
- `decisions.py` settled all five with no reply issues.
- These are clarification choices, not implementation or rollout approval.
- Correction to Q4's premise: timeline events name the requesting account, but
  native ruleset requests show a person's account. Option A still holds
  because automation requests with the workflow token, and the readiness
  request counts as one by position ([FR-007](spec.md#functional-requirements)).

### Analyze round 1

Reply to `P271-a1` (design revision `a57918d`): **Q6: A, Q7: A, Q8: A**. The
questions and options are in this file at commit `c902102`.

- Author: @marvinbuss, who selected the options in the Project analysis form
  on 2026-12-22. The coordinator session
  `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed them to this session; there
  is no pull request comment to link.
- `decisions.py` settled all three with no reply issues.
- These answers direct design fixes. They don't approve implementation,
  publication or rollout.

### Analyze round 2

Reply to `P271-a2` (design revision `c4da8e3`): **Q9: A, Q10: A**. The
questions and options are in this file at commit `4c75fb5`.

- Author: @marvinbuss, who selected the options in the Project form on
  2026-12-22. The coordinator session
  `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed them to this session; there
  is no pull request comment to link.
- `decisions.py` settled both with no reply issues.
- Added direction for Q9: count attempts so that a rerun after a review can't
  recur for the same review ([research R6](research.md#r6-refresh-after-a-clean-review)).
- These answers direct design fixes. They don't approve implementation,
  publication or rollout.

### Implementation approval

Reply to Q11 (design revision `58b8793eb8575b529cd7de8cd160e708a813a40e`):
**A, approve**.

- Author: @marvinbuss, who selected approve in the Project form on 2026-12-22.
  The coordinator session `f757d6ec-331a-4d20-ae2d-591a64c78444` relayed it to
  this session; there is no pull request comment to link.
- It covers local implementation of the nine tasks, including the
  initial-readiness counting exception: initial readiness counts once,
  whichever account it shows. A person's later request isn't counted, also
  after a return to draft.
- It doesn't cover a push, pull request, merge, live experiment or ruleset
  switch.

### Clarify round 2

Decisions on the four review threads escalated in review round 1, from
@marvinbuss in [PR #273 comment 7951744368](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7951744368)
on 2026-12-22. They answer the escalations' questions, not a clarify
presentation, so there is no presentation ID and `decisions.py` wasn't used.

- E5017235565 ([thread](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5017235565)):
  a later technical review error doesn't erase valid independent coverage for
  the same material revision and isn't coverage; earlier coverage never
  overrides a newer outstanding change request, which blocks until superseded
  by a valid approval or legitimately dismissed; dismissed approvals never
  count; keep the ancestry and current-evidence checks.
- E5017285032 ([thread](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5017285032)):
  prove the round's material change from its actual before and after
  revisions, not a nonempty SHA.
- E5017285065 ([thread](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5017285065)):
  coordinate the two request paths per pull request with existing GitHub
  controls, and refresh evidence before requesting, avoiding duplicate or
  lost requests.
- E5017285043 ([thread](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5017285043)):
  refresh required checks on fork pull requests from trusted check-only
  logic, without admitting forks to any write, triage or CI-recovery path or
  expanding permissions.
- The same comment asks for a fresh approval before any changed approved
  design is implemented (Q12).

### Implementation approval for review round 1 decisions

Reply to Q12 (design revision `d7f236cff64fce9479b2fa730aa96b1381a6a9b0`):
**A, approve**.

- Author: @marvinbuss, who approved in the Project approval form, relayed in
  [PR #273 comment 7953236879](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7953236879)
  on 2026-12-22.
- It covers implementation of T010-T014 at that revision, with the
  interpretations listed above, and asks that E5017535775, E5017535786 and
  E5017661853 be covered in the same batch where already authorized.
- It doesn't cover settings changes, the ruleset switch, a live experiment,
  thread closures, a force-push or a merge, and it adds no permission.

### Implementation approval for amended plan item 9

Reply to Q13 (design revision `a0e0a859304d7247859020893306932b3b9d196b`):
**A, approve**.

- Author: @marvinbuss, in
  [PR #273 comment 7954532018](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7954532018)
  on 2026-12-22.
- It covers amended plan item 9 only: `request_review` runs beside finish,
  after the lock and safe-output jobs. The rest of the Q12 approval stands.
- It asks that the write-enabled requester run only the default branch's
  implementation (E5018464825) before final review.
- It doesn't cover a live experiment, settings or ruleset changes, thread
  closures, a history rewrite or a merge.

### Clarify round 3

Decision on review thread E5018566993, escalated in review round 6, from
@marvinbuss in the [thread](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5019101863)
and [PR #273 comment 7956290205](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7956290205)
on 2026-12-22. It answers the escalation, not a clarify presentation, so
there is no presentation ID and `decisions.py` wasn't used.

- E5018566993 ([thread](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#discussion_r5018566993)):
  while a change request is outstanding, neither request path requests or
  consumes a slot without positive evidence of a substantive repair against
  the reviewed revision; an unknown comparison is no proof. The blocking
  verdict stays until a valid approval or a dismissal, and coverage stays
  separate from permission to request. Cover unchanged, ledger-only,
  unproven, moved and verified repair cases.
- The same comment asks for one consolidated approval of the revised design
  before implementation (Q14).

### Implementation approval for the change-request rule

Reply to Q14 (design revision `88bdd4650f18f89ceb657bb6fcb70aa728107b81`):
**A, approve**.

- Author: @marvinbuss, in the Project approval form, relayed in
  [PR #273 comment 7956711913](https://github.com/PerfectThymeTech/agentic-engineering/pull/273#issuecomment-7956711913)
  on 2026-12-22.
- It covers FR-003's change-request rule, plan item 11, data model `Repair`,
  the contract's `blocked` outcome and T016 as written. The Q12 and Q13
  approvals stand.
- It keeps permissions unchanged and doesn't cover a live experiment,
  settings or ruleset changes, a rollout, thread closures, triage commands,
  the decision index, a force-push or a merge.
