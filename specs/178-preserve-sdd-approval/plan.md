# Implementation Plan: Preserve SDD approval for proven editorial changes

**Branch**: `copilot/feature-preserve-sdd-approval` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

**Input**: #178 and [the clarification and review decisions](spec.md#clarifications) on PR #224.

## Summary

Compare the actual candidate against the human-approved design. Authenticate
the request and answer first. Report all affected artifacts and return the
earliest required reset. Agents apply the result; CI verifies independently.
Retention never records a new approval or turns a failing check green.

### Authority to build, 2026-12-18

The [maintainer's local batch decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/224#issuecomment-7841258562)
replaces the pass 3 startup condition. Use the existing trusted SDD
process independently of the verifier under construction:

1. Push the revised design D and its single question R separately. Start
   with no active approval. Neither the pass 3 answer nor this design
   direction authorizes work.
2. Require a new standalone, unedited human `@copilot approve <full R>`
   on #224. Independently verify the live PR, original comment, writer
   authority, question, clean analysis and unchanged design under existing
   SDD rules. Record the answer and references in a separate ledger commit.
   Unclear authority, conflicting replies or design drift stop work.
3. For this build, use the repository's trusted pre-change SDD process
   from the reviewed base, not a candidate-controlled verifier or its
   `retained` verdict. Recheck that authorization on resume, before each
   task, after design changes and before handoff. Only the human-approved
   scope may proceed. The new verifier's push-event proof is not a
   prerequisite to implementing or testing it. No automatic restart.
4. **Runtime is separate.** On every evaluation, including this PR, the
   proposed verifier still requires both authenticated boundaries to
   retain approval. Missing evidence means `review required`, not a
   synthetic event, exception flag, successful check or permission to
   merge. Report that blocker independently of build authorization.

### Review safeguards

1. **Preserve the decision inputs.** In `.github/workflows/sdd-gates.yml`
   capture the candidate commit, ledger and approval evidence before any
   candidate-controlled helper, including review counting. Use trusted
   workflow logic and a verifier from an independently trusted revision,
   never the candidate-selected harness as its own authority. Keep the
   original evaluation immutable; check ledger integrity after each helper
   and before returning a result. Preserve separate thread and readiness
   checks. See [ledger integrity](contracts/approval.md#ledger-integrity).
2. **Collect and verify.** Extend the workflow reader and agent reads
   together. `tooling/ci/approval.py` binds authenticated publication
   and recording to the originating PR and commits. Verify role evidence
   per relevant human, leave unavailable roles unknown, and ignore edited
   settlements. `tooling/ci/sdd_gates.py` consumes the same evidence
   without credentials. Use the [decision window](contracts/approval.md#publication-and-recording)
   for both new and existing runtime approvals. Resolve C by the first
   pending-to-approved transition for R, not later ledger writes.
3. **Compare and explain.** Validate task identity independently on both
   sides before any shortcut. Check the [entire active history](contracts/approval.md#intervening-design-revisions)
   against D, not just changed tasks or the final tree. Apply the prose grammar to both versions;
   ambiguity never qualifies. In `tooling/ci/status_block.py` link to the
   exact verified question rather than guessing a reply. Keep the existing
   notifier, gate status, non-approval prompts and author text intact.
4. **Prove each change.** Use the shared fixtures and the updated
   [quickstart](quickstart.md#review-rechecks). Check the actual hosted
   reader and evaluator on the new head, separating independent failures.
   No new permissions, live activation, merge or automatic thread closure.

### First approval on PR #224

Historical procedure for T001 only; it does not authorize this revision.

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
  relevant history once, not per artifact. Reuse immutable Git objects
  within this evaluation only, never a previous decision. Use ordered passes over files,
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
   In normal runtime use, check the working tree before starting or resuming implementation,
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
- Git dates, unchecked timeline timestamps and delayed check starts do
  not prove either publication boundary. A later edit cannot prove the
  earlier contents of a comment. A missing role proves neither denial nor
  authority. Checking only the post-execution ledger loses the original
  claim. See [review evidence](research.md#review-evidence-2026-12-18).
