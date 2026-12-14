# Contract: model settings

**Feature**: [spec.md](../spec.md) · **Settings**: [data-model.md](../data-model.md)

The harness's model choice is an interface for adopters: they read it in
`docs/setup.md` and change it in the files listed there. These invariants
hold after this feature, and `tooling/tests/test_gates.py` checks them
(research R9). IDs are compared as `<id>` with any `?effort=<level>` suffix
split off; the **family** of an ID is its first `-` separated part (`gpt`,
`claude`).

## C1. One developer model

- The `model:` of `sdd-developer` and `idea-assessor` is the same ID.
- Each intake's `assign-to-agent` names its agent, that profile's model, and
  `reasoning-effort: high`, in the source and in the compiled lock
  (existing `AgentModelTest`).
- `notify.py`'s `AGENT_MODELS` value for each agent, and the model named in
  `HINTS["sdd:approval"]`, are the profile's model's display name: lowercased
  with spaces replaced by `-`, it equals the ID (`GPT-6.3 Astra` →
  `gpt-6.3-astra`).

## C2. One strong review model

- `TIERS["strong"]` = the `engine.model` fallback = triage's
  `safe-outputs.threat-detection` model, with effort, in the source; the
  lock carries the same `COPILOT_MODEL` values (existing
  `TriageWorkflowTest`).
- The spec review's `engine.model` = `TIERS["strong"]`.
- The `model:` of `spec-reviewer` and `review-triager` = the ID of
  `TIERS["strong"]`.
- `TIERS["cheap"]` ≠ `TIERS["strong"]`.

## C3. Independent families

- The family of every reviewer model (spec review, both tiers, threat
  detection, the two reviewer profiles) differs from the developer model's
  family.

## C4. Documented

- In the *Models per agent* table of `docs/setup.md`, each agent's row names
  its current setting: the `sdd-developer` and `idea-assessor` rows their
  profile's model; the spec-conformance review row its `engine.model` with
  effort; the review triage row both tiers with effort; the intake row and
  the dashboard row their `engine.model` with effort. A row that still names
  another model fails.

## Effort per path (FR-002, FR-004 to FR-008)

| Path | Effort |
| --- | --- |
| Developer, where the entry point can set it (dialog, picker) | High |
| Developer, automated assignment | Requested `high`; GitHub runs the model default |
| Spec review, triage strong tier, both threat detections | High |
| Triage cheap tier | Medium |
| Intakes, dashboard | High |
