# Contract: independent review of the procedure

Defines the review that FR-014 requires. The review hasn't happened; until
its report is approved, the procedure is unreviewed and unverified.

## Preconditions

1. #257 is approved and merged; its reused parts are read from the merged
   revision on the default branch (Q9).
2. This design is at a fixed commit on its branch; the report names it.
3. Reviewers: one agent from a model family different from the author's,
   plus the repository's spec-conformance reviewer (Q7). This design's
   author is an Anthropic Claude model, so the review agent must not be a
   Claude model.

## Criteria

Each criterion gets pass or fail with reasons. Any fail is a blocker with
an owner.

| ID | Criterion | Checks at least |
| --- | --- | --- |
| R1 | Identity | Stable event and actor IDs, UTC time, order, eligibility, both views; no login or count-only match (FR-005, FR-006) |
| R2 | Disjoint sets | P, H and R stay apart in every rule, tally and report (FR-003) |
| R3 | Binding negatives | Each fixture in [fixtures.md](fixtures.md) gives the expected refusal; no path yields agreement without a bound own start and a confirmed release |
| R4 | Per-stage equivalence | Reader revision, token permissions, runner, lock state and scope match the real stage; an explicit verdict on whether the verification round's publication reader is the publication stage (FR-002) |
| R5 | Containment | Only the FR-009 effects; gates-run effects attributed by FR-009a, never by the bot identity alone; overlap coverage from V1's separate status lists is never treated as atomic, and a verdict on whether any proposed method rules out runs missing every list (otherwise V1's coverage stays uncertain and every run refuses at V1 with `overlap coverage uncertain`, kept distinct from an `unexpected write` found after V1, Q24); comments and review requests stop the run; the post-run check covers effects after V4 and on the linked issue and blocks the report when incomplete; recording transport refuses writes; no agent, activation, detection or safe output (FR-009a, FR-010, FR-012a) |
| R6 | Caps and abort | Cap accounting adds up (fixed 40, stages 80); the release and V4 can't be starved; deadlines fit each job; an unverified opening stops both stages and still releases; the 250 step-request estimate is plausible and G is measured or the run refuses; abort always releases; the manual requests stay within their lists (FR-011, FR-012, FR-012a) |
| R7 | Privacy | Logs and examples carry only FR-016 fields |
| R8 | Authorization | Template, location on a tracking issue (never #185 or a pull request), `run_number` binding, single use, refusal cases (FR-013) |
| R9 | Non-claims | No text treats design, review, tests or a run as recovery, permission to resume #185, or proof for another stage or incident (SC-006) |

The reviewers also check the reused #257 parts against its merged
revision: digest file and version, recording transport, derivation, outcome
set and reasons, caps mechanics, authorization rules.

## Report

Saved as `review/report.md` in this directory. Sanitized (FR-016 rules
apply). Contains:

- design commit (full SHA) and #257 merged commit (full SHA);
- reviewers, the review agent's model family and the author's model family;
- R1–R9 verdicts with reasons, including the R4 publication-reader verdict;
- open blockers, each with an owner;
- the statement "This report reviews a design. It verifies no stage and
  authorizes no run."

## Approval

A maintainer approves by a pull request comment that names
`review/report.md` and the full design commit. A change to this design or
to a reused #257 part after that commit makes the report stale, and stale,
self-reviewed or same-family reports block.
