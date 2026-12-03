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

- **Human-gated loops that repeat until clean.** `/speckit-clarify` asks
  questions round after round until a fresh scan finds nothing.
  `/speckit-analyze` turns every finding into a question for you, applies
  your answer, and analyzes again until no findings remain. Then it asks for
  your approval.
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
  read-only spec-conformance reviewer (a Copilot Automation) review every
  pull request. A review triage Automation then applies, rejects, or escalates
  each comment against the spec and constitution. The `SDD gates` check
  verifies the ledger and the review threads before merge.
- **Built on official extension points.** A Spec Kit preset and extension
  customize the core commands without forking them. A sync workflow keeps
  Spec Kit up to date.

## Quick start

1. **Open an issue** with the *Feature request (SDD)* form.
2. **Add the `sdd:ready` label.** The intake Automation assigns Copilot with
   the `sdd-developer` agent. You can also assign Copilot yourself, or run
   `/speckit-agentic-start <issue>` in VS Code, the Copilot CLI, or the
   Copilot app.
3. **Answer the questions** when the issue or pull request gets
   `sdd:needs-input`: `@copilot Q1: A, Q2: yes`.
4. **Approve** the plan (`@copilot approve`) when the analyze loop is clean.
5. **Mark the pull request ready.** Review triage handles the review
   comments. Answer any escalated thread with `triage: apply` or
   `triage: reject <reason>`, then merge.

Read the full cycle in **[docs/process.md](docs/process.md)**.

## Documentation

| Document | Contents |
| --- | --- |
| [Process](docs/process.md) | The end-to-end development cycle: roles, stages, answer formats, labels, ledger, troubleshooting |
| [Devices](docs/devices.md) | Tracking and continuing work from the web, GitHub Mobile, the Copilot app, IDEs, and the CLI |
| [Sign in from your phone](docs/phone-sign-in.md) | A codespace where you steer the Copilot CLI from GitHub Mobile and sign in (MFA included) to web apps that Copilot tests |
| [Setup](docs/setup.md) | What is configured, manual steps, reusing the template, upgrading Spec Kit, changing the harness |
| [Research](docs/research.md) | Platform research, best-practice opinions, design decisions, suggested tools |
| [Diagrams](docs/diagrams/) | [Overview](docs/diagrams/overview.md) · [Human loops](docs/diagrams/human-loops.md) · [Review and merge](docs/diagrams/review-and-merge.md) · [Parallel work](docs/diagrams/parallel-work.md) · [Any device](docs/diagrams/any-device.md) · [Phone sign-in](docs/diagrams/phone-sign-in.md) |
| [Constitution](.specify/memory/constitution.md) | Non-negotiable project principles that every plan and review checks |

## Repository layout

```text
.devcontainer/           Codespace: virtual desktop, Copilot CLI, Playwright
.github/
  agents/                sdd-developer (implements), spec-reviewer (reviews),
                         review-triager (applies/rejects/escalates comments)
  skills/speckit-*/      Spec Kit skills (generated; don't edit)
  skills/browser-sign-in/ Hand web sign-ins to the human
  hooks/speckit.json     Session-start context hook (generated)
  instructions/          Path-specific Copilot instructions
  ISSUE_TEMPLATE/        Feature request (SDD) and bug forms
  workflows/             SDD gates, CI, Copilot setup steps, Spec Kit sync
  copilot-instructions.md
.specify/                Spec Kit project: constitution, templates, scripts,
                         installed extensions and preset (generated)
specs/<NNN>-<slug>/      One directory per feature: spec, plan, tasks,
                         gates.md (ledger), questions.md
tooling/
  speckit/               Sources for the agentic-sdd preset, the agentic
                         extension, the git config, and the pinned VERSION
  ci/                    SDD gates logic
  codespace/             Remote-controlled CLI session and sign-in desktop
  repo/                  Labels, ruleset, Automations, setup scripts
  tests/                 Harness unit tests
docs/                    Process documentation and diagrams
REVIEW.md                Review guidelines for people and agents
```

## Requirements

- GitHub Copilot with the cloud agent enabled for the repository.
  Automations need a private or internal repository.
- To enforce the checks with rulesets: a public repository, GitHub Pro, or
  GitHub Team (see [setup](docs/setup.md)).
- For local work: [uv](https://docs.astral.sh/uv/), Python 3.11 or later,
  git, and bash or PowerShell. Install the Specify CLI with
  `uv tool install specify-cli==$(cat tooling/speckit/VERSION)`.
- Optional: GitHub Codespaces, to steer the Copilot CLI from your phone and
  sign in to web apps that Copilot tests ([guide](docs/phone-sign-in.md)).
