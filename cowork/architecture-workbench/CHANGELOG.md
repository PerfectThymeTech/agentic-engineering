# Changelog

All notable changes to the Cowork Architecture Design Workbench. The format
is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and each
skill follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
(design §5.1).

## [Unreleased]

## [1.1.0] - 2026-12-13

Implements design v3, which resolves the 33 gaps and 3 platform facts found
in v2 ([`docs/design-gaps.md`](docs/design-gaps.md)). All twelve skills and
the question bank are at 1.1.0.

### Added

- **Draft mode (D2).** When Cowork can't write the record or run the helper,
  it drafts the cycle in `{project}/Architecture-drafts/<cycle>/` with its
  base cycle and stops at CP8. `workbench.py cycle import` turns the draft
  into a working copy on the PC (refusing a record that moved on or a held
  lock), then `cycle summary` and `cycle commit` finish it. Direct mode,
  when both work, needs no manual step.
- **Settlement by re-review (D1).** `review outcome --write
  --no-longer-detected F-###` lets the reviewer report findings it no longer
  sees; `finding settle` resolves the non-blocking ones as "resolved by
  re-review" and returns blocking ones for a person (CP6). `cycle summary`
  lists them (`autoResolved`), and `delta.md` marks them.
- `question defer` (`unknown-verify` → `deferred` with an owner and a date).
- `init --test-record` and `project.testRecord`: R5 is an exception for a
  test record in a local folder or personal OneDrive, and START-HERE and
  current-status carry a test banner. A `local` backend is always a test
  record.
- The reserved topic `TOP-process` for checkpoint questions (CP1 source
  inclusion, CP6 finding disposition, the demo question): L0, for the
  project owner, never on the customer question sheet, in the verification
  backlog, or in the sparse-mode cap; pending ones are listed in
  `current-status.md`.
- Lint: a blocking finding can't be resolved by re-review, and every other
  disposition needs a named person.
- Golden check `settled-by-re-review` for `review-regression`.

### Changed

- Depth gating follows §12.2: an L3 question must block a decision point,
  and an L4 question needs maturity M3. `question next` reports the reason,
  `question card` refuses, `question add` warns, and QQ-03 flags one that was
  asked.
- Choice 5 (explain) re-presents the card with the question `asked` again;
  `explainCount` and the history keep each explanation.
- `04-Diagrams/icons/VERSION.txt` is refreshed from the manifest's
  `capabilities.iconPackageVersion` (the single source of truth) at commit.
- `is_named_person` rejects the re-review resolver name.
- The skills' A4 and A8 fallbacks point to draft mode instead of a manual
  upload; discarding a cycle in Cowork lists the files to delete by hand;
  Copilot Code spike results are copied back into the spike folder.
- `docs/implementation-design.md` is design v3 with a change log; v2 is kept
  as `docs/implementation-design-v2.md`.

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
