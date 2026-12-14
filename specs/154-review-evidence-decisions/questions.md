---
feature: 154-review-evidence-decisions
gate: clarify
round: 1
status: answered
---

# Clarification round 1

The maintainer answered all five questions live. See the
[decisions and integrated requirements](spec.md#clarifications).

1. One summary code, with all selections validated together.
2. Apply, verified resolve, or reject with one written reason.
3. One original-thread handoff and an inline `triage: apply` recheck.
4. Action-first, stacked entries in one refreshed summary comment.
5. Relevant exact-head or matching-patch evidence unaffected by restoration.

## Analysis pass 1

- A1 (high): The newest complete eligible grouped command wins before
  processing. Reject ties, never revive superseded selections and rotate
  the code after consumption or partial publication.
- C1 (high): Name the constrained fields and cite them directly in the
  four implementing tasks, with competing-command tests in T005.
