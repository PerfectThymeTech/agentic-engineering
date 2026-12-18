# Research: focused convergence

## What changes between passes?

**Decision:** Keep each obligation tied to its sources, consumers and tests.
Use comparisons to select work, not to infer correctness. Rebuild the inventory
on the final tree.

**Rationale:** The [core procedure](../../.github/skills/speckit-converge/SKILL.md#3-build-the-intent-inventory)
already keys checks by source and evaluates corrective chains by their resulting
behavior. It assumes no history and appends every actionable finding. The
[wrapper](../../tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md)
must explicitly override those defaults for selection, recurring work and
completion. The first and final comparisons still use all core checks.

**Alternatives:** A changed-path list alone misses indirect users. Rechecking
everything for a small shared change contradicts P183a Q3. Reusing a prior
verdict cannot catch a regression outside the predicted set.

## Where do decisions and evidence belong?

**Decision:** Use a small read-only Python calculation for coverage and
completion eligibility, like the [decision helper](../../tooling/speckit/extensions/agentic/scripts/python/decisions.py).
Keep pass records in existing evidence destinations and link them from ledger
history. No executable instructions or reusable pass verdict in that history.

**Rationale:** [#179](https://github.com/PerfectThymeTech/agentic-engineering/issues/179)
distinguishes attempts, scope and actual tested inputs. [#178](https://github.com/PerfectThymeTech/agentic-engineering/issues/178)
distinguishes harmless edits from drift against the approval revision. Treat
both as requirements, not installed APIs. Use the repository's current approval
rules; never invent an editorial exemption. [#160](https://github.com/PerfectThymeTech/agentic-engineering/issues/160)
keeps evidence out of task text.

**Alternatives:** Prompt-only tests cannot demonstrate the count reduction or
exercise invalid evidence. A new evidence service or ledger schema would add
storage and migration without improving the comparison.

## How does a repair resume?

**Decision:** Reopen the matched checkbox. Use the existing phase picker and
count unsuccessful comparisons even when no task was appended.

**Rationale:** [Task progress](../../tooling/speckit/extensions/agentic/scripts/python/gates.py#L351-L379)
already picks the first unchecked phase. [Task comparison](../../tooling/ci/sdd_gates.py#L166-L185)
ignores checkbox state but protects the text. A changed obligation is not
permission to rewrite its task.

**Alternatives:** A second work queue could disagree with progress. Appending
the same repair under a new ID hides recurrences and violates P183a Q2.
