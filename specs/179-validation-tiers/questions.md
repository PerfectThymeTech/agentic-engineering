---
feature: 179-validation-tiers
gate: implement
round: 10
status: answered
revision: 30892211ae19d17b1d459d766a0846ad1e416773
---

## Q16: Caller-owned input after validation

**Question:** Should the [input non-mutation assertion](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4980382309)
be kept in mandatory Harness only, or is there an independently trusted
way to observe the actual caller-owned object?

`EvidenceTest.test_supplement_preserves_live_facts_and_can_link_to_live_triggers`
checks `self.assertNotIn("origin", live["events"][0])` after the call.
In a local replay, adding that key after computing the result changed only
the assertion, not returned evidence, output, requests or a driver-held
copy. A snapshot supplied by the subject cannot establish non-mutation.

- A: Add just that fifth site to Harness-only. Keep both full suites and
  independently check the same case's emitted origins, coverage, links,
  gaps, invalid inputs and other observable behavior in Project.
- B: Retain exactly four sites. Identify a trusted observation mechanism
  for the original object or keep T021 paused.

## Q17: Merge queue identity

**Question:** Should execution and status resolve the [queue entry](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#discussion_r4980382403)
independently of its ref suffix?

[Run 50322554343](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50322554343)
named entry 221 with suffix `beb46bd…`, but [PR #221](https://github.com/PerfectThymeTech/agentic-engineering/pull/221)
had head `c25ab9c…` and the group tested `332def3…`. This disproves
equality with the PR head, not the need for live group verification.

- A: Treat the well-formed suffix as opaque. Discover the actual group ref,
  verify the named PR and head separately, and retain exact live ref, base,
  group commit and tree checks. Reject ambiguous or stale associations.
- B: Specify another authoritative association, with its evidence.

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with `Q16: <direction>, Q17: <direction>` for the local writer.
[Q15](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7846862375)
approved only the unchanged design. A design revision requires new analysis
and separate approval before resuming implementation.

**Answer:** [@marvinbuss chose Q16 A and Q17 A](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7847588819).
Only the exact original-input assertion joins the previous four Harness-only
sites. Verify all observable behavior independently in Project. Treat the
queue suffix as opaque; verify the named PR head and live group separately.
This authorizes design revision, not implementation.
