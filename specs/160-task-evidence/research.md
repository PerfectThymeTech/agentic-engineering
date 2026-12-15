# Evidence placement decisions

## Separate the check from its result

**Decision:** Keep the verification step and expected outcome in the planned
task. Direct the actual result and allocations to an explicit destination
outside the task list.

**Rationale:** [Stage 5](../../docs/process.md#5-plan-and-tasks) protects
indented instructions too. In [the failed run](https://github.com/PerfectThymeTech/copilot-north-star/actions/runs/49434014417),
16/16 tasks were complete, but the added notes changed T001 relative to
`5e9cd1c`. The [repair](https://github.com/PerfectThymeTech/copilot-north-star/commit/1bd180a)
kept the notes in ledger history instead.

**Alternatives:** Ignoring indented lines in `_task_blocks` would hide edits
to verification instructions. A results appendix might escape the current
comparison but still violates #160's whole-file restriction.

## Put guidance where agents make decisions

**Decision:** Use the four existing preset wrappers and the shared
implementation section. Check prompt content and placement using the existing
`wrapper()` and `part()` helpers. Verify actual approval behavior separately.

**Rationale:** The [profile pointer test](../../tooling/tests/test_agent_rules.py)
checks both the reference and the target section. The [CI harness on the
original PR head](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49496053939/job/152374278281)
passed its unit-test step. This supports [Q1 option A](https://github.com/PerfectThymeTech/agentic-engineering/pull/162#issuecomment-7731125132).

The [convergence wrapper](../../tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md)
can send newly appended tasks straight to implementation under existing
approval. A check in `/speckit-tasks` or `/speckit-analyze` alone would
therefore miss this path. Apply the rule when composing the follow-up,
not by editing it after the append.

**Alternatives:** Duplicating the rule in the profile would miss follow-ups
if the copies drift. A keyword scanner would confuse examples and expected
outcomes with directions to append results. Source tests can protect the
instructions, not predict a model's response; use the scenario checks too.
