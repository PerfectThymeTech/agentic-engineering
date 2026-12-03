# Agentic extension

A Spec Kit extension that connects the SDD process to GitHub issues, pull
requests, and agent sessions that can start and resume on any device.

| Command | Skill | Purpose |
| --- | --- | --- |
| `speckit.agentic.start` | `/speckit-agentic-start <issue>` | Start or resume SDD for an issue and advance until a human gate needs input |
| `speckit.agentic.status` | `/speckit-agentic-status [issue]` | Show the active feature, gate ledger, open questions, and next step (read-only) |
| `speckit.agentic.pr` | `/speckit-agentic-pr` | Open or refresh the feature pull request; mark it ready when every gate passes |
| `speckit.agentic.context` | `/speckit-agentic-context` | Session-start context: restores `.specify/feature.json` and prints a one-line summary |

**Hooks:** `after_specify` and `after_converge` run `speckit.agentic.pr`.
**Runtime event:** `session_start` runs `speckit.agentic.context`. Copilot reads
`.github/hooks/speckit.json`; cloud agent sessions use it only from the default
branch.

## Scripts

| Script | Purpose |
| --- | --- |
| `scripts/bash/resolve-feature.sh`, `scripts/powershell/resolve-feature.ps1` | Find the active feature in a fresh checkout. Checks, in order: `SPECIFY_FEATURE_DIRECTORY`; `ISSUE_NUMBER`; the `NNN-slug` branch name; spec directories changed against the default branch (for `copilot/*` branches). Only when no issue or `NNN-` branch names a feature does it fall back to `.specify/feature.json`, and then to the only feature that hasn't converged. A stale pointer therefore never overrides an explicit issue. |
| `scripts/python/gates.py` | Python helper (standard library only) for the gate ledger: `init`, `get`, `set`, `log`, `phase`, `status`, `check`. CI runs `check --require merge`. |

## Files per feature

| File | Owner | Purpose |
| --- | --- | --- |
| `specs/<NNN>-<slug>/gates.md` | Agent, human-gated | Ledger front matter, accepted risks, and history |
| `specs/<NNN>-<slug>/questions.md` | Agent | Open questions for asynchronous answers. Answer with one PR comment that starts with `@copilot`. |

## Install or update

```bash
specify extension add --dev tooling/speckit/extensions/agentic
```

The `Spec Kit sync` workflow runs this command for you.
