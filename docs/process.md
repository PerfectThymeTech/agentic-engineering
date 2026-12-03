# The development cycle

This guide describes how a feature moves from an idea to merged code in this
repository. Agents do the specification, planning, implementation, and
reviews. People make every decision: they answer the questions, approve the
plan, and merge. You can do every human step from a laptop, the web, or
GitHub Mobile.

- [Overview diagram](diagrams/overview.md)
- [Clarify and analyze loops](diagrams/human-loops.md)
- [Review and merge](diagrams/review-and-merge.md)
- [Parallel features](diagrams/parallel-work.md)
- [Any-device access](diagrams/any-device.md) and the [device guide](devices.md)

## Roles

| Role | Who or what | Responsibilities |
| --- | --- | --- |
| Requester | Any collaborator | Opens the issue and answers questions about intent |
| Maintainer | A person with write access | Triages, answers or delegates questions, approves implementation, merges |
| SDD developer | The `sdd-developer` custom agent: a Copilot cloud agent session, or Copilot in VS Code, the CLI, or the Copilot app | Writes the spec, plan, tasks, and code; asks the questions; keeps the PR status current |
| Spec-conformance reviewer | The `SDD spec-conformance review` Automation, which follows `.github/agents/spec-reviewer.agent.md` | Independent, read-only review of the PR against its spec |
| Code reviewer | Copilot code review | Bugs, security, and code quality |
| Gatekeeper | The `SDD gates` and `CI` GitHub Actions workflows | Deterministic checks of the gate ledger and the build |

## The pipeline at a glance

| # | Stage | Who acts | Output | Gate to leave the stage |
| --- | --- | --- | --- | --- |
| 1 | Capture | Requester | Issue (Feature request form) | Maintainer adds `sdd:ready` |
| 2 | Specify | Agent | `specs/<NNN>-<slug>/spec.md`, draft PR, `gates.md` | Spec written |
| 3 | Clarify loop | Human ↔ agent | Answers recorded in `spec.md` | A fresh scan finds **no** questions (`clarify: passed`) |
| 4 | Plan and tasks | Agent | `plan.md`, `research.md`, `data-model.md`, `contracts/`, `tasks.md` | Both written |
| 5 | Analyze loop | Human ↔ agent | Fixes applied in the spec, plan, or tasks | A fresh pass finds **no** findings, and a human approves (`analyze: passed`, `approval: approved`) |
| 6 | Implement and converge | Agent | Code and tests; every task checked | `/speckit-converge` reports `Converged`; tests pass |
| 7 | Review | Separate agents and CI | PR reviews and checks | Findings fixed or dismissed; checks green |
| 8 | Merge | Maintainer | Squash merge closes the issue | — |

`NNN` is the issue number, zero-padded to three digits. Issue #42 becomes
`specs/042-<slug>/`.

## 1. Capture the request

Open an issue with **Feature request (SDD)**. It works in the browser and in
GitHub Mobile. Describe the problem, the users, and testable acceptance
criteria. Add technical direction only if you have a preference: the plan
decides how to build it. The form adds the `sdd:feature` and `sdd:triage`
labels.

Bugs use the **Bug report** form and follow the same pipeline at a smaller
scale. The bug gets its own feature directory; its spec states the expected
behavior and names any requirement it restores (for example,
`Restores FR-003 of specs/042-photo-albums`), and its first task is a failing
test that reproduces the bug. The loops are short for a well-described bug.
Small changes that don't alter behavior (documentation, CI, dependency bumps)
can skip SDD: open a pull request with the `sdd:exempt` label and a reason.

## 2. Start the agent

Choose one way to start:

| Start from | How |
| --- | --- |
| Any device, hands-off | Add the `sdd:ready` label. The **SDD intake** Automation checks that the issue is complete. If information is missing, it comments with questions and adds `sdd:needs-info`. Otherwise, it assigns Copilot with the `sdd-developer` agent. |
| Web or GitHub Mobile | Assign the issue to **Copilot** and pick the `sdd-developer` custom agent in the dialog. |
| VS Code, the Copilot CLI, or the Copilot app | In a checkout, run `/speckit-agentic-start 42`. |
| Terminal | `gh agent-task create "Run /speckit-agentic-start #42" --custom-agent sdd-developer` (preview) |

The agent runs `/speckit-agentic-start`. That command reads the gate ledger
and continues from wherever the feature stands, so the same command works for
a new feature and for resuming one.

## 3. Specify

`/speckit-specify` creates `specs/<NNN>-<slug>/spec.md` from the issue,
records `**Issue**: #NNN`, creates the gate ledger `gates.md`, and opens a
draft pull request titled `[#NNN] <title>` that closes the issue. Locally, the
branch is `<NNN>-<slug>`. Cloud agent sessions keep their own `copilot/*`
branch. The `git` extension commits after each phase, so progress is always
pushed.

## 4. Clarify loop (human)

The agent scans the spec across Spec Kit's ambiguity taxonomy (scope, data,
UX, non-functional, integration, edge cases, constraints, terminology, and
done criteria) and asks up to five questions per round. Each question comes
with a recommended answer. The loop repeats with a fresh scan after every
round, and ends only when a scan finds nothing left to ask.

**How you answer depends on where the agent runs:**

- **Live session** (VS Code, the CLI, or the Copilot app): the agent asks one
  question at a time. Reply in chat.
- **Cloud agent** (issue assignment, `@copilot`, or an Automation): cloud
  sessions can't pause for input. The agent writes the round's questions to
  `specs/<feature>/questions.md`, lists them in the pull request's status
  block, sets `awaiting: human`, and stops. The PR and issue get the
  `sdd:needs-input` label. Answer with **one** pull request comment:

  ```text
  @copilot Q1: B, Q2: yes, Q3: 15 minutes
  ```

  The comment starts a new agent session on the same branch. That session
  integrates the answers and runs the next round.

| Reply | Meaning |
| --- | --- |
| `Q1: B` | Choose option B |
| `Q2: yes` (or `recommended`) | Accept the agent's recommendation |
| `Q3: 15 minutes` | A short custom answer (five words or fewer) |
| `defer Q4: <reason>` | Defer a low-impact question. Scope, security, data, and acceptance questions can't be deferred. |

## 5. Plan and tasks

When clarify passes, the agent runs `/speckit-plan` using the issue's
*Technical direction*, the constitution, and the conventions already in the
code. Then it runs `/speckit-tasks`. If the plan or tasks change after you
approved them, the ledger resets the analyze gate and the approval, so you
always approve what actually gets built.

For large features, `/speckit-github-taskstoissues` turns independent task
groups into sub-issues. Each sub-issue can go to a different person or agent.

## 6. Analyze loop and approval (human)

`/speckit-analyze` checks the spec, plan, and tasks for consistency, coverage
gaps, ambiguity, and constitution conflicts. In this repository it's
interactive: **each finding becomes a question** with a recommended fix:

```text
Question: How should we resolve FR-007 having no implementing task? (C1, HIGH)
Recommended: Option A: add task T019 to implement the export endpoint in phase 3.
| A | Add task T019 ... | B | Drop FR-007 from scope ... | Short | Your own resolution |
```

Your answer is applied where the problem originates: the spec, plan, or
tasks. Then analysis runs again, until a pass reports no findings. CRITICAL
and HIGH findings must be fixed. You can accept a MEDIUM or LOW finding as a
known risk with `accept Q3: <reason>`; the agent records it in `gates.md`.

The loop ends with an explicit approval question. Answer
`@copilot approve` (or `Q1: A`) to start implementation, or describe the
changes you want.

## 7. Implement and converge

`/speckit-implement` works through `tasks.md` phase by phase, writing tests
first where the constitution requires them, and commits after each phase.
Then `/speckit-converge` compares the code with the spec, plan, and tasks. Any
gap becomes a new task, the agent implements it, and converge runs again,
until the result is `Converged`. After five passes without converging, the
agent stops and asks you how to proceed.

When every gate passes, `/speckit-agentic-pr` refreshes the status block.
Locally, it marks the pull request ready for review. In a cloud session, it
tells you to select **Ready for review**, which is one tap in GitHub Mobile.

## 8. Review by separate agents

Moving the pull request out of draft starts the reviews:

1. **Spec-conformance review.** The Automation reads the feature directory
   and the constitution. It posts one review with a requirement → code → test
   table, and labels the PR `sdd:spec-conformant` or
   `sdd:spec-changes-requested`. It also requests Copilot code review.
2. **Copilot code review.** It reviews code quality, bugs, and security using
   `REVIEW.md` and the repository instructions. When rulesets are available,
   the ruleset requests it automatically on every push.
3. **Checks.** `SDD gates` requires every gate passed, every task checked,
   and no open questions on a pull request that isn't a draft. `CI` runs the
   harness tests and your project's build and tests.

To fix findings, comment `@copilot address the spec-conformance review` or
`@copilot address the code review comments`, or use **Fix with Copilot** on a
comment. After the fixes, add `sdd:re-review` to run the spec-conformance
review again.

## 9. Merge

A maintainer squash-merges when the reviews are addressed and the checks are
green. The squash commit uses the PR title (`[#42] ...`), and `Closes #42`
closes the issue. The feature directory stays in `specs/` as the permanent
record of what was built and why (Spec Kit's *flow-forward* persistence
model). Later changes get a new issue and a new feature directory.

## Labels

| Label | Meaning |
| --- | --- |
| `sdd:feature`, `bug` | Request type (set by the issue forms) |
| `sdd:triage` → `sdd:ready` | New request → triaged; `sdd:ready` starts the intake Automation |
| `sdd:needs-info` | The intake Automation found missing information in the issue |
| `sdd:specify` … `sdd:review` | Current phase. `SDD gates` mirrors it from `gates.md` onto the PR and the issue. |
| `sdd:needs-input` | **Waiting on you.** Save the filter `is:open label:sdd:needs-input` in GitHub Mobile. |
| `sdd:re-review` | Ask the spec-conformance reviewer to review again |
| `sdd:spec-conformant`, `sdd:spec-changes-requested` | Spec-conformance verdict |
| `sdd:exempt` | The PR doesn't change behavior, so no spec is required |
| `constitution` | The PR amends the constitution |

## The gate ledger

`specs/<feature>/gates.md` is the single source of truth for progress. Its
front matter records each gate. A human answer moves a gate forward; agents
update the ledger with `gates.py` and never on the human's behalf.

| Key | Values | Set by |
| --- | --- | --- |
| `awaiting` | `human`, `agent`, `none` | Every command; `human` means open questions |
| `clarify` | `pending`, `in-progress`, `passed` | The clarify loop, after a clean scan |
| `plan`, `tasks` | `pending`, `done` | Plan and tasks (reset when they change after approval) |
| `analyze` | `pending`, `in-progress`, `passed` | The analyze loop, after a clean pass |
| `approval`, `approved_by` | `pending`, `approved`; the approver's login | The human's approval answer |
| `implement`, `converge` | `pending` … `done`; `converged` | Implement and the converge loop |
| `clarify_rounds`, `analyze_passes`, `converge_passes`, `accepted_risks` | counts | The loops |

The body records accepted risks and a dated history. To see a feature's status
anywhere, run `/speckit-agentic-status`, or read the status block in the PR.

## Commands

| Skill | Use |
| --- | --- |
| `/speckit-agentic-start <issue>` | Start or resume a feature and advance to the next human gate |
| `/speckit-agentic-status [issue]` | Show the phase, gates, open questions, and next step (read-only) |
| `/speckit-agentic-pr` | Open or refresh the PR status block; mark the PR ready when all gates pass |
| `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge` | The individual SDD stages (customized by the `agentic-sdd` preset) |
| `/speckit-checklist` | Optional requirement-quality checklists that a human signs off |
| `/speckit-github-taskstoissues` | Split a large feature's tasks into sub-issues |
| `/speckit-constitution` | Amend the constitution (in its own PR with the `constitution` label) |

## Working in parallel

Many people and agents can build features at the same time because:

- Feature numbers are issue numbers, so two features never share a number.
- Each feature has its own directory, branch, and pull request. `SDD gates`
  fails a pull request that touches two feature directories, or that changes
  behavior under a feature directory belonging to an issue the PR doesn't
  close.
- The current-feature pointer (`.specify/feature.json`) is local and
  gitignored. Each session rebuilds it from the issue number, the branch name,
  or the branch diff.
- Shared assets (the constitution, `.specify/`, `tooling/`, and `.github/`)
  change only in dedicated pull requests.
- Each requester answers their own feature's questions on that feature's pull
  request, so people don't block each other.

When two pull requests conflict in shared code, merge the first and ask the
agent on the second: `@copilot rebase on main and resolve conflicts`.

## Changing shared things

| Change | How |
| --- | --- |
| Project principles | Run `/speckit-constitution` in a PR with the `constitution` label; bump the version |
| SDD behavior (loops, questions, ledger) | Edit `tooling/speckit/presets/agentic-sdd/` or `tooling/speckit/extensions/agentic/`, push a branch, and let **Spec Kit sync** regenerate `.specify/` and `.github/skills/` |
| Spec Kit version | Edit `tooling/speckit/VERSION`, or run **Spec Kit sync** from the Actions tab with a version; it opens a PR |
| Automations | Edit `tooling/repo/automations/*.json`, then run `tooling/repo/sync-automations.sh` |
| Labels, merge settings, ruleset | Edit `tooling/repo/`, then run `tooling/repo/setup-repo.sh` |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| Copilot didn't react to my comment | Start the comment with `@copilot`. Only people with write access can trigger the agent. Look for the 👀 reaction. |
| Checks don't run on Copilot's PR | Approve the workflow run in the PR, or turn off *Require approval for workflow runs* (see [setup](setup.md#manual-steps)). |
| "No active feature found" | Run `/speckit-agentic-start <issue>`, or set `SPECIFY_FEATURE_DIRECTORY=specs/<feature>`. |
| The session ended mid-task (Actions sessions stop at 59 minutes) | Comment `@copilot continue`. The ledger and commits make resuming safe. |
| The ledger looks wrong | Ask the agent to fix it with the human answers as evidence, or edit `gates.md` in the PR. The reviewers check it against the recorded answers. |
| Spec-conformance review didn't run | It runs when a PR leaves draft. Add `sdd:re-review` to run it again, and check the run in the **Agents** tab. |
