# Data model: no new persisted fields

The existing task ID links a description, its indented details, story and
phase. Verification is prose within that description, not a new record.
The planner relates each changed path to applicable check evidence and
any companions. Analysis uses those same relationships, existing project
state and earlier prerequisites to reason about a push. A required red
step points to the later task restoring green; a passing rejection test
needs no such link.

This reasoning is transient. Findings use the existing report and human
remediation loop. No parser, ledger state or transition changes.
