# Implementation Plan: Preserve SDD approval for proven editorial changes

**Branch**: `copilot/feature-preserve-sdd-approval` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: #178 and [the five decisions](spec.md#clarifications) on PR #224.

## Summary

Compare the actual candidate against the human-approved design. Authenticate
the request and answer first. Report all affected artifacts and return the
earliest required reset. Agents apply the result; CI verifies independently.
Retention never records a new approval or turns a failing check green.

### First approval on PR #224

Use the [direct reply](contracts/approval.md#request-and-answer) before
T001, without relying on the future notifier or an exception:

1. After a clean pass, take the full reviewed design commit **D**. Publish
   the single approval question naming D in a separate commit **R** directly
   on D. Only `questions.md` and `gates.md` may change.
2. Once R is published, supply its full SHA on PR #224 and request the
   standalone reply `@copilot approve <full R>`. Neither the analysis
   answers nor an unqualified approval of this PR authorizes work.
3. Before T001, verify the authenticated reply, writer, PR, request, ancestry
   and unchanged design against the contract. If uncertain, stop for review.
   Only on success use `gates.py set` to record `approval=approved`,
   `approved_by`, `approval_request` (full R), `approval_reply` (comment ID)
   and `awaiting=agent`. Log D, R and the reply permalink, mark the question
   answered and push that decision separately before implementation.

## Technical Context

- **Runtime and hosting:** Python 3 standard library and Git in the existing
  CLI and GitHub-hosted Linux SDD gates job. No framework, parser package,
  model, adoption switch or migration. Use existing GitHub read access and
  the waiting notifier; no new permissions or persistent service.
- **Storage:** Versioned feature files and PR comments. The ledger stores
  references, not trusted assertions or copies of comment bodies. Re-read
  evidence on each evaluation. Never reuse validation results.
- **Bounds:** One feature, one request and one candidate per run. Walk the
  relevant history once, not per artifact. Use ordered passes over files,
  paginate comments with bounded requests within the existing five-minute
  job, and return review on timeout, incomplete inputs or unsupported data.
- **Verification:** `unittest` with temporary Git histories and synthetic
  GitHub responses. [Quickstart](quickstart.md) lists focused commands and
  CI checks including ShellCheck and actionlint. There is no separate
  application build in the current Project checks job.

## Constitution Check

Pre-research and post-design: pass. I–II: the issue and answered spec
precede code; only a verified human decision can authorize implementation.
III: write the failing cases first within each functional task and restore
green in that push. IV: #178 is dedicated to the shared approval mechanism,
not other features or the constitution. V: retain all required checks,
independent reviews and human merge. VI: test invalid input, keep credentials
out of the comparison and use existing pinned actions. VII: one rule, one
issue, traceable commits and explicit alternatives below.

## Project Structure

### Documentation (this feature)

[Research](research.md) explains the current gaps. [Data model](data-model.md)
defines evidence and resets. The [comparison contract](contracts/approval.md)
defines inputs, allowed changes, outputs and common fixtures. Use
[quickstart](quickstart.md) to validate the tasks in `tasks.md`.

### Source Code (repository root)

1. **Evidence.** The analyze preset publishes a single revision-specific
   question. Extend `tooling/ci/notify.py`'s approval notice only. Collect PR
   metadata and comments with the existing authenticated read step in
   `.github/workflows/sdd-gates.yml`, outside the evaluator. Supply only
   required fields via runner temporary storage. Agents use authenticated
   GitHub reads, never evidence supplied by the candidate.
2. **Comparison.** `tooling/ci/approval.py` owns evidence validation, file
   inventory, ordered comparison, decision, reset mapping and report. Keep
   comparison pure; isolate Git, GitHub inputs and ledger writes at the edge.
   Check the working tree before starting or resuming implementation,
   before each task and after design edits, including convergence additions.
   Use existing `gates.py set` and `log` for resets, never for CI writes.
3. **Consumers.** Replace the old drift path in `tooling/ci/sdd_gates.py`.
   Preserve draft, assessment, exemption and review handling; do not conflate
   #185's findings with approval. Reconcile against current `main` before
   editing shared gates. #174 is not a dependency.
4. **Agent rules.** Update `tooling/speckit/presets/agentic-sdd/commands/`,
   `tooling/speckit/extensions/agentic/commands/speckit.agentic.start.md`
   and the `sdd-agents` block of `.github/copilot-instructions.md` together
   with their tests. Use Spec Kit sync for generated skills, not hand edits.
   Explain the decision and recovery in `docs/process.md`.
5. **Tests.** Extend `tooling/tests/test_reapproval.py` with one shared
   matrix, not three lists of expected outcomes. Keep workflow, agent and
   prompt contract tests aligned with executable cases.

## Alternatives rejected

- The approval-recording commit or latest PR body can include unseen edits;
  use the immutable request and verified reply.
- Global whitespace or punctuation folding, rendered equality and model
  inference can hide meaningful changes. Only recognize proven prose.
- Accepting every added ID or reference permits unrelated instructions.
  Require the fixed source-bound form.
- Separate prompt and CI algorithms drift. A second store, migration or
  cached check adds state without proving the person's intent.
