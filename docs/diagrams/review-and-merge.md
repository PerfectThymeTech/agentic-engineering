# Review, triage, and merge

The implementing agent never reviews its own work. When the pull request leaves
draft, two separate agents review it. A third agent, the review triage,
decides what happens to each review comment. Deterministic checks gate the
merge.

```mermaid
flowchart LR
    R["PR: Ready for review"] --> CR["Copilot code review"]
    R --> SR["Spec-conformance<br/>review"]
    CR --> T{"Review triage<br/>per thread"}
    SR --> T
    T -- "apply" --> AP["Fix pushed,<br/>thread resolved"]
    T -- "reject" --> RJ["Evidence reply,<br/>thread resolved"]
    T -- "escalate" --> ES["sdd:needs-input 🧑<br/>triage: apply / reject"]
    ES --> T
    AP -. "spec findings" .-> SR
    AP --> G["SDD gates + CI<br/>0 open threads"]
    RJ --> G
    G --> H["Human merges 🧑<br/>(squash)"]
```

| Actor | Does | Trigger |
| --- | --- | --- |
| Copilot code review | Reviews bugs, security, and code quality, using `REVIEW.md` and the repository instructions | The ruleset (when available), a request from the spec-conformance Automation, or a manual request |
| Spec-conformance Automation | Checks requirement and test coverage, scope, tasks, plan, gate ledger, and constitution | The PR is marked ready for review, or the `sdd:re-review` label is added (triage adds it after fixing spec findings) |
| Review triage Automation | Applies, rejects, or escalates each unresolved thread; never submits reviews; at most 3 rounds | A review is submitted, a `triage:` reply is posted in a thread, or the `sdd:re-triage` label is added |
| `SDD gates` check | Checks that the ledger is complete, all tasks are checked, no questions are open, **no review threads are unresolved**, triage isn't running, and the PR has one feature | Every PR update, review, and label change |
| `CI` checks | Runs the harness unit tests, ShellCheck, the action-pin check, actionlint, and your project's build and tests | Every PR update |
