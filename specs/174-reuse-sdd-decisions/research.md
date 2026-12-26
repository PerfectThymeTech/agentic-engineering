# Decision reuse research

## Where to record choices

**Decision:** Extend the existing question record. Keep one `## Qn: topic`
per ready choice and use other headings for blocked items and sourced
decisions. Carry forward IDs, premises and links when replacing a round.
Keep historical versions in Git and cite durable answers from the spec
or ledger so a later phase replacing the list cannot erase the trail.

**Rationale:** `gates.py::_open_questions` counts `## Q` followed by digits;
`tooling/ci/status_block.py::open_questions` reads `Question` and `Recommended`
paragraphs. `auto_continue.py::parse_ledger` checks open front matter and
`sdd_gates.py` uses gate and round in the notification key. Preserve all
three views. `tooling/repo/sdlc_duration.py` recognizes numbered approval
headings, not just Q1.

**Alternatives rejected:** A new registry would duplicate feature history.
Round-local numbers can redirect a late answer, and finding labels can move
between passes. Text similarity alone cannot prove that one answer covers
two different requirements.

## Who decides

**Decision:** Put the shared interpretation rules in the agentic question
template, explicitly read by both wrappers before applying answers and before
posting. Use one small, read-only Python reconciliation step for mechanical
checks on the records. The agent verifies source authority and meaning
against original evidence, never against a self-assertion in a reply.

**Rationale:** [Round 1](spec.md#clarifications) allows exact approved rules
outside designated standards. Constitution II requires a human answer,
not agent discretion. The [baseline](https://github.com/PerfectThymeTech/agentic-engineering/blob/567bcd9739d7b968ab39dd9bb04eb1c5c48caf33/docs/process.md#L139-L253)
already groups asynchronous replies but asks about each finding and
supersedes question sets on regeneration. The two wrappers currently differ
in how they resume partial answers. One contract covers both.

**Alternatives rejected:** A document allowlist would exclude Q1 B.
Last-write-wins, default recommendations and treating merged text as approval
all lack proof of intent. Prompt-only examples cannot exercise dependency
invalidation across a real restart. A policy service is unnecessary.

## Delivery and checks

**Decision:** Change the preset and extension sources together at integration,
not generated skills. Preserve the wrapper boundaries, existing gate commands
and approval resets. Use built-in `unittest` with temporary feature records.

**Rationale:** `tooling/tests/test_validator_tasks.py` checks the order of
analysis steps relative to the core template. `.github/workflows/speckit-sync.yml`
installs the extension and composes the preset on source pushes; the
[preset README](../../tooling/speckit/presets/agentic-sdd/README.md#install-or-update)
explains why to verify generated digests. CI's Project checks step is a
placeholder; Harness checks run the actual tests.

**Alternatives rejected:** Editing generated copies would be overwritten.
Changing approval gates or review triage would extend the scope of #174.
