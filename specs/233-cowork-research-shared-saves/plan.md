# Implementation Plan: Cowork research and shared saves

**Branch**: `marvinbuss-cowork-research-and-shared-saves` | **Date**: 2026-12-18 | **Spec**: [#233](spec.md)

**Input**: `specs/233-cowork-research-shared-saves/spec.md` on the Cowork
baseline `8dae94f7`.

## Summary

Extend one Workbench cycle from opening a colleague's location through
research, repeatable lead questions, a reviewed provisional handoff and
verified local publication. Ship the roles and helper together as a 2.0.0
candidate because routing and question contracts change. Do not install it.

**Review revision (2026-12-18):** The [maintainer selected option A for
three findings](https://github.com/PerfectThymeTech/agentic-engineering/pull/240#issuecomment-7844427168)
on the `cabfb6a` baseline. The design below extends steps 1 and 4. It is
not an implementation approval. The previous candidate does not provide
these guarantees.

## Technical Context

- **Language/Version**: Existing Python 3 standard library, Markdown Agent
  Skills and bundled JSON schemas. No new service, dependency or account.
- **Storage and host**: Cowork reads approved context and public sources
  when available. The local helper operates on private work and an authorized
  single-writer folder, not URLs. Use the current manifest and registers.
- **Testing**: `unittest` on Windows and Linux; `lint-artifacts.py --skills`,
  `validate-schemas.py --self-check`, `package-skills.py` and extracted
  helpers. [Quickstart](quickstart.md) names commands. Repository CI runs
  `python3 -m unittest discover -s tooling/tests -v` and action pin and
  workflow checks; it does not replace these Workbench tests.
- **Scale and constraints**: One project per cycle, one pending question,
  five to ten slots per round, 13 role archives and one fallback. Respect
  20,000 characters per skill entry and 20 companion files. Use synthetic
  tests only and never assume remote write, tenant policy or web access.

## Constitution Check

Before research and after design: issue-linked scope, human-confirmed
interaction, tests with each change, standard-library tools, no framework
edits, least privilege and independent review retained. Analysis and named
human approval are still required before implementation. A separate reviewer
and maintainer own review and merge. No exception requested.

## Project Structure

### Documentation (this feature)

`specs/233-cowork-research-shared-saves/` contains [research](research.md),
[data model](data-model.md), [contracts](contracts/workbench.md), quickstart,
spec, checklist, questions, ledger and task list.

### Source Code (repository root)

Under `cowork/architecture-workbench/`:

1. Reuse `tools/workbench.py` identity, readiness, work markers, checks and
   summary. Expose a read-only destination check; route first-time and
   returning participants in `skills/arch-onboarding` and `arch-orchestrator`.
   Use one shared destination classifier for access checks and actual
   mutations, including verified organizational shortcuts (FR-015).
   Generate a meaningful pre-meeting pack for an explicit sparse discovery
   save. Limit the missing-context-view exception to this verified case.
2. Add `skills/arch-research/SKILL.md`, integrate the existing web-public
   source and evidence records, role registry, spike routing, review and
   options guidance. Keep public evidence separate from customer readiness.
3. Extend the cycle and question contracts in `schemas/`, question helper,
   `skills/arch-clarify`, discovery, meeting and shared interaction guidance.
   Explicitly record continuation and preserve existing checkpoints.
4. Prepare one preflighted private draft folder for transfer. Reuse import,
   lock and confirmation. Bind original file state to publication, compare
   each write and recheck the resulting inventory before finalizing the
   manifest. Preserve progress across process death and share the pending
   verification barrier (FR-013/014). Label local-only results.
5. Keep role versions, `tools/package-skills.py`, examples, operating guide,
   README, changelog and `docs/architecture-workbench.md` aligned. Use
   `tests/` for focused regressions and one combined synthetic journey.

**Structure Decision**: One integrated cycle with one shared build identity;
no parallel save engine. Reject replacing the record with a ZIP (breaks
resume), using a path as shared identity (device-specific), making public
docs customer facts (unearned maturity), resetting counts after five (loses
history), and globally relaxing diagrams or approval (weakens real designs).
See research for the rejected remote batch routes.

## Revised publication and location decisions

The [contract](contracts/workbench.md#review-revision) defines the observable
behavior. The [data model](data-model.md#publication-state) defines what a
new process must be able to reconstruct.

1. **One confirmation, durable intent.** Keep the verified draft's original
   file digest, immutable staged publication and exact CP8 binding. Freeze
   the ordered list of changed payloads once. Use the existing shared
   manifest lock as an authoritative, compact journal: a verified prefix
   and at most one in-flight ordinal, bound to the frozen inventory. Write
   and verify intent before touching an item, then verify its bytes and
   durably advance progress before the next item. Private diagnostics are
   supplemental. Never derive progress from the current diff or an exception.
2. **Two terminal manifest states.** Under the existing local writer guard,
   install a locked `verification-pending` manifest after the payload.
   Verify the whole inventory and that exact pending manifest again. Only
   then atomically replace it with the final manifest, advancing the cycle
   and releasing the lock together. Control updates to the same manifest do
   not count as commits. No payload writes after verification starts. No
   unlocked intermediate result, extra CP8 or independent completion file.
3. **One fail-closed guard.** Enforce recovery state at shared-record
   mutation boundaries, not just in the picker or original work marker.
   Block stale takeover, force release and direct helper paths too. Only
   the matching recovery path may advance the confirmed save. Otherwise
   require owner-coordinated, verified whole-base restoration. Do not
   introduce an automatic restore or a generic force-unlock switch.
4. **Verified shortcut, not a path exception.** Reuse canonical URL and
   immutable ID matching, R5 (group ownership) and R6 (write readiness).
   Match independent evidence of the current mapping and operator rights
   before permitting shared use. An organizational OneDrive parent is a
   hint to require stronger proof, not proof of ownership. Preserve
   personal/test classification and private-work isolation. No new connector.

**Rejected alternatives:** Caught-error-only progress misses abrupt exits;
blind retry on original bytes overwrites reversions. Private-only status
leaves new participants unprotected. Writing an unlocked candidate and
repairing the flag later creates a race. Treating all OneDrive paths as
personal excludes real shortcuts; treating a URL, local directory or
historical attestation alone as trusted lets copied records masquerade as
shared ones. Deferral or documentation-only warnings do not implement the
chosen decisions.

**Boundaries:** Additional local metadata writes are deliberate, not
additional connector requests or prompts. A conditional check and local
atomic replacement are not a distributed transaction; require one writer
and a current, reconciled mapping. Keep review, output-only, legacy history
and mediated restrictions intact. Fail closed on unsupported durability,
inconsistent input or missing proof. All verification remains synthetic.
