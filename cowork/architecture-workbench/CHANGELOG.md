# Changelog

All notable changes to the Cowork Architecture Design Workbench. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and each
skill follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
(design §5.1).

## [Unreleased]

## [1.0.0] - 2026-12-12

### Added

- Twelve skills at 1.0.0: `arch-orchestrator`, `arch-onboarding`,
  `arch-context`, `arch-discovery`, `arch-clarify` (with an eleven-file
  question bank covering all fourteen topics at L0–L4), `arch-options`,
  `arch-visualize`, `arch-adr`, `arch-spike`, `arch-review`, `arch-demo`, and
  `arch-meeting`.
- Fourteen JSON schemas from design §8, plus `common.schema.json`.
- `tools/workbench.py`: the deterministic rules (project tree, IDs, schema
  validation, artifact lint, the six-choice contract, mode and maturity,
  question priority and depth gating, routing, review outcome, spike and
  demo gates, lock, and the ordered cycle commit).
- `validate-schemas.py`, `lint-artifacts.py`, `render-diagrams.sh`,
  `install-skills.py`, and `package-skills.py` (Cowork upload zips and the
  single-skill fallback).
- Four golden projects with fixtures, unit and contract tests (CT-01 to
  CT-14), conversational contract scripts, and the evaluation rubric.
- Documentation: platform verification (A1–A10), operating guide, vision
  mapping, and design gaps.
