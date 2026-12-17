# Implementation Plan: Grouped decisions in escalation notices

**Branch**: `copilot/feature-surface-grouped-review-decisions` | **Date**: 2026-12-16 | **Spec**: [#191](spec.md)

## Summary

Change the escalation portion of the existing waiting comment. Offer a
direct index link only for verified choices, followed by one list pairing
each thread with its original reviewer, status and response options.
Keep inline help available independently of the index.

## Technical Context

- **Runtime:** Existing Python 3 standard-library CLI and `gh` on GitHub
  Actions Linux runners. Reuse the gate harness and its authentication;
  no framework, new permissions, credentials or packages.
- **Storage:** Read live GitHub data into memory; the existing waiting
  comment and deduplication marker remain the only notification output.
- **Scale:** One PR per invocation. Paginate the full review context only
  for a due thread notice, never poll, and distinguish the 30-ID action
  limit from the number of threads to show.
- **Verification:** `unittest` with mocked GitHub reads and writes.
  CI runs `python3 -m unittest discover -s tooling/tests -v`,
  `python3 tooling/ci/check_action_pins.py` and pinned `actionlint` for
  ordinary workflows (see [quickstart](quickstart.md)). No separate
  Python build or formatter is configured for this harness.

## Constitution Check

Before research and after design: **pass**, no exceptions.

- I–II: #191 and the two recorded choices define scope. Analysis and
  human approval precede implementation; no authority comes from a notice.
- III: First reproduce the missing guidance in deterministic tests, then
  verify the rendered comment against the contract and existing rules.
- IV–V: One feature and PR; only the directly affected harness, workflow
  input, tests and guide change after approval. Reviews remain independent.
- VI–VII: Treat all comment data as untrusted. Reuse the existing read
  and decision rules; no policy, timing or persistent state changes.

## Project Structure

### Documentation (this feature)

[Research](research.md) explains the choices and rejected alternatives.
[Data model](data-model.md) defines eligibility and fallback;
[notice contract](contracts/notice.md) defines the visible result.

### Source Code (repository root)

1. `.github/workflows/sdd-gates.yml`: pass the same `BLOCKED_USERS`
   environment value to the notification step as to thread counting.
2. `tooling/ci/triage_sweep.py`: extract the existing blocked/writer
   predicate and later-response check for shared use without changing
   sweep behavior. Reuse `triage_decisions.View` unchanged.
3. `tooling/ci/notify.py`: after deduplication and recipient checks,
   collect safe thread details, verify the index and format the escalation
   reason. Isolate optional read failures from posting. Keep non-review
   commands, other reasons, counts and marker inputs unchanged.
4. `tooling/tests/test_triage_decisions.py` and `tooling/tests/test_gates.py`:
   exercise real view construction and capture the waiting post offline.
   Update the escalation instructions in `docs/process.md`.
