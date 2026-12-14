# Quickstart: validate the model change

**Feature**: [spec.md](spec.md) · **Contract**: [contracts/model-settings.md](contracts/model-settings.md)

Run from the repository root.

## 1. Offline checks

```bash
# Lock files match their sources (gh-aw version from ci.yml).
gh aw compile --validate --no-check-update && git diff --exit-code -- .github/workflows

# Harness tests, including the model invariants (C1 to C4).
python3 -m unittest discover -s tooling/tests

# No model setting still names a previous model (expect no output).
git grep -nE 'gpt-6\.2-sol|gpt-6\.1-terra|claude-haiku-5\.5' -- .github tooling ':!*.lock.yml'
git grep -nE 'claude-opus|Claude Opus' -- .github/agents/sdd-developer.agent.md .github/agents/idea-assessor.agent.md tooling/ci/notify.py
git grep -nE '^    model: claude' -- .github/workflows/sdd-intake.md .github/workflows/assess-intake.md
```

Expected: compile and tests pass; the three greps print nothing. (Historical
upgrade notes in `docs/versioning.md`, measurements in `docs/setup.md`, and
`CHANGELOG.md` keep old names on purpose.)

## 2. Catalogs (before merging)

```bash
gh aw models --json --logs-dir "$RUNNER_TEMP/aw"   # COPILOT_GITHUB_TOKEN account: claude-opus-5.5, claude-sonnet-5.5
```

For the assigning user: GPT-6.3 Astra appears in the Assign dialog's model
picker (or in `GET https://api.githubcopilot.com/models`).

## 3. Live runs (record each model and AIC in the pull request)

| Run | Start | Expect |
| --- | --- | --- |
| Developer session | Throwaway issue (`gh issue create`, title "Throwaway: …", label `sdd:feature` only, no `sdd:ready`) → **Assign** → **Copilot**: `sdd-developer`, GPT-6.3 Astra, High; it stops at its first clarify gate | Actions log: `resolved="gpt-6.3-astra"`, `resolved="high"`; AIC from the agent tasks API `usage`; then close the issue and its pull request and delete the branch |
| Spec review | Add `sdd:re-review` to this pull request | `COPILOT_MODEL: claude-opus-5.5?effort=high` in the run; AIC from `gh aw audit <run-id>` |
| Triage round | After Copilot code review, add `sdd:re-triage` | Round summary: `Model tier: **strong** (\`claude-opus-5.5?effort=high\`)` or the cheap tier with `claude-sonnet-5.5?effort=medium`; AIC |
| Dashboard | `gh workflow run sdd-dashboard.lock.yml --ref <branch>` | `claude-opus-5.5?effort=high`; AIC |
| Cheap tier (offline) | Replay two past cheap-tier rounds with local Copilot CLI on `claude-sonnet-5.5` at medium | Same or better decisions than the actual rounds; AIC |
| Intake (after merge) | Incomplete test issue with `sdd:ready` | `claude-opus-5.5?effort=high`; AIC; then delete the issue |

## 4. Switch back (adopters)

Follow the upgrade notes in `docs/versioning.md` (1.4.0 to 1.5.0): each
setting in [data-model.md](data-model.md) back to its *Today* value, then
`gh aw compile` and the tests.
