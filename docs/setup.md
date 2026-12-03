# Setup and configuration

This page lists what is configured for this repository, the steps that only
work in the web UI, and how to reuse the baseline in a new repository.

## What is configured

These settings were applied to `marvinbuss/agentic-engineering` on
2026-12-03. Re-applying them is safe: the scripts in `tooling/repo/` are
idempotent.

| Area | Setting | Applied by |
| --- | --- | --- |
| Repository | Marked as a template repository (**Use this template**) | `gh repo edit --template` |
| Labels | 19 `sdd:*` labels, 11 `assess:*` labels, `constitution`, and `dependencies` ([list](../tooling/repo/labels.txt)) | `tooling/repo/setup-repo.sh` |
| Merging | Squash only; the commit title is the PR title and the message is the PR body; merged branches are deleted; *Update branch* is allowed | `setup-repo.sh` |
| Actions | Read-only default `GITHUB_TOKEN`; workflows may open pull requests (used by **Spec Kit sync**) | `setup-repo.sh` |
| Copilot code review | Uses repository instructions (`.github/copilot-instructions.md`, `.github/instructions/`, `REVIEW.md`) | `setup-repo.sh` (already the default) |
| Automations | **SDD intake** (on), **SDD spec-conformance review** (on), **SDD review triage** (on), **Assess intake** (on), **SDD daily dashboard** (off) ([definitions](../tooling/repo/automations/)) | `tooling/repo/sync-automations.sh` |
| Spec Kit | 1.4.7 with the Copilot integration (skills), the `git`, `github`, and `assess` extensions, the `agentic` extension, and the `agentic-sdd` preset | **Spec Kit sync** workflow |
| Idea assessment | The *Idea assessment* issue form, the `idea-assessor` agent, `.github/instructions/assessments.instructions.md`, and the **Assessment outcome** workflow ([guide](assessment.md)) | Files |
| Custom agents | `sdd-developer` (implements), `spec-reviewer` (reviews, read-only), `review-triager` (applies, rejects, or escalates review comments) | `.github/agents/` |
| Instructions | `.github/copilot-instructions.md`, `.github/instructions/specs.instructions.md`, `.github/instructions/workflows.instructions.md`, `REVIEW.md` | Files |
| Agent environment | `copilot-setup-steps.yml` installs the Specify CLI for Actions-based sessions | File |
| Session context | `.github/hooks/speckit.json` runs `speckit.agentic.context` at session start (cloud agent: default branch only) | Spec Kit runtime events |
| Checks | `SDD gates`, `Harness checks`, `Project checks` | `.github/workflows/` |
| Dependencies | Weekly grouped GitHub Actions updates, labeled `sdd:exempt`. Dependabot bumps the pinned SHAs and their `# vX.Y.Z` comments | `.github/dependabot.yml` |
| Pinned actions | Every `uses:` points to a full commit SHA. `Harness checks` runs `tooling/ci/check_action_pins.py` and rejects tags or branches; actionlint runs at a pinned commit | `.github/workflows/`, `.github/instructions/workflows.instructions.md` |

### Not applied: default-branch ruleset

GitHub returns `403 Upgrade to GitHub Pro or make this repository public` for
rulesets on this private repository, and classic branch protection has the
same limit. The ruleset is ready in
[`tooling/repo/rulesets/main.json`](../tooling/repo/rulesets/main.json). It
requires a pull request with resolved review threads and squash merges;
requires the `SDD gates`, `Harness checks`, and `Project checks` checks; turns
on automatic Copilot code review on every push; and lets admins bypass through
a pull request so a single owner is never locked out. After upgrading to
GitHub Pro or Team, or making the repository public, run
`tooling/repo/setup-repo.sh` again to apply it.

Until then, the process works the same way, but enforcement is social: the
checks still run and show red or green, and the spec-conformance Automation
requests Copilot code review. `SDD gates` already enforces resolved review
threads, so this part doesn't depend on the ruleset.

The review triage Automation pushes fixes to the pull request branch. While
*Require approval for workflow runs* is on (manual step 1), checks on its
commits wait for a maintainer to select **Approve and run**, or run
`gh api -X POST repos/<owner>/<repo>/actions/runs/<run-id>/approve` for each
pending run.

## Manual steps

These settings have no API (or only a read API), so set them in the web UI:

1. **Allow checks to run on Copilot's pull requests.** Settings → Copilot →
   Cloud agent → turn off *Require approval for workflow runs*. Without this
   change, someone must select **Approve and run** on every agent push before
   `SDD gates` and `CI` run. Keep the setting on if untrusted collaborators can
   trigger the agent.
2. **Allow the custom agents for intake.** Agents tab → Automations →
   *SDD intake* → check that `sdd-developer` is an allowed custom agent, and
   *Assess intake* → `idea-assessor`. Both are already set here; the public
   REST API used by `sync-automations.sh` can't set them in new repositories.
3. **Firewall.** Settings → Copilot → Cloud agent → *Internet access*: when
   your project picks a stack, add its package registries to the allowlist if
   the recommended list doesn't cover them. For idea research, add the
   assessment's trusted hosts that your ideas link to
   ([list](assessment.md#web-research-and-the-firewall)).
4. **Optional: Copilot approvals.** Settings → Copilot → Code review → *Allow
   Copilot to approve pull requests* and *Allow Copilot approvals to count
   toward merge requirements*. Once rulesets are available, you can raise
   `required_approving_review_count` to `1` so a separate agent's approval is
   required. Keep the admin bypass: GitHub doesn't let the person who asked
   Copilot for a pull request approve it.
5. **Optional: checks on Spec Kit sync commits.** Workflows don't run
   automatically on pushes and pull requests made with the default
   `GITHUB_TOKEN`: the runs either don't start or wait as *action required*.
   The sync skips commits that would only change install metadata, but when
   it does regenerate content, its commit (or upgrade pull request) has no
   passing `SDD gates` or `CI` results until someone approves the pending
   runs. To make them run on their own, add an Actions secret
   `SPECKIT_SYNC_TOKEN` (a GitHub App token, or a fine-grained PAT with
   *Contents* and *Pull requests* write access to this repository). The
   workflow uses it automatically.
6. **Optional: daily dashboard.** Agents tab → Automations → enable *SDD daily
   dashboard*.
7. **On your phone.** In GitHub Mobile, turn on notifications for Copilot
   sessions, and save the issue filter `is:open label:sdd:needs-input`.

## Use this baseline in a new repository

1. Create the repository with **Use this template** on this repository's
   page. This repository is marked as a template, so the generated Spec Kit
   files come along. Private and internal repositories get Automations;
   public repositories get rulesets on the free plan.
2. Make sure the Copilot cloud agent is enabled for the repository, then
   apply the settings:

   ```bash
   tooling/repo/setup-repo.sh owner/new-repo
   tooling/repo/sync-automations.sh owner/new-repo
   ```

3. Do the [manual steps](#manual-steps).
4. Tailor the constitution: run `/speckit-constitution` in a pull request with
   the `constitution` label. Keep principles I–VI and fill in *Technology
   Constraints*.
5. When `/speckit-plan` picks a stack for the first feature, put its build and
   test commands in the `Project checks` job (`.github/workflows/ci.yml`) and
   any tools the agent needs in `copilot-setup-steps.yml`.
6. Update the hard-coded repository URLs in `.github/ISSUE_TEMPLATE/config.yml`
   and the manifests under `tooling/speckit/`.

## Upgrade Spec Kit

1. Run **Spec Kit sync** from the Actions tab. Enter a version, or leave it
   empty to use `tooling/speckit/VERSION`.
2. The workflow installs that version of the Specify CLI, runs
   `specify integration upgrade copilot` and `specify extension update`,
   reinstalls the repository's preset and extension, checks that the
   customizations still compose into the generated skills, and opens a pull
   request labeled `sdd:exempt`.
3. Review the diff of `.github/skills/` and `.specify/`, then merge. Copilot
   cloud agent sessions use skills and hooks from the default branch.

## Change the harness

| To change | Edit | Then |
| --- | --- | --- |
| How clarify, analyze, implement, or converge behave | `tooling/speckit/presets/agentic-sdd/commands/` | Push a branch. **Spec Kit sync** regenerates `.github/skills/` on it. |
| Agentic commands, ledger, or feature resolver | `tooling/speckit/extensions/agentic/` | Same as above. `python3 -m unittest discover -s tooling/tests` runs the tests. |
| Commit and branch behavior | `tooling/speckit/config/git-config.yml` | Same as above |
| Merge gating rules | `tooling/ci/sdd_gates.py` | The CI unit tests cover it |
| What happens when an assessment merges | `tooling/ci/assess_outcome.py`, `.github/workflows/assess-outcome.yml` | The CI unit tests cover it; rerun the workflow with a PR number to test |
| A workflow or action version | `.github/workflows/*.yml`: pin to the release's commit SHA (`gh api repos/<owner>/<repo>/commits/<tag> --jq .sha`) and add a `# vX.Y.Z` comment | `Harness checks` rejects tags; Dependabot keeps pins current |
| Agent personas | `.github/agents/*.agent.md` | Take effect after merge to the default branch |
| Automations | `tooling/repo/automations/*.json` | `tooling/repo/sync-automations.sh` |

Don't edit `.specify/` or `.github/skills/speckit-*` by hand. The next sync
overwrites them.
