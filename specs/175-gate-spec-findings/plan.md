# Implementation Plan: Enforce spec findings without inline threads

**Branch**: `copilot/fix-sdd-gates-green-status` | **Date**: 2026-12-17 | **Spec**: [#175](spec.md)

**Input**: Issue #175, both [clarification rounds and the installation decision](spec.md#clarifications).

## Summary

Install without changing existing protections. Only on explicit activation
make the independent review and each required finding inputs to the existing
`SDD gates` result. Share one reconciler across the gate, review scheduler
and triage so counts, actions and eligibility agree. See [research](research.md)
for alternatives.

## Technical Context

- **Runtime:** existing Python 3 standard library for deterministic policy,
  Bash, `gh` and `jq` for Actions integration on GitHub-hosted Linux.
  Keep gh-aw for independent review and triage, not for the merge decision.
- **Storage:** GitHub reviews, threads, comments and run artifacts. The
  serialized coordinator persists the complete outstanding finding set in
  its bot-owned reservation comment, bounded by the existing 65,000-byte
  comment limit and bound to verified publication receipts. No database,
  committed state, new dependency, permission, secret or ruleset.
- **Verification:** Per the [maintainer's direction](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7787714832),
  use offline integration replay and normal hosted CI for implementation
  and convergence. Keep Python `unittest`, action pin checks, actionlint,
  ShellCheck, PSScriptAnalyzer and pinned gh-aw compilation as in
  `.github/workflows/ci.yml`. [Quickstart](quickstart.md) separates this
  evidence from deployment. Live GitHub enforcement is **not verified**.
- **Scale:** one live PR snapshot per evaluation, paginated to completion;
  deduplicate by key, not pairwise text matching. Bound payloads, retries
  and wait time. One automatic paid review per eligible head, not per event.

## Constitution Check

Before and after design: I–II and IV — dedicated #175 harness PR, human
answers recorded, no implementation before analysis and approval.
III — first task reproduces the reported failure offline. V — no reviewer
self-approval, autonomous dismissal, queue admission or merge; retain
Copilot review, required checks and assessment acceptance. VI–VII —
validate untrusted input, use existing privileges, pin actions and document
alternatives. No exceptions requested. Require evidence of effective check
replacement before rollout, not just a successful dispatch.

## Integration sequence

1. **FR-001–005:** Write the failing replay, then implement the
   [publication contract](contracts/review.md) and [state model](data-model.md).
   Gate the new policy only for enabled, same-repo, non-exempt, ready SDD
   features, bugs and assessments. Determine scope from live PR and owned
   paths, not a conformance label. Keep existing eligibility and manual
   paths elsewhere. Never classify lookup errors as exclusions. Test the
   pinned publisher's exact trailing reference through receipt creation
   and collection; reject unknown suffixes without relaxing provenance.
2. **FR-006–007:** Use the [scheduling contract](contracts/review.md#scheduling-and-refresh).
   Make missing evidence non-green from the first eligible evaluation.
   Integrate with the serialized sweep, reviewer completion and triage finish.
   Recheck live state after status and notification work. Reconcile queue
   and PR results separately. Validate queue membership independently
   of the ref suffix. Persist required targets at reservation and compare
   them throughout polling and at admission; a vanished queue target is
   not permission to proceed. Never dispatch paid work from the queue.
3. **FR-003, FR-008–009:** Feed unmatched findings through existing triage
   pre-check, lock, snapshot, output guard, audit and recovery. Preserve
   decision checks and the three-round limit. A verification-only round
   never pushes. Show the same next actor in the check and decision index.
   After every verified publication, persist the complete authenticated
   outstanding-finding set in the bot-owned reservation before the result
   can satisfy a gate. Carry it into the next reservation and update it only
   from verified findings and dispositions. Bound the record by the existing
   comment limit; overflow or incomplete provenance blocks.
4. **Historical recovery:** Keep current publication readiness separate from
   the availability of older manifests or publication jobs. A verified
   replacement can supersede expired or failed historical attempts only when
   the persisted record proves complete coverage and the replacement
   reconciles every open item. Missing, incomplete, untrusted or oversized
   records fail closed with actionable recovery. When no complete
   authenticated reservation record is available, first restore the complete
   outstanding set from verifiable publication history. If that cannot
   establish completeness, remain blocked until original authenticated
   evidence is restored under the
   [recovery contract](contracts/review.md#recovery-without-a-receipt-and-reservation).
   Preserve verified recovery when sufficient trusted evidence survives.
   Verify the latest trusted coordinator edit, retained mirror roots and
   digests against live comments, and closure evidence before using a record;
   unverified or incomplete history blocks. Persist and read back the
   authenticated complete reservation before re-review.
   Use one pinned-publisher-compatible renderer before hashing and on
   read-back for dismissal reasons, review records and mirrors; retain
   original decision links and raw-reason digests.
   Add regression-first coverage for publication
   history restoration, artifact loss between reservations, edit provenance,
   mirror and closure restoration, publisher transformations, expired manifests, and failed or partial publications
   with complete and incomplete history.
   Apply the pass-10 boundary: an irreconcilable legacy review remains blocked
   until original authenticated evidence is restored. No fresh review, bot
   identity, timestamp or complete-looking listing replaces missing history.
   Do not assume such evidence exists or invent an alternative verifier.
   Preserve known findings and receipt-backed recovery when sufficient
   authenticated evidence survives.
   Restore source/lock consistency for review triage by reconciling the
   source and regenerating locks with the pinned gh-aw compiler. Include the
   exact pinned terminal caller marker
   `[gh-aw-workflow-call-id]: # "<percent-encoded-owner/repo/sdd-spec-review>"`
   in summary parsing and test rejection of foreign, extra, malformed,
   truncated and run-or-attempt mismatched forms.
5. **FR-001, FR-010–011, SC-005:** Implement the [mode contract](contracts/review.md#activation)
   across gate, sweep, publisher, triage and generated locks. First replay
   the [pre-install baseline](research.md#default-branch-bootstrap) offline
   with the new branch under test. Gate only the structured additions,
   including imports and helper downloads, not the original jobs. Reuse
   `Review target` eligibility and extend the existing bot-owned reservation;
   add no separate state store or decision channel.
   Treat inactive installation and active enforcement as separate paths,
   not a fallback on error. Ship the entire change together, inactive.
   Follow the [operator procedure](../../docs/setup.md#upgrading-required-spec-reviews)
   for later activation or rollback. No setting changes as part of #175.

## Project Structure

### Documentation (this feature)

```text
specs/175-gate-spec-findings/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/review.md  # Publication, scheduling and disposition contract
└── tasks.md             # Regression-first task list
```

### Source Code (repository root)

- `tooling/ci/spec_findings.py` (new): pure validation and reconciliation;
  `sdd_gates.py` consumes results, `triage_sweep.py` coordinates live reads,
  dispatch and reruns, `triage_decisions.py` extends #154.
- `.github/workflows/`: `sdd-gates.yml`, `sdd-triage-sweep.yml`,
  `sdd-spec-review.md`, `sdd-review-triage.md` and their compiled locks.
  Keep write-capable jobs on trusted code; no PR-supplied validator.
- `tooling/tests/`: offline fixtures, policy, event replay and workflow
  integration. `docs/process.md`, `docs/setup.md`, `docs/assessment.md`
  and `CHANGELOG.md`: policy, recovery and upgrade order.

## Review-history retention revision

The maintainer decisions on [artifact loss](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#discussion_r4960161489)
and [expired or failed attempts](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#discussion_r4960161511)
are one design change. The trusted coordinator will store the complete
outstanding change-finding set in the bot-owned reservation record when it
verifies a publication. A later reservation carries the record forward.
Historical artifacts may be unavailable without blocking a verified
replacement only when this authenticated, bounded record proves complete
coverage. Missing or incomplete history never means no findings. The
recovery order is to restore complete history from verifiable publication
evidence first. The [pass-7 decision](https://github.com/PerfectThymeTech/agentic-engineering/pull/185#issuecomment-7808931809)
supersedes the earlier alternative-provenance proposal only when both the
original receipt and authenticated reservation are lost: remain blocked
until original authenticated evidence is restored. Preserve verified recovery
when sufficient trusted evidence survives. Require trusted latest-edit
provenance, retained mirror and closure history, and one renderer compatible
with the pinned publisher. If evidence cannot prove completeness, stay
blocked; this may leave legacy cases blocked. A new alternative provenance
mechanism is deferred because no surviving source was identified that proves
both complete history and exact run-to-review binding. A human assertion,
editable bot comment, recomputable digest or fresh review cannot do so.
Reuse existing permissions and #154 for ordinary dispositions; do not
activate enforcement. The pass-10 decision supersedes the earlier legacy fresh-review path;
irreconcilable legacy history remains blocked until original authenticated
evidence is restored. T026 in `tasks.md` requires fresh analysis and explicit
approval before implementation or convergence resumes.
