---
feature: 178-preserve-sdd-approval
gate: implement
round: 1
status: answered
---
PR PerfectThymeTech/agentic-engineering#224, issue #178, T018–T019

## Q1: Authenticated decision-window coverage

The approved contract requires proof that repository push events cover the
decision window, including conflicting ref updates. GitHub documents an
[event limit of 300, a 30-day window and delivery latency](https://docs.github.com/en/rest/activity/events);
the authenticated event read in this session also failed. A completed page
scan alone does not establish that no event was omitted or delayed.

How should T018 proceed without weakening the authenticated boundary?

- **A:** Identify an existing authenticated source and its verifiable
  coverage guarantee that satisfies the approved contract.
- **B:** Revisit the design through the affected human gates to specify a
  different evidence source or a permanently review-required outcome when
  coverage cannot be proven.
- **C:** Provide another concrete direction for human review.

This question does not change the existing approval or authorize activation.

## Answer (2026-12-20)

Answered by @marvinbuss in [PR comment 7887612752](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7887612752):

**B.** Revisit the design through the affected human gates. Require fresh
human approval whenever complete authenticated push coverage cannot be
proven. A complete page scan, elapsed time or Git commit timestamps are not
proof. Keep the staged verifier inactive; revise the design, rerun analysis,
and stop for fresh approval before implementation. No activation,
permissions changes or merge.
