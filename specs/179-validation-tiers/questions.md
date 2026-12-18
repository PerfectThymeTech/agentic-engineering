---
feature: 179-validation-tiers
gate: implement
round: 6
status: answered
revision: ff38cbeece07c7e8d3940cc4ea7cc8e9626ceb53
---

## Q12: Independent observation of private state and mock-only calls

**Question:** What independently trusted observation mechanism should T021
use for assertions about state and calls inside the isolated Python process?

The [approved contract](contracts/validation.md#independent-suite-execution-q10-e4976519737)
requires a stop when an assertion cannot be observed independently. The
current external observations do not distinguish these cases:

- [Latency](https://github.com/PerfectThymeTech/agentic-engineering/blob/35ce5d1351d1a032a3268b0675887c827d978d8b/tooling/tests/test_actions_latency.py#L939-L945)
  checks the private fields of the actual reader after `add_to`. A synthetic
  extra field changed the privacy verdict without changing the return,
  evidence, output or requests. A self-reported snapshot is not an
  independent inspection of that object.
- [Duration](https://github.com/PerfectThymeTech/agentic-engineering/blob/35ce5d1351d1a032a3268b0675887c827d978d8b/tooling/tests/test_sdlc_duration.py#L1300-L1308)
  checks that the mocked `open` was never called. A call to the mock alone
  changes that verdict without a file operation, output change or request.
  Checking for disk activity alone would weaken the assertion.

Please identify or commission an independent assessment of a concrete
observer for both cases. It must preserve the assertions without trusting
checkout reports, importing checkout code in the judge or adding permissions.
Keep full-only installation and all checks. A change to the approved design
requires renewed analysis and approval before implementation.

Reply on [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234)
with `Q12: <direction>` for the local writer. [Q11 approval](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7844428049)
is recorded for the unchanged design; this is not another approval request.

**Answer:** [@marvinbuss answered Q12](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7845429240):
keep these two exact internal assertions mandatory in Harness across all
variants. Project independently verifies every other applicable assertion,
including observable disclosures and requests. Reopen the design for
separate approval; Q11 does not authorize this scope change.
