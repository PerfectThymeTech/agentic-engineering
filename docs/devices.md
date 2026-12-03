# Work from any device

You can track and continue any feature from a laptop, the web, or your phone.
Continuity doesn't depend on reopening one particular agent session. The
state of every feature is committed to its branch and shown on its pull
request:

- **Branch**: the spec, plan, tasks, code, the gate ledger `gates.md`, and
  open questions in `questions.md`.
- **Pull request**: a status block with the phase, the gates, and the open
  questions; the conversation; reviews; checks.
- **Issue**: phase labels (`sdd:clarify`, `sdd:analyze`, …) and
  `sdd:needs-input` when the agent is waiting on you.

Any new session on any device runs `/speckit-agentic-start <issue>`, reads
that state, and resumes exactly where the last session stopped. See the
[diagram](diagrams/any-device.md). To sign in to web apps that Copilot tests,
see [sign in from your phone](phone-sign-in.md) and its
[diagram](diagrams/phone-sign-in.md).

## What each client can do

| Task | Web | GitHub Mobile | Copilot app | VS Code / JetBrains | Copilot CLI |
| --- | --- | --- | --- | --- | --- |
| Open a feature request (issue form) | ✅ | ✅ | — | ✅ (GitHub extension) | `gh issue create` |
| Start the agent (`sdd:ready`, or assign Copilot with `sdd-developer`) | ✅ | ✅ | ✅ (cloud session) | ✅ (delegate to cloud) | `/delegate`, `gh agent-task create` |
| Watch session logs | ✅ Agents tab | ✅ native logs | ✅ | ✅ Agents view | `gh agent-task view --follow` |
| Steer a running cloud session | ✅ prompt box | ✅ follow-up | ✅ | ✅ | `copilot --resume` / `/resume` |
| Answer questions asynchronously (`@copilot Q1: B …`) | ✅ | ✅ | ✅ | ✅ | `gh pr comment` |
| Answer questions live, one at a time | — | via CLI remote control | ✅ local session | ✅ agent mode | ✅ |
| Sign in to a page Copilot is testing (MFA too) | ✅ codespace desktop | ✅ codespace desktop ([guide](phone-sign-in.md)) | ✅ local session | ✅ local browser | ✅ local or codespace |
| Review, request changes, merge | ✅ | ✅ | ✅ (via GitHub) | ✅ | `gh pr merge` |
| Get notified when you're needed | ✅ | ✅ push notifications | ✅ | — | — |

## Two kinds of cloud sessions

Copilot runs agent sessions in two kinds of GitHub-hosted environments:

| | Cloud sandbox | Actions-based |
| --- | --- | --- |
| Started by | The Copilot tab (web or Mobile), the Copilot app, `/delegate` and `--cloud` in the CLI | Assigning an issue to Copilot, Automations |
| Continue on another device | Yes: web, Mobile, the Copilot app, `/resume` in the CLI | Follow logs anywhere; steer from the web or with `@copilot` PR comments |
| Environment | No setup file; needs only bash, git, and python3 | `.github/workflows/copilot-setup-steps.yml` (installs the Specify CLI) |
| Time limit | Session-based | 59 minutes per session; comment `@copilot continue` to resume |

Both kinds can run the full SDD pipeline, and neither can pause mid-session to
wait for your answer. That's why questions go to `questions.md` and the pull
request, and you answer with a comment whenever it suits you.

Neither has a screen either: Playwright runs headless, so nobody can sign in
to a page that Copilot is testing. For pages behind a login, run the session
in a codespace instead ([sign in from your phone](phone-sign-in.md)).

## Recipes

### Capture an idea on your phone

1. GitHub Mobile → repository → **Issues** → **New** → **Feature request (SDD)**.
2. Fill in the problem, users, and acceptance criteria, then add the
   `sdd:ready` label.
3. The intake Automation assigns Copilot. Within minutes, you get a
   notification for the draft pull request.

### Answer questions while away from your desk

1. Open the pull request from the notification, or from your saved filter
   `is:open label:sdd:needs-input`.
2. Read the **SDD status** block. It lists each question with the recommended
   option. The full context is in `specs/<feature>/questions.md`.
3. Comment `@copilot Q1: B, Q2: yes, Q3: 30 days`. A 👀 reaction confirms that
   the agent started.

### Answer clarify questions live from your phone

Some people prefer a live interview over batched questions:

1. Start a live CLI session that you can steer remotely:
   - **In a codespace** (works from your phone): run
     `tooling/codespace/copilot-remote.sh`. It keeps the session running in
     tmux with remote control on. See [sign in from your phone](phone-sign-in.md).
   - **On a laptop**: start `copilot` in the repository and run `/remote on`.
     Enable incoming connections in `/environments` first, and use
     `/keep-alive` so the machine stays awake.
2. Run `/speckit-agentic-start 42`. The CLI session is live, so the agent asks
   one question at a time.
3. Open the session on GitHub Mobile (or scan the QR code) and answer each
   question as it arrives.

### Sign in to a web app from your phone

When Copilot tests a page that needs a login, it stops and sends you a link to
the codespace's browser desktop. Open it in your phone's browser, sign in
(including MFA), and reply `continue`. Copilot never sees your password. Setup
and caveats are in [sign in from your phone](phone-sign-in.md).

### Continue at your desk

```bash
gh pr checkout 50            # or: git switch 042-photo-albums
copilot                      # or VS Code agent mode, or the Copilot app
> /speckit-agentic-status    # where are we, and what is waiting?
> /speckit-agentic-start 42  # continue live from the current gate
```

When you push, the pull request status block and the labels update, so
everyone else, including you on your phone, sees the new state.

### Hand off from a local session to the cloud

In the Copilot CLI, run `/delegate continue the SDD pipeline for #42`, or
start the prompt with `&`. The CLI commits your work to a branch, opens a
draft pull request, and a cloud session continues from the ledger.

### See everything that needs you

- Issue filter: `is:open label:sdd:needs-input` (save it in GitHub Mobile).
- Agents tab or the Mobile **Copilot** tab: all running and finished sessions.
- Optional **SDD daily dashboard** Automation: one issue that lists waiting,
  in-progress, and stalled features. Enable it in the **Agents** tab.
