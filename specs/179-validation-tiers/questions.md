---
feature: 179-validation-tiers
gate: implement
round: 8
status: answered
revision: ec3a73bfb9896479edb4c889a43778d6229237ca
---

## Q14: Retained rate-limit gaps

**Question:** How should Project independently verify the two rate-limit
entries retained by the reader before it publishes any evidence?

The [original test](https://github.com/PerfectThymeTech/agentic-engineering/blob/69e3950b965fb67004fe8015a05b722d249bc7d6/tooling/tests/test_actions_latency.py#L995-L1004)
calls `_writer` and `_run` and then inspects `reader.gaps` directly for
`("permission", ("unknown",), "rate limited")` and
`("actions", (34,), "rate limited")`. Neither membership check is the
private-marker check in `LiveHandoffTest.collect` covered by Q12.

In local differential replays, removing either entry from the current
reader after the calls reversed just that assertion while preserving the
method results, stdout, stderr, requests and even observed append events.
Observing an append does not prove retention. The test does not call
`add_to`; calling it later would check a different point in time. A
checkout-supplied snapshot is not independent inspection.

The [approved contract](contracts/validation.md#assertion-ownership-q12)
requires a stop on another observation gap. Keep both suites and all
assertions mandatory in Harness. Keep independent Project checks of emitted
gaps, method returns, disclosures and actual driver-owned fixture requests,
arguments, ordering and non-calls. Do not infer internal interactions from
those observations.

**Answer:** [@marvinbuss's decision on the T021 inventory](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7846474555)
adds exactly these two membership assertions to the two Q12 Harness-only
sites. Keep both full suites mandatory in Harness; independently check
all other selected assertions in Project, including emitted gaps, method
results and actual driver-owned fixture interactions. Revise the design
and request renewed approval before resuming implementation.

[Q13 approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7845884901)
applies only to the preceding design.
