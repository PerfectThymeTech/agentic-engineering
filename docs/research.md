# Research and design decisions

This page records what was researched (December 2026), the opinions that came
out of it, and why the baseline is built the way it is. Sources are linked
inline; check them for changes before you rely on details.

## What the platform offers

### Spec Kit (v1.4.7, released 2026-12-02)

- **Process.** Core SDD: `constitution → specify → clarify → plan → checklist →
  tasks → analyze → implement → converge`. `converge` (new in 1.x) compares
  the code with the artifacts and appends missing tasks until the result is
  `Converged`. Clarify asks up to five questions per session; analyze is a
  read-only report that suggests fixes for the user to approve
  ([command reference](https://github.github.io/spec-kit/reference/agentic-sdd.html)).
- **Copilot integration.** `specify init --integration copilot` installs
  skills (`.github/skills/speckit-*/SKILL.md`, invoked as `/speckit-*`) and
  runtime events through `.github/hooks/speckit.json`
  ([Copilot integration](https://github.github.io/spec-kit/integrations/copilot.html)).
- **Customization without forking.** *Presets* override or compose commands
  and templates with `prepend`, `append`, `wrap` (`{CORE_TEMPLATE}`), or
  `replace-section`. *Extensions* add commands, templates, scripts, hooks
  (`before_*`/`after_*` for every core command), and runtime events.
  *Project-local overrides*, *workflows* (with resumable review gates),
  *bundles*, and *catalogs* complete the set
  ([customization](https://github.github.io/spec-kit/how-to/customization.html),
  [preset API](https://github.github.io/spec-kit/presets/api.html),
  [extension API](https://github.github.io/spec-kit/extensions/api.html)).
- **Bundled extensions.** `git` provides feature branches, numbering,
  `GIT_BRANCH_NAME`, `--number`, `--allow-existing-branch`, and per-phase
  auto-commit hooks. `github` provides `taskstoissues`. `agent-context` is
  opt-in and writes into the shared agent context file.
- **Parallel-safety primitives.** `SPECIFY_FEATURE_DIRECTORY`,
  `SPECIFY_FEATURE_NO_PERSIST`, a gitignored `.specify/feature.json`, and
  timestamp numbering ([core commands](https://github.github.io/spec-kit/overview/core.html)).
- **Persistence models.** Flow-back, flow-forward, living spec, and
  constitution-only ([persisting specs](https://github.github.io/spec-kit/how-to/persisting-specs.html)).
- **How Spec Kit builds itself.** Label-gated agentic workflows, human
  maintainers who decide every handoff, and conventional CI for deterministic
  checks ([agentic SDLC](https://github.github.io/spec-kit/guides/agentic-sdlc.html)).

### GitHub Copilot

- **Cloud agent sessions** start from issue assignment, the Agents tab,
  GitHub Mobile, the Copilot app, IDEs, `gh agent-task`, the CLI
  (`/delegate`), and the REST API. You steer them with `@copilot` pull request
  comments or the session prompt box. A session works on one branch
  (`copilot/*`) and opens one pull request
  ([start sessions](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/start-copilot-sessions),
  [manage and track](https://docs.github.com/en/copilot/how-tos/copilot-on-github/use-copilot-agents/manage-and-track-agents)).
- **Two environments.** Cloud-sandbox sessions continue across the web,
  Mobile, the Copilot app, and CLI `/resume`. Actions-based sessions (issue
  assignment, Automations) use `copilot-setup-steps.yml`, are limited to 59
  minutes, and are fully non-interactive. Neither environment can pause to
  wait for a user's answer
  ([Copilot on GitHub](https://docs.github.com/en/copilot/concepts/copilot-surfaces/copilot-on-github),
  [hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference)).
- **Customization.** Custom agents (`.github/agents/*.agent.md`, selectable in
  the assign dialog, Mobile, the CLI, and the API), repository and
  path-specific instructions (`excludeAgent: code-review | cloud-agent`),
  skills, hooks (`.github/hooks/*.json`, read from the default branch by the
  cloud agent), MCP servers, and Agents secrets and variables (which replace
  the `copilot` environment)
  ([custom agents](https://docs.github.com/en/copilot/reference/custom-agents-configuration),
  [instructions](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/add-custom-instructions/add-repository-instructions),
  [secrets and variables](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/configure-secrets-and-variables)).
- **Copilot code review** reads repository instructions and `REVIEW.md` from
  the PR branch. It can run automatically through the `copilot_code_review`
  ruleset rule. Its review effort and instruction settings have a REST API.
  Copilot approvals (new in October 2026) can count toward required reviews,
  but the person who asked Copilot for a pull request can't approve it
  ([code review](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/use-code-review),
  [risks and mitigations](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/risks-and-mitigations)).
- **Automations** run the agent on schedules, on about 30 repository events,
  or through the API. They're managed in the Agents tab, the Copilot app,
  VS Code, or the REST API (preview), and aren't stored in Git. They're
  available for private and internal repositories only
  ([about Automations](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/about-automations)).
- **GitHub Agentic Workflows** (`gh aw`, generally available since October 2026)
  are Markdown workflows compiled to Actions, with safe outputs. They are the
  "automation as code" alternative to Automations
  ([about agentic workflows](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/about-github-agentic-workflows)).
- **Mobile and the Copilot app.** You can start sessions (picking the
  environment, branch, custom agent, and model), view native logs, steer,
  stop, use "Fix with Copilot", and get notifications. The CLI's `/remote on`
  exposes a local session to the web and Mobile
  ([mobile](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/cloud-agent/use-cloud-agent-on-mobile),
  [CLI remote](https://docs.github.com/en/copilot/how-tos/copilot-cli/use-copilot-cli/steer-remotely)).

### Interactive sign-in from a phone

Researched for [sign in from your phone](phone-sign-in.md).

- **Cloud sessions have no screen.** Both cloud environments run Playwright
  headless, so a human can't complete a login or MFA in the agent's browser.
- **CLI remote control** lets you steer an interactive CLI session from
  GitHub.com or GitHub Mobile while the host stays online. It needs the *Store
  local sessions in the Cloud* policy set to **View and control** for
  organization or enterprise seats, isn't available with `--prompt`, and is
  re-enabled automatically when you resume a session. The `remoteSessions`
  setting turns it on for new sessions, but `copilot config` can't change it,
  so the setup edits `settings.json`. Slash commands don't work remotely
  ([about remote control](https://docs.github.com/en/copilot/concepts/agent-capabilities/agent-powered-workflows-and-operations/about-remote-control),
  [config reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference)).
- **Codespaces** can be created and started from a phone browser. Private
  forwarded ports are served at `https://<codespace>-<port>.app.github.dev`
  after GitHub sign-in. The idle timeout is at most 240 minutes and is reset
  by typing and terminal output; a codespace lives at most 12 hours
  ([ports](https://docs.github.com/en/codespaces/developing-in-a-codespace/forwarding-ports-in-your-codespace),
  [timeout](https://docs.github.com/en/codespaces/setting-your-user-preferences/setting-your-timeout-period-for-github-codespaces)).
  In a codespace, a stored `/login` takes precedence over the codespace's
  `GITHUB_TOKEN` ([CLI authentication](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/authenticate-copilot-cli)).
- **`desktop-lite`** adds a Fluxbox desktop with noVNC on port 6080
  ([feature](https://github.com/devcontainers/features/tree/main/src/desktop-lite)).
  Two behaviors found while testing version 1.2.10: the VNC server asks for a
  password only if `VNC_PASSWORD` is set in the container's runtime
  environment (otherwise it starts with `-SecurityTypes None`, no password
  at all), and `tigervncserver` copies the password file at startup, but the
  running server rereads that copy on every connection. The setup sets
  `containerEnv.VNC_PASSWORD` and replaces both files at every start.
- **Playwright MCP** runs headed by default with a persistent profile
  (`--user-data-dir`), and supports `--isolated`, `--storage-state`,
  `--secrets`, and `--headless`. It isn't a security boundary
  ([README](https://github.com/microsoft/playwright-mcp)). Chromium offers to
  save passwords in that profile unless a managed policy turns the password
  manager off; Chrome for Testing reads `/etc/opt/chrome_for_testing/policies`.
- **Custom environments.** The `ghcr.io/github/copilot-host/copilotd`
  feature registers a codespace as an environment for clients that support
  custom environments, and wakes it on connect
  ([custom environment](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/create-a-custom-environment)).
  Whether GitHub Mobile lists them isn't documented.

## Opinions: best practices

1. **The issue is the input, the spec is the contract, the pull request is the
   conversation.** Every artifact has one home. Intent lives in `spec.md` and
   decisions in `## Clarifications`, not in chat history that a phone can't
   reach.
2. **Keep gate state in Git, not in an agent's memory.** A ledger
   (`gates.md`) that is committed with the work makes any session on any
   device resumable, and lets CI verify the process deterministically.
3. **Design human gates as asynchronous first.** Cloud sessions can't wait for
   answers, so the agent posts its questions and stops, and the human replies
   whenever they're free. When a human *is* present (IDE, CLI, app), the same
   command asks live, one question at a time.
4. **Repeat loops until they're clean, not a fixed number of times.** Clarify
   and analyze rerun a fresh pass after every set of answers and close only
   on an empty result. Low-impact deferrals and LOW or MEDIUM risk acceptance
   are explicit, recorded human decisions.
5. **Put deterministic guardrails around non-deterministic agents.** Agents
   write; scripts verify. `SDD gates` checks the ledger, the open questions,
   unchecked tasks, `[NEEDS CLARIFICATION]` markers, and the
   one-feature-per-PR rule.
6. **Separate duties.** The implementer, the spec-conformance reviewer
   (read-only, triggered by an Automation), and Copilot code review are
   different agents with different instructions and tools. A human merges.
   Review comments are triaged by yet another agent against the spec and
   constitution. Reviewers don't fix their own findings, and nobody
   silently drops a finding: each one is applied, rejected with evidence, or
   escalated to a person.
7. **Customize Spec Kit through its extension points, not forks.** The preset
   wraps core commands, so Spec Kit upgrades keep flowing. A sync workflow
   regenerates everything and verifies that the customizations still compose.
8. **Make parallel work collision-free by construction.** Use issue numbers
   as feature numbers, one directory per feature, the flow-forward
   persistence model, a local feature pointer, and no shared agent-context
   file.
9. **Commit after every phase.** Pushed progress shows up on every device, and
   the session can be resumed if it times out.
10. **Keep always-on instructions short; put procedures in skills.** Skills
    load on demand, so the repository instructions stay small and apply to
    every agent, including code review.

## Combinations that make this work

- **The pull request as a mobile control surface.** `questions.md`, the PR
  status block, and `@copilot Q1: B, Q2: yes` replies turn GitHub Mobile into
  the cockpit for clarify and analyze loops.
- **Labels mirrored from the ledger.** `SDD gates` copies the phase and
  `sdd:needs-input` onto the PR and its issue, so the saved filter
  `label:sdd:needs-input` becomes a personal inbox.
- **Session-start context.** A Spec Kit runtime event (`session_start`)
  restores the feature pointer and tells every new session which feature
  it's on and whether a human is needed.
- **Automations as code.** The Automation definitions are kept in
  `tooling/repo/automations/` and replayed with a script, so a template
  repository can carry them even though GitHub stores Automations outside Git.
- **Live interviews from a phone.** The Copilot CLI with `/remote on` (on a
  laptop or in a Codespace) runs the clarify loop live while you answer on
  GitHub Mobile.
- **Sign-in from a phone.** A codespace with a password-protected virtual
  desktop, a headed Playwright browser, and CLI remote control lets you sign
  in (MFA included) from your phone's browser while Copilot waits. The
  `browser-sign-in` skill keeps credentials out of the agent's hands.
- **Upgrade bot.** **Spec Kit sync** works like Dependabot for Spec Kit: it
  regenerates the skills, checks the composition, and opens a PR.

## Other tools worth adding

| Tool | Why | When |
| --- | --- | --- |
| GitHub Projects | A board grouped by the `sdd:*` phase labels, for a portfolio view on any device | More than a handful of features in flight |
| GitHub Agentic Workflows (`gh aw`) | Reviewer or triage as versioned Markdown with safe outputs, instead of Automations | Public repositories (no Automations), or when you need everything in Git |
| Codespaces | A cloud dev environment for live CLI sessions with `/remote on`, and for signing in to web apps from a phone. Configured in `.devcontainer/` ([guide](phone-sign-in.md)) | You want live interviews or interactive sign-in without keeping a laptop awake |
| Copilot Memory and Spaces | Repository facts and product context for every session | Domain knowledge that doesn't belong in the constitution |
| Playwright MCP (on by default in the cloud agent) | Lets the agent verify UI acceptance scenarios | Web UI features |
| Rulesets, merge queue, Copilot approvals | Enforce the checks, serialize merges of parallel features, and require an independent agent's approval | GitHub Pro or Team, or a public repository |
| Code scanning, secret scanning, Dependabot alerts | Security signals that Automations can turn into fixes | Public repositories, or GitHub Advanced Security |
| Spec Kit community extensions (for example, Quality Gates or Architecture Guard) | Extra policy and drift checks | Review their source first; catalog listing isn't an endorsement |

## Constraints found in this repository

- **Rulesets and branch protection** aren't available for this private
  repository on its current plan, so merge enforcement is documented and the
  ruleset is ready to apply ([setup](setup.md)).
- **Workflow runs on Copilot's pull requests** need approval by default. This
  can only be changed in the web UI.
- **Automations can't be bound to a custom agent through the public API.**
  The reviewer Automation reads the `spec-reviewer` agent file, and the intake
  Automation is configured to allow `sdd-developer`.
- **Codespace creation wasn't tested end to end.** The phone sign-in setup was
  built and tested in a local dev container (desktop password, headed
  Chromium, Playwright MCP, a simulated sign-in through noVNC, the tmux
  session). Remote control, Codespaces port forwarding, and the sign-in on a
  real phone need a manual check; see the guide's troubleshooting table.
