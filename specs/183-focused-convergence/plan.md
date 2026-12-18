# Implementation Plan: Focus intermediate convergence on changes

**Branch**: `copilot/feature-focus-intermediate-convergence` | **Date**: 2026-12-18 | **Spec**: [#183](spec.md)

**Input**: [P183a decisions](spec.md#session-2026-12-18) and [research](research.md).

## Summary

Keep the existing convergence command. The implementer inventories obligations,
checks the actual feature and records evidence. A read-only helper selects
coverage from verified inputs and checks whether results permit completion.
It cannot approve a design, prove the accuracy of an impact map or set a gate.

## Technical Context

- **Runtime:** Python 3 standard library and the Spec Kit Markdown preset,
  already available in local Git checkouts, Copilot and GitHub-hosted Linux
  runners. No new framework, dependency, hosting service or persistent cache.
- **Storage:** Log pass identity, result and a versioned evidence reference in
  ledger history via `gates.py log`. Keep larger inventories in feature research
  or the PR. Never put observations in tasks.
- **Scale:** One approved feature. Traverse each reachable obligation and edge
  once per selection, including cycles. Compare total work on identical repairs
  as defined in [quickstart](quickstart.md); no runtime savings claim.
- **Checks:** Python `unittest` and `git diff --check` locally. [Harness CI](../../.github/workflows/ci.yml)
  runs `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py`, ShellCheck on Bash scripts,
  PSScriptAnalyzer on tooling, actionlint on non-lock workflows and
  `gh aw compile --validate --no-check-update` for workflow locks. No project
  build or separate Python linter is configured. Keep CI and queue checks.

## Constitution Check

Before and after design: no exceptions. I–II: #183, verified human decisions
and separate implementation approval. III: test first within each functional
push, including negative results and a complete final pass. IV: this is the
dedicated convergence tooling PR, with one feature directory. V: independent
reviews and human merge unchanged. VI: validate untrusted input, never execute
evidence or disclose private logs. VII: preserve task identity and trace
Conventional Commits to #183.

## Project Structure

### Documentation (this feature)

[Data model](data-model.md) · [Pass contract](contracts/convergence.md) ·
[Validation guide](quickstart.md) · [Tasks](tasks.md)

### Source Code (repository root)

- `tooling/speckit/extensions/agentic/scripts/python/convergence.py`: read-only
  selection, evidence checks and repair routing, tested directly and through
  the command interface by `tooling/tests/test_convergence.py`.
- `tooling/speckit/presets/agentic-sdd/commands/speckit.converge.wrap.md`:
  orchestrate selection, comparison, recording and handoff. Explicitly override
  the wrapped core's history ban for selection, append-only rule for checkbox
  reopening and clean-result shortcut. Keep the core assessment and severity rules.
  Align `speckit.implement.wrap.md` in the same directory with reopened work.
- `docs/process.md`: update stage 7. Use Spec Kit sync for generated artifacts,
  never hand-edit installed copies. Verify generated helper, composed skills
  and corresponding manifest digests before completion.

## Design decisions and alternatives

Use the existing ledger and task picker instead of a second queue, new schema
or cache that could drift on resume. A prompt alone cannot exercise the count
or evidence boundary in tests. Path-only selection misses indirect effects;
always expanding shared changes ignores Q3. Repeating only earlier successes
would miss hidden regressions. Keep the final inventory independent.
