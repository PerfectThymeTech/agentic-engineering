# Agentic engineering baseline

A template repository for agent-driven software development. GitHub issues
become merged pull requests through
[Spec-Driven Development](https://github.com/github/spec-kit) (SDD). GitHub
Copilot agents do the specifying, planning, building, and reviewing. Humans
answer the questions, approve the plan, and merge, from a laptop or a phone.

```text
Issue ─► specify ─► clarify loop 🧑 ─► plan/tasks ─► analyze loop 🧑 + approval
      ─► implement ─► converge loop ─► reviews ─► review triage (🧑 escalations) ─► merge 🧑
```

## What makes it different

- **Human-gated loops that repeat until clean.** `/speckit-clarify` asks you
  everything in one round, and `/speckit-analyze` asks about serious findings.
  The agent settles smaller follow-ups itself, and both loops rescan until
  nothing is left. Then you see its decisions and approve or change them.
- **Answer from anywhere.** Cloud agent sessions post their questions on the
  pull request and stop. Reply with one comment, such as
  `@copilot Q1: B, Q2: yes`, from GitHub Mobile, and a new session picks up
  where the last one stopped.
- **Resumable by design.** Each feature's state is committed to
  `specs/<NNN>-<slug>/gates.md`. Any session, on any device, continues with
  `/speckit-agentic-start <issue>`.
- **Parallel without collisions.** The issue number is the feature number.
  Each feature gets one directory, one branch, and one pull request.
- **Separate reviewers, automated triage.** Copilot code review and a
  read-only spec-conformance reviewer review every pull request. A review
  triage agent then applies, rejects, or escalates each comment against the
  spec and constitution. The `SDD gates` check verifies the ledger and the
  review threads before merge.
- **Automation as code.** Intake, reviews, triage, and the dashboard are
  [GitHub Agentic Workflows](https://github.github.com/gh-aw/): versioned
  Markdown with read-only agents, writes through safe outputs, and your own
  Copilot license. They start only on issues written by collaborators, so
  they also work in public repositories.
- **Built on official extension points.** A Spec Kit preset and extension
  customize the core commands without forking them. A sync workflow keeps
  Spec Kit up to date.
- **Ideas earn a spec.** An optional [idea assessment](docs/assessment.md)
  runs Spec Kit's `assess` pipeline on an *Idea assessment* issue. You accept
  the evidence-based `go` or `kill` verdict with one comment. On merge, a
  `go` opens a pre-filled feature request, and a `kill` closes the idea with
  its reason on record.

## Quick start

1. **Open an issue** with the *Feature request (SDD)* form.
2. **Add the `sdd:ready` label.** The intake workflow assigns Copilot with
   the `sdd-developer` agent. You can also assign Copilot yourself, or run
   `/speckit-agentic-start <issue>` in VS Code, the Copilot CLI, or the
   Copilot app.
3. **Answer the questions** when the issue or pull request gets
   `sdd:needs-input`: `@copilot Q1: A, Q2: yes`.
4. **Approve** the plan (`@copilot approve`) when the analyze loop is clean.
5. **Mark the pull request ready.** Review triage handles the review
   comments. Answer each escalated thread in the thread with
   `triage: apply`, `triage: reject <reason>`, or `triage: <instructions>`.
   You can ask `triage: explain <question>` first, but an explanation leaves
   the thread open; reply with a decision afterward. Once the threads are
   resolved, merge.

Not sure an idea is worth building yet? Open an *Idea assessment* issue and
add `assess:ready` first ([idea assessment](docs/assessment.md)).

Read the full cycle in **[docs/process.md](docs/process.md)**.

## Documentation

| Document | Contents |
| --- | --- |
| [Vision](docs/vision.md) | The vision for agent-driven engineering projects: the customer lifecycle and the development cycle as two connected loops that carry a project through four stages: Explore, Design, Prove, and Scale |
| [Process](docs/process.md) | One feature from issue to merge, answer formats, labels, the ledger, troubleshooting |
| [Idea assessment](docs/assessment.md) | The optional step before a feature: assessing an idea to a human-accepted `go` or `kill` through issues and pull requests |
| [Devices](docs/devices.md) | Tracking and continuing work from the web, GitHub Mobile, the Copilot app, IDEs, and the CLI |
| [Setup](docs/setup.md) | Setting up a new repository, manual steps, secrets, models, notifications, public repositories, upgrading Spec Kit, changing the harness |
| [Versioning](docs/versioning.md) | What the template's version numbers mean and how to upgrade a repository created from it ([changelog](CHANGELOG.md)) |
| [Azure](docs/azure.md) | For projects in Azure: stages, networks, what to ask the platform team for, cost, and what isn't tested. Switched off, and easy to remove |
| [Research](docs/research.md) | Platform research, best-practice opinions, design decisions, suggested tools |
| [Diagrams](docs/diagrams/) | [Overview](docs/diagrams/overview.md) · [Human loops](docs/diagrams/human-loops.md) · [Review and merge](docs/diagrams/review-and-merge.md) · [Parallel work](docs/diagrams/parallel-work.md) · [Any device](docs/diagrams/any-device.md) |
| [Constitution](.specify/memory/constitution.md) | Non-negotiable project principles that every plan and review checks |

## Repository layout

```text
.github/
  agents/                sdd-developer (implements), spec-reviewer (reviews),
                         review-triager (applies/rejects/escalates comments),
                         idea-assessor (assesses ideas)
  skills/speckit-*/      Spec Kit skills (generated; don't edit)
  hooks/speckit.json     Session-start context hook (generated)
  instructions/          Path-specific Copilot instructions
  ISSUE_TEMPLATE/        Feature request (SDD), idea assessment, and bug forms;
                         the chooser links to Discussions
  DISCUSSION_TEMPLATE/   The Ideas discussion form
  workflows/             SDD gates, CI, Copilot setup steps, Spec Kit sync,
                         assessment outcome, triage sweep; agentic workflows
                         (*.md, compiled to *.lock.yml): intakes, reviews,
                         triage, dashboard
  copilot-instructions.md
.specify/                Spec Kit project: constitution, templates, scripts,
                         installed extensions and preset (generated)
  assessments/<NNN>-<slug>/  One directory per idea assessment: intake,
                         research, problem, concept, decision, gates.md
specs/<NNN>-<slug>/      One directory per feature: spec, plan, tasks,
                         gates.md (ledger), questions.md
tooling/
  speckit/               Sources for the agentic-sdd preset, the agentic
                         extension, the git config, and the pinned VERSION
  ci/                    SDD gates, author gate, triage sweep, and outcome logic
  repo/                  Labels, ruleset, setup and enable scripts
  tests/                 Harness unit tests
infra/                   Terraform and an example app for Azure, switched off;
                         without Azure, you can delete it
docs/                    Process documentation and diagrams
REVIEW.md                Review guidelines for people and agents
CONTRIBUTING.md          How outsiders contribute; agents act on maintainers' requests only
CHANGELOG.md             Template releases (Keep a Changelog, SemVer)
SECURITY.md              Private vulnerability reporting
LICENSE                  MIT
```

## Requirements

- GitHub Copilot with the cloud agent enabled for the repository, and two
  personal access tokens as repository or organization secrets for the
  agentic workflows (`COPILOT_GITHUB_TOKEN`, `GH_AW_AGENT_TOKEN`; see
  [setup](docs/setup.md#secrets-for-the-agentic-workflows)).
- To enforce the checks with rulesets: a public repository, GitHub Pro, or
  GitHub Team (see [setup](docs/setup.md)).
- For local work: [uv](https://docs.astral.sh/uv/), Python 3.11 or later,
  git, and bash or PowerShell. Install the Specify CLI with
  `uv tool install specify-cli==$(cat tooling/speckit/VERSION)`.

## Contributing, security, and license

Outside ideas and questions go to
[Discussions](https://github.com/PerfectThymeTech/agentic-engineering/discussions)
(*Ideas* and *Q&A*). Agents never act on Discussions: maintainers re-file the
ideas they accept as issues, and agents act only on requests that maintainers
write or re-file ([CONTRIBUTING.md](CONTRIBUTING.md)). Report vulnerabilities
privately ([SECURITY.md](SECURITY.md)). Licensed under the
[MIT License](LICENSE).

## Versions

The template follows [Semantic Versioning](https://semver.org/). Releases are
listed in [CHANGELOG.md](CHANGELOG.md); [docs/versioning.md](docs/versioning.md)
explains what each version number means and how to upgrade a repository you
created from the template.

Temporary change for a test.
