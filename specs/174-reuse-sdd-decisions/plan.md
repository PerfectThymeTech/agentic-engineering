# Implementation Plan: Reuse verified SDD decisions

**Branch**: `copilot/ask-once-reuse-sdd-decisions` | **Date**: 2026-12-17 | **Spec**: [#174](spec.md)

**Input**: [Requirements](spec.md#functional-requirements) and [human decisions](spec.md#clarifications).

## Summary

Use one feature-wide sequence of Q IDs for clarify and analyze. Compare
current requirements and findings to existing answers, not to the last list
of prompts. Preserve partial replies and invalidate dependent choices when
their premises change. An answer may determine a fix; it never proves the
fix worked, accepts a new risk or approves a design.

## Technical Context

- **Stack and hosting:** Existing Spec Kit Markdown wrappers, agentic extension
  and Python 3 standard library. Runs in local sessions, Copilot and GitHub
  Actions without a service, new package or opt-in flag.
- **Storage:** Existing feature questions, linked spec clarifications and
  ledger history in Git. Never store observed evidence in approved tasks.
- **Scale:** One feature at a time. Index by stable ID and walk reverse
  dependencies with a visited set. Group by five or ten for readability,
  not as an intake cap. [Replay targets](quickstart.md) measure prompts,
  answers and messages rather than elapsed time.
- **Verification:** Python `unittest` and `git diff --check`. See
  [quickstart](quickstart.md) for focused commands. `.github/workflows/ci.yml`
  runs `python3 -m unittest discover -s tooling/tests -v`, ShellCheck,
  PSScriptAnalyzer, `python3 tooling/ci/check_action_pins.py`, actionlint and
  `gh aw compile --validate --no-check-update`. No Python or Markdown
  formatter is required. No shell, workflow or dependency changes planned.

## Constitution Check

Before research and after design: no exception required.

- I, IV, VII: #174 is dedicated to the SDD harness. Only directly affected
  source, tests and guidance are in scope. See [research](research.md) for
  rejected alternatives and their trade-offs.
- II, V: Only exact human decisions apply. Escalate unresolved judgment;
  no gate writes by the reconciler. Require current analysis, explicit
  approval, independent reviews and a human merge.
- III, VI: Add failing examples before behavior in each change, including
  hostile text, stale replies, missing evidence and approval attempts.
  Do not execute untrusted data or accept it as policy.

## Project Structure

### Documentation (this feature)

[Research](research.md) · [Data model](data-model.md) ·
[Decision contract](contracts/decisions.md) · [Validation](quickstart.md)

### Source Code (repository root)

1. **Records and presentation (FR-001–003, FR-007).** Extend
   `tooling/speckit/extensions/agentic/templates/questions-template.md`
   with a shared clarify/analyze contract. Use a read-only reconciler in
   the extension's `scripts/python/decisions.py` for stable identities,
   partial replies and grouping. In `tooling/ci/status_block.py` retain
   escaped summaries, count only ready items and link the full record.
   Derive reply examples from active IDs, not a fixed Q1.
   Bind each presented ready choice and reply to an immutable
   `presentation_id`. Keep the ID stable across unrelated revisions and
   replace it when option text or meaning changes, including a same-revision
   republish. Reject stale or ambiguous letters instead of remapping them
   to the current options, while preserving independent valid partial answers.
2. **Evidence (FR-004–006).** Agents verify original human sources and
   record applicability. The reconciler rejects incomplete or inconsistent
   matches. It cannot establish whether a human actually approved a rule.
   Require verification again after restart, even for an apparent match.
3. **Change and safety (FR-008–011).** Use the same contract from
   `tooling/speckit/presets/agentic-sdd/commands/speckit.{clarify,analyze}.wrap.md`
   and the extension's start and status commands. Update live interaction
   guidance in `.github/copilot-instructions.md` for these two loops only.
   Preserve plan/task supersession and all ledger resets. A clean scan, not
   an empty list from matching, ends a loop.
4. **Delivery.** Test the source in `tooling/tests/`, document the flow in
   `docs/process.md` and the preset and extension READMEs. Let Spec Kit sync
   regenerate installed copies; verify generated output before convergence.
   Do not change review triage, assessment or the constitution.
