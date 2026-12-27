# Research: sizing an SDD review

## Measure the plan, not the remaining session

`tooling/speckit/extensions/agentic/scripts/python/gates.py` defines `TASK_RE`
and `SECTION_RE`. Its `task_progress` totals all tasks but groups **open**
ones by heading text. A completed 16-task setup phase would disappear from
that grouping. Use those line conventions in a read-only sizing pass over
section occurrences instead. Don't change progress, budgets or approval drift.

The tasks template labels story headings `User Story 1`; #176 also uses
`US1`, repeats stories and combines `US1 and US2`. Count sections, not
unique stories or `[USn]` labels. A shared phase can have tagged tasks.
An unclear grouping needs inspection, not a guessed zero.

## One question at analysis

The tasks preset's last step currently suggests `/speckit-github-taskstoissues`.
`[P]` says a task can be worked in parallel, not that it delivers value
alone. Replace the suggestion with measurement, not a conversion call.
The analyze preset already owns inventory, decision lists, remediation and
approval. Its first and subsequent scans must use the current task file.
Convergence can append in-scope work under an existing approval; this is
not regeneration. Don't insert a mid-implementation prompt.

## Preserve the reason for asking

In `decisions.py`, `_terms` compares premises and options, while `_history`
and `_transitions` detect failed remediation by location and summary. Raw
counts in premises would reopen on 41 → 42; comparing only the number of
exceeded limits would miss one risk replacing another. Compare the current
set against the **answered** set, not against the last scan.

A verified choice of checkpointed delivery is a continuing delivery decision,
not an unsuccessful attempt to reduce the count. Distinguish only that case
when indexing past remediations. Never suppress a scan item, rewrite a
finding summary to avoid a match, or bypass verification. A trim that failed
to remove the agreed scope still needs escalation.

## Use the existing versioned record

Render the proposal in the existing analyze question. A commit permalink to
that proposal survives later question replacement and closing the draft.
This gives #177 one reference without creating a parent workflow, copying
shared decisions into each issue or treating the parent as approved. The
maintainer, not the analysis process, opens issues.
