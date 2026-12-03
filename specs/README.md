# Feature specifications

Each directory here holds one feature, named `<NNN>-<slug>`, where `NNN` is
the zero-padded GitHub issue number (issue #42 → `042-photo-albums`). Spec Kit
commands create and maintain these directories. See
[the process guide](../docs/process.md).

| File | Purpose |
| --- | --- |
| `spec.md` | What and why: user stories, requirements (`FR-###`), success criteria (`SC-###`), and `## Clarifications` |
| `plan.md`, `research.md`, `data-model.md`, `contracts/` | How: the technical design |
| `tasks.md` | Dependency-ordered tasks (`T###`) |
| `checklists/` | Requirement-quality checklists |
| `gates.md` | Gate ledger: the state of every human-gated loop (checked by `SDD gates`) |
| `questions.md` | Open questions waiting for a human answer |

Directories stay here after their pull request merges, as the permanent record
of what was built and why. Later changes get a new issue and a new directory.
