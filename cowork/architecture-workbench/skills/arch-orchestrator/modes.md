# Modes

The mode says what this cycle should achieve. `workbench.py assess --root
<work>` computes it; this file explains the rules so you can apply them by
hand when the helper can't run (design §9.3, §12.3, §8.12).

## Before updating an existing design

Read `baselineChecks` from `cycle start` (including `--draft-only`).
On a follow-up, inspect the unchanged registers before context, discovery,
assigning owners, refreshing pages or drawing views. If any baseline checks
are listed, run `arch-review` on that untouched private copy as round one.
Record the checks, routes, report and receipt before applying any fixes.
Use the original base for `review outcome --write --record <base>` if
the working marker is unavailable. Never repair silently, backdate a
finding, or use an exclusion to conceal a repair. Re-review corrections
and run `finding settle` before handoff. This uses the normal three-round
budget, not a preliminary fourth review. With no helper, preserve the
original for an unverified baseline review and do not claim transfer.

## Mode selection (evaluated in order; the first match wins)

| # | Condition | Mode | What the cycle does |
| --- | --- | --- | --- |
| 1 | No manifest | Onboarding | `arch-onboarding` only |
| 3 | Open blocking findings | `review` | Route the findings first (`routing-table.md`), then continue |
| 2 | Sparse, or under 50% of the applicable core topics at L1 or deeper | `discovery` | Context, discovery, L0/L1 questions, ready technology decisions and their ADRs, provisional context or the early brief below, first-call meeting pack |
| 4 | Open or proposed decision points, or pending Workbench successors, whose blocking questions are all answered | `decision-review` | Options, technology decisions, CP3 only for rules and risks, ADRs (CP5). For a successor, keep the effective ADR until named CP5. |
| 5 | An approved spike is pending | `validation` | `arch-spike`, then update decision points and ADRs |
| 6 | All applicable core topics at L2 or deeper, and no full design yet (a technology decided earlier isn't one) | `candidate-design` | Identify decision points, generate options, container and Microsoft solution views |
| 7 | Otherwise | `follow-up` | Meeting preparation and backlog. `arch-options` names a provisional choice and its missing facts for undecided technologies, and handles explicit objections, including the first objection to an accepted decision. Only a final replacement goes to CP5. |

## Core topics

The design's core topics map to the topic IDs of the taxonomy (§12.1):

| Core topic (§9.3) | Topic ID |
| --- | --- |
| Business context | `TOP-business` |
| Users and channels | `TOP-users` |
| Scope boundaries | `TOP-scope` |
| Identity and access | `TOP-identity` |
| Data | `TOP-data` |
| Integration | `TOP-integration` |
| AI and agent behavior (if applicable) | `TOP-ai` (dropped from the count when it's closed as not applicable) |
| Non-functional expectations | `TOP-reliability` and `TOP-performance` |

A topic closed as not applicable (`applies: false`) never counts.

## Maturity (§8.12)

`assess` computes maturity from the registers. The manifest's stored maturity
changes only when a cycle commits. The mode uses the **computed** maturity,
so a project with rich context can leave discovery in its first cycle: run
`assess --handoff` after `arch-context` and `arch-discovery`, before adding
decision points. The rule numbers are stable identifiers, not priorities.

Answers and withdrawn evidence can change the sparse flag or permit a first
design. After clarification and before options or review, run
`assess --root <work> --handoff` in the working copy. In a draft, reassess
using the mode rules above and update `mode`, `sparse` and `handoffAt` only
if the sparse flag changed or the projection now permits a first design
and the saved mode does not. Once this cycle has added a decision point
that isn't marked `early`, the handoff is fixed: restore current evidence, or
discard the cycle and start again.

For dispatch, read the saved `mode` and `sparse` in
`11-Cycle-History/<cycle>/cycle.json` in the working copy or draft. The
output of `assess` is the current projection: it can show `follow-up`
while a non-sparse `discovery` handoff stays unchanged. Use the projection
for live routing, such as open blockers or existing decisions ready for
review, not as proof of the saved mode. A first design needs a saved
`candidate-design` handoff and current, non-sparse full L2 core coverage.

Reconcile depth against current sources: `possibly-stale` and `superseded`
items don't count. Sparse overrides any permission to design, even on a
review route. A skipped or deferred prerequisite in either `Q.blocks` or
`DP.blockedBy` still blocks; the `purpose: CP3` selection card is not a fact.

| Level | Entry criteria the helper checks |
| --- | --- |
| M0 Initiated | Manifest exists; readiness `ready` or `ready-with-exceptions` |
| M1 Understood | `TOP-business`, `TOP-users`, `TOP-scope` at L1 or deeper |
| M2 Candidate | A `must` driver, a quality scenario, at least one decision point, and three options for every decision point |
| M3 Decided | Every decision point decided with an accepted ADR; no open blocking finding |
| M4 Validated | High-impact assumptions validated; no spike approved or running; every quality scenario has a validation approach; the latest review is `ready-to-proceed-with-conditions` |

## Sparse context (§12.3)

Outside sparse discovery, step 6 uses the C4 context and container views,
the Microsoft solution view and key flows.

Context is **sparse** when the computed maturity is M0, or the applicable core
topics have fewer than 3 current evidence items each on average. Then:

1. Don't generate a target architecture. Decide a technology only when all its
   own facts are there; until then name a direction as text
   (`technology-decisions.md`).
2. Route a ready technology or `decideAgain` to step 5. When final, take
   step 6: `arch-visualize` draws only the supported **provisional context**
   (marked assumed or unresolved), then `arch-adr` proposes the ADR for
   named CP5. If there is no decision to record, use `cycle provisional`
   only when the first brief qualifies below. Continue to step 7 either way.
3. `arch-clarify` uses L0 and L1 questions only. Questions to the lead can
   continue in rounds of five (maximum ten) on explicit request. Reassess
   allowed depth after each answer. The old eight-question limit applies
   only to legacy sparse interviews without technical rounds. Customer
   constraints go to the meeting. Do not ask filler or repeat known facts.
4. `arch-meeting` builds a **next-meeting pack** with the must-cover topics,
   ordered by: blocks the most decisions → the customer can answer → short
   to answer.
5. Every unknown and every question not asked yet goes to the verification
   backlog, grouped by stakeholder role.

### Save a first brief without inventing a diagram

One sentence can be enough for an early save. Keep normal readiness,
identity, writing and source permissions. Record the actual statement as
current evidence through `arch-context` with the usual CP1 basis. Keep
unknowns with their owners. No meeting date is required. After
clarification and the repeated `assess --handoff`, before review, use this
only if discovery is still sparse, with **no** decision point, design,
component, flow, view, spike or demo:

```text
python scripts/workbench.py cycle provisional --record "<record>" --work "<private work>" --evidence EVD-001
```

Substitute the actual project evidence ID, never an inference or product
documentation. This creates a pending brief and meeting pack in work,
not a commit. In a private draft record `provisionalEvidence` on the
pending cycle, reserve the meeting and render the handoff there. Without
a helper, keep the draft unverified; follow `commit-modes.md` for staging.
Do not run this against output-only input. Resume at independent review,
refresh `render handoff` after the review envelope and meeting updates,
then show the current summary and wait for separate named CP8. If later
answers end the sparse context, repeat `assess --handoff`: it ends the
provisional brief, so prepare an ordinary meeting pack before review. State
"provisional discovery" on reopen. Existing designs still require views.

## Allowed depth (§12.2, CT-07)

A question may be at most one level deeper than its topic (current level +
1; an unassessed topic allows L0). In sparse mode the cap is L1. On top of
that, design v3 enforces §12.2 (gap 21):

- An **L3** (design-driving) question must block a decision point: list the
  DP in its `blocks`, or the DP lists the question in `blockedBy`.
- An **L4** (verification) question needs maturity **M3** or above.

`question next` filters the others out and says why (`reason`), `question
card` refuses to render them, `question add` stores them with a warning, and
the review raises QQ-03 for one that was asked anyway.

`TOP-process` holds checkpoint questions only: always L0, no depth level, and
never counted in the mode, maturity, or the sparse-mode cap.
