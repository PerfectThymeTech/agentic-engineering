---
feature: 179-validation-tiers
gate: implement
round: 1
status: answered
revision: cb1b4d026c26011b87cdffdeb0c277edb675213e
---

## Q20: Hosted isolation blocker

**Question:** What independently reviewed isolation mechanism should be used
on the hosted runner while preserving the approved boundary and the prohibition
on permission changes and installing base controls?

The [hosted Harness run](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/50630851062/job/156229075865)
failed five tests, including the isolation probe with
`unshare: write failed /proc/self/uid_map: Operation not permitted`. The same
probe failed in this session. The available Docker daemon is rootful and no
reviewed runtime image was available; equivalent isolation is not established.
Project preparation also lacks independently trusted base controls.

The [approved contract](contracts/validation.md#independent-suite-execution-q10-e4976519737)
requires the subject boundary and fails closed if it cannot be established.
T022–T025 remain blocked until T021's isolation gap is resolved; no required
tests have been disabled and no controls installed. If the proposed approach changes
the approved design, the affected human gates must be reopened.

On [PR #234](https://github.com/PerfectThymeTech/agentic-engineering/pull/234),
reply `@copilot Q20: <direction>` with a reviewed approach or a safe next step.
Do not treat this question as authorization for installation, activation,
permission changes or merge.

Previous decision: [Q19 A and its approved design](https://github.com/PerfectThymeTech/agentic-engineering/blob/cb1b4d026c26011b87cdffdeb0c277edb675213e/specs/179-validation-tiers/questions.md).

**Answer:** [@marvinbuss](https://github.com/PerfectThymeTech/agentic-engineering/pull/234#issuecomment-7887792980)
directed the affected design gates to reopen for a supported, independently
reviewed hosted isolation approach. Implementation remains blocked pending
the reviewed design and fresh human approval. Preserve the approved trust
boundary, full Harness suites and independent Project evidence; do not weaken
checks, install base controls, change permissions, activate or merge.
