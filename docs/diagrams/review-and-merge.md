# Review and merge

The implementing agent never reviews its own work. When the pull request leaves
draft, two separate agents review it, and deterministic checks run alongside
them.

```mermaid
flowchart LR
    C["Converged ✅"] --> R["PR: Ready for review"]
    R --> CR["Copilot code review"]
    R --> SR["Spec-conformance<br/>Automation"]
    R --> G["SDD gates + CI"]
    CR --> F{"Findings?"}
    SR --> F
    F -- "yes" --> FX["@copilot address<br/>the review"]
    FX --> RR["Add sdd:re-review"]
    RR --> SR
    F -- "no" --> H["Human merges<br/>(squash)"]
    G --> H
```

| Reviewer | Checks | Trigger |
| --- | --- | --- |
| Copilot code review | Bugs, security, code quality; uses `REVIEW.md` and repository instructions | Ruleset (when available), or requested by the spec-conformance Automation or by hand |
| Spec-conformance Automation | Requirement and test coverage, scope, tasks, plan, gate ledger, constitution | PR ready for review, or the `sdd:re-review` label |
| `SDD gates` check | Ledger complete, all tasks checked, no open questions, one feature per PR | Every PR update |
| `CI` checks | Harness unit tests, ShellCheck, the action-pin check, actionlint, and your project's build and tests | Every PR update |
