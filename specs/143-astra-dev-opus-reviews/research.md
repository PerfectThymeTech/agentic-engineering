# Research: Develop with GPT-6.3 Astra, review with Claude Opus

**Feature**: [spec.md](spec.md) · **Issue**: #143 · **Date**: 2026-12-14

## R1. Model IDs and their availability per account (FR-010)

**Decision**: Development uses `gpt-6.3-astra`; reviews, threat detection, the
intakes, and the dashboard use `claude-opus-5.5`; review triage's cheap tier
uses `claude-sonnet-5.5`. All three are exact catalog IDs.

**Evidence (2026-12-14)**:

| Account | How checked | `gpt-6.3-astra` | `claude-opus-5.5` | `claude-sonnet-5.5` |
| --- | --- | --- | --- | --- |
| Cloud agent's assigning user (`marvinbuss`, who assigns with `SDD_INTAKE_ASSIGN=manual`) | `GET https://api.githubcopilot.com/models` with the user's token | ✅ picker-enabled; effort `low, medium, high, xhigh, max` | ✅ same efforts | ✅ same efforts |
| `COPILOT_GITHUB_TOKEN` (gh-aw workflows) | `gh aw models --json` (v1.4.8): the *AWF Model Inventory* advertised in recent workflow runs; `catalog_complete: true` | ❌ not listed (only `gpt-6-astra`, `gpt-6.2-astra`) | ✅ listed | ✅ listed |

- The gh-aw account doesn't need `gpt-6.3-astra`: no workflow runs the
  developer model. The intakes only *request* it through `assign-to-agent`,
  which the cloud agent resolves against the assigning account.
- **Assigning accounts per mode** (escalated review thread on #144): with
  `SDD_INTAKE_ASSIGN=manual` (this repository) the person who uses the
  Assign dialog or the comment model picker assigns; with `auto` the intakes
  assign as the account behind `GH_AW_AGENT_TOKEN`. The maintainer confirmed
  that `GH_AW_AGENT_TOKEN` belongs to `marvinbuss`, the account whose
  catalog lists `gpt-6.3-astra` above and who started the live developer
  session, so the evidence covers both modes here. Adopters check each
  account separately (`docs/versioning.md`, 1.4.0 to 1.5.0).
- The inventory doesn't list efforts. Both Claude models accept `high` and
  `medium` in the user catalog, and gh-aw passes `?effort=` as Copilot CLI's
  `--reasoning-effort`; the live runs (R7) confirm it for the token account.
- Final proof is the live runs: the cloud agent's
  `[cca-engine] Model resolution … resolved="gpt-6.3-astra"` line, and
  `COPILOT_MODEL` plus the AIC in `gh aw logs` for the workflows.
- **Sonnet at medium from the workflow account** (2026-12-14, escalated
  review thread on #144, the maintainer chose a live check): a scratch
  branch, deleted afterwards, switched only the dashboard to
  `claude-sonnet-5.5?effort=medium` and ran it once by `workflow_dispatch`
  ([run 49324944925](https://github.com/PerfectThymeTech/agentic-engineering/actions/runs/49324944925)).
  Under `COPILOT_GITHUB_TOKEN`, the agent logged
  `session.start model=claude-sonnet-5.5 … reasoningEffort=medium`, and
  threat detection ran with `COPILOT_MODEL: claude-sonnet-5.5?effort=medium`:
  16.9 AIC in 5.8 minutes. The offline replays in R3 ran under the local
  account `marvinbuss`, whose catalog lists the same efforts.

**Alternatives considered**: assuming the IDs from the issue (rejected: the
issue asks to verify); `gpt-6.2-astra` (rejected: the user asked for 6.3).

## R2. Prices and expected cost change (SC-005)

**Source**: [Models and pricing for GitHub Copilot](https://docs.github.com/copilot/reference/copilot-billing/models-and-pricing),
fetched 2026-12-14. Per 1M tokens (input / cached input / cache write /
output), default tier; 1 AIC = $0.01.

| Model | Input | Cached | Cache write | Output | Relative |
| --- | ---: | ---: | ---: | ---: | --- |
| `gpt-6.3-astra` (≤ 272K input) | $8.00 | $0.40 | $10.00 | $40.00 | 2× Claude Opus 5.5; above 272K input tokens $16 / $0.80 / $20 / $60 |
| `claude-opus-5.5` | $4.00 | $0.20 | $5.00 | $20.00 | 2× `gpt-6.2-sol`; 40× Claude Haiku 5.5 |
| `gpt-6.2-sol` (≤ 272K) | $2.00 | $0.10 | $2.50 | $10.00 | today's spec review and strong tier |
| `claude-sonnet-5.5` | $2.00 | $0.10 | $2.50 | $10.00 | = `gpt-6.2-sol`; 2× `gpt-6.1-terra` |
| `gpt-6.1-terra` (≤ 272K) | $1.00 | $0.05 | $1.25 | $5.00 | today's cheap tier |
| `claude-haiku-5.5` (≤ 100K) | $0.10 | $0.01 | $0.125 | $0.50 | today's intakes and dashboard; above 100K $0.50 / $0.05 / $0.625 / $2.50 |

Every price ratio between old and new model is the same across the four
columns, except Claude Haiku 5.5 to Claude Opus 5.5: 40× on input, cache
writes, and output, but 20× on cached input. So at equal token counts a run's
cost scales by that ratio, and an intake or dashboard run by 20–40×, depending
on its share of cached input. Effort changes the token count separately: the
intakes and the dashboard move from low to high, so they will use more
reasoning tokens than the price ratio alone predicts, by an amount not known
before the live runs.

| Path | Today (measured) | Change | Expected per run |
| --- | --- | --- | --- |
| Developer session (cloud agent) | Claude Opus 5.5: ~95 AIC for a working session at High (#81); 30–34 for a near-empty one | → GPT-6.3 Astra, 2× | ~190 AIC working; ~60–70 near-empty (more if a request passes 272K input tokens) |
| Spec review (agent + threat detection) | `gpt-6.2-sol` high: 19–52, average 34 | → Opus high, 2× | 38–104, ~68 |
| Triage, strong tier | `gpt-6.2-sol` high: ~50 average (60–88 for 2–7 threads) | → Opus high, 2× | ~100 (120–176 for 2–7 threads) |
| Triage, cheap tier | `gpt-6.1-terra` medium: 5–10, ~7 | → Sonnet 5.5 medium, 2× | 10–20, ~14 |
| SDD / Assess intake | Haiku low: 0.6–0.9, ~0.8 | → Opus high, 20–40× per token, plus more tokens at high effort | ~35–50 |
| Daily dashboard | Haiku low: ~1.1 | → Opus high, 20–40× per token, plus more tokens at high effort | ~45–60 per run; ~1,400–1,800 a month if `SDD_DASHBOARD=on` (it isn't in this repository: manual runs only) |

A typical feature here (one intake, about six developer sessions, two spec
reviews, three triage rounds) costs about 790 AIC today and about 1,600 AIC
after the change: roughly **2×**. The live runs (R7) replace these estimates
with measurements in the pull request.

## R3. Review triage's cheap tier (FR-006)

**Decision**: `claude-sonnet-5.5?effort=medium` (clarify, 2026-12-14). Keep
the routing rules unchanged.

**Rationale**: Sonnet 5.5 costs half of Opus 5.5 per token and stays in the
Claude family, apart from the developer's OpenAI family. The tier keeps its
point: simple rounds cost about 14 AIC instead of about 100.

**Alternatives considered**: Opus at medium (rejected by the human: input
tokens dominate a round's cost, so an effort cut saved only 15–37% on
`gpt-6.2-sol`); Haiku 5.5 (rejected: the small models in the 2026-12-11
replays applied suggestions literally); removing the tiers (rejected: every
simple round would pay the strong tier's price).

**Offline replays (2026-12-14, T025)**: two past cheap-tier-sized rounds,
replayed with local Copilot CLI 1.0.126, this branch's workflow prompt and
`review-triager` profile, on `claude-sonnet-5.5` at medium effort (the
2026-12-11 harness, no side effects):

| Round | Known outcome (strong tier, and `gpt-6.1-terra` medium) | `claude-sonnet-5.5` medium | AIC (Sonnet / terra / `gpt-6.2-sol` high) |
| --- | --- | --- | --- |
| #72 round 2 (1 thread) | Escalated: the fix is in `.github/workflows/`, which triage can't push | Same: escalated with the same cause and `sdd:needs-input` | 9.4 / 8.5 / 28.4 |
| #67 round 1 (2 threads) | Thread 1 applied (a test checks both generated assignment configs). Thread 2 not applied: relabeling a measured row as Opus would misattribute Sonnet's costs | Thread 1: same fix. Thread 2: **differs**: applied a clarifying label (`claude-opus-5.5` now; measured on `claude-sonnet-5.5`), which keeps the measurements attributed to Sonnet instead of rejecting the suggestion | 14.1 / 10.3 / 21.1 |

Two of three decisions match; the third is a defensible edit, not the
misattribution the small models made, but not the known-good rejection
either. Cost per round is in line with the expectation (about 10–20 AIC).

## R4. Threat detection (FR-007)

**Decision**: `claude-opus-5.5?effort=high` in both review workflows
(clarify). The spec review's threat detection follows `engine.model`
(verified: the trial compile below wrote the engine model into both
`COPILOT_MODEL` lines). Review triage keeps its explicit
`safe-outputs.threat-detection.engine.model`, pinned to the strong tier.

**Alternatives considered**: Opus at medium (rejected by the human); Sonnet
(rejected: weaker than the strong-tier agent whose output it checks).

## R5. Intakes and dashboard (FR-008)

**Decision**: `claude-opus-5.5?effort=high` for the SDD intake, the Assess
intake, and the daily dashboard (clarify answer C). Their threat detection
follows `engine.model`.

**Consequence**: the largest relative cost change (R2). The docs' "cheap
tasks use a cheap model" principle and the "Cheap and fast" rationale change
to the maintainer's choice of the strongest Claude model at high effort
everywhere that doesn't develop.

## R6. gh-aw and Copilot CLI support

- **Trial compile** (2026-12-14, gh-aw v1.4.8): with
  `assign-to-agent.model: gpt-6.3-astra` and
  `engine.model: claude-opus-5.5?effort=high`, `gh aw compile sdd-intake`
  succeeded; the lock had `COPILOT_MODEL: claude-opus-5.5?effort=high` for
  the agent and for threat detection, and `gpt-6.3-astra` in the
  `assign_to_agent` safe-output config. The trial was reverted.
- `model-routing: false` stays set everywhere.
- gh-aw accepts `low`, `medium`, and `high` effort suffixes; no `xhigh`
  workaround is needed.

## R7. Live verification (FR-013)

| Path | How it runs before the merge | What proves it |
| --- | --- | --- |
| Developer session | A throwaway SDD issue, assigned from the issue's **Assign** → **Copilot** dialog with `sdd-developer`, **GPT-6.3 Astra**, and **High** by a maintainer. Profiles load from the default branch, so before the merge the dialog's choice, not the profile, sets the model | The session's Actions log: `[cca-engine] Model resolution … resolved="gpt-6.3-astra"` and `Reasoning effort resolution … resolved="high"`; `usage` in the agent tasks API for the AIC |
| Spec review | The `sdd:re-review` label on this pull request (a `pull_request` event runs the pull request's lock) | `gh aw logs`/`gh aw audit`: `COPILOT_MODEL: claude-opus-5.5?effort=high`, AIC |
| Triage round | The `sdd:re-triage` label on this pull request after Copilot code review (the sweep and the spec review dispatch triage on the default branch's lock, so they don't test the change) | The round summary's tier line names the model; `gh aw audit` for AIC |
| Triage cheap tier | This pull request's threads are on security-relevant paths (`.github/`, `tooling/ci/`), so its rounds route to the strong tier. Instead, replay two past cheap-tier rounds offline on `claude-sonnet-5.5` at medium (analyze C1, 2026-12-14) | Decisions match or beat the rounds' actual outcomes; AIC per replay |
| Dashboard | `gh workflow run sdd-dashboard.lock.yml --ref <branch>` (`workflow_dispatch`) | `gh aw audit`: model and AIC |
| Intakes | Issue events run the default branch's lock, so after the merge: one cheap live event (an incomplete test issue with `sdd:ready`), as the upgrade notes already advise | Model and AIC in `gh aw audit` |

## R8. Release type

**Decision**: **minor** (1.4.0 → 1.5.0; after #151 added the 1.4.1 patch notes, the upgrade notes go 1.4.1 to 1.5.0).

**Rationale**: `docs/versioning.md` makes a release major when taking it
needs action in an adopting repository or changes a human step. This change
adds no secret, variable, label, check, gate, or workflow; the Assign dialog
and comment-picker steps stay the same, only the model named in them (and in
the 🔔 that asks for them) changes. The template's earlier model switches
were minor on the same grounds: the developer's move to Claude Opus 5.5 in
1.1.0 and the triage cheap tier in 1.3.0, whose notes likewise told adopters
to check their catalogs. The upgrade notes call out the catalog check, the
Copilot policy that may need to enable the models in an organization, and
the cost change.

**Alternatives considered**: major (rejected: no required action beyond what
1.1.0 and 1.3.0 asked as minor releases; if an adopter's catalog lacks a
model, the switch-back notes restore the old values).

## R9. How the harness tests guard the models (SC-001)

**Decision**: Tests check invariants, not literal IDs: (1) the developer
profiles, the intakes' `assign-to-agent.model`, and the display names in
`tooling/ci/notify.py` agree; (2) the reviewer profiles, the spec review's
`engine.model`, triage's strong tier, its fallback, and its threat detection
agree (model IDs compared without the effort suffix where a profile can't
carry one); (3) the reviewers' model family differs from the developer's
(by the ID's family prefix); (4) each row of the *Models per agent* table in
`docs/setup.md` names its agent's current setting. A model left
behind in any one place breaks (1), (2), or (4).

**Alternatives considered**: hard-coding the new IDs in the tests (rejected:
switching back, which the upgrade notes describe, would also mean editing
tests; the docs table is the reviewed single statement of the choice);
keeping the existing `startswith("gpt-")` family pin for the cheap tier
(rejected: it encodes the old split; the family-separation invariant
replaces it).
