---
feature: 178-preserve-sdd-approval
gate: implement
round: 1
status: open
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
