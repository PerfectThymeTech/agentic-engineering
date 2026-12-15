# Research: where task boundaries are decided

| Decision | Evidence and rationale | Alternative rejected |
| --- | --- | --- |
| Wrap the core tasks command | The generated `speckit-tasks` skill places hooks and completion before the preset's ledger appendix. Other preset wrappers already use `{CORE_TEMPLATE}`. Set precedence over optional-test and separate-test examples before generation. | Forking the core loses upstream fixes. Appending corrections can leave an already committed task list. |
| Trace checks read-only | `.github/workflows/ci.yml` has a placeholder `Project checks` job. `.github/agents/review-triager.agent.md` distinguishes that job, plan tests and harness checks. Read applicable scripts and rules, not every workflow step. | Inferring checks by filename or replaying workflow text mistakes samples, setup and untrusted content for checks. |
| Describe validation under the existing task | `gates.py` in the agentic extension counts checkbox IDs by phase. `tooling/ci/sdd_gates.py` includes indented details in approval drift. | A new checkbox, mandatory label or sidecar changes counting, backward compatibility or the approval boundary. |
| Analyze intermediate states | `speckit.implement.wrap.md` pushes each task immediately. `docs/process.md` requires a failing reproducer first for bugs. The human chose separate red pushes only when required. | Checking only the completed story misses deferred registrations. Treating every failure as intentional, or demanding every push pass, loses real defects or valid reproducers. |
