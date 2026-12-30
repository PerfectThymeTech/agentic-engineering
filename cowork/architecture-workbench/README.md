# Cowork Architecture Design Workbench

**2.0.0 candidate.** Workbench versioning is independent of the surrounding
framework. `python tools/workbench.py build-info` from this directory, or
`python scripts/workbench.py build-info` inside a package, reports the
content ID and thirteen role versions. Verify these against the reviewed
build, not against directory names. See the [operating guide](docs/operating-guide.md)
before resuming legacy work. Never install over an active cycle.

A set of thirteen Agent Skills that run a human-gated architecture design
process in Microsoft 365 Copilot Cowork: discovery, clarification with a
fixed six-choice contract, options, diagrams, decision records, optional
spikes and demos, an independent reviewer, and a ready-to-use pack for the
next customer meeting. SharePoint is the system of record. A commit requires
a separate named confirmation, manifest last. Explicit output-only work
never modifies the record or requests that confirmation.

**Try the full workflow.** Attach a colleague's existing Architecture
folder or select an empty group-owned destination. Start with “We want to
shorten the time spent routing requests.” Check cited product limits,
answer one question about your needs at a time, and stop or continue after
five. The Workbench decides the technology and says why; you can object. Unknown customer requirements stay on the meeting sheet.
An independently reviewed provisional brief needs no invented design.
Transfer one reviewed folder if necessary, then confirm the exact summary.
Local verification is not proof of cloud sync. See the [operating guide](docs/operating-guide.md#start-here).

**Reopen safely.** Use the current operator's [mapping evidence](docs/operating-guide.md#open-a-colleagues-project-in-a-new-session)
for a synced library or verified organizational shortcut. An interrupted
save keeps the shared record locked, even if all its files appear present.
Resume the original confirmed work or follow [owner recovery](docs/operating-guide.md#if-verification-is-pending).
Never force-release a pending publication or assume offline replicas agree.

**Agent-mediated saves are opt-in and not enabled for publication.**
`python tools/workbench.py mediated check` reports missing guarantees without
touching a record. A separate sample comparison can check bytes, not prove
a cloud save. See [connector eligibility](docs/operating-guide.md#agent-mediated-saves)
and [what each kind of access allows](docs/operating-guide.md#know-how-you-can-save).

**Continue from a read-only chat.** Sources, findings, questions and answers
from a chat that can't write the record move to the PC as one private file,
after one named confirmation of everything in it. See
[how to transfer them](docs/operating-guide.md#carry-work-out-of-a-read-only-chat).

The workbench is the tooling for the **Design** stage of this repository's
[vision](../../docs/vision.md). It reuses the SDD harness's ideas (a
deterministic helper, human gates, an independent reviewer with a round
limit) one stage earlier. The approach and the local setup are in
[`docs/architecture-workbench.md`](../../docs/architecture-workbench.md).

- **Spec:** [`docs/implementation-design.md`](docs/implementation-design.md) (v3.2; v2 kept as [`implementation-design-v2.md`](docs/implementation-design-v2.md))
- **Platform:** [`docs/platform-verification.md`](docs/platform-verification.md) (A1–A10 and the tenant checklist)
- **What it is, for presentations:** [`docs/solution-overview.md`](docs/solution-overview.md) (gaps, goals, today's functions, technical details and outlook, with pictures and a slide map)
- **Using it:** [`docs/operating-guide.md`](docs/operating-guide.md)
- **Gaps found in v2 and in the first Cowork run, and how v3 and v3.1 resolve them:** [`docs/design-gaps.md`](docs/design-gaps.md)
- **How the skills ask and present:** [`skills/_shared/interaction-standard.md`](skills/_shared/interaction-standard.md) (one native single-select question at a time; packaged into every skill)
- **How technology is decided:** [`skills/_shared/technology-decisions.md`](skills/_shared/technology-decisions.md) (facts, candidates and the decision text; packaged into every skill)

## Skills

| Skill | Role | Checkpoint |
| --- | --- | --- |
| `arch-orchestrator` | Mode, routing, checkpoints, lock, cycle commit | CP8 |
| `arch-onboarding` | Project identity, owners, SharePoint tree, readiness R1–R12 | — |
| `arch-context` | Evidence with source, date, speaker; conflicts never auto-resolved | CP1 |
| `arch-discovery` | Topic depth L0–L4, drivers, quality scenarios, brief | — |
| `arch-research` | Check public product documentation before experiments; cite scope, limitations and deployment unknowns | CP1 via context |
| `arch-clarify` | One six-choice card at a time, repeatable technical rounds and separate customer follow-ups | CP2 |
| `arch-options` | Criteria first, exactly three options; decides technology and shows why | CP3 for rules and risks |
| `arch-visualize` | C4 and Microsoft solution diagrams with a status legend | — |
| `arch-adr` | ADRs, always proposed until a named decider accepts | CP5 |
| `arch-spike` (optional) | Timeboxed, approved, throwaway spikes | CP4 |
| `arch-review` | Read-only reviewer: findings, severity, routes | CP6 (via the orchestrator) |
| `arch-demo` (optional) | Storyboard, prototype, disclosures | CP7a, CP7b |
| `arch-meeting` | Agenda, question sheet, slide outline, cycle summary | — |

## Layout

```text
cowork/architecture-workbench/
├── README.md, CHANGELOG.md
├── docs/            implementation-design.md (v3.2), implementation-design-v2.md, platform-verification.md,
│                    operating-guide.md, vision.md, design-gaps.md
├── skills/          the 13 arch-* skills (SKILL.md, supporting files, templates/, question-bank/)
│                    and _shared/interaction-standard.md (copied into every skill when packaged)
├── schemas/         14 entity schemas + transfer and common schemas
├── assets/icons/    VERSION.txt only: no icon files are committed (A10)
├── tests/           unit and contract tests, golden projects, contract scripts, evaluation rubric
└── tools/           workbench.py, validate-schemas.py, lint-artifacts.py, render-diagrams.sh,
                     install-skills.py, package-skills.py
```

The skills deliberately live here, not in `.github/skills/`: every Copilot
session in this repository loads that folder, and the workbench is meant for
customer engagements, not for developing this repository.

## Tools

All Python tools use the standard library only. Run them from the repository
root with `python3` (or `python`).

| Tool | Use |
| --- | --- |
| `tools/workbench.py` | The deterministic rules: `destination`, `init`, `readiness`, `validate`, `lint`, `next-id`, `add`, `assess`, `research`, `depth`, `question` (`add`, `start`, `next`, `budget`, `summary`, `continue`, `stop`, `card` with `--format native`, `answer`, `defer`), `option`, `adr`, `route`, `review`, `finding` (`dispose`, `settle`), `envelope`, `gate`, `approve`, `lock`, `transfer` (`pack`, `show`, `apply`), `cycle` (`start`, `status`, `provisional`, `handoff`, `preflight`, `stage`, `import`, `summary`, `delta`, `commit`, `discard`), `diagrams sync`, `render`. Run `--help` on any command |
| `tools/validate-schemas.py` | `--root <Architecture>` validates a project; `--self-check` checks the schemas |
| `tools/lint-artifacts.py` | `--root <Architecture>` lints a project; `--skills` checks the skills against the Agent Skills format and Cowork limits |
| `tools/render-diagrams.sh` | Renders Mermaid and draw.io sources to SVG and PNG (`MMDC`, `DRAWIO` override the renderers) |
| `tools/install-skills.py` | `--target personal` (Copilot CLI and VS Code), `--target project --dest <dir>`, or any folder; `--layout single` for the one-skill fallback |
| `tools/package-skills.py` | Use an empty `--out` folder. Choose the thirteen individual zips or the single-skill fallback. The combined archive is for transport only |

## Research a capability

Ask "Check Microsoft Graph batching limits against current documentation
before proposing a spike." The [research role](skills/arch-research/SKILL.md)
uses approved public web search, not a tenant connection. It cites each
claim in the brief, explains scope and trade-offs, and keeps deployment
questions open. `research --root WORK --product "Microsoft Graph" --capability
"JSON batching limits"` checks already-public terms locally. It does not
search, authorize sources, or guarantee that free text is safe to disclose.
When browsing is unavailable, use approved references or report the gap.

## Tests

Refresh only the private working draft with `render handoff --root WORK`.
Run `diagrams check --root WORK` and check the exact output before PC
import with `cycle preflight --record BASE --draft OUTPUT --user "Operator Name"`.
See the [operating guide](docs/operating-guide.md) for private `cycle stage`,
the pre-review check and local writer limits. Receipt integrity is not proof
of independent review. A pending import is not a commit.

For a disposable golden draft use `tests/run-golden.py evaluate NAME
--root BASE --draft OUTPUT --user "Test Operator"`. This tests transfer
without modifying the base. Score native presentation, visual quality and
runtime separation separately; see [tests](tests/README.md).

CI runs every test for each pull request (`Project checks`).
See [`tests/README.md`](tests/README.md) for the few tests that need Windows,
the golden projects and how to evaluate a real run.

## Versioning

Each skill has a semantic version in `metadata.version` (design §5.1): MAJOR
for contract changes (schema, routing, six-choice behavior), MINOR for new
capabilities or question-bank content, PATCH for wording and fixes. Every
cycle records the versions it ran in `cycle.json`. See
[`CHANGELOG.md`](CHANGELOG.md).
