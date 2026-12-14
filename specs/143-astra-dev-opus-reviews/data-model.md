# Data model: model settings

**Feature**: [spec.md](spec.md) · **Research**: [research.md](research.md)

This feature has no stored data. Its "entities" are the settings that select
a model, the entry points that start a session, and the triage tiers. The
tables list every instance with its current and new value; the
[contract](contracts/model-settings.md) states the invariants between them.

## Model setting

Fields: **where** (file and field), **role** (developer, reviewer, threat
detection, utility), **today**, **new**, **account** (whose catalog must
contain the model).

| # | Where | Role | Today | New | Account |
| --- | --- | --- | --- | --- | --- |
| M1 | `.github/agents/sdd-developer.agent.md` `model:` | developer | `claude-opus-5.5` | `gpt-6.3-astra` | assigning user (cloud agent); IDE user |
| M2 | `.github/agents/idea-assessor.agent.md` `model:` | developer | `claude-opus-5.5` | `gpt-6.3-astra` | same |
| M3 | `.github/workflows/sdd-intake.md` `safe-outputs.assign-to-agent.model` (+ `reasoning-effort: high`) | developer | `claude-opus-5.5` | `gpt-6.3-astra` (effort unchanged: `high`) | assigning user |
| M4 | `.github/workflows/assess-intake.md` same | developer | `claude-opus-5.5` | `gpt-6.3-astra` | assigning user |
| M5 | `tooling/ci/notify.py` `AGENT_MODELS` (manual-mode 🔔) | developer (display) | `Claude Opus 5.5` ×2 | `GPT-6.3 Astra` ×2 | — |
| M6 | `tooling/ci/notify.py` `HINTS["sdd:approval"]` | developer (display) | `Claude Opus 5.5` and High | `GPT-6.3 Astra` and High | — |
| M7 | `.github/agents/spec-reviewer.agent.md` `model:` | reviewer (IDE) | `gpt-6.2-sol` | `claude-opus-5.5` | IDE user |
| M8 | `.github/workflows/sdd-spec-review.md` `engine.model` (threat detection follows) | reviewer + threat detection | `gpt-6.2-sol?effort=high` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |
| M9 | `.github/agents/review-triager.agent.md` `model:` | reviewer (IDE) | `gpt-6.2-sol` | `claude-opus-5.5` | IDE user |
| M10 | `.github/workflows/sdd-review-triage.md` `TIERS["strong"]` | reviewer | `gpt-6.2-sol?effort=high` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |
| M11 | same, `TIERS["cheap"]` | reviewer | `gpt-6.1-terra?effort=medium` | `claude-sonnet-5.5?effort=medium` | `COPILOT_GITHUB_TOKEN` |
| M12 | same, `engine.model` fallback | reviewer | `gpt-6.2-sol?effort=high` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |
| M13 | same, `safe-outputs.threat-detection.engine.model` | threat detection | `gpt-6.2-sol?effort=high` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |
| M14 | `.github/workflows/sdd-intake.md` `engine.model` (threat detection follows) | utility | `claude-haiku-5.5?effort=low` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |
| M15 | `.github/workflows/assess-intake.md` `engine.model` | utility | `claude-haiku-5.5?effort=low` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |
| M16 | `.github/workflows/sdd-dashboard.md` `engine.model` | utility | `claude-haiku-5.5?effort=low` | `claude-opus-5.5?effort=high` | `COPILOT_GITHUB_TOKEN` |

The compiled `*.lock.yml` files follow M3, M4, and M8 to M16 through
`gh aw compile`. Comments next to M8, M10, M12, M14, M15, and M16 that name a
family or call the model "cheap, fast" change with them.

Unchanged: Copilot code review (GitHub's model; effort Adaptive, capped at
Balanced).

## Entry point

| Entry point | Can set effort | Model comes from | After the change |
| --- | --- | --- | --- |
| Intake `assign-to-agent` (`SDD_INTAKE_ASSIGN=auto`) | No (GitHub ignores `reasoning_effort`) | M3/M4 | GPT-6.3 Astra at the model's default effort |
| Assign dialog (`manual`, the 🔔 from M5) | Yes | the dialog | GPT-6.3 Astra, High |
| PR comment model picker (`@copilot approve`, the hint M6) | Yes | the picker | GPT-6.3 Astra, High |
| `@copilot` comment joining a task | Inherits | the task | the task's model and effort |
| `@copilot` comment starting a new task | No | Auto | Auto; docs say to use the picker |
| IDE custom agent | IDE's choice | M1/M2/M7/M9 | the profile's model |

## Triage tier

| Tier | Model | Routing rules |
| --- | --- | --- |
| strong | M10 = M12 = M13 | unchanged |
| cheap | M11 | unchanged |
